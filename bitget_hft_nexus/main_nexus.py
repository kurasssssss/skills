import asyncio
import logging
import signal
import sys

from websocket_feed import WebSocketFeed
from hft_brain import HFTBrain
from execution_fleet import ExecutionFleet
from mutation_agent import MutationAgent

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger("NexusPrime")

async def main():
    logger.info("Uruchamianie BITGET HFT NEXUS...")

    # Kanały komunikacyjne (Super-szybkie kolejki asynchroniczne)
    data_queue = asyncio.Queue()        # Websockets -> Mózg
    execution_queue = asyncio.Queue()   # Mózg -> Wykonawcy
    mutation_queue = asyncio.Queue()    # Wykonawcy -> Jules (Ewolucja)

    # Inicjalizacja komponentów
    feed = WebSocketFeed(data_queue)
    brain = HFTBrain(data_queue, execution_queue)
    fleet = ExecutionFleet(execution_queue, mutation_queue)
    mutation_agent = MutationAgent(mutation_queue, brain) # Mutacja dostaje dostęp do mózgu by wgrać update

    # Tworzenie Asynchronicznych Zadań (Background Tasks)
    tasks = [
        asyncio.create_task(feed.connect_and_listen()),
        asyncio.create_task(brain.process_data()),
        asyncio.create_task(fleet.run_fleet()),
        asyncio.create_task(mutation_agent.run_evolution_cycle())
    ]

    # Graceful shutdown handler
    def handle_sigint():
        logger.info("Wyłączanie Nexusa...")
        for t in tasks:
            t.cancel()

    loop = asyncio.get_event_loop()
    loop.add_signal_handler(signal.SIGINT, handle_sigint)

    try:
        await asyncio.gather(*tasks)
    except asyncio.CancelledError:
        logger.info("Wszystkie procesy zamknięte. Koniec działania.")
    finally:
        await fleet.close_exchange()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
