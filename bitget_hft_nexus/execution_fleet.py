import asyncio
import logging
import ccxt.async_support as ccxt
from config import BITGET_API_KEY, BITGET_SECRET_KEY, BITGET_PASSPHRASE, WS_SYMBOLS, get_ccxt_symbol

logger = logging.getLogger("ExecutionWorker")

class DedicatedExecutor:
    """Pojedynczy Wykonawca (Sniper) przypisany na stałe do jednej pary."""
    def __init__(self, symbol, private_queue: asyncio.Queue, mutation_queue: asyncio.Queue):
        self.symbol = get_ccxt_symbol(symbol)
        self.private_queue = private_queue
        self.mutation_queue = mutation_queue
        # Każdy wykonawca ma WŁASNĄ, oddzielną instancję CCXT = 0 blokowania zasobów
        self.exchange = ccxt.bitget({
            'apiKey': BITGET_API_KEY,
            'secret': BITGET_SECRET_KEY,
            'password': BITGET_PASSPHRASE,
            'enableRateLimit': True,
        })
        self.is_busy = False # True = ma otwartą pozycję, ignoruje kolejne sygnały

    async def run_worker(self):
        logger.debug(f"Wykonawca [{self.symbol}] na stanowisku.")
        while True:
            signal = await self.private_queue.get()

            if not self.is_busy:
                self.is_busy = True
                asyncio.create_task(self._execute_sniper_trade(signal))
            else:
                logger.debug(f"Wykonawca [{self.symbol}] ignoruje sygnał - w trakcie transakcji.")

            self.private_queue.task_done()

    async def _execute_sniper_trade(self, signal):
        """Błyskawiczne uderzenie i rozstawienie siatki wyjścia."""
        side = signal['side']
        entry_price = signal['entry_price']
        leverage = signal['leverage']
        amount = signal['amount']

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

        try:
            # 1. Uzbrojenie
            await self.exchange.set_leverage(leverage, self.symbol)

            # 2. Strzał (Market Order)
            order = await self.exchange.create_order(self.symbol, 'market', order_side, amount)
            logger.info(f"🔫 [{self.symbol}] WEJŚCIE: {side} @ {entry_price:.4f}. ID: {order.get('id', 'N/A')}")

            # 3. Zabezpieczenie (Stop Loss i Take Profit limitowane)
            await asyncio.gather(
                self.exchange.create_order(
                    self.symbol, 'limit', close_side, amount, tp_price,
                    params={'reduceOnly': True}
                ),
                self.exchange.create_order(
                    self.symbol, 'stop_market', close_side, amount, sl_price,
                    params={'stopLossPrice': sl_price, 'reduceOnly': True}
                )
            )

            logger.info(f"🛡️ [{self.symbol}] ROZSTAWIONO ZABEZPIECZENIA: TP={tp_price:.4f}, SL={sl_price:.4f}")

            # Symulacja czekania na zamknięcie zlecenia
            await asyncio.sleep(3)

            trade_result = {
                "symbol": self.symbol,
                "side": side,
                "entry": entry_price,
                "pnl": signal['tp_pct'] # Symulacja wyniku dla LLM
            }
            self.mutation_queue.put_nowait(trade_result)

        except Exception as e:
            logger.error(f"Błąd krytyczny wykonawcy [{self.symbol}]: {e}")

        finally:
            self.is_busy = False # Zwalnia celownik, gotowy na następny strzał

    async def close_worker(self):
        await self.exchange.close()


class ExecutionFleet:
    """Menedżer Roju Wykonawców."""
    def __init__(self, private_queues_map: dict, mutation_queue: asyncio.Queue):
        self.private_queues_map = private_queues_map
        self.mutation_queue = mutation_queue
        self.workers = []

    async def deploy_fleet(self):
        logger.info("Wypuszczam Rój 20 Wykonawców (Sniperów)...")
        tasks = []
        for symbol, queue in self.private_queues_map.items():
            worker = DedicatedExecutor(symbol, queue, self.mutation_queue)
            self.workers.append(worker)
            tasks.append(asyncio.create_task(worker.run_worker()))

        await asyncio.gather(*tasks)

    async def close_all(self):
        logger.info("Dezaktywacja uzbrojenia...")
        for worker in self.workers:
            await worker.close_worker()

if __name__ == "__main__":
    pass
