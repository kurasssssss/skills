import asyncio
import json
import websockets
import logging
from config import WS_SYMBOLS

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("DataGatherer")

class DedicatedGatherer:
    """Pojedynczy zbieracz przypisany do jednej pary."""
    def __init__(self, symbol, brain_queue):
        self.symbol = symbol
        self.brain_queue = brain_queue
        self.ws_url = "wss://ws.bitget.com/mix/v1/stream"

    async def connect_and_listen(self):
        while True:
            try:
                async with websockets.connect(self.ws_url) as ws:
                    logger.debug(f"Zbieracz [{self.symbol}] połączony.")

                    subscribe_msg = {
                        "op": "subscribe",
                        "args": [
                            {"instType": "UMCBL", "channel": "ticker", "instId": self.symbol},
                            {"instType": "UMCBL", "channel": "books5", "instId": self.symbol}
                        ]
                    }

                    await ws.send(json.dumps(subscribe_msg))

                    while True:
                        message = await ws.recv()
                        data = json.loads(message)

                        if "data" in data and "action" in data:
                            self.brain_queue.put_nowait(data)

            except Exception as e:
                logger.error(f"Zbieracz [{self.symbol}] odłączony: {e}. Ponawiam za 1s...")
                await asyncio.sleep(1)

class WebSocketFleet:
    """Menedżer zarządzający rojem 20 Zbieraczy Danych."""
    def __init__(self, brain_queue: asyncio.Queue):
        self.brain_queue = brain_queue
        self.gatherers = []

    async def deploy_gatherers(self):
        logger.info("Wypuszczam Rój 20 Zbieraczy Danych...")
        tasks = []
        for symbol in WS_SYMBOLS:
            gatherer = DedicatedGatherer(symbol, self.brain_queue)
            self.gatherers.append(gatherer)
            tasks.append(asyncio.create_task(gatherer.connect_and_listen()))

        # Pętla trzymająca menedżera przy życiu i nasłuchująca błędów krytycznych zadań
        await asyncio.gather(*tasks)

if __name__ == "__main__":
    pass
