# Bitget HFT Nexus (Gemini Evolution) - Wersja z Flotą Dedykowaną

System High-Frequency Trading (HFT) "Sniper Bot" przeznaczony do handlu na Bitget Futures. Posiada architekturę hybrydową i bezkolizyjną:
- Asynchroniczny silnik rynkowy chwytający ruchy w mikrosekundach.
- **Rój Zbieraczy**: 20 dedykowanych zadań nasłuchujących WebSockets, każde przypisane na stałe do jednej z 20 topowych par kryptowalut. Zero opóźnień sieciowych.
- **Rój Wykonawców (Sniperów)**: 20 niezależnych instancji API CCXT. Każda przypisana do swojego celu. Składają zlecenia ułamki sekund po sygnale, od razu konfigurując TP (Take Profit) i SL (Stop Loss) na x50.
- **Jules AI (Moduł Mutacji)**: Inteligentny moduł Google Gemini, który w tle zlicza skuteczność i zyski, po czym uczy algorytm, edytując parametry na lepsze w pętli zamkniętej.

## Wymagania:
- Klucze API Bitget (z sekcji Futures / **TRADE ENABLED**)
- Klucz API Google (Google AI Studio) do wgrania w `JULES_API_KEY`.
- Python 3.9+

## Uruchomienie

1. **Zainstaluj zależności**
```bash
cd bitget_hft_nexus
pip install -r requirements.txt
```

2. **Przygotuj klucze .env**
Zmień nazwę `.env.example` na `.env` i wpisz klucze.

3. **Uruchomienie Klastra**
```bash
python main_nexus.py
```

System po wpisaniu komendy wypuści na rynek równolegle 42 mikroserwisy asynchroniczne i zacznie nasłuchiwać anomalii rynkowych na orderbookach 20 największych kryptowalut.
