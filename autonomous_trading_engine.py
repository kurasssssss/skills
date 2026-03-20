"""
╔══════════════════════════════════════════════════════════════════════════════════════╗
║                                                                                      ║
║   █████╗ ██╗   ██╗████████╗ ██████╗ ███╗   ██╗ ██████╗ ███╗   ███╗ ██████╗ ██╗   ║
║  ██╔══██╗██║   ██║╚══██╔══╝██╔═══██╗████╗  ██║██╔═══██╗████╗ ████║██╔═══██╗██║   ║
║  ███████║██║   ██║   ██║   ██║   ██║██╔██╗ ██║██║   ██║██╔████╔██║██║   ██║██║   ║
║  ██╔══██║██║   ██║   ██║   ██║   ██║██║╚██╗██║██║   ██║██║╚██╔╝██║██║   ██║██║   ║
║  ██║  ██║╚██████╔╝   ██║   ╚██████╔╝██║ ╚████║╚██████╔╝██║ ╚═╝ ██║╚██████╔╝███████╗║
║  ╚═╝  ╚═╝ ╚═════╝    ╚═╝    ╚═════╝ ╚═╝  ╚═══╝ ╚═════╝ ╚═╝     ╚═╝ ╚═════╝ ╚══════╝║
║                                                                                      ║
║  ████████╗██████╗  █████╗ ██████╗ ██╗███╗   ██╗ ██████╗     ███████╗███╗   ██╗ ██████╗ ██╗███╗   ██╗███████╗ ║
║  ╚══██╔══╝██╔══██╗██╔══██╗██╔══██╗██║████╗  ██║██╔════╝     ██╔════╝████╗  ██║██╔════╝ ██║████╗  ██║██╔════╝ ║
║     ██║   ██████╔╝███████║██║  ██║██║██╔██╗ ██║██║  ███╗    █████╗  ██╔██╗ ██║██║  ███╗██║██╔██╗ ██║█████╗   ║
║     ██║   ██╔══██╗██╔══██║██║  ██║██║██║╚██╗██║██║   ██║    ██╔══╝  ██║╚██╗██║██║   ██║██║██║╚██╗██║██╔══╝   ║
║     ██║   ██║  ██║██║  ██║██████╔╝██║██║ ╚████║╚██████╔╝    ███████╗██║ ╚████║╚██████╔╝██║██║ ╚████║███████╗  ║
║     ╚═╝   ╚═╝  ╚═╝╚═╝  ╚═╝╚═════╝ ╚═╝╚═╝  ╚═══╝ ╚═════╝     ╚══════╝╚═╝  ╚═══╝ ╚═════╝ ╚═╝╚═╝  ╚═══╝╚══════╝  ║
║                                                                                      ║
║  NEXUS PRIME — AUTONOMOUS TRADING ENGINE  v1.0                                       ║
║                                                                                      ║
║  "Nie śpi. Nie czeka. Nie odpuszcza. Każdy tick to okazja."                         ║
║                                                                                      ║
║  Architektura 8 równoległych pętli:                                                  ║
║  ① LiveDataBus      — agreguje ticki ze WSZYSTKICH giełd jednocześnie               ║
║  ② TickProcessor    — buduje feature vector z każdego tiku (7 warstw)               ║
║  ③ SignalEngine     — ensemble 7-warstwowy z confidence gate ≥0.87                 ║
║  ④ RiskGate         — portfolio guard, circuit breakers, korelacja                  ║
║  ⑤ TradeExecutor    — market orders, SL/TP, retry logic                            ║
║  ⑥ PositionMonitor  — trailing stop, forced exit, PnL tracking                     ║
║  ⑦ HealthGuard      — self-healing, reconnect, error recovery                      ║
║  ⑧ TelemetryServer  — live metrics, REST API status, konsola                       ║
║                                                                                      ║
║  Giełdy: Binance · Bybit · OKX · Kraken · BitMEX · Gate · MEXC · Bitget · Phemex   ║
║  Symbole: dynamicznie odkrywane i rankowane wg zmienności/wolumenu                 ║
║  Tryby: DRY_RUN (domyślnie) | LIVE (po ręcznej zmianie flagi)                      ║
║                                                                                      ║
╚══════════════════════════════════════════════════════════════════════════════════════╝
"""

from __future__ import annotations

# ── stdlib ────────────────────────────────────────────────────────────────────
import asyncio
import collections
import contextlib
import hashlib
import json
import logging
import math
import os
import random
import signal
import sqlite3
import sys
import time
import traceback
import uuid
from collections import defaultdict, deque
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from enum import Enum, auto
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

# ── third-party ───────────────────────────────────────────────────────────────
import numpy as np

try:
    import ccxt.async_support as ccxt_async
    import ccxt
except ImportError:
    raise ImportError("pip install ccxt")

# ── opcjonalne ─────────────────────────────────────────────────────────────────
def _try(n):
    try: return __import__(n)
    except ImportError: return None

aiohttp_mod  = _try("aiohttp")
fastapi_mod  = _try("fastapi")
uvicorn_mod  = _try("uvicorn")
rich_mod     = _try("rich")

# ══════════════════════════════════════════════════════════════════════════════
#  LOGGER
# ══════════════════════════════════════════════════════════════════════════════

for _d in ["logs", "ate_state", "ate_state/trades"]:
    Path(_d).mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(levelname)-8s │ %(name)-22s │ %(message)s",
    datefmt="%H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(f"logs/ate_{int(time.time())}.log", encoding="utf-8"),
    ],
)
log = logging.getLogger("ATE·CORE")
UTC = timezone.utc


# ══════════════════════════════════════════════════════════════════════════════
#  KONFIGURACJA  — JEDYNE MIEJSCE GDZIE ZMIENIASZ PARAMETRY
# ══════════════════════════════════════════════════════════════════════════════

@dataclass
class ATEConfig:
    """Autonomous Trading Engine — pełna konfiguracja."""

    # ── Tryb ─────────────────────────────────────────────────────────────────
    dry_run: bool = True          # ← ZMIEŃ NA False dopiero po pełnej walidacji

    # ── Giełdy z kluczami API (wymienione → aktywne) ─────────────────────────
    exchange_credentials: Dict[str, Dict] = field(default_factory=lambda: {
        "binanceusdm": {
            "api_key":  os.getenv("BINANCE_KEY", ""),
            "secret":   os.getenv("BINANCE_SECRET", ""),
            "options":  {"defaultType": "future"},
        },
        "bybit": {
            "api_key":  os.getenv("BYBIT_KEY", ""),
            "secret":   os.getenv("BYBIT_SECRET", ""),
            "options":  {"defaultType": "linear"},
        },
        "okx": {
            "api_key":  os.getenv("OKX_KEY", ""),
            "secret":   os.getenv("OKX_SECRET", ""),
            "password": os.getenv("OKX_PASS", ""),
            "options":  {"defaultType": "swap"},
        },
        "kraken": {
            "api_key":  os.getenv("KRAKEN_KEY", ""),
            "secret":   os.getenv("KRAKEN_SECRET", ""),
        },
        "gate": {
            "api_key":  os.getenv("GATE_KEY", ""),
            "secret":   os.getenv("GATE_SECRET", ""),
            "options":  {"defaultType": "future"},
        },
        "mexc": {
            "api_key":  os.getenv("MEXC_KEY", ""),
            "secret":   os.getenv("MEXC_SECRET", ""),
            "options":  {"defaultType": "swap"},
        },
        "bitget": {
            "api_key":  os.getenv("BITGET_KEY", ""),
            "secret":   os.getenv("BITGET_SECRET", ""),
            "options":  {"defaultType": "swap"},
        },
    })

    # ── Giełdy TYLKO do pobierania danych (bez klucza) ────────────────────────
    data_only_exchanges: List[str] = field(default_factory=lambda: [
        "binanceusdm", "bybit", "okx", "gate", "mexc",
        "phemex", "bitget", "bitmex",
    ])

    # ── Watchlist — symbole do handlu ─────────────────────────────────────────
    # Puste = auto-discovery (top wg volume/volatility)
    watchlist: List[str] = field(default_factory=lambda: [
        "BTC/USDT:USDT", "ETH/USDT:USDT", "SOL/USDT:USDT",
        "BNB/USDT:USDT", "AVAX/USDT:USDT", "LINK/USDT:USDT",
        "ARB/USDT:USDT", "OP/USDT:USDT",  "DOGE/USDT:USDT",
        "SUI/USDT:USDT", "INJ/USDT:USDT",  "TIA/USDT:USDT",
        "WIF/USDT:USDT", "PEPE/USDT:USDT", "NEAR/USDT:USDT",
        "APT/USDT:USDT", "ATOM/USDT:USDT", "DOT/USDT:USDT",
    ])
    auto_discover_pairs: bool = True      # dynamicznie dodaje nowe pary
    max_watched_symbols: int  = 40        # maksymalna liczba obserwowanych

    # ── Sygnały ───────────────────────────────────────────────────────────────
    confidence_threshold: float = 0.87    # min confidence do wejścia
    confidence_max:       float = 0.97    # powyżej → max pozycja
    min_layers_agree:     int   = 5       # min z 7 warstw musi się zgadzać

    # ── Timeframes ────────────────────────────────────────────────────────────
    tf_primary:      str = "4h"           # główna analiza
    tf_confirmation: str = "1d"           # potwierdzenie trendu
    tf_entry:        str = "1h"           # timing wejścia
    tf_scalp:        str = "5m"           # micro-scalp (opcjonalnie)
    ohlcv_limit:     int = 300            # liczba świec

    # ── Pozycje i kapitał ─────────────────────────────────────────────────────
    leverage:                 int   = 10
    capital_min_pct:          float = 0.10   # min 10% kapitału / trade
    capital_max_pct:          float = 0.25   # max 25% kapitału / trade
    max_positions:            int   = 8      # globalne max
    max_positions_per_ex:     int   = 2      # per giełda
    max_positions_per_symbol: int   = 1      # duplikaty zabronione

    # ── Risk ──────────────────────────────────────────────────────────────────
    sl_atr_mult:          float = 1.8    # SL = entry ± ATR × mult
    tp_rr:                float = 2.8    # TP = SL_dist × RR
    trailing_activation:  float = 1.5   # trailing po zysku RR×1.5
    trailing_atr_mult:    float = 1.2   # trailing = peak ± ATR × mult
    max_daily_loss_pct:   float = 0.04  # 4% dziennej straty → stop
    max_drawdown_pct:     float = 0.12  # 12% drawdown → circuit breaker

    # ── Korelacja — nie trzymamy zbyt podobnych pozycji ───────────────────────
    correlation_groups: List[Set[str]] = field(default_factory=lambda: [
        {"BTC/USDT:USDT", "ETH/USDT:USDT"},
        {"SOL/USDT:USDT", "AVAX/USDT:USDT"},
        {"ARB/USDT:USDT", "OP/USDT:USDT"},
        {"WIF/USDT:USDT", "PEPE/USDT:USDT", "DOGE/USDT:USDT"},
    ])
    max_per_corr_group: int = 1

    # ── Pętle — interwały ─────────────────────────────────────────────────────
    tick_poll_interval:   float = 12.0   # s — jak często skanujemy giełdy
    signal_scan_interval: float = 900.0  # s — pełny scan sygnałów (15min)
    monitor_interval:     float = 30.0   # s — monitoring pozycji
    ohlcv_refresh:        float = 300.0  # s — odświeżanie świec
    discovery_interval:   float = 3600.0 # s — odkrywanie nowych par (1h)
    health_check_interval:float = 60.0   # s — health check giełd

    # ── Execution ─────────────────────────────────────────────────────────────
    order_retry_attempts: int   = 3
    order_retry_delay:    float = 1.5    # s między próbami
    slippage_tolerance:   float = 0.002  # 0.2% max akceptowany poślizg

    # ── Self-healing ──────────────────────────────────────────────────────────
    max_consecutive_errors: int   = 5    # po ilu błędach → pause exchange
    error_backoff_base:     float = 2.0  # exponential backoff base
    reconnect_interval:     float = 30.0

    # ── Telemetria ────────────────────────────────────────────────────────────
    api_port:         int  = 8765
    console_interval: float = 30.0
    db_path:          str  = "ate_state/ate.db"


# ══════════════════════════════════════════════════════════════════════════════
#  TYPY I ENUMERACJE
# ══════════════════════════════════════════════════════════════════════════════

class Direction(Enum):
    LONG  = "long"
    SHORT = "short"
    FLAT  = "flat"

class PositionState(Enum):
    PENDING  = "pending"
    OPEN     = "open"
    TRAILING = "trailing"
    CLOSING  = "closing"
    CLOSED   = "closed"
    ERROR    = "error"

class ExchangeStatus(Enum):
    HEALTHY   = "healthy"
    DEGRADED  = "degraded"   # errors ale działa
    PAUSED    = "paused"     # zbyt wiele błędów
    OFFLINE   = "offline"    # całkowicie niedostępna

class SignalStrength(Enum):
    STRONG = "strong"    # ≥ 0.93
    NORMAL = "normal"    # 0.87–0.93
    WEAK   = "weak"      # < 0.87 (odrzucony)


@dataclass
class Candle:
    ts: int
    open: float; high: float; low: float; close: float; volume: float

@dataclass
class LayerScore:
    name:      str
    score:     float     # 0=bearish … 1=bullish
    weight:    float
    direction: Direction
    meta:      Dict = field(default_factory=dict)

@dataclass
class TradeSignal:
    id:          str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    exchange:    str = ""
    symbol:      str = ""
    direction:   Direction = Direction.FLAT
    confidence:  float = 0.0
    strength:    SignalStrength = SignalStrength.WEAK
    entry_price: float = 0.0
    sl_price:    float = 0.0
    tp_price:    float = 0.0
    atr:         float = 0.0
    capital_pct: float = 0.0
    layers:      List[LayerScore] = field(default_factory=list)
    ts:          int = field(default_factory=lambda: int(time.time() * 1000))

@dataclass
class Position:
    id:             str = field(default_factory=lambda: uuid.uuid4().hex[:14])
    exchange:       str = ""
    symbol:         str = ""
    direction:      Direction = Direction.LONG
    entry_price:    float = 0.0
    sl_price:       float = 0.0
    tp_price:       float = 0.0
    trailing_stop:  Optional[float] = None
    size:           float = 0.0         # kontrakty
    notional:       float = 0.0         # USD wartość
    capital_used:   float = 0.0         # USD zaalokowane
    leverage:       int   = 10
    state:          PositionState = PositionState.OPEN
    peak_price:     float = 0.0
    valley_price:   float = float("inf")
    unrealized_pnl: float = 0.0
    realized_pnl:   float = 0.0
    open_time:      int   = field(default_factory=lambda: int(time.time()*1000))
    close_time:     Optional[int]   = None
    close_price:    Optional[float] = None
    close_reason:   str             = ""
    signal_id:      str             = ""
    confidence:     float           = 0.0
    order_id:       str             = ""

@dataclass
class ExchangeHealth:
    exchange_id:     str
    status:          ExchangeStatus = ExchangeStatus.HEALTHY
    consecutive_err: int   = 0
    total_errors:    int   = 0
    last_success_ts: float = 0.0
    last_error_ts:   float = 0.0
    last_error_msg:  str   = ""
    latency_ms:      float = 0.0
    backoff_until:   float = 0.0      # epoch s — czekaj do tego czasu

@dataclass
class EngineMetrics:
    """Live metryki całego systemu."""
    start_time:      float = field(default_factory=time.time)
    total_signals:   int   = 0
    signals_passed:  int   = 0
    signals_blocked: int   = 0
    trades_opened:   int   = 0
    trades_closed:   int   = 0
    trades_sl:       int   = 0
    trades_tp:       int   = 0
    trades_trail:    int   = 0
    trades_forced:   int   = 0
    total_pnl:       float = 0.0
    daily_pnl:       float = 0.0
    peak_capital:    float = 0.0
    ticks_processed: int   = 0
    errors_total:    int   = 0
    uptime_pct:      float = 100.0


# ══════════════════════════════════════════════════════════════════════════════
#  WSKAŹNIKI TECHNICZNE — czyste numpy
# ══════════════════════════════════════════════════════════════════════════════

class TA:
    """Wszystkie wskaźniki zaimplementowane na czystym numpy."""

    @staticmethod
    def ema(a: np.ndarray, p: int) -> np.ndarray:
        out = np.full_like(a, np.nan, dtype=float)
        if len(a) < p: return out
        k = 2.0 / (p + 1)
        out[p-1] = a[:p].mean()
        for i in range(p, len(a)):
            out[i] = a[i] * k + out[i-1] * (1-k)
        return out

    @staticmethod
    def sma(a: np.ndarray, p: int) -> np.ndarray:
        out = np.full_like(a, np.nan, dtype=float)
        for i in range(p-1, len(a)):
            out[i] = a[i-p+1:i+1].mean()
        return out

    @staticmethod
    def atr(h: np.ndarray, l: np.ndarray, c: np.ndarray, p: int = 14) -> np.ndarray:
        tr = np.zeros(len(h))
        tr[0] = h[0] - l[0]
        for i in range(1, len(h)):
            tr[i] = max(h[i]-l[i], abs(h[i]-c[i-1]), abs(l[i]-c[i-1]))
        return TA.ema(tr, p)

    @staticmethod
    def rsi(c: np.ndarray, p: int = 14) -> np.ndarray:
        d = np.diff(c)
        g = np.where(d>0, d, 0.0)
        ls = np.where(d<0, -d, 0.0)
        ag = TA.ema(g, p); al = TA.ema(ls, p)
        rs = np.where(al==0, np.inf, ag/(al+1e-10))
        return np.concatenate([[np.nan], 100 - 100/(1+rs)])

    @staticmethod
    def macd(c: np.ndarray, fast=12, slow=26, sig=9):
        ml = TA.ema(c,fast) - TA.ema(c,slow)
        sl = TA.ema(ml, sig)
        return ml, sl, ml - sl

    @staticmethod
    def stoch_rsi(c: np.ndarray, rp=14, sp=14, sk=3, sd=3):
        rv = TA.rsi(c, rp)
        k = np.full_like(rv, np.nan)
        for i in range(sp-1, len(rv)):
            w = rv[i-sp+1:i+1]
            lo, hi = np.nanmin(w), np.nanmax(w)
            k[i] = (rv[i]-lo)/(hi-lo+1e-10)*100
        ks = TA.sma(np.nan_to_num(k), sk)
        return ks, TA.sma(ks, sd)

    @staticmethod
    def bb(c: np.ndarray, p=20, m=2.0):
        mid = TA.sma(c, p)
        std = np.full_like(c, np.nan)
        for i in range(p-1, len(c)):
            std[i] = c[i-p+1:i+1].std()
        return mid + m*std, mid, mid - m*std

    @staticmethod
    def keltner(h, l, c, p=20, m=1.5):
        mid = TA.ema(c, p); a = TA.atr(h, l, c, p)
        return mid + m*a, mid, mid - m*a

    @staticmethod
    def adx(h, l, c, p=14):
        n = len(h)
        dmp = np.zeros(n); dmm = np.zeros(n); tr = np.zeros(n)
        for i in range(1, n):
            hd = h[i]-h[i-1]; ld = l[i-1]-l[i]
            dmp[i] = hd if hd>ld and hd>0 else 0
            dmm[i] = ld if ld>hd and ld>0 else 0
            tr[i]  = max(h[i]-l[i], abs(h[i]-c[i-1]), abs(l[i]-c[i-1]))
        a14 = TA.ema(tr, p)
        di_p = 100*TA.ema(dmp, p)/(a14+1e-10)
        di_m = 100*TA.ema(dmm, p)/(a14+1e-10)
        dx   = 100*np.abs(di_p-di_m)/(di_p+di_m+1e-10)
        return TA.ema(dx, p), di_p, di_m

    @staticmethod
    def obv(c, v):
        out = np.zeros(len(c))
        for i in range(1, len(c)):
            out[i] = out[i-1] + (v[i] if c[i]>c[i-1] else -v[i] if c[i]<c[i-1] else 0)
        return out

    @staticmethod
    def williams_r(h, l, c, p=14):
        out = np.full_like(c, np.nan)
        for i in range(p-1, len(c)):
            hh = h[i-p+1:i+1].max(); ll = l[i-p+1:i+1].min()
            out[i] = -100*(hh-c[i])/(hh-ll+1e-10)
        return out

    @staticmethod
    def vwap_dev(h, l, c, v, p=20):
        tp = (h+l+c)/3; out = np.full_like(c, np.nan)
        for i in range(p-1, len(c)):
            tw = tp[i-p+1:i+1]; vw = v[i-p+1:i+1]
            vwap = (tw*vw).sum()/(vw.sum()+1e-10)
            out[i] = (c[i]-vwap)/(vwap+1e-10)*100
        return out

    @staticmethod
    def ichimoku(h, l, t=9, k=26, sb=52):
        def mid(a_h, a_l, n):
            o = np.full(len(a_h), np.nan)
            for i in range(n-1, len(a_h)):
                o[i] = (a_h[i-n+1:i+1].max() + a_l[i-n+1:i+1].min())/2
            return o
        tk = mid(h,l,t); kj = mid(h,l,k)
        return {"tenkan": tk, "kijun": kj,
                "senkou_a": (tk+kj)/2, "senkou_b": mid(h,l,sb)}

    @staticmethod
    def swing_struct(h, l, lb=5):
        def ph(a):
            return [(i,a[i]) for i in range(lb, len(a)-lb)
                    if a[i]==a[i-lb:i+lb+1].max()]
        def pl(a):
            return [(i,a[i]) for i in range(lb, len(a)-lb)
                    if a[i]==a[i-lb:i+lb+1].min()]
        phs = ph(h); pls = pl(l)
        hh = len(phs)>=2 and phs[-1][1]>phs[-2][1]
        hl = len(pls)>=2 and pls[-1][1]>pls[-2][1]
        lh = len(phs)>=2 and phs[-1][1]<phs[-2][1]
        ll = len(pls)>=2 and pls[-1][1]<pls[-2][1]
        bos_up = bool(phs and h[-1]>phs[-1][1])
        bos_dn = bool(pls and l[-1]<pls[-1][1])
        return {"hh_hl": hh and hl, "lh_ll": lh and ll,
                "bos_up": bos_up, "bos_dn": bos_dn}


# ══════════════════════════════════════════════════════════════════════════════
#  7-WARSTWOWY ENSEMBLE SIGNAL ENGINE
# ══════════════════════════════════════════════════════════════════════════════

class EnsembleEngine:
    """
    Kompletny 7-warstwowy engine sygnałowy.
    Każda warstwa zwraca score 0.0 (silnie bearish) → 1.0 (silnie bullish).
    Wynik końcowy = średnia ważona wszystkich warstw.
    Gate: confidence ≥ threshold AND ≥5 warstw zgodnych.
    """

    @staticmethod
    def _candles_to_arrays(candles: List[Candle]):
        c = np.array([x.close  for x in candles], dtype=float)
        h = np.array([x.high   for x in candles], dtype=float)
        l = np.array([x.low    for x in candles], dtype=float)
        v = np.array([x.volume for x in candles], dtype=float)
        return c, h, l, v

    # ── Warstwa 1: Trend ──────────────────────────────────────────────────────
    @staticmethod
    def layer_trend(candles: List[Candle]) -> LayerScore:
        c,h,l,_ = EnsembleEngine._candles_to_arrays(candles)
        parts = []; meta = {}

        e20  = TA.ema(c,20);  e50 = TA.ema(c,50);  e200 = TA.ema(c,200)
        adx, di_p, di_m = TA.adx(h,l,c)
        ichi = TA.ichimoku(h,l)

        if not np.isnan(e200[-1]):
            bull = e20[-1]>e50[-1]>e200[-1]; bear = e20[-1]<e50[-1]<e200[-1]
            parts.append(1.0 if bull else 0.0 if bear else 0.5)
            parts.append(0.85 if c[-1]>e200[-1] else 0.15)
            meta["ema_bull"] = bool(bull)

        if not np.isnan(adx[-1]):
            strong = adx[-1] > 25; bull_adx = di_p[-1]>di_m[-1]
            parts.append((0.9 if bull_adx else 0.1) if strong else 0.5)
            meta["adx"] = round(float(adx[-1]),2)

        sa, sb = ichi["senkou_a"][-1], ichi["senkou_b"][-1]
        if not (np.isnan(sa) or np.isnan(sb)):
            top = max(sa,sb); bot = min(sa,sb)
            parts.append(1.0 if c[-1]>top else 0.0 if c[-1]<bot else 0.5)

        tk, kj = ichi["tenkan"][-1], ichi["kijun"][-1]
        if not (np.isnan(tk) or np.isnan(kj)):
            parts.append(0.80 if tk>kj else 0.20)

        score = float(np.mean(parts)) if parts else 0.5
        d = Direction.LONG if score>0.55 else Direction.SHORT if score<0.45 else Direction.FLAT
        return LayerScore("TREND", score, 0.22, d, meta)

    # ── Warstwa 2: Momentum ───────────────────────────────────────────────────
    @staticmethod
    def layer_momentum(candles: List[Candle]) -> LayerScore:
        c,h,l,_ = EnsembleEngine._candles_to_arrays(candles)
        parts = []; meta = {}

        rsi14 = TA.rsi(c,14)
        _,_,hist = TA.macd(c)
        ks,kd = TA.stoch_rsi(c)
        wpr = TA.williams_r(h,l,c,14)

        if not np.isnan(rsi14[-1]):
            r = rsi14[-1]; meta["rsi"] = round(r,2)
            parts.append(0.90 if 55<=r<=75 else 0.55 if 45<=r<55
                         else 0.35 if r>75 else 0.65 if r<30 else 0.30)

        if not (np.isnan(hist[-1]) or np.isnan(hist[-2])):
            hp = hist[-1]>0; hr = hist[-1]>hist[-2]
            parts.append(0.95 if hp and hr else 0.70 if hp else 0.40 if hr else 0.10)

        if not (np.isnan(ks[-1]) or np.isnan(kd[-1])):
            cross = ks[-1]>kd[-1] and ks[-2]<=kd[-2]
            parts.append(0.95 if cross else 0.75 if ks[-1]>kd[-1] and ks[-1]<80 else
                         0.45 if ks[-1]>kd[-1] else 0.25)

        if not np.isnan(wpr[-1]):
            w = wpr[-1]; meta["wpr"] = round(float(w),2)
            parts.append(0.85 if -50<=w<=-20 else 0.30 if w>-20 else 0.70 if w<-80 else 0.50)

        score = float(np.mean(parts)) if parts else 0.5
        d = Direction.LONG if score>0.55 else Direction.SHORT if score<0.45 else Direction.FLAT
        return LayerScore("MOMENTUM", score, 0.20, d, meta)

    # ── Warstwa 3: Volume ─────────────────────────────────────────────────────
    @staticmethod
    def layer_volume(candles: List[Candle]) -> LayerScore:
        c,h,l,v = EnsembleEngine._candles_to_arrays(candles)
        parts = []; meta = {}

        obv = TA.obv(c,v)
        vd  = TA.vwap_dev(h,l,c,v,20)

        if len(obv) >= 10:
            os_ = (obv[-1]-obv[-10])/(abs(obv[-10])+1e-10)
            ps_ = (c[-1]-c[-10])/(c[-10]+1e-10)
            conv = (os_>0 and ps_>0) or (os_<0 and ps_<0)
            parts.append(0.90 if conv and os_>0 else 0.10 if conv and os_<0
                         else 0.80 if os_>0 else 0.25)
            meta["obv_slope"] = round(float(os_),4)

        if not np.isnan(vd[-1]):
            dv = vd[-1]; meta["vwap_dev"] = round(float(dv),3)
            parts.append(0.85 if 0.3<=dv<=3.0 else 0.40 if dv>3.0
                         else 0.55 if -1.0<=dv<0.3 else 0.30)

        if len(v) >= 20:
            avg = v[-21:-1].mean(); r = v[-1]/(avg+1e-10)
            meta["vol_ratio"] = round(float(r),2)
            parts.append(0.95 if r>2.0 and c[-1]>c[-2] else
                         0.70 if r>1.5 else 0.45 if r<0.5 else 0.55)

        score = float(np.mean(parts)) if parts else 0.5
        d = Direction.LONG if score>0.55 else Direction.SHORT if score<0.45 else Direction.FLAT
        return LayerScore("VOLUME", score, 0.15, d, meta)

    # ── Warstwa 4: Market Structure ───────────────────────────────────────────
    @staticmethod
    def layer_structure(candles: List[Candle]) -> LayerScore:
        c,h,l,_ = EnsembleEngine._candles_to_arrays(candles)
        st = TA.swing_struct(h, l)
        parts = []; meta = {}

        parts.append(0.95 if st["hh_hl"] else 0.05 if st["lh_ll"] else 0.50)
        parts.append(0.90 if st["bos_up"] else 0.10 if st["bos_dn"] else 0.50)

        # Fair Value Gaps
        bull_fvg = sum(1 for i in range(max(1,len(h)-20), len(h)-1)
                       if l[i+1] > h[i-1])
        bear_fvg = sum(1 for i in range(max(1,len(h)-20), len(h)-1)
                       if h[i+1] < l[i-1])
        meta.update({"hh_hl": st["hh_hl"], "bos_up": st["bos_up"],
                     "bull_fvg": bull_fvg, "bear_fvg": bear_fvg})

        parts.append(0.80 if bull_fvg>bear_fvg else 0.20 if bear_fvg>bull_fvg else 0.50)

        score = float(np.mean(parts)) if parts else 0.5
        d = Direction.LONG if score>0.55 else Direction.SHORT if score<0.45 else Direction.FLAT
        return LayerScore("STRUCTURE", score, 0.18, d, meta)

    # ── Warstwa 5: Volatility ─────────────────────────────────────────────────
    @staticmethod
    def layer_volatility(candles: List[Candle]) -> LayerScore:
        c,h,l,_ = EnsembleEngine._candles_to_arrays(candles)
        parts = []; meta = {}

        atr14 = TA.atr(h,l,c,14); atr_ma = TA.ema(atr14,50)
        bbu,_,bbl = TA.bb(c,20); kcu,_,kcl = TA.keltner(h,l,c,20)

        if not (np.isnan(atr14[-1]) or np.isnan(atr_ma[-1])):
            r = atr14[-1]/(atr_ma[-1]+1e-10); meta["atr_ratio"] = round(float(r),3)
            parts.append(0.80 if 1.0<=r<=2.0 else 0.50 if r>2.0 else 0.65)

        if not (np.isnan(bbu[-1]) or np.isnan(kcu[-1])):
            sq_now  = bbu[-1]<kcu[-1] and bbl[-1]>kcl[-1]
            sq_prev = bbu[-2]<kcu[-2] and bbl[-2]>kcl[-2]
            if sq_prev and not sq_now:
                parts.append(0.92 if c[-1]>((bbu[-1]+bbl[-1])/2) else 0.08)
                meta["squeeze_release"] = "UP" if c[-1]>((bbu[-1]+bbl[-1])/2) else "DN"
            else:
                parts.append(0.60 if sq_now else 0.55)

        if not np.isnan(kcu[-1]):
            parts.append(0.85 if c[-1]>kcu[-1] else 0.15 if c[-1]<kcl[-1] else 0.55)

        score = float(np.mean(parts)) if parts else 0.5
        d = Direction.LONG if score>0.55 else Direction.SHORT if score<0.45 else Direction.FLAT
        return LayerScore("VOLATILITY", score, 0.10, d, meta)

    # ── Warstwa 6: Funding / OI ───────────────────────────────────────────────
    @staticmethod
    def layer_funding(funding: float, oi_delta: float) -> LayerScore:
        parts = []
        parts.append(0.95 if funding<-0.0003 else 0.75 if funding<0
                     else 0.55 if funding<0.0003 else 0.40 if funding<0.001 else 0.15)
        parts.append(0.85 if oi_delta>3.0 else 0.65 if oi_delta>0.5
                     else 0.50 if oi_delta>-0.5 else 0.20 if oi_delta<-3.0 else 0.35)
        score = float(np.mean(parts))
        meta = {"funding": round(funding*100,5), "oi_delta": round(oi_delta,3)}
        d = Direction.LONG if score>0.55 else Direction.SHORT if score<0.45 else Direction.FLAT
        return LayerScore("FUNDING_OI", score, 0.08, d, meta)

    # ── Warstwa 7: Cross-Timeframe Agreement ──────────────────────────────────
    @staticmethod
    def layer_cross_tf(s1h: float, s4h: float, s1d: float) -> LayerScore:
        scores = [s1h, s4h, s1d]
        bull = sum(1 for s in scores if s>0.60)
        bear = sum(1 for s in scores if s<0.40)
        w = s1h*0.25 + s4h*0.35 + s1d*0.40
        if   bull==3: score = min(0.98, w*1.12); agr = "FULL_BULL"
        elif bear==3: score = max(0.02, w*0.88); agr = "FULL_BEAR"
        elif bull==2: score = w;                  agr = "MAJ_BULL"
        elif bear==2: score = w;                  agr = "MAJ_BEAR"
        else:         score = 0.50;               agr = "MIXED"
        meta = {"s1h": round(s1h,3), "s4h": round(s4h,3), "s1d": round(s1d,3), "agreement": agr}
        d = Direction.LONG if score>0.55 else Direction.SHORT if score<0.45 else Direction.FLAT
        return LayerScore("CROSS_TF", score, 0.07, d, meta)

    # ── Ensemble ──────────────────────────────────────────────────────────────
    @staticmethod
    def compute(
        candles_1h: List[Candle],
        candles_4h: List[Candle],
        candles_1d: List[Candle],
        funding:    float = 0.0,
        oi_delta:   float = 0.0,
        cfg:        ATEConfig = None,
    ) -> Tuple[float, Direction, List[LayerScore]]:
        """
        Oblicza confidence i kierunek na podstawie wszystkich 7 warstw.
        Zwraca (confidence, direction, layers).
        """
        cfg = cfg or ATEConfig()

        def single(candles, minlen=60):
            if len(candles) < minlen: return 0.5, []
            ll = [EnsembleEngine.layer_trend(candles),
                  EnsembleEngine.layer_momentum(candles),
                  EnsembleEngine.layer_volume(candles),
                  EnsembleEngine.layer_structure(candles),
                  EnsembleEngine.layer_volatility(candles)]
            tw = sum(x.weight for x in ll)
            return sum(x.score*x.weight for x in ll)/tw, ll

        s1h, _ = single(candles_1h)
        s4h, layers4h = single(candles_4h)
        s1d, _ = single(candles_1d)

        fl = EnsembleEngine.layer_funding(funding, oi_delta)
        ctf = EnsembleEngine.layer_cross_tf(s1h, s4h, s1d)

        all_layers = layers4h + [fl, ctf]
        if not all_layers:
            return 0.5, Direction.FLAT, []

        tw = sum(x.weight for x in all_layers)
        confidence = sum(x.score*x.weight for x in all_layers) / tw

        # Gate: min 5/7 warstw w tym samym kierunku
        bull_n = sum(1 for x in all_layers if x.direction == Direction.LONG)
        bear_n = sum(1 for x in all_layers if x.direction == Direction.SHORT)
        min_agree = cfg.min_layers_agree

        if bull_n >= min_agree and confidence >= cfg.confidence_threshold:
            direction = Direction.LONG
        elif bear_n >= min_agree and (1-confidence) >= cfg.confidence_threshold:
            direction = Direction.SHORT
            confidence = 1 - confidence   # odwróć dla short
        else:
            direction = Direction.FLAT
            confidence = 0.5

        return confidence, direction, all_layers


# ══════════════════════════════════════════════════════════════════════════════
#  LIVE DATA BUS — agregacja danych ze wszystkich giełd
# ══════════════════════════════════════════════════════════════════════════════

class LiveDataBus:
    """
    Pobiera i agreguje dane ze wszystkich dostępnych giełd równolegle.
    Przechowuje OHLCV cache, ticki i dane futures (funding, OI).
    Zarządza stanem każdej giełdy i auto-reconnect.
    """

    def __init__(self, cfg: ATEConfig):
        self.cfg = cfg
        self.log = logging.getLogger("ATE·DataBus")

        # Exchange instances — publiczne (bez klucza)
        self._pub_exchanges: Dict[str, ccxt_async.Exchange] = {}
        # Exchange instances — prywatne (z kluczem, do zleceń)
        self._prv_exchanges: Dict[str, ccxt_async.Exchange] = {}
        # Stan zdrowia każdej giełdy
        self.health: Dict[str, ExchangeHealth] = {}
        # Cache OHLCV: {symbol: {exchange: {tf: [Candle]}}}
        self._ohlcv: Dict[str, Dict[str, Dict[str, List[Candle]]]] = defaultdict(
            lambda: defaultdict(dict))
        # Cache tickerów: {symbol: {exchange: dict}}
        self._tickers: Dict[str, Dict[str, dict]] = defaultdict(dict)
        # Funding cache: {symbol: {exchange: float}}
        self._funding: Dict[str, Dict[str, float]] = defaultdict(dict)
        # OI history: {symbol: deque[(ts, oi)]}
        self._oi_hist: Dict[str, deque] = defaultdict(lambda: deque(maxlen=60))
        # Dostępne symbole na każdej giełdzie
        self._markets: Dict[str, Set[str]] = defaultdict(set)
        # Ostatni refresh OHLCV: {symbol_ex_tf: ts}
        self._ohlcv_ts: Dict[str, float] = {}
        # Callbacks na każdy tick
        self._tick_callbacks: List[Callable] = []

    def on_tick(self, cb: Callable): self._tick_callbacks.append(cb)

    # ── Inicjalizacja ─────────────────────────────────────────────────────────

    async def initialize(self):
        """Tworzy instancje ccxt i ładuje markety dla wszystkich giełd."""
        self.log.info("📡 Inicjalizacja LiveDataBus...")

        # Publiczne (dla danych)
        for ex_id in self.cfg.data_only_exchanges:
            try:
                cls = getattr(ccxt_async, ex_id, None)
                if cls is None: continue
                ex = cls({"enableRateLimit": True, "timeout": 12_000})
                self._pub_exchanges[ex_id] = ex
                self.health[ex_id] = ExchangeHealth(ex_id)
            except Exception as e:
                self.log.warning(f"[{ex_id}] init: {e}")

        # Prywatne (dla zleceń)
        for ex_id, creds in self.cfg.exchange_credentials.items():
            key = creds.get("api_key",""); secret = creds.get("secret","")
            if not (key and secret): continue
            try:
                cls = getattr(ccxt_async, ex_id, None)
                if cls is None: continue
                params = {"apiKey": key, "secret": secret,
                          "enableRateLimit": True, "timeout": 15_000}
                if pw := creds.get("password"): params["password"] = pw
                params.update(creds.get("options", {}))
                ex = cls(params)
                self._prv_exchanges[ex_id] = ex
                # Jeśli nie ma jeszcze publicznego connectora
                if ex_id not in self._pub_exchanges:
                    self._pub_exchanges[ex_id] = ex
                    self.health[ex_id] = ExchangeHealth(ex_id)
                self.log.info(f"[{ex_id}] 🔑 Klucz API załadowany")
            except Exception as e:
                self.log.warning(f"[{ex_id}] private init: {e}")

        # Ładuj markety równolegle
        tasks = [self._load_markets(ex_id) for ex_id in self._pub_exchanges]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        ok_count = sum(1 for r in results if r is True)
        self.log.info(f"✅ {ok_count}/{len(self._pub_exchanges)} giełd aktywnych")

    async def _load_markets(self, ex_id: str) -> bool:
        ex = self._pub_exchanges.get(ex_id)
        if not ex: return False
        try:
            t0 = time.time()
            markets = await ex.load_markets()
            self._markets[ex_id] = set(markets.keys())
            self.health[ex_id].latency_ms = (time.time()-t0)*1000
            self.health[ex_id].last_success_ts = time.time()
            self.health[ex_id].status = ExchangeStatus.HEALTHY
            self.log.info(f"[{ex_id}] ✓ {len(self._markets[ex_id])} symboli")
            return True
        except Exception as e:
            self._mark_error(ex_id, str(e))
            return False

    # ── Pobieranie danych ─────────────────────────────────────────────────────

    def _is_healthy(self, ex_id: str) -> bool:
        h = self.health.get(ex_id)
        if not h: return False
        if h.status == ExchangeStatus.OFFLINE: return False
        if h.backoff_until > time.time(): return False
        return h.status != ExchangeStatus.PAUSED

    def _mark_error(self, ex_id: str, msg: str):
        h = self.health.get(ex_id)
        if not h: return
        h.consecutive_err += 1; h.total_errors += 1
        h.last_error_ts = time.time(); h.last_error_msg = msg[:200]
        cfg = self.cfg
        if h.consecutive_err >= cfg.max_consecutive_errors:
            backoff = cfg.error_backoff_base ** min(h.consecutive_err, 8)
            h.backoff_until = time.time() + backoff
            h.status = ExchangeStatus.DEGRADED
            self.log.warning(f"[{ex_id}] 🔴 {h.consecutive_err} errors — backoff {backoff:.0f}s")

    def _mark_ok(self, ex_id: str, latency_ms: float = 0):
        h = self.health.get(ex_id)
        if not h: return
        h.consecutive_err = 0; h.last_success_ts = time.time()
        h.latency_ms = latency_ms; h.status = ExchangeStatus.HEALTHY

    def _resolve_symbol(self, ex_id: str, symbol: str) -> Optional[str]:
        """Mapuje unified symbol na dostępny w tej giełdzie."""
        markets = self._markets.get(ex_id, set())
        if symbol in markets: return symbol
        # Próbuj warianty
        for variant in [symbol.split(":")[0], symbol.replace(":USDT",""), symbol+"T"]:
            if variant in markets: return variant
        return None

    async def _safe_call(self, ex_id: str, coro, fallback=None):
        """Wykonuje coroutine z obsługą błędów i pomiarem latencji."""
        if not self._is_healthy(ex_id): return fallback
        try:
            t0 = time.time()
            result = await asyncio.wait_for(coro, timeout=12.0)
            self._mark_ok(ex_id, (time.time()-t0)*1000)
            return result
        except asyncio.TimeoutError:
            self._mark_error(ex_id, "TIMEOUT")
        except ccxt_async.NetworkError as e:
            self._mark_error(ex_id, f"NetworkError: {e}")
        except ccxt_async.ExchangeError as e:
            self._mark_error(ex_id, f"ExchangeError: {e}")
        except Exception as e:
            self._mark_error(ex_id, str(e)[:100])
        return fallback

    async def fetch_ticker_all(self, symbol: str) -> Dict[str, dict]:
        """Pobiera ticker dla symbolu ze WSZYSTKICH giełd równolegle."""
        async def _one(ex_id):
            sym = self._resolve_symbol(ex_id, symbol)
            if not sym: return ex_id, None
            ex = self._pub_exchanges[ex_id]
            t = await self._safe_call(ex_id, ex.fetch_ticker(sym))
            return ex_id, t

        results = await asyncio.gather(*[_one(ex_id)
                                         for ex_id in self._pub_exchanges], return_exceptions=True)
        tickers = {}
        for r in results:
            if isinstance(r, tuple) and r[1] is not None:
                tickers[r[0]] = r[1]
        self._tickers[symbol] = tickers
        return tickers

    async def fetch_ohlcv(self, ex_id: str, symbol: str,
                           tf: str, limit: int = 300) -> List[Candle]:
        """Pobiera OHLCV z jednej giełdy z cache TTL."""
        cache_key = f"{symbol}|{ex_id}|{tf}"
        now = time.time()
        # Cache hit — różne TTL zależnie od TF
        ttl = {"1m":30,"5m":120,"15m":300,"1h":900,"4h":3600,"1d":14400}.get(tf,300)
        if cache_key in self._ohlcv_ts and now - self._ohlcv_ts[cache_key] < ttl:
            return self._ohlcv[symbol][ex_id].get(tf, [])

        sym = self._resolve_symbol(ex_id, symbol)
        if not sym: return []
        ex = self._pub_exchanges.get(ex_id)
        if not ex: return []

        raw = await self._safe_call(ex_id, ex.fetch_ohlcv(sym, tf, limit=limit), [])
        if not raw: return []

        candles = [Candle(r[0],r[1],r[2],r[3],r[4],r[5]) for r in raw]
        self._ohlcv[symbol][ex_id][tf] = candles
        self._ohlcv_ts[cache_key] = now
        return candles

    async def fetch_ohlcv_best(self, symbol: str, tf: str,
                                limit: int = 300) -> Tuple[str, List[Candle]]:
        """Pobiera OHLCV z najlepszej dostępnej giełdy (priorytet 1→3)."""
        # Priorytet: Binance > Bybit > OKX > reszta
        priority = ["binanceusdm","bybit","okx","gate","mexc","bitget","phemex","bitmex"]
        for ex_id in priority:
            if ex_id not in self._pub_exchanges: continue
            if not self._is_healthy(ex_id): continue
            candles = await self.fetch_ohlcv(ex_id, symbol, tf, limit)
            if len(candles) >= 50:
                return ex_id, candles
        return "", []

    async def fetch_ohlcv_all_parallel(self, symbol: str, tf: str,
                                        limit: int = 300) -> Dict[str, List[Candle]]:
        """Pobiera OHLCV dla symbolu ze wszystkich giełd równolegle."""
        tasks = [(ex_id, self.fetch_ohlcv(ex_id, symbol, tf, limit))
                 for ex_id in self._pub_exchanges if self._is_healthy(ex_id)]
        results = await asyncio.gather(*[t[1] for t in tasks], return_exceptions=True)
        return {tasks[i][0]: r for i,r in enumerate(results)
                if not isinstance(r, Exception) and r}

    async def fetch_funding(self, ex_id: str, symbol: str) -> float:
        ex = self._pub_exchanges.get(ex_id)
        if not ex: return 0.0
        sym = self._resolve_symbol(ex_id, symbol)
        if not sym: return 0.0
        if hasattr(ex, "fetch_funding_rate"):
            fr = await self._safe_call(ex_id, ex.fetch_funding_rate(sym), {})
            return float(fr.get("fundingRate", 0.0)) if fr else 0.0
        return 0.0

    async def fetch_oi(self, ex_id: str, symbol: str) -> float:
        ex = self._pub_exchanges.get(ex_id)
        if not ex or not hasattr(ex, "fetch_open_interest"): return 0.0
        sym = self._resolve_symbol(ex_id, symbol)
        if not sym: return 0.0
        oi = await self._safe_call(ex_id, ex.fetch_open_interest(sym), {})
        if not oi: return 0.0
        return float(oi.get("openInterestValue") or oi.get("openInterest") or 0.0)

    async def fetch_balance(self, ex_id: str) -> float:
        """Pobiera dostępne saldo USDT/USD."""
        ex = self._prv_exchanges.get(ex_id)
        if not ex: return 0.0
        try:
            bal = await ex.fetch_balance({"type": "future"})
            for key in ["USDT","USD","BUSD"]:
                if key in bal.get("free", {}):
                    return float(bal["free"][key])
        except Exception as e:
            self.log.debug(f"[{ex_id}] balance error: {e}")
        return 0.0

    async def set_leverage(self, ex_id: str, symbol: str, leverage: int) -> bool:
        ex = self._prv_exchanges.get(ex_id)
        if not ex: return False
        sym = self._resolve_symbol(ex_id, symbol)
        if not sym: return False
        try:
            await ex.set_leverage(leverage, sym)
            return True
        except Exception as e:
            self.log.debug(f"[{ex_id}] set_leverage {symbol}: {e}")
            return False

    def get_aggregate_price(self, symbol: str) -> Tuple[float, int]:
        """Zwraca (mediana_ceny, liczba_giełd)."""
        tickers = self._tickers.get(symbol, {})
        prices = []
        for t in tickers.values():
            p = float(t.get("last") or t.get("close") or 0)
            if p > 0: prices.append(p)
        if not prices: return 0.0, 0
        return float(np.median(prices)), len(prices)

    def get_aggregate_funding(self, symbol: str) -> float:
        fundings = [v for v in self._funding.get(symbol, {}).values() if v != 0]
        return float(np.mean(fundings)) if fundings else 0.0

    def get_oi_delta(self, symbol: str) -> float:
        hist = list(self._oi_hist.get(symbol, []))
        if len(hist) < 2: return 0.0
        now_ms = int(time.time()*1000)
        ts_1h = now_ms - 3_600_000
        old = next((v for ts,v in reversed(hist) if ts<=ts_1h), None)
        total = sum(v for _,v in hist[-3:]) / 3  # moving avg
        return (total-old)/old*100 if old and old>0 and total>0 else 0.0

    async def discover_top_symbols(self, n: int = 20) -> List[str]:
        """Automatycznie odkrywa najlepsze pary wg vol × volatility score."""
        ex_id = next((e for e in ["binanceusdm","bybit","okx"]
                      if e in self._pub_exchanges and self._is_healthy(e)), None)
        if not ex_id: return []

        ex = self._pub_exchanges[ex_id]
        try:
            tickers = await self._safe_call(ex_id, ex.fetch_tickers(), {})
            if not tickers: return []
            scores = []
            for sym, t in tickers.items():
                if "/USDT" not in sym: continue
                vol = float(t.get("quoteVolume") or 0)
                chg = abs(float(t.get("percentage") or 0))
                if vol > 5_000_000:  # min 5M USDT / 24h
                    scores.append((sym, vol * chg))

            scores.sort(key=lambda x: x[1], reverse=True)
            discovered = [s for s,_ in scores[:n]]
            self.log.info(f"🔍 Auto-discovery: {len(discovered)} par — top: {discovered[:5]}")
            return discovered
        except Exception as e:
            self.log.warning(f"discovery error: {e}")
            return []

    async def close_all(self):
        for ex in list(self._pub_exchanges.values()) + list(self._prv_exchanges.values()):
            with contextlib.suppress(Exception):
                await ex.close()


# ══════════════════════════════════════════════════════════════════════════════
#  TRADE EXECUTOR — wykonywanie zleceń
# ══════════════════════════════════════════════════════════════════════════════

class TradeExecutor:
    """
    Odpowiada za składanie i zarządzanie zleceniami.
    Retry logic, slippage kontrola, SL/TP auto-placement.
    """

    def __init__(self, bus: LiveDataBus, cfg: ATEConfig):
        self.bus = bus; self.cfg = cfg
        self.log = logging.getLogger("ATE·Executor")
        self.dry_run = cfg.dry_run

    def _compute_size(self, capital_usd: float, capital_pct: float,
                      entry: float, sl: float) -> Tuple[float, float, float]:
        """(n_contracts, allocated_usd, risk_usd)"""
        alloc = capital_usd * capital_pct
        notional = alloc * self.cfg.leverage
        n = notional / (entry + 1e-10)
        sl_dist = abs(entry - sl) / entry
        risk = notional * sl_dist
        return n, alloc, risk

    async def open_position(self, signal: TradeSignal,
                            capital_usd: float) -> Optional[Position]:
        ex_id = signal.exchange
        sym   = signal.symbol

        n_contracts, alloc, risk_usd = self._compute_size(
            capital_usd, signal.capital_pct,
            signal.entry_price, signal.sl_price)

        side = "buy" if signal.direction == Direction.LONG else "sell"

        self.log.info(
            f"[{ex_id}] 🟢 OPEN {signal.direction.value.upper()} {sym} │ "
            f"conf={signal.confidence:.3f} │ size={n_contracts:.4f} │ "
            f"entry={signal.entry_price:.4f} │ SL={signal.sl_price:.4f} │ "
            f"TP={signal.tp_price:.4f} │ risk={risk_usd:.2f}$"
        )

        pos = Position(
            exchange     = ex_id,
            symbol       = sym,
            direction    = signal.direction,
            entry_price  = signal.entry_price,
            sl_price     = signal.sl_price,
            tp_price     = signal.tp_price,
            size         = n_contracts,
            notional     = n_contracts * signal.entry_price,
            capital_used = alloc,
            leverage     = self.cfg.leverage,
            peak_price   = signal.entry_price,
            valley_price = signal.entry_price,
            signal_id    = signal.id,
            confidence   = signal.confidence,
        )

        if self.dry_run:
            self.log.info(f"[DRY RUN] Pozycja SYMULOWANA: {pos.id}")
            pos.state = PositionState.OPEN
            pos.order_id = f"dry_{pos.id}"
            return pos

        # ── LIVE ─────────────────────────────────────────────────────────────
        ex = self.bus._prv_exchanges.get(ex_id)
        if not ex:
            self.log.error(f"[{ex_id}] Brak klucza API — nie można złożyć zlecenia")
            return None

        # 1. Ustaw dźwignię
        await self.bus.set_leverage(ex_id, sym, self.cfg.leverage)

        # 2. Wejście — market order z retry
        entry_price = signal.entry_price
        order_id    = None
        for attempt in range(self.cfg.order_retry_attempts):
            try:
                order = await ex.create_order(
                    sym, "market", side, n_contracts,
                    params={"reduceOnly": False}
                )
                order_id    = str(order.get("id",""))
                entry_price = float(order.get("average") or
                                    order.get("price") or signal.entry_price)
                self.log.info(f"[{ex_id}] ✅ Order filled: {order_id} @ {entry_price:.4f}")
                break
            except ccxt_async.InsufficientFunds:
                self.log.error(f"[{ex_id}] INSUFFICIENT FUNDS — pomijam")
                return None
            except ccxt_async.InvalidOrder as e:
                self.log.error(f"[{ex_id}] InvalidOrder: {e}")
                return None
            except Exception as e:
                self.log.warning(f"[{ex_id}] Order attempt {attempt+1}: {e}")
                if attempt < self.cfg.order_retry_attempts-1:
                    await asyncio.sleep(self.cfg.order_retry_delay)
        else:
            self.log.error(f"[{ex_id}] Nie udało się złożyć zlecenia po {self.cfg.order_retry_attempts} próbach")
            return None

        # Sprawdź poślizg
        slip = abs(entry_price - signal.entry_price) / signal.entry_price
        if slip > self.cfg.slippage_tolerance:
            self.log.warning(f"[{ex_id}] Poślizg {slip:.4%} > tolerancja {self.cfg.slippage_tolerance:.4%}")

        # Aktualizuj ceny SL/TP z faktycznym entry
        sl_dist = abs(signal.entry_price - signal.sl_price)
        tp_dist = abs(signal.tp_price - signal.entry_price)
        if signal.direction == Direction.LONG:
            sl = entry_price - sl_dist
            tp = entry_price + tp_dist
        else:
            sl = entry_price + sl_dist
            tp = entry_price - tp_dist

        # 3. SL order
        sl_side = "sell" if signal.direction == Direction.LONG else "buy"
        for _ in range(2):
            try:
                await ex.create_order(sym, "stop_market", sl_side, n_contracts,
                                       params={"stopPrice": sl, "reduceOnly": True})
                break
            except Exception as e:
                self.log.warning(f"[{ex_id}] SL order: {e}")
                await asyncio.sleep(0.5)

        # 4. TP order
        for _ in range(2):
            try:
                await ex.create_order(sym, "take_profit_market", sl_side, n_contracts,
                                       params={"stopPrice": tp, "reduceOnly": True})
                break
            except Exception as e:
                self.log.warning(f"[{ex_id}] TP order: {e}")
                await asyncio.sleep(0.5)

        pos.entry_price  = entry_price
        pos.sl_price     = sl
        pos.tp_price     = tp
        pos.state        = PositionState.OPEN
        pos.order_id     = order_id or ""
        pos.peak_price   = entry_price
        pos.valley_price = entry_price
        return pos

    async def close_position(self, pos: Position, reason: str,
                              current_price: float) -> float:
        """Zamyka pozycję i zwraca zrealizowany PnL w USD."""
        if pos.direction == Direction.LONG:
            pnl_pct = (current_price - pos.entry_price) / pos.entry_price
        else:
            pnl_pct = (pos.entry_price - current_price) / pos.entry_price

        pnl_usd = pos.capital_used * pnl_pct * pos.leverage
        pos.realized_pnl = pnl_usd
        pos.close_price  = current_price
        pos.close_time   = int(time.time()*1000)
        pos.close_reason = reason
        pos.state        = PositionState.CLOSED

        emoji = "✅" if pnl_usd > 0 else "🔴"
        self.log.info(
            f"[{pos.exchange}] {emoji} CLOSE {pos.symbol} │ "
            f"{reason} │ entry={pos.entry_price:.4f} exit={current_price:.4f} │ "
            f"PnL={pnl_usd:+.2f}$ ({pnl_pct*100:+.2f}% × {pos.leverage}x)"
        )

        if not self.dry_run:
            ex = self.bus._prv_exchanges.get(pos.exchange)
            if ex:
                side = "sell" if pos.direction == Direction.LONG else "buy"
                for attempt in range(self.cfg.order_retry_attempts):
                    try:
                        await ex.create_order(
                            pos.symbol, "market", side, pos.size,
                            params={"reduceOnly": True}
                        )
                        break
                    except Exception as e:
                        self.log.warning(f"[{pos.exchange}] Close attempt {attempt+1}: {e}")
                        await asyncio.sleep(self.cfg.order_retry_delay)

        return pnl_usd


# ══════════════════════════════════════════════════════════════════════════════
#  RISK GATE — portfolio guard i zarządzanie ryzykiem
# ══════════════════════════════════════════════════════════════════════════════

class RiskGate:
    """
    Wszystkie kontrole ryzyka przed otwarciem pozycji:
    - Portfolio limits (max pozycji, per giełda, korelacja)
    - Daily loss limit
    - Circuit breaker (max drawdown)
    - Position sizer (Kelly-weighted)
    """

    def __init__(self, cfg: ATEConfig):
        self.cfg = cfg
        self.daily_pnl:    float = 0.0
        self.peak_capital: float = 0.0
        self._day_start:   float = time.time()
        self.log = logging.getLogger("ATE·RiskGate")

    def _reset_daily_if_needed(self):
        if time.time() - self._day_start >= 86400:
            self.daily_pnl = 0.0
            self._day_start = time.time()

    def check_circuit_breakers(self, capital: float) -> Tuple[bool, str]:
        """Zwraca (can_trade, reason). False = blokada."""
        self._reset_daily_if_needed()

        # Dzienny limit strat
        daily_limit = capital * self.cfg.max_daily_loss_pct
        if self.daily_pnl < -daily_limit:
            return False, f"Dzienny limit strat {self.daily_pnl:.2f}$ ≤ -{daily_limit:.2f}$"

        # Max drawdown
        if self.peak_capital > 0:
            dd = (self.peak_capital - capital) / self.peak_capital
            if dd > self.cfg.max_drawdown_pct:
                return False, f"Circuit Breaker: DD {dd:.1%} > limit {self.cfg.max_drawdown_pct:.1%}"

        self.peak_capital = max(self.peak_capital, capital)
        return True, "OK"

    def can_open(self, signal: TradeSignal,
                  positions: List[Position]) -> Tuple[bool, str]:
        """Sprawdza czy można otworzyć nową pozycję."""
        active = [p for p in positions if p.state in
                  {PositionState.OPEN, PositionState.TRAILING, PositionState.PENDING}]

        # Max globalne
        if len(active) >= self.cfg.max_positions:
            return False, f"Max pozycji ({self.cfg.max_positions})"

        # Max per giełda
        ex_cnt = sum(1 for p in active if p.exchange == signal.exchange)
        if ex_cnt >= self.cfg.max_positions_per_ex:
            return False, f"Max pozycji na {signal.exchange} ({self.cfg.max_positions_per_ex})"

        # Duplikat
        dupes = [p for p in active if p.symbol == signal.symbol
                 and p.exchange == signal.exchange]
        if len(dupes) >= self.cfg.max_positions_per_symbol:
            return False, f"Duplikat {signal.symbol} na {signal.exchange}"

        # Korelacja
        open_syms = {p.symbol for p in active}
        for grp in self.cfg.correlation_groups:
            if signal.symbol in grp:
                overlap = open_syms & grp
                if len(overlap) >= self.cfg.max_per_corr_group:
                    return False, f"Korelacja: {overlap}"

        return True, "OK"

    def size_position(self, confidence: float) -> float:
        """Liniowe mapowanie confidence → % kapitału."""
        lo_c = self.cfg.confidence_threshold
        hi_c = self.cfg.confidence_max
        lo_k = self.cfg.capital_min_pct
        hi_k = self.cfg.capital_max_pct
        if confidence <= lo_c: return 0.0
        if confidence >= hi_c: return hi_k
        ratio = (confidence - lo_c) / (hi_c - lo_c)
        return lo_k + ratio * (hi_k - lo_k)

    def compute_sl_tp(self, entry: float, atr: float,
                       direction: Direction) -> Tuple[float, float]:
        sl_dist = atr * self.cfg.sl_atr_mult
        tp_dist = sl_dist * self.cfg.tp_rr
        if direction == Direction.LONG:
            return entry - sl_dist, entry + tp_dist
        return entry + sl_dist, entry - tp_dist

    def update_trailing(self, pos: Position, current_price: float) -> Optional[float]:
        """Aktualizuje trailing stop. Zwraca nowy trailing_stop lub None."""
        if pos.direction == Direction.LONG:
            pos.peak_price = max(pos.peak_price, current_price)
            profit = pos.peak_price - pos.entry_price
            sl_dist = pos.entry_price - pos.sl_price
            if profit >= sl_dist * self.cfg.trailing_activation:
                atr_dist = sl_dist / self.cfg.sl_atr_mult
                new_trail = pos.peak_price - atr_dist * self.cfg.trailing_atr_mult
                if pos.trailing_stop is None or new_trail > pos.trailing_stop:
                    pos.trailing_stop = new_trail
                    pos.state = PositionState.TRAILING
                    return new_trail
        else:
            pos.valley_price = min(pos.valley_price, current_price)
            profit = pos.entry_price - pos.valley_price
            sl_dist = pos.sl_price - pos.entry_price
            if profit >= sl_dist * self.cfg.trailing_activation:
                atr_dist = sl_dist / self.cfg.sl_atr_mult
                new_trail = pos.valley_price + atr_dist * self.cfg.trailing_atr_mult
                if pos.trailing_stop is None or new_trail < pos.trailing_stop:
                    pos.trailing_stop = new_trail
                    pos.state = PositionState.TRAILING
                    return new_trail
        return None

    def should_close(self, pos: Position, price: float) -> Tuple[bool, str]:
        if pos.direction == Direction.LONG:
            if price <= pos.sl_price: return True, "SL_HIT"
            if price >= pos.tp_price: return True, "TP_HIT"
            if pos.trailing_stop and price <= pos.trailing_stop: return True, "TRAILING"
        else:
            if price >= pos.sl_price: return True, "SL_HIT"
            if price <= pos.tp_price: return True, "TP_HIT"
            if pos.trailing_stop and price >= pos.trailing_stop: return True, "TRAILING"
        return False, ""

    def register_pnl(self, pnl: float):
        self.daily_pnl += pnl


# ══════════════════════════════════════════════════════════════════════════════
#  PERSISTENCE — SQLite
# ══════════════════════════════════════════════════════════════════════════════

class ATEDatabase:
    def __init__(self, path: str):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self._init()

    def _init(self):
        self.conn.executescript("""
        CREATE TABLE IF NOT EXISTS positions (
            id TEXT PRIMARY KEY, exchange TEXT, symbol TEXT,
            direction TEXT, entry_price REAL, sl_price REAL, tp_price REAL,
            trailing_stop REAL, size REAL, notional REAL, capital_used REAL,
            leverage INT, state TEXT, unrealized_pnl REAL, realized_pnl REAL,
            open_time INT, close_time INT, close_price REAL, close_reason TEXT,
            signal_id TEXT, confidence REAL, order_id TEXT
        );
        CREATE TABLE IF NOT EXISTS signals (
            id TEXT PRIMARY KEY, exchange TEXT, symbol TEXT, direction TEXT,
            confidence REAL, entry REAL, sl REAL, tp REAL, atr REAL,
            capital_pct REAL, ts INT, result TEXT DEFAULT 'pending'
        );
        CREATE TABLE IF NOT EXISTS scan_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts INT, exchange TEXT, symbol TEXT, confidence REAL,
            direction TEXT, action TEXT
        );
        CREATE TABLE IF NOT EXISTS metrics_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts INT, equity REAL, daily_pnl REAL, open_positions INT,
            total_trades INT, win_rate REAL
        );
        """)
        self.conn.commit()

    def save_position(self, p: Position):
        self.conn.execute("""INSERT OR REPLACE INTO positions VALUES
            (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", (
            p.id, p.exchange, p.symbol, p.direction.value,
            p.entry_price, p.sl_price, p.tp_price, p.trailing_stop,
            p.size, p.notional, p.capital_used, p.leverage, p.state.value,
            p.unrealized_pnl, p.realized_pnl, p.open_time, p.close_time,
            p.close_price, p.close_reason, p.signal_id, p.confidence, p.order_id
        ))
        self.conn.commit()

    def log_signal(self, s: TradeSignal, action: str):
        self.conn.execute("""INSERT OR REPLACE INTO signals VALUES
            (?,?,?,?,?,?,?,?,?,?,?,?)""", (
            s.id, s.exchange, s.symbol, s.direction.value,
            s.confidence, s.entry_price, s.sl_price, s.tp_price,
            s.atr, s.capital_pct, s.ts, action
        ))
        self.conn.execute("""INSERT INTO scan_log (ts,exchange,symbol,confidence,direction,action)
            VALUES (?,?,?,?,?,?)""",
            (s.ts, s.exchange, s.symbol, s.confidence, s.direction.value, action))
        self.conn.commit()

    def log_metrics(self, equity, daily_pnl, n_open, n_trades, win_rate):
        self.conn.execute(
            "INSERT INTO metrics_log (ts,equity,daily_pnl,open_positions,total_trades,win_rate) "
            "VALUES (?,?,?,?,?,?)",
            (int(time.time()*1000), equity, daily_pnl, n_open, n_trades, win_rate)
        )
        self.conn.commit()

    def load_open_positions(self) -> List[dict]:
        cur = self.conn.execute(
            "SELECT * FROM positions WHERE state NOT IN ('closed','error')")
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]


# ══════════════════════════════════════════════════════════════════════════════
#  CONSOLE RENDERER — live status w terminalu
# ══════════════════════════════════════════════════════════════════════════════

class ConsoleRenderer:
    """Renderuje live status w terminalu z ANSI colors."""

    CYAN  = "\033[96m"; GOLD  = "\033[33m"; GREEN = "\033[92m"
    RED   = "\033[91m"; DIM   = "\033[2m";  BOLD  = "\033[1m"
    RESET = "\033[0m";  WHITE = "\033[97m"

    def render(self, engine: "AutonomousTradingEngine"):
        m = engine.metrics
        positions = engine.positions
        active = [p for p in positions if p.state not in
                  {PositionState.CLOSED, PositionState.ERROR}]
        closed = [p for p in positions if p.state == PositionState.CLOSED]
        wins   = [p for p in closed if p.realized_pnl > 0]
        wr     = len(wins)/len(closed) if closed else 0

        uptime_s = time.time() - m.start_time
        uptime_str = f"{int(uptime_s//3600):02d}:{int((uptime_s%3600)//60):02d}:{int(uptime_s%60):02d}"

        C = self
        mode_str = (f"{C.RED}⚡ LIVE TRADING{C.RESET}" if not engine.cfg.dry_run
                    else f"{C.GOLD}◎ DRY RUN{C.RESET}")

        print(f"\n{C.CYAN}{C.BOLD}{'═'*76}{C.RESET}")
        print(f"  {C.WHITE}{C.BOLD}NEXUS PRIME — AUTONOMOUS TRADING ENGINE{C.RESET}  "
              f"{mode_str}  │  ⏱ {uptime_str}")
        print(f"{C.CYAN}{'─'*76}{C.RESET}")

        # Giełdy
        healthy_ex = sum(1 for h in engine.bus.health.values()
                         if h.status == ExchangeStatus.HEALTHY)
        total_ex   = len(engine.bus.health)
        health_color = C.GREEN if healthy_ex==total_ex else C.GOLD if healthy_ex>0 else C.RED
        print(f"  Giełdy: {health_color}{healthy_ex}/{total_ex} online{C.RESET}  │  "
              f"Symbole: {C.CYAN}{len(engine.watchlist)}{C.RESET}  │  "
              f"Ticki: {m.ticks_processed:,}  │  "
              f"Błędy: {C.RED if m.errors_total>0 else C.DIM}{m.errors_total}{C.RESET}")

        print(f"{C.DIM}{'─'*76}{C.RESET}")

        # Sygnały
        print(f"  Sygnały dziś: {C.WHITE}{m.total_signals}{C.RESET}  │  "
              f"Przeszły gate: {C.GREEN}{m.signals_passed}{C.RESET}  │  "
              f"Zablokowane: {C.DIM}{m.signals_blocked}{C.RESET}")

        # Transakcje
        tp_c = C.GREEN if m.trades_tp > 0 else C.DIM
        sl_c = C.RED   if m.trades_sl > 0 else C.DIM
        print(f"  Transakcje: {C.WHITE}{m.trades_opened}{C.RESET} otwarto │ "
              f"{C.GREEN}{m.trades_closed}{C.RESET} zamknięto │ "
              f"TP: {tp_c}{m.trades_tp}{C.RESET} │ "
              f"SL: {sl_c}{m.trades_sl}{C.RESET} │ "
              f"Trail: {m.trades_trail} │ "
              f"WR: {C.GREEN if wr>=0.5 else C.RED}{wr:.1%}{C.RESET}")

        # PnL
        dpnl_c = C.GREEN if m.daily_pnl >= 0 else C.RED
        tpnl_c = C.GREEN if m.total_pnl  >= 0 else C.RED
        print(f"  PnL dziś: {dpnl_c}{m.daily_pnl:+.2f}${C.RESET}  │  "
              f"Total PnL: {tpnl_c}{m.total_pnl:+.2f}${C.RESET}  │  "
              f"Pozycje: {C.CYAN}{len(active)}/{engine.cfg.max_positions}{C.RESET}")

        # Aktywne pozycje
        if active:
            print(f"\n{C.DIM}{'─'*76}{C.RESET}")
            print(f"  {'Exchange':<12} {'Symbol':<20} {'Dir':>5} {'Entry':>10} "
                  f"{'Price':>10} {'PnL$':>9} {'State':<10}")
            print(f"  {C.DIM}{'─'*72}{C.RESET}")
            for pos in active[:8]:
                price, _ = engine.bus.get_aggregate_price(pos.symbol)
                if pos.direction == Direction.LONG:
                    pnl = (price-pos.entry_price)/pos.entry_price*pos.capital_used*pos.leverage
                else:
                    pnl = (pos.entry_price-price)/pos.entry_price*pos.capital_used*pos.leverage
                pnl_c = C.GREEN if pnl>=0 else C.RED
                dir_c = C.GREEN if pos.direction==Direction.LONG else C.RED
                trail = "📍" if pos.trailing_stop else ""
                print(f"  {pos.exchange:<12} {pos.symbol:<20} "
                      f"{dir_c}{pos.direction.value.upper():>5}{C.RESET} "
                      f"{pos.entry_price:>10.4f} {price:>10.4f} "
                      f"{pnl_c}{pnl:>+9.2f}{C.RESET} {pos.state.value:<9}{trail}")

        print(f"{C.CYAN}{C.BOLD}{'═'*76}{C.RESET}\n")


# ══════════════════════════════════════════════════════════════════════════════
#  GŁÓWNY SILNIK — AUTONOMOUS TRADING ENGINE
# ══════════════════════════════════════════════════════════════════════════════

class AutonomousTradingEngine:
    """
    Główny orchestrator — 8 równoległych pętli async.

    ① _loop_tick_poll       — co ~12s: odświeżanie tickerów ze wszystkich giełd
    ② _loop_signal_scan     — co 15min: pełna analiza 7-warstwowa per symbol×exchange
    ③ _loop_position_monitor — co 30s: SL/TP/trailing monitoring aktywnych pozycji
    ④ _loop_ohlcv_refresh   — co 5min: aktualizacja cache świec
    ⑤ _loop_discovery       — co 1h: odkrywanie nowych opłacalnych par
    ⑥ _loop_health          — co 60s: reconnect i health check giełd
    ⑦ _loop_console         — co 30s: render status w terminalu
    ⑧ _loop_persistence     — co 60s: zapis metryk do SQLite
    """

    def __init__(self, cfg: ATEConfig = None):
        self.cfg      = cfg or ATEConfig()
        self.bus      = LiveDataBus(self.cfg)
        self.executor = TradeExecutor(self.bus, self.cfg)
        self.risk     = RiskGate(self.cfg)
        self.db       = ATEDatabase(self.cfg.db_path)
        self.renderer = ConsoleRenderer()
        self.metrics  = EngineMetrics()
        self.log      = logging.getLogger("ATE·CORE")

        # State
        self.positions: List[Position] = []
        self.watchlist:  List[str]     = list(self.cfg.watchlist)
        self._running:   bool          = False
        self._tasks:     List          = []

        # OHLCV buffers per symbol×exchange×tf
        self._candles: Dict[str, Dict[str, Dict[str, List[Candle]]]] = \
            defaultdict(lambda: defaultdict(dict))
        # Ostatnie sygnały (dedup)
        self._recent_signals: deque = deque(maxlen=500)
        # Lock dla pozycji
        self._pos_lock = asyncio.Lock()

    # ══════════════════════════════════════════════════════════════════════════
    #  LOOP ①  TICK POLL — odświeżanie cen ze wszystkich giełd
    # ══════════════════════════════════════════════════════════════════════════

    async def _loop_tick_poll(self):
        log = logging.getLogger("ATE·TickPoll")
        log.info("① TickPoll loop START")
        while self._running:
            t0 = time.time()
            try:
                # Pobierz ticki dla wszystkich symboli równolegle
                tasks = [self.bus.fetch_ticker_all(sym) for sym in self.watchlist]
                await asyncio.gather(*tasks, return_exceptions=True)
                self.metrics.ticks_processed += len(self.watchlist)

                # Pobierz funding dla aktywnych futures
                for sym in self.watchlist[:12]:  # top 12
                    for ex_id in ["binanceusdm","bybit","okx"]:
                        if ex_id in self.bus._pub_exchanges:
                            fr = await self.bus.fetch_funding(ex_id, sym)
                            self.bus._funding[sym][ex_id] = fr
                            oi = await self.bus.fetch_oi(ex_id, sym)
                            if oi > 0:
                                self.bus._oi_hist[sym].append(
                                    (int(time.time()*1000), oi))

            except Exception as e:
                log.error(f"Tick poll error: {e}")
                self.metrics.errors_total += 1

            elapsed = time.time() - t0
            await asyncio.sleep(max(0, self.cfg.tick_poll_interval - elapsed))

    # ══════════════════════════════════════════════════════════════════════════
    #  LOOP ②  SIGNAL SCAN — 7-warstwowa analiza sygnałów
    # ══════════════════════════════════════════════════════════════════════════

    async def _loop_signal_scan(self):
        log = logging.getLogger("ATE·SignalScan")
        log.info("② SignalScan loop START")
        await asyncio.sleep(30)  # poczekaj na pierwsze ticki

        while self._running:
            t0 = time.time()
            try:
                await self._run_full_scan()
            except Exception as e:
                log.error(f"Signal scan error: {e}\n{traceback.format_exc()}")
                self.metrics.errors_total += 1

            elapsed = time.time() - t0
            log.debug(f"Signal scan: {elapsed:.1f}s")
            await asyncio.sleep(max(0, self.cfg.signal_scan_interval - elapsed))

    async def _run_full_scan(self):
        """Pełny scan — analizuje każdy symbol na każdej aktywnej giełdzie."""
        log = logging.getLogger("ATE·SignalScan")
        signals: List[TradeSignal] = []

        # Zbuduj listę (exchange, symbol) do analizy
        pairs = []
        for sym in self.watchlist:
            for ex_id in self.bus._prv_exchanges:   # tylko giełdy z kluczem API
                if self.bus._is_healthy(ex_id):
                    pairs.append((ex_id, sym))

        log.info(f"🔍 Skan: {len(pairs)} par (exchange×symbol)")

        # Analizuj równolegle w grupach po 10 (throttle)
        chunk_size = 10
        for i in range(0, len(pairs), chunk_size):
            chunk = pairs[i:i+chunk_size]
            results = await asyncio.gather(
                *[self._analyze_pair(ex_id, sym) for ex_id, sym in chunk],
                return_exceptions=True
            )
            for r in results:
                if isinstance(r, TradeSignal):
                    signals.append(r)
            await asyncio.sleep(0.1)  # micro-throttle

        # Sortuj od najwyższego confidence
        signals.sort(key=lambda s: s.confidence, reverse=True)
        self.metrics.total_signals += len(signals)

        log.info(f"📊 Sygnały: {len(signals)} kandydatów z {len(self.watchlist)} symboli")

        # Spróbuj wejść w każdy (walidacja przez RiskGate)
        for sig in signals:
            await self._try_enter(sig)
            await asyncio.sleep(0.05)

    async def _analyze_pair(self, ex_id: str, symbol: str) -> Optional[TradeSignal]:
        """Analizuje jeden symbol na jednej giełdzie."""
        try:
            # Pobierz świece dla wszystkich TF równolegle
            c1h, c4h, c1d = await asyncio.gather(
                self.bus.fetch_ohlcv(ex_id, symbol, self.cfg.tf_entry,    self.cfg.ohlcv_limit),
                self.bus.fetch_ohlcv(ex_id, symbol, self.cfg.tf_primary,  self.cfg.ohlcv_limit),
                self.bus.fetch_ohlcv(ex_id, symbol, self.cfg.tf_confirmation, 200),
            )

            if len(c4h) < 60:
                return None  # za mało danych

            # Zbuforuj
            self._candles[symbol][ex_id]["1h"] = c1h
            self._candles[symbol][ex_id]["4h"] = c4h
            self._candles[symbol][ex_id]["1d"] = c1d

            # Funding + OI
            funding  = self.bus.get_aggregate_funding(symbol)
            oi_delta = self.bus.get_oi_delta(symbol)

            # Ensemble scoring
            confidence, direction, layers = EnsembleEngine.compute(
                c1h, c4h, c1d, funding, oi_delta, self.cfg
            )

            self.db.log_signal(TradeSignal(
                exchange=ex_id, symbol=symbol, direction=direction,
                confidence=confidence
            ), "SCAN")

            if direction == Direction.FLAT:
                return None
            if confidence < self.cfg.confidence_threshold:
                return None

            # Dedup — nie generuj tego samego sygnału dwa razy w krótkim czasie
            dedup_key = f"{ex_id}:{symbol}:{direction.value}"
            if dedup_key in self._recent_signals:
                return None
            self._recent_signals.append(dedup_key)

            # Oblicz ATR → SL/TP
            c4h_arr = c4h[-30:]
            h_arr = np.array([c.high  for c in c4h_arr])
            l_arr = np.array([c.low   for c in c4h_arr])
            c_arr = np.array([c.close for c in c4h_arr])
            atr_arr = TA.atr(h_arr, l_arr, c_arr, 14)
            atr = float(atr_arr[-1]) if not np.isnan(atr_arr[-1]) else c_arr[-1]*0.02

            price, n_ex = self.bus.get_aggregate_price(symbol)
            if price <= 0:
                price = c4h[-1].close  # fallback

            sl, tp = self.risk.compute_sl_tp(price, atr, direction)
            capital_pct = self.risk.size_position(confidence)

            strength = (SignalStrength.STRONG if confidence >= 0.93
                        else SignalStrength.NORMAL)

            sig = TradeSignal(
                exchange    = ex_id,
                symbol      = symbol,
                direction   = direction,
                confidence  = confidence,
                strength    = strength,
                entry_price = price,
                sl_price    = sl,
                tp_price    = tp,
                atr         = atr,
                capital_pct = capital_pct,
                layers      = layers,
            )

            log = logging.getLogger("ATE·SignalScan")
            log.info(
                f"✨ SIGNAL │ {ex_id} │ {symbol} │ {direction.value.upper()} │ "
                f"conf={confidence:.3f} │ capital={capital_pct:.1%} │ "
                f"RR={self.cfg.tp_rr:.1f}:1"
            )
            return sig

        except Exception as e:
            logging.getLogger("ATE·SignalScan").debug(f"[{ex_id}] {symbol}: {e}")
            self.metrics.errors_total += 1
            return None

    async def _try_enter(self, signal: TradeSignal):
        """Próbuje otworzyć pozycję po przejściu przez wszystkie gate'y."""
        ex_id = signal.exchange

        async with self._pos_lock:
            # 1. Circuit breakers
            # Pobierz balance
            capital = await self.bus.fetch_balance(ex_id)
            if capital <= 0:
                if self.cfg.dry_run:
                    capital = 10_000.0   # DRY RUN: symuluj 10k
                else:
                    self.log.warning(f"[{ex_id}] Brak balance — pomijam")
                    self.metrics.signals_blocked += 1
                    return

            ok, reason = self.risk.check_circuit_breakers(capital)
            if not ok:
                self.log.warning(f"🔴 Circuit Breaker: {reason}")
                self.metrics.signals_blocked += 1
                return

            # 2. Portfolio guard
            ok, reason = self.risk.can_open(signal, self.positions)
            if not ok:
                self.log.debug(f"Portfolio guard: {reason}")
                self.metrics.signals_blocked += 1
                return

            self.metrics.signals_passed += 1

            # 3. Wykonaj zlecenie
            pos = await self.executor.open_position(signal, capital)
            if pos:
                self.positions.append(pos)
                self.db.save_position(pos)
                self.db.log_signal(signal, "EXECUTED")
                self.metrics.trades_opened += 1

    # ══════════════════════════════════════════════════════════════════════════
    #  LOOP ③  POSITION MONITOR — śledzenie i zamykanie pozycji
    # ══════════════════════════════════════════════════════════════════════════

    async def _loop_position_monitor(self):
        log = logging.getLogger("ATE·Monitor")
        log.info("③ PositionMonitor loop START")

        while self._running:
            t0 = time.time()
            try:
                await self._monitor_positions()
            except Exception as e:
                log.error(f"Monitor error: {e}")
                self.metrics.errors_total += 1

            await asyncio.sleep(max(0, self.cfg.monitor_interval - (time.time()-t0)))

    async def _monitor_positions(self):
        """Sprawdza wszystkie aktywne pozycje — SL/TP/trailing/force-close."""
        active = [p for p in self.positions
                  if p.state in {PositionState.OPEN, PositionState.TRAILING}]
        if not active: return

        # Pobierz aktualne ceny równolegle
        price_tasks = {sym: self.bus.fetch_ticker_all(sym)
                       for sym in set(p.symbol for p in active)}
        await asyncio.gather(*price_tasks.values(), return_exceptions=True)

        for pos in active:
            price, n_ex = self.bus.get_aggregate_price(pos.symbol)
            if price <= 0: continue

            # Aktualizuj unrealized PnL
            if pos.direction == Direction.LONG:
                pnl_pct = (price - pos.entry_price) / pos.entry_price
            else:
                pnl_pct = (pos.entry_price - price) / pos.entry_price
            pos.unrealized_pnl = pos.capital_used * pnl_pct * pos.leverage

            # Trailing stop update
            self.risk.update_trailing(pos, price)

            # Sprawdź SL/TP
            close, reason = self.risk.should_close(pos, price)
            if close:
                async with self._pos_lock:
                    pnl = await self.executor.close_position(pos, reason, price)
                    self.risk.register_pnl(pnl)
                    self.metrics.total_pnl += pnl
                    self.metrics.daily_pnl = self.risk.daily_pnl
                    self.metrics.trades_closed += 1

                    if reason == "TP_HIT":       self.metrics.trades_tp    += 1
                    elif reason == "SL_HIT":     self.metrics.trades_sl    += 1
                    elif reason == "TRAILING":   self.metrics.trades_trail  += 1

                    self.db.save_position(pos)
            else:
                # Regularny zapis stanu
                self.db.save_position(pos)

    # ══════════════════════════════════════════════════════════════════════════
    #  LOOP ④  OHLCV REFRESH — odświeżanie cache świec
    # ══════════════════════════════════════════════════════════════════════════

    async def _loop_ohlcv_refresh(self):
        log = logging.getLogger("ATE·OHLCV")
        log.info("④ OHLCV refresh loop START")
        await asyncio.sleep(10)

        while self._running:
            t0 = time.time()
            try:
                for sym in self.watchlist:
                    for tf in [self.cfg.tf_entry, self.cfg.tf_primary, self.cfg.tf_confirmation]:
                        # Pobierz z najlepszej giełdy
                        ex_id, candles = await self.bus.fetch_ohlcv_best(sym, tf, self.cfg.ohlcv_limit)
                        if ex_id and candles:
                            self._candles[sym][ex_id][tf] = candles
                    await asyncio.sleep(0.2)  # throttle
            except Exception as e:
                log.error(f"OHLCV refresh: {e}")
                self.metrics.errors_total += 1

            await asyncio.sleep(max(0, self.cfg.ohlcv_refresh - (time.time()-t0)))

    # ══════════════════════════════════════════════════════════════════════════
    #  LOOP ⑤  DISCOVERY — auto-odkrywanie nowych par
    # ══════════════════════════════════════════════════════════════════════════

    async def _loop_discovery(self):
        log = logging.getLogger("ATE·Discovery")
        log.info("⑤ Discovery loop START")
        await asyncio.sleep(120)

        while self._running:
            try:
                if self.cfg.auto_discover_pairs:
                    new = await self.bus.discover_top_symbols(self.cfg.max_watched_symbols)
                    if new:
                        added = 0
                        for sym in new:
                            # Normalizuj do :USDT format
                            if ":USDT" not in sym and "/USDT" in sym:
                                sym = sym + ":USDT"
                            if sym not in self.watchlist:
                                self.watchlist.append(sym)
                                added += 1
                        # Przytnij do max
                        if len(self.watchlist) > self.cfg.max_watched_symbols:
                            self.watchlist = self.watchlist[:self.cfg.max_watched_symbols]
                        if added:
                            log.info(f"🔍 Dodano {added} nowych symboli, "
                                     f"łącznie: {len(self.watchlist)}")
            except Exception as e:
                log.error(f"Discovery: {e}")

            await asyncio.sleep(self.cfg.discovery_interval)

    # ══════════════════════════════════════════════════════════════════════════
    #  LOOP ⑥  HEALTH GUARD — reconnect i recovery
    # ══════════════════════════════════════════════════════════════════════════

    async def _loop_health(self):
        log = logging.getLogger("ATE·Health")
        log.info("⑥ HealthGuard loop START")

        while self._running:
            try:
                for ex_id, health in self.bus.health.items():
                    # Sprawdź czy minął backoff
                    if (health.backoff_until > 0 and
                            time.time() > health.backoff_until and
                            health.status != ExchangeStatus.HEALTHY):
                        log.info(f"[{ex_id}] 🔄 Próba wznowienia po backoffie...")
                        ok = await self.bus._load_markets(ex_id)
                        if ok:
                            health.consecutive_err = 0
                            health.backoff_until   = 0
                            health.status          = ExchangeStatus.HEALTHY
                            log.info(f"[{ex_id}] ✅ Wznowiony")
                        else:
                            # Wydłuż backoff
                            health.backoff_until = time.time() + self.cfg.reconnect_interval * 2

                    # Ping — jeśli giełda milczy >5min
                    if (health.status == ExchangeStatus.HEALTHY and
                            time.time() - health.last_success_ts > 300):
                        log.debug(f"[{ex_id}] Ping...")
                        await self.bus._load_markets(ex_id)

            except Exception as e:
                log.error(f"Health check: {e}")
                self.metrics.errors_total += 1

            await asyncio.sleep(self.cfg.health_check_interval)

    # ══════════════════════════════════════════════════════════════════════════
    #  LOOP ⑦  CONSOLE — live status render
    # ══════════════════════════════════════════════════════════════════════════

    async def _loop_console(self):
        log = logging.getLogger("ATE·Console")
        log.info("⑦ Console loop START")

        while self._running:
            try:
                self.renderer.render(self)
            except Exception as e:
                log.debug(f"Console render: {e}")
            await asyncio.sleep(self.cfg.console_interval)

    # ══════════════════════════════════════════════════════════════════════════
    #  LOOP ⑧  PERSISTENCE — zapis metryk
    # ══════════════════════════════════════════════════════════════════════════

    async def _loop_persistence(self):
        log = logging.getLogger("ATE·Persist")
        log.info("⑧ Persistence loop START")

        while self._running:
            try:
                active   = [p for p in self.positions
                            if p.state not in {PositionState.CLOSED, PositionState.ERROR}]
                closed   = [p for p in self.positions if p.state==PositionState.CLOSED]
                wins     = [p for p in closed if p.realized_pnl>0]
                wr       = len(wins)/len(closed) if closed else 0

                # Szacowana equity (zakładamy 10k start jeśli dry run)
                unrealized = sum(p.unrealized_pnl for p in active)
                equity     = 10_000 + self.metrics.total_pnl + unrealized

                self.db.log_metrics(
                    equity, self.risk.daily_pnl,
                    len(active), self.metrics.trades_closed, wr
                )
            except Exception as e:
                log.error(f"Persistence: {e}")

            await asyncio.sleep(60)

    # ══════════════════════════════════════════════════════════════════════════
    #  START / STOP
    # ══════════════════════════════════════════════════════════════════════════

    async def start(self):
        self.log.info(
            f"\n{'='*70}\n"
            f"  NEXUS PRIME — AUTONOMOUS TRADING ENGINE\n"
            f"  Tryb:     {'🔴 LIVE TRADING' if not self.cfg.dry_run else '◎ DRY RUN'}\n"
            f"  Symbole:  {len(self.watchlist)}\n"
            f"  Giełdy:   {len(self.cfg.exchange_credentials)} z kluczem + "
            f"{len(self.cfg.data_only_exchanges)} publicznych\n"
            f"  Confidence gate: {self.cfg.confidence_threshold}\n"
            f"  Max pozycji: {self.cfg.max_positions} (x{self.cfg.leverage} lev)\n"
            f"{'='*70}"
        )

        # Inicjalizuj połączenia
        await self.bus.initialize()

        if not self.bus._pub_exchanges:
            self.log.error("Brak aktywnych giełd — sprawdź połączenie z internetem")
            return

        # Pierwsze pobranie OHLCV (blokujące — potrzebne do pierwszego scanu)
        self.log.info("📊 Pierwsze pobranie świec...")
        for sym in self.watchlist[:8]:  # top 8 żeby nie blokować za długo
            for tf in [self.cfg.tf_primary, self.cfg.tf_confirmation]:
                ex_id, candles = await self.bus.fetch_ohlcv_best(sym, tf, self.cfg.ohlcv_limit)
                if ex_id and candles:
                    self._candles[sym][ex_id][tf] = candles

        self._running = True
        self.log.info("🚀 Wszystkie pętle uruchamiane...")

        # 8 pętli równoległych
        self._tasks = [
            asyncio.create_task(self._loop_tick_poll(),       name="TickPoll"),
            asyncio.create_task(self._loop_signal_scan(),     name="SignalScan"),
            asyncio.create_task(self._loop_position_monitor(),name="Monitor"),
            asyncio.create_task(self._loop_ohlcv_refresh(),   name="OHLCVRefresh"),
            asyncio.create_task(self._loop_discovery(),       name="Discovery"),
            asyncio.create_task(self._loop_health(),          name="Health"),
            asyncio.create_task(self._loop_console(),         name="Console"),
            asyncio.create_task(self._loop_persistence(),     name="Persist"),
        ]

        self.log.info(f"✅ {len(self._tasks)} pętli aktywnych — silnik działa")

    async def run_forever(self):
        """Czeka na zakończenie wszystkich tasków."""
        try:
            await asyncio.gather(*self._tasks, return_exceptions=True)
        except asyncio.CancelledError:
            pass
        finally:
            await self.stop()

    async def stop(self):
        self.log.info("🛑 Zatrzymuję silnik...")
        self._running = False

        # Anuluj wszystkie taski
        for task in self._tasks:
            if not task.done():
                task.cancel()
        with contextlib.suppress(Exception):
            await asyncio.gather(*self._tasks, return_exceptions=True)

        # Zamknij otwarte pozycje (dry run) lub zostaw (live)
        active = [p for p in self.positions
                  if p.state in {PositionState.OPEN, PositionState.TRAILING}]
        if active:
            self.log.warning(f"⚠ {len(active)} otwartych pozycji przy zatrzymaniu")
            if self.cfg.dry_run:
                for pos in active:
                    price, _ = self.bus.get_aggregate_price(pos.symbol)
                    if price > 0:
                        await self.executor.close_position(pos, "SHUTDOWN", price)
                        self.db.save_position(pos)

        await self.bus.close_all()
        self.db.conn.close()
        self.log.info("✅ Silnik zatrzymany — wszystkie modele zapisane")

    def status(self) -> dict:
        """Zwraca słownik ze stanem systemu (do REST API)."""
        active = [p for p in self.positions
                  if p.state not in {PositionState.CLOSED, PositionState.ERROR}]
        closed = [p for p in self.positions if p.state == PositionState.CLOSED]
        wins   = sum(1 for p in closed if p.realized_pnl > 0)
        return {
            "running":         self._running,
            "dry_run":         self.cfg.dry_run,
            "uptime_s":        time.time() - self.metrics.start_time,
            "exchanges": {
                ex_id: h.status.value
                for ex_id,h in self.bus.health.items()
            },
            "watchlist_size":  len(self.watchlist),
            "positions_open":  len(active),
            "positions_closed":len(closed),
            "win_rate":        wins/len(closed) if closed else 0,
            "total_pnl":       self.metrics.total_pnl,
            "daily_pnl":       self.risk.daily_pnl,
            "signals_total":   self.metrics.total_signals,
            "signals_passed":  self.metrics.signals_passed,
            "trades_opened":   self.metrics.trades_opened,
            "trades_tp":       self.metrics.trades_tp,
            "trades_sl":       self.metrics.trades_sl,
            "ticks":           self.metrics.ticks_processed,
            "errors":          self.metrics.errors_total,
        }


# ══════════════════════════════════════════════════════════════════════════════
#  OPCJONALNY REST API SERVER (FastAPI)
# ══════════════════════════════════════════════════════════════════════════════

def _make_api(engine: AutonomousTradingEngine):
    """Tworzy FastAPI app jeśli biblioteka dostępna."""
    if not fastapi_mod or not uvicorn_mod:
        return None

    from fastapi import FastAPI
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.responses import JSONResponse

    app = FastAPI(title="Nexus Prime ATE", version="1.0")
    app.add_middleware(CORSMiddleware, allow_origins=["*"],
                       allow_methods=["*"], allow_headers=["*"])

    @app.get("/status")
    async def status(): return engine.status()

    @app.get("/positions")
    async def positions():
        return [asdict(p) for p in engine.positions]

    @app.get("/watchlist")
    async def watchlist(): return engine.watchlist

    @app.post("/watchlist/add/{symbol}")
    async def add_symbol(symbol: str):
        if symbol not in engine.watchlist:
            engine.watchlist.append(symbol)
        return {"added": symbol}

    @app.post("/pause")
    async def pause():
        engine._running = False
        return {"status": "paused"}

    @app.post("/resume")
    async def resume():
        engine._running = True
        return {"status": "running"}

    @app.get("/exchanges")
    async def exchanges():
        return {ex_id: {"status": h.status.value,
                        "errors": h.consecutive_err,
                        "latency_ms": h.latency_ms}
                for ex_id, h in engine.bus.health.items()}

    return app


# ══════════════════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════

async def main():
    import argparse
    parser = argparse.ArgumentParser(
        description="NEXUS PRIME — Autonomous Trading Engine",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Przykłady:
  python autonomous_trading_engine.py                     # DRY RUN (domyślnie)
  python autonomous_trading_engine.py --live              # LIVE (wymaga kluczy API w .env)
  python autonomous_trading_engine.py --confidence 0.90  # wyższy próg sygnałów
  python autonomous_trading_engine.py --leverage 5        # niższa dźwignia
  python autonomous_trading_engine.py --symbols BTC ETH SOL  # własna lista

WAŻNE: Ustaw klucze API w zmiennych środowiskowych (.env):
  BINANCE_KEY=... BINANCE_SECRET=...
  BYBIT_KEY=...   BYBIT_SECRET=...
  OKX_KEY=...     OKX_SECRET=... OKX_PASS=...
        """
    )
    parser.add_argument("--live",       action="store_true", help="Live trading (domyślnie DRY RUN)")
    parser.add_argument("--confidence", type=float, default=0.87, help="Min confidence (domyślnie 0.87)")
    parser.add_argument("--leverage",   type=int,   default=10,   help="Dźwignia (domyślnie 10)")
    parser.add_argument("--symbols",    nargs="+",               help="Własna lista symboli")
    parser.add_argument("--capital-min",type=float, default=0.10, help="Min kapital / trade")
    parser.add_argument("--capital-max",type=float, default=0.25, help="Max kapital / trade")
    parser.add_argument("--max-pos",    type=int,   default=8,    help="Max jednoczesnych pozycji")
    parser.add_argument("--port",       type=int,   default=8765, help="REST API port")
    parser.add_argument("--no-api",     action="store_true",      help="Wyłącz REST API")
    args = parser.parse_args()

    cfg = ATEConfig(
        dry_run              = not args.live,
        confidence_threshold = args.confidence,
        leverage             = args.leverage,
        capital_min_pct      = args.capital_min,
        capital_max_pct      = args.capital_max,
        max_positions        = args.max_pos,
        api_port             = args.port,
    )

    if args.symbols:
        sym_list = []
        for s in args.symbols:
            if "/USDT" not in s: s = f"{s}/USDT"
            if ":USDT" not in s: s = f"{s}:USDT"
            sym_list.append(s)
        cfg.watchlist = sym_list
        cfg.auto_discover_pairs = False

    if args.live:
        print("\n" + "!"*60)
        print("  ⚠  TRYB LIVE TRADING AKTYWNY")
        print("  ⚠  Prawdziwy kapitał będzie używany!")
        print("  ⚠  Upewnij się że klucze API są poprawne")
        print("  ⚠  Przetestuj najpierw w DRY RUN minimum 48h")
        print("!"*60)
        confirm = input("\n  Wpisz 'LIVE' aby potwierdzić: ")
        if confirm.strip() != "LIVE":
            print("Anulowano.")
            return

    engine = AutonomousTradingEngine(cfg)

    # Graceful shutdown
    loop = asyncio.get_event_loop()
    def _shutdown(sig, frame):
        print("\n\n  🛑 Sygnał zatrzymania — zamykam...")
        asyncio.create_task(engine.stop())
    signal.signal(signal.SIGINT,  _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    # Start silnika
    await engine.start()

    # Opcjonalnie uruchom REST API w tle
    api_task = None
    if not args.no_api and fastapi_mod and uvicorn_mod:
        import uvicorn
        app = _make_api(engine)
        if app:
            config = uvicorn.Config(app, host="0.0.0.0", port=cfg.api_port,
                                    log_level="error")
            server = uvicorn.Server(config)
            api_task = asyncio.create_task(server.serve(), name="REST_API")
            log.info(f"🌐 REST API: http://localhost:{cfg.api_port}/status")

    # Uruchom silnik (blokujące do Ctrl+C)
    await engine.run_forever()

    if api_task and not api_task.done():
        api_task.cancel()


if __name__ == "__main__":
    asyncio.run(main())
