import asyncio
import logging
import signal

from config import WS_SYMBOLS
from websocket_feed import WebSocketFleet
from hft_brain import HFTBrain
from execution_fleet import ExecutionFleet
from mutation_agent import MutationAgent

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger("NexusPrime")

async def main():
    logger.info("=========================================")
    logger.info("   BITGET HFT NEXUS - UZBRAJANIE ROJU   ")
    logger.info("=========================================")

    # 1. Główna kolejka strumieniowa WS -> Mózg
    data_queue = asyncio.Queue()

    # 2. Kolejka z wynikami dla Modułu Ewolucji
    mutation_queue = asyncio.Queue()

    # 3. Generowanie 20 izolowanych kanałów (kolejek) dla każdego wykonawcy
    execution_queues_map = {symbol: asyncio.Queue() for symbol in WS_SYMBOLS}

    # Inicjalizacja Agentów i Menedżerów
    ws_fleet = WebSocketFleet(data_queue)
    brain = HFTBrain(data_queue, execution_queues_map) # Mózg ma dostęp do mapy 20 kolejek
    exec_fleet = ExecutionFleet(execution_queues_map, mutation_queue)
    mutation_agent = MutationAgent(mutation_queue, brain)

    # Odpalanie równoległych zadań
    tasks = [
        asyncio.create_task(ws_fleet.deploy_gatherers()),
        asyncio.create_task(brain.process_data()),
        asyncio.create_task(exec_fleet.deploy_fleet()),
        asyncio.create_task(mutation_agent.run_evolution_cycle())
    ]

    # Graceful shutdown
    def handle_sigint():
        logger.info("Rozkaz wygaszenia Roju. Trwa zamykanie mikro-agentów...")
        for t in tasks:
            t.cancel()

    loop = asyncio.get_event_loop()
    loop.add_signal_handler(signal.SIGINT, handle_sigint)

    try:
        await asyncio.gather(*tasks)
    except asyncio.CancelledError:
        logger.info("System zamknięty. Koniec operacji.")
    finally:
        await exec_fleet.close_all()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
