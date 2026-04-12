import asyncio
import json
import websockets
import logging
from config import WS_SYMBOLS

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("WebSocketFleet")

class WebSocketFeed:
    def __init__(self, brain_queue: asyncio.Queue):
        self.brain_queue = brain_queue
        self.ws_url = "wss://ws.bitget.com/mix/v1/stream"

    async def connect_and_listen(self):
        while True:
            try:
                async with websockets.connect(self.ws_url) as ws:
                    logger.info("Połączono z WebSockets Bitget.")

                    args = []
                    for symbol in WS_SYMBOLS:
                        args.append({"instType": "UMCBL", "channel": "ticker", "instId": symbol})
                        args.append({"instType": "UMCBL", "channel": "books5", "instId": symbol})

                    subscribe_msg = {
                        "op": "subscribe",
                        "args": args
                    }

                    await ws.send(json.dumps(subscribe_msg))

                    while True:
                        message = await ws.recv()
                        data = json.loads(message)

                        if "data" in data and "action" in data:
                            self.brain_queue.put_nowait(data)

            except Exception as e:
                logger.error(f"Rozłączono z WS: {e}. Ponawianie połączenia za 1s...")
                await asyncio.sleep(1)

if __name__ == "__main__":
    pass
