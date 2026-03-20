"""
QUANTUM TRADER — Exchange DNA Profiler
=======================================
Każda giełda ma swój unikalny "DNA" — charakterystyczne wzorce
które system wykrywa, zapamiętuje i exploituje.

CO PROFILUJEMY PER GIEŁDA:
══════════════════════════
1. MICROSTRUKTURA LIQUIDITY
   - Typowy spread bid-ask w różnych porach dnia
   - Głębokość orderbooka (jak szybko rośnie slippage)
   - Wpływ wielkości zlecenia na cenę (market impact)
   - "Walled" ceny — poziomy gdzie zawsze jest duży market maker

2. TIMING ANOMALIES
   - O której godzinie dana giełda ma anomalie cenowe
   - Opóźnienia między giełdami (lag arbitrage window)
   - Funding rate timing (8h, 4h, 1h cycles)
   - Godziny największej aktywności botów vs ludzi

3. FEE ANATOMY
   - Maker vs taker rate per para
   - Volume-tier rebates (wyższy wolumen = niższe opłaty)
   - Funding rate impact na pozycję
   - Withdrawal fees (istotne dla arb)
   - Tier progression tracking

4. ORDERBOOK DNA
   - Typowe kształty orderbooka dla tej giełdy
   - Jak szybko się regeneruje po dużym zleceniu
   - Gdzie zazwyczaj stoją "wall orders"
   - Spoofing patterns typowe dla tej giełdy

5. PAIR PERFORMANCE MATRIX
   - Które pary na tej giełdzie mają anomalie
   - Spreads unique to this exchange
   - Liquidity gaps unikalne dla tej giełdy
   - Volume patterns per symbol

6. STRATEGY FITNESS MATRIX
   - Która strategia działa najlepiej NA TEJ GIEŁDZIE
   - Skalping vs swing per para per giełda
   - Optimal hold time per exchange
   - Best entry size for minimal slippage
"""

import numpy as np
import json
import os
import time
import math
import logging
import threading
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field, asdict
from collections import deque, defaultdict

logger = logging.getLogger("quantum.exchange_dna")


# ─── EXCHANGE DNA DATA STRUCTURES ────────────────────────────────────────────

@dataclass
class SpreadProfile:
    """Profil spreadu bid-ask dla danej pary na danej giełdzie."""
    symbol:    str
    exchange:  str
    
    # Per godzinę UTC [0-23] → [mean_spread_pct, std_spread_pct]
    hourly_spreads: Dict[int, List[float]] = field(default_factory=lambda: {h: [0.001, 0.0] for h in range(24)})
    
    # Spread percentyle
    p10_spread: float = 0.0005
    p50_spread: float = 0.001
    p90_spread: float = 0.003
    p99_spread: float = 0.010
    
    # Minimalne spready (najlepsza płynność)
    best_spread_hour: int = 14   # UTC godzina najlepszego spreadu
    worst_spread_hour: int = 3   # UTC godzina najgorszego spreadu
    
    n_observations: int = 0
    last_updated: float = field(default_factory=time.time)
    
    def update(self, spread_pct: float) -> None:
        hour = int((time.time() % 86400) / 3600)
        current = self.hourly_spreads[hour]
        n = self.n_observations
        # Online mean update
        if current[0] == 0:
            current[0] = spread_pct
        else:
            current[0] = (current[0] * n + spread_pct) / (n + 1)
        current[1] = abs(spread_pct - current[0])
        self.n_observations += 1
        self.last_updated = time.time()
        
        # Update percentiles periodically
        if n % 50 == 0 and n > 0:
            all_spreads = [v[0] for v in self.hourly_spreads.values() if v[0] > 0]
            if all_spreads:
                self.p10_spread = float(np.percentile(all_spreads, 10))
                self.p50_spread = float(np.percentile(all_spreads, 50))
                self.p90_spread = float(np.percentile(all_spreads, 90))
                self.p99_spread = float(np.percentile(all_spreads, min(99, 100)))
                best_h  = min(self.hourly_spreads, key=lambda h: self.hourly_spreads[h][0] or 999)
                worst_h = max(self.hourly_spreads, key=lambda h: self.hourly_spreads[h][0])
                self.best_spread_hour  = best_h
                self.worst_spread_hour = worst_h
    
    def is_good_time_to_trade(self, max_spread_pct: float = 0.002) -> bool:
        """Sprawdź czy teraz jest dobry czas na handel (mały spread)."""
        hour = int((time.time() % 86400) / 3600)
        current_spread = self.hourly_spreads[hour][0]
        return current_spread <= max_spread_pct
    
    def get_current_spread_quality(self) -> str:
        """Jakość aktualnego spreadu."""
        hour = int((time.time() % 86400) / 3600)
        s = self.hourly_spreads[hour][0]
        if s <= self.p10_spread:    return "EXCELLENT"
        elif s <= self.p50_spread:  return "GOOD"
        elif s <= self.p90_spread:  return "FAIR"
        else:                       return "POOR"


@dataclass
class MarketImpactProfile:
    """Profil wpływu rozmiaru zlecenia na cenę (market impact)."""
    symbol:   str
    exchange: str
    
    # Koszyk danych: (size_usd, slippage_pct)
    impact_data: List[Tuple[float, float]] = field(default_factory=list)
    
    # Wyestymowane parametry krzywej: slippage = a * size^b
    impact_coef_a: float = 0.001
    impact_coef_b: float = 0.5
    
    n_obs: int = 0
    
    def record(self, size_usd: float, slippage_pct: float) -> None:
        self.impact_data.append((size_usd, slippage_pct))
        self.n_obs += 1
        if len(self.impact_data) > 1000:
            self.impact_data = self.impact_data[-1000:]
        if self.n_obs % 20 == 0:
            self._fit_curve()
    
    def _fit_curve(self) -> None:
        """Fituj potęgową krzywą market impact."""
        if len(self.impact_data) < 5:
            return
        sizes = np.array([d[0] for d in self.impact_data if d[0] > 0 and d[1] > 0])
        slips = np.array([d[1] for d in self.impact_data if d[0] > 0 and d[1] > 0])
        if len(sizes) < 3:
            return
        try:
            log_sizes = np.log(sizes)
            log_slips = np.log(slips + 1e-10)
            b, log_a = np.polyfit(log_sizes, log_slips, 1)
            self.impact_coef_a = math.exp(log_a)
            self.impact_coef_b = float(b)
        except Exception:
            pass
    
    def estimate_slippage(self, size_usd: float) -> float:
        """Szacuj slippage% dla danego rozmiaru zlecenia."""
        return self.impact_coef_a * (size_usd ** self.impact_coef_b)
    
    def optimal_size_for_target_slippage(self, max_slippage_pct: float = 0.001) -> float:
        """Jaki maksymalny rozmiar aby nie przekroczyć docelowego slippage?"""
        if self.impact_coef_a <= 0 or self.impact_coef_b <= 0:
            return 500.0
        return (max_slippage_pct / self.impact_coef_a) ** (1 / self.impact_coef_b)


@dataclass  
class TimingAnomaly:
    """Wykryta anomalia czasowa na giełdzie."""
    exchange:    str
    symbol:      str
    hour_utc:    int
    weekday:     int        # 0=Mon
    direction:   str        # "UP" / "DOWN"
    magnitude:   float      # średni % ruchu
    consistency: float      # jak często (0-1)
    n_occurrences: int
    first_seen:  float = field(default_factory=time.time)
    last_seen:   float = field(default_factory=time.time)
    
    @property
    def signal_strength(self) -> float:
        """Siła sygnału anomalii [0-1]."""
        return min(1.0, self.consistency * math.sqrt(self.n_occurrences / 20))


@dataclass
class FeeTier:
    """Tier opłat dla danego wolumenu."""
    min_volume_30d_usd: float
    maker_rate: float
    taker_rate: float
    label: str


@dataclass
class ExchangeFeeProfile:
    """Pełny profil opłat giełdy."""
    exchange: str
    tiers: List[FeeTier] = field(default_factory=list)
    current_30d_volume: float = 0.0
    estimated_daily_volume: float = 0.0
    current_maker_rate: float = 0.001
    current_taker_rate: float = 0.001
    funding_rate_interval_hours: int = 8
    
    def get_effective_rate(self, is_maker: bool = False) -> float:
        return self.current_maker_rate if is_maker else self.current_taker_rate
    
    def project_tier_upgrade(self, additional_daily: float) -> Optional[FeeTier]:
        """Ile dni do następnego tieru?"""
        if not self.tiers:
            return None
        proj_30d = self.current_30d_volume + additional_daily * 30
        for tier in sorted(self.tiers, key=lambda t: t.min_volume_30d_usd):
            if proj_30d >= tier.min_volume_30d_usd and tier.taker_rate < self.current_taker_rate:
                return tier
        return None


@dataclass
class StrategyPerformance:
    """Wyniki strategii na konkretnej giełdzie + parze."""
    exchange:  str
    symbol:    str
    strategy:  str          # "SCALP_1PCT", "MEAN_REV", "TREND_FOLLOW", etc.
    
    total_trades: int   = 0
    wins:         int   = 0
    total_pnl:    float = 0.0
    total_fees:   float = 0.0
    
    avg_hold_min: float = 0.0
    best_trade:   float = 0.0
    worst_trade:  float = 0.0
    
    # Performance per godzinę [0-23]
    hourly_pnl:   Dict[int, float] = field(default_factory=lambda: {h: 0.0 for h in range(24)})
    hourly_count: Dict[int, int]   = field(default_factory=lambda: {h: 0   for h in range(24)})
    
    @property
    def win_rate(self) -> float:
        return self.wins / max(self.total_trades, 1)
    
    @property
    def avg_pnl(self) -> float:
        return self.total_pnl / max(self.total_trades, 1)
    
    @property
    def net_pnl(self) -> float:
        return self.total_pnl - self.total_fees
    
    @property
    def sharpe(self) -> float:
        if self.total_trades < 5:
            return 0.0
        pnls = list(self.hourly_pnl.values())
        if not pnls or np.std(pnls) < 1e-10:
            return 0.0
        return float(np.mean(pnls) / np.std(pnls) * math.sqrt(24))
    
    def record_trade(self, pnl_pct: float, fee_pct: float, hold_min: float) -> None:
        hour = int((time.time() % 86400) / 3600)
        net = pnl_pct - fee_pct
        self.total_trades += 1
        if pnl_pct > 0:
            self.wins += 1
        self.total_pnl   += pnl_pct
        self.total_fees  += fee_pct
        self.best_trade   = max(self.best_trade, pnl_pct)
        self.worst_trade  = min(self.worst_trade, pnl_pct)
        self.avg_hold_min = (self.avg_hold_min * (self.total_trades - 1) + hold_min) / self.total_trades
        self.hourly_pnl[hour]   += net
        self.hourly_count[hour] += 1
    
    def best_hours(self, top_n: int = 6) -> List[int]:
        """Godziny z najlepszym P&L."""
        scored = [(h, self.hourly_pnl[h] / max(self.hourly_count[h], 1)) for h in range(24)]
        return [h for h, _ in sorted(scored, key=lambda x: -x[1])[:top_n]]


# ─── EXCHANGE DNA ENGINE ──────────────────────────────────────────────────────

class ExchangeDNA:
    """
    Pełny DNA konkretnej giełdy.
    Uczy się wszystkich charakterystyk i optymalizuje działanie.
    """
    
    def __init__(self, exchange_name: str, save_dir: str = "logs/exchange_dna"):
        self.name     = exchange_name
        self.save_dir = save_dir
        os.makedirs(save_dir, exist_ok=True)
        
        # Spread profiles per symbol
        self.spread_profiles:  Dict[str, SpreadProfile]  = {}
        
        # Market impact profiles
        self.impact_profiles:  Dict[str, MarketImpactProfile] = {}
        
        # Timing anomalies discovered
        self.timing_anomalies: List[TimingAnomaly] = []
        self._timing_accumulator: Dict[str, deque] = {}
        
        # Fee profile
        self.fee_profile = ExchangeFeeProfile(exchange=exchange_name)
        self._init_fee_tiers()
        
        # Strategy performance per symbol
        self.strategy_performance: Dict[str, Dict[str, StrategyPerformance]] = {}
        
        # Orderbook DNA
        self.ob_patterns: Dict[str, deque] = {}  # symbol → recent OB snapshots
        
        # Wall levels (support/resistance from OB)
        self.persistent_walls: Dict[str, Dict[float, int]] = {}  # symbol → {price: count}
        
        # Raw performance metrics
        self.overall_stats = {
            "total_trades": 0, "total_pnl": 0.0, "total_fees": 0.0,
            "best_symbol": "", "best_strategy": "", "active_pairs": set(),
        }
        
        self._lock = threading.Lock()
        self._load()
        
        logger.info(f"💾 Exchange DNA loaded: {exchange_name}")
    
    def _init_fee_tiers(self) -> None:
        """Inicjalizuj znane tiery opłat dla giełd."""
        if self.name == "binance":
            self.fee_profile.tiers = [
                FeeTier(0,           0.0010, 0.0010, "VIP0"),
                FeeTier(1_000_000,   0.0008, 0.0010, "VIP1"),
                FeeTier(5_000_000,   0.0006, 0.0008, "VIP2"),
                FeeTier(20_000_000,  0.0005, 0.0006, "VIP3"),
                FeeTier(100_000_000, 0.0004, 0.0005, "VIP4"),
                FeeTier(150_000_000, 0.0003, 0.0004, "VIP5"),
            ]
            self.fee_profile.current_maker_rate = 0.0002  # z BNB discount
            self.fee_profile.current_taker_rate = 0.0004
        elif self.name == "bybit":
            self.fee_profile.tiers = [
                FeeTier(0,           0.0001, 0.0006, "Regular"),
                FeeTier(1_000_000,   0.0000, 0.0005, "VIP1"),
                FeeTier(5_000_000,  -0.0001, 0.0004, "VIP2"),  # negative = rebate!
                FeeTier(25_000_000, -0.0001, 0.0003, "VIP3"),
                FeeTier(50_000_000, -0.0001, 0.0002, "VIP4"),
            ]
            self.fee_profile.current_maker_rate = 0.0001
            self.fee_profile.current_taker_rate = 0.0006
        elif self.name == "okx":
            self.fee_profile.tiers = [
                FeeTier(0,           0.0008, 0.0010, "Lv1"),
                FeeTier(100_000,     0.0007, 0.0009, "Lv2"),
                FeeTier(1_000_000,   0.0006, 0.0008, "Lv3"),
                FeeTier(5_000_000,   0.0005, 0.0007, "Lv4"),
                FeeTier(10_000_000,  0.0003, 0.0005, "Lv5"),
            ]
            self.fee_profile.current_maker_rate = 0.0002
            self.fee_profile.current_taker_rate = 0.0005
        elif self.name == "kucoin":
            self.fee_profile.tiers = [
                FeeTier(0,         0.0010, 0.0010, "Lv0"),
                FeeTier(1_000_000, 0.0009, 0.0010, "Lv1"),
            ]
        elif self.name == "gate":
            self.fee_profile.current_maker_rate = 0.0002
            self.fee_profile.current_taker_rate = 0.0004
    
    # ── SPREAD LEARNING ────────────────────────────────────────────────────────
    
    def record_spread(self, symbol: str, bid: float, ask: float) -> None:
        """Zapisz obserwację spreadu."""
        if ask <= 0 or bid <= 0:
            return
        spread_pct = (ask - bid) / max(bid, 1e-10)
        
        with self._lock:
            if symbol not in self.spread_profiles:
                self.spread_profiles[symbol] = SpreadProfile(symbol, self.name)
            self.spread_profiles[symbol].update(spread_pct)
    
    def get_spread_profile(self, symbol: str) -> Optional[SpreadProfile]:
        return self.spread_profiles.get(symbol)
    
    def is_worth_trading_now(self, symbol: str) -> Tuple[bool, str]:
        """Czy teraz warto handlować tą parą (z perspektywy spreadu)?"""
        profile = self.spread_profiles.get(symbol)
        if not profile or profile.n_observations < 20:
            return True, "NO_DATA"
        
        quality = profile.get_current_spread_quality()
        fee_rt  = self.fee_profile.current_taker_rate * 2  # round-trip fee
        
        hour = int((time.time() % 86400) / 3600)
        current_spread = profile.hourly_spreads[hour][0]
        
        # Spread + fee musi być < 60% of target profit (1%)
        total_cost = current_spread + fee_rt
        if total_cost > 0.006:  # > 0.6% cost → nie opłaca się
            return False, f"COST_TOO_HIGH({total_cost*100:.2f}%)"
        
        if quality == "POOR":
            return False, "POOR_SPREAD"
        
        return True, f"OK({quality})"
    
    # ── MARKET IMPACT LEARNING ────────────────────────────────────────────────
    
    def record_execution(self, symbol: str, intended_price: float, actual_price: float, size_usd: float, side: str) -> None:
        """Zapisz dane o wykonaniu zlecenia (slippage)."""
        if intended_price <= 0 or actual_price <= 0:
            return
        
        if side == "buy":
            slippage = (actual_price - intended_price) / intended_price
        else:
            slippage = (intended_price - actual_price) / intended_price
        
        slippage = max(0, slippage)  # tylko pozytywny slippage (niekorzystny)
        
        with self._lock:
            if symbol not in self.impact_profiles:
                self.impact_profiles[symbol] = MarketImpactProfile(symbol, self.name)
            self.impact_profiles[symbol].record(size_usd, slippage)
    
    def get_optimal_order_size(self, symbol: str, max_slippage_pct: float = 0.0005) -> float:
        """Optymalny rozmiar zlecenia dla minimalizacji slippage."""
        profile = self.impact_profiles.get(symbol)
        if not profile or profile.n_obs < 5:
            return 200.0  # bezpieczny default
        return profile.optimal_size_for_target_slippage(max_slippage_pct)
    
    # ── ORDERBOOK DNA ──────────────────────────────────────────────────────────
    
    def record_orderbook(self, symbol: str, bids: List[List[float]], asks: List[List[float]]) -> None:
        """Analizuj orderbook i ucz się jego charakterystyk."""
        with self._lock:
            if symbol not in self.ob_patterns:
                self.ob_patterns[symbol] = deque(maxlen=200)
                self.persistent_walls[symbol] = {}
            
            snapshot = {
                "ts":    time.time(),
                "bids":  bids[:10],
                "asks":  asks[:10],
            }
            self.ob_patterns[symbol].append(snapshot)
            
            # Wykrywaj "ściany" — duże zlecenia które powtarzają się
            all_levels = [(b[0], b[1], "bid") for b in bids[:20]] + \
                         [(a[0], a[1], "ask") for a in asks[:20]]
            
            for price, vol, side in all_levels:
                if vol > 0:
                    # Bin do 0.1% ticku
                    binned = round(price, max(0, -int(math.log10(price * 0.001))))
                    walls = self.persistent_walls[symbol]
                    if vol > 50:  # min wolumen żeby być "wall"
                        walls[binned] = walls.get(binned, 0) + 1
            
            # Usuń nieaktualne ściany (decay)
            walls = self.persistent_walls[symbol]
            to_del = [k for k, v in walls.items() if v < 2]
            for k in to_del:
                del walls[k]
    
    def get_wall_levels(self, symbol: str, current_price: float, radius_pct: float = 2.0) -> Dict:
        """Zwraca poziomy ścian w pobliżu aktualnej ceny."""
        walls = self.persistent_walls.get(symbol, {})
        lo = current_price * (1 - radius_pct / 100)
        hi = current_price * (1 + radius_pct / 100)
        
        nearby = {p: c for p, c in walls.items() if lo <= p <= hi}
        if not nearby:
            return {"above": [], "below": []}
        
        above = sorted([(p, c) for p, c in nearby.items() if p > current_price], key=lambda x: x[0])
        below = sorted([(p, c) for p, c in nearby.items() if p < current_price], key=lambda x: -x[0])
        
        return {
            "above": [(round(p, 4), c) for p, c in above[:3]],
            "below": [(round(p, 4), c) for p, c in below[:3]],
            "nearest_resistance": above[0][0] if above else None,
            "nearest_support":    below[0][0] if below else None,
        }
    
    # ── TIMING ANOMALY DETECTION ───────────────────────────────────────────────
    
    def record_candle_return(self, symbol: str, open_price: float, close_price: float, ts_ms: int) -> None:
        """Rejestruj zwroty świec do wykrywania anomalii czasowych."""
        if open_price <= 0:
            return
        
        ret = (close_price - open_price) / open_price
        dt  = __import__("datetime").datetime.utcfromtimestamp(ts_ms / 1000)
        
        key = f"{symbol}_{dt.hour}_{dt.weekday()}"
        
        with self._lock:
            if key not in self._timing_accumulator:
                self._timing_accumulator[key] = deque(maxlen=500)
            self._timing_accumulator[key].append(ret)
            
            # Analizuj gdy mamy wystarczająco danych
            data = self._timing_accumulator[key]
            if len(data) >= 30 and len(data) % 10 == 0:
                self._analyze_timing_anomaly(symbol, dt.hour, dt.weekday(), list(data))
    
    def _analyze_timing_anomaly(self, symbol: str, hour: int, weekday: int, returns: List[float]) -> None:
        """Sprawdź czy istnieje statystycznie istotna anomalia."""
        arr = np.array(returns)
        mean = np.mean(arr)
        std  = np.std(arr)
        
        if std < 1e-10:
            return
        
        # t-statistic
        t_stat = mean / (std / math.sqrt(len(arr)))
        
        # Istotna anomalia: |t| > 2.0 (≈95% confidence)
        if abs(t_stat) > 2.0:
            consistency = sum(1 for r in returns if (r > 0) == (mean > 0)) / len(returns)
            direction   = "UP" if mean > 0 else "DOWN"
            
            # Sprawdź czy anomalia już istnieje
            existing = next(
                (a for a in self.timing_anomalies
                 if a.symbol == symbol and a.hour_utc == hour and a.weekday == weekday),
                None
            )
            
            if existing:
                existing.magnitude    = float(abs(mean))
                existing.consistency  = float(consistency)
                existing.n_occurrences = len(returns)
                existing.last_seen    = time.time()
                if existing.direction != direction:
                    existing.direction = direction  # anomalia zmieniła kierunek!
            else:
                anomaly = TimingAnomaly(
                    exchange=self.name, symbol=symbol,
                    hour_utc=hour, weekday=weekday,
                    direction=direction,
                    magnitude=float(abs(mean)),
                    consistency=float(consistency),
                    n_occurrences=len(returns),
                )
                self.timing_anomalies.append(anomaly)
                logger.info(
                    f"🕐 Nowa anomalia [{self.name}] {symbol}: "
                    f"{direction} o {hour:02d}:00 UTC (dzień {weekday}), "
                    f"siła={anomaly.signal_strength:.2f}"
                )
    
    def get_active_anomalies(self, symbol: str = None) -> List[TimingAnomaly]:
        """Zwraca aktywne anomalie dla aktualnej godziny/dnia."""
        now_dt = __import__("datetime").datetime.utcnow()
        hour   = now_dt.hour
        dow    = now_dt.weekday()
        
        result = []
        for a in self.timing_anomalies:
            if symbol and a.symbol != symbol:
                continue
            # Okno ±1 godzina
            hour_match = abs(a.hour_utc - hour) <= 1 or abs(a.hour_utc - hour) == 23
            day_match  = a.weekday == dow
            if hour_match and day_match and a.signal_strength > 0.3:
                result.append(a)
        
        return sorted(result, key=lambda a: -a.signal_strength)
    
    # ── STRATEGY PERFORMANCE ───────────────────────────────────────────────────
    
    def record_trade_result(
        self,
        symbol:    str,
        strategy:  str,
        pnl_pct:   float,
        fee_pct:   float,
        hold_min:  float,
    ) -> None:
        """Zapisz wynik transakcji pod daną strategię."""
        with self._lock:
            if symbol not in self.strategy_performance:
                self.strategy_performance[symbol] = {}
            if strategy not in self.strategy_performance[symbol]:
                self.strategy_performance[symbol][strategy] = StrategyPerformance(
                    self.name, symbol, strategy
                )
            
            perf = self.strategy_performance[symbol][strategy]
            perf.record_trade(pnl_pct, fee_pct, hold_min)
            
            self.overall_stats["total_trades"] += 1
            self.overall_stats["total_pnl"]    += pnl_pct
            self.overall_stats["total_fees"]   += fee_pct
            self.overall_stats["active_pairs"].add(symbol)
            
            # Śledź najlepszy symbol i strategię
            self._update_best()
    
    def _update_best(self) -> None:
        best_pnl = -999
        best_sym, best_strat = "", ""
        for sym, strategies in self.strategy_performance.items():
            for strat, perf in strategies.items():
                if perf.total_trades >= 5 and perf.avg_pnl > best_pnl:
                    best_pnl   = perf.avg_pnl
                    best_sym   = sym
                    best_strat = strat
        self.overall_stats["best_symbol"]   = best_sym
        self.overall_stats["best_strategy"] = best_strat
    
    def get_best_strategy_for_symbol(self, symbol: str) -> Optional[str]:
        """Która strategia działa najlepiej dla tego symbolu na tej giełdzie?"""
        strategies = self.strategy_performance.get(symbol, {})
        if not strategies:
            return None
        
        qualified = {s: p for s, p in strategies.items() if p.total_trades >= 5}
        if not qualified:
            return None
        
        return max(qualified, key=lambda s: qualified[s].net_pnl / max(qualified[s].total_trades, 1))
    
    def get_top_symbols(self, n: int = 5) -> List[str]:
        """Top N najbardziej zyskownych symboli na tej giełdzie."""
        ranked = []
        for sym, strategies in self.strategy_performance.items():
            total_net = sum(p.net_pnl for p in strategies.values())
            total_tr  = sum(p.total_trades for p in strategies.values())
            if total_tr >= 3:
                ranked.append((sym, total_net / max(total_tr, 1)))
        
        return [sym for sym, _ in sorted(ranked, key=lambda x: -x[1])[:n]]
    
    def get_optimal_parameters_for_symbol(self, symbol: str) -> Dict:
        """
        Optymalny zestaw parametrów specyficzny dla tej giełdy + pary.
        Bazuje na zebranych danych o płynności, spreadu i wynikach.
        """
        spread_prof = self.spread_profiles.get(symbol)
        impact_prof = self.impact_profiles.get(symbol)
        strat_perfs = self.strategy_performance.get(symbol, {})
        walls       = self.get_wall_levels(symbol, 0)  # placeholder
        
        # Optymalny TP na podstawie realnych kosztów
        fee_rt = self.fee_profile.get_effective_rate(False) * 2
        spread = spread_prof.p50_spread if spread_prof else 0.001
        min_tp = (fee_rt + spread) * 3  # min 3× koszty jako TP
        
        # Optymalny rozmiar
        opt_size = impact_prof.optimal_size_for_target_slippage(0.0003) if impact_prof else 100.0
        opt_size = max(15.0, min(500.0, opt_size))
        
        # Najlepsza strategia
        best_strat = self.get_best_strategy_for_symbol(symbol)
        
        # Najlepsze godziny handlu
        best_hours: List[int] = []
        if strat_perfs:
            all_hourly = {}
            for perf in strat_perfs.values():
                for h in perf.best_hours():
                    all_hourly[h] = all_hourly.get(h, 0) + 1
            best_hours = sorted(all_hourly, key=lambda h: -all_hourly[h])[:8]
        
        return {
            "optimal_tp_pct":    round(max(0.8, min_tp * 100 * 1.5), 3),
            "optimal_sl_pct":    round(max(0.2, min_tp * 100 * 0.8), 3),
            "optimal_size_usd":  round(opt_size, 0),
            "fee_rt_pct":        round(fee_rt * 100, 4),
            "spread_p50_pct":    round(spread * 100, 4),
            "best_strategy":     best_strat or "SCALP_1PCT",
            "best_trade_hours":  best_hours,
            "maker_eligible":    fee_rt < 0.0004,
            "slippage_concern":  impact_prof.estimate_slippage(opt_size) if impact_prof else 0,
        }
    
    # ── PERSISTENCE ───────────────────────────────────────────────────────────
    
    def _save_path(self) -> str:
        return os.path.join(self.save_dir, f"{self.name}_dna.json")
    
    def save(self) -> None:
        """Zapisz DNA giełdy do pliku."""
        try:
            data = {
                "exchange":    self.name,
                "saved_at":    time.time(),
                "spread_profiles": {
                    sym: {
                        "p10": p.p10_spread, "p50": p.p50_spread,
                        "p90": p.p90_spread, "n_obs": p.n_observations,
                        "best_hour": p.best_spread_hour,
                        "worst_hour": p.worst_spread_hour,
                        "hourly": {str(h): v for h, v in p.hourly_spreads.items()},
                    }
                    for sym, p in self.spread_profiles.items()
                },
                "timing_anomalies": [
                    {
                        "symbol": a.symbol, "hour": a.hour_utc,
                        "weekday": a.weekday, "direction": a.direction,
                        "magnitude": a.magnitude, "consistency": a.consistency,
                        "n": a.n_occurrences, "strength": a.signal_strength,
                    }
                    for a in self.timing_anomalies if a.signal_strength > 0.2
                ],
                "strategy_performance": {
                    sym: {
                        strat: {
                            "total": p.total_trades, "wins": p.wins,
                            "total_pnl": round(p.total_pnl, 4),
                            "total_fees": round(p.total_fees, 4),
                            "avg_hold_min": round(p.avg_hold_min, 1),
                        }
                        for strat, p in strategies.items()
                    }
                    for sym, strategies in self.strategy_performance.items()
                },
                "overall_stats": {
                    k: (list(v) if isinstance(v, set) else v)
                    for k, v in self.overall_stats.items()
                },
                "fee_profile": {
                    "maker": self.fee_profile.current_maker_rate,
                    "taker": self.fee_profile.current_taker_rate,
                    "30d_vol": self.fee_profile.current_30d_volume,
                },
            }
            with open(self._save_path(), "w") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.debug(f"DNA save failed {self.name}: {e}")
    
    def _load(self) -> None:
        """Wczytaj DNA z pliku."""
        path = self._save_path()
        if not os.path.exists(path):
            return
        try:
            with open(path) as f:
                data = json.load(f)
            
            # Load timing anomalies
            for a_data in data.get("timing_anomalies", []):
                self.timing_anomalies.append(TimingAnomaly(
                    exchange=self.name,
                    symbol=a_data["symbol"],
                    hour_utc=a_data["hour"],
                    weekday=a_data["weekday"],
                    direction=a_data["direction"],
                    magnitude=a_data["magnitude"],
                    consistency=a_data["consistency"],
                    n_occurrences=a_data["n"],
                ))
            
            # Load strategy performance
            for sym, strategies in data.get("strategy_performance", {}).items():
                self.strategy_performance[sym] = {}
                for strat, perf_data in strategies.items():
                    p = StrategyPerformance(self.name, sym, strat)
                    p.total_trades = perf_data.get("total", 0)
                    p.wins         = perf_data.get("wins", 0)
                    p.total_pnl    = perf_data.get("total_pnl", 0)
                    p.total_fees   = perf_data.get("total_fees", 0)
                    p.avg_hold_min = perf_data.get("avg_hold_min", 0)
                    self.strategy_performance[sym][strat] = p
            
            # Load overall stats
            saved_stats = data.get("overall_stats", {})
            for k, v in saved_stats.items():
                if k == "active_pairs":
                    self.overall_stats[k] = set(v) if isinstance(v, list) else set()
                else:
                    self.overall_stats[k] = v
            
            # Load fee profile
            fp = data.get("fee_profile", {})
            if fp:
                self.fee_profile.current_maker_rate = fp.get("maker", self.fee_profile.current_maker_rate)
                self.fee_profile.current_taker_rate = fp.get("taker", self.fee_profile.current_taker_rate)
                self.fee_profile.current_30d_volume = fp.get("30d_vol", 0)
            
            n_anom  = len(self.timing_anomalies)
            n_strat = sum(len(s) for s in self.strategy_performance.values())
            logger.info(f"✅ DNA wczytane {self.name}: {n_anom} anomalii, {n_strat} strategii")
            
        except Exception as e:
            logger.debug(f"DNA load failed {self.name}: {e}")
    
    def get_summary(self) -> Dict:
        """Podsumowanie DNA giełdy."""
        return {
            "exchange":        self.name,
            "maker_rate":      self.fee_profile.current_maker_rate,
            "taker_rate":      self.fee_profile.current_taker_rate,
            "tracked_pairs":   len(self.spread_profiles),
            "timing_anomalies": len([a for a in self.timing_anomalies if a.signal_strength > 0.3]),
            "total_trades":    self.overall_stats["total_trades"],
            "total_pnl":       round(self.overall_stats["total_pnl"], 2),
            "active_pairs":    len(self.overall_stats["active_pairs"]),
            "best_symbol":     self.overall_stats["best_symbol"],
            "best_strategy":   self.overall_stats["best_strategy"],
        }
