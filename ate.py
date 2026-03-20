#!/usr/bin/env python3
"""
NEXUS PRIME — Autonomous Trading Engine Launcher
Uruchamia ATE z parametrami z CLI lub domyślnie w DRY RUN
"""
import sys
import asyncio
from autonomous_trading_engine import main

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n⛔ System zatrzymany przez użytkownika")
        sys.exit(0)
