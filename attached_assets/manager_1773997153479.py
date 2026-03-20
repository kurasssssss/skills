"""
QUANTUM TRADER — Exchange Intelligence Manager
===============================================
Centralny hub który łączy:
  • DNA Profiler      → pamięć giełdy (spread, impact, anomalie, ściany)
  • Pair Discovery    → autodyscovery i ekspansja par
  • Strategy Optimizer → per-exchange parametry strategii

Jeden manager na wszystkie giełdy.
Główny interfejs systemu do modułu exchange.
"""

import asyncio
import logging
import time
import threading
from typing import Dict, List, Optional, Tuple, Set
from dataclasses import dataclass

from .dna_profiler      import ExchangeDNA
from .pair_discovery    import PairDiscoveryEngine, PairStatus, PairTier
from .strategy_optimizer import ExchangeStrategyOptimizer, ExchangeStrategyParams

logger = logging.getLogger("quantum.exchange_intelligence")


@dataclass
class TradeSignalEnhancement:
    """
    Wzbogacenie sygnału o dane z inteligencji giełdy.
    Zwracane przez get_trade_enhancement().
    """
    exchange:          str
    symbol:            str

    # Czy w ogóle handlować
    should_trade:      bool
    skip_reason:       str

    # Optymalne parametry dla tej pary na tej giełdzie
    optimal_tp_pct:    float
    optimal_sl_pct:    float
    min_confidence:    float
    optimal_size_usd:  float
    max_size_usd:      float
    use_maker_orders:  bool
    leverage:          int

    # Spread/liquidity quality
    spread_quality:    str      # EXCELLENT / GOOD / FAIR / POOR
    current_spread_pct: float
    is_good_liquidity: bool

    # Wall levels nearby
    nearest_resistance: Optional[float]
    nearest_support:    Optional[float]

    # Timing signal
    timing_anomaly:    Optional[str]   # "UP" / "DOWN" / None
    anomaly_strength:  float           # 0-1

    # Strategy recommendation
    strategy:          str             # SCALP / SWING / FUNDING_ARB
    signal_blend:      Dict[str, float]

    # Extra
    funding_arb_signal: Optional[Dict]  # jeśli jest okazja funding arb
    latency_arb_signal: Optional[Dict]  # jeśli jest cross-exchange arb


class ExchangeIntelligenceManager:
    """
    Zarządza inteligencją dla WSZYSTKICH giełd.
    """

    def __init__(self, exchanges: List[str]):
        self.exchanges = exchanges

        # Per-exchange components
        self.dna:       Dict[str, ExchangeDNA]          = {}
        self.discovery: Dict[str, PairDiscoveryEngine]  = {}

        # Shared across exchanges
        self.optimizer  = ExchangeStrategyOptimizer()

        # Init per-exchange
        for ex in exchanges:
            self.dna[ex]       = ExchangeDNA(ex)
            self.discovery[ex] = PairDiscoveryEngine(ex)
            logger.info(f"🏦 Exchange Intelligence: {ex} initialized")

        # Background save thread
        self._stop   = threading.Event()
        self._saver  = threading.Thread(target=self._background_save, daemon=True)
        self._saver.start()

        self._last_scan: Dict[str, float] = {ex: 0.0 for ex in exchanges}
        self._scan_interval = 3600  # scan each exchange every hour

    # ─── MAIN INTERFACE ───────────────────────────────────────────────────────

    def get_active_symbols(self, exchange: str) -> List[str]:
        """Lista aktywnych symboli na danej giełdzie."""
        if exchange not in self.discovery:
            return []
        return self.discovery[exchange].get_active_symbols()

    def get_all_active_symbols(self) -> Dict[str, List[str]]:
        """Wszystkie aktywne symbole per giełda."""
        return {ex: self.get_active_symbols(ex) for ex in self.exchanges}

    def get_trade_enhancement(
        self,
        exchange:      str,
        symbol:        str,
        current_price: float,
        signal_confidence: float = 0.0,
    ) -> TradeSignalEnhancement:
        """
        Główna metoda - zwraca pełne wzbogacenie sygnału handlowego.
        Wywołaj PRZED każdą transakcją.
        """
        # Defaults
        defaults = TradeSignalEnhancement(
            exchange=exchange, symbol=symbol,
            should_trade=True, skip_reason="",
            optimal_tp_pct=1.0, optimal_sl_pct=0.4,
            min_confidence=0.65, optimal_size_usd=100.0,
            max_size_usd=500.0, use_maker_orders=False,
            leverage=3, spread_quality="UNKNOWN",
            current_spread_pct=0.001, is_good_liquidity=True,
            nearest_resistance=None, nearest_support=None,
            timing_anomaly=None, anomaly_strength=0.0,
            strategy="SCALP", signal_blend={},
            funding_arb_signal=None, latency_arb_signal=None,
        )

        # 1. Sprawdź czy para jest aktywna
        disc = self.discovery.get(exchange)
        if disc:
            tradeable, reason = disc.should_trade_now(symbol)
            if not tradeable:
                defaults.should_trade = False
                defaults.skip_reason  = reason
                return defaults

        # 2. Pobierz parametry strategii
        params = self.optimizer.get_params(exchange, symbol)
        defaults.optimal_tp_pct   = params.take_profit_pct
        defaults.optimal_sl_pct   = params.stop_loss_pct
        defaults.min_confidence    = params.min_confidence
        defaults.optimal_size_usd  = params.base_size_usd
        defaults.max_size_usd      = params.max_size_usd
        defaults.use_maker_orders  = params.use_maker
        defaults.leverage          = params.leverage
        defaults.strategy          = params.primary_strategy
        defaults.signal_blend      = params.signal_blend

        # 3. Spread / liquidity check (DNA)
        dna = self.dna.get(exchange)
        if dna:
            spread_profile = dna.get_spread_profile(symbol)
            if spread_profile:
                defaults.spread_quality     = spread_profile.get_current_spread_quality()
                import time as t_mod
                hour = int((t_mod.time() % 86400) / 3600)
                defaults.current_spread_pct = spread_profile.hourly_spreads[hour][0]
                defaults.is_good_liquidity  = spread_profile.is_good_time_to_trade()

                # Zbyt drogi spread → pomiń
                rt_fee = params.fee_taker * 2
                if defaults.current_spread_pct + rt_fee > params.take_profit_pct / 100 * 0.6:
                    defaults.should_trade = False
                    defaults.skip_reason  = f"SPREAD_TOO_HIGH({defaults.current_spread_pct*100:.3f}%)"
                    return defaults

            # Ściany z DNA (support/resistance)
            walls = dna.get_wall_levels(symbol, current_price)
            defaults.nearest_resistance = walls.get("nearest_resistance")
            defaults.nearest_support    = walls.get("nearest_support")

            # Timing anomalies
            anomalies = dna.get_active_anomalies(symbol)
            if anomalies:
                best = anomalies[0]
                defaults.timing_anomaly  = best.direction
                defaults.anomaly_strength = best.signal_strength

        # 4. Optimal size z market impact
        if dna:
            impact = dna.impact_profiles.get(symbol)
            if impact and impact.n_obs >= 5:
                opt_size = impact.optimal_size_for_target_slippage(0.0003)
                defaults.optimal_size_usd = min(params.max_size_usd, max(params.min_order_usd, opt_size))

        # 5. Funding arb check
        arb_opps = self.optimizer.get_funding_arb(exchange)
        sym_arb  = next((o for o in arb_opps if o["symbol"] == symbol), None)
        defaults.funding_arb_signal = sym_arb

        # 6. Latency arb check
        latency_opps = self.optimizer.get_latency_arb()
        lat_arb = next(
            (o for o in latency_opps if o["symbol"] == symbol and o["buy_exchange"] == exchange),
            None
        )
        defaults.latency_arb_signal = lat_arb

        return defaults

    # ─── RECORDING ────────────────────────────────────────────────────────────

    def record_orderbook(self, exchange: str, symbol: str, bids: List, asks: List) -> None:
        """Naucz DNA giełdy z orderbooka."""
        dna = self.dna.get(exchange)
        if dna:
            if bids and asks:
                dna.record_spread(symbol, bids[0][0], asks[0][0])
            dna.record_orderbook(symbol, bids, asks)

        # Cross-exchange price update
        if bids:
            mid = (bids[0][0] + (asks[0][0] if asks else bids[0][0])) / 2
            self.optimizer.update_price_cross_exchange(symbol, exchange, mid)

    def record_candle(
        self,
        exchange:    str,
        symbol:      str,
        open_price:  float,
        close_price: float,
        ts_ms:       int,
    ) -> None:
        """Ucz DNA giełdy ze świec (timing anomaly detection)."""
        dna = self.dna.get(exchange)
        if dna:
            dna.record_candle_return(symbol, open_price, close_price, ts_ms)

    def record_execution(
        self,
        exchange:       str,
        symbol:         str,
        intended_price: float,
        actual_price:   float,
        size_usd:       float,
        side:           str,
    ) -> None:
        """Zapisz dane o wykonaniu zlecenia (market impact learning)."""
        dna = self.dna.get(exchange)
        if dna:
            dna.record_execution(symbol, intended_price, actual_price, size_usd, side)

    def record_funding_rate(self, exchange: str, symbol: str, rate: float) -> Optional[Dict]:
        """Aktualizuj funding rate i zwróć sygnał arb jeśli jest."""
        return self.optimizer.update_funding_rate(exchange, symbol, rate)

    def record_trade_result(
        self,
        exchange:    str,
        symbol:      str,
        pnl_pct:     float,
        fee_pct:     float,
        hold_min:    float,
        confidence:  float,
        direction:   str,
        exit_reason: str,
    ) -> None:
        """Zapisz wynik transakcji do wszystkich systemów."""
        # Strategy optimizer
        self.optimizer.record_result(
            exchange, symbol, pnl_pct, fee_pct, hold_min,
            confidence, direction, exit_reason,
        )

        # DNA profiler
        dna = self.dna.get(exchange)
        if dna:
            strategy = self.optimizer.get_params(exchange, symbol).primary_strategy
            dna.record_trade_result(symbol, strategy, pnl_pct, fee_pct, hold_min)

        # Pair discovery
        disc = self.discovery.get(exchange)
        if disc:
            disc.record_live_result(symbol, pnl_pct)

    # ─── PAIR DISCOVERY CYCLE ─────────────────────────────────────────────────

    async def run_discovery_scan(self, exchange: str, connector) -> List[str]:
        """
        Uruchom skan odkrywania nowych par na giełdzie.
        Zwraca listę nowo odkrytych symboli.
        """
        disc = self.discovery.get(exchange)
        if not disc:
            return []

        now = time.time()
        if now - self._last_scan.get(exchange, 0) < disc._scan_interval:
            return []  # za wcześnie

        self._last_scan[exchange] = now
        discovered = await disc.scan_exchange(connector)

        # Aktualizuj DNA dla nowych par (zainicjuj profile)
        dna = self.dna.get(exchange)
        if dna:
            for sym in discovered:
                if sym not in dna.spread_profiles:
                    from .dna_profiler import SpreadProfile
                    dna.spread_profiles[sym] = SpreadProfile(sym, exchange)

        return discovered

    def update_sandbox(self, exchange: str, prices: Dict[str, float]) -> None:
        """Aktualizuj paper trading sandbox dla par w testowaniu."""
        disc = self.discovery.get(exchange)
        if disc:
            disc.update_sandbox(prices)

    def open_sandbox_trade(
        self,
        exchange:    str,
        symbol:      str,
        direction:   str,
        entry_price: float,
        tp_price:    float,
        sl_price:    float,
    ) -> None:
        """Otwórz paper trade dla pary w sandboxie."""
        disc = self.discovery.get(exchange)
        if disc and symbol in disc.sandbox_pairs:
            disc.open_sandbox_trade(symbol, direction, entry_price, tp_price, sl_price)

    # ─── EXCHANGE BEST SELECTION ──────────────────────────────────────────────

    def get_best_exchange_for_symbol(self, symbol: str) -> Tuple[str, Dict]:
        """
        Znajdź najlepszą giełdę dla handlu danym symbolem.
        Uwzględnia: opłaty, spread, wyniki historyczne, płynność.
        """
        # Sprawdź na których giełdach symbol jest aktywny
        available = [
            ex for ex in self.exchanges
            if symbol in self.discovery.get(ex, PairDiscoveryEngine(ex)).active
        ]

        if not available:
            available = self.exchanges  # fallback: wszystkie giełdy

        return self.optimizer.get_best_exchange_for_symbol(symbol, available)

    # ─── REPORTS ─────────────────────────────────────────────────────────────

    def get_full_report(self) -> Dict:
        """Pełny raport ze stanu intelligence systemu."""
        report = {
            "exchanges": {},
            "global": {
                "total_tracked_pairs": 0,
                "total_active_pairs":  0,
                "total_sandbox_pairs": 0,
                "top_performers":      [],
            },
        }

        all_performers = []

        for ex in self.exchanges:
            # DNA summary
            dna_summary = self.dna[ex].get_summary() if ex in self.dna else {}

            # Discovery report
            disc_report = self.discovery[ex].get_report() if ex in self.discovery else {}

            # Optimizer report
            opt_report = self.optimizer.get_exchange_report(ex)

            # Timing anomalies
            active_anomalies = []
            if ex in self.dna:
                for a in self.dna[ex].get_active_anomalies():
                    active_anomalies.append({
                        "symbol":    a.symbol,
                        "direction": a.direction,
                        "strength":  round(a.signal_strength, 3),
                        "hour_utc":  a.hour_utc,
                    })

            report["exchanges"][ex] = {
                "dna":       dna_summary,
                "discovery": disc_report,
                "optimizer": opt_report,
                "active_anomalies": active_anomalies[:5],
                "funding_arb": self.optimizer.get_funding_arb(ex)[:3],
            }

            # Global counters
            report["global"]["total_tracked_pairs"] += len(self.discovery[ex].pairs) if ex in self.discovery else 0
            report["global"]["total_active_pairs"]  += len(self.discovery[ex].active) if ex in self.discovery else 0
            report["global"]["total_sandbox_pairs"] += len(self.discovery[ex].sandbox_pairs) if ex in self.discovery else 0

            # Top performers
            for sym, perf in opt_report.get("symbols", {}).items():
                all_performers.append({
                    "exchange": ex, "symbol": sym,
                    "win_rate": perf.get("win_rate", 0),
                    "avg_net":  perf.get("avg_net", 0),
                    "trades":   perf.get("trades", 0),
                })

        report["global"]["top_performers"] = sorted(
            [p for p in all_performers if p["trades"] >= 10],
            key=lambda x: -x["avg_net"]
        )[:20]

        return report

    def get_status_line(self) -> str:
        """Krótki status systemu do logowania."""
        total_active = sum(len(self.discovery[ex].active) for ex in self.exchanges if ex in self.discovery)
        total_sandbox = sum(len(self.discovery[ex].sandbox_pairs) for ex in self.exchanges if ex in self.discovery)
        n_anomalies = sum(
            len([a for a in self.dna[ex].timing_anomalies if a.signal_strength > 0.3])
            for ex in self.exchanges if ex in self.dna
        )
        return (
            f"💰 Active: {total_active} pairs | "
            f"🧪 Sandbox: {total_sandbox} | "
            f"🕐 Anomalies: {n_anomalies}"
        )

    # ─── PERSISTENCE ─────────────────────────────────────────────────────────

    def save_all(self) -> None:
        """Zapisz wszystkie komponenty."""
        for ex in self.exchanges:
            if ex in self.dna:
                self.dna[ex].save()
            if ex in self.discovery:
                self.discovery[ex].save()
        self.optimizer.save()

    def _background_save(self) -> None:
        """Background thread - auto-save co 10 minut."""
        while not self._stop.is_set():
            time.sleep(600)
            try:
                self.save_all()
                logger.debug("💾 Exchange Intelligence auto-saved")
            except Exception as e:
                logger.debug(f"Auto-save error: {e}")

    def stop(self) -> None:
        """Zatrzymaj background thread i zapisz."""
        self._stop.set()
        self.save_all()
