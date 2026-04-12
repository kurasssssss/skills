import asyncio
import logging
from config import load_params

logger = logging.getLogger("HFTBrain")

class HFTBrain:
    def __init__(self, data_queue: asyncio.Queue, execution_queues_map: dict):
        self.data_queue = data_queue
        # Słownik Mapujący: klucz = symbol WebSocket (np. BTCUSDT), wartosc = Kolejka dedykowana wykonawcy
        self.execution_queues_map = execution_queues_map
        self.params = load_params()

    def update_params(self):
        self.params = load_params()
        logger.info(f"HFT Brain załadował zmutowane parametry: {self.params}")

    async def process_data(self):
        logger.info("Algorytmiczny Mózg Operacyjny uruchomiony. Rozpoczynam routing.")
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

            trade_amount_usdt = self.params.get('trade_amount_usdt', 10.0)
            amount_crypto = trade_amount_usdt / price

            if imbalance > self.params['imbalance_threshold']:
                await self._trigger_signal(ws_symbol, 'LONG', price, amount_crypto, reason=f"Imbalance {imbalance:.2f}")

            elif (asks / bids) > self.params['imbalance_threshold']:
                await self._trigger_signal(ws_symbol, 'SHORT', price, amount_crypto, reason=f"Imbalance {(asks/bids):.2f}")
        except Exception as e:
             pass

    async def _analyze_ticker(self, symbol, payload):
        pass

    async def _trigger_signal(self, ws_symbol, side, current_price, amount, reason):
        signal = {
            "symbol": ws_symbol, # Przekazujemy surowy symbol, Wykonawca sam go zmieni na format CCXT
            "side": side,
            "entry_price": current_price,
            "amount": amount,
            "tp_pct": self.params['take_profit_pct'],
            "sl_pct": self.params['stop_loss_pct'],
            "leverage": self.params['leverage'],
            "reason": reason
        }

        # SZYBKI ROUTING
        # Jeśli Mózg ma prywatną kolejkę dla tego symbolu -> wrzuca sygnał bezpośrednio tam
        if ws_symbol in self.execution_queues_map:
            logger.info(f"⚡ ROUTING [{ws_symbol}]: -> {side} @ {current_price:.4f} | {reason}")
            self.execution_queues_map[ws_symbol].put_nowait(signal)
        else:
            logger.warning(f"Odrzucono sygnał: Brak prywatnej kolejki dla {ws_symbol}")

if __name__ == "__main__":
    pass
