# Bitget HFT Nexus (Gemini Evolution)

System High-Frequency Trading (HFT) "Sniper Bot" przeznaczony do handlu na Bitget Futures. Posiada architekturę hybrydową:
- Asynchroniczny silnik rynkowy chwytający ruchy w mikrosekundach.
- 20 egzekutorów asynchronicznie podpinających dźwignię (x50) i rzucających zlecenia.
- Inteligentny moduł Google Gemini (Mutation Agent), który w tle zlicza skuteczność i zyski, po czym uczy algorytm, edytując parametry na lepsze w pętli zamkniętej.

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
Zmień nazwę `.env.example` na `.env` i wpisz klucze. Pamiętaj, że do składania zleceń bot potrzebuje kluczy API, które mają zaznaczone okienko uprawnień `Futures Order / Trade`.

3. **Uruchomienie Klastra**
```bash
python main_nexus.py
```

4. **Bezpieczeństwo**
Przed odpaleniem na prawdziwym kapitale, w pliku `config.py` odszukaj `trade_amount_usdt` w sekcji ładującej z `params.json` i upewnij się, że ustawiony jest odpowiedni i bardzo bezpieczny limit (obecnie 10 USDT na pozycję).
Zawsze zatrzymuj go naciskając `CTRL+C` w terminalu.
