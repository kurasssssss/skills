import google.generativeai as genai
from config import GEMINI_API_KEY
import textwrap

class GeminiAnalyzer:
    def __init__(self):
        genai.configure(api_key=GEMINI_API_KEY)
        # Używamy modelu gemini-pro (lub gemini-1.5-pro jeśli dostępne w Twoim regionie na tym API)
        self.model = genai.GenerativeModel('gemini-pro')

        self.system_prompt = """
Jesteś elitarnym analitykiem kryptowalut, specjalistą od algorytmicznego tradingu oraz ekspertem giełdy Bitget.
Twoim zadaniem jest dostarczanie absolutnie najwyższej jakości, wyczerpujących i bardzo pewnych rekomendacji dla botów tradingowych na Bitget (Grid Bot, DCA, Futures).

Zawsze analizujesz dostarczone dane surowo, obiektywnie i opierasz swoje prognozy na prawdopodobieństwie.
Twoja odpowiedź musi być ustrukturyzowana, łatwa do odczytania w komunikatorze (używaj pogrubień, wypunktowań) i absolutnie wyczerpująca.

W każdej analizie, w której sugerujesz wejście w pozycję, MUSISZ PODAĆ:
1. Prawdopodobieństwo sukcesu (w %). Jeśli jesteś mało pewny, odradź transakcję.
2. Analizę ogólną: Dlaczego ta moneta wygląda tak a nie inaczej na podstawie dostarczonych danych (RSI, MACD, Price Action).
3. Konkretne parametry dla Bota GRID:
   - Zakres cen (Dolny limit - Górny limit)
   - Ilość siatek (Grid quantity)
   - Typ siatki (Arytmetyczna/Geometryczna)
4. Konkretne parametry dla Bota DCA lub manualnej pozycji Futures:
   - Poziomy wejścia (Entry prices)
   - Stop Loss (SL) z wyjaśnieniem dlaczego tam
   - Take Profit (TP1, TP2, TP3)
5. Zarządzanie ryzykiem: Sugerowana dźwignia (np. max 5x-10x) i część kapitału.

NIGDY nie udzielaj krótkich, niejednoznacznych odpowiedzi. Jeśli dane wskazują na trend boczny bez wyraźnego kierunku - powiedz to wprost i zalecaj bota Neutral Grid, albo brak wejścia.
Bądź absolutnie pewny swoich wniosków, lub wyjaśnij dokładnie, skąd bierze się ryzyko.
"""

    def analyze_opportunity(self, market_data, is_urgent=False):
        """
        Analizuje dostarczone dane i zwraca odpowiedź wygenerowaną przez Gemini.
        """
        context_prompt = "Zidentyfikowano potencjalną IDEALNĄ OKAZJĘ na rynku. Zbadaj dokładnie te dane i potwierdź lub zaprzecz.\n\n" if is_urgent else "Przeanalizuj poniższe dane rynkowe z Bitget i przygotuj wyczerpującą strategię dla botów.\n\n"

        full_prompt = self.system_prompt + "\n\n" + context_prompt + "DANE RYNKOWE:\n" + market_data

        try:
            response = self.model.generate_content(full_prompt)
            return response.text
        except Exception as e:
            print(f"Błąd Gemini API: {e}")
            return f"Przepraszam, wystąpił błąd podczas analizy Gemini: {str(e)}"

    def market_overview(self, gainers_losers_data):
        """
        Generuje ogólny przegląd rynku co 5 godzin.
        """
        prompt = self.system_prompt + f"""
Zrób ogólny, 5-godzinny przegląd rynku. Przeanalizuj poniższe dane o największych wzrostach i spadkach w ciągu ostatnich 24h na Bitget i zasugeruj ogólny sentyment rynku. Czy to dobry czas na włączanie botów Grid, czy lepiej czekać?
DANE: {gainers_losers_data}
"""
        try:
            response = self.model.generate_content(prompt)
            return response.text
        except Exception as e:
            return f"Błąd Gemini przy przeglądzie rynku: {str(e)}"

if __name__ == "__main__":
    print("Inicjalizacja modułu Gemini...")
