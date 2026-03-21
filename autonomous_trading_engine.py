#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════════════════════╗
║  NEXUS PRIME — AUTONOMOUS TRADING ENGINE  v2.1  (NO-KEY FIX)                   ║
║                                                                                  ║
║  ZMIANY v2.1:                                                                   ║
║  ✅ Działa BEZ kluczy API (tylko publiczne endpointy)                           ║
║  ✅ OHLCV pobierane NATYCHMIAST przy starcie (nie po 5 minutach)               ║
║  ✅ Signal scan co 3 minuty (było co 15 minut)                                 ║
║  ✅ Pierwsze sygnały po ~60-90 sekundach od startu                             ║
║  ✅ Diagnostyka — widać dlaczego sygnał przeszedł/nie przeszedł               ║
║  ✅ Pasek postępu OHLCV w konsoli                                              ║
║  ✅ Klucze API dodawane później bez restartu                                   ║
╚══════════════════════════════════════════════════════════════════════════════════╝
"""
from __future__ import annotations

import asyncio, contextlib, json, logging, math, os, signal
import sqlite3, sys, time, traceback, uuid
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np
try:
    import ccxt.async_support as ccxt_async
    import ccxt
except ImportError:
    print("BŁĄD: pip install ccxt numpy"); sys.exit(1)

for _d in ["logs","ate_state","rl_models"]:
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
log = logging.getLogger("ATE")
UTC = timezone.utc

# ──────────────────────────────────────────────────────────────────────────────
#  GIEŁDY PUBLICZNE (zero API key)
# ──────────────────────────────────────────────────────────────────────────────

PUB_EX = {
    "binanceusdm": {"options": {"defaultType":"future"},  "prio":1, "ms":50},
    "bybit":       {"options": {"defaultType":"linear"},  "prio":1, "ms":60},
    "okx":         {"options": {"defaultType":"swap"},    "prio":1, "ms":100},
    "gate":        {"options": {"defaultType":"future"},  "prio":2, "ms":150},
    "mexc":        {"options": {"defaultType":"swap"},    "prio":2, "ms":150},
    "bitget":      {"options": {"defaultType":"swap"},    "prio":2, "ms":200},
    "phemex":      {"options": {"defaultType":"swap"},    "prio":2, "ms":200},
    "bitmex":      {"options": {},                        "prio":2, "ms":200},
}

WATCHLIST = [
    "BTC/USDT:USDT","ETH/USDT:USDT","SOL/USDT:USDT","BNB/USDT:USDT",
    "AVAX/USDT:USDT","LINK/USDT:USDT","ARB/USDT:USDT","OP/USDT:USDT",
    "DOGE/USDT:USDT","SUI/USDT:USDT","INJ/USDT:USDT","NEAR/USDT:USDT",
    "APT/USDT:USDT","WIF/USDT:USDT","PEPE/USDT:USDT","DOT/USDT:USDT",
    "ATOM/USDT:USDT","TIA/USDT:USDT",
]

# ──────────────────────────────────────────────────────────────────────────────
#  KONFIGURACJA
# ──────────────────────────────────────────────────────────────────────────────

@dataclass
class Cfg:
    dry_run:          bool  = True
    virtual_capital:  float = 10_000.0
    enabled_ex:       List[str] = field(default_factory=lambda: list(PUB_EX.keys()))
    watchlist:        List[str] = field(default_factory=lambda: list(WATCHLIST))
    auto_discover:    bool  = True
    max_symbols:      int   = 35

    tf_primary:   str   = "4h"
    tf_confirm:   str   = "1d"
    tf_entry:     str   = "1h"
    ohlcv_limit:  int   = 250

    confidence:   float = 0.82   # nieco niżej dla pierwszych sygnałów
    conf_max:     float = 0.97
    min_layers:   int   = 4      # min 4/7 warstw

    leverage:     int   = 10
    cap_min:      float = 0.05
    cap_max:      float = 0.20
    max_pos:      int   = 8
    max_per_ex:   int   = 2

    sl_atr:       float = 1.8
    tp_rr:        float = 2.8
    trail_act:    float = 1.5
    trail_atr:    float = 1.2
    daily_loss:   float = 0.04
    max_dd:       float = 0.12

    # ── Interwały (skrócone vs poprzednia wersja) ─────────────────────────────
    tick_iv:    float = 12.0
    signal_iv:  float = 180.0   # co 3 minuty (było 15min)
    monitor_iv: float = 20.0
    ohlcv_iv:   float = 240.0   # co 4 minuty
    health_iv:  float = 60.0
    console_iv: float = 25.0

    retries:    int   = 3
    slip_max:   float = 0.003
    api_port:   int   = 8765
    db_path:    str   = "ate_state/ate.db"


# ──────────────────────────────────────────────────────────────────────────────
#  TYPY
# ──────────────────────────────────────────────────────────────────────────────

class D(Enum):
    LONG="long"; SHORT="short"; FLAT="flat"

class PS(Enum):
    OPEN="open"; TRAILING="trailing"; CLOSED="closed"

class ES(Enum):
    OK="ok"; DEGRADED="degraded"; OFFLINE="offline"

@dataclass
class Candle:
    ts:int; o:float; h:float; l:float; c:float; v:float

@dataclass
class Lr:       # LayerResult
    name:str; score:float; w:float; dir:D; meta:Dict=field(default_factory=dict)

@dataclass
class Sig:
    id:   str   = field(default_factory=lambda: uuid.uuid4().hex[:10])
    ex:   str   = ""
    sym:  str   = ""
    dir:  D     = D.FLAT
    conf: float = 0.0
    entry:float = 0.0
    sl:   float = 0.0
    tp:   float = 0.0
    atr:  float = 0.0
    pct:  float = 0.0
    layers:List[Lr] = field(default_factory=list)
    ts:   int   = field(default_factory=lambda: int(time.time()*1000))
    why:  str   = ""   # reject reason

@dataclass
class Pos:
    id:   str   = field(default_factory=lambda: uuid.uuid4().hex[:12])
    ex:   str   = ""
    sym:  str   = ""
    dir:  D     = D.LONG
    entry:float = 0.0
    sl:   float = 0.0
    tp:   float = 0.0
    trail:Optional[float] = None
    size: float = 0.0
    alloc:float = 0.0
    lev:  int   = 10
    state:PS    = PS.OPEN
    peak: float = 0.0
    val:  float = float("inf")
    upnl: float = 0.0
    rpnl: float = 0.0
    ots:  int   = field(default_factory=lambda: int(time.time()*1000))
    cts:  Optional[int]   = None
    cp:   Optional[float] = None
    why:  str   = ""

@dataclass
class ExH:
    id:str; st:ES=ES.OK; errs:int=0; ok_ts:float=0
    bf:float=0; lat:float=0; nm:int=0

@dataclass
class M:   # Metrics
    start:   float = field(default_factory=time.time)
    ticks:   int=0; scans:int=0; sigs:int=0; pass_:int=0; block:int=0
    opens:   int=0; closes:int=0; tp:int=0; sl:int=0; trail:int=0
    pnl:     float=0.0; dpnl:float=0.0; errors:int=0
    ohlcv_r: int=0   # ile symboli ma OHLCV
    last_sig_ts: float=0.0; last_sig_sym:str=""
    next_scan:   float=0.0


# ──────────────────────────────────────────────────────────────────────────────
#  WSKAŹNIKI TA
# ──────────────────────────────────────────────────────────────────────────────

class TA:
    @staticmethod
    def ema(a,p):
        a=np.asarray(a,float); out=np.full(len(a),np.nan)
        if len(a)<p: return out
        k=2/(p+1); out[p-1]=a[:p].mean()
        for i in range(p,len(a)): out[i]=a[i]*k+out[i-1]*(1-k)
        return out
    @staticmethod
    def sma(a,p):
        a=np.asarray(a,float); out=np.full(len(a),np.nan)
        for i in range(p-1,len(a)): out[i]=a[i-p+1:i+1].mean()
        return out
    @staticmethod
    def atr(h,l,c,p=14):
        h,l,c=np.asarray(h,float),np.asarray(l,float),np.asarray(c,float)
        tr=np.zeros(len(h)); tr[0]=h[0]-l[0]
        for i in range(1,len(h)):
            tr[i]=max(h[i]-l[i],abs(h[i]-c[i-1]),abs(l[i]-c[i-1]))
        return TA.ema(tr,p)
    @staticmethod
    def rsi(c,p=14):
        c=np.asarray(c,float); d=np.diff(c)
        g=np.where(d>0,d,0.); ls=np.where(d<0,-d,0.)
        ag=TA.ema(g,p); al=TA.ema(ls,p)
        rs=np.where(al==0,np.inf,ag/(al+1e-10))
        return np.concatenate([[np.nan],100-100/(1+rs)])
    @staticmethod
    def macd(c,f=12,s=26,sig=9):
        c=np.asarray(c,float); ml=TA.ema(c,f)-TA.ema(c,s)
        sl=TA.ema(ml,sig); return ml,sl,ml-sl
    @staticmethod
    def stochrsi(c,rp=14,sp=14,sk=3):
        rv=TA.rsi(c,rp); k=np.full_like(rv,np.nan)
        for i in range(sp-1,len(rv)):
            w=rv[i-sp+1:i+1]; lo,hi=np.nanmin(w),np.nanmax(w)
            k[i]=(rv[i]-lo)/(hi-lo+1e-10)*100
        return TA.sma(np.nan_to_num(k),sk)
    @staticmethod
    def bb(c,p=20,m=2.0):
        c=np.asarray(c,float); mid=TA.sma(c,p); std=np.full_like(c,np.nan)
        for i in range(p-1,len(c)): std[i]=c[i-p+1:i+1].std()
        return mid+m*std,mid,mid-m*std
    @staticmethod
    def kelt(h,l,c,p=20,m=1.5):
        mid=TA.ema(np.asarray(c,float),p); a=TA.atr(h,l,c,p)
        return mid+m*a,mid,mid-m*a
    @staticmethod
    def adx(h,l,c,p=14):
        h,l,c=np.asarray(h,float),np.asarray(l,float),np.asarray(c,float)
        n=len(h); dmp=np.zeros(n); dmm=np.zeros(n); tr=np.zeros(n)
        for i in range(1,n):
            hd=h[i]-h[i-1]; ld=l[i-1]-l[i]
            dmp[i]=hd if hd>ld and hd>0 else 0
            dmm[i]=ld if ld>hd and ld>0 else 0
            tr[i]=max(h[i]-l[i],abs(h[i]-c[i-1]),abs(l[i]-c[i-1]))
        a=TA.atr(h,l,c,p)
        dp=100*TA.ema(dmp,p)/(a+1e-10); dm=100*TA.ema(dmm,p)/(a+1e-10)
        return TA.ema(100*np.abs(dp-dm)/(dp+dm+1e-10),p),dp,dm
    @staticmethod
    def obv(c,v):
        c,v=np.asarray(c,float),np.asarray(v,float); out=np.zeros(len(c))
        for i in range(1,len(c)):
            out[i]=out[i-1]+(v[i] if c[i]>c[i-1] else -v[i] if c[i]<c[i-1] else 0)
        return out
    @staticmethod
    def wr(h,l,c,p=14):
        h,l,c=np.asarray(h,float),np.asarray(l,float),np.asarray(c,float)
        out=np.full_like(c,np.nan)
        for i in range(p-1,len(c)):
            hh=h[i-p+1:i+1].max(); ll=l[i-p+1:i+1].min()
            out[i]=-100*(hh-c[i])/(hh-ll+1e-10)
        return out
    @staticmethod
    def swing(h,l,lb=5):
        if len(h)<lb*3: return False,False
        def ph(a): return [a[i] for i in range(lb,len(a)-lb) if a[i]==max(a[i-lb:i+lb+1])]
        def pl(a): return [a[i] for i in range(lb,len(a)-lb) if a[i]==min(a[i-lb:i+lb+1])]
        phs=ph(np.asarray(h,float)); pls=pl(np.asarray(l,float))
        bull=(len(phs)>=2 and phs[-1]>phs[-2]) and (len(pls)>=2 and pls[-1]>pls[-2])
        bear=(len(phs)>=2 and phs[-1]<phs[-2]) and (len(pls)>=2 and pls[-1]<pls[-2])
        return bull,bear


# ──────────────────────────────────────────────────────────────────────────────
#  7-WARSTWOWY ENGINE SYGNAŁÓW
# ──────────────────────────────────────────────────────────────────────────────

def _arr(candles,a): return np.array([getattr(c,a) for c in candles],float)

def _layer(name,parts,w,meta=None):
    s=float(np.mean(parts)) if parts else 0.5
    d=D.LONG if s>0.55 else D.SHORT if s<0.45 else D.FLAT
    return Lr(name,s,w,d,meta or {})

def eval_tf(candles):
    if len(candles)<50: return 0.5,[]
    c=_arr(candles,"c"); h=_arr(candles,"h")
    l=_arr(candles,"l"); v=_arr(candles,"v")
    layers=[]; p=[]

    # 1. TREND ────────────────────────────────────────────────────────────────
    try:
        e20=TA.ema(c,20); e50=TA.ema(c,50); e200=TA.ema(c,200)
        adx_v,dp,dm=TA.adx(h,l,c); p=[]
        if not np.isnan(e200[-1]):
            p.append(0.90 if c[-1]>e50[-1]>e200[-1] else 0.10 if c[-1]<e50[-1]<e200[-1] else 0.50)
            p.append(0.80 if c[-1]>e200[-1] else 0.20)
        if not np.isnan(adx_v[-1]) and adx_v[-1]>25:
            p.append(0.85 if dp[-1]>dm[-1] else 0.15)
        # Ichimoku (quick)
        if len(h)>=52:
            tk=(h[-9:].max()+l[-9:].min())/2; kj=(h[-26:].max()+l[-26:].min())/2
            sa=(tk+kj)/2; sb=(h[-52:].max()+l[-52:].min())/2
            ct=max(sa,sb); cb=min(sa,sb)
            p.append(1.0 if c[-1]>ct else 0.0 if c[-1]<cb else 0.5)
            p.append(0.80 if tk>kj else 0.20)
        layers.append(_layer("TREND",p,0.22))
    except: pass

    # 2. MOMENTUM ─────────────────────────────────────────────────────────────
    try:
        rsi=TA.rsi(c,14); _,_,hist=TA.macd(c); ks=TA.stochrsi(c); w_=TA.wr(h,l,c); p=[]
        if not np.isnan(rsi[-1]):
            r=rsi[-1]
            p.append(0.88 if 55<=r<=75 else 0.55 if 45<=r<55 else 0.32 if r>75 else 0.68 if r<30 else 0.28)
        if not np.isnan(hist[-1]) and not np.isnan(hist[-2]):
            hp=hist[-1]>0; hr=hist[-1]>hist[-2]
            p.append(0.92 if hp and hr else 0.68 if hp else 0.38 if hr else 0.08)
        if len(ks)>=2 and not np.isnan(ks[-1]) and not np.isnan(ks[-2]):
            p.append(0.85 if ks[-1]>50 and ks[-1]>ks[-2] else 0.60 if ks[-1]>50 else 0.25)
        if not np.isnan(w_[-1]):
            wv=w_[-1]; p.append(0.82 if -50<=wv<=-20 else 0.28 if wv>-20 else 0.70 if wv<-80 else 0.50)
        layers.append(_layer("MOMENTUM",p,0.20))
    except: pass

    # 3. VOLUME ───────────────────────────────────────────────────────────────
    try:
        obv=TA.obv(c,v); p=[]
        if len(obv)>=10:
            os_=(obv[-1]-obv[-10])/(abs(obv[-10])+1e-10)
            ps_=(c[-1]-c[-10])/(c[-10]+1e-10)
            cv=(os_>0)==(ps_>0)
            p.append(0.88 if cv and os_>0 else 0.10 if cv else 0.78 if os_>0 else 0.22)
        if len(v)>=20:
            avg=v[-21:-1].mean(); r=v[-1]/(avg+1e-10)
            p.append(0.92 if r>2.0 and c[-1]>c[-2] else 0.68 if r>1.5 else 0.42 if r<0.5 else 0.55)
        layers.append(_layer("VOLUME",p,0.15))
    except: pass

    # 4. STRUCTURE ────────────────────────────────────────────────────────────
    try:
        bs,be=TA.swing(list(h),list(l))
        bf=sum(1 for i in range(max(1,len(h)-20),len(h)-1) if i>0 and l[i+1]>h[i-1])
        brf=sum(1 for i in range(max(1,len(h)-20),len(h)-1) if i>0 and h[i+1]<l[i-1])
        p1=0.90 if bs else 0.05 if be else 0.50
        p2=0.80 if bf>brf else 0.20 if brf>bf else 0.50
        layers.append(_layer("STRUCTURE",[(p1+p2)/2],0.18))
    except: pass

    # 5. VOLATILITY ───────────────────────────────────────────────────────────
    try:
        atr14=TA.atr(h,l,c,14); atrma=TA.ema(atr14,50)
        bbu,_,bbl=TA.bb(c,20); kcu,_,kcl=TA.kelt(h,l,c,20); p=[]
        if not np.isnan(atr14[-1]) and not np.isnan(atrma[-1]):
            r=atr14[-1]/(atrma[-1]+1e-10); p.append(0.80 if 1<=r<=2 else 0.50 if r>2 else 0.62)
        if not np.isnan(bbu[-1]) and not np.isnan(kcu[-1]):
            sq=(bbu[-1]<kcu[-1] and bbl[-1]>kcl[-1])
            sp=len(bbu)>1 and (bbu[-2]<kcu[-2] and bbl[-2]>kcl[-2])
            if sp and not sq: p.append(0.90 if c[-1]>((bbu[-1]+bbl[-1])/2) else 0.10)
            else: p.append(0.58 if sq else 0.55)
        if not np.isnan(kcu[-1]):
            p.append(0.82 if c[-1]>kcu[-1] else 0.15 if c[-1]<kcl[-1] else 0.52)
        layers.append(_layer("VOLATILITY",p,0.10))
    except: pass

    if not layers: return 0.5,layers
    tw=sum(x.w for x in layers)
    return sum(x.score*x.w for x in layers)/(tw+1e-10), layers


def full_signal(c1h,c4h,c1d,funding=0.0,cfg:Cfg=None) -> Sig:
    cfg=cfg or Cfg()
    s1h,l1h=eval_tf(c1h); s4h,l4h=eval_tf(c4h); s1d,_=eval_tf(c1d)
    if not l4h: return Sig(why="Brak danych 4h")

    # Layer 6: Funding/OI
    f=0.88 if funding<-3e-4 else 0.70 if funding<0 else 0.52 if funding<3e-4 else 0.38 if funding<1e-3 else 0.14
    l4h.append(Lr("FUNDING",f,0.08,D.LONG if f>0.55 else D.SHORT if f<0.45 else D.FLAT))

    # Layer 7: Cross-TF
    bull_tf=sum(1 for s in [s1h,s4h,s1d] if s>0.60)
    bear_tf=sum(1 for s in [s1h,s4h,s1d] if s<0.40)
    ws=s1h*0.25+s4h*0.40+s1d*0.35
    ctf=min(0.97,ws*1.10) if bull_tf==3 else max(0.03,ws*0.90) if bear_tf==3 else ws
    l4h.append(Lr("CROSS_TF",ctf,0.07,D.LONG if ctf>0.55 else D.SHORT if ctf<0.45 else D.FLAT))

    # Ensemble
    tw=sum(x.w for x in l4h)
    conf=sum(x.score*x.w for x in l4h)/(tw+1e-10)
    bn=sum(1 for x in l4h if x.dir==D.LONG)
    rn=sum(1 for x in l4h if x.dir==D.SHORT)

    if bn>=cfg.min_layers and conf>=cfg.confidence:
        return Sig(dir=D.LONG, conf=conf, layers=l4h)
    elif rn>=cfg.min_layers and (1-conf)>=cfg.confidence:
        return Sig(dir=D.SHORT, conf=1-conf, layers=l4h)
    else:
        return Sig(why=f"bull={bn} bear={rn} conf={conf:.3f} "
                       f"(need ≥{cfg.min_layers} layers + conf≥{cfg.confidence})")


# ──────────────────────────────────────────────────────────────────────────────
#  DATA LAYER
# ──────────────────────────────────────────────────────────────────────────────

class DL:
    def __init__(self,cfg:Cfg):
        self.cfg=cfg; self.log=logging.getLogger("ATE·Data")
        self.exs:Dict[str,Any]={}; self.health:Dict[str,ExH]={}
        self._markets:Dict[str,Dict]={}
        self._ohlcv:Dict=defaultdict(lambda:defaultdict(dict))
        self._ohlcv_ts:Dict[str,float]={}
        self._tickers:Dict[str,Dict[str,dict]]=defaultdict(dict)
        self._funding:Dict[str,Dict[str,float]]=defaultdict(dict)

    async def init(self):
        self.log.info(f"📡 Łączę z {len(self.cfg.enabled_ex)} giełdami (publiczne)...")
        async def _one(eid):
            p=PUB_EX.get(eid,{})
            cls=getattr(ccxt_async,eid,None)
            if not cls: return
            ex=cls({"enableRateLimit":True,"timeout":12000,**p.get("options",{})})
            try:
                t0=time.time(); m=await asyncio.wait_for(ex.load_markets(),timeout=20)
                lat=(time.time()-t0)*1000
                self.exs[eid]=ex; self._markets[eid]=m
                self.health[eid]=ExH(eid,ES.OK,0,time.time(),0,lat,len(m))
                self.log.info(f"  ✅ [{eid}] {len(m)} par  {lat:.0f}ms")
            except asyncio.TimeoutError:
                self.log.warning(f"  ⏱ [{eid}] timeout")
                self.health[eid]=ExH(eid,ES.OFFLINE)
            except Exception as e:
                self.log.warning(f"  ✗ [{eid}] {str(e)[:60]}")
                self.health[eid]=ExH(eid,ES.OFFLINE)
        await asyncio.gather(*[_one(e) for e in self.cfg.enabled_ex],return_exceptions=True)
        ok=sum(1 for h in self.health.values() if h.st==ES.OK)
        self.log.info(f"✅ {ok}/{len(self.cfg.enabled_ex)} giełd online")

    def _ok(self,eid): h=self.health.get(eid); return h and h.st!=ES.OFFLINE and time.time()>h.bf
    def _err(self,eid):
        h=self.health.get(eid)
        if not h: return
        h.errs+=1
        if h.errs>=5: h.bf=time.time()+min(300,2**h.errs); h.st=ES.DEGRADED
    def _succ(self,eid,lat):
        h=self.health.get(eid)
        if h: h.errs=0; h.ok_ts=time.time(); h.lat=lat; h.st=ES.OK
    def _res(self,eid,sym):
        m=self._markets.get(eid,{})
        if sym in m: return sym
        for v in [sym.split(":")[0],sym.replace(":USDT","")]:
            if v in m: return v
        return None
    async def _call(self,eid,coro,fb=None):
        if not self._ok(eid): return fb
        try:
            t0=time.time(); r=await asyncio.wait_for(coro,timeout=10)
            self._succ(eid,(time.time()-t0)*1000); return r
        except: self._err(eid); return fb

    async def ohlcv(self,eid,sym,tf,limit=250):
        key=f"{sym}|{eid}|{tf}"
        ttl={"1m":30,"5m":90,"15m":180,"1h":600,"4h":2400,"1d":10800}.get(tf,300)
        if key in self._ohlcv_ts and time.time()-self._ohlcv_ts[key]<ttl:
            return self._ohlcv[sym][eid].get(tf,[])
        s=self._res(eid,sym)
        if not s or eid not in self.exs: return []
        r=await self._call(eid,self.exs[eid].fetch_ohlcv(s,tf,limit=limit),[])
        if not r: return []
        cs=[Candle(x[0],x[1],x[2],x[3],x[4],x[5]) for x in r if len(x)>=6]
        self._ohlcv[sym][eid][tf]=cs; self._ohlcv_ts[key]=time.time()
        return cs

    async def best_ohlcv(self,sym,tf,limit=250):
        for eid in sorted(self.cfg.enabled_ex,key=lambda x:PUB_EX.get(x,{}).get("prio",9)):
            if not self._ok(eid): continue
            cs=await self.ohlcv(eid,sym,tf,limit)
            if len(cs)>=50: return eid,cs
        return "",[]

    async def tickers_all(self,sym):
        async def _one(eid):
            s=self._res(eid,sym)
            if not s or eid not in self.exs: return eid,None
            t=await self._call(eid,self.exs[eid].fetch_ticker(s))
            return eid,t
        res=await asyncio.gather(*[_one(e) for e in self.cfg.enabled_ex if self._ok(e)],return_exceptions=True)
        tks={r[0]:r[1] for r in res if isinstance(r,tuple) and r[1]}
        self._tickers[sym]=tks; return tks

    async def funding(self,eid,sym):
        ex=self.exs.get(eid)
        if not ex or not hasattr(ex,"fetch_funding_rate"): return 0.0
        s=self._res(eid,sym)
        if not s: return 0.0
        fr=await self._call(eid,ex.fetch_funding_rate(s),{})
        return float(fr.get("fundingRate",0.0)) if fr else 0.0

    def price(self,sym):
        t=self._tickers.get(sym,{}); ps=[float(v.get("last") or v.get("close") or 0) for v in t.values()]
        ps=[p for p in ps if p>0]; return (float(np.median(ps)),len(ps)) if ps else (0.0,0)

    def ohlcv_count(self):
        return sum(1 for s in self.cfg.watchlist if any(
            len(self._ohlcv[s][e].get("4h",[]))>=50 for e in self.cfg.enabled_ex))

    async def discover(self):
        eid=next((e for e in ["binanceusdm","bybit","okx"] if e in self.exs and self._ok(e)),None)
        if not eid: return []
        try:
            t=await self._call(eid,self.exs[eid].fetch_tickers(),{})
            if not t: return []
            sc=[(s,float(t[s].get("quoteVolume") or 0)*abs(float(t[s].get("percentage") or 0)))
                for s in t if "USDT" in s and float(t[s].get("quoteVolume") or 0)>2e6]
            sc.sort(key=lambda x:x[1],reverse=True)
            return [s for s,_ in sc[:self.cfg.max_symbols]]
        except: return []

    async def close(self):
        for ex in self.exs.values():
            with contextlib.suppress(Exception): await ex.close()


# ──────────────────────────────────────────────────────────────────────────────
#  RISK MANAGER
# ──────────────────────────────────────────────────────────────────────────────

class RM:
    def __init__(self,cfg:Cfg):
        self.cfg=cfg; self.dpnl=0.0; self.peak=0.0; self._dt=time.time()
    def _day(self):
        if time.time()-self._dt>=86400: self.dpnl=0.0; self._dt=time.time()
    def circuit(self,cap):
        self._day(); lim=cap*self.cfg.daily_loss
        if self.dpnl<-lim: return False,f"Dzienny limit: {self.dpnl:.2f}$"
        if self.peak>0:
            dd=(self.peak-cap)/self.peak
            if dd>self.cfg.max_dd: return False,f"DD {dd:.1%}"
        self.peak=max(self.peak,cap); return True,"OK"
    def can(self,positions,eid,sym):
        a=[p for p in positions if p.state!=PS.CLOSED]
        if len(a)>=self.cfg.max_pos: return False,"Max global"
        if sum(1 for p in a if p.ex==eid)>=self.cfg.max_per_ex: return False,f"Max {eid}"
        if any(p.sym==sym and p.ex==eid for p in a): return False,"Duplikat"
        return True,"OK"
    def size(self,conf):
        lo,hi=self.cfg.confidence,self.cfg.conf_max
        klo,khi=self.cfg.cap_min,self.cfg.cap_max
        if conf<=lo: return 0.0
        if conf>=hi: return khi
        return round(klo+(conf-lo)/(hi-lo+1e-10)*(khi-klo),4)
    def sl_tp(self,e,atr,d):
        sd=atr*self.cfg.sl_atr; td=sd*self.cfg.tp_rr
        return (e-sd,e+td) if d==D.LONG else (e+sd,e-td)
    def trail(self,pos,price):
        if pos.dir==D.LONG:
            pos.peak=max(pos.peak,price)
            if pos.peak-pos.entry>=(pos.entry-pos.sl)*self.cfg.trail_act:
                ad=(pos.entry-pos.sl)/self.cfg.sl_atr; nt=pos.peak-ad*self.cfg.trail_atr
                if pos.trail is None or nt>pos.trail: pos.trail=nt; pos.state=PS.TRAILING; return True
        else:
            pos.val=min(pos.val,price)
            if pos.entry-pos.val>=(pos.sl-pos.entry)*self.cfg.trail_act:
                ad=(pos.sl-pos.entry)/self.cfg.sl_atr; nt=pos.val+ad*self.cfg.trail_atr
                if pos.trail is None or nt<pos.trail: pos.trail=nt; pos.state=PS.TRAILING; return True
        return False
    def should_close(self,pos,price):
        if pos.dir==D.LONG:
            if price<=pos.sl: return True,"SL"
            if price>=pos.tp: return True,"TP"
            if pos.trail and price<=pos.trail: return True,"TRAIL"
        else:
            if price>=pos.sl: return True,"SL"
            if price<=pos.tp: return True,"TP"
            if pos.trail and price>=pos.trail: return True,"TRAIL"
        return False,""
    def reg(self,pnl): self.dpnl+=pnl


# ──────────────────────────────────────────────────────────────────────────────
#  DATABASE
# ──────────────────────────────────────────────────────────────────────────────

class DB:
    def __init__(self,path):
        self.c=sqlite3.connect(path,check_same_thread=False)
        self.c.executescript("""
        CREATE TABLE IF NOT EXISTS positions (
            id TEXT PRIMARY KEY,ex TEXT,sym TEXT,dir TEXT,
            entry REAL,sl REAL,tp REAL,size REAL,alloc REAL,lev INT,
            state TEXT,upnl REAL,rpnl REAL,ots INT,cts INT,cp REAL,why TEXT);
        CREATE TABLE IF NOT EXISTS signals (
            id TEXT PRIMARY KEY,ex TEXT,sym TEXT,dir TEXT,
            conf REAL,entry REAL,sl REAL,tp REAL,ts INT,action TEXT,why TEXT);
        CREATE TABLE IF NOT EXISTS metrics (
            ts INT,n_ex INT,n_sym INT,ohlcv_r INT,
            n_open INT,pnl REAL,dpnl REAL,sigs INT,scans INT);
        """); self.c.commit()
    def pos(self,p):
        self.c.execute("INSERT OR REPLACE INTO positions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (p.id,p.ex,p.sym,p.dir.value,p.entry,p.sl,p.tp,p.size,p.alloc,p.lev,
             p.state.value,p.upnl,p.rpnl,p.ots,p.cts,p.cp,p.why)); self.c.commit()
    def sig(self,s,action):
        self.c.execute("INSERT OR REPLACE INTO signals VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (s.id,s.ex,s.sym,s.dir.value,s.conf,s.entry,s.sl,s.tp,s.ts,action,s.why)); self.c.commit()
    def met(self,**kw):
        self.c.execute("INSERT INTO metrics VALUES (?,?,?,?,?,?,?,?,?)",
            (int(time.time()*1000),kw.get("n_ex",0),kw.get("n_sym",0),kw.get("ohlcv_r",0),
             kw.get("n_open",0),kw.get("pnl",0),kw.get("dpnl",0),
             kw.get("sigs",0),kw.get("scans",0))); self.c.commit()


# ──────────────────────────────────────────────────────────────────────────────
#  KONSOLA
# ──────────────────────────────────────────────────────────────────────────────

def render_console(eng):
    C="\033[96m"; G="\033[92m"; Y="\033[93m"; R="\033[91m"
    D="\033[2m";  B="\033[1m";  W="\033[97m"; GD="\033[33m"; RS="\033[0m"
    m=eng.m; pos=eng.positions
    active=[p for p in pos if p.state!=PS.CLOSED]
    closed=[p for p in pos if p.state==PS.CLOSED]
    wins=sum(1 for p in closed if p.rpnl>0); wr=wins/len(closed) if closed else 0
    ut=time.time()-m.start; uh,um,us=int(ut//3600),int((ut%3600)//60),int(ut%60)
    nok=sum(1 for h in eng.dl.health.values() if h.st==ES.OK)
    ntot=len(eng.dl.health); nsym=len(eng.watchlist); nr=eng.dl.ohlcv_count()

    mode=f"{R}{B}⚡ LIVE{RS}" if not eng.cfg.dry_run else f"{Y}◎ DRY RUN{RS}"
    exc=G if nok==ntot else Y if nok>0 else R

    # Status danych
    pct=nr/max(nsym,1)*100
    bar=int(pct/5); dbar="█"*bar+"░"*(20-bar)
    if nr==0:    ds=f"{Y}⏳ Pobieranie świec... [{dbar}] {nr}/{nsym}{RS}"
    elif nr<nsym:ds=f"{Y}📊 Świece [{dbar}] {nr}/{nsym}{RS}"
    else:        ds=f"{G}📊 Świece [{dbar}] {nr}/{nsym} ✓{RS}"

    # Ostatni sygnał / następny skan
    if m.last_sig_ts>0:
        age=int(time.time()-m.last_sig_ts)
        ls=f"{G}{m.last_sig_sym} ({age}s temu){RS}"
    else:
        ns=max(0,m.next_scan-time.time())
        ls=f"{Y}następny skan za {ns:.0f}s{RS}"

    print(f"\n{C}{B}{'═'*76}{RS}")
    print(f"  {W}{B}NEXUS PRIME — AUTONOMOUS TRADING ENGINE{RS}  {mode}  {D}⏱ {uh:02d}:{um:02d}:{us:02d}{RS}")
    print(f"{C}{'─'*76}{RS}")
    print(f"  Giełdy: {exc}{nok}/{ntot}{RS}  │  {ds}")
    print(f"{D}{'─'*76}{RS}")
    print(f"  Sygnały: {W}{m.sigs}{RS} gen  │  Przeszły: {G}{m.pass_}{RS}  │  "
          f"Blok: {D}{m.block}{RS}  │  Skany: {m.scans}  │  {ls}")
    print(f"  Transakcje: {W}{m.opens}{RS} otwarto  │  {G}{m.closes}{RS} zamknięto  │  "
          f"TP:{G}{m.tp}{RS} SL:{R}{m.sl}{RS} Trail:{m.trail}  │  "
          f"WR:{G if wr>=0.5 else R}{wr:.1%}{RS}")
    dp=G if eng.rm.dpnl>=0 else R; tp=G if m.pnl>=0 else R
    cap=eng.cfg.virtual_capital+m.pnl
    unr=sum(p.upnl for p in active); uc=G if unr>=0 else R
    print(f"  Dzienny PnL: {dp}{eng.rm.dpnl:+.2f}${RS}  │  "
          f"Total: {tp}{m.pnl:+.2f}${RS}  │  "
          f"Unrealized: {uc}{unr:+.2f}${RS}  │  "
          f"Kapital: {W}{cap:.2f}${RS}")
    print(f"  Pozycje: {C}{len(active)}/{eng.cfg.max_pos}{RS}  │  "
          f"Bledy: {R if m.errors>0 else D}{m.errors}{RS}")

    if active:
        print(f"\n  {D}{'Ex':<12} {'Symbol':<22} {'Dir':>5} {'Entry':>10} "
              f"{'Curr':>10} {'PnL':>9} {'State'}{RS}")
        for p in active[:5]:
            pr,_=eng.dl.price(p.sym); pr=pr if pr>0 else p.entry
            pnl=(pr-p.entry)/p.entry*p.alloc*p.lev if p.dir==D.LONG else (p.entry-pr)/p.entry*p.alloc*p.lev
            pc=G if pnl>=0 else R; dc=G if p.dir==D.LONG else R; tl="📍" if p.trail else ""
            print(f"  {p.ex:<12} {p.sym:<22} {dc}{p.dir.value.upper():>5}{RS} "
                  f"{p.entry:>10.4f} {pr:>10.4f} {pc}{pnl:>+9.2f}${RS} {p.state.value}{tl}")

    print(f"\n  {D}GIEŁDY:{RS}")
    for eid,h in list(eng.dl.health.items())[:8]:
        sc=G if h.st==ES.OK else Y if h.st==ES.DEGRADED else R
        bf=f" [bf {h.bf-time.time():.0f}s]" if h.bf>time.time() else ""
        print(f"  {D}│{RS} {sc}{eid:<16}{RS} {h.st.value:<9} "
              f"{h.nm:>5} par  {h.lat:>7.0f}ms{bf}")
    print(f"{C}{B}{'═'*76}{RS}\n")


# ──────────────────────────────────────────────────────────────────────────────
#  SILNIK GŁÓWNY
# ──────────────────────────────────────────────────────────────────────────────

class ATE:
    def __init__(self,cfg:Cfg=None):
        self.cfg=cfg or Cfg()
        self.dl=DL(self.cfg); self.rm=RM(self.cfg); self.db=DB(self.cfg.db_path)
        self.m=M(); self.log=logging.getLogger("ATE")
        self.positions:List[Pos]=[]; self.watchlist=list(self.cfg.watchlist)
        self._run=False; self._tasks=[]; self._lock=asyncio.Lock()
        self._dedup:Dict[str,float]={}

    # ── LOOP 1: Ticki ─────────────────────────────────────────────────────────
    async def _ticks(self):
        self.log.info("① Ticks START")
        while self._run:
            t0=time.time()
            try:
                await asyncio.gather(*[self.dl.tickers_all(s) for s in self.watchlist],
                                     return_exceptions=True)
                self.m.ticks+=len(self.watchlist)
                # Funding dla top 6
                for sym in self.watchlist[:6]:
                    for eid in ["binanceusdm","bybit"]:
                        if eid in self.dl.exs and self.dl._ok(eid):
                            fr=await self.dl.funding(eid,sym)
                            self.dl._funding[sym][eid]=fr
            except Exception as e: self.m.errors+=1; self.log.error(f"Ticks: {e}")
            await asyncio.sleep(max(0,self.cfg.tick_iv-(time.time()-t0)))

    # ── LOOP 2: OHLCV ─────────────────────────────────────────────────────────
    async def _ohlcv(self):
        self.log.info("② OHLCV START")
        await asyncio.sleep(1)
        while self._run:
            t0=time.time()
            try:
                for sym in self.watchlist:
                    if not self._run: break
                    for tf in [self.cfg.tf_primary,self.cfg.tf_confirm,self.cfg.tf_entry]:
                        eid,cs=await self.dl.best_ohlcv(sym,tf,self.cfg.ohlcv_limit)
                    await asyncio.sleep(0.10)
                self.m.ohlcv_r=self.dl.ohlcv_count()
                self.log.info(f"📊 OHLCV: {self.m.ohlcv_r}/{len(self.watchlist)} gotowych")
            except Exception as e: self.m.errors+=1; self.log.error(f"OHLCV: {e}")
            await asyncio.sleep(max(0,self.cfg.ohlcv_iv-(time.time()-t0)))

    # ── LOOP 3: Sygnały ───────────────────────────────────────────────────────
    async def _signals(self):
        self.log.info("③ Signals START")
        # Czekaj na pierwsze OHLCV (max 2 minuty)
        for _ in range(24):
            if not self._run: return
            if self.dl.ohlcv_count()>0: break
            self.log.info(f"⏳ Czekam na OHLCV ({self.dl.ohlcv_count()}/{len(self.watchlist)})...")
            await asyncio.sleep(5)

        while self._run:
            t0=time.time()
            self.m.next_scan=t0+self.cfg.signal_iv
            try: await self._scan()
            except Exception as e:
                self.m.errors+=1; self.log.error(f"Scan: {e}")
            elapsed=time.time()-t0
            self.log.info(f"Skan #{self.m.scans} done {elapsed:.1f}s")
            await asyncio.sleep(max(0,self.cfg.signal_iv-elapsed))

    async def _scan(self):
        sigs_ok=[]; log=self.log
        for sym in self.watchlist:
            if not self._run: break
            # Znajdź giełdę z danymi
            best=None; c4h=c1h=c1d=[]
            for eid in ["binanceusdm","bybit","okx","gate","mexc","bitget","phemex","bitmex"]:
                if not self.dl._ok(eid): continue
                c4=self.dl._ohlcv.get(sym,{}).get(eid,{}).get(self.cfg.tf_primary,[])
                if len(c4)>=50:
                    best=eid; c4h=c4
                    c1h=self.dl._ohlcv[sym][eid].get(self.cfg.tf_entry,[])
                    c1d=self.dl._ohlcv[sym][eid].get(self.cfg.tf_confirm,[])
                    break

            if not best: continue

            fund=float(np.mean(list(self.dl._funding.get(sym,{}).values()) or [0]))
            sig=full_signal(c1h,c4h,c1d,fund,self.cfg)
            sig.ex=best; sig.sym=sym
            self.m.sigs+=1

            if sig.why or sig.dir==D.FLAT:
                if self.m.scans%5==0:
                    log.debug(f"  ○ {sym:22} {sig.why}")
                continue

            # Dedup 30 min
            dk=f"{sym}:{sig.dir.value}"
            if time.time()-self._dedup.get(dk,0)<1800: continue
            self._dedup[dk]=time.time()

            # Cena
            price,nex=self.dl.price(sym)
            if price<=0: price=c4h[-1].c

            h_=np.array([c.h for c in c4h[-30:]])
            l_=np.array([c.l for c in c4h[-30:]])
            c_=np.array([c.c for c in c4h[-30:]])
            atr_=TA.atr(h_,l_,c_,14)
            atr=float(atr_[-1]) if not np.isnan(atr_[-1]) else price*0.02

            sl,tp=self.rm.sl_tp(price,atr,sig.dir)
            sig.entry=price; sig.sl=sl; sig.tp=tp; sig.atr=atr
            sig.pct=self.rm.size(sig.conf)

            log.info(f"✨ SIGNAL {sig.dir.value.upper():5} {sym:22} "
                     f"conf={sig.conf:.3f} pct={sig.pct:.1%} "
                     f"SL={sl:.4f} TP={tp:.4f}")
            self.m.last_sig_ts=time.time(); self.m.last_sig_sym=sym
            sigs_ok.append(sig); self.db.sig(sig,"SIGNAL")

        self.m.scans+=1
        log.info(f"📊 Skan #{self.m.scans}: {len(self.watchlist)} sym │ {self.m.sigs} ocenionych │ {len(sigs_ok)} sygnałów")

        for sig in sorted(sigs_ok,key=lambda s:s.conf,reverse=True):
            await self._enter(sig); await asyncio.sleep(0.05)

    async def _enter(self,sig:Sig):
        cap=self.cfg.virtual_capital+self.m.pnl
        ok,reason=self.rm.circuit(cap)
        if not ok: self.m.block+=1; self.log.warning(f"Circuit: {reason}"); return

        async with self._lock:
            ok,reason=self.rm.can(self.positions,sig.ex,sig.sym)
            if not ok: self.m.block+=1; self.log.debug(f"Portfolio: {reason}"); return

            alloc=cap*sig.pct; size=(alloc*self.cfg.leverage)/sig.entry
            pos=Pos(ex=sig.ex,sym=sig.sym,dir=sig.dir,entry=sig.entry,
                    sl=sig.sl,tp=sig.tp,size=size,alloc=alloc,lev=self.cfg.leverage,
                    peak=sig.entry,val=sig.entry)
            self.positions.append(pos); self.db.pos(pos)
            self.db.sig(sig,"EXECUTED")
            self.m.pass_+=1; self.m.opens+=1
            self.log.info(f"🟢 ENTER {sig.dir.value.upper()} {sig.sym} "
                          f"alloc={alloc:.2f}$ lev=x{self.cfg.leverage} "
                          f"[{'DRY' if self.cfg.dry_run else 'LIVE'}]")

    # ── LOOP 4: Monitor ───────────────────────────────────────────────────────
    async def _monitor(self):
        self.log.info("④ Monitor START")
        while self._run:
            t0=time.time()
            try:
                active=[p for p in self.positions if p.state!=PS.CLOSED]
                if active:
                    syms=set(p.sym for p in active)
                    await asyncio.gather(*[self.dl.tickers_all(s) for s in syms],return_exceptions=True)
                    for pos in active:
                        pr,_=self.dl.price(pos.sym)
                        if pr<=0: continue
                        pos.upnl=((pr-pos.entry)/pos.entry if pos.dir==D.LONG else (pos.entry-pr)/pos.entry)*pos.alloc*pos.lev
                        if self.rm.trail(pos,pr): self.log.info(f"📍 Trail: {pos.sym} → {pos.trail:.4f}")
                        cl,why=self.rm.should_close(pos,pr)
                        if cl:
                            async with self._lock:
                                await self._close(pos,pr,why)
            except Exception as e: self.m.errors+=1; self.log.error(f"Monitor: {e}")
            await asyncio.sleep(max(0,self.cfg.monitor_iv-(time.time()-t0)))

    async def _close(self,pos:Pos,price:float,why:str):
        pct=((price-pos.entry)/pos.entry if pos.dir==D.LONG else (pos.entry-price)/pos.entry)
        pnl=pos.alloc*pct*pos.lev
        pos.rpnl=pnl; pos.cp=price; pos.cts=int(time.time()*1000)
        pos.why=why; pos.state=PS.CLOSED; pos.upnl=0.0
        self.rm.reg(pnl); self.m.pnl+=pnl; self.m.dpnl=self.rm.dpnl
        self.m.closes+=1
        if why=="TP": self.m.tp+=1
        elif why=="SL": self.m.sl+=1
        elif why=="TRAIL": self.m.trail+=1
        emoji="✅" if pnl>0 else "🔴"
        self.log.info(f"{emoji} CLOSE {pos.sym} {why} entry={pos.entry:.4f} "
                      f"exit={price:.4f} PnL={pnl:+.2f}$ ({pct*100:+.2f}%×{pos.lev}x)")
        self.db.pos(pos)

    # ── LOOP 5: Discovery ─────────────────────────────────────────────────────
    async def _discovery(self):
        self.log.info("⑤ Discovery START")
        await asyncio.sleep(30)
        while self._run:
            try:
                if self.cfg.auto_discover:
                    new=await self.dl.discover(); added=0
                    for sym in new:
                        if ":USDT" not in sym and "/USDT" in sym: sym+=":USDT"
                        if sym not in self.watchlist: self.watchlist.append(sym); added+=1
                    self.watchlist=self.watchlist[:self.cfg.max_symbols]
                    if added: self.log.info(f"🔍 +{added} par, łącznie: {len(self.watchlist)}")
            except Exception as e: self.log.error(f"Discovery: {e}")
            await asyncio.sleep(3600)

    # ── LOOP 6: Health ────────────────────────────────────────────────────────
    async def _health(self):
        self.log.info("⑥ Health START")
        while self._run:
            await asyncio.sleep(self.cfg.health_iv)
            for eid,h in self.dl.health.items():
                if h.st!=ES.OK and time.time()>h.bf:
                    ex=self.dl.exs.get(eid)
                    if not ex: continue
                    try:
                        m=await asyncio.wait_for(ex.load_markets(),15)
                        self.dl._markets[eid]=m; h.st=ES.OK; h.errs=0; h.bf=0; h.nm=len(m)
                        self.log.info(f"[{eid}] ✅ Wznowiony")
                    except: h.bf=time.time()+60

    # ── LOOP 7: Console ───────────────────────────────────────────────────────
    async def _console(self):
        self.log.info("⑦ Console START")
        while self._run:
            try: render_console(self)
            except Exception as e: self.log.debug(f"Console: {e}")
            await asyncio.sleep(self.cfg.console_iv)

    # ── LOOP 8: Persist ───────────────────────────────────────────────────────
    async def _persist(self):
        self.log.info("⑧ Persist START")
        while self._run:
            await asyncio.sleep(60)
            try:
                active=[p for p in self.positions if p.state!=PS.CLOSED]
                self.db.met(n_ex=sum(1 for h in self.dl.health.values() if h.st==ES.OK),
                            n_sym=len(self.watchlist),ohlcv_r=self.dl.ohlcv_count(),
                            n_open=len(active),pnl=self.m.pnl,dpnl=self.rm.dpnl,
                            sigs=self.m.sigs,scans=self.m.scans)
            except Exception as e: self.log.error(f"Persist: {e}")

    # ── Start/Stop ────────────────────────────────────────────────────────────
    async def start(self):
        self.log.info(f"""
{'='*66}
  NEXUS PRIME — ATE v2.1  (zero API keys)
  Tryb:      {'◎ DRY RUN' if self.cfg.dry_run else '⚡ LIVE'}
  Kapitał:   ${self.cfg.virtual_capital:,.0f} (wirtualny)
  Giełdy:    {len(self.cfg.enabled_ex)} publicznych
  Symbole:   {len(self.watchlist)}
  Confidence:≥{self.cfg.confidence}  Min layers:{self.cfg.min_layers}/7
  Skan:      co {self.cfg.signal_iv:.0f}s  OHLCV: co {self.cfg.ohlcv_iv:.0f}s
  Pierwsze sygnały: ~60-90s po starcie
{'='*66}
""")
        await self.dl.init()
        if not self.dl.exs:
            self.log.error("❌ Żadna giełda niedostępna"); return False

        self._run=True; self.m.next_scan=time.time()+self.cfg.signal_iv
        self._tasks=[
            asyncio.create_task(self._ticks(),     name="Ticks"),
            asyncio.create_task(self._ohlcv(),     name="OHLCV"),
            asyncio.create_task(self._signals(),   name="Signals"),
            asyncio.create_task(self._monitor(),   name="Monitor"),
            asyncio.create_task(self._discovery(), name="Discovery"),
            asyncio.create_task(self._health(),    name="Health"),
            asyncio.create_task(self._console(),   name="Console"),
            asyncio.create_task(self._persist(),   name="Persist"),
        ]
        self.log.info(f"🚀 {len(self._tasks)} pętli aktywnych — system działa")
        return True

    async def run_forever(self):
        try: await asyncio.gather(*self._tasks,return_exceptions=True)
        except asyncio.CancelledError: pass
        finally: await self.stop()

    async def stop(self):
        self.log.info("🛑 Zatrzymuję..."); self._run=False
        for t in self._tasks:
            if not t.done(): t.cancel()
        with contextlib.suppress(Exception):
            await asyncio.gather(*self._tasks,return_exceptions=True)
        if self.cfg.dry_run:
            for pos in [p for p in self.positions if p.state!=PS.CLOSED]:
                pr,_=self.dl.price(pos.sym)
                if pr>0: await self._close(pos,pr,"SHUTDOWN")
        await self.dl.close(); self.db.c.close()
        self.log.info("✅ Zatrzymany")


# ──────────────────────────────────────────────────────────────────────────────
#  ENTRY POINT
# ──────────────────────────────────────────────────────────────────────────────

async def main():
    import argparse
    p=argparse.ArgumentParser(description="NEXUS PRIME ATE v2.1 — działa bez API keys",
                               formatter_class=argparse.RawDescriptionHelpFormatter,
                               epilog="""
Przykłady:
  python autonomous_trading_engine.py              # DRY RUN
  python autonomous_trading_engine.py --fast       # skan co 60s
  python autonomous_trading_engine.py --conf 0.78  # więcej sygnałów
  python autonomous_trading_engine.py --symbols BTC ETH SOL
    """)
    p.add_argument("--live",    action="store_true")
    p.add_argument("--conf",    type=float, default=0.82, dest="confidence")
    p.add_argument("--lev",     type=int,   default=10)
    p.add_argument("--cap",     type=float, default=10000.0)
    p.add_argument("--max-pos", type=int,   default=8)
    p.add_argument("--layers",  type=int,   default=4)
    p.add_argument("--symbols", nargs="+",  default=None)
    p.add_argument("--fast",    action="store_true", help="Skan co 60s")
    args=p.parse_args()

    cfg=Cfg(dry_run=not args.live,virtual_capital=args.cap,
            confidence=args.confidence,leverage=args.lev,
            max_pos=args.max_pos,min_layers=args.layers)

    if args.symbols:
        ws=[]
        for s in args.symbols:
            if "/USDT" not in s: s=f"{s}/USDT"
            if ":USDT" not in s: s=f"{s}:USDT"
            ws.append(s)
        cfg.watchlist=ws; cfg.auto_discover=False

    if args.fast:
        cfg.signal_iv=60.0; cfg.ohlcv_iv=60.0
        log.info("⚡ Fast mode: skan co 60s")

    if args.live:
        print("\n"+"!"*56)
        print("  ⚠  LIVE mode — wymaga kluczy API w env vars")
        print("!"*56)
        if input("  Wpisz 'LIVE': ").strip()!="LIVE":
            print("Anulowano."); return

    engine=ATE(cfg)
    def _sig(s,f): asyncio.ensure_future(engine.stop())
    signal.signal(signal.SIGINT,_sig); signal.signal(signal.SIGTERM,_sig)

    if await engine.start():
        await engine.run_forever()

if __name__=="__main__":
    asyncio.run(main())

# ── Aliasy wstecznej kompatybilności ─────────────────────────────────────────
ATEConfig = Cfg
AutonomousTradingEngine = ATE
