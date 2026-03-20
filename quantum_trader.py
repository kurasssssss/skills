"""
QUANTUM TRADER — Główny Orkiestrator
=====================================
Łączy wszystkie komponenty w jeden system:
  1. Pobiera dane rynkowe
  2. Generuje sygnały ML
  3. Zarządza pozycjami
  4. Mutuje parametry adaptacyjnie
  5. Raportuje wydajność

Architektura event-driven z asyncio.
"""

import asyncio
import logging
import time
import json
import signal
import sys
import os
from typing import Dict, List, Optional
from datetime import datetime

# ─── KONFIGURACJA LOGOWANIA ──────────────────────────────────────────────────
os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("logs/quantum_trader.log", encoding="utf-8"),
    ]
)
logger = logging.getLogger("quantum.main")

# from config.settings import (
#     EXCHANGE_CREDENTIALS, TRADING_PAIRS,
#     capital as cap_cfg, profit as prf_cfg, ml as ml_cfg
# )
# from exchange.connector import ExchangeManager
# from ml.pattern_engine import SignalEngineFactory, Signal, OHLCV
# from risk.position_manager import PositionManager


# ─── BANNER ──────────────────────────────────────────────────────────────────

BANNER = """
╔══════════════════════════════════════════════════════════════════╗
║          QUANTUM TRADER — Multimodalny System AI                 ║
║          Scalping Engine v2.0 | Adaptacyjny + Mutujący           ║
║                                                                  ║
║  ⚠️  UWAGA: To jest DEMO. Używaj testnet do testów!              ║
║  ⚠️  Handel na prawdziwych środkach = ryzyko utraty kapitału!    ║
╚══════════════════════════════════════════════════════════════════╝
"""


# ─── DATA PIPELINE ───────────────────────────────────────────────────────────

class DataPipeline:
    """Zarządza pobieraniem i dystrybucją danych rynkowych."""
    
    def __init__(self, exchange=None, signal_factory=None):
        self.exchange = exchange
        self.signals  = signal_factory
        self._last_update: Dict[str, float] = {}
    
    async def update_symbol(self, symbol: str) -> None:
        """Aktualizuje dane dla jednego symbolu."""
        try:
            if self.signals:
                engine = self.signals.get_or_create(symbol)
                # Pobierz świece dla wszystkich timeframe'ów
                if self.exchange:
                    candle_data = await self.exchange.get_candles_multi(
                        symbol, [1, 5, 15, 60], limit=200
                    )
            self._last_update[symbol] = time.time()
        
        except Exception as e:
            logger.debug(f"Data update failed {symbol}: {e}")
    
    async def update_batch(self, symbols: List[str]) -> None:
        """Aktualizuje grupę symboli równolegle."""
        tasks = [self.update_symbol(sym) for sym in symbols]
        await asyncio.gather(*tasks, return_exceptions=True)
    
    def is_stale(self, symbol: str, max_age_sec: float = 60) -> bool:
        return time.time() - self._last_update.get(symbol, 0) > max_age_sec


# ─── GŁÓWNY ORKIESTRATOR ─────────────────────────────────────────────────────

class QuantumTrader:
    """
    Serce systemu — łączy wszystkie komponenty.
    """
    
    def __init__(self, exchange=None, signals=None, positions=None, 
                 total_capital=10000.0, symbols=None):
        print(BANNER)
        
        self.exchange   = exchange
        self.signals    = signals
        self.pipeline   = DataPipeline(exchange, signals) if exchange or signals else None
        self.positions  = positions
        
        self.symbols    = symbols or ["BTC/USDT", "ETH/USDT", "SOL/USDT"]
        self.running    = False
        self._stats_interval  = 60    # statystyki co minutę
        self._signal_interval = 5     # sprawdzaj sygnały co 5s
        self._data_interval   = 30    # odśwież dane co 30s
        self._monitor_interval= 3     # monitoruj pozycje co 3s
        self._mutation_interval = 4 * 3600  # mutuj co 4h
        
        self._total_capital  = total_capital
        self._session_start  = time.time()
        self._signals_generated = 0
        self._signals_executed  = 0
        
        # Graceful shutdown
        signal.signal(signal.SIGINT,  self._handle_shutdown)
        signal.signal(signal.SIGTERM, self._handle_shutdown)
    
    def _handle_shutdown(self, sig, frame):
        logger.info("⛔ Shutdown signal received...")
        self.running = False
    
    # ── INICJALIZACJA ─────────────────────────────────────────────────────────
    
    async def _warm_up(self) -> None:
        """Wstępnie zasilij modele historycznymi danymi."""
        logger.info(f"🔥 Warmup: ładowanie danych dla {len(self.symbols)} symboli...")
        
        if self.pipeline:
            # Pobierz dane w partiach po 5
            batch_size = 5
            for i in range(0, len(self.symbols), batch_size):
                batch = self.symbols[i:i+batch_size]
                await self.pipeline.update_batch(batch)
                logger.info(f"  Załadowano {min(i+batch_size, len(self.symbols))}/{len(self.symbols)} symboli")
                await asyncio.sleep(1)  # rate limiting
        
        logger.info("✅ Warmup zakończony!")
    
    # ── PĘTLE ZADAŃ ───────────────────────────────────────────────────────────
    
    async def _task_data_update(self) -> None:
        """Pętla aktualizacji danych."""
        while self.running:
            try:
                if self.pipeline:
                    await self.pipeline.update_batch(self.symbols)
            except Exception as e:
                logger.error(f"Data update error: {e}")
            await asyncio.sleep(self._data_interval)
    
    async def _task_signal_processing(self) -> None:
        """Pętla generowania i wykonywania sygnałów."""
        while self.running:
            try:
                await self._process_signals()
            except Exception as e:
                logger.error(f"Signal processing error: {e}", exc_info=True)
            await asyncio.sleep(self._signal_interval)
    
    async def _task_position_monitoring(self) -> None:
        """Pętla monitorowania pozycji."""
        while self.running:
            try:
                if self.positions:
                    await self.positions.monitor_positions()
            except Exception as e:
                logger.error(f"Position monitoring error: {e}")
            await asyncio.sleep(self._monitor_interval)
    
    async def _task_statistics(self) -> None:
        """Pętla raportowania statystyk."""
        while self.running:
            try:
                self._print_stats()
                self._save_stats()
            except Exception as e:
                logger.error(f"Stats error: {e}")
            await asyncio.sleep(self._stats_interval)
    
    async def _task_mutation(self) -> None:
        """Pętla adaptacyjnej mutacji parametrów."""
        while self.running:
            try:
                if self.signals and hasattr(self.signals, 'maybe_mutate'):
                    self.signals.maybe_mutate()
            except Exception as e:
                logger.error(f"Mutation error: {e}")
            await asyncio.sleep(3600)  # sprawdzaj co godzinę
    
    # ── LOGIKA SYGNAŁÓW ───────────────────────────────────────────────────────
    
    async def _process_signals(self) -> None:
        """Generuje sygnały i otwiera pozycje."""
        
        # Sprawdź czy możemy handlować
        if self.positions and hasattr(self.positions, 'get_stats'):
            stats = self.positions.get_stats()
            if not stats.get("trading_allowed", True):
                logger.warning("⛔ Handel zatrzymany: dzienny limit strat!")
                return
        
        # Generuj sygnały
        signals = []
        if self.signals and hasattr(self.signals, 'generate_all_signals'):
            signals = self.signals.generate_all_signals()
        self._signals_generated += len(signals)
        
        if signals:
            logger.debug(f"📊 Sygnały: {len(signals)} wygenerowanych")
        
        for sig in signals[:5]:  # max 5 nowych pozycji na iterację
            await self._execute_signal(sig)
            await asyncio.sleep(0.1)
    
    async def _execute_signal(self, sig) -> bool:
        """Próbuje wykonać sygnał."""
        
        if not self.positions:
            return False
        
        if hasattr(self.positions, 'can_open_position'):
            can_open, reason = self.positions.can_open_position(getattr(sig, 'symbol', 'UNKNOWN'))
            if not can_open:
                return False
        
        logger.info(
            f"🎯 Sygnał {getattr(sig, 'symbol', 'UNKNOWN')} "
            f"[{getattr(sig, 'direction', 'UNKNOWN')}] | "
            f"Pewność: {getattr(sig, 'confidence', 0):.1%}"
        )
        
        if hasattr(self.positions, 'open_position'):
            pos = await self.positions.open_position(
                symbol=getattr(sig, 'symbol', None),
                direction=getattr(sig, 'direction', None),
                confidence=getattr(sig, 'confidence', 0),
                total_capital=self._total_capital,
            )
            
            if pos:
                self._signals_executed += 1
                return True
        return False
    
    # ── STATYSTYKI ────────────────────────────────────────────────────────────
    
    def _print_stats(self) -> None:
        uptime = (time.time() - self._session_start) / 3600
        
        now = datetime.now().strftime("%H:%M:%S")
        logger.info(
            f"\n{'='*65}\n"
            f"  ⏰ {now} | Uptime: {uptime:.1f}h\n"
            f"  🎲 Sygnały: gen={self._signals_generated} exe={self._signals_executed}\n"
            f"{'='*65}"
        )
    
    def _save_stats(self) -> None:
        stats = {
            "uptime_hours": round((time.time() - self._session_start) / 3600, 2),
            "signals_generated": self._signals_generated,
            "signals_executed": self._signals_executed,
            "timestamp": time.time()
        }
        try:
            with open("logs/performance.json", "w") as f:
                json.dump(stats, f, indent=2, default=str)
        except Exception:
            pass
    
    # ── GŁÓWNA PĘTLA ──────────────────────────────────────────────────────────
    
    async def run(self) -> None:
        """Uruchamia system."""
        logger.info("🚀 Uruchamianie Quantum Trader...")
        logger.info(f"💵 Kapitał: ${self._total_capital:,.2f}")
        logger.info(f"📋 Symbole: {len(self.symbols)}")
        
        self.running = True
        
        # Warmup
        await self._warm_up()
        
        # Uruchom wszystkie zadania równolegle
        tasks = [
            asyncio.create_task(self._task_data_update(),       name="data"),
            asyncio.create_task(self._task_signal_processing(),  name="signals"),
            asyncio.create_task(self._task_position_monitoring(),name="positions"),
            asyncio.create_task(self._task_statistics(),         name="stats"),
            asyncio.create_task(self._task_mutation(),            name="mutation"),
        ]
        
        logger.info("✅ System uruchomiony!")
        
        try:
            await asyncio.gather(*tasks)
        except asyncio.CancelledError:
            pass
        finally:
            self.running = False
            logger.info("🛑 Zamykanie systemu...")
            self._print_stats()
            logger.info("✅ System zatrzymany.")
    
    # ── TRYB DEMO ────────────────────────────────────────────────────────────
    
    async def run_demo(self) -> None:
        """Demo bez prawdziwych API — pokazuje jak system by działał."""
        import random
        
        logger.info("\n🎮 TRYB DEMO — symulacja handlu\n")
        self.running = True
        demo_trades = 0
        demo_pnl    = 0.0
        
        symbols_demo = ["BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT", "XRP/USDT"]
        
        while self.running and demo_trades < 50:
            await asyncio.sleep(2)
            
            # Symuluj sygnał
            symbol = random.choice(symbols_demo)
            direction = random.choice(["LONG", "SHORT"])
            confidence = random.uniform(0.62, 0.91)
            price  = {"BTC/USDT": 43500, "ETH/USDT": 2650, "SOL/USDT": 98, 
                      "BNB/USDT": 380, "XRP/USDT": 0.62}.get(symbol, 100)
            price *= random.uniform(0.99, 1.01)
            
            logger.info(
                f"[DEMO] 🎯 Sygnał: {symbol} [{direction}] @ ${price:.4f} | "
                f"Pewność: {confidence:.1%}"
            )
            
            await asyncio.sleep(1)
            outcome = random.random()
            if outcome < 0.62:
                pnl = random.uniform(0.8, 1.5)
                logger.info(f"[DEMO] 💰 Zamknięto z TP: +{pnl:.2f}%")
            elif outcome < 0.75:
                pnl = random.uniform(-0.2, 0.0)
                logger.info(f"[DEMO] 📊 Zamknięto breakeven: {pnl:.2f}%")
            else:
                pnl = -random.uniform(0.2, 0.4)
                logger.info(f"[DEMO] 💸 Zamknięto ze SL: {pnl:.2f}%")
            
            demo_pnl += pnl
            demo_trades += 1
            
            if demo_trades % 10 == 0:
                logger.info(
                    f"\n[DEMO] 📊 Podsumowanie: {demo_trades} transakcji | "
                    f"PnL skumulowany: {demo_pnl:+.2f}%\n"
                )
        
        logger.info(f"\n[DEMO] Zakończono: {demo_trades} transakcji | Łączny PnL: {demo_pnl:+.2f}%")
        self.running = False


# ─── ENTRY POINT ─────────────────────────────────────────────────────────────

async def main():
    trader = QuantumTrader()
    await trader.run_demo()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
