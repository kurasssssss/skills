"""
QUANTUM TRADER — Dynamic Ensemble + Funding Rate Monitor
=========================================================
Ensemble sygnałów z dynamicznymi wagami + monitoring funding rates.
"""

import logging
import time
import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from collections import deque

logger = logging.getLogger("quantum.dynamic_ensemble")


@dataclass
class EnsembleSignal:
    direction:  str    # BUY / SELL / NEUTRAL
    confidence: float
    weights:    Dict[str, float] = field(default_factory=dict)
    components: Dict[str, str]  = field(default_factory=dict)


class DynamicEnsemble:
    """
    Łączy wiele sygnałów z wagami adaptowanymi do historycznej dokładności.
    """

    DEFAULT_WEIGHTS = {
        "ema_rsi":    0.25,
        "regime":     0.20,
        "orderflow":  0.20,
        "ml_pattern": 0.20,
        "funding":    0.15,
    }

    def __init__(self):
        self.weights:    Dict[str, float]            = dict(self.DEFAULT_WEIGHTS)
        self.accuracy:   Dict[str, deque]            = {k: deque(maxlen=100) for k in self.DEFAULT_WEIGHTS}
        self._last_update = 0.0

    def combine(self, signals: Dict[str, Tuple[str, float]]) -> EnsembleSignal:
        """
        signals = {"source_name": ("BUY"|"SELL"|"NEUTRAL", confidence)}
        """
        buy_score  = 0.0
        sell_score = 0.0
        total_w    = 0.0
        components = {}

        for src, (direction, conf) in signals.items():
            w = self.weights.get(src, 0.10)
            if direction == "BUY":
                buy_score  += w * conf
            elif direction == "SELL":
                sell_score += w * conf
            total_w += w
            components[src] = f"{direction}({conf:.2f})"

        if total_w == 0:
            return EnsembleSignal("NEUTRAL", 0.0)

        b = buy_score  / total_w
        s = sell_score / total_w

        if b > s + 0.15:
            return EnsembleSignal("BUY",  min(b, 0.95), dict(self.weights), components)
        if s > b + 0.15:
            return EnsembleSignal("SELL", min(s, 0.95), dict(self.weights), components)
        return EnsembleSignal("NEUTRAL", 0.0, dict(self.weights), components)

    def record_outcome(self, source: str, was_correct: bool):
        if source in self.accuracy:
            self.accuracy[source].append(1.0 if was_correct else 0.0)

        now = time.time()
        if now - self._last_update > 3600:
            self._rebalance()
            self._last_update = now

    def _rebalance(self):
        """Przebuduj wagi na podstawie historycznej dokładności."""
        raw = {}
        for src, hist in self.accuracy.items():
            raw[src] = float(np.mean(hist)) if hist else 0.5

        total = sum(raw.values()) or 1.0
        for src in self.weights:
            self.weights[src] = raw.get(src, 0.5) / total
        logger.info(f"Ensemble weights updated: {self.weights}")


class FundingRateMonitor:
    """
    Śledzi funding rates dla par perpetual i generuje sygnały arbitrażu.
    """

    THRESHOLD_HIGH  =  0.001   # 0.1% → ekstremalnie długi → sygnał short
    THRESHOLD_LOW   = -0.001   # -0.1% → ekstremalnie krótki → sygnał long

    def __init__(self):
        self.rates:   Dict[str, deque]    = {}
        self.signals: Dict[str, str]      = {}

    def update(self, symbol: str, exchange: str, rate: float) -> Optional[Dict]:
        key = f"{exchange}:{symbol}"
        if key not in self.rates:
            self.rates[key] = deque(maxlen=48)   # 48 × 8h = 16 dni
        self.rates[key].append(rate)

        signal = None
        if rate > self.THRESHOLD_HIGH:
            signal = {"symbol": symbol, "exchange": exchange,
                      "direction": "SHORT", "funding_rate": rate,
                      "reason": f"High funding {rate*100:.3f}%"}
        elif rate < self.THRESHOLD_LOW:
            signal = {"symbol": symbol, "exchange": exchange,
                      "direction": "LONG",  "funding_rate": rate,
                      "reason": f"Low funding {rate*100:.3f}%"}

        if signal:
            logger.info(f"💰 Funding arb: {key} {signal['direction']} @ {rate*100:.3f}%")
        return signal

    def get_avg_rate(self, symbol: str, exchange: str) -> float:
        key = f"{exchange}:{symbol}"
        hist = self.rates.get(key, deque())
        return float(np.mean(hist)) if hist else 0.0
