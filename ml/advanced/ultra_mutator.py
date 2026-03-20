"""
QUANTUM TRADER — Ultra Mutation Orchestrator
=============================================
Zarządza mutacjami strategii — ewolucja parametrów w czasie.
"""

import logging
import json
import os
import time
import numpy as np
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional
from collections import deque

logger = logging.getLogger("quantum.ultra_mutator")

SAVE_PATH = "logs/mutator_state.json"


@dataclass
class StrategyGenome:
    symbol:           str
    tp_pct:           float = 0.012
    sl_pct:           float = 0.006
    min_confidence:   float = 0.65
    size_pct:         float = 0.05
    leverage:         int   = 3
    fitness:          float = 0.0
    generation:       int   = 0
    trades:           int   = 0
    total_pnl:        float = 0.0

    def mutate(self, strength: float = 0.1) -> "StrategyGenome":
        rng = np.random.default_rng()
        child = StrategyGenome(
            symbol         = self.symbol,
            tp_pct         = max(0.003, self.tp_pct         * (1 + rng.normal(0, strength))),
            sl_pct         = max(0.001, self.sl_pct         * (1 + rng.normal(0, strength))),
            min_confidence = np.clip(self.min_confidence    + rng.normal(0, 0.05), 0.5, 0.95),
            size_pct       = np.clip(self.size_pct          * (1 + rng.normal(0, strength)), 0.01, 0.15),
            leverage       = int(np.clip(self.leverage      + rng.integers(-1, 2), 1, 10)),
            generation     = self.generation + 1,
        )
        return child


class UltraMutationOrchestrator:
    """
    Zarządza populacją genomów strategii i ewoluuje je na podstawie wyników.
    """

    POPULATION_SIZE = 5   # wariantów per symbol

    def __init__(self):
        self.populations: Dict[str, List[StrategyGenome]] = {}
        self.history:     Dict[str, deque]                = {}
        self._last_evolution: float = 0.0

    def get_best_genome(self, symbol: str) -> StrategyGenome:
        pop = self.populations.get(symbol)
        if not pop:
            self.populations[symbol] = [StrategyGenome(symbol=symbol)]
            return self.populations[symbol][0]
        return max(pop, key=lambda g: g.fitness)

    def record_result(self, symbol: str, pnl_pct: float):
        if symbol not in self.history:
            self.history[symbol] = deque(maxlen=200)
        self.history[symbol].append(pnl_pct)

        # Aktualizuj fitness najlepszego genomu
        best = self.get_best_genome(symbol)
        best.trades    += 1
        best.total_pnl += pnl_pct
        best.fitness    = best.total_pnl / max(best.trades, 1)

        # Ewolucja co 50 transakcji
        if best.trades % 50 == 0:
            self._evolve(symbol)

    def _evolve(self, symbol: str):
        pop = self.populations.get(symbol, [StrategyGenome(symbol=symbol)])
        pop.sort(key=lambda g: g.fitness, reverse=True)

        # Zachowaj najlepszego, zmutuj resztę
        survivors  = pop[:max(1, len(pop) // 2)]
        new_pop    = list(survivors)
        while len(new_pop) < self.POPULATION_SIZE:
            parent = survivors[np.random.randint(len(survivors))]
            new_pop.append(parent.mutate())

        self.populations[symbol] = new_pop
        logger.info(f"🧬 Evolved [{symbol}] gen={survivors[0].generation} "
                    f"fitness={survivors[0].fitness:.4f}")

    def save(self, path: str = SAVE_PATH):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        data = {sym: [asdict(g) for g in pop]
                for sym, pop in self.populations.items()}
        with open(path, "w") as f:
            json.dump(data, f, indent=2)

    def load(self, path: str = SAVE_PATH):
        if not os.path.exists(path):
            return
        try:
            with open(path) as f:
                data = json.load(f)
            for sym, genomes in data.items():
                self.populations[sym] = [StrategyGenome(**g) for g in genomes]
            logger.info(f"🧬 Mutator loaded: {len(self.populations)} symbols")
        except Exception as e:
            logger.warning(f"Mutator load failed: {e}")
