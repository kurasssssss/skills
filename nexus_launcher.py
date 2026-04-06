#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════════════════════════════╗
║                                                                                          ║
║  ███╗   ██╗███████╗██╗  ██╗██╗   ██╗███████╗    ██████╗ ██████╗ ██╗███╗   ███╗███████╗ ║
║  ████╗  ██║██╔════╝╚██╗██╔╝██║   ██║██╔════╝    ██╔══██╗██╔══██╗██║████╗ ████║██╔════╝ ║
║  ██╔██╗ ██║█████╗   ╚███╔╝ ██║   ██║███████╗    ██████╔╝██████╔╝██║██╔████╔██║█████╗   ║
║  ██║╚██╗██║██╔══╝   ██╔██╗ ██║   ██║╚════██║    ██╔═══╝ ██╔══██╗██║██║╚██╔╝██║██╔══╝   ║
║  ██║ ╚████║███████╗██╔╝ ██╗╚██████╔╝███████║    ██║     ██║  ██║██║██║ ╚═╝ ██║███████╗ ║
║  ╚═╝  ╚═══╝╚══════╝╚═╝  ╚═╝ ╚═════╝ ╚══════╝    ╚═╝     ╚═╝  ╚═╝╚═╝╚═╝     ╚═╝╚══════╝ ║
║                                                                                          ║
║  ██╗      █████╗ ██╗   ██╗███╗   ██╗ ██████╗██╗  ██╗███████╗██████╗                   ║
║  ██║     ██╔══██╗██║   ██║████╗  ██║██╔════╝██║  ██║██╔════╝██╔══██╗                  ║
║  ██║     ███████║██║   ██║██╔██╗ ██║██║     ███████║█████╗  ██████╔╝                  ║
║  ██║     ██╔══██║██║   ██║██║╚██╗██║██║     ██╔══██║██╔══╝  ██╔══██╗                  ║
║  ███████╗██║  ██║╚██████╔╝██║ ╚████║╚██████╗██║  ██║███████╗██║  ██║                  ║
║  ╚══════╝╚═╝  ╚═╝ ╚═════╝ ╚═╝  ╚═══╝ ╚═════╝╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝                  ║
║                                                                                          ║
║  NEXUS PRIME — FULL UNIVERSE TRADING LAUNCHER  v1.0                                     ║
║  "Każda para. Każda giełda. Każdy tick. Bez przerwy."                                   ║
║                                                                                          ║
║  Co robi ten skrypt:                                                                     ║
║  ① Łączy się z KAŻDĄ dostępną giełdą (15+)                                             ║
║  ② Odkrywa WSZYSTKIE dostępne pary walutowe dynamicznie                                 ║
║  ③ Rankuje pary wg score: vol × zmienność × spread × liquidność                        ║
║  ④ Przydziela wątki obserwacyjne dla każdej pary                                        ║
║  ⑤ Uruchamia 7-warstwowy engine sygnałów na każdej parze                               ║
║  ⑥ Wykonuje transakcje gdy confidence ≥ próg                                           ║
║  ⑦ Zarządza ryzykiem i pozycjami w czasie rzeczywistym                                 ║
║  ⑧ Self-heals przy błędach, reconnects przy dropout                                    ║
║                                                                                          ║
╚══════════════════════════════════════════════════════════════════════════════════════════╝

UŻYCIE:
    python nexus_launcher.py                      # DRY RUN, auto-konfiguracja
    python nexus_launcher.py --live               # LIVE (wymaga kluczy API)
    python nexus_launcher.py --top 50             # tylko top 50 par wg score
    python nexus_launcher.py --exchanges binance bybit okx
    python nexus_launcher.py --min-volume 1000000 # min 1M USDT/24h

API KEYS (zmienne środowiskowe lub plik .env):
    BINANCE_KEY / BINANCE_SECRET
    BYBIT_KEY   / BYBIT_SECRET
    OKX_KEY     / OKX_SECRET / OKX_PASS
    GATE_KEY    / GATE_SECRET
    MEXC_KEY    / MEXC_SECRET
    BITGET_KEY  / BITGET_SECRET
    KRAKEN_KEY  / KRAKEN_SECRET
"""

from __future__ import annotations

# ─── stdlib ──────────────────────────────────────────────────────────────────
import argparse
import asyncio
import collections
import contextlib
import json
import logging
import math
import os
import signal
import sqlite3
import sys
import time
import traceback
import uuid
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

# ─── third-party ─────────────────────────────────────────────────────────────
import numpy as np

try:
    import ccxt.async_support as ccxt_async
    import ccxt
except ImportError:
    print("BŁĄD: pip install ccxt")
    sys.exit(1)

# ─── opcjonalne ──────────────────────────────────────────────────────────────
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass   # bez python-dotenv — użyj env vars bezpośrednio

# ─── setup katalogów ─────────────────────────────────────────────────────────
for _d in ["logs", "launcher_state", "launcher_state/snapshots"]:
    Path(_d).mkdir(parents=True, exist_ok=True)

# ─── logging ─────────────────────────────────────────────────────────────────
_LOG_FILE = f"logs/launcher_{int(time.time())}.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(levelname)-8s │ %(name)-24s │ %(message)s",
    datefmt="%H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(_LOG_FILE, encoding="utf-8"),
    ],
)
log = logging.getLogger("LAUNCHER")
UTC = timezone.utc


# ══════════════════════════════════════════════════════════════════════════════
#  KONFIGURACJA KOMPLETNA — wszystkie giełdy
# ══════════════════════════════════════════════════════════════════════════════

# Pełna lista obsługiwanych giełd z ich właściwościami
ALL_EXCHANGE_PROFILES: Dict[str, Dict] = {

    # ── Tier 1 — największy wolumen, najniższy spread ─────────────────────────
    "binanceusdm": {
        "label":     "Binance Futures USDM",
        "tier":      1,
        "type":      "futures",
        "options":   {"defaultType": "future"},
        "env_key":   ("BINANCE_KEY",    "BINANCE_SECRET", None),
        "has_funding": True,
        "has_oi":      True,
        "rate_lim_ms": 50,
        "min_notional": 5.0,
        "fee_maker":   0.0002,
        "fee_taker":   0.0005,
    },
    "bybit": {
        "label":     "Bybit Linear Perpetual",
        "tier":      1,
        "type":      "futures",
        "options":   {"defaultType": "linear"},
        "env_key":   ("BYBIT_KEY",      "BYBIT_SECRET",   None),
        "has_funding": True,
        "has_oi":      True,
        "rate_lim_ms": 50,
        "min_notional": 1.0,
        "fee_maker":   0.0001,
        "fee_taker":   0.0006,
    },
    "okx": {
        "label":     "OKX Swap",
        "tier":      1,
        "type":      "futures",
        "options":   {"defaultType": "swap"},
        "env_key":   ("OKX_KEY",        "OKX_SECRET",     "OKX_PASS"),
        "has_funding": True,
        "has_oi":      True,
        "rate_lim_ms": 100,
        "min_notional": 1.0,
        "fee_maker":   0.0002,
        "fee_taker":   0.0005,
    },

    # ── Tier 2 — duży wolumen ────────────────────────────────────────────────
    "gate": {
        "label":     "Gate.io Futures",
        "tier":      2,
        "type":      "futures",
        "options":   {"defaultType": "future"},
        "env_key":   ("GATE_KEY",       "GATE_SECRET",    None),
        "has_funding": True,
        "has_oi":      False,
        "rate_lim_ms": 100,
        "min_notional": 1.0,
        "fee_maker":   0.0002,
        "fee_taker":   0.0005,
    },
    "mexc": {
        "label":     "MEXC Futures",
        "tier":      2,
        "type":      "futures",
        "options":   {"defaultType": "swap"},
        "env_key":   ("MEXC_KEY",       "MEXC_SECRET",    None),
        "has_funding": True,
        "has_oi":      False,
        "rate_lim_ms": 100,
        "min_notional": 1.0,
        "fee_maker":   0.0000,
        "fee_taker":   0.0006,
    },
    "bitget": {
        "label":     "Bitget Futures",
        "tier":      2,
        "type":      "futures",
        "options":   {"defaultType": "swap"},
        "env_key":   ("BITGET_KEY",     "BITGET_SECRET",  None),
        "has_funding": True,
        "has_oi":      False,
        "rate_lim_ms": 200,
        "min_notional": 5.0,
        "fee_maker":   0.0002,
        "fee_taker":   0.0006,
    },
    "bitmex": {
        "label":     "BitMEX Perpetual",
        "tier":      2,
        "type":      "futures",
        "options":   {},
        "env_key":   ("BITMEX_KEY",     "BITMEX_SECRET",  None),
        "has_funding": True,
        "has_oi":      True,
        "rate_lim_ms": 200,
        "min_notional": 1.0,
        "fee_maker":  -0.0001,
        "fee_taker":   0.0005,
    },
    "phemex": {
        "label":     "Phemex Futures",
        "tier":      2,
        "type":      "futures",
        "options":   {"defaultType": "swap"},
        "env_key":   ("PHEMEX_KEY",     "PHEMEX_SECRET",  None),
        "has_funding": True,
        "has_oi":      False,
        "rate_lim_ms": 200,
        "min_notional": 1.0,
        "fee_maker":   0.0001,
        "fee_taker":   0.0006,
    },
    "kraken": {
        "label":     "Kraken Futures",
        "tier":      2,
        "type":      "futures",
        "options":   {"defaultType": "future"},
        "env_key":   ("KRAKEN_KEY",     "KRAKEN_SECRET",  None),
        "has_funding": True,
        "has_oi":      False,
        "rate_lim_ms": 500,
        "min_notional": 1.0,
        "fee_maker":   0.0002,
        "fee_taker":   0.0005,
    },

    # ── Tier 3 — spot / alternative ──────────────────────────────────────────
    "binance": {
        "label":     "Binance Spot",
        "tier":      3,
        "type":      "spot",
        "options":   {},
        "env_key":   ("BINANCE_KEY",    "BINANCE_SECRET", None),
        "has_funding": False,
        "has_oi":      False,
        "rate_lim_ms": 50,
        "min_notional": 10.0,
        "fee_maker":   0.001,
        "fee_taker":   0.001,
    },
    "kucoin": {
        "label":     "KuCoin Spot",
        "tier":      3,
        "type":      "spot",
        "options":   {},
        "env_key":   ("KUCOIN_KEY",     "KUCOIN_SECRET",  "KUCOIN_PASS"),
        "has_funding": False,
        "has_oi":      False,
        "rate_lim_ms": 333,
        "min_notional": 0.1,
        "fee_maker":   0.001,
        "fee_taker":   0.001,
    },
    "htx": {
        "label":     "HTX (Huobi) Spot",
        "tier":      3,
        "type":      "spot",
        "options":   {},
        "env_key":   ("HTX_KEY",        "HTX_SECRET",     None),
        "has_funding": False,
        "has_oi":      False,
        "rate_lim_ms": 200,
        "min_notional": 1.0,
        "fee_maker":   0.002,
        "fee_taker":   0.002,
    },
    "bitfinex2": {
        "label":     "Bitfinex",
        "tier":      3,
        "type":      "spot",
        "options":   {},
        "env_key":   ("BITFINEX_KEY",   "BITFINEX_SECRET", None),
        "has_funding": False,
        "has_oi":      False,
        "rate_lim_ms": 1000,
        "min_notional": 25.0,
        "fee_maker":   0.001,
        "fee_taker":   0.002,
    },
    "coinex": {
        "label":     "CoinEx",
        "tier":      3,
        "type":      "spot",
        "options":   {},
        "env_key":   ("COINEX_KEY",     "COINEX_SECRET",  None),
        "has_funding": False,
        "has_oi":      False,
        "rate_lim_ms": 200,
        "min_notional": 1.0,
        "fee_maker":   0.002,
        "fee_taker":   0.002,
    },
}

# ── Parametry filtrowania par ─────────────────────────────────────────────────
PAIR_SCORE_WEIGHTS = {
    "volume_24h":   0.35,   # najważniejszy — płynność
    "volatility":   0.30,   # zmienność = okazje
    "spread_inv":   0.20,   # niski spread = tańszy handel
    "oi_ratio":     0.15,   # wysoki OI = aktywny rynek futures
}


# ══════════════════════════════════════════════════════════════════════════════
#  TYPY DANYCH
# ══════════════════════════════════════════════════════════════════════════════

class ExchangeStatus(Enum):
    INIT     = "init"
    LOADING  = "loading"
    ONLINE   = "online"
    DEGRADED = "degraded"
    OFFLINE  = "offline"
    NO_KEY   = "no_key"     # brak klucza API (tylko dane publiczne)

class Direction(Enum):
    LONG  = "long"
    SHORT = "short"
    FLAT  = "flat"

class PosState(Enum):
    OPEN     = "open"
    TRAILING = "trailing"
    CLOSED   = "closed"

@dataclass
class PairScore:
    """Ocena atrakcyjności pary walutowej."""
    symbol:       str
    exchange:     str
    score:        float   = 0.0
    volume_24h:   float   = 0.0
    volatility:   float   = 0.0
    spread_pct:   float   = 0.0
    open_interest:float   = 0.0
    last_price:   float   = 0.0
    change_24h:   float   = 0.0
    is_futures:   bool    = False
    tradeable:    bool    = False   # mamy klucz API do tej giełdy

@dataclass
class LiveCandle:
    ts: int; o: float; h: float; l: float; c: float; v: float

@dataclass
class Signal:
    id:          str   = field(default_factory=lambda: uuid.uuid4().hex[:10])
    exchange:    str   = ""
    symbol:      str   = ""
    direction:   Direction = Direction.FLAT
    confidence:  float = 0.0
    entry:       float = 0.0
    sl:          float = 0.0
    tp:          float = 0.0
    atr:         float = 0.0
    cap_pct:     float = 0.0
    ts:          int   = field(default_factory=lambda: int(time.time()*1000))

@dataclass
class Position:
    id:          str   = field(default_factory=lambda: uuid.uuid4().hex[:12])
    exchange:    str   = ""
    symbol:      str   = ""
    direction:   Direction = Direction.LONG
    entry:       float = 0.0
    sl:          float = 0.0
    tp:          float = 0.0
    trail:       Optional[float] = None
    size:        float = 0.0
    notional:    float = 0.0
    alloc_usd:   float = 0.0
    leverage:    int   = 10
    state:       PosState = PosState.OPEN
    peak:        float = 0.0
    valley:      float = float("inf")
    upnl:        float = 0.0
    rpnl:        float = 0.0
    open_ts:     int   = field(default_factory=lambda: int(time.time()*1000))
    close_ts:    Optional[int]   = None
    close_price: Optional[float] = None
    close_why:   str   = ""
    signal_id:   str   = ""
    order_id:    str   = ""


# ══════════════════════════════════════════════════════════════════════════════
#  WSKAŹNIKI TECHNICZNE (numpy, zero-dependency)
# ══════════════════════════════════════════════════════════════════════════════

class TA:
    @staticmethod
    def ema(a: np.ndarray, p: int) -> np.ndarray:
        out = np.full(len(a), np.nan)
        if len(a) < p: return out
        k = 2/(p+1); out[p-1] = a[:p].mean()
        for i in range(p, len(a)): out[i] = a[i]*k + out[i-1]*(1-k)
        return out

    @staticmethod
    def sma(a: np.ndarray, p: int) -> np.ndarray:
        out = np.full(len(a), np.nan)
        for i in range(p-1, len(a)): out[i] = a[i-p+1:i+1].mean()
        return out

    @staticmethod
    def atr(h, l, c, p=14) -> np.ndarray:
        tr = np.zeros(len(h)); tr[0] = h[0]-l[0]
        for i in range(1, len(h)):
            tr[i] = max(h[i]-l[i], abs(h[i]-c[i-1]), abs(l[i]-c[i-1]))
        return TA.ema(tr, p)

    @staticmethod
    def rsi(c, p=14) -> np.ndarray:
        d = np.diff(c)
        g = np.where(d>0,d,0.); ls = np.where(d<0,-d,0.)
        rs = np.where(TA.ema(ls,p)==0, np.inf, TA.ema(g,p)/(TA.ema(ls,p)+1e-10))
        return np.concatenate([[np.nan], 100-100/(1+rs)])

    @staticmethod
    def macd(c, f=12, s=26, sig=9):
        ml = TA.ema(c,f)-TA.ema(c,s); sl = TA.ema(ml,sig)
        return ml, sl, ml-sl

    @staticmethod
    def stoch_rsi(c, rp=14, sp=14, sk=3):
        rv = TA.rsi(c, rp); k = np.full_like(rv, np.nan)
        for i in range(sp-1, len(rv)):
            w = rv[i-sp+1:i+1]; lo,hi = np.nanmin(w), np.nanmax(w)
            k[i] = (rv[i]-lo)/(hi-lo+1e-10)*100
        return TA.sma(np.nan_to_num(k), sk)

    @staticmethod
    def bb(c, p=20, m=2.0):
        mid = TA.sma(c,p); std = np.full_like(c, np.nan)
        for i in range(p-1,len(c)): std[i]=c[i-p+1:i+1].std()
        return mid+m*std, mid, mid-m*std

    @staticmethod
    def keltner(h,l,c,p=20,m=1.5):
        mid = TA.ema(c,p); a = TA.atr(h,l,c,p)
        return mid+m*a, mid, mid-m*a

    @staticmethod
    def adx(h,l,c,p=14):
        n=len(h); dmp=np.zeros(n); dmm=np.zeros(n); tr=np.zeros(n)
        for i in range(1,n):
            hd=h[i]-h[i-1]; ld=l[i-1]-l[i]
            dmp[i]=hd if hd>ld and hd>0 else 0
            dmm[i]=ld if ld>hd and ld>0 else 0
            tr[i]=max(h[i]-l[i],abs(h[i]-c[i-1]),abs(l[i]-c[i-1]))
        a14=TA.ema(tr,p)
        dip=100*TA.ema(dmp,p)/(a14+1e-10)
        dim=100*TA.ema(dmm,p)/(a14+1e-10)
        return TA.ema(100*np.abs(dip-dim)/(dip+dim+1e-10),p), dip, dim

    @staticmethod
    def obv(c,v):
        out=np.zeros(len(c))
        for i in range(1,len(c)):
            out[i]=out[i-1]+(v[i] if c[i]>c[i-1] else -v[i] if c[i]<c[i-1] else 0)
        return out

    @staticmethod
    def williams_r(h,l,c,p=14):
        out=np.full_like(c,np.nan)
        for i in range(p-1,len(c)):
            hh=h[i-p+1:i+1].max(); ll=l[i-p+1:i+1].min()
            out[i]=-100*(hh-c[i])/(hh-ll+1e-10)
        return out

    @staticmethod
    def ichimoku_position(h,l,c):
        """Zwraca (above_cloud, tenkan_gt_kijun) — szybka wersja."""
        if len(h) < 52: return 0.5, 0.5
        def mid(a_h,a_l,n): return (a_h[-n:].max()+a_l[-n:].min())/2
        tk=mid(h,l,9); kj=mid(h,l,26)
        sa=(tk+kj)/2; sb=mid(h,l,52)
        cloud_top=max(sa,sb); cloud_bot=min(sa,sb)
        above = 1.0 if c[-1]>cloud_top else 0.0 if c[-1]<cloud_bot else 0.5
        tk_gt = 0.8 if tk>kj else 0.2
        return above, tk_gt

    @staticmethod
    def swing_bos(h,l,lb=5):
        if len(h)<lb*3: return False, False
        def ph(a): return [a[i] for i in range(lb,len(a)-lb) if a[i]==a[i-lb:i+lb+1].max()]
        def pl(a): return [a[i] for i in range(lb,len(a)-lb) if a[i]==a[i-lb:i+lb+1].min()]
        phs=ph(h); pls=pl(l)
        hh_hl = (len(phs)>=2 and phs[-1]>phs[-2]) and (len(pls)>=2 and pls[-1]>pls[-2])
        lh_ll = (len(phs)>=2 and phs[-1]<phs[-2]) and (len(pls)>=2 and pls[-1]<pls[-2])
        return hh_hl, lh_ll


# ══════════════════════════════════════════════════════════════════════════════
#  7-WARSTWOWY SIGNAL ENGINE (zoptymalizowany na szybkość)
# ══════════════════════════════════════════════════════════════════════════════

class SignalEngine:
    """
    Szybki 7-warstwowy engine sygnałów.
    Optymalizowany pod kątem równoległego przetwarzania setek par.
    """

    MIN_CANDLES = 55      # minimum świec do analizy
    CONF_GATE   = 0.87    # minimalny próg confidence
    MIN_LAYERS  = 5       # min z 7 warstw musi się zgadzać

    @staticmethod
    def _arr(candles: List[LiveCandle], attr: str) -> np.ndarray:
        return np.array([getattr(c, attr) for c in candles], dtype=float)

    @classmethod
    def score_single_tf(cls, candles: List[LiveCandle]) -> Tuple[float, int]:
        """
        Szybki score dla jednego TF.
        Zwraca (score 0-1, n_bull_layers).
        """
        if len(candles) < cls.MIN_CANDLES:
            return 0.5, 0

        c = cls._arr(candles, "c")
        h = cls._arr(candles, "h")
        l = cls._arr(candles, "l")
        v = cls._arr(candles, "v")

        parts = []

        # ── 1. Trend (EMA + ADX + Ichimoku) ──────────────────────────────────
        e20=TA.ema(c,20); e50=TA.ema(c,50); e200=TA.ema(c,200)
        if not np.isnan(e200[-1]):
            parts.append(0.90 if c[-1]>e50[-1]>e200[-1] else
                         0.10 if c[-1]<e50[-1]<e200[-1] else 0.50)
        adx,dip,dim = TA.adx(h,l,c)
        if not np.isnan(adx[-1]):
            strong = adx[-1]>25
            parts.append((0.85 if dip[-1]>dim[-1] else 0.15) if strong else 0.50)
        above_cloud, tk_kj = TA.ichimoku_position(h,l,c)
        parts.append(above_cloud); parts.append(tk_kj)

        # ── 2. Momentum (RSI + MACD + Stoch-RSI + Williams) ──────────────────
        rsi = TA.rsi(c,14)
        if not np.isnan(rsi[-1]):
            r=rsi[-1]
            parts.append(0.88 if 55<=r<=75 else 0.55 if 45<=r<55
                         else 0.32 if r>75 else 0.68 if r<30 else 0.28)
        _,_,hist = TA.macd(c)
        if not (np.isnan(hist[-1]) or np.isnan(hist[-2])):
            hp=hist[-1]>0; hr=hist[-1]>hist[-2]
            parts.append(0.92 if hp and hr else 0.68 if hp else 0.38 if hr else 0.08)
        ks = TA.stoch_rsi(c)
        if len(ks)>=2 and not np.isnan(ks[-1]):
            parts.append(0.82 if ks[-1]>50 and ks[-1]>ks[-2] else
                         0.60 if ks[-1]>50 else 0.25)
        wpr = TA.williams_r(h,l,c,14)
        if not np.isnan(wpr[-1]):
            w=wpr[-1]
            parts.append(0.83 if -50<=w<=-20 else 0.28 if w>-20 else 0.70 if w<-80 else 0.50)

        # ── 3. Volume (OBV slope + Volume spike) ──────────────────────────────
        obv = TA.obv(c,v)
        if len(obv)>=10:
            os_ = (obv[-1]-obv[-10])/(abs(obv[-10])+1e-10)
            ps_ = (c[-1]-c[-10])/(c[-10]+1e-10)
            conv = (os_>0)==(ps_>0)
            parts.append(0.88 if conv and os_>0 else 0.10 if conv and os_<0
                         else 0.78 if os_>0 else 0.22)
        if len(v)>=20:
            avg=v[-21:-1].mean(); ratio=v[-1]/(avg+1e-10)
            parts.append(0.92 if ratio>2.0 and c[-1]>c[-2] else
                         0.68 if ratio>1.5 else 0.42 if ratio<0.5 else 0.55)

        # ── 4. Structure (HH/HL + BoS) ────────────────────────────────────────
        hh_hl, lh_ll = TA.swing_bos(h, l)
        parts.append(0.88 if hh_hl else 0.05 if lh_ll else 0.50)

        # ── 5. Volatility (BB Squeeze + Keltner) ─────────────────────────────
        bbu,_,bbl = TA.bb(c,20)
        kcu,_,kcl = TA.keltner(h,l,c,20)
        if not (np.isnan(bbu[-1]) or np.isnan(kcu[-1])):
            sq_now  = bbu[-1]<kcu[-1] and bbl[-1]>kcl[-1]
            sq_prev = bbu[-2]<kcu[-2] and bbl[-2]>kcl[-2]
            if sq_prev and not sq_now:
                parts.append(0.90 if c[-1]>((bbu[-1]+bbl[-1])/2) else 0.10)
            else:
                parts.append(0.58 if sq_now else 0.55)
        if not np.isnan(kcu[-1]):
            parts.append(0.82 if c[-1]>kcu[-1] else 0.15 if c[-1]<kcl[-1] else 0.52)

        if not parts: return 0.5, 0
        score = float(np.mean(parts))
        n_bull = sum(1 for p in parts if p > 0.60)
        return score, n_bull

    @classmethod
    def evaluate(
        cls,
        c1h:  List[LiveCandle],
        c4h:  List[LiveCandle],
        c1d:  List[LiveCandle],
        funding: float = 0.0,
        oi_delta: float = 0.0,
        threshold: float = CONF_GATE,
    ) -> Optional[Signal]:
        """
        Pełna ewaluacja 7-warstwowa.
        Zwraca Signal lub None jeśli nie ma sygnału.
        """
        s1h, n1h = cls.score_single_tf(c1h)
        s4h, n4h = cls.score_single_tf(c4h)
        s1d, n1d = cls.score_single_tf(c1d)

        # Cross-TF score ważony (wyższe TF ważniejsze)
        w_score = s1h*0.25 + s4h*0.40 + s1d*0.35

        # Funding layer
        f_bull = 0.90 if funding<-0.0003 else 0.72 if funding<0 else \
                 0.52 if funding<0.0003 else 0.38 if funding<0.001 else 0.14
        f_oi   = 0.85 if oi_delta>3.0 else 0.65 if oi_delta>0.5 else \
                 0.50 if abs(oi_delta)<0.5 else 0.20 if oi_delta<-3.0 else 0.35
        fund_score = (f_bull + f_oi) / 2

        # Agreement bonus/malus
        bull_tfs = sum(1 for s in [s1h,s4h,s1d] if s>0.60)
        bear_tfs = sum(1 for s in [s1h,s4h,s1d] if s<0.40)

        if bull_tfs == 3:
            confidence = min(0.97, w_score * 1.08 * 0.85 + fund_score * 0.15)
        elif bear_tfs == 3:
            confidence = 1 - min(0.97, (1-w_score) * 1.08 * 0.85 + (1-fund_score) * 0.15)
        else:
            confidence = w_score * 0.88 + fund_score * 0.12

        # Kierunek
        if confidence >= threshold and bull_tfs >= 2:
            direction = Direction.LONG
        elif (1-confidence) >= threshold and bear_tfs >= 2:
            direction = Direction.SHORT
            confidence = 1 - confidence
        else:
            return None

        return Signal(direction=direction, confidence=confidence)


# ══════════════════════════════════════════════════════════════════════════════
#  EXCHANGE MANAGER — zarządza połączeniami
# ══════════════════════════════════════════════════════════════════════════════

@dataclass
class ExchangeConn:
    """Stan połączenia z jedną giełdą."""
    ex_id:      str
    profile:    Dict
    status:     ExchangeStatus = ExchangeStatus.INIT
    exchange:   Any  = None     # ccxt instance (publiczny)
    prv_exchange: Any = None    # ccxt instance (prywatny, z kluczem)
    markets:    Dict = field(default_factory=dict)
    error_count: int = 0
    last_ok:    float = 0.0
    backoff_until: float = 0.0
    latency_ms: float = 0.0
    n_pairs:    int = 0         # liczba dostępnych par
    has_key:    bool = False


class ExchangeManager:
    """
    Zarządza wszystkimi połączeniami z giełdami.
    Auto-init, health monitoring, reconnect.
    """

    def __init__(self, profiles: Dict[str, Dict], dry_run: bool = True):
        self.profiles  = profiles
        self.dry_run   = dry_run
        self.conns:    Dict[str, ExchangeConn] = {}
        self.log = logging.getLogger("EX·Manager")

    async def initialize_all(self):
        """Inicjalizuje wszystkie giełdy równolegle."""
        self.log.info(f"🔌 Inicjalizacja {len(self.profiles)} giełd...")
        for ex_id, profile in self.profiles.items():
            conn = ExchangeConn(ex_id=ex_id, profile=profile)
            self.conns[ex_id] = conn
            # Sprawdź klucze API
            env_key, env_secret, env_pass = profile["env_key"]
            key    = os.getenv(env_key, "")
            secret = os.getenv(env_secret, "")
            passw  = os.getenv(env_pass, "") if env_pass else ""
            conn.has_key = bool(key and secret)

        # Połącz równolegle
        tasks = [self._connect(ex_id) for ex_id in self.conns]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        online = sum(1 for r in results if r is True)
        self.log.info(f"✅ {online}/{len(self.conns)} giełd online")

    async def _connect(self, ex_id: str) -> bool:
        conn = self.conns[ex_id]
        profile = conn.profile
        conn.status = ExchangeStatus.LOADING

        try:
            # Publiczny connector
            cls = getattr(ccxt_async, ex_id, None)
            if cls is None:
                # Próbuj aliasy
                aliases = {"htx": "huobi", "bitfinex2": "bitfinex"}
                cls = getattr(ccxt_async, aliases.get(ex_id, ""), None)
            if cls is None:
                self.log.warning(f"[{ex_id}] Nie znaleziono klasy ccxt")
                conn.status = ExchangeStatus.OFFLINE
                return False

            pub_params = {
                "enableRateLimit": True,
                "timeout": 12_000,
                **profile.get("options", {})
            }
            conn.exchange = cls(pub_params)

            # Prywatny connector (jeśli mamy klucze)
            if conn.has_key and not self.dry_run:
                env_key, env_secret, env_pass = profile["env_key"]
                prv_params = {
                    "apiKey":  os.getenv(env_key, ""),
                    "secret":  os.getenv(env_secret, ""),
                    "enableRateLimit": True,
                    "timeout": 15_000,
                    **profile.get("options", {})
                }
                if env_pass:
                    prv_params["password"] = os.getenv(env_pass, "")
                conn.prv_exchange = cls(prv_params)
                self.log.info(f"[{ex_id}] 🔑 Klucz API aktywny")

            # Załaduj markety
            t0 = time.time()
            markets = await asyncio.wait_for(conn.exchange.load_markets(), timeout=20)
            conn.markets   = markets
            conn.n_pairs   = len(markets)
            conn.latency_ms= (time.time()-t0)*1000
            conn.last_ok   = time.time()
            conn.status    = ExchangeStatus.ONLINE if conn.has_key else ExchangeStatus.NO_KEY
            self.log.info(
                f"[{ex_id}] ✅ {conn.n_pairs} par │ "
                f"{conn.latency_ms:.0f}ms │ "
                f"{'🔑' if conn.has_key else '👁 obs'}"
            )
            return True

        except asyncio.TimeoutError:
            self.log.warning(f"[{ex_id}] Timeout ładowania")
            conn.status = ExchangeStatus.OFFLINE
        except Exception as e:
            self.log.warning(f"[{ex_id}] Init error: {str(e)[:80]}")
            conn.status = ExchangeStatus.OFFLINE

        return False

    def online(self) -> List[ExchangeConn]:
        return [c for c in self.conns.values()
                if c.status in {ExchangeStatus.ONLINE,
                                ExchangeStatus.NO_KEY,
                                ExchangeStatus.DEGRADED}
                and time.time() > c.backoff_until]

    def tradeable(self) -> List[ExchangeConn]:
        return [c for c in self.online() if c.has_key or self.dry_run]

    async def _safe(self, conn: ExchangeConn, coro, fallback=None):
        if time.time() < conn.backoff_until:
            return fallback
        try:
            result = await asyncio.wait_for(coro, timeout=10)
            conn.error_count = 0
            conn.last_ok     = time.time()
            return result
        except asyncio.TimeoutError:
            conn.error_count += 1
        except ccxt_async.NetworkError:
            conn.error_count += 1
        except Exception as e:
            conn.error_count += 1
            self.log.debug(f"[{conn.ex_id}] {str(e)[:60]}")

        if conn.error_count >= 5:
            backoff = min(300, 2 ** conn.error_count)
            conn.backoff_until = time.time() + backoff
            conn.status = ExchangeStatus.DEGRADED
            self.log.warning(f"[{conn.ex_id}] Backoff {backoff:.0f}s ({conn.error_count} errors)")
        return fallback

    async def fetch_tickers(self, conn: ExchangeConn) -> Dict:
        """Pobiera ALL tickers naraz (jeden request)."""
        return await self._safe(conn, conn.exchange.fetch_tickers(), {})

    async def fetch_ohlcv(self, conn: ExchangeConn, symbol: str,
                           tf: str, limit: int = 300) -> List:
        sym = self._resolve(conn, symbol)
        if not sym: return []
        return await self._safe(conn, conn.exchange.fetch_ohlcv(sym, tf, limit=limit), [])

    async def fetch_funding(self, conn: ExchangeConn, symbol: str) -> float:
        if not conn.profile.get("has_funding"): return 0.0
        sym = self._resolve(conn, symbol)
        if not sym or not hasattr(conn.exchange, "fetch_funding_rate"): return 0.0
        fr = await self._safe(conn, conn.exchange.fetch_funding_rate(sym), {})
        return float(fr.get("fundingRate", 0.0)) if fr else 0.0

    async def fetch_oi(self, conn: ExchangeConn, symbol: str) -> float:
        if not conn.profile.get("has_oi"): return 0.0
        sym = self._resolve(conn, symbol)
        if not sym or not hasattr(conn.exchange, "fetch_open_interest"): return 0.0
        oi = await self._safe(conn, conn.exchange.fetch_open_interest(sym), {})
        if not oi: return 0.0
        return float(oi.get("openInterestValue") or oi.get("openInterest") or 0.0)

    async def fetch_balance(self, conn: ExchangeConn) -> float:
        ex = conn.prv_exchange or conn.exchange
        try:
            bal = await asyncio.wait_for(ex.fetch_balance({"type":"future"}), timeout=10)
            for k in ["USDT","USD","BUSD"]:
                if k in bal.get("free",{}): return float(bal["free"][k])
        except Exception: pass
        return 0.0

    async def place_order(self, conn: ExchangeConn, symbol: str, side: str,
                           size: float, order_type: str = "market",
                           params: Dict = None) -> Optional[Dict]:
        ex = conn.prv_exchange
        if not ex: return None
        sym = self._resolve(conn, symbol)
        if not sym: return None
        try:
            return await asyncio.wait_for(
                ex.create_order(sym, order_type, side, size, params=params or {}),
                timeout=15
            )
        except ccxt_async.InsufficientFunds:
            self.log.error(f"[{conn.ex_id}] Insufficient funds: {symbol}")
        except ccxt_async.InvalidOrder as e:
            self.log.error(f"[{conn.ex_id}] InvalidOrder: {e}")
        except Exception as e:
            self.log.error(f"[{conn.ex_id}] Order error: {e}")
        return None

    async def set_leverage(self, conn: ExchangeConn, symbol: str, lev: int):
        ex = conn.prv_exchange or conn.exchange
        sym = self._resolve(conn, symbol)
        if not sym: return
        with contextlib.suppress(Exception):
            await asyncio.wait_for(ex.set_leverage(lev, sym), timeout=8)

    def _resolve(self, conn: ExchangeConn, symbol: str) -> Optional[str]:
        if symbol in conn.markets: return symbol
        for v in [symbol.split(":")[0], symbol.replace(":USDT",""), symbol+"T"]:
            if v in conn.markets: return v
        return None

    async def close_all(self):
        for conn in self.conns.values():
            for ex in [conn.exchange, conn.prv_exchange]:
                if ex:
                    with contextlib.suppress(Exception):
                        await ex.close()


# ══════════════════════════════════════════════════════════════════════════════
#  PAIR UNIVERSE — odkrywanie i rankowanie wszystkich par
# ══════════════════════════════════════════════════════════════════════════════

class PairUniverse:
    """
    Odkrywa i rankuje WSZYSTKIE dostępne pary walutowe na wszystkich giełdach.
    Używa wieloetapowego scoringu: volume × zmienność × spread × OI.
    """

    def __init__(self, ex_mgr: ExchangeManager):
        self.ex_mgr = ex_mgr
        self.log    = logging.getLogger("PairUniverse")
        # Ranking par: {(exchange, symbol): PairScore}
        self.scores: Dict[Tuple, PairScore] = {}
        # Agregat — najlepsza giełda per symbol
        self.best_per_symbol: Dict[str, PairScore] = {}
        self.last_refresh = 0.0

    async def discover_and_rank(
        self,
        min_volume:   float = 500_000,   # min 500k USDT/24h
        min_change:   float = 0.5,        # min 0.5% zmienność 24h
        top_n:        int   = 200,        # max par do obserwowania
        usdt_only:    bool  = True,       # tylko pary USDT
    ) -> List[PairScore]:
        """
        Pobiera tickers ze wszystkich giełd równolegle,
        oblicza score i zwraca posortowaną listę.
        """
        self.log.info("🔍 Odkrywanie wszystkich par walutowych...")
        t0 = time.time()

        # Pobierz all tickers ze wszystkich giełd równolegle
        tasks = [(conn, self.ex_mgr.fetch_tickers(conn))
                 for conn in self.ex_mgr.online()]
        results = await asyncio.gather(*[t[1] for t in tasks], return_exceptions=True)

        all_scores: List[PairScore] = []
        total_symbols = 0

        for (conn, _), result in zip(tasks, results):
            if isinstance(result, Exception) or not result:
                continue

            ex_id = conn.ex_id
            is_futures = conn.profile.get("type") == "futures"
            tradeable  = conn.has_key or self.ex_mgr.dry_run

            for symbol, ticker in result.items():
                # Filtr walutowy
                if usdt_only and "USDT" not in symbol:
                    continue
                # Pomiń pary ze zbyt małym wolumenem
                vol = float(ticker.get("quoteVolume") or
                            ticker.get("baseVolume", 0) or 0)
                if vol < min_volume:
                    continue

                price  = float(ticker.get("last") or ticker.get("close") or 0)
                if price <= 0: continue

                bid    = float(ticker.get("bid")  or price)
                ask    = float(ticker.get("ask")  or price)
                change = abs(float(ticker.get("percentage") or 0))
                spread_pct = (ask-bid)/price*100 if price>0 else 99

                if change < min_change: continue
                if spread_pct > 2.0:   continue  # za szeroki spread

                total_symbols += 1

                # Oblicz score komponentowy
                vol_norm     = min(1.0, math.log10(max(vol,1)) / math.log10(5e9))
                vol_20m      = 1.0 if vol >= 20_000_000 else vol/20_000_000
                chg_norm     = min(1.0, change / 10.0)
                spread_inv   = max(0, 1.0 - spread_pct / 2.0)
                oi_bonus     = 0.1 if is_futures else 0.0

                score = (
                    vol_norm    * PAIR_SCORE_WEIGHTS["volume_24h"] +
                    chg_norm    * PAIR_SCORE_WEIGHTS["volatility"] +
                    spread_inv  * PAIR_SCORE_WEIGHTS["spread_inv"] +
                    oi_bonus    * PAIR_SCORE_WEIGHTS["oi_ratio"]
                )

                ps = PairScore(
                    symbol       = symbol,
                    exchange     = ex_id,
                    score        = round(score, 4),
                    volume_24h   = vol,
                    volatility   = change,
                    spread_pct   = spread_pct,
                    last_price   = price,
                    change_24h   = float(ticker.get("percentage") or 0),
                    is_futures   = is_futures,
                    tradeable    = tradeable,
                )
                all_scores.append(ps)
                self.scores[(ex_id, symbol)] = ps

        # Sortuj globalnie po score
        all_scores.sort(key=lambda x: x.score, reverse=True)

        # Ogranicz do top_n
        top_scores = all_scores[:top_n]

        # Zaktualizuj best_per_symbol
        self.best_per_symbol.clear()
        for ps in all_scores:
            # Normalizuj klucz symbolu (usuń :USDT suffix dla porównania)
            base = ps.symbol.split(":")[0]
            if base not in self.best_per_symbol or \
               ps.score > self.best_per_symbol[base].score:
                self.best_per_symbol[base] = ps

        elapsed = time.time() - t0
        self.last_refresh = time.time()

        self.log.info(
            f"✅ Odkryto {total_symbols:,} par ze wszystkich giełd │ "
            f"Top {len(top_scores)} po filtracji │ {elapsed:.1f}s"
        )
        self._log_top(top_scores[:10])
        return top_scores

    def _log_top(self, scores: List[PairScore]):
        self.log.info("─── TOP 10 PAR WEDŁUG SCORE ───────────────────────────────")
        for i, ps in enumerate(scores[:10], 1):
            tr = "🔑" if ps.tradeable else "👁"
            ft = "F" if ps.is_futures else "S"
            self.log.info(
                f"  {i:>2}. {ps.symbol:<22} {ps.exchange:<14} "
                f"score={ps.score:.3f} vol=${ps.volume_24h/1e6:.1f}M "
                f"chg={ps.volatility:+.1f}% [{ft}{tr}]"
            )
        self.log.info("───────────────────────────────────────────────────────────")


# ══════════════════════════════════════════════════════════════════════════════
#  RISK MANAGER
# ══════════════════════════════════════════════════════════════════════════════

class RiskManager:
    def __init__(self, leverage=10, cap_min=0.05, cap_max=0.20,
                 sl_atr=1.8, tp_rr=2.5, trail_act=1.5, trail_atr=1.2,
                 max_pos=10, max_per_ex=3, daily_loss=0.04, max_dd=0.12):
        self.leverage  = leverage
        self.cap_min   = cap_min; self.cap_max = cap_max
        self.sl_atr    = sl_atr;  self.tp_rr   = tp_rr
        self.trail_act = trail_act; self.trail_atr = trail_atr
        self.max_pos   = max_pos;  self.max_per_ex = max_per_ex
        self.daily_loss= daily_loss; self.max_dd = max_dd
        self.daily_pnl = 0.0; self.peak_cap = 0.0
        self._day_ts   = time.time()

    def _reset_day(self):
        if time.time()-self._day_ts >= 86400:
            self.daily_pnl = 0.0; self._day_ts = time.time()

    def circuit_ok(self, capital: float) -> Tuple[bool, str]:
        self._reset_day()
        if self.daily_pnl < -capital*self.daily_loss:
            return False, f"Daily loss {self.daily_pnl:.2f}$"
        if self.peak_cap > 0:
            dd = (self.peak_cap-capital)/self.peak_cap
            if dd > self.max_dd:
                return False, f"Max DD {dd:.1%}"
        self.peak_cap = max(self.peak_cap, capital)
        return True, "OK"

    def can_open(self, positions: List[Position], ex_id: str, symbol: str) -> Tuple[bool,str]:
        active = [p for p in positions if p.state != PosState.CLOSED]
        if len(active) >= self.max_pos: return False, "Max global"
        ex_cnt = sum(1 for p in active if p.exchange == ex_id)
        if ex_cnt >= self.max_per_ex: return False, f"Max per {ex_id}"
        dupl = any(p.symbol==symbol and p.exchange==ex_id for p in active)
        if dupl: return False, "Duplikat"
        return True, "OK"

    def size(self, confidence: float) -> float:
        ratio = (confidence-0.87)/max(0.10, 0.97-0.87)
        return round(self.cap_min + ratio*(self.cap_max-self.cap_min), 4)

    def sl_tp(self, entry: float, atr: float, direction: Direction) -> Tuple[float,float]:
        sd = atr*self.sl_atr; td = sd*self.tp_rr
        if direction == Direction.LONG: return entry-sd, entry+td
        return entry+sd, entry-td

    def update_trail(self, pos: Position, price: float) -> bool:
        """Zwraca True jeśli trailing stop zaktualizowany."""
        if pos.direction == Direction.LONG:
            pos.peak = max(pos.peak, price)
            profit = pos.peak - pos.entry
            sl_dist = pos.entry - pos.sl
            if profit >= sl_dist * self.trail_act:
                atr_d = sl_dist / self.sl_atr
                new_t = pos.peak - atr_d * self.trail_atr
                if pos.trail is None or new_t > pos.trail:
                    pos.trail = new_t; pos.state = PosState.TRAILING
                    return True
        else:
            pos.valley = min(pos.valley, price)
            profit = pos.entry - pos.valley
            sl_dist = pos.sl - pos.entry
            if profit >= sl_dist * self.trail_act:
                atr_d = sl_dist / self.sl_atr
                new_t = pos.valley + atr_d * self.trail_atr
                if pos.trail is None or new_t < pos.trail:
                    pos.trail = new_t; pos.state = PosState.TRAILING
                    return True
        return False

    def should_close(self, pos: Position, price: float) -> Tuple[bool, str]:
        if pos.direction == Direction.LONG:
            if price <= pos.sl: return True, "SL"
            if price >= pos.tp: return True, "TP"
            if pos.trail and price <= pos.trail: return True, "TRAIL"
        else:
            if price >= pos.sl: return True, "SL"
            if price <= pos.tp: return True, "TP"
            if pos.trail and price >= pos.trail: return True, "TRAIL"
        return False, ""

    def register_pnl(self, pnl: float): self.daily_pnl += pnl


# ══════════════════════════════════════════════════════════════════════════════
#  DATABASE
# ══════════════════════════════════════════════════════════════════════════════

class DB:
    def __init__(self, path="launcher_state/nexus.db"):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.executescript("""
        CREATE TABLE IF NOT EXISTS positions (
            id TEXT PRIMARY KEY, exchange TEXT, symbol TEXT, direction TEXT,
            entry REAL, sl REAL, tp REAL, trail REAL, size REAL,
            alloc_usd REAL, leverage INT, state TEXT,
            upnl REAL, rpnl REAL, open_ts INT, close_ts INT,
            close_price REAL, close_why TEXT, signal_id TEXT, order_id TEXT
        );
        CREATE TABLE IF NOT EXISTS signals (
            id TEXT PRIMARY KEY, exchange TEXT, symbol TEXT,
            direction TEXT, confidence REAL, entry REAL, sl REAL, tp REAL,
            cap_pct REAL, ts INT, action TEXT
        );
        CREATE TABLE IF NOT EXISTS pair_scores (
            ts INT, exchange TEXT, symbol TEXT, score REAL,
            volume_24h REAL, volatility REAL, spread_pct REAL
        );
        CREATE TABLE IF NOT EXISTS metrics (
            ts INT, n_exchanges INT, n_pairs INT, n_open INT,
            n_closed INT, total_pnl REAL, daily_pnl REAL, win_rate REAL
        );
        """)
        self.conn.commit()

    def save_pos(self, p: Position):
        self.conn.execute("""INSERT OR REPLACE INTO positions VALUES
            (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", (
            p.id, p.exchange, p.symbol, p.direction.value,
            p.entry, p.sl, p.tp, p.trail, p.size, p.alloc_usd,
            p.leverage, p.state.value, p.upnl, p.rpnl,
            p.open_ts, p.close_ts, p.close_price, p.close_why,
            p.signal_id, p.order_id
        )); self.conn.commit()

    def log_signal(self, s: Signal, action: str):
        self.conn.execute("""INSERT OR REPLACE INTO signals VALUES
            (?,?,?,?,?,?,?,?,?,?,?)""", (
            s.id, s.exchange, s.symbol, s.direction.value,
            s.confidence, s.entry, s.sl, s.tp, s.cap_pct, s.ts, action
        )); self.conn.commit()

    def log_metrics(self, **kw):
        self.conn.execute(
            "INSERT INTO metrics VALUES (?,?,?,?,?,?,?,?)",
            (int(time.time()*1000), kw.get("n_ex",0), kw.get("n_pairs",0),
             kw.get("n_open",0), kw.get("n_closed",0), kw.get("total_pnl",0),
             kw.get("daily_pnl",0), kw.get("win_rate",0))
        ); self.conn.commit()


# ══════════════════════════════════════════════════════════════════════════════
#  LIVE CONSOLE — terminal render
# ══════════════════════════════════════════════════════════════════════════════

class LiveConsole:
    C  = "\033[96m";  G  = "\033[92m"; Y  = "\033[93m"
    R  = "\033[91m";  D  = "\033[2m";  B  = "\033[1m"
    W  = "\033[97m";  GD = "\033[33m"; RS = "\033[0m"

    def render(self, launcher: "NexusLauncher"):
        C=self.C; G=self.G; Y=self.Y; R=self.R
        D=self.D; B=self.B; W=self.W; GD=self.GD; RS=self.RS

        ex_online  = len([c for c in launcher.ex_mgr.online()])
        ex_total   = len(launcher.ex_mgr.conns)
        ex_trade   = len([c for c in launcher.ex_mgr.tradeable()])
        n_pairs    = len(launcher.watched_pairs)
        active_pos = [p for p in launcher.positions if p.state!=PosState.CLOSED]
        closed_pos = [p for p in launcher.positions if p.state==PosState.CLOSED]
        wins       = sum(1 for p in closed_pos if p.rpnl>0)
        wr         = wins/len(closed_pos) if closed_pos else 0.0
        total_pnl  = sum(p.rpnl for p in closed_pos)
        unrealized = sum(p.upnl for p in active_pos)
        uptime     = time.time()-launcher._start_ts
        uh,um,us   = int(uptime//3600), int((uptime%3600)//60), int(uptime%60)

        mode = f"{R}{B}⚡ LIVE{RS}" if not launcher.dry_run else f"{Y}◎ DRY RUN{RS}"

        print(f"\n{C}{B}{'═'*80}{RS}")
        print(
            f"  {W}{B}NEXUS PRIME — FULL UNIVERSE LAUNCHER{RS}  {mode}  "
            f"{D}│ ⏱ {uh:02d}:{um:02d}:{us:02d}{RS}"
        )
        print(f"{C}{'─'*80}{RS}")

        # Giełdy
        ex_col = G if ex_online==ex_total else Y if ex_online>0 else R
        print(
            f"  Giełdy: {ex_col}{ex_online}/{ex_total} online{RS}  "
            f"│  Handlowe: {G if ex_trade>0 else D}{ex_trade}{RS}  "
            f"│  Obserwowane pary: {C}{n_pairs:,}{RS}  "
            f"│  Skany: {launcher._scans:,}"
        )

        # Pozycje i PnL
        pnl_c  = G if total_pnl>=0 else R
        dpnl_c = G if launcher.risk.daily_pnl>=0 else R
        unr_c  = G if unrealized>=0 else R
        print(
            f"  Pozycje: {C}{len(active_pos)}/{launcher.risk.max_pos}{RS} otwarte  "
            f"│  Zamknięte: {len(closed_pos)}  "
            f"│  WR: {G if wr>=0.5 else R}{wr:.1%}{RS}"
        )
        print(
            f"  PnL Total: {pnl_c}{total_pnl:+.2f}${RS}  "
            f"│  Dzienny: {dpnl_c}{launcher.risk.daily_pnl:+.2f}${RS}  "
            f"│  Unrealized: {unr_c}{unrealized:+.2f}${RS}"
        )
        print(
            f"  Sygnały: {launcher._signals_gen:,} wygenerowanych  "
            f"│  Wejścia: {launcher._entries:,}  "
            f"│  TP: {G}{launcher._tp_count}{RS}  "
            f"│  SL: {R}{launcher._sl_count}{RS}  "
            f"│  Błędy: {R if launcher._errors>0 else D}{launcher._errors}{RS}"
        )

        # Top pary (jeśli mamy scores)
        if launcher.universe.scores:
            top5 = sorted(launcher.universe.scores.values(),
                          key=lambda x: x.score, reverse=True)[:5]
            print(f"\n  {D}TOP 5 PAR:{RS}")
            for ps in top5:
                tr = "🔑" if ps.tradeable else "👁"
                chg_c = G if ps.change_24h>=0 else R
                print(
                    f"  {D}│{RS} {W}{ps.symbol:<22}{RS} "
                    f"{ps.exchange:<14} score={GD}{ps.score:.3f}{RS} "
                    f"vol=${D}{ps.volume_24h/1e6:.1f}M{RS} "
                    f"chg={chg_c}{ps.change_24h:+.1f}%{RS} {tr}"
                )

        # Aktywne pozycje
        if active_pos:
            print(f"\n  {D}POZYCJE OTWARTE:{RS}")
            print(f"  {D}{'Exchange':<12} {'Symbol':<22} {'Dir':>5} "
                  f"{'Entry':>10} {'Curr':>10} {'PnL$':>9} {'State'}{RS}")
            for pos in active_pos[:6]:
                # szacujemy bieżącą cenę z ostatnich tickerów
                price = launcher._last_prices.get(f"{pos.exchange}:{pos.symbol}", pos.entry)
                if pos.direction == Direction.LONG:
                    pnl = (price-pos.entry)/pos.entry * pos.alloc_usd * pos.leverage
                else:
                    pnl = (pos.entry-price)/pos.entry * pos.alloc_usd * pos.leverage
                pc = G if pnl>=0 else R
                dc = G if pos.direction==Direction.LONG else R
                tl = "📍" if pos.trail else ""
                print(
                    f"  {pos.exchange:<12} {pos.symbol:<22} "
                    f"{dc}{pos.direction.value.upper():>5}{RS} "
                    f"{pos.entry:>10.4f} {price:>10.4f} "
                    f"{pc}{pnl:>+9.2f}{RS} {pos.state.value}{tl}"
                )

        # Stan giełd
        print(f"\n  {D}GIEŁDY:{RS}")
        for conn in list(launcher.ex_mgr.conns.values())[:8]:
            s = conn.status
            sc = G if s==ExchangeStatus.ONLINE else \
                 C if s==ExchangeStatus.NO_KEY else \
                 Y if s==ExchangeStatus.DEGRADED else R
            bp = f" [backoff {conn.backoff_until-time.time():.0f}s]" \
                 if conn.backoff_until > time.time() else ""
            print(
                f"  {D}│{RS} {sc}{conn.ex_id:<16}{RS} "
                f"{s.value:<10} {conn.n_pairs:>5} par "
                f"{conn.latency_ms:>6.0f}ms{bp}"
            )

        print(f"{C}{B}{'═'*80}{RS}\n")


# ══════════════════════════════════════════════════════════════════════════════
#  NEXUS LAUNCHER — główny orchestrator
# ══════════════════════════════════════════════════════════════════════════════

class NexusLauncher:
    """
    Centralny orchestrator systemu.
    Zarządza 9 równoległymi pętlami asynchronicznymi.
    """

    def __init__(self, cfg: Dict):
        self.cfg      = cfg
        self.dry_run  = cfg.get("dry_run", True)
        self.log      = logging.getLogger("LAUNCHER")
        self._start_ts= time.time()
        self._running = False
        self._tasks:  List = []

        # Komponenty
        profiles = {k: v for k,v in ALL_EXCHANGE_PROFILES.items()
                    if k in cfg.get("exchanges", list(ALL_EXCHANGE_PROFILES.keys()))}
        self.ex_mgr   = ExchangeManager(profiles, dry_run=self.dry_run)
        self.universe = PairUniverse(self.ex_mgr)
        self.risk     = RiskManager(
            leverage  = cfg.get("leverage", 10),
            cap_min   = cfg.get("capital_min", 0.05),
            cap_max   = cfg.get("capital_max", 0.20),
            sl_atr    = cfg.get("sl_atr", 1.8),
            tp_rr     = cfg.get("tp_rr", 2.5),
            max_pos   = cfg.get("max_positions", 10),
            max_per_ex= cfg.get("max_per_exchange", 3),
            daily_loss= cfg.get("daily_loss_limit", 0.04),
            max_dd    = cfg.get("max_drawdown", 0.12),
        )
        self.db       = DB(cfg.get("db_path", "launcher_state/nexus.db"))
        self.console  = LiveConsole()

        # State
        self.positions:     List[Position] = []
        self.watched_pairs: List[PairScore] = []   # ranked pair list
        self._pos_lock  = asyncio.Lock()
        self._last_prices: Dict[str, float] = {}   # "ex:sym" → price
        self._ohlcv_cache: Dict[str, Dict[str, List[LiveCandle]]] = \
            defaultdict(dict)   # "ex:sym" → {"4h": [...]}

        # Metryki
        self._scans       = 0
        self._signals_gen = 0
        self._entries     = 0
        self._tp_count    = 0
        self._sl_count    = 0
        self._errors      = 0

        # Config
        self.conf_threshold = cfg.get("confidence_threshold", 0.87)
        self.min_volume     = cfg.get("min_volume", 500_000)
        self.top_n_pairs    = cfg.get("top_pairs", 100)
        self.scan_interval  = cfg.get("scan_interval", 900)
        self.tick_interval  = cfg.get("tick_interval", 15)
        self.monitor_interval = cfg.get("monitor_interval", 30)

    # ══════════════════════════════════════════════════════════════════════════
    #  ① UNIVERSE REFRESH — odkrywanie i ranking par
    # ══════════════════════════════════════════════════════════════════════════

    async def _loop_universe(self):
        log = logging.getLogger("LOOP·Universe")
        log.info("① Universe loop START")
        # Pierwsze odkrycie od razu
        await self._refresh_universe()

        while self._running:
            await asyncio.sleep(3600)   # co godzinę
            await self._refresh_universe()

    async def _refresh_universe(self):
        log = logging.getLogger("LOOP·Universe")
        try:
            pairs = await self.universe.discover_and_rank(
                min_volume = self.min_volume,
                top_n      = self.top_n_pairs,
            )
            self.watched_pairs = pairs
            log.info(f"🌐 Obserwujemy {len(pairs)} par walutowych")

            # Zapisz scores do DB
            ts = int(time.time()*1000)
            score_data = [
                (ts, ps.exchange, ps.symbol, ps.score,
                 ps.volume_24h, ps.volatility, ps.spread_pct)
                for ps in pairs[:50]
            ]
            self.db.conn.executemany(
                "INSERT INTO pair_scores VALUES (?,?,?,?,?,?,?)",
                score_data
            )
            self.db.conn.commit()
        except Exception as e:
            log.error(f"Universe refresh: {e}")
            self._errors += 1

    # ══════════════════════════════════════════════════════════════════════════
    #  ② TICK POLL — live ceny ze wszystkich giełd
    # ══════════════════════════════════════════════════════════════════════════

    async def _loop_ticks(self):
        log = logging.getLogger("LOOP·Ticks")
        log.info("② TickPoll loop START")
        await asyncio.sleep(10)

        while self._running:
            t0 = time.time()
            try:
                # Pobierz all-tickers ze wszystkich giełd równolegle
                conns  = self.ex_mgr.online()
                tasks  = [(c, self.ex_mgr.fetch_tickers(c)) for c in conns]
                results= await asyncio.gather(*[t[1] for t in tasks],
                                              return_exceptions=True)

                for (conn,_), result in zip(tasks, results):
                    if isinstance(result, Exception) or not result: continue
                    for sym, ticker in result.items():
                        price = float(ticker.get("last") or
                                      ticker.get("close") or 0)
                        if price > 0:
                            self._last_prices[f"{conn.ex_id}:{sym}"] = price

            except Exception as e:
                log.error(f"Tick poll: {e}")
                self._errors += 1

            elapsed = time.time()-t0
            await asyncio.sleep(max(0, self.tick_interval - elapsed))

    # ══════════════════════════════════════════════════════════════════════════
    #  ③ OHLCV REFRESH — świece dla sygnałów
    # ══════════════════════════════════════════════════════════════════════════

    async def _loop_ohlcv(self):
        log = logging.getLogger("LOOP·OHLCV")
        log.info("③ OHLCV refresh loop START")
        await asyncio.sleep(20)

        # Kolejka par do pobrania (by nie zapychać jednorazowo)
        while self._running:
            pairs_to_fetch = self.watched_pairs[:self.top_n_pairs]
            if not pairs_to_fetch:
                await asyncio.sleep(30)
                continue

            for ps in pairs_to_fetch:
                if not self._running: break
                conn = self.ex_mgr.conns.get(ps.exchange)
                if not conn or conn.status == ExchangeStatus.OFFLINE:
                    continue
                try:
                    key = f"{ps.exchange}:{ps.symbol}"
                    # Pobierz 4h i 1d równolegle
                    raw4h, raw1d, raw1h = await asyncio.gather(
                        self.ex_mgr.fetch_ohlcv(conn, ps.symbol, "4h", 200),
                        self.ex_mgr.fetch_ohlcv(conn, ps.symbol, "1d", 100),
                        self.ex_mgr.fetch_ohlcv(conn, ps.symbol, "1h", 200),
                        return_exceptions=True,
                    )
                    def to_candles(raw):
                        if not raw or isinstance(raw, Exception): return []
                        return [LiveCandle(r[0],r[1],r[2],r[3],r[4],r[5]) for r in raw]

                    c4h = to_candles(raw4h)
                    c1d = to_candles(raw1d)
                    c1h = to_candles(raw1h)

                    if len(c4h) >= 55:
                        self._ohlcv_cache[key]["4h"] = c4h
                        self._ohlcv_cache[key]["1d"] = c1d
                        self._ohlcv_cache[key]["1h"] = c1h

                except Exception as e:
                    log.debug(f"OHLCV {ps.symbol}: {e}")
                    self._errors += 1

                await asyncio.sleep(0.15)  # throttle między parami

            # Czekaj przed kolejnym pełnym cyklem
            await asyncio.sleep(300)  # 5 minut

    # ══════════════════════════════════════════════════════════════════════════
    #  ④ SIGNAL SCAN — 7-warstwowa analiza sygnałów
    # ══════════════════════════════════════════════════════════════════════════

    async def _loop_signals(self):
        log = logging.getLogger("LOOP·Signals")
        log.info("④ SignalScan loop START")
        await asyncio.sleep(60)  # poczekaj na pierwsze OHLCV

        while self._running:
            t0 = time.time()
            try:
                signals = await self._run_signal_scan()
                self._scans += 1

                # Próbuj wejść w każdy sygnał
                for sig in signals:
                    if not self._running: break
                    await self._try_enter(sig)
                    await asyncio.sleep(0.1)

            except Exception as e:
                log.error(f"Signal scan: {e}\n{traceback.format_exc()[:300]}")
                self._errors += 1

            elapsed = time.time()-t0
            log.info(f"Skan #{self._scans} zakończony w {elapsed:.1f}s")
            await asyncio.sleep(max(0, self.scan_interval - elapsed))

    async def _run_signal_scan(self) -> List[Signal]:
        """Analizuje wszystkie watched_pairs i zwraca sygnały."""
        signals = []
        pairs   = self.watched_pairs

        # Grupuj po 20 par i przetwarzaj asynchronicznie
        async def analyze_pair(ps: PairScore) -> Optional[Signal]:
            key = f"{ps.exchange}:{ps.symbol}"
            cache = self._ohlcv_cache.get(key, {})
            c4h = cache.get("4h", [])
            c1d = cache.get("1d", [])
            c1h = cache.get("1h", [])
            if len(c4h) < 55: return None

            # Funding rate (opcjonalnie)
            conn = self.ex_mgr.conns.get(ps.exchange)
            funding = 0.0
            if conn and conn.profile.get("has_funding"):
                with contextlib.suppress(Exception):
                    funding = await asyncio.wait_for(
                        self.ex_mgr.fetch_funding(conn, ps.symbol), timeout=3)

            sig = SignalEngine.evaluate(c1h, c4h, c1d, funding,
                                        threshold=self.conf_threshold)
            if sig is None: return None

            # Completa sygnał
            price = self._last_prices.get(key, 0)
            if price <= 0 and c4h: price = c4h[-1].c
            if price <= 0: return None

            atr_arr = TA.atr(
                np.array([x.h for x in c4h[-30:]]),
                np.array([x.l for x in c4h[-30:]]),
                np.array([x.c for x in c4h[-30:]]),
                14
            )
            atr = float(atr_arr[-1]) if not np.isnan(atr_arr[-1]) else price*0.02
            sl, tp = self.risk.sl_tp(price, atr, sig.direction)

            sig.exchange = ps.exchange
            sig.symbol   = ps.symbol
            sig.entry    = price
            sig.sl       = sl
            sig.tp       = tp
            sig.atr      = atr
            sig.cap_pct  = self.risk.size(sig.confidence)
            self._signals_gen += 1
            return sig

        # Przetwarzaj partiami po 15
        chunk = 15
        for i in range(0, len(pairs), chunk):
            if not self._running: break
            batch = pairs[i:i+chunk]
            results = await asyncio.gather(*[analyze_pair(ps) for ps in batch],
                                           return_exceptions=True)
            for r in results:
                if isinstance(r, Signal):
                    signals.append(r)
            await asyncio.sleep(0.05)

        # Sortuj od najwyższego confidence
        signals.sort(key=lambda s: s.confidence, reverse=True)
        if signals:
            logging.getLogger("LOOP·Signals").info(
                f"📊 {len(signals)} sygnałów │ top: "
                f"{signals[0].symbol} {signals[0].direction.value} "
                f"conf={signals[0].confidence:.3f}"
            )
        return signals

    # ══════════════════════════════════════════════════════════════════════════
    #  ⑤ POSITION MONITOR — monitoring i zamykanie pozycji
    # ══════════════════════════════════════════════════════════════════════════

    async def _loop_monitor(self):
        log = logging.getLogger("LOOP·Monitor")
        log.info("⑤ Monitor loop START")

        while self._running:
            t0 = time.time()
            try:
                await self._monitor_positions()
            except Exception as e:
                log.error(f"Monitor: {e}")
                self._errors += 1
            await asyncio.sleep(max(0, self.monitor_interval-(time.time()-t0)))

    async def _monitor_positions(self):
        active = [p for p in self.positions if p.state != PosState.CLOSED]
        if not active: return

        for pos in active:
            key   = f"{pos.exchange}:{pos.symbol}"
            price = self._last_prices.get(key, 0)
            if price <= 0:
                # Spróbuj pobrać bezpośrednio
                conn = self.ex_mgr.conns.get(pos.exchange)
                if conn:
                    raw = await self.ex_mgr.fetch_ohlcv(conn, pos.symbol, "1m", 2)
                    if raw: price = float(raw[-1][4])
            if price <= 0: continue

            # Unrealized PnL
            if pos.direction == Direction.LONG:
                pnl_pct = (price-pos.entry)/pos.entry
            else:
                pnl_pct = (pos.entry-price)/pos.entry
            pos.upnl = pos.alloc_usd * pnl_pct * pos.leverage

            # Trailing stop
            self.risk.update_trail(pos, price)

            # Sprawdź SL/TP
            close, reason = self.risk.should_close(pos, price)
            if close:
                async with self._pos_lock:
                    await self._close_position(pos, price, reason)

    # ══════════════════════════════════════════════════════════════════════════
    #  ⑥ HEALTH — reconnect martwych giełd
    # ══════════════════════════════════════════════════════════════════════════

    async def _loop_health(self):
        log = logging.getLogger("LOOP·Health")
        log.info("⑥ Health loop START")

        while self._running:
            await asyncio.sleep(60)
            try:
                for conn in self.ex_mgr.conns.values():
                    if conn.status == ExchangeStatus.OFFLINE:
                        log.info(f"[{conn.ex_id}] Próba reconnect...")
                        ok = await self.ex_mgr._connect(conn.ex_id)
                        if ok:
                            log.info(f"[{conn.ex_id}] ✅ Reconnected")
                    elif (conn.status == ExchangeStatus.DEGRADED and
                          time.time() > conn.backoff_until):
                        conn.error_count = 0
                        conn.backoff_until = 0
                        conn.status = ExchangeStatus.ONLINE \
                            if conn.has_key else ExchangeStatus.NO_KEY
                        log.info(f"[{conn.ex_id}] Reset po backoffie")
            except Exception as e:
                log.error(f"Health: {e}")

    # ══════════════════════════════════════════════════════════════════════════
    #  ⑦ CONSOLE — live terminal
    # ══════════════════════════════════════════════════════════════════════════

    async def _loop_console(self):
        log = logging.getLogger("LOOP·Console")
        log.info("⑦ Console loop START")
        interval = self.cfg.get("console_interval", 20)

        while self._running:
            try:
                self.console.render(self)
            except Exception as e:
                log.debug(f"Console: {e}")
            await asyncio.sleep(interval)

    # ══════════════════════════════════════════════════════════════════════════
    #  ⑧ PERSISTENCE — metryki → SQLite
    # ══════════════════════════════════════════════════════════════════════════

    async def _loop_persist(self):
        log = logging.getLogger("LOOP·Persist")
        log.info("⑧ Persistence loop START")

        while self._running:
            await asyncio.sleep(60)
            try:
                active = [p for p in self.positions if p.state!=PosState.CLOSED]
                closed = [p for p in self.positions if p.state==PosState.CLOSED]
                wins   = sum(1 for p in closed if p.rpnl>0)
                self.db.log_metrics(
                    n_ex      = len(self.ex_mgr.online()),
                    n_pairs   = len(self.watched_pairs),
                    n_open    = len(active),
                    n_closed  = len(closed),
                    total_pnl = sum(p.rpnl for p in closed),
                    daily_pnl = self.risk.daily_pnl,
                    win_rate  = wins/len(closed) if closed else 0,
                )
            except Exception as e:
                log.error(f"Persist: {e}")

    # ══════════════════════════════════════════════════════════════════════════
    #  ⑨ SNAPSHOT — zapis stanu co 15 minut
    # ══════════════════════════════════════════════════════════════════════════

    async def _loop_snapshot(self):
        log = logging.getLogger("LOOP·Snapshot")
        log.info("⑨ Snapshot loop START")

        while self._running:
            await asyncio.sleep(900)
            try:
                snap = {
                    "ts":            int(time.time()),
                    "dry_run":       self.dry_run,
                    "uptime_s":      time.time()-self._start_ts,
                    "exchanges":     {ex_id: {
                        "status":  c.status.value,
                        "n_pairs": c.n_pairs,
                        "errors":  c.error_count,
                    } for ex_id, c in self.ex_mgr.conns.items()},
                    "n_watched":     len(self.watched_pairs),
                    "top_pairs":     [
                        {"exchange": ps.exchange, "symbol": ps.symbol,
                         "score": ps.score, "volume": ps.volume_24h}
                        for ps in self.watched_pairs[:20]
                    ],
                    "positions": [
                        {"id": p.id, "exchange": p.exchange, "symbol": p.symbol,
                         "direction": p.direction.value, "entry": p.entry,
                         "state": p.state.value, "upnl": p.upnl, "rpnl": p.rpnl}
                        for p in self.positions
                    ],
                    "metrics": {
                        "scans": self._scans, "signals": self._signals_gen,
                        "entries": self._entries, "tp": self._tp_count,
                        "sl": self._sl_count, "errors": self._errors,
                        "daily_pnl": self.risk.daily_pnl,
                    }
                }
                snap_path = f"launcher_state/snapshots/snap_{int(time.time())}.json"
                with open(snap_path, "w") as f:
                    json.dump(snap, f, indent=2)
                # Usuń stare snapshoty (zostaw 10)
                snaps = sorted(Path("launcher_state/snapshots").glob("snap_*.json"))
                for old in snaps[:-10]:
                    old.unlink()
                log.debug(f"Snapshot: {snap_path}")
            except Exception as e:
                log.error(f"Snapshot: {e}")

    # ══════════════════════════════════════════════════════════════════════════
    #  WEJŚCIE W POZYCJĘ
    # ══════════════════════════════════════════════════════════════════════════

    async def _try_enter(self, sig: Signal):
        conn = self.ex_mgr.conns.get(sig.exchange)
        if not conn: return

        # Circuit breakers
        capital = 0.0
        if not self.dry_run and conn.prv_exchange:
            capital = await self.ex_mgr.fetch_balance(conn)
        if capital <= 0:
            capital = 10_000.0 if self.dry_run else 0.0

        if not self.dry_run and capital <= 0:
            logging.getLogger("LAUNCHER").warning(
                f"[{sig.exchange}] Brak kapitału")
            return

        ok, reason = self.risk.circuit_ok(capital)
        if not ok:
            logging.getLogger("LAUNCHER").warning(f"Circuit: {reason}")
            return

        # Portfolio check
        async with self._pos_lock:
            ok, reason = self.risk.can_open(self.positions, sig.exchange, sig.symbol)
            if not ok:
                logging.getLogger("LAUNCHER").debug(f"Portfolio: {reason}")
                return

        # Otwórz pozycję
        alloc = capital * sig.cap_pct
        size  = (alloc * self.risk.leverage) / sig.entry
        side  = "buy" if sig.direction == Direction.LONG else "sell"

        logging.getLogger("LAUNCHER").info(
            f"🟢 ENTER {sig.direction.value.upper()} {sig.symbol} "
            f"@{sig.exchange} │ conf={sig.confidence:.3f} │ "
            f"size={size:.4f} │ entry={sig.entry:.4f} │ "
            f"SL={sig.sl:.4f} TP={sig.tp:.4f}"
        )

        order_id = ""
        if not self.dry_run and conn.prv_exchange:
            # Ustaw dźwignię
            await self.ex_mgr.set_leverage(conn, sig.symbol, self.risk.leverage)
            # Złóż zlecenie
            order = await self.ex_mgr.place_order(
                conn, sig.symbol, side, size,
                params={"reduceOnly": False}
            )
            if order:
                order_id = str(order.get("id",""))
                entry_real = float(order.get("average") or
                                   order.get("price") or sig.entry)
                sig.entry = entry_real
                # SL/TP aktualizacja
                sl_d = abs(sig.entry - sig.sl)
                tp_d = abs(sig.tp - sig.entry)
                if sig.direction == Direction.LONG:
                    sig.sl = sig.entry - sl_d; sig.tp = sig.entry + tp_d
                else:
                    sig.sl = sig.entry + sl_d; sig.tp = sig.entry - tp_d

                # SL order
                sl_side = "sell" if sig.direction == Direction.LONG else "buy"
                for _ in range(2):
                    with contextlib.suppress(Exception):
                        await self.ex_mgr.place_order(
                            conn, sig.symbol, sl_side, size,
                            params={"stopPrice": sig.sl, "reduceOnly": True}
                        )
                        break
                # TP order
                for _ in range(2):
                    with contextlib.suppress(Exception):
                        await self.ex_mgr.place_order(
                            conn, sig.symbol, sl_side, size,
                            params={"stopPrice": sig.tp, "reduceOnly": True}
                        )
                        break
            else:
                logging.getLogger("LAUNCHER").error(
                    f"[{sig.exchange}] Order failed dla {sig.symbol}")
                return

        # Stwórz pozycję
        pos = Position(
            exchange  = sig.exchange,
            symbol    = sig.symbol,
            direction = sig.direction,
            entry     = sig.entry,
            sl        = sig.sl,
            tp        = sig.tp,
            size      = size,
            notional  = size * sig.entry,
            alloc_usd = alloc,
            leverage  = self.risk.leverage,
            peak      = sig.entry,
            valley    = sig.entry,
            signal_id = sig.id,
            order_id  = order_id,
        )

        async with self._pos_lock:
            self.positions.append(pos)
        self.db.save_pos(pos)
        self.db.log_signal(sig, "EXECUTED")
        self._entries += 1

    async def _close_position(self, pos: Position, price: float, reason: str):
        """Zamyka pozycję i aktualizuje metryki."""
        if pos.direction == Direction.LONG:
            pnl_pct = (price-pos.entry)/pos.entry
        else:
            pnl_pct = (pos.entry-price)/pos.entry
        pnl_usd = pos.alloc_usd * pnl_pct * pos.leverage

        pos.rpnl       = pnl_usd
        pos.close_price= price
        pos.close_ts   = int(time.time()*1000)
        pos.close_why  = reason
        pos.state      = PosState.CLOSED
        pos.upnl       = 0.0

        emoji = "✅" if pnl_usd>0 else "🔴"
        logging.getLogger("LAUNCHER").info(
            f"{emoji} CLOSE {pos.symbol} @{pos.exchange} │ "
            f"{reason} │ entry={pos.entry:.4f} exit={price:.4f} │ "
            f"PnL={pnl_usd:+.2f}$ ({pnl_pct*100:+.2f}%×{pos.leverage}x)"
        )

        self.risk.register_pnl(pnl_usd)
        if reason == "TP":    self._tp_count += 1
        elif reason == "SL":  self._sl_count += 1

        if not self.dry_run:
            conn = self.ex_mgr.conns.get(pos.exchange)
            if conn and conn.prv_exchange:
                side = "sell" if pos.direction==Direction.LONG else "buy"
                for _ in range(3):
                    r = await self.ex_mgr.place_order(
                        conn, pos.symbol, side, pos.size,
                        params={"reduceOnly": True}
                    )
                    if r: break
                    await asyncio.sleep(1)

        self.db.save_pos(pos)

    # ══════════════════════════════════════════════════════════════════════════
    #  START / STOP
    # ══════════════════════════════════════════════════════════════════════════

    async def start(self):
        mode_str = "🔴 LIVE TRADING" if not self.dry_run else "◎ DRY RUN"
        self.log.info(f"""
{'='*72}
  NEXUS PRIME — FULL UNIVERSE LAUNCHER
  Tryb:          {mode_str}
  Giełdy:        {len(self.ex_mgr.profiles)} skonfigurowanych
  Top par:       {self.top_n_pairs} (min vol ${self.min_volume/1e6:.1f}M)
  Confidence:    {self.conf_threshold}
  Dźwignia:      ×{self.risk.leverage}
  Max pozycji:   {self.risk.max_pos} global / {self.risk.max_per_ex} per giełda
  DB:            {self.cfg.get("db_path")}
  Log:           {_LOG_FILE}
{'='*72}
""")
        await self.ex_mgr.initialize_all()
        online = len(self.ex_mgr.online())
        if online == 0:
            self.log.error("❌ Żadna giełda nie odpowiada — sprawdź połączenie")
            return False

        self._running = True
        self.log.info(f"🚀 Uruchamiam 9 pętli asynchronicznych...")

        self._tasks = [
            asyncio.create_task(self._loop_universe(),  name="Universe"),
            asyncio.create_task(self._loop_ticks(),     name="Ticks"),
            asyncio.create_task(self._loop_ohlcv(),     name="OHLCV"),
            asyncio.create_task(self._loop_signals(),   name="Signals"),
            asyncio.create_task(self._loop_monitor(),   name="Monitor"),
            asyncio.create_task(self._loop_health(),    name="Health"),
            asyncio.create_task(self._loop_console(),   name="Console"),
            asyncio.create_task(self._loop_persist(),   name="Persist"),
            asyncio.create_task(self._loop_snapshot(),  name="Snapshot"),
        ]
        self.log.info(f"✅ {len(self._tasks)} pętli aktywnych — system działa")
        return True

    async def run_forever(self):
        try:
            await asyncio.gather(*self._tasks, return_exceptions=True)
        except asyncio.CancelledError:
            pass
        finally:
            await self.stop()

    async def stop(self):
        self.log.info("🛑 Zatrzymuję system...")
        self._running = False

        for task in self._tasks:
            if not task.done():
                task.cancel()
        with contextlib.suppress(Exception):
            await asyncio.gather(*self._tasks, return_exceptions=True)

        # Zamknij otwarte pozycje (dry run)
        active = [p for p in self.positions if p.state!=PosState.CLOSED]
        if active:
            self.log.warning(f"⚠ {len(active)} otwartych pozycji")
            if self.dry_run:
                for pos in active:
                    key = f"{pos.exchange}:{pos.symbol}"
                    price = self._last_prices.get(key, pos.entry)
                    await self._close_position(pos, price, "SHUTDOWN")

        await self.ex_mgr.close_all()
        self.db.conn.close()
        self.log.info("✅ System zatrzymany. Do zobaczenia.")


# ══════════════════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════

async def main():
    parser = argparse.ArgumentParser(
        description="NEXUS PRIME — Full Universe Trading Launcher",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
────────────────────────────────────────────────────────────────
PRZYKŁADY UŻYCIA:

  Podstawowe (DRY RUN — bezpieczny test, bez prawdziwych transakcji):
    python nexus_launcher.py

  Tylko wybrane giełdy:
    python nexus_launcher.py --exchanges binanceusdm bybit okx

  Top 50 par z min. 5M wolumenu:
    python nexus_launcher.py --top 50 --min-volume 5000000

  Wyższy próg confidence (mniej sygnałów, wyższa jakość):
    python nexus_launcher.py --confidence 0.91

  Niższa dźwignia, bardziej konserwatywny:
    python nexus_launcher.py --leverage 3 --capital-max 0.10

  LIVE TRADING (wymaga kluczy API w .env lub env vars):
    python nexus_launcher.py --live

────────────────────────────────────────────────────────────────
KLUCZE API (plik .env lub zmienne środowiskowe):

  BINANCE_KEY=xxx       BINANCE_SECRET=xxx
  BYBIT_KEY=xxx         BYBIT_SECRET=xxx
  OKX_KEY=xxx           OKX_SECRET=xxx     OKX_PASS=xxx
  GATE_KEY=xxx          GATE_SECRET=xxx
  MEXC_KEY=xxx          MEXC_SECRET=xxx
  BITGET_KEY=xxx        BITGET_SECRET=xxx
  KRAKEN_KEY=xxx        KRAKEN_SECRET=xxx

────────────────────────────────────────────────────────────────
WAŻNE: Zawsze zaczynaj od DRY RUN. Waliduj minimum 48h zanim
przejdziesz do live tradingu z prawdziwym kapitałem.
────────────────────────────────────────────────────────────────
        """
    )

    parser.add_argument("--live",         action="store_true",
                        help="Live trading (domyślnie: DRY RUN)")
    parser.add_argument("--exchanges",    nargs="+",
                        help="Lista giełd (domyślnie: wszystkie)")
    parser.add_argument("--top",          type=int, default=100,
                        help="Max liczba obserwowanych par (domyślnie: 100)")
    parser.add_argument("--min-volume",   type=float, default=500_000,
                        help="Min wolumen 24h w USD (domyślnie: 500000)")
    parser.add_argument("--confidence",   type=float, default=0.87,
                        help="Min confidence sygnału (domyślnie: 0.87)")
    parser.add_argument("--leverage",     type=int, default=10,
                        help="Dźwignia (domyślnie: 10)")
    parser.add_argument("--capital-min",  type=float, default=0.05,
                        help="Min kapitał na trade jako ułamek (domyślnie: 0.05)")
    parser.add_argument("--capital-max",  type=float, default=0.20,
                        help="Max kapitał na trade jako ułamek (domyślnie: 0.20)")
    parser.add_argument("--max-positions",type=int, default=10,
                        help="Max jednoczesnych pozycji (domyślnie: 10)")
    parser.add_argument("--max-per-ex",  type=int, default=3,
                        help="Max pozycji per giełda (domyślnie: 3)")
    parser.add_argument("--scan-interval",type=int, default=900,
                        help="Interwał skanowania sygnałów w sekundach (domyślnie: 900)")
    parser.add_argument("--tick-interval",type=float, default=15,
                        help="Interwał odświeżania tickerów w sekundach (domyślnie: 15)")
    parser.add_argument("--no-futures",   action="store_true",
                        help="Wyłącz giełdy futures (tylko spot)")
    parser.add_argument("--futures-only", action="store_true",
                        help="Tylko giełdy futures (bez spot)")
    parser.add_argument("--port",         type=int, default=0,
                        help="Port REST API (0 = wyłączone)")
    parser.add_argument("--db",           default="launcher_state/nexus.db",
                        help="Ścieżka do bazy SQLite")
    args = parser.parse_args()

    # Filtruj giełdy
    all_profiles = dict(ALL_EXCHANGE_PROFILES)
    if args.exchanges:
        all_profiles = {k: v for k,v in all_profiles.items()
                        if k in args.exchanges}
    if args.no_futures:
        all_profiles = {k: v for k,v in all_profiles.items()
                        if v["type"] != "futures"}
    if args.futures_only:
        all_profiles = {k: v for k,v in all_profiles.items()
                        if v["type"] == "futures"}

    if args.live:
        print(f"""
{'!'*66}
  ⚠  NEXUS PRIME — LIVE TRADING MODE
  ⚠
  ⚠  Prawdziwy kapitał zostanie użyty do transakcji!
  ⚠  Upewnij się że:
  ⚠    1. Klucze API są poprawnie skonfigurowane
  ⚠    2. System działał stabilnie w DRY RUN przez 48h+
  ⚠    3. Rozumiesz ryzyko dźwigni ×{args.leverage}
  ⚠    4. Max dzienna strata: 4% kapitału
  ⚠    5. Circuit breaker DD: 12%
{'!'*66}
""")
        confirm = input("  Wpisz 'URUCHOM LIVE' aby potwierdzić: ").strip()
        if confirm != "URUCHOM LIVE":
            print("  Anulowano. Uruchom bez --live dla DRY RUN.")
            return

    cfg = {
        "dry_run":            not args.live,
        "exchanges":          list(all_profiles.keys()),
        "top_pairs":          args.top,
        "min_volume":         args.min_volume,
        "confidence_threshold": args.confidence,
        "leverage":           args.leverage,
        "capital_min":        args.capital_min,
        "capital_max":        args.capital_max,
        "max_positions":      args.max_positions,
        "max_per_exchange":   args.max_per_ex,
        "scan_interval":      args.scan_interval,
        "tick_interval":      args.tick_interval,
        "monitor_interval":   30,
        "console_interval":   20,
        "daily_loss_limit":   0.04,
        "max_drawdown":       0.12,
        "sl_atr":             1.8,
        "tp_rr":              2.5,
        "db_path":            args.db,
    }

    launcher = NexusLauncher(cfg)

    # Graceful shutdown
    loop = asyncio.get_event_loop()
    def _shutdown(signum, frame):
        print("\n\n  🛑 Sygnał zamknięcia — kończę...")
        if launcher._running:
            asyncio.ensure_future(launcher.stop())
    signal.signal(signal.SIGINT,  _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    ok = await launcher.start()
    if not ok:
        log.error("Nie udało się uruchomić systemu")
        return

    await launcher.run_forever()


if __name__ == "__main__":
    asyncio.run(main())
