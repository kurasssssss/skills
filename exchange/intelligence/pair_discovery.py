"""
QUANTUM TRADER — Dynamic Pair Discovery & Expansion Engine
===========================================================
System który SAMODZIELNIE odkrywa, ocenia i dodaje nowe pary walutowe.

ALGORYTM EKSPANSJI:
═══════════════════
1. SCAN — Skanuj CAŁĄ giełdę (setki par) co godzinę
2. SCORE — Oceń każdą parę wg kryteriów zysku:
   - Volume score (płynność)
   - Volatility score (możliwy ruch)
   - Spread score (koszt wejścia)
   - Trend consistency (przewidywalność)
   - Anomaly score (unikalne wzorce)
3. FILTER — Filtruj przez minima (min vol, max spread, min płynność)
4. TEST — Dodaj obiecujące pary do "sandbox" (paper trading)
5. PROMOTE — Promuj do live handlu po N udanych transakcjach w sandbox
6. DEMOTE — Usuwaj pary które przestały działać

KATEGORIE PAR:
══════════════
- TIER_1: BTC, ETH, BNB, SOL — zawsze aktywne
- TIER_2: Top 20 alts — duża płynność
- TIER_3: Mid-cap alts — wykryte okazje
- TIER_4: Micro-cap — wysokie ryzyko, wysokie zyski (małe pozycje)
- STABLECOINS: USDT-based arbitrage
- PERPS: Perpetual futures z funding rate okazjami

SCORING MODEL:
══════════════
Każda para dostaje score [0-100]:
  Volume Score   = log(daily_volume_usd / 1M) × 15
  Volatility     = min(20, daily_range_pct × 10)
  Spread Score   = (1 - spread_pct / max_spread) × 20
  Trend Score    = consistency_pct × 15
  Anomaly Score  = detected_anomalies × 10
  History Score  = past_performance × 20
"""

import asyncio
import numpy as np
import logging
import time
import math
import json
import os
import threading
from typing import Dict, List, Optional, Set, Tuple, Any
from dataclasses import dataclass, field
from collections import deque, defaultdict
from enum import Enum

logger = logging.getLogger("quantum.pair_discovery")


# ─── ENUMS & DATA CLASSES ─────────────────────────────────────────────────────

class PairTier(Enum):
    TIER_1   = 1   # BTC, ETH — zawsze
    TIER_2   = 2   # Top 20
    TIER_3   = 3   # Mid-cap, odkryte przez system
    TIER_4   = 4   # Micro-cap, eksperymentalne
    SANDBOX  = 5   # Paper trading — testujemy
    BLACKLIST= 6   # Odrzucone


class PairStatus(Enum):
    ACTIVE    = "ACTIVE"       # Aktywnie handlujemy
    SANDBOX   = "SANDBOX"      # Paper trading test
    WATCHLIST = "WATCHLIST"    # Obserwujemy
    COOLDOWN  = "COOLDOWN"     # Chwilowo wyłączone
    BLACKLIST = "BLACKLIST"    # Zbanowane


@dataclass
class PairProfile:
    """Pełny profil pary walutowej."""
    symbol:    str
    exchange:  str
    
    # Status
    status:    PairStatus = PairStatus.WATCHLIST
    tier:      PairTier   = PairTier.TIER_3
    
    # Market data
    daily_volume_usd:  float = 0.0
    daily_range_pct:   float = 0.0
    current_spread_pct: float = 0.001
    price_usd:         float = 0.0
    market_cap_rank:   int   = 999
    
    # Scoring
    total_score:       float = 0.0
    volume_score:      float = 0.0
    volatility_score:  float = 0.0
    spread_score:      float = 0.0
    trend_score:       float = 0.0
    anomaly_score:     float = 0.0
    history_score:     float = 0.0
    
    # Performance tracking
    sandbox_trades:    int   = 0
    sandbox_wins:      int   = 0
    sandbox_pnl:       float = 0.0
    live_trades:       int   = 0
    live_wins:         int   = 0
    live_pnl:          float = 0.0
    
    # Timing
    discovered_at:     float = field(default_factory=time.time)
    promoted_at:       Optional[float] = None
    last_scored:       float = 0.0
    consecutive_losses: int  = 0
    
    @property
    def sandbox_win_rate(self) -> float:
        return self.sandbox_wins / max(self.sandbox_trades, 1)
    
    @property
    def live_win_rate(self) -> float:
        return self.live_wins / max(self.live_trades, 1)
    
    @property
    def is_ready_for_promotion(self) -> bool:
        """Czy para jest gotowa do live handlu?"""
        return (
            self.sandbox_trades >= 10 and
            self.sandbox_win_rate >= 0.55 and
            self.sandbox_pnl > 0 and
            self.total_score >= 40
        )
    
    @property
    def should_be_demoted(self) -> bool:
        """Czy para powinna być zdegradowana?"""
        return (
            (self.live_trades >= 15 and self.live_win_rate < 0.35) or
            self.consecutive_losses >= 5 or
            (self.live_trades >= 20 and self.live_pnl < -3.0)
        )


@dataclass
class SandboxTrade:
    """Simulated trade w sandbox (paper trading)."""
    symbol:      str
    exchange:    str
    direction:   str
    entry_price: float
    tp_price:    float
    sl_price:    float
    size_usd:    float
    open_time:   float = field(default_factory=time.time)
    closed:      bool  = False
    pnl_pct:     float = 0.0
    exit_reason: str   = ""


# ─── PAIR SCORER ──────────────────────────────────────────────────────────────

class PairScorer:
    """
    Ocenia każdą parę walutową wieloma kryteriami.
    """
    
    # Minimalne wymagania do handlu
    MIN_DAILY_VOLUME   = 5_000_000    # $5M dziennie
    MAX_SPREAD_PCT     = 0.003        # max 0.3% spread
    MIN_DAILY_RANGE    = 1.0          # min 1% dzienny ruch
    
    def score_pair(
        self,
        symbol:           str,
        daily_volume_usd: float,
        daily_range_pct:  float,
        spread_pct:       float,
        price_usd:        float,
        trend_consistency: float = 0.5,
        n_anomalies:      int   = 0,
        past_pnl:         float = 0.0,
        past_trades:      int   = 0,
    ) -> Dict[str, float]:
        """
        Oblicza scores dla pary. Zwraca dict ze wszystkimi wynikami.
        """
        scores = {}
        
        # 1. Volume Score [0-20]
        if daily_volume_usd < 1_000_000:
            scores["volume"] = 0.0
        else:
            vol_log = math.log10(daily_volume_usd / 1_000_000)
            scores["volume"] = min(20.0, vol_log * 6.0)
        
        # 2. Volatility Score [0-20]
        # Optymalny range: 2-8% dziennie
        if daily_range_pct < 0.5:
            scores["volatility"] = 0.0
        elif daily_range_pct > 20:
            scores["volatility"] = 5.0  # zbyt volatile → trudne do przewidzenia
        else:
            # Peak przy 3-5%
            peak = 4.0
            dist = abs(daily_range_pct - peak)
            scores["volatility"] = max(0, 20.0 * math.exp(-0.15 * dist))
        
        # 3. Spread Score [0-20]
        if spread_pct > self.MAX_SPREAD_PCT * 2:
            scores["spread"] = 0.0
        else:
            scores["spread"] = max(0, 20.0 * (1 - spread_pct / (self.MAX_SPREAD_PCT * 2)))
        
        # 4. Trend Consistency [0-15]
        # trend_consistency = % świec w tym samym kierunku co trend
        scores["trend"] = trend_consistency * 15.0
        
        # 5. Anomaly Score [0-15]
        # Bonus za wykryte, exploitable anomalie
        scores["anomaly"] = min(15.0, n_anomalies * 5.0)
        
        # 6. History Score [0-20]
        if past_trades >= 5:
            avg_pnl = past_pnl / past_trades
            scores["history"] = min(20.0, max(-10.0, avg_pnl * 20))
        else:
            scores["history"] = 5.0  # neutral dla nowych par
        
        # Total
        total = sum(scores.values())
        scores["total"] = total
        
        return scores
    
    def is_tradeable(self, volume: float, spread_pct: float, range_pct: float) -> Tuple[bool, str]:
        """Sprawdź minimalne wymagania."""
        if volume < self.MIN_DAILY_VOLUME:
            return False, f"LOW_VOLUME(${volume/1e6:.1f}M < ${self.MIN_DAILY_VOLUME/1e6:.0f}M)"
        if spread_pct > self.MAX_SPREAD_PCT:
            return False, f"HIGH_SPREAD({spread_pct*100:.2f}% > {self.MAX_SPREAD_PCT*100:.1f}%)"
        if range_pct < self.MIN_DAILY_RANGE:
            return False, f"LOW_RANGE({range_pct:.1f}% < {self.MIN_DAILY_RANGE:.1f}%)"
        return True, "OK"


# ─── SANDBOX ENGINE ───────────────────────────────────────────────────────────

class SandboxEngine:
    """
    Paper trading engine dla testowania nowych par.
    Symuluje transakcje bez prawdziwego kapitału.
    """
    
    def __init__(self):
        self.open_trades:   List[SandboxTrade] = []
        self.closed_trades: List[SandboxTrade] = []
        self._lock = threading.Lock()
    
    def open_trade(
        self,
        symbol:      str,
        exchange:    str,
        direction:   str,
        entry_price: float,
        tp_price:    float,
        sl_price:    float,
        size_usd:    float = 100.0,
    ) -> SandboxTrade:
        """Otwórz paper trade."""
        trade = SandboxTrade(
            symbol=symbol, exchange=exchange, direction=direction,
            entry_price=entry_price, tp_price=tp_price,
            sl_price=sl_price, size_usd=size_usd,
        )
        with self._lock:
            self.open_trades.append(trade)
        return trade
    
    def update_prices(self, prices: Dict[str, float]) -> List[SandboxTrade]:
        """
        Aktualizuj ceny i zamknij trade'y które osiągnęły TP/SL.
        Zwraca listę zamkniętych trade'ów.
        """
        closed = []
        with self._lock:
            still_open = []
            for trade in self.open_trades:
                price = prices.get(trade.symbol)
                if price is None:
                    still_open.append(trade)
                    continue
                
                hit_tp = hit_sl = timeout = False
                age_min = (time.time() - trade.open_time) / 60
                
                if trade.direction == "LONG":
                    hit_tp = price >= trade.tp_price
                    hit_sl = price <= trade.sl_price
                else:
                    hit_tp = price <= trade.tp_price
                    hit_sl = price >= trade.sl_price
                
                timeout = age_min > 120  # max 2h
                
                if hit_tp or hit_sl or timeout:
                    exit_price = price
                    if trade.direction == "LONG":
                        pnl = (exit_price - trade.entry_price) / trade.entry_price * 100
                    else:
                        pnl = (trade.entry_price - exit_price) / trade.entry_price * 100
                    
                    pnl -= 0.12  # symulowane opłaty (0.06% × 2)
                    
                    trade.closed      = True
                    trade.pnl_pct     = pnl
                    trade.exit_reason = "TP" if hit_tp else ("SL" if hit_sl else "TIMEOUT")
                    
                    self.closed_trades.append(trade)
                    closed.append(trade)
                else:
                    still_open.append(trade)
            
            self.open_trades = still_open
        
        return closed
    
    def get_stats(self, symbol: str = None, exchange: str = None) -> Dict:
        with self._lock:
            trades = [t for t in self.closed_trades
                     if (symbol is None or t.symbol == symbol) and
                        (exchange is None or t.exchange == exchange)]
        
        if not trades:
            return {"n": 0, "win_rate": 0, "avg_pnl": 0, "total_pnl": 0}
        
        wins = [t for t in trades if t.pnl_pct > 0]
        return {
            "n":         len(trades),
            "win_rate":  len(wins) / len(trades),
            "avg_pnl":   np.mean([t.pnl_pct for t in trades]),
            "total_pnl": sum(t.pnl_pct for t in trades),
            "best":      max(t.pnl_pct for t in trades),
            "worst":     min(t.pnl_pct for t in trades),
        }


# ─── MAIN DISCOVERY ENGINE ────────────────────────────────────────────────────

class PairDiscoveryEngine:
    """
    Główny silnik odkrywania i zarządzania parami walutowymi.
    
    Cykl życia pary:
    DISCOVERED → WATCHLIST → SANDBOX (paper trading) → ACTIVE (live)
                                                    ↘ BLACKLIST (fail)
    """
    
    def __init__(self, exchange_name: str, save_dir: str = "logs/pair_discovery"):
        self.exchange   = exchange_name
        self.save_dir   = save_dir
        os.makedirs(save_dir, exist_ok=True)
        
        self.scorer  = PairScorer()
        self.sandbox = SandboxEngine()
        
        # Baza par
        self.pairs:     Dict[str, PairProfile] = {}
        self.active:    Set[str] = set()
        self.sandbox_pairs: Set[str] = set()
        self.blacklist: Set[str] = set()
        
        # Config
        self.max_active_pairs    = 60
        self.max_sandbox_pairs   = 30
        self.min_score_for_sandbox = 35
        self.min_score_for_active  = 50
        self.sandbox_min_trades    = 10
        self.sandbox_min_winrate   = 0.55
        
        # Scan interval
        self._last_scan  = 0.0
        self._scan_interval = 3600  # skanuj co godzinę
        self._last_save  = 0.0
        
        self._lock = threading.Lock()
        self._load()
        
        # Init tier-1 pairs (always active)
        self._init_tier1()
    
    def _init_tier1(self) -> None:
        """Zawsze aktywne pary tier-1."""
        tier1 = [
            "BTC/USDT", "ETH/USDT", "BNB/USDT", "SOL/USDT",
            "XRP/USDT", "ADA/USDT",
        ]
        for sym in tier1:
            if sym not in self.pairs:
                profile = PairProfile(
                    symbol=sym, exchange=self.exchange,
                    status=PairStatus.ACTIVE, tier=PairTier.TIER_1,
                    total_score=90.0,
                )
                self.pairs[sym] = profile
            self.pairs[sym].status = PairStatus.ACTIVE
            self.pairs[sym].tier   = PairTier.TIER_1
            self.active.add(sym)
    
    # ── PAIR SCANNING ─────────────────────────────────────────────────────────
    
    async def scan_exchange(self, exchange_connector) -> List[str]:
        """
        Skanuje całą giełdę w poszukiwaniu nowych par.
        Zwraca listę nowo odkrytych symboli.
        """
        logger.info(f"🔍 [{self.exchange}] Rozpoczynam skanowanie giełdy...")
        
        try:
            # Pobierz listę wszystkich par (próba)
            all_tickers = await self._fetch_all_tickers(exchange_connector)
        except Exception as e:
            logger.warning(f"Scan failed: {e}")
            return []
        
        newly_discovered = []
        
        for symbol, ticker_data in all_tickers.items():
            # Pomiń jeśli już śledzimy
            if symbol in self.pairs and self.pairs[symbol].status in [
                PairStatus.BLACKLIST, PairStatus.ACTIVE
            ]:
                continue
            
            # Wymagamy pary z USDT
            if not symbol.endswith("/USDT") and not symbol.endswith("USDT"):
                continue
            
            volume = ticker_data.get("volume_usd", 0)
            range_pct = ticker_data.get("range_24h_pct", 0)
            spread_pct = ticker_data.get("spread_pct", 0.002)
            price = ticker_data.get("price", 0)
            
            tradeable, reason = self.scorer.is_tradeable(volume, spread_pct, range_pct)
            if not tradeable:
                continue
            
            # Oceń parę
            scores = self.scorer.score_pair(
                symbol=symbol,
                daily_volume_usd=volume,
                daily_range_pct=range_pct,
                spread_pct=spread_pct,
                price_usd=price,
                past_pnl=self.pairs.get(symbol, PairProfile(symbol, self.exchange)).live_pnl,
                past_trades=self.pairs.get(symbol, PairProfile(symbol, self.exchange)).live_trades,
            )
            
            total_score = scores["total"]
            
            with self._lock:
                if symbol not in self.pairs:
                    profile = PairProfile(
                        symbol=symbol, exchange=self.exchange,
                        daily_volume_usd=volume,
                        daily_range_pct=range_pct,
                        current_spread_pct=spread_pct,
                        price_usd=price,
                        total_score=total_score,
                        status=PairStatus.WATCHLIST,
                        tier=self._classify_tier(volume, range_pct),
                    )
                    self.pairs[symbol] = profile
                    newly_discovered.append(symbol)
                    logger.info(f"💡 [{self.exchange}] Odkryto: {symbol} (score={total_score:.1f})")
                else:
                    # Update scores
                    p = self.pairs[symbol]
                    p.daily_volume_usd   = volume
                    p.daily_range_pct    = range_pct
                    p.current_spread_pct = spread_pct
                    p.total_score        = total_score
                    p.last_scored        = time.time()
        
        # Decyzje o promocji/degradacji
        self._run_lifecycle_decisions()
        
        logger.info(
            f"✅ [{self.exchange}] Skan zakończony: "
            f"{len(newly_discovered)} nowych, "
            f"{len(self.active)} aktywnych, "
            f"{len(self.sandbox_pairs)} w sandbox"
        )
        
        return newly_discovered
    
    async def _fetch_all_tickers(self, exchange_connector) -> Dict[str, Dict]:
        """Pobierz dane dla wszystkich par (uproszczone)."""
        result = {}
        
        # Znane popularne pary do przetestowania (gdyby giełda nie zwraca listy)
        candidates = [
            # Major
            "BTC/USDT", "ETH/USDT", "BNB/USDT", "SOL/USDT", "XRP/USDT",
            "ADA/USDT", "AVAX/USDT", "MATIC/USDT", "DOT/USDT", "LINK/USDT",
            "ATOM/USDT", "LTC/USDT", "UNI/USDT", "NEAR/USDT", "APT/USDT",
            "ARB/USDT", "OP/USDT", "INJ/USDT", "TIA/USDT", "SUI/USDT",
            "DOGE/USDT", "SHIB/USDT", "PEPE/USDT", "WIF/USDT", "BONK/USDT",
            # DeFi
            "AAVE/USDT", "COMP/USDT", "CRV/USDT", "MKR/USDT", "SNX/USDT",
            "1INCH/USDT", "BAL/USDT", "YFI/USDT", "SUSHI/USDT", "LDO/USDT",
            # Layer 1/2
            "FTM/USDT", "ONE/USDT", "ALGO/USDT", "HBAR/USDT", "ETC/USDT",
            "FIL/USDT", "ICP/USDT", "RUNE/USDT", "EGLD/USDT", "FLOW/USDT",
            "KAVA/USDT", "ZIL/USDT", "CELO/USDT", "WAVES/USDT", "XTZ/USDT",
            # Gaming/NFT
            "AXS/USDT", "SAND/USDT", "MANA/USDT", "ENJ/USDT", "GALA/USDT",
            "IMX/USDT", "MAGIC/USDT", "GMT/USDT", "APE/USDT", "BLUR/USDT",
            # AI/New
            "FET/USDT", "AGIX/USDT", "OCEAN/USDT", "RENDER/USDT", "WLD/USDT",
            "AI/USDT", "TAO/USDT", "RNDR/USDT",
            # Others
            "RNDR/USDT", "GRT/USDT", "LRC/USDT", "ENS/USDT", "DYDX/USDT",
            "ZRX/USDT", "BAT/USDT", "CHZ/USDT", "HOT/USDT", "VET/USDT",
            "XLM/USDT", "XMR/USDT", "BCH/USDT", "EOS/USDT", "TRX/USDT",
            "JASMY/USDT", "ARKM/USDT", "PIXEL/USDT", "PORTAL/USDT",
            "MEME/USDT", "ORDI/USDT", "SATS/USDT", "1000SATS/USDT",
        ]
        
        # Pobierz dane równolegle w batch'ach
        batch_size = 10
        for i in range(0, len(candidates), batch_size):
            batch = candidates[i:i+batch_size]
            tasks = [self._safe_get_ticker(exchange_connector, sym) for sym in batch]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for sym, res in zip(batch, results):
                if isinstance(res, dict) and res.get("price", 0) > 0:
                    result[sym] = res
            
            await asyncio.sleep(0.1)  # rate limiting
        
        return result
    
    async def _safe_get_ticker(self, exchange_connector, symbol: str) -> Dict:
        """Bezpieczne pobranie danych tickera."""
        try:
            _, ex = await exchange_connector.get_best_exchange(symbol)
            ticker = await ex.get_ticker(symbol)
            
            price   = ticker.get("price", 0)
            volume  = ticker.get("volume", 0) * price  # convert to USD
            change  = abs(ticker.get("change_pct", 0))
            bid     = ticker.get("bid", price * 0.999)
            ask     = ticker.get("ask", price * 1.001)
            spread  = (ask - bid) / max(bid, 1e-10) if bid > 0 else 0.002
            
            return {
                "price":         price,
                "volume_usd":    volume,
                "range_24h_pct": change,
                "spread_pct":    spread,
            }
        except Exception:
            return {}
    
    # ── LIFECYCLE MANAGEMENT ──────────────────────────────────────────────────
    
    def _classify_tier(self, volume_usd: float, range_pct: float) -> PairTier:
        """Klasyfikuj parę do tieru."""
        if volume_usd > 500_000_000:  return PairTier.TIER_1
        if volume_usd > 50_000_000:   return PairTier.TIER_2
        if volume_usd > 5_000_000:    return PairTier.TIER_3
        return PairTier.TIER_4
    
    def _run_lifecycle_decisions(self) -> None:
        """Decyzje o promocji, degradacji, sandboxowaniu."""
        with self._lock:
            for symbol, profile in self.pairs.items():
                
                # WATCHLIST → SANDBOX (jeśli dobry score)
                if (profile.status == PairStatus.WATCHLIST and
                    profile.total_score >= self.min_score_for_sandbox and
                    len(self.sandbox_pairs) < self.max_sandbox_pairs and
                    symbol not in self.blacklist):
                    
                    profile.status = PairStatus.SANDBOX
                    self.sandbox_pairs.add(symbol)
                    logger.info(f"🧪 [{self.exchange}] {symbol} → SANDBOX (score={profile.total_score:.1f})")
                
                # SANDBOX → ACTIVE (po udanych testach)
                elif (profile.status == PairStatus.SANDBOX and
                      profile.is_ready_for_promotion and
                      len(self.active) < self.max_active_pairs and
                      profile.tier != PairTier.TIER_4):  # Tier 4 wymaga więcej testów
                    
                    profile.status    = PairStatus.ACTIVE
                    profile.promoted_at = time.time()
                    self.sandbox_pairs.discard(symbol)
                    self.active.add(symbol)
                    logger.info(
                        f"🚀 [{self.exchange}] {symbol} → ACTIVE! "
                        f"(wr={profile.sandbox_win_rate:.1%}, pnl={profile.sandbox_pnl:+.2f}%)"
                    )
                
                # ACTIVE → COOLDOWN (słabe wyniki)
                elif (profile.status == PairStatus.ACTIVE and
                      profile.should_be_demoted and
                      profile.tier not in [PairTier.TIER_1, PairTier.TIER_2]):
                    
                    profile.status = PairStatus.COOLDOWN
                    self.active.discard(symbol)
                    logger.warning(
                        f"⚠️ [{self.exchange}] {symbol} → COOLDOWN "
                        f"(wr={profile.live_win_rate:.1%}, losses={profile.consecutive_losses})"
                    )
                
                # COOLDOWN → BLACKLIST (ekstremalnie słabe)
                elif (profile.status == PairStatus.COOLDOWN and
                      profile.live_trades >= 30 and
                      profile.live_pnl < -5.0):
                    
                    profile.status = PairStatus.BLACKLIST
                    self.blacklist.add(symbol)
                    logger.warning(f"🚫 [{self.exchange}] {symbol} → BLACKLIST")
    
    # ── SANDBOX UPDATE ────────────────────────────────────────────────────────
    
    def update_sandbox(self, prices: Dict[str, float]) -> None:
        """Aktualizuj sandbox trades i rejestruj wyniki."""
        closed = self.sandbox.update_prices(prices)
        
        with self._lock:
            for trade in closed:
                if trade.symbol in self.pairs:
                    profile = self.pairs[trade.symbol]
                    profile.sandbox_trades += 1
                    if trade.pnl_pct > 0:
                        profile.sandbox_wins += 1
                    profile.sandbox_pnl += trade.pnl_pct
    
    def open_sandbox_trade(
        self,
        symbol: str,
        direction: str,
        entry_price: float,
        tp_price: float,
        sl_price: float,
    ) -> None:
        """Otwórz paper trade dla pary w sandboxie."""
        if symbol in self.sandbox_pairs:
            self.sandbox.open_trade(
                symbol=symbol, exchange=self.exchange,
                direction=direction, entry_price=entry_price,
                tp_price=tp_price, sl_price=sl_price,
                size_usd=50.0,  # małe rozmiary w sandboxie
            )
    
    # ── LIVE TRADE RECORDING ──────────────────────────────────────────────────
    
    def record_live_result(self, symbol: str, pnl_pct: float) -> None:
        """Zapisz wynik prawdziwej transakcji."""
        with self._lock:
            if symbol in self.pairs:
                p = self.pairs[symbol]
                p.live_trades += 1
                if pnl_pct > 0:
                    p.live_wins += 1
                    p.consecutive_losses = 0
                else:
                    p.consecutive_losses += 1
                p.live_pnl += pnl_pct
    
    # ── QUERIES ───────────────────────────────────────────────────────────────
    
    def get_active_symbols(self) -> List[str]:
        """Posortowana lista aktywnych symboli."""
        with self._lock:
            active = list(self.active)
        
        # Sortuj: Tier1 first, potem by score
        def sort_key(sym):
            p = self.pairs.get(sym, PairProfile(sym, self.exchange))
            tier_priority = {
                PairTier.TIER_1: 0, PairTier.TIER_2: 1,
                PairTier.TIER_3: 2, PairTier.TIER_4: 3,
            }
            return (tier_priority.get(p.tier, 9), -p.total_score)
        
        return sorted(active, key=sort_key)
    
    def get_sandbox_symbols(self) -> List[str]:
        with self._lock:
            return list(self.sandbox_pairs)
    
    def should_trade_now(self, symbol: str) -> Tuple[bool, str]:
        """Czy handlować teraz tym symbolem?"""
        profile = self.pairs.get(symbol)
        if not profile:
            return False, "UNKNOWN"
        if profile.status != PairStatus.ACTIVE:
            return False, profile.status.value
        if symbol in self.blacklist:
            return False, "BLACKLISTED"
        return True, "OK"
    
    def get_report(self) -> Dict:
        """Raport z całego systemu."""
        with self._lock:
            active_profiles = [self.pairs[s] for s in self.active if s in self.pairs]
            sandbox_profiles = [self.pairs[s] for s in self.sandbox_pairs if s in self.pairs]
        
        return {
            "exchange":           self.exchange,
            "total_tracked":      len(self.pairs),
            "active_pairs":       len(self.active),
            "sandbox_pairs":      len(self.sandbox_pairs),
            "blacklisted":        len(self.blacklist),
            "top_active":         [
                {"symbol": p.symbol, "score": round(p.total_score, 1),
                 "win_rate": round(p.live_win_rate, 3), "pnl": round(p.live_pnl, 2)}
                for p in sorted(active_profiles, key=lambda x: -x.total_score)[:10]
            ],
            "sandbox_ready":      [
                {"symbol": p.symbol, "score": round(p.total_score, 1),
                 "sandbox_wr": round(p.sandbox_win_rate, 3), "sandbox_trades": p.sandbox_trades}
                for p in sandbox_profiles if p.is_ready_for_promotion
            ],
            "recently_promoted":  [
                p.symbol for p in active_profiles
                if p.promoted_at and time.time() - p.promoted_at < 86400
            ],
        }
    
    # ── PERSISTENCE ───────────────────────────────────────────────────────────
    
    def save(self) -> None:
        path = os.path.join(self.save_dir, f"{self.exchange}_pairs.json")
        try:
            data = {
                "exchange": self.exchange,
                "saved_at": time.time(),
                "active":   list(self.active),
                "sandbox":  list(self.sandbox_pairs),
                "blacklist": list(self.blacklist),
                "pairs": {
                    sym: {
                        "status":    p.status.value,
                        "tier":      p.tier.value,
                        "score":     p.total_score,
                        "volume":    p.daily_volume_usd,
                        "range":     p.daily_range_pct,
                        "spread":    p.current_spread_pct,
                        "sandbox_trades": p.sandbox_trades,
                        "sandbox_wins":   p.sandbox_wins,
                        "sandbox_pnl":    p.sandbox_pnl,
                        "live_trades":    p.live_trades,
                        "live_wins":      p.live_wins,
                        "live_pnl":       p.live_pnl,
                        "consecutive_losses": p.consecutive_losses,
                    }
                    for sym, p in self.pairs.items()
                },
            }
            with open(path, "w") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.debug(f"Pair save failed: {e}")
    
    def _load(self) -> None:
        path = os.path.join(self.save_dir, f"{self.exchange}_pairs.json")
        if not os.path.exists(path):
            return
        try:
            with open(path) as f:
                data = json.load(f)
            
            for sym, pd in data.get("pairs", {}).items():
                p = PairProfile(symbol=sym, exchange=self.exchange)
                try:
                    p.status = PairStatus(pd.get("status", "WATCHLIST"))
                    p.tier   = PairTier(pd.get("tier", 3))
                except Exception:
                    pass
                p.total_score       = pd.get("score", 0)
                p.daily_volume_usd  = pd.get("volume", 0)
                p.daily_range_pct   = pd.get("range", 0)
                p.current_spread_pct= pd.get("spread", 0.002)
                p.sandbox_trades    = pd.get("sandbox_trades", 0)
                p.sandbox_wins      = pd.get("sandbox_wins", 0)
                p.sandbox_pnl       = pd.get("sandbox_pnl", 0)
                p.live_trades       = pd.get("live_trades", 0)
                p.live_wins         = pd.get("live_wins", 0)
                p.live_pnl          = pd.get("live_pnl", 0)
                p.consecutive_losses= pd.get("consecutive_losses", 0)
                self.pairs[sym] = p
            
            self.active        = set(data.get("active", []))
            self.sandbox_pairs = set(data.get("sandbox", []))
            self.blacklist     = set(data.get("blacklist", []))
            
            logger.info(
                f"✅ Pary wczytane [{self.exchange}]: "
                f"{len(self.active)} aktywnych, "
                f"{len(self.sandbox_pairs)} sandbox, "
                f"{len(self.blacklist)} blacklisted"
            )
        except Exception as e:
            logger.debug(f"Pair load failed: {e}")
