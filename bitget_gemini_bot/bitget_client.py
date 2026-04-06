import ccxt
import pandas as pd
from config import BITGET_API_KEY, BITGET_SECRET_KEY, BITGET_PASSPHRASE

class BitgetClient:
    def __init__(self):
        self.exchange = ccxt.bitget({
            'apiKey': BITGET_API_KEY,
            'secret': BITGET_SECRET_KEY,
            'password': BITGET_PASSPHRASE, # Zazwyczaj potrzebne w Bitget API
            'enableRateLimit': True,
        })

    def get_historical_data(self, symbol, timeframe='1h', limit=100):
        """
        Pobiera historyczne dane świecowe dla danego symbolu.
        """
        try:
            ohlcv = self.exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
            df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            return df
        except Exception as e:
            print(f"Błąd podczas pobierania danych z Bitget dla {symbol}: {e}")
            return None

    def get_ticker_data(self, symbol):
        """
        Pobiera bieżące dane (cena, wolumen z 24h) dla danego symbolu.
        """
        try:
            ticker = self.exchange.fetch_ticker(symbol)
            return ticker
        except Exception as e:
            print(f"Błąd podczas pobierania tickera dla {symbol}: {e}")
            return None

    def get_top_gainers_losers(self):
        """
        Zwraca symulowaną listę najciekawszych monet na podstawie prostego skanu.
        W pełnej wersji można pobrać wszystkie tickery i posortować.
        """
        try:
            tickers = self.exchange.fetch_tickers()
            sorted_tickers = sorted(
                [(symbol, data['percentage']) for symbol, data in tickers.items() if 'USDT' in symbol and data['percentage'] is not None],
                key=lambda x: x[1],
                reverse=True
            )
            return {'gainers': sorted_tickers[:5], 'losers': sorted_tickers[-5:]}
        except Exception as e:
            print(f"Błąd podczas pobierania zmian 24h: {e}")
            return None

if __name__ == "__main__":
    # Testowy kod, zadziała tylko z wprowadzonymi kluczami (tu bez kluczy tylko test struktury)
    print("Inicjalizacja modułu Bitget...")
