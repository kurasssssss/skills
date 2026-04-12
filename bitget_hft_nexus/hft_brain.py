import asyncio
import logging
from config import load_params, get_ccxt_symbol

logger = logging.getLogger("HFTBrain")

class HFTBrain:
    def __init__(self, data_queue: asyncio.Queue, execution_queue: asyncio.Queue):
        self.data_queue = data_queue
        self.execution_queue = execution_queue
        self.params = load_params()
        self.state = {}

    def update_params(self):
        self.params = load_params()
        logger.info(f"HFT Brain załadował zmutowane parametry: {self.params}")

    async def process_data(self):
        logger.info("Algorytmiczny Mózg Operacyjny uruchomiony.")
        while True:
            data = await self.data_queue.get()
            try:
                channel = data.get("arg", {}).get("channel")
                inst_id = data.get("arg", {}).get("instId")
                payload = data.get("data", [])[0]

                if channel == "ticker":
                    await self._analyze_ticker(inst_id, payload)
                elif channel == "books5":
                    await self._analyze_orderbook(inst_id, payload)

            except Exception as e:
                pass

            self.data_queue.task_done()

    async def _analyze_orderbook(self, ws_symbol, payload):
        try:
            bids = sum([float(b[1]) for b in payload.get('bids', [])])
            asks = sum([float(a[1]) for a in payload.get('asks', [])])

            if asks == 0 or bids == 0: return

            imbalance = bids / asks
            price = float(payload.get('asks', [['0']])[0][0])

            ccxt_symbol = get_ccxt_symbol(ws_symbol)
            trade_amount_usdt = self.params.get('trade_amount_usdt', 10.0)
            amount_crypto = trade_amount_usdt / price

            if imbalance > self.params['imbalance_threshold']:
                await self._trigger_signal(ccxt_symbol, 'LONG', price, amount_crypto, reason=f"Imbalance {imbalance:.2f}")

            elif (asks / bids) > self.params['imbalance_threshold']:
                await self._trigger_signal(ccxt_symbol, 'SHORT', price, amount_crypto, reason=f"Imbalance {(asks/bids):.2f}")
        except Exception as e:
             logger.error(f"Brain Orderbook error: {e}")

    async def _analyze_ticker(self, symbol, payload):
        pass

    async def _trigger_signal(self, symbol, side, current_price, amount, reason):
        signal = {
            "symbol": symbol,
            "side": side,
            "entry_price": current_price,
            "amount": amount,
            "tp_pct": self.params['take_profit_pct'],
            "sl_pct": self.params['stop_loss_pct'],
            "leverage": self.params['leverage'],
            "reason": reason
        }
        logger.info(f"⚡ SYGNAŁ: {side} {symbol} na {current_price} | {reason}")
        self.execution_queue.put_nowait(signal)

if __name__ == "__main__":
    pass
