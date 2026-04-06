import pandas as pd
import ta
from bitget_client import BitgetClient

class MarketScanner:
    def __init__(self):
        self.bitget = BitgetClient()

    def add_indicators(self, df):
        """Dodaje podstawowe wskaźniki techniczne do ramki danych."""
        if df is None or df.empty:
            return df

        # RSI
        df['rsi'] = ta.momentum.RSIIndicator(close=df['close'], window=14).rsi()

        # MACD
        macd = ta.trend.MACD(close=df['close'])
        df['macd'] = macd.macd()
        df['macd_signal'] = macd.macd_signal()
        df['macd_diff'] = macd.macd_diff()

        # Wstęgi Bollingera
        bollinger = ta.volatility.BollingerBands(close=df['close'], window=20, window_dev=2)
        df['bb_high'] = bollinger.bollinger_hband()
        df['bb_low'] = bollinger.bollinger_lband()

        return df

    def scan_for_opportunities(self, symbols, timeframe='1h'):
        """
        Skanuje listę symboli w poszukiwaniu "okazji" na podstawie RSI i Wstęg Bollingera.
        Zwraca listę symboli, które potencjalnie są interesujące dla Gemini.
        """
        opportunities = []
        for symbol in symbols:
            df = self.bitget.get_historical_data(symbol, timeframe=timeframe, limit=50)
            if df is not None and not df.empty:
                df = self.add_indicators(df)
                latest = df.iloc[-1]

                # Prosta logika szukania okazji: Wyprzedanie lub Wykupienie
                if pd.notna(latest['rsi']):
                    if latest['rsi'] < 30 and latest['close'] <= latest['bb_low']:
                        opportunities.append({'symbol': symbol, 'type': 'Oversold (Long potential)', 'rsi': latest['rsi'], 'price': latest['close']})
                    elif latest['rsi'] > 70 and latest['close'] >= latest['bb_high']:
                        opportunities.append({'symbol': symbol, 'type': 'Overbought (Short potential)', 'rsi': latest['rsi'], 'price': latest['close']})

        return opportunities

    def prepare_data_for_gemini(self, symbol, timeframe='1h'):
        """
        Pobiera i formatuje dane do wysłania do Gemini.
        """
        df = self.bitget.get_historical_data(symbol, timeframe=timeframe, limit=100)
        if df is None or df.empty:
            return "Brak danych dla tego symbolu."

        df = self.add_indicators(df)

        # Formatuje ostatnie N świec jako tekst
        recent_data = df.tail(10).to_string(index=False)
        ticker = self.bitget.get_ticker_data(symbol)

        context = f"Symbol: {symbol}\n"
        if ticker:
            context += f"Obecna cena: {ticker.get('last')}\n"
            context += f"Zmiana 24h: {ticker.get('percentage')}%\n"
            context += f"Wolumen 24h: {ticker.get('quoteVolume')}\n\n"

        context += f"Ostatnie dane historyczne ({timeframe}) ze wskaźnikami:\n{recent_data}\n"
        return context

if __name__ == "__main__":
    print("Inicjalizacja modułu Skanera...")
