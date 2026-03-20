"""
QUANTUM TRADER — Central Configuration
======================================
Wszystkie klucze API pobierane z environment variables.
"""

import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional


# ─── EXCHANGE CREDENTIALS ─────────────────────────────────────────────────────
# Pobierane z secrets/env — nie hardkoduj kluczy!

EXCHANGE_CREDENTIALS: Dict[str, Dict] = {
    "binance": {
        "api_key":    os.getenv("BINANCE_API_KEY", ""),
        "api_secret": os.getenv("BINANCE_API_SECRET", ""),
    },
    "bybit": {
        "api_key":    os.getenv("BYBIT_API_KEY", ""),
        "api_secret": os.getenv("BYBIT_API_SECRET", ""),
    },
    "okx": {
        "api_key":    os.getenv("OKX_API_KEY", ""),
        "api_secret": os.getenv("OKX_API_SECRET", ""),
        "password":   os.getenv("OKX_PASSPHRASE", ""),
    },
    "kucoin": {
        "api_key":    os.getenv("KUCOIN_API_KEY", ""),
        "api_secret": os.getenv("KUCOIN_API_SECRET", ""),
        "password":   os.getenv("KUCOIN_PASSPHRASE", ""),
    },
    "kraken": {
        "api_key":    os.getenv("KRAKEN_API_KEY", ""),
        "api_secret": os.getenv("KRAKEN_API_SECRET", ""),
    },
    "gate": {
        "api_key":    os.getenv("GATE_API_KEY", ""),
        "api_secret": os.getenv("GATE_API_SECRET", ""),
    },
}

# ─── TRADING PAIRS ────────────────────────────────────────────────────────────

TRADING_PAIRS: List[str] = [
    "BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT", "XRP/USDT",
    "ADA/USDT", "AVAX/USDT", "DOT/USDT", "LINK/USDT", "MATIC/USDT",
    "NEAR/USDT", "ARB/USDT", "OP/USDT", "DOGE/USDT", "ATOM/USDT",
    "UNI/USDT", "LTC/USDT", "BCH/USDT", "APT/USDT", "SUI/USDT",
]

# ─── TELEGRAM ─────────────────────────────────────────────────────────────────

TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID:   str = os.getenv("TELEGRAM_CHAT_ID", "")


# ─── CAPITAL CONFIG ───────────────────────────────────────────────────────────

@dataclass
class CapitalConfig:
    total_usd:               float = float(os.getenv("CAPITAL_USD", "1000"))
    max_concurrent_positions: int  = int(os.getenv("MAX_POSITIONS", "5"))
    max_position_size_pct:   float = float(os.getenv("MAX_POS_PCT", "0.10"))
    min_trade_usd:           float = float(os.getenv("MIN_TRADE_USD", "10"))
    max_trade_usd:           float = float(os.getenv("MAX_TRADE_USD", "200"))
    reserve_pct:             float = 0.20   # 20% zawsze w rezerwie


@dataclass
class ProfitConfig:
    target_profit_pct:       float = float(os.getenv("TARGET_PROFIT_PCT", "0.012"))
    stop_loss_pct:           float = float(os.getenv("STOP_LOSS_PCT", "0.006"))
    trailing_trigger_pct:    float = float(os.getenv("TRAILING_TRIGGER_PCT", "0.008"))
    max_daily_loss_pct:      float = 0.05   # max 5% straty dziennie
    max_drawdown_pct:        float = 0.15   # circuit breaker przy 15%


@dataclass
class MLConfig:
    min_signal_confidence:   float = float(os.getenv("MIN_CONFIDENCE", "0.65"))
    pattern_lookback:        int   = 100
    ensemble_weights_update: int   = 3600   # co godzinę
    regime_window:           int   = 50
    use_gpu:                 bool  = False


# ─── INSTANCES ────────────────────────────────────────────────────────────────

capital = CapitalConfig()
profit  = ProfitConfig()
ml      = MLConfig()

# ─── DASHBOARD ────────────────────────────────────────────────────────────────

DASHBOARD_PORT: int = int(os.getenv("PORT", "5000"))
DASHBOARD_HOST: str = "0.0.0.0"
