#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════════════╗
║  NEXUS PRIME — START ALL  v2.0                                           ║
║  Główny punkt wejścia całego systemu na Replit                           ║
║                                                                          ║
║  Tryby:                                                                  ║
║    dry       — DRY RUN, pełny system bez prawdziwych transakcji          ║
║    launcher  — Nexus Launcher (wszystkie pary, wszystkie giełdy)         ║
║    swing     — Swing Engine (dźwignia x10, średnioterminowy)             ║
║    brain     — Nexus Prime Brain (paper mode)                            ║
║    swarm     — Nexus Swarm (1000 botów scalp)                            ║
║    telegram  — Omega Telegram Bridge                                     ║
║    serve     — Web Dashboard + API                                       ║
║    full      — WSZYSTKO jednocześnie (wymaga dużo RAM)                   ║
╚══════════════════════════════════════════════════════════════════════════╝
"""

import argparse
import asyncio
import os
import subprocess
import sys
import time
from pathlib import Path

# ── Kolory ────────────────────────────────────────────────────────────────
C = "\033[96m"; G = "\033[92m"; Y = "\033[93m"
R = "\033[91m"; B = "\033[1m";  W = "\033[97m"
D = "\033[2m";  RS= "\033[0m";  GD= "\033[33m"

def banner():
    print(f"""
{C}{B}╔══════════════════════════════════════════════════════════════════╗
║                                                                  ║
║  {GD}███╗   ██╗███████╗██╗  ██╗██╗   ██╗███████╗{C}                   ║
║  {GD}████╗  ██║██╔════╝╚██╗██╔╝██║   ██║██╔════╝{C}                   ║
║  {GD}██╔██╗ ██║█████╗   ╚███╔╝ ██║   ██║███████╗{C}                   ║
║  {GD}██║╚██╗██║██╔══╝   ██╔██╗ ██║   ██║╚════██║{C}                   ║
║  {GD}██║ ╚████║███████╗██╔╝ ██╗╚██████╔╝███████║{C}                   ║
║  {GD}╚═╝  ╚═══╝╚══════╝╚═╝  ╚═╝ ╚═════╝ ╚══════╝{C}                   ║
║                                                                  ║
║        {W}P R I M E   —   S T A R T   A L L   v2.0{C}             ║
╚══════════════════════════════════════════════════════════════════╝{RS}
""")

def check_env():
    """Sprawdza klucze API i środowisko."""
    print(f"{C}── Sprawdzam środowisko...{RS}")

    # Python version
    major, minor = sys.version_info[:2]
    if (major, minor) < (3, 9):
        print(f"  {R}✗{RS} Python {major}.{minor} — wymagany 3.9+")
        sys.exit(1)
    print(f"  {G}✓{RS} Python {major}.{minor}")

    # Katalogi
    for d in ["logs", "rl_models", "launcher_state", "brain_state",
              "god_state", "training_logs", "ate_state"]:
        Path(d).mkdir(parents=True, exist_ok=True)
    print(f"  {G}✓{RS} Katalogi stworzone")

    # Klucze API
    keys_found = []
    keys_missing = []
    api_pairs = [
        ("BINANCE_KEY",  "BINANCE_SECRET",  "Binance"),
        ("BYBIT_KEY",    "BYBIT_SECRET",    "Bybit"),
        ("OKX_KEY",      "OKX_SECRET",      "OKX"),
        ("GATE_KEY",     "GATE_SECRET",     "Gate.io"),
        ("MEXC_KEY",     "MEXC_SECRET",     "MEXC"),
        ("BITGET_KEY",   "BITGET_SECRET",   "Bitget"),
        ("KRAKEN_KEY",   "KRAKEN_SECRET",   "Kraken"),
        ("TELEGRAM_BOT_TOKEN", None,        "Telegram"),
        ("ANTHROPIC_API_KEY",  None,        "Claude API"),
    ]
    for key1, key2, label in api_pairs:
        v1 = os.getenv(key1, "")
        v2 = os.getenv(key2, "") if key2 else "ok"
        if v1 and v2:
            keys_found.append(label)
        else:
            keys_missing.append(label)

    if keys_found:
        print(f"  {G}✓{RS} Klucze API: {', '.join(keys_found)}")
    if keys_missing:
        print(f"  {Y}○{RS} Brak kluczy: {D}{', '.join(keys_missing)}{RS} "
              f"{D}(ustaw w Secrets → 🔒){RS}")

    # ccxt
    try:
        import ccxt
        print(f"  {G}✓{RS} ccxt {ccxt.__version__}")
    except ImportError:
        print(f"  {R}✗{RS} ccxt nie zainstalowane — uruchom: Install Dependencies")
        return False

    # numpy
    try:
        import numpy as np
        print(f"  {G}✓{RS} numpy {np.__version__}")
    except ImportError:
        print(f"  {R}✗{RS} numpy nie zainstalowane")
        return False

    print(f"  {G}✓{RS} Środowisko OK\n")
    return True

def quick_install():
    """Szybka instalacja brakujących kluczowych paczek."""
    essential = ["ccxt", "numpy", "aiohttp", "python-dotenv"]
    for pkg in essential:
        try:
            __import__(pkg.replace("-","_"))
        except ImportError:
            print(f"  {Y}Instaluję {pkg}...{RS}")
            subprocess.run(
                [sys.executable, "-m", "pip", "install", pkg, "-q"],
                check=False
            )

def run_module(script: str, args: list = None, env: dict = None) -> subprocess.Popen:
    """Uruchamia moduł jako subprocess."""
    cmd = [sys.executable, script] + (args or [])
    merged_env = {**os.environ, **(env or {})}
    return subprocess.Popen(
        cmd,
        env=merged_env,
        stdout=sys.stdout,
        stderr=sys.stderr,
    )

def print_mode_info(mode: str):
    modes = {
        "dry": {
            "icon": "◎",
            "color": Y,
            "title": "DRY RUN — Pełny system, symulowane transakcje",
            "desc": "Nexus Launcher + Self-Healing + Telegram (jeśli klucz)",
            "risk": "ZERO — żadne prawdziwe transakcje nie są wykonywane",
        },
        "launcher": {
            "icon": "🌐",
            "color": C,
            "title": "NEXUS LAUNCHER — Wszystkie pary, wszystkie giełdy",
            "desc": "Obserwuje 100+ par na 15 giełdach, DRY RUN domyślnie",
            "risk": "DRY RUN jeśli brak flag --live",
        },
        "swing": {
            "icon": "📈",
            "color": G,
            "title": "SWING ENGINE — Handel średnioterminowy",
            "desc": "Dźwignia x10, confidence ≥0.87, 7-warstwowe sygnały",
            "risk": "DRY RUN jeśli brak kluczy API",
        },
        "brain": {
            "icon": "🧠",
            "color": "\033[95m",
            "title": "NEXUS PRIME BRAIN — Paper trading",
            "desc": "11 warstw AI, 15 RL souls, paper mode",
            "risk": "PAPER — tylko symulacja",
        },
        "swarm": {
            "icon": "🐝",
            "color": GD,
            "title": "NEXUS SWARM — 1000 botów scalp",
            "desc": "Skalping, cel 0.1% per transakcja",
            "risk": "DRY RUN domyślnie",
        },
        "telegram": {
            "icon": "📱",
            "color": C,
            "title": "OMEGA TELEGRAM BRIDGE",
            "desc": "Kontrola systemu przez Telegram (wymaga TELEGRAM_BOT_TOKEN)",
            "risk": "Tylko interfejs — nie handluje bezpośrednio",
        },
        "serve": {
            "icon": "🌐",
            "color": C,
            "title": "WEB DASHBOARD",
            "desc": "REST API + live monitoring na porcie 8000",
            "risk": "Tylko monitoring",
        },
        "full": {
            "icon": "⚡",
            "color": R,
            "title": "FULL SYSTEM — Wszystko jednocześnie",
            "desc": "Launcher + Brain + Swing + Swarm + Telegram + Serve",
            "risk": "DRY RUN — ale wymaga dużo RAM (1GB+)",
        },
    }
    info = modes.get(mode, modes["dry"])
    col = info["color"]
    print(f"""
{col}{B}{'─'*60}
  {info['icon']}  {info['title']}
{'─'*60}{RS}
  {D}Co robi:{RS}  {info['desc']}
  {D}Ryzyko:{RS}   {G if 'ZERO' in info['risk'] or 'PAPER' in info['risk'] else Y}{info['risk']}{RS}
""")

async def run_dry_mode():
    """
    DRY RUN — uruchamia cały system bez prawdziwych transakcji.
    Kolejność: Self-Healing → Data Feed → Nexus Launcher → Telegram (opcja)
    """
    print(f"{C}① Uruchamiam Self-Healing Engine...{RS}")
    procs = []

    # 1. Self-Healing (w tle)
    if Path("self_healing_engine.py").exists():
        p = run_module("self_healing_engine.py")
        procs.append(("Self-Healing", p))
        await asyncio.sleep(3)

    # 2. Web server (w tle)
    if Path("serve.py").exists():
        p = run_module("serve.py")
        procs.append(("WebServer", p))
        await asyncio.sleep(2)

    # 3. Telegram (jeśli jest klucz)
    if os.getenv("TELEGRAM_BOT_TOKEN") and Path("omega_telegram_bridge.py").exists():
        print(f"{C}② Uruchamiam Telegram Bridge...{RS}")
        p = run_module("omega_telegram_bridge.py")
        procs.append(("Telegram", p))
        await asyncio.sleep(2)

    # 4. Główny launcher (foreground)
    print(f"{C}③ Uruchamiam Nexus Launcher (DRY RUN)...{RS}")
    if Path("nexus_launcher.py").exists():
        launcher = run_module("nexus_launcher.py", [
            "--top", "50",
            "--min-volume", "500000",
            "--confidence", "0.87",
        ])
        procs.append(("Launcher", launcher))

        # Czekaj na zakończenie launchera
        try:
            launcher.wait()
        except KeyboardInterrupt:
            print(f"\n{Y}Zatrzymuję wszystkie procesy...{RS}")

    # Zatrzymaj wszystkie procesy
    for name, p in procs:
        if p.poll() is None:
            print(f"  {D}Zatrzymuję {name}...{RS}")
            p.terminate()
            try: p.wait(timeout=5)
            except: p.kill()

def main():
    banner()

    parser = argparse.ArgumentParser(
        description="NEXUS PRIME — Start All",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
TRYBY:
  dry        DRY RUN — pełny system, symulowane transakcje [DOMYŚLNY]
  launcher   Nexus Launcher — wszystkie pary, wszystkie giełdy
  swing      Swing Engine — handel średnioterminowy x10
  brain      Nexus Prime Brain — paper trading
  swarm      Nexus Swarm — 1000 botów scalp
  telegram   Omega Telegram Bridge — kontrola przez Telegram
  serve      Web Dashboard + REST API
  full       WSZYSTKO jednocześnie

PRZYKŁADY:
  python start_all.py                     # DRY RUN (domyślny)
  python start_all.py --mode launcher     # tylko launcher
  python start_all.py --mode full         # cały system
  python start_all.py --mode swing        # tylko swing engine
        """
    )
    parser.add_argument(
        "--mode", default="dry",
        choices=["dry","launcher","swing","brain","swarm",
                 "telegram","serve","full","check"],
        help="Tryb uruchomienia (domyślnie: dry)"
    )
    parser.add_argument(
        "--skip-check", action="store_true",
        help="Pomiń sprawdzanie środowiska"
    )
    parser.add_argument(
        "--quick-install", action="store_true",
        help="Zainstaluj brakujące podstawowe paczki"
    )
    args = parser.parse_args()

    print_mode_info(args.mode)

    # Quick install jeśli potrzeba
    if args.quick_install:
        print(f"{C}📦 Quick install essentials...{RS}")
        quick_install()

    # Sprawdź środowisko
    if not args.skip_check and args.mode != "check":
        ok = check_env()
        if not ok:
            print(f"\n{Y}Uruchom najpierw: python install_deps.py --fast{RS}")
            sys.exit(1)
    elif args.mode == "check":
        check_env()
        return

    # ── Uruchom odpowiedni tryb ────────────────────────────────────────────
    try:
        if args.mode == "dry":
            asyncio.run(run_dry_mode())

        elif args.mode == "launcher":
            print(f"{C}🌐 Uruchamiam Nexus Launcher...{RS}")
            p = run_module("nexus_launcher.py", [
                "--top", "100", "--min-volume", "500000"
            ])
            p.wait()

        elif args.mode == "swing":
            print(f"{C}📈 Uruchamiam Swing Engine...{RS}")
            p = run_module("nexus_swing_engine.py")
            p.wait()

        elif args.mode == "brain":
            print(f"{C}🧠 Uruchamiam Nexus Prime Brain (paper)...{RS}")
            p = run_module("nexus_prime_brain.py", [
                "--mode", "paper", "--with-data-engine"
            ])
            p.wait()

        elif args.mode == "swarm":
            print(f"{C}🐝 Uruchamiam Nexus Swarm...{RS}")
            p = run_module("nexus_swarm.py")
            p.wait()

        elif args.mode == "telegram":
            tok = os.getenv("TELEGRAM_BOT_TOKEN","")
            if not tok:
                print(f"{R}✗ Brak TELEGRAM_BOT_TOKEN w Secrets!{RS}")
                print(f"{D}Idź do: Tools → Secrets → dodaj TELEGRAM_BOT_TOKEN{RS}")
                sys.exit(1)
            print(f"{C}📱 Uruchamiam Omega Telegram Bridge...{RS}")
            p = run_module("omega_telegram_bridge.py")
            p.wait()

        elif args.mode == "serve":
            print(f"{C}🌐 Uruchamiam Web Dashboard na porcie 8000...{RS}")
            p = run_module("serve.py")
            p.wait()

        elif args.mode == "full":
            print(f"{R}{B}⚡ FULL MODE — uruchamiam wszystkie komponenty{RS}")
            print(f"{Y}Wymagany RAM: minimum 1GB{RS}\n")
            procs = []

            startup_order = [
                ("self_healing_engine.py", [], "Self-Healing", 3),
                ("serve.py",               [], "Web Server",   2),
                ("nexus_swing_engine.py",  [], "Swing Engine", 2),
                ("nexus_swarm.py",         [], "Swarm",        2),
                ("nexus_prime_brain.py",   ["--mode","paper"], "Brain", 3),
                ("nexus_launcher.py",      ["--top","50"], "Launcher", 0),
            ]
            if os.getenv("TELEGRAM_BOT_TOKEN"):
                startup_order.insert(2, (
                    "omega_telegram_bridge.py", [], "Telegram", 2
                ))

            last_proc = None
            for script, script_args, name, delay in startup_order:
                if Path(script).exists():
                    print(f"  {G}▶{RS} {name}")
                    p = run_module(script, script_args)
                    procs.append((name, p))
                    if delay > 0:
                        time.sleep(delay)
                    last_proc = p

            print(f"\n{G}✅ Wszystkie komponenty uruchomione{RS}")
            print(f"{D}Ctrl+C aby zatrzymać{RS}\n")

            try:
                if last_proc:
                    last_proc.wait()
            except KeyboardInterrupt:
                pass
            finally:
                print(f"\n{Y}Zatrzymuję wszystkie procesy...{RS}")
                for name, p in procs:
                    if p.poll() is None:
                        p.terminate()
                        try: p.wait(timeout=5)
                        except: p.kill()
                        print(f"  {D}✓ {name} zatrzymany{RS}")

    except KeyboardInterrupt:
        print(f"\n{Y}System zatrzymany przez użytkownika{RS}")
    except FileNotFoundError as e:
        print(f"{R}✗ Nie znaleziono pliku: {e}{RS}")
        print(f"{D}Sprawdź czy jesteś w katalogu projektu{RS}")
        sys.exit(1)
    except Exception as e:
        print(f"{R}✗ Błąd: {e}{RS}")
        sys.exit(1)

if __name__ == "__main__":
    main()
