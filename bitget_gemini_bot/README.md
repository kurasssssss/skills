# Bitget Gemini Trading Bot

Prywatny asystent tradingowy na platformę Telegram, który wykorzystuje API giełdy Bitget do pobierania danych rynkowych oraz sztuczną inteligencję Google Gemini do generowania bardzo dokładnych, uargumentowanych sygnałów i parametrów dla botów (Grid, DCA, Futures).

## Wymagania
- Python 3.9+
- Klucze API z Bitget (tylko do odczytu)
- Klucz API Google Gemini (AI Studio)
- Token bota z Telegrama (od @BotFather) oraz Twoje Chat ID.

## Instrukcja wdrożenia

1. **Sklonowanie / Pobranie kodu**
Przejdź do folderu z projektem.

2. **Instalacja bibliotek**
Otwórz terminal w folderze z botem i zainstaluj wymagane pakiety:
```bash
pip install -r requirements.txt
```

3. **Konfiguracja kluczy (.env)**
Zmień nazwę pliku `.env.example` na `.env` i uzupełnij go swoimi danymi:
```env
BITGET_API_KEY=twój_klucz_z_obrazka
BITGET_SECRET_KEY=twój_sekretny_klucz_z_obrazka
BITGET_PASSPHRASE=twoje_haslo_api # jeśli je ustawiałeś podczas tworzenia klucza
TELEGRAM_BOT_TOKEN=token_od_botfather
TELEGRAM_CHAT_ID=twoj_id_chatu_np_123456789
GEMINI_API_KEY=klucz_z_google_ai_studio
```

4. **Uruchomienie Bota**
```bash
python bot.py
```

W aplikacji Telegram wyślij komendę `/start` do swojego bota. Bot od teraz nasłuchuje Twoich poleceń i działa w tle!
