"""
QUANTUM TRADER — Market Regime Engine (Advanced ML)
====================================================
Wykrywanie reżimów rynkowych: trend, range, volatile, calm.
"""

import logging
import numpy as np
from dataclasses import dataclass
from typing import Dict, List, Optional
from collections import deque
from enum import Enum

logger = logging.getLogger("quantum.regime_engine")


class MarketRegime(Enum):
    TRENDING_UP   = "trending_up"
    TRENDING_DOWN = "trending_down"
    RANGING       = "ranging"
    VOLATILE      = "volatile"
    CALM          = "calm"
    UNKNOWN       = "unknown"


@dataclass
class RegimeState:
    regime:     MarketRegime
    confidence: float
    strength:   float
    strategy:   str


class RegimeDetector:
    """
    Wykrywa aktualny reżim rynkowy dla jednego symbolu.
    """

    def __init__(self, symbol: str, window: int = 50):
        self.symbol  = symbol
        self.window  = window
        self.prices: deque = deque(maxlen=500)
        self.current: Optional[RegimeState] = None

    def ingest(self, price: float) -> Optional[RegimeState]:
        self.prices.append(price)
        if len(self.prices) < self.window:
            return None
        return self._detect()

    def _detect(self) -> RegimeState:
        arr   = np.array(list(self.prices)[-self.window:])
        ret   = np.diff(arr) / arr[:-1]
        vol   = float(np.std(ret))
        avg   = float(np.mean(arr))
        ema20 = self._ema(arr, 20)
        ema50 = self._ema(arr, 50) if len(arr) >= 50 else avg

        trend = (ema20 - ema50) / ema50 if ema50 != 0 else 0

        avg_vol = 0.005
        if vol > avg_vol * 1.8:
            regime, strat = MarketRegime.VOLATILE,      "reduce_size"
        elif vol < avg_vol * 0.4:
            regime, strat = MarketRegime.CALM,          "breakout_watch"
        elif trend > 0.003:
            regime, strat = MarketRegime.TRENDING_UP,   "trend_follow_long"
        elif trend < -0.003:
            regime, strat = MarketRegime.TRENDING_DOWN, "trend_follow_short"
        else:
            regime, strat = MarketRegime.RANGING,       "mean_reversion"

        confidence = min(0.9, 0.5 + abs(trend) * 30 + (1 - vol / avg_vol) * 0.2)
        self.current = RegimeState(regime, confidence, abs(trend), strat)
        return self.current

    @staticmethod
    def _ema(arr: np.ndarray, period: int) -> float:
        mult = 2 / (period + 1)
        ema  = arr[0]
        for p in arr[1:]:
            ema = p * mult + ema * (1 - mult)
        return float(ema)


class RegimeManager:
    """
    Zarządza detektorami reżimów dla wielu symboli.
    """

    def __init__(self):
        self._detectors: Dict[str, RegimeDetector] = {}

    def ingest(self, symbol: str, price: float) -> Optional[RegimeState]:
        if symbol not in self._detectors:
            self._detectors[symbol] = RegimeDetector(symbol)
        return self._detectors[symbol].ingest(price)

    def get_regime(self, symbol: str) -> Optional[RegimeState]:
        det = self._detectors.get(symbol)
        return det.current if det else None

    def get_all_regimes(self) -> Dict[str, Optional[RegimeState]]:
        return {s: d.current for s, d in self._detectors.items()}
