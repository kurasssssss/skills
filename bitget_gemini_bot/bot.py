import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, DEFAULT_SYMBOLS
from scanner import MarketScanner
from gemini_analyzer import GeminiAnalyzer

# Konfiguracja logowania
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

scanner = MarketScanner()
analyzer = GeminiAnalyzer()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Wysyła wiadomość po wydaniu komendy /start."""
    user = update.effective_user
    await update.message.reply_html(
        rf"Witaj {user.mention_html()}! Jestem Twoim prywatnym analitykiem Bitget wspieranym przez Gemini AI. "
        rf"Możesz wymusić analizę konkretnej monety wpisując: /analizuj BTC/USDT. "
        rf"Będę również wysyłał Ci przegląd rynku co 5 godzin oraz alerty o okazjach."
    )

async def analizuj_komenda(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Ręczna analiza na żądanie."""
    if not context.args:
        await update.message.reply_text("Proszę podać symbol, np. /analizuj BTC/USDT")
        return

    symbol = context.args[0].upper()
    await update.message.reply_text(f"Rozpoczynam głęboką analizę dla {symbol}. Proszę czekać, to może potrwać kilkanaście sekund...")

    try:
        # 1. Pobranie danych
        market_data = scanner.prepare_data_for_gemini(symbol)

        # 2. Analiza Gemini
        analysis = analyzer.analyze_opportunity(market_data)

        # Obejście limitu długości wiadomości w Telegramie (4096 znaków)
        if len(analysis) > 4000:
            parts = [analysis[i:i+4000] for i in range(0, len(analysis), 4000)]
            for part in parts:
                await update.message.reply_text(part)
        else:
            await update.message.reply_text(analysis)

    except Exception as e:
        logger.error(f"Błąd analizy: {e}")
        await update.message.reply_text("Wystąpił błąd podczas pobierania lub analizy danych.")

async def send_scheduled_overview(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Zadanie wysyłające przegląd rynku co 5 godzin."""
    chat_id = TELEGRAM_CHAT_ID
    if not chat_id:
        logger.error("Brak TELEGRAM_CHAT_ID w konfiguracji!")
        return

    try:
        await context.bot.send_message(chat_id=chat_id, text="🕒 Rozpoczynam generowanie 5-godzinnego przeglądu rynku...")
        gl_data = scanner.bitget.get_top_gainers_losers()
        analysis = analyzer.market_overview(str(gl_data))

        if len(analysis) > 4000:
            parts = [analysis[i:i+4000] for i in range(0, len(analysis), 4000)]
            for part in parts:
                await context.bot.send_message(chat_id=chat_id, text=part)
        else:
            await context.bot.send_message(chat_id=chat_id, text=analysis)
    except Exception as e:
        logger.error(f"Błąd przeglądu rynku: {e}")

async def check_opportunities(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Skanuje rynek w poszukiwaniu idealnych okazji (uruchamiane np. co godzinę)."""
    chat_id = TELEGRAM_CHAT_ID
    if not chat_id:
        return

    try:
        opportunities = scanner.scan_for_opportunities(DEFAULT_SYMBOLS)
        if opportunities:
            await context.bot.send_message(chat_id=chat_id, text=f"🚨 WYKRYTO {len(opportunities)} POTENCJALNYCH OKAZJI! Rozpoczynam weryfikację przez Gemini...")

            for opp in opportunities:
                symbol = opp['symbol']
                market_data = scanner.prepare_data_for_gemini(symbol)
                analysis = analyzer.analyze_opportunity(market_data, is_urgent=True)

                await context.bot.send_message(chat_id=chat_id, text=f"📊 Weryfikacja dla {symbol} ({opp['type']}):")

                if len(analysis) > 4000:
                    parts = [analysis[i:i+4000] for i in range(0, len(analysis), 4000)]
                    for part in parts:
                        await context.bot.send_message(chat_id=chat_id, text=part)
                else:
                    await context.bot.send_message(chat_id=chat_id, text=analysis)
    except Exception as e:
        logger.error(f"Błąd skanera okazji: {e}")

def main() -> None:
    """Uruchamia bota."""
    if not TELEGRAM_BOT_TOKEN:
        logger.error("Brak TELEGRAM_BOT_TOKEN w pliku .env!")
        return

    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    # Rejestracja komend
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("analizuj", analizuj_komenda))

    # Konfiguracja Schedulera (Harmonogram)
    job_queue = application.job_queue

    # Przegląd rynku co 5 godzin
    job_queue.run_repeating(send_scheduled_overview, interval=5 * 60 * 60, first=10)

    # Skanowanie okazji co godzinę (można zmienić na częściej)
    job_queue.run_repeating(check_opportunities, interval=1 * 60 * 60, first=60)

    # Uruchomienie bota
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
