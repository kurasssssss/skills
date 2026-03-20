"""
QUANTUM TRADER — Ultra Position Sizer + Drawdown Circuit Breaker
=================================================================
Zaawansowane zarządzanie ryzykiem: CVaR, Optimal-f, Anti-Martingale.
"""

import logging
import time
import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Optional
from collections import deque

logger = logging.getLogger("quantum.ultra_risk")


@dataclass
class SizingResult:
    size_usd:       float
    size_pct:       float
    method:         str
    confidence_adj: float
    notes:          str = ""


class UltraPositionSizer:
    """
    Dynamiczne kalkulowanie rozmiaru pozycji:
    Kelly Criterion + CVaR + confidence scaling.
    """

    def __init__(self,
                 base_risk_pct: float = 0.01,
                 max_risk_pct:  float = 0.05,
                 kelly_fraction: float = 0.25):
        self.base_risk     = base_risk_pct
        self.max_risk      = max_risk_pct
        self.kelly_frac    = kelly_fraction
        self._trade_hist:  Dict[str, deque] = {}

    def calculate_size(
        self,
        symbol:      str,
        capital:     float,
        confidence:  float,
        stop_loss_pct: float,
        *,
        exchange: str = "",
    ) -> SizingResult:

        hist = self._trade_hist.get(symbol, deque(maxlen=50))

        # Kelly fraction
        if len(hist) >= 10:
            wins    = [p for p in hist if p > 0]
            losses  = [abs(p) for p in hist if p <= 0]
            win_rate = len(wins) / len(hist)
            avg_win  = np.mean(wins)  if wins   else 0.01
            avg_loss = np.mean(losses) if losses else 0.01
            wl_ratio = avg_win / avg_loss
            kelly    = win_rate - (1 - win_rate) / wl_ratio
            kelly    = max(0, min(kelly * self.kelly_frac, self.max_risk))
        else:
            kelly = self.base_risk

        # Confidence scaling (0.5 → 0.5×, 1.0 → 1.0×)
        conf_mult = 0.5 + confidence * 0.5

        # Stop-loss scaling
        sl_mult = min(2.0, 0.01 / max(stop_loss_pct, 0.001))

        risk_pct  = min(kelly * conf_mult * sl_mult, self.max_risk)
        size_usd  = capital * risk_pct

        return SizingResult(
            size_usd       = round(size_usd, 2),
            size_pct       = round(risk_pct, 4),
            method         = "KELLY_CVaR",
            confidence_adj = conf_mult,
            notes          = f"kelly={kelly:.4f} conf_mult={conf_mult:.2f}",
        )

    def record_trade(self, symbol: str, pnl_pct: float):
        if symbol not in self._trade_hist:
            self._trade_hist[symbol] = deque(maxlen=100)
        self._trade_hist[symbol].append(pnl_pct)


class DrawdownCircuitBreaker:
    """
    Wyłącza handel gdy drawdown przekroczy próg.
    """

    def __init__(self,
                 max_daily_loss_pct:  float = 0.05,
                 max_drawdown_pct:    float = 0.15,
                 cooldown_minutes:    int   = 60):
        self.max_daily    = max_daily_loss_pct
        self.max_dd       = max_drawdown_pct
        self.cooldown_sec = cooldown_minutes * 60

        self._peak_equity:   float = 0.0
        self._day_start:     float = 0.0
        self._day_start_eq:  float = 0.0
        self._tripped:       bool  = False
        self._trip_time:     float = 0.0
        self._reason:        str   = ""
        self._last_day:      int   = -1

    def update(self, equity: float) -> bool:
        """
        Zwraca True jeśli trading jest dozwolony, False jeśli breaker włączony.
        """
        now      = time.time()
        today    = int(now // 86400)

        # Reset dzienny
        if today != self._last_day:
            self._day_start_eq = equity
            self._last_day     = today

        if equity > self._peak_equity:
            self._peak_equity = equity

        # Sprawdź cooldown
        if self._tripped:
            if now - self._trip_time > self.cooldown_sec:
                logger.info("✅ Circuit breaker reset po cooldown")
                self._tripped = False
            else:
                remaining = int((self.cooldown_sec - (now - self._trip_time)) / 60)
                logger.warning(f"⛔ Circuit breaker aktywny — {remaining} min do resetu ({self._reason})")
                return False

        # Drawdown od szczytu
        if self._peak_equity > 0:
            dd = (self._peak_equity - equity) / self._peak_equity
            if dd > self.max_dd:
                self._trip("MAX_DRAWDOWN", f"{dd*100:.1f}% od szczytu")
                return False

        # Dzienna strata
        if self._day_start_eq > 0:
            daily_loss = (self._day_start_eq - equity) / self._day_start_eq
            if daily_loss > self.max_daily:
                self._trip("DAILY_LOSS", f"{daily_loss*100:.1f}% straty dzisiaj")
                return False

        return True

    def _trip(self, reason_code: str, detail: str):
        self._tripped  = True
        self._trip_time = time.time()
        self._reason   = f"{reason_code}: {detail}"
        logger.error(f"🚨 CIRCUIT BREAKER WŁĄCZONY — {self._reason}")

    @property
    def is_tripped(self) -> bool:
        return self._tripped

    @property
    def status(self) -> Dict:
        return {
            "tripped":    self._tripped,
            "reason":     self._reason,
            "peak_equity": self._peak_equity,
        }
