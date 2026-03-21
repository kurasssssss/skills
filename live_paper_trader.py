#!/usr/bin/env python3
"""
╔════════════════════════════════════════════════════════════════════════════╗
║                                                                            ║
║  LIVE PAPER TRADER — NEXUS PRIME  v2.1                                    ║
║  Natychmiastowy paper mode handel na live danych ze wszystkich giełd      ║
║                                                                            ║
║  • BEZ kluczy API (publiczne dane z 8 giełd)                             ║
║  • Pierwsze sygnały po ~60-90 sekundach od startu                        ║
║  • Auto-discovery najlepszych par                                         ║
║  • 7-warstwowy engine sygnałów (TREND, MOMENTUM, VOLUME, STRUCTURE…)     ║
║                                                                            ║
╚════════════════════════════════════════════════════════════════════════════╝

Użycie:
    python live_paper_trader.py              # DRY RUN (domyślnie)
    python live_paper_trader.py --fast       # skan co 60s
    python live_paper_trader.py --conf 0.78  # więcej sygnałów
"""

import sys
import signal
import asyncio

sys.path.insert(0, '.')

from autonomous_trading_engine import ATE, Cfg

# ── ANSI kolory ───────────────────────────────────────────────────────────────
R  = "\033[0m"
C  = "\033[96m"
G  = "\033[92m"
Y  = "\033[93m"
RE = "\033[91m"
B  = "\033[1m"
D  = "\033[2m"


async def main():
    """Uruchom ATE v2.1 w paper mode — natychmiast, bez kluczy API."""

    print(f"""
{C}{B}╔════════════════════════════════════════════════════════════════════════════╗
║                                                                            ║
║  🚀  LIVE PAPER TRADER — NEXUS PRIME  v2.1                                ║
║      Paper Mode | Live Data | 8 Giełd | Bez API Keys                      ║
║                                                                            ║
╚════════════════════════════════════════════════════════════════════════════╝{R}
""")

    # ── Konfiguracja ─────────────────────────────────────────────────────────
    cfg = Cfg(
        dry_run         = True,       # Paper mode — zero ryzyka
        virtual_capital = 10_000.0,   # Wirtualny kapitał $10k
        auto_discover   = True,       # Automatyczne znajdowanie par
        max_symbols     = 35,         # Max monitorowanych symboli
        confidence      = 0.82,       # Próg pewności sygnału
        conf_max        = 0.97,
        min_layers      = 4,          # Min 4/7 warstw musi się zgadzać
        leverage        = 10,         # Dźwignia 10x
        cap_min         = 0.05,       # Min 5% kapitału per pozycja
        cap_max         = 0.20,       # Max 20% kapitału per pozycja
        max_pos         = 8,          # Max 8 jednoczesnych pozycji
        max_per_ex      = 2,          # Max 2 pozycje per giełda
        sl_atr          = 1.8,        # Stop-loss: 1.8x ATR
        tp_rr           = 2.8,        # Take-profit: RR 2.8x SL
        signal_iv       = 180.0,      # Skan sygnałów co 3 minuty
        ohlcv_iv        = 240.0,      # Odświeżanie OHLCV co 4 minuty
        tick_iv         = 12.0,       # Ticki co 12 sekund
        monitor_iv      = 20.0,       # Monitor pozycji co 20 sekund
        console_iv      = 25.0,       # Konsola co 25 sekund
        # Wszystkie 8 publicznych giełd
        enabled_ex      = [
            "binanceusdm",
            "bybit",
            "okx",
            "gate",
            "mexc",
            "bitget",
            "phemex",
            "bitmex",
        ],
    )

    print(f"  {C}Konfiguracja ATE v2.1:{R}")
    print(f"    Mode:         {Y}{B}DRY RUN (Paper Trading){R}")
    print(f"    Kapitał:      {B}${cfg.virtual_capital:,.0f} wirtualnych{R}")
    print(f"    Auto-Disc:    {G}ENABLED{R}  (max {cfg.max_symbols} par)")
    print(f"    Confidence:   {B}≥{cfg.confidence}{R}  min {cfg.min_layers}/7 warstw")
    print(f"    Pozycje:      {B}max {cfg.max_pos}{R}  lev x{cfg.leverage}")
    print(f"    Giełdy:       {B}{len(cfg.enabled_ex)} publicznych (bez API keys){R}")
    print(f"    Pierwsze syg: {G}~60-90s po starcie{R}")
    print()

    # ── Uruchomienie silnika ──────────────────────────────────────────────────
    engine = ATE(cfg)

    # Graceful shutdown na SIGINT/SIGTERM
    loop = asyncio.get_running_loop()
    def _shutdown(sig_num, _frame):
        print(f"\n{Y}⛔ Sygnał {sig_num} — zatrzymuję system...{R}")
        loop.create_task(engine.stop())
    signal.signal(signal.SIGINT,  _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    print(f"  {G}➜ Inicjalizacja i połączenie z giełdami...{R}\n")
    ok = await engine.start()
    if not ok:
        print(f"\n{RE}❌ Nie udało się uruchomić silnika — sprawdź połączenie z internetem{R}")
        sys.exit(1)

    print(f"\n  {G}{B}✅ System uruchomiony — monitoruję rynek...{R}")
    print(f"  {D}Ctrl+C aby zatrzymać{R}\n")

    # Pętla główna — działa do SIGINT/SIGTERM
    await engine.run_forever()

    print(f"\n{C}System NEXUS PRIME zatrzymany.{R}")


if __name__ == "__main__":
    asyncio.run(main())
