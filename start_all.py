#!/usr/bin/env python3
"""
NEXUS PRIME — Master Start Script
Uruchamia zarówno Dashboard (port 5000) jak i Live Paper Trader
"""

import sys
import subprocess
import time
import os

def main():
    print("""
╔════════════════════════════════════════════════════════════════════════════╗
║                                                                            ║
║  NEXUS PRIME MASTER START                                                 ║
║  Uruchamiam: Dashboard + Live Paper Trader                                ║
║                                                                            ║
╚════════════════════════════════════════════════════════════════════════════╝
    """)

    # Uruchom Dashboard (port 5000)
    print("\n[1/2] Uruchamianie Dashboard na porcie 5000...")
    print("      URL: http://localhost:5000\n")
    
    # Dashboard w tle
    dashboard_proc = subprocess.Popen(
        [sys.executable, "run.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    time.sleep(2)

    print("[2/2] Uruchamianie Live Paper Trader...\n")
    print("="*75 + "\n")
    
    # Paper trader w przedniej
    try:
        subprocess.run([sys.executable, "live_paper_trader.py"])
    except KeyboardInterrupt:
        print("\n\n⛔ Master Start zatrzymany")
    finally:
        dashboard_proc.terminate()
        dashboard_proc.wait()


if __name__ == "__main__":
    main()
