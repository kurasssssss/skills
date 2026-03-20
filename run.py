"""
NEXUS PRIME / QUANTUM TRADER — Entry Point
==========================================
Uruchamia Dashboard na porcie 5000 i opcjonalnie trading engine.
"""

import os
import sys
import logging

# Dodaj root do path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("logs/system.log", encoding="utf-8"),
    ]
)
logger = logging.getLogger("nexus.run")

PORT = int(os.getenv("PORT", "5000"))


def start_dashboard():
    """Uruchom dashboard serwer HTTP."""
    import http.server
    from dashboard.server import create_dashboard_server

    handler = create_dashboard_server()
    server  = http.server.HTTPServer(("0.0.0.0", PORT), handler)
    logger.info(f"🌐 NEXUS PRIME Dashboard → http://0.0.0.0:{PORT}")
    server.serve_forever()


if __name__ == "__main__":
    logger.info("=" * 60)
    logger.info("  NEXUS PRIME / QUANTUM TRADER  — System Start")
    logger.info("=" * 60)
    start_dashboard()
