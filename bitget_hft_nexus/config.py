import os
import json
from dotenv import load_dotenv

load_dotenv()

BITGET_API_KEY = os.getenv("BITGET_API_KEY")
BITGET_SECRET_KEY = os.getenv("BITGET_SECRET_KEY")
BITGET_PASSPHRASE = os.getenv("BITGET_PASSPHRASE")

JULES_API_KEY = os.getenv("JULES_API_KEY")

# Ticker/Symbol ID mapowania dla Bitget (Websocket vs CCXT Unified)
# W CCXT Bitget Futures wymagaja dopisku :USDT, np BTC/USDT:USDT
WS_SYMBOLS = [
    "BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT",
    "AVAXUSDT", "DOGEUSDT", "DOTUSDT", "LINKUSDT", "MATICUSDT",
    "SHIBUSDT", "LTCUSDT", "ATOMUSDT", "UNIUSDT", "NEARUSDT",
    "APTUSDT", "OPUSDT", "ARBUSDT", "FILUSDT", "INJUSDT"
]

def get_ccxt_symbol(ws_symbol):
    """Zmienia np. BTCUSDT (WebSocket) na BTC/USDT:USDT (CCXT Futures)"""
    base = ws_symbol[:-4] # Zabiera USDT z konca
    quote = ws_symbol[-4:] # Zostawia USDT
    return f"{base}/{quote}:{quote}"

def load_params():
    try:
        with open('params.json', 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return {
            "imbalance_threshold": 2.0,
            "volume_spike_multiplier": 3.0,
            "take_profit_pct": 0.007,
            "stop_loss_pct": 0.003,
            "leverage": 50,
            "trade_amount_usdt": 10.0
        }

def save_params(params):
    with open('params.json', 'w') as f:
        json.dump(params, f, indent=4)
