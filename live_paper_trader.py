#!/usr/bin/env python3
"""
╔════════════════════════════════════════════════════════════════════════════╗
║                                                                            ║
║  LIVE PAPER TRADER — NEXUS PRIME                                          ║
║  Natychmiastowy paper mode handel na live danych ze wszystkich giełd      ║
║                                                                            ║
║  • BEZ kluczy API (publiczne dane)                                        ║
║  • NATYCHMIAST po uruchomieniu                                            ║
║  • Auto-discovery par                                                      ║
║  • Wszystkie giełdy: Binance, Bybit, OKX, Gate, MEXC, Phemex, BitMEX    ║
║                                                                            ║
╚════════════════════════════════════════════════════════════════════════════╝

Użycie:
    python live_paper_trader.py         # START (domyślnie)
"""

import sys
import asyncio
import logging

sys.path.insert(0, '.')

from autonomous_trading_engine import ATEConfig, AutonomousTradingEngine

# Kolory terminala
class C:
    RESET = "\033[0m"
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    BOLD = "\033[1m"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(levelname)-7s │ %(name)s │ %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("LIVE_PAPER_TRADER")


async def main():
    """Uruchom ATE w paper mode na live danych — natychmiast"""
    
    print(f"""
╔════════════════════════════════════════════════════════════════════════════╗
║                                                                            ║
║  🚀 LIVE PAPER TRADER — NEXUS PRIME                                       ║
║     Paper Mode Trading | Live Data | Auto-Discovery                       ║
║                                                                            ║
╚════════════════════════════════════════════════════════════════════════════╝
    """)

    # Konfiguracja: paper mode + auto-discovery + wszystkie giełdy
    cfg = ATEConfig(
        dry_run=True,                          # ← Paper mode (symulacja)
        auto_discover_pairs=True,              # Odkrywaj nowe pary
        max_watched_symbols=50,                # Monitoruj 50 par
        confidence_threshold=0.80,             # Niższy próg = więcej sygnałów
        leverage=5,                            # Konserwatywna dźwignia
        capital_max_pct=0.15,                  # Max 15% per trade
        max_positions=10,                      # Max 10 pozycji
    )

    # Wszystkie dostępne giełdy do pobierania danych
    cfg.data_only_exchanges = [
        "binanceusdm",  # Binance Futures
        "bybit",        # Bybit
        "okx",          # OKX
        "gate",         # Gate.io
        "mexc",         # MEXC
        "phemex",       # Phemex
        "bitget",       # Bitget
        "bitmex",       # BitMEX
    ]

    log.info(f"{C.CYAN}Konfiguracja:{C.RESET}")
    log.info(f"  Mode:              {C.YELLOW}DRY RUN (Paper Trading){C.RESET}")
    log.info(f"  Auto-Discovery:    {C.GREEN}ENABLED{C.RESET}")
    log.info(f"  Max Pairs:         {C.BOLD}{cfg.max_watched_symbols}{C.RESET}")
    log.info(f"  Confidence:        {C.BOLD}{cfg.confidence_threshold}{C.RESET}")
    log.info(f"  Max Positions:     {C.BOLD}{cfg.max_positions}{C.RESET}")
    log.info(f"  Leverage:          {C.BOLD}{cfg.leverage}x{C.RESET}")
    log.info(f"  Exchanges:         {C.BOLD}{len(cfg.data_only_exchanges)} public{C.RESET}")

    log.info(f"\n{C.BOLD}{C.GREEN}➜ Inicjalizacja systemu...{C.RESET}\n")

    # Stwórz i uruchom engine
    try:
        engine = AutonomousTradingEngine(cfg)
        log.info(f"{C.GREEN}✓ Engine zainicjalizowany{C.RESET}")
        
        log.info(f"\n{C.BOLD}{C.CYAN}➜ Uruchamianie handlu...{C.RESET}\n")
        await engine.run_forever()
        
    except KeyboardInterrupt:
        log.info(f"\n{C.RED}⛔ Paper Trader zatrzymany{C.RESET}")
    except Exception as e:
        log.error(f"{C.RED}Błąd: {e}{C.RESET}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
