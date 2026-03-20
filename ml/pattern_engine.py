"""
QUANTUM TRADER — Signal / Pattern Engine
=========================================
Fabryka silników sygnałowych per symbol.
Każdy silnik agreguje OHLCV i oblicza techniczne wskaźniki.
"""

import logging
import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Optional
from collections import deque

logger = logging.getLogger("quantum.pattern_engine")


@dataclass
class OHLCV:
    timestamp: float
    open:      float
    high:      float
    low:       float
    close:     float
    volume:    float


@dataclass
class Signal:
    direction:  str    # BUY / SELL / NEUTRAL
    confidence: float  # 0-1
    strategy:   str
    indicators: Dict   = field(default_factory=dict)


class SignalEngine:
    """
    Per-symbol signal engine — zbiera OHLCV i generuje sygnały techniczne.
    """

    def __init__(self, symbol: str):
        self.symbol    = symbol
        self.candles:  Dict[str, deque] = {}
        self._warmup   = 50

    def add_candle(self, timeframe: str, candle: OHLCV):
        if timeframe not in self.candles:
            self.candles[timeframe] = deque(maxlen=300)
        self.candles[timeframe].append(candle)

    def _closes(self, tf: str) -> List[float]:
        return [c.close for c in self.candles.get(tf, [])]

    @staticmethod
    def _ema(prices: List[float], period: int) -> float:
        if len(prices) < period:
            return prices[-1] if prices else 0.0
        mult = 2 / (period + 1)
        ema  = prices[0]
        for p in prices[1:]:
            ema = p * mult + ema * (1 - mult)
        return ema

    @staticmethod
    def _rsi(prices: List[float], period: int = 14) -> float:
        if len(prices) < period + 1:
            return 50.0
        deltas = np.diff(prices)
        gains  = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        avg_g  = np.mean(gains[-period:])
        avg_l  = np.mean(losses[-period:])
        if avg_l == 0:
            return 100.0
        rs  = avg_g / avg_l
        return 100 - (100 / (1 + rs))

    def get_signal(self, timeframe: str = "5m") -> Optional[Signal]:
        closes = self._closes(timeframe)
        if len(closes) < self._warmup:
            return None

        ema_fast = self._ema(closes, 9)
        ema_slow = self._ema(closes, 21)
        rsi      = self._rsi(closes)

        bullish = ema_fast > ema_slow and rsi < 65
        bearish = ema_fast < ema_slow and rsi > 35

        if bullish:
            gap        = (ema_fast - ema_slow) / ema_slow
            confidence = min(0.5 + gap * 20, 0.95)
            return Signal("BUY",  confidence, "EMA_RSI",
                          {"ema_fast": ema_fast, "ema_slow": ema_slow, "rsi": rsi})
        if bearish:
            gap        = (ema_slow - ema_fast) / ema_fast
            confidence = min(0.5 + gap * 20, 0.95)
            return Signal("SELL", confidence, "EMA_RSI",
                          {"ema_fast": ema_fast, "ema_slow": ema_slow, "rsi": rsi})

        return Signal("NEUTRAL", 0.0, "EMA_RSI",
                      {"ema_fast": ema_fast, "ema_slow": ema_slow, "rsi": rsi})


class SignalEngineFactory:
    """
    Singleton factory — jeden silnik na symbol.
    """

    def __init__(self):
        self._engines: Dict[str, SignalEngine] = {}

    def get_or_create(self, symbol: str) -> SignalEngine:
        if symbol not in self._engines:
            self._engines[symbol] = SignalEngine(symbol)
            logger.debug(f"SignalEngine created: {symbol}")
        return self._engines[symbol]

    def get_signal(self, symbol: str, timeframe: str = "5m") -> Optional[Signal]:
        engine = self._engines.get(symbol)
        if not engine:
            return None
        return engine.get_signal(timeframe)

    @property
    def active_symbols(self) -> List[str]:
        return list(self._engines.keys())
