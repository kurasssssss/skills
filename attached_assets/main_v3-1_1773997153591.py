"""
╔══════════════════════════════════════════════════════════════════╗
║         QUANTUM TRADER v3.0 — ULTRA INTELLIGENT SYSTEM          ║
║                                                                  ║
║  🧠  HMM + GARCH + Hurst + Fractal Dimension                    ║
║  🤖  Double DQN + Prioritized Replay + Noisy Networks           ║
║  🔬  VPIN + Liquidation Heatmap + Kalman Filter                 ║
║  🧬  CMA-ES + Population-Based Training + NSGA-II               ║
║  ⚖️   CVaR + Optimal f + Anti-Martingale                        ║
║  📊  Bayesian Weights + Stacking + Meta-Learning                ║
║  🏦  Exchange DNA + Pair Discovery + Strategy Optimizer         ║
║                                                                  ║
║  Każda giełda = własna strategia                                 ║
║  Ciągłe odkrywanie nowych par walutowych                        ║
║  Pełna adaptacja do każdego reżimu rynkowego                   ║
╚══════════════════════════════════════════════════════════════════╝
"""

import asyncio
import logging
import time
import signal
import sys
import os
import json
import numpy as np
from typing import Dict, List, Optional, Set
from datetime import datetime, timezone

# ─── LOGGING ──────────────────────────────────────────────────────────────────
os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(levelname)-5s │ %(name)-26s │ %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("logs/quantum_v3.log", encoding="utf-8"),
    ]
)
logger = logging.getLogger("quantum.main")

# ─── IMPORTS ──────────────────────────────────────────────────────────────────
from config.settings import EXCHANGE_CREDENTIALS, TRADING_PAIRS
from config.settings import capital as CAP, profit as PRF, ml as ML

from exchange.connector    import ExchangeManager
from risk.position_manager import PositionManager
from ml.pattern_engine     import SignalEngineFactory, OHLCV

# Advanced ML
from ml.advanced.regime_engine    import RegimeManager, MarketRegime
from ml.advanced.dynamic_ensemble import DynamicEnsemble, FundingRateMonitor
from ml.advanced.ultra_mutator    import UltraMutationOrchestrator

# Exchange Intelligence
from exchange.intelligence.manager import ExchangeIntelligenceManager

# Risk
from risk.advanced.ultra_risk import UltraPositionSizer, DrawdownCircuitBreaker


BANNER = """
╔══════════════════════════════════════════════════════════════════╗
║  QUANTUM TRADER  v3.0 — Exchange-Aware Adaptive AI Scalper      ║
╠══════════════════════════════════════════════════════════════════╣
║  Inicjalizacja systemów...                                       ║
╚══════════════════════════════════════════════════════════════════╝
"""


# ─── GŁÓWNY ORCHESTRATOR ──────────────────────────────────────────────────────

class QuantumTraderV3:

    def __init__(self):
        print(BANNER)

        # Lista giełd z konfiguracji
        self.exchange_names = [
            ex for ex in ["binance", "bybit", "okx", "kucoin", "gate"]
            if ex in EXCHANGE_CREDENTIALS and EXCHANGE_CREDENTIALS[ex].get("api_key", "")
        ]
        if not self.exchange_names:
            logger.warning("⚠️  Brak kluczy API! Uruchamiam w trybie DEMO")
            self.exchange_names = ["binance"]  # demo

        # ── Silniki ─────────────────────────────────────────────────────────
        self.exchange_mgr  = ExchangeManager(EXCHANGE_CREDENTIALS)
        self.positions     = PositionManager(self.exchange_mgr)
        self.signal_factory = SignalEngineFactory()

        # Advanced ML
        self.regime_mgr   = RegimeManager()
        self.ensemble     = DynamicEnsemble()
        self.funding_mon  = FundingRateMonitor()
        self.mutator      = UltraMutationOrchestrator()

        # Exchange Intelligence (kluczowy nowy system)
        self.intel = ExchangeIntelligenceManager(self.exchange_names)

        # Risk
        self.risk    = UltraPositionSizer()
        self.circuit = DrawdownCircuitBreaker()

        # ── State ────────────────────────────────────────────────────────────
        self.running        = False
        self._session_start = time.time()
        self._price_cache:  Dict[str, float]    = {}   # symbol → price
        self._last_price:   Dict[str, float]    = {}   # symbol → prev price
        self._candle_cache: Dict[str, List]     = {}   # symbol → candles
        self._stats = {
            "signals_generated": 0,
            "signals_executed":  0,
            "pairs_expanded":    0,
            "exchanges_active":  len(self.exchange_names),
        }

        # Load saved state
        self.mutator.load()

        # Signals
        signal.signal(signal.SIGINT,  self._on_shutdown)
        signal.signal(signal.SIGTERM, self._on_shutdown)

        logger.info(f"✅ Quantum Trader v3.0 ready — Giełdy: {', '.join(self.exchange_names)}")

    def _on_shutdown(self, sig, frame):
        logger.info("⛔ Shutdown requested...")
        self.running = False

    # ─── TASK: DATA PIPELINE ─────────────────────────────────────────────────

    async def _task_data_pipeline(self):
        """
        Główna pętla danych — odświeża świece, orderbooki, funding rates
        dla wszystkich aktywnych par na wszystkich giełdach.
        """
        logger.info("📡 Task: Data Pipeline started")

        while self.running:
            try:
                for exchange_name in self.exchange_names:
                    symbols = self.intel.get_active_symbols(exchange_name)

                    # Paczki po 5 symboli równolegle
                    for i in range(0, len(symbols), 5):
                        batch = symbols[i:i+5]
                        tasks = [
                            self._fetch_symbol_data(exchange_name, sym)
                            for sym in batch
                        ]
                        await asyncio.gather(*tasks, return_exceptions=True)
                        await asyncio.sleep(0.05)

                await asyncio.sleep(30)  # co 30 sekund

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Data pipeline error: {e}", exc_info=True)
                await asyncio.sleep(5)

    async def _fetch_symbol_data(self, exchange: str, symbol: str):
        """Pobierz dane dla jednego symbolu."""
        try:
            connector = await self._get_connector(exchange)
            if not connector:
                return

            # Świece 5m
            candles = await connector.get_candles(symbol, "5m", limit=100)
            if candles:
                self._candle_cache[symbol] = candles

                # Cena aktualna
                latest = candles[-1]
                self._price_cache[symbol] = latest[4]  # close

                # Zasilaj signal engine
                engine = self.signal_factory.get_or_create(symbol)
                for c in candles[-20:]:  # tylko nowe
                    engine.add_candle("5m", OHLCV(
                        timestamp=c[0], open=c[1], high=c[2],
                        low=c[3], close=c[4], volume=c[5]
                    ))

                # Zasilaj regime engine
                for c in candles[-10:]:
                    self.regime_mgr.ingest(symbol, c[4])

                # DNA: ucz się ze świec
                for c in candles[-5:]:
                    self.intel.record_candle(exchange, symbol, c[1], c[4], int(c[0]))

            # Orderbook
            try:
                ob = await connector.get_orderbook(symbol, depth=20)
                if ob.get("bids") and ob.get("asks"):
                    self.intel.record_orderbook(
                        exchange, symbol, ob["bids"], ob["asks"]
                    )
            except Exception:
                pass

            # Funding rate (jeśli futures)
            try:
                funding = await connector.get_funding_rate(symbol)
                if funding and "rate" in funding:
                    arb_signal = self.intel.record_funding_rate(
                        exchange, symbol, funding["rate"]
                    )
                    if arb_signal:
                        logger.info(
                            f"💰 FUNDING ARB [{exchange}] {symbol}: "
                            f"{arb_signal['direction']} ({arb_signal['funding_rate']*100:.3f}%)"
                        )
            except Exception:
                pass

        except Exception as e:
            logger.debug(f"Fetch {exchange}/{symbol}: {e}")

    async def _get_connector(self, exchange: str):
        """Pobierz connector dla giełdy."""
        try:
            _, connector = await self.exchange_mgr.get_best_exchange("BTC/USDT")
            return connector
        except Exception:
            return None

    # ─── TASK: PAIR DISCOVERY ─────────────────────────────────────────────────

    async def _task_pair_discovery(self):
        """
        Cykliczne skanowanie giełd w poszukiwaniu nowych par.
        """
        logger.info("🔍 Task: Pair Discovery started")
        await asyncio.sleep(60)  # poczekaj na start danych

        while self.running:
            try:
                for exchange_name in self.exchange_names:
                    connector = await self._get_connector(exchange_name)
                    if not connector:
                        continue

                    newly_found = await self.intel.run_discovery_scan(
                        exchange_name, self.exchange_mgr
                    )

                    if newly_found:
                        self._stats["pairs_expanded"] += len(newly_found)
                        logger.info(
                            f"🌐 [{exchange_name}] Odkryto {len(newly_found)} nowych par: "
                            f"{', '.join(newly_found[:5])}{'...' if len(newly_found) > 5 else ''}"
                        )

                    await asyncio.sleep(2)

                # Aktualizuj sandbox
                for exchange_name in self.exchange_names:
                    self.intel.update_sandbox(exchange_name, dict(self._price_cache))

                # Raport rozszerzenia
                report = self.intel.get_full_report()
                global_stats = report.get("global", {})
                logger.info(
                    f"📊 Pary: {global_stats.get('total_active_pairs', 0)} aktywne "
                    f"| {global_stats.get('total_sandbox_pairs', 0)} sandbox "
                    f"| {global_stats.get('total_tracked_pairs', 0)} śledzone"
                )

                await asyncio.sleep(1800)  # co 30 minut raportuj

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Discovery error: {e}", exc_info=True)
                await asyncio.sleep(30)

    # ─── TASK: SIGNAL PROCESSING ──────────────────────────────────────────────

    async def _task_signal_processing(self):
        """
        Główna pętla generowania i wykonywania sygnałów.
        Per giełda, per para — z pełną inteligencją.
        """
        logger.info("🎯 Task: Signal Processing started")
        await asyncio.sleep(90)  # poczekaj na dane

        while self.running:
            try:
                if not self.circuit.allow_new_entries:
                    await asyncio.sleep(5)
                    continue

                current_params = self.mutator.get_current()
                tasks = []

                for exchange_name in self.exchange_names:
                    symbols = self.intel.get_active_symbols(exchange_name)

                    for symbol in symbols:
                        if symbol in self.positions.get_open_symbols():
                            continue  # już mamy pozycję

                        price = self._price_cache.get(symbol, 0)
                        if price <= 0:
                            continue

                        tasks.append(
                            self._process_symbol_signal(
                                exchange_name, symbol, price, current_params
                            )
                        )

                if tasks:
                    await asyncio.gather(*tasks, return_exceptions=True)

                await asyncio.sleep(5)  # skanuj co 5 sekund

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Signal processing error: {e}", exc_info=True)
                await asyncio.sleep(5)

    async def _process_symbol_signal(
        self,
        exchange: str,
        symbol:   str,
        price:    float,
        params,
    ):
        """Przetwórz sygnał dla jednego symbolu na jednej giełdzie."""
        try:
            # ── 1. Exchange Intelligence Enhancement ───────────────────────
            enh = self.intel.get_trade_enhancement(exchange, symbol, price)

            # Pomiń jeśli intelligence mówi nie
            if not enh.should_trade:
                return

            # Pomiń jeśli zły spread
            if not enh.is_good_liquidity and enh.spread_quality == "POOR":
                return

            # ── 2. Bazowy sygnał (Pattern Engine) ─────────────────────────
            engine = self.signal_factory.get_or_create(symbol)
            base_sig = engine.generate_signal("5m")

            if base_sig is None:
                return

            # ── 3. Reżim rynkowy ──────────────────────────────────────────
            regime_state = self.regime_mgr.analyze(symbol)

            if regime_state.regime == MarketRegime.CRISIS:
                return

            regime_mult = self.regime_mgr.get_position_multiplier(symbol)

            # ── 4. Użyj parametrów z Exchange Intelligence ──────────────
            # Priorytety: enhancement (exchange-specific) > params (mutacja)
            tp_pct  = enh.optimal_tp_pct
            sl_pct  = enh.optimal_sl_pct
            min_conf = enh.min_confidence

            # Bonus timing anomaly — wzmocnij sygnał
            if enh.timing_anomaly and enh.timing_anomaly == base_sig.direction:
                base_sig = type(base_sig)(
                    direction=base_sig.direction,
                    confidence=min(0.98, base_sig.confidence + enh.anomaly_strength * 0.15),
                    entry_price=base_sig.entry_price,
                    metadata=base_sig.metadata,
                )

            # ── 5. Sprawdź funding arb okazję ─────────────────────────────
            if enh.funding_arb_signal:
                arb = enh.funding_arb_signal
                # Override sygnał na funding arb
                final_dir  = arb["direction"]
                final_conf = arb["confidence"]
                strategy   = "FUNDING_ARB"
            else:
                # Standardowy sygnał
                final_dir  = base_sig.direction
                final_conf = base_sig.confidence
                strategy   = enh.strategy

            if final_conf < min_conf:
                return

            if final_dir == "NEUTRAL":
                return

            # ── 6. Czy ściany blokują? ────────────────────────────────────
            if final_dir == "LONG" and enh.nearest_resistance:
                dist_to_wall = (enh.nearest_resistance - price) / price
                if dist_to_wall < tp_pct / 100 * 0.5:
                    # TP za blisko ściany → zmniejsz TP
                    tp_pct = dist_to_wall * 100 * 0.85
                    if tp_pct < 0.4:
                        return  # zbyt małe TP

            elif final_dir == "SHORT" and enh.nearest_support:
                dist_to_wall = (price - enh.nearest_support) / price
                if dist_to_wall < tp_pct / 100 * 0.5:
                    tp_pct = dist_to_wall * 100 * 0.85
                    if tp_pct < 0.4:
                        return

            # ── 7. Pozycja sizing ─────────────────────────────────────────
            open_syms = self.positions.get_open_symbols()
            size_usd = self.risk.compute_size(
                total_capital=CAP.total_capital_usd,
                open_symbols=open_syms,
                current_symbol=symbol,
                confidence=final_conf,
                regime_mult=regime_mult,
                min_size=CAP.min_trade_usd,
                max_size=min(CAP.max_trade_usd, enh.max_size_usd),
            )

            if size_usd < CAP.min_trade_usd:
                return

            if len(open_syms) >= CAP.max_concurrent_positions:
                return

            # ── 8. Ceny TP/SL ────────────────────────────────────────────
            if final_dir == "LONG":
                tp = price * (1 + tp_pct / 100)
                sl = price * (1 - sl_pct / 100)
            else:
                tp = price * (1 - tp_pct / 100)
                sl = price * (1 + sl_pct / 100)

            # ── 9. Wykonaj zlecenie ───────────────────────────────────────
            self._stats["signals_generated"] += 1

            success, trade_info = await self.positions.open_position(
                symbol=symbol,
                direction=final_dir,
                size_usd=size_usd,
                entry_price=price,
                take_profit=tp,
                stop_loss=sl,
                exchange=exchange,
                leverage=enh.leverage,
                metadata={
                    "strategy":    strategy,
                    "confidence":  final_conf,
                    "regime":      regime_state.regime.value,
                    "exchange":    exchange,
                    "spread_quality": enh.spread_quality,
                    "tp_pct":      tp_pct,
                    "sl_pct":      sl_pct,
                },
            )

            if success:
                self._stats["signals_executed"] += 1

                # Sandbox trade też dla par w sandboxie
                self.intel.open_sandbox_trade(
                    exchange, symbol, final_dir, price, tp, sl
                )

                logger.info(
                    f"✅ [{exchange}] {final_dir} {symbol} "
                    f"@ {price:.4f} "
                    f"TP={tp:.4f}(+{tp_pct:.2f}%) "
                    f"SL={sl:.4f}(-{sl_pct:.2f}%) "
                    f"${size_usd:.0f} "
                    f"conf={final_conf:.2f} "
                    f"[{strategy}|{enh.spread_quality}]"
                )

                # Record execution data for market impact learning
                if trade_info and "actual_price" in trade_info:
                    self.intel.record_execution(
                        exchange, symbol,
                        intended_price=price,
                        actual_price=trade_info["actual_price"],
                        size_usd=size_usd,
                        side="buy" if final_dir == "LONG" else "sell",
                    )

        except Exception as e:
            logger.debug(f"Signal {exchange}/{symbol}: {e}")

    # ─── TASK: POSITION MONITORING ────────────────────────────────────────────

    async def _task_position_monitoring(self):
        """Monitoruje otwarte pozycje i zamyka przy TP/SL/trailing/timeout."""
        logger.info("👁️ Task: Position Monitor started")

        while self.running:
            try:
                closed_positions = await self.positions.update_all(
                    self._price_cache
                )

                for pos in closed_positions:
                    # Zapisz wynik do WSZYSTKICH systemów
                    pnl     = pos.get("pnl_pct",   0.0)
                    fee     = pos.get("fee_pct",    0.0)
                    hold    = pos.get("hold_min",   0.0)
                    conf    = pos.get("confidence", 0.6)
                    exch    = pos.get("exchange",   self.exchange_names[0])
                    sym     = pos.get("symbol",     "")
                    direct  = pos.get("direction",  "LONG")
                    reason  = pos.get("exit_reason","UNKNOWN")

                    if not sym:
                        continue

                    # Exchange Intelligence
                    self.intel.record_trade_result(
                        exch, sym, pnl, fee, hold, conf, direct, reason
                    )

                    # Risk system
                    self.risk.record_result(pnl > 0, pnl)

                    # Mutator
                    self.mutator.record_trade({
                        "pnl_pct":    pnl,
                        "confidence": conf,
                        "duration_min": hold,
                        "exchange":   exch,
                        "symbol":     sym,
                    })

                    # Circuit breaker update
                    daily_pnl = self.positions.daily_pnl_pct
                    action, msg = self.circuit.update(daily_pnl)
                    if action != "NORMAL":
                        logger.warning(f"⚡ Circuit Breaker [{action}]: {msg}")

                    # Log
                    emoji = "✅" if pnl > 0 else "❌"
                    logger.info(
                        f"{emoji} [{exch}] {sym} zamknięte: "
                        f"{'+'if pnl>0 else ''}{pnl:.3f}% netto "
                        f"(fee={fee:.3f}%) "
                        f"hold={hold:.0f}m "
                        f"[{reason}]"
                    )

                await asyncio.sleep(3)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Position monitor error: {e}", exc_info=True)
                await asyncio.sleep(3)

    # ─── TASK: MUTATION ───────────────────────────────────────────────────────

    async def _task_mutation(self):
        """
        Cykliczna mutacja parametrów systemu.
        CMA-ES (co 30min) + PBT (co 2h) + NSGA-II (co 6h).
        """
        logger.info("🧬 Task: Mutation Engine started")
        await asyncio.sleep(120)

        while self.running:
            try:
                new_params = self.mutator.maybe_mutate()

                if new_params:
                    report = self.mutator.get_mutation_report()
                    logger.info(
                        f"🧬 Mutacja: "
                        f"TP={new_params.target_profit:.2f}% "
                        f"SL={new_params.stop_loss:.2f}% "
                        f"conf={new_params.min_confidence:.2f} "
                        f"(CMA-ES gen={report.get('cmaes_gen',0)} "
                        f"PBT gen={report.get('pbt_gen',0)})"
                    )

                    # Propaguj nowe parametry do strategy optimizera
                    for ex in self.exchange_names:
                        for sym in self.intel.get_active_symbols(ex):
                            # Delikatnie zaktualizuj exchange-specific params
                            ex_params = self.intel.optimizer.get_params(ex, sym)
                            # Blend: 30% mutacja, 70% exchange-learned
                            ex_params.min_confidence = (
                                0.7 * ex_params.min_confidence +
                                0.3 * new_params.min_confidence
                            )
                            ex_params.take_profit_pct = (
                                0.7 * ex_params.take_profit_pct +
                                0.3 * new_params.target_profit
                            )

                await asyncio.sleep(60)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Mutation error: {e}", exc_info=True)
                await asyncio.sleep(60)

    # ─── TASK: REGIME ANALYSIS ────────────────────────────────────────────────

    async def _task_regime_analysis(self):
        """Cykliczna analiza reżimów rynkowych dla wszystkich par."""
        logger.info("🌡️ Task: Regime Analysis started")
        await asyncio.sleep(60)

        while self.running:
            try:
                all_symbols = set()
                for ex in self.exchange_names:
                    all_symbols.update(self.intel.get_active_symbols(ex))

                for symbol in list(all_symbols)[:20]:  # top 20 na raz
                    self.regime_mgr.analyze(symbol)
                    await asyncio.sleep(0.1)

                global_regime = self.regime_mgr.get_global_regime(list(all_symbols)[:10])

                if global_regime == MarketRegime.CRISIS:
                    logger.warning("🚨 GLOBALNY KRYZYS wykryty — ograniczam handel!")

                await asyncio.sleep(60)  # co minutę

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.debug(f"Regime analysis: {e}")
                await asyncio.sleep(30)

    # ─── TASK: STATISTICS ─────────────────────────────────────────────────────

    async def _task_statistics(self):
        """Cykliczne logowanie statystyk."""
        logger.info("📊 Task: Statistics started")

        while self.running:
            try:
                await asyncio.sleep(120)  # co 2 minuty

                uptime_h = (time.time() - self._session_start) / 3600
                open_pos = len(self.positions.get_open_symbols())
                daily_pnl = self.positions.daily_pnl_pct

                # Intelligence status
                intel_status = self.intel.get_status_line()

                # Risk diagnostics
                risk_diag = self.risk.get_diagnostics()

                # Mutation report
                mut_report = self.mutator.get_mutation_report()

                logger.info("─" * 72)
                logger.info(
                    f"📊 STATS │ "
                    f"Uptime: {uptime_h:.1f}h │ "
                    f"Sygnały: {self._stats['signals_generated']} gen / {self._stats['signals_executed']} exe │ "
                    f"Open: {open_pos} │ "
                    f"PnL: {daily_pnl:+.3f}%"
                )
                logger.info(f"🏦 INTEL │ {intel_status}")
                logger.info(
                    f"⚖️ RISK  │ "
                    f"WinRate: {risk_diag['win_rate']*100:.1f}% │ "
                    f"CVaR: {risk_diag['cvar_95']:.3f}% │ "
                    f"Streak: {risk_diag['streak']:+d} │ "
                    f"Circuit: {risk_diag['circuit_level']}"
                )
                logger.info(
                    f"🧬 MUTATE│ "
                    f"CMA-ES gen={mut_report.get('cmaes_gen',0)} │ "
                    f"PBT gen={mut_report.get('pbt_gen',0)} │ "
                    f"Pareto={mut_report.get('nsga2_pareto_size',0)} │ "
                    f"Fitness={mut_report.get('current_fitness',0):.4f}"
                )
                logger.info("─" * 72)

                # Zapisz statystyki do pliku
                self._save_performance_snapshot(daily_pnl, open_pos)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.debug(f"Stats error: {e}")

    def _save_performance_snapshot(self, daily_pnl: float, open_pos: int):
        """Zapisz snapshot wydajności."""
        try:
            snap = {
                "ts":            time.time(),
                "daily_pnl_pct": daily_pnl,
                "open_positions": open_pos,
                "signals_gen":   self._stats["signals_generated"],
                "signals_exe":   self._stats["signals_executed"],
                "pairs_expanded": self._stats["pairs_expanded"],
                "exchanges":     self.exchange_names,
                "active_pairs":  {
                    ex: self.intel.get_active_symbols(ex)
                    for ex in self.exchange_names
                },
            }
            with open("logs/performance.json", "w") as f:
                json.dump(snap, f, indent=2)
        except Exception:
            pass

    # ─── MAIN ENTRY POINT ─────────────────────────────────────────────────────

    async def run(self):
        """Uruchom wszystkie zadania asynchronicznie."""
        self.running = True
        logger.info("🚀 Quantum Trader v3.0 — START")

        tasks = [
            asyncio.create_task(self._task_data_pipeline(),      name="data_pipeline"),
            asyncio.create_task(self._task_pair_discovery(),     name="pair_discovery"),
            asyncio.create_task(self._task_signal_processing(),  name="signals"),
            asyncio.create_task(self._task_position_monitoring(),name="positions"),
            asyncio.create_task(self._task_mutation(),           name="mutation"),
            asyncio.create_task(self._task_regime_analysis(),    name="regime"),
            asyncio.create_task(self._task_statistics(),         name="stats"),
        ]

        try:
            await asyncio.gather(*tasks, return_exceptions=True)
        except asyncio.CancelledError:
            pass
        finally:
            for t in tasks:
                t.cancel()

            logger.info("🔴 Zamykam wszystkie pozycje...")
            try:
                await self.positions.close_all(self._price_cache, reason="SHUTDOWN")
            except Exception as e:
                logger.error(f"Close all error: {e}")

            logger.info("💾 Zapisuję stan systemu...")
            self.intel.stop()
            self.mutator.save()

            logger.info("✅ Quantum Trader zatrzymany.")

    def start(self):
        """Główny punkt wejścia."""
        try:
            asyncio.run(self.run())
        except KeyboardInterrupt:
            pass


# ─── ENTRY POINT ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("""
╔══════════════════════════════════════════════════════════════════╗
║  QUANTUM TRADER v3.0                                             ║
║  ⚠️  WAŻNE: Używaj TYLKO na testnecie zanim przejdziesz do live! ║
╚══════════════════════════════════════════════════════════════════╝
    """)

    trader = QuantumTraderV3()
    trader.start()
