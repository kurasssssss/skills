import asyncio
import logging
import json
import google.generativeai as genai
from config import JULES_API_KEY, load_params, save_params

logger = logging.getLogger("MutationAgent")

class MutationAgent:
    def __init__(self, mutation_queue: asyncio.Queue, brain_reference):
        self.mutation_queue = mutation_queue
        self.brain = brain_reference
        self.trade_history = []

        # Inicjalizacja bezpośrednio przez oficjalne SDK Google AI Studio
        genai.configure(api_key=JULES_API_KEY)
        self.model = genai.GenerativeModel('gemini-1.5-pro')

    async def run_evolution_cycle(self):
        """Pętla zbierająca dane i okresowo wywołująca LLM do mutacji."""
        logger.info("Moduł Mutacji (Gemini Native) aktywny.")
        while True:
            while not self.mutation_queue.empty():
                trade = await self.mutation_queue.get()
                self.trade_history.append(trade)
                self.mutation_queue.task_done()

            # Zwiększamy próbkę do 30 transakcji dla lepszego obrazu
            if len(self.trade_history) >= 30:
                await self._trigger_mutation()
                self.trade_history = []

            await asyncio.sleep(10)

    async def _trigger_mutation(self):
        logger.info("🧬 Rozpoczynam Ewolucję (Analiza Gemini Studio)...")
        current_params = load_params()

        prompt = f"""
        Jesteś ultra-zaawansowanym umysłem HFT (High-Frequency Trading).
        Twoim celem jest optymalizacja silnika matematycznego w Pythonie dla scalpingu z dźwignią x50.

        Zasady Mutacji:
        1. Zwróć TYLKO NOWY, zmutowany obiekt JSON. Żadnego innego tekstu, tagów (np. ```json) ani komentarzy.
        2. Analizuj logi: Jeśli przeważa zysk -> lekko poluzuj parametry. Jeśli strata -> zaostrz thresholdy.

        Aktualne Parametry:
        {json.dumps(current_params, indent=2)}

        Ostatnie transakcje (próbka):
        {json.dumps(self.trade_history[:10], indent=2)}
        """

        try:
            # Ponieważ używamy biblioteki synchronicznej genai, uruchamiamy w executorze żeby nie blokować event loopa
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(None, self.model.generate_content, prompt)

            raw_response = response.text.strip()

            if raw_response.startswith("```json"):
                raw_response = raw_response[7:-3].strip()
            elif raw_response.startswith("```"):
                 raw_response = raw_response[3:-3].strip()

            new_params = json.loads(raw_response)

            save_params(new_params)
            self.brain.update_params()
            logger.info("🧬 Mutacja udana. System został ulepszony.")

        except Exception as e:
            logger.error(f"Błąd Mutacji: {e}")

if __name__ == "__main__":
    pass
