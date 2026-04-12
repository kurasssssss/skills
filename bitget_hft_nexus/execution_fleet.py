import asyncio
import logging
import ccxt.async_support as ccxt
from config import BITGET_API_KEY, BITGET_SECRET_KEY, BITGET_PASSPHRASE

logger = logging.getLogger("ExecutionFleet")

class ExecutionFleet:
    def __init__(self, execution_queue: asyncio.Queue, mutation_queue: asyncio.Queue):
        self.execution_queue = execution_queue
        self.mutation_queue = mutation_queue
        self.exchange = ccxt.bitget({
            'apiKey': BITGET_API_KEY,
            'secret': BITGET_SECRET_KEY,
            'password': BITGET_PASSPHRASE,
            'enableRateLimit': True,
        })
        self.active_trades = set()

    async def run_fleet(self):
        """Nasłuchuje sygnałów od Głównego Mózgu i wykonuje transakcje."""
        logger.info("Rój 20 Wykonawców uzbrojony i gotowy na rynkach.")
        while True:
            signal = await self.execution_queue.get()
            symbol = signal['symbol']

            if symbol not in self.active_trades:
                self.active_trades.add(symbol)
                asyncio.create_task(self._execute_sniper_trade(signal))

            self.execution_queue.task_done()

    async def _execute_sniper_trade(self, signal):
        """Błyskawicznie otwiera pozycję i wystawia zlecenia zamykające na Bitget."""
        symbol = signal['symbol']
        side = signal['side']
        entry_price = signal['entry_price']
        leverage = signal['leverage']
        amount = signal['amount'] # Pobrane z Mózgu

        real_tp_pct = signal['tp_pct'] / leverage
        real_sl_pct = signal['sl_pct'] / leverage

        if side == 'LONG':
            tp_price = entry_price * (1 + real_tp_pct)
            sl_price = entry_price * (1 - real_sl_pct)
            order_side = 'buy'
            close_side = 'sell'
        else:
            tp_price = entry_price * (1 - real_tp_pct)
            sl_price = entry_price * (1 + real_sl_pct)
            order_side = 'sell'
            close_side = 'buy'

        # Zabezpieczenie na wypadek braku kluczy lub nieprawidłowych
        try:
            # 1. Ustawienie dźwigni
            await self.exchange.set_leverage(leverage, symbol)

            # 2. Otwarcie pozycji Market
            order = await self.exchange.create_order(symbol, 'market', order_side, amount)
            logger.info(f"🔫 WYKONAWCA {symbol}: Otwarto pozycję {side}. ID: {order['id']}")

            # 3. Ustawienie Take Profit i Stop Loss
            # Bitget CCXT wymaga specyficznych parametrów dla TP/SL
            tp_order = await self.exchange.create_order(
                symbol, 'limit', close_side, amount, tp_price,
                params={'reduceOnly': True}
            )
            sl_order = await self.exchange.create_order(
                symbol, 'stop_market', close_side, amount, sl_price,
                params={'stopLossPrice': sl_price, 'reduceOnly': True}
            )

            logger.info(f"🛡️ WYKONAWCA {symbol}: Ustawiono TP na {tp_price:.4f} i SL na {sl_price:.4f}")

            # W prawdziwym trybie byśmy tu nasłuchiwali wykonania TP/SL przez Websocket User Data
            # Dla celów architektury zwalniamy lock od razu po rozstawieniu zleceń,
            # Zakładając że zlecenia zamkną się same bardzo szybko. W wersji PRO należy to monitorować
            await asyncio.sleep(5)

            trade_result = {
                "symbol": symbol,
                "side": side,
                "entry": entry_price,
                "pnl": signal['tp_pct'] # To powinno być zastąpione realnym wynikiem po uderzeniu w TP/SL
            }

            self.mutation_queue.put_nowait(trade_result)

        except Exception as e:
            logger.error(f"Błąd wykonywania zlecenia dla {symbol}: {e}")

        self.active_trades.remove(symbol)

    async def close_exchange(self):
        await self.exchange.close()

if __name__ == "__main__":
    pass
