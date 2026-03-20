"""
████████████████████████████████████████████████████████████████████████████████
█                                                                              █
█  ★ KR √¡\ K - GENETIC ALGORITHM STRATEGY OPTIMIZER                          █
█  Evolutionary Trading Strategy Optimization with RL Integration             █
█                                                                              █
████████████████████████████████████████████████████████████████████████████████
"""

import random
import numpy as np
import asyncio
import logging
import json
import sqlite3
import time
from typing import Dict, List, Optional, Tuple, Callable
from dataclasses import dataclass, field
from copy import deepcopy
from collections import deque

logger = logging.getLogger('KRAKEN-GA')

@dataclass
class StrategyGene:
    """Single strategy parameter (gene)"""
    name: str
    value: float
    min_val: float
    max_val: float
    mutation_rate: float = 0.1
    
    def mutate(self) -> 'StrategyGene':
        """Apply random mutation"""
        if random.random() < self.mutation_rate:
            delta = (self.max_val - self.min_val) * random.gauss(0, 0.2)
            new_value = max(self.min_val, min(self.max_val, self.value + delta))
            return StrategyGene(self.name, new_value, self.min_val, self.max_val, self.mutation_rate)
        return self

@dataclass
class TradingStrategy:
    """Complete trading strategy (chromosome)"""
    strategy_id: str
    genes: Dict[str, StrategyGene]
    fitness: float = 0.0
    trades_count: int = 0
    win_rate: float = 0.0
    total_profit: float = 0.0
    max_drawdown: float = 0.0
    sharpe_ratio: float = 0.0
    generation: int = 0
    
    def to_dict(self) -> Dict:
        return {
            'strategy_id': self.strategy_id,
            'genes': {name: gene.value for name, gene in self.genes.items()},
            'fitness': self.fitness,
            'trades_count': self.trades_count,
            'win_rate': self.win_rate,
            'total_profit': self.total_profit,
            'max_drawdown': self.max_drawdown,
            'sharpe_ratio': self.sharpe_ratio,
            'generation': self.generation
        }
    
    @staticmethod
    def from_dict(data: Dict, gene_definitions: Dict) -> 'TradingStrategy':
        genes = {}
        for name, value in data.get('genes', {}).items():
            if name in gene_definitions:
                gd = gene_definitions[name]
                genes[name] = StrategyGene(name, value, gd['min'], gd['max'], gd.get('mutation_rate', 0.1))
        
        return TradingStrategy(
            strategy_id=data['strategy_id'],
            genes=genes,
            fitness=data.get('fitness', 0),
            trades_count=data.get('trades_count', 0),
            win_rate=data.get('win_rate', 0),
            total_profit=data.get('total_profit', 0),
            max_drawdown=data.get('max_drawdown', 0),
            sharpe_ratio=data.get('sharpe_ratio', 0),
            generation=data.get('generation', 0)
        )

class StrategyFactory:
    """Factory for creating trading strategies"""
    
    GENE_DEFINITIONS = {
        'take_profit_percent': {'min': 0.005, 'max': 0.05, 'default': 0.015, 'mutation_rate': 0.15},
        'stop_loss_percent': {'min': 0.003, 'max': 0.02, 'default': 0.008, 'mutation_rate': 0.15},
        'rsi_oversold': {'min': 15, 'max': 40, 'default': 30, 'mutation_rate': 0.1},
        'rsi_overbought': {'min': 60, 'max': 85, 'default': 70, 'mutation_rate': 0.1},
        'rsi_period': {'min': 7, 'max': 21, 'default': 14, 'mutation_rate': 0.05},
        'ema_fast': {'min': 5, 'max': 20, 'default': 9, 'mutation_rate': 0.1},
        'ema_slow': {'min': 15, 'max': 50, 'default': 21, 'mutation_rate': 0.1},
        'volume_threshold': {'min': 0.5, 'max': 3.0, 'default': 1.5, 'mutation_rate': 0.1},
        'volatility_threshold': {'min': 0.001, 'max': 0.02, 'default': 0.005, 'mutation_rate': 0.1},
        'momentum_period': {'min': 5, 'max': 30, 'default': 14, 'mutation_rate': 0.1},
        'momentum_threshold': {'min': 0.001, 'max': 0.03, 'default': 0.01, 'mutation_rate': 0.1},
        'max_position_size': {'min': 50, 'max': 500, 'default': 200, 'mutation_rate': 0.1},
        'trailing_stop_activation': {'min': 0.005, 'max': 0.02, 'default': 0.01, 'mutation_rate': 0.1},
        'trailing_stop_distance': {'min': 0.002, 'max': 0.01, 'default': 0.005, 'mutation_rate': 0.1},
        'entry_cooldown': {'min': 30, 'max': 300, 'default': 120, 'mutation_rate': 0.1},
        'max_trades_per_day': {'min': 5, 'max': 50, 'default': 20, 'mutation_rate': 0.1}
    }
    
    @classmethod
    def create_random_strategy(cls, generation: int = 0) -> TradingStrategy:
        """Create a random strategy"""
        genes = {}
        for name, definition in cls.GENE_DEFINITIONS.items():
            value = random.uniform(definition['min'], definition['max'])
            genes[name] = StrategyGene(
                name=name,
                value=value,
                min_val=definition['min'],
                max_val=definition['max'],
                mutation_rate=definition.get('mutation_rate', 0.1)
            )
        
        return TradingStrategy(
            strategy_id=f"strat_{random.randint(100000, 999999)}",
            genes=genes,
            generation=generation
        )
    
    @classmethod
    def create_default_strategy(cls) -> TradingStrategy:
        """Create strategy with default values"""
        genes = {}
        for name, definition in cls.GENE_DEFINITIONS.items():
            genes[name] = StrategyGene(
                name=name,
                value=definition['default'],
                min_val=definition['min'],
                max_val=definition['max'],
                mutation_rate=definition.get('mutation_rate', 0.1)
            )
        
        return TradingStrategy(
            strategy_id="strat_default",
            genes=genes,
            generation=0
        )

class GeneticAlgorithm:
    """Genetic Algorithm for strategy optimization"""
    
    def __init__(
        self,
        population_size: int = 50,
        elite_count: int = 5,
        mutation_rate: float = 0.1,
        crossover_rate: float = 0.7,
        tournament_size: int = 3
    ):
        self.population_size = population_size
        self.elite_count = elite_count
        self.mutation_rate = mutation_rate
        self.crossover_rate = crossover_rate
        self.tournament_size = tournament_size
        
        self.population: List[TradingStrategy] = []
        self.generation = 0
        self.best_strategy: Optional[TradingStrategy] = None
        self.history: List[Dict] = []
        
        self.logger = logging.getLogger('KRAKEN-GA')
    
    def initialize_population(self):
        """Create initial population"""
        self.population = []
        
        self.population.append(StrategyFactory.create_default_strategy())
        
        for _ in range(self.population_size - 1):
            self.population.append(StrategyFactory.create_random_strategy(0))
        
        self.logger.info(f"🧬 Population initialized: {len(self.population)} strategies")
    
    def evaluate_population(self, fitness_func: Callable[[TradingStrategy], float]):
        """Evaluate all strategies in population"""
        for strategy in self.population:
            strategy.fitness = fitness_func(strategy)
        
        self.population.sort(key=lambda s: s.fitness, reverse=True)
        
        if not self.best_strategy or self.population[0].fitness > self.best_strategy.fitness:
            self.best_strategy = deepcopy(self.population[0])
        
        avg_fitness = sum(s.fitness for s in self.population) / len(self.population)
        
        self.history.append({
            'generation': self.generation,
            'best_fitness': self.population[0].fitness,
            'avg_fitness': avg_fitness,
            'worst_fitness': self.population[-1].fitness
        })
        
        self.logger.info(
            f"🧬 Gen {self.generation}: Best={self.population[0].fitness:.4f}, "
            f"Avg={avg_fitness:.4f}"
        )
    
    def tournament_selection(self) -> TradingStrategy:
        """Select parent using tournament selection"""
        tournament = random.sample(self.population, self.tournament_size)
        return max(tournament, key=lambda s: s.fitness)
    
    def crossover(self, parent1: TradingStrategy, parent2: TradingStrategy) -> Tuple[TradingStrategy, TradingStrategy]:
        """Two-point crossover between parents"""
        if random.random() > self.crossover_rate:
            return deepcopy(parent1), deepcopy(parent2)
        
        child1_genes = {}
        child2_genes = {}
        
        gene_names = list(parent1.genes.keys())
        
        crossover_type = random.choice(['uniform', 'single_point', 'arithmetic'])
        
        if crossover_type == 'uniform':
            for name in gene_names:
                if random.random() < 0.5:
                    child1_genes[name] = deepcopy(parent1.genes[name])
                    child2_genes[name] = deepcopy(parent2.genes[name])
                else:
                    child1_genes[name] = deepcopy(parent2.genes[name])
                    child2_genes[name] = deepcopy(parent1.genes[name])
        
        elif crossover_type == 'single_point':
            point = random.randint(1, len(gene_names) - 1)
            for i, name in enumerate(gene_names):
                if i < point:
                    child1_genes[name] = deepcopy(parent1.genes[name])
                    child2_genes[name] = deepcopy(parent2.genes[name])
                else:
                    child1_genes[name] = deepcopy(parent2.genes[name])
                    child2_genes[name] = deepcopy(parent1.genes[name])
        
        else:
            alpha = random.uniform(0.3, 0.7)
            for name in gene_names:
                g1 = parent1.genes[name]
                g2 = parent2.genes[name]
                
                val1 = alpha * g1.value + (1 - alpha) * g2.value
                val2 = (1 - alpha) * g1.value + alpha * g2.value
                
                child1_genes[name] = StrategyGene(name, val1, g1.min_val, g1.max_val, g1.mutation_rate)
                child2_genes[name] = StrategyGene(name, val2, g2.min_val, g2.max_val, g2.mutation_rate)
        
        child1 = TradingStrategy(
            strategy_id=f"strat_{random.randint(100000, 999999)}",
            genes=child1_genes,
            generation=self.generation + 1
        )
        
        child2 = TradingStrategy(
            strategy_id=f"strat_{random.randint(100000, 999999)}",
            genes=child2_genes,
            generation=self.generation + 1
        )
        
        return child1, child2
    
    def mutate(self, strategy: TradingStrategy) -> TradingStrategy:
        """Apply mutation to strategy"""
        mutated_genes = {}
        
        for name, gene in strategy.genes.items():
            if random.random() < self.mutation_rate:
                mutated_genes[name] = gene.mutate()
            else:
                mutated_genes[name] = deepcopy(gene)
        
        return TradingStrategy(
            strategy_id=strategy.strategy_id,
            genes=mutated_genes,
            generation=strategy.generation
        )
    
    def evolve(self):
        """Create next generation"""
        new_population = []
        
        elite = self.population[:self.elite_count]
        for strategy in elite:
            new_strategy = deepcopy(strategy)
            new_strategy.generation = self.generation + 1
            new_population.append(new_strategy)
        
        while len(new_population) < self.population_size:
            parent1 = self.tournament_selection()
            parent2 = self.tournament_selection()
            
            child1, child2 = self.crossover(parent1, parent2)
            
            child1 = self.mutate(child1)
            child2 = self.mutate(child2)
            
            new_population.append(child1)
            if len(new_population) < self.population_size:
                new_population.append(child2)
        
        self.population = new_population
        self.generation += 1
    
    def run(self, fitness_func: Callable, generations: int = 100) -> TradingStrategy:
        """Run genetic algorithm for specified generations"""
        self.initialize_population()
        
        for gen in range(generations):
            self.evaluate_population(fitness_func)
            self.evolve()
        
        self.evaluate_population(fitness_func)
        
        return self.best_strategy

class BacktestEngine:
    """Backtesting engine for strategy evaluation"""
    
    def __init__(self, historical_data: List[Dict] = None):
        self.historical_data = historical_data or []
        self.logger = logging.getLogger('KRAKEN-BACKTEST')
    
    def load_data_from_db(self, db_path: str = "kraken_ultra_data/kraken_ultra.db"):
        """Load historical trade data from database"""
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT pair, entry_price, exit_price, side, profit_usd, entry_time, exit_time
                FROM trades
                WHERE status = 'closed'
                ORDER BY entry_time
                LIMIT 10000
            ''')
            
            rows = cursor.fetchall()
            conn.close()
            
            self.historical_data = [{
                'pair': row[0],
                'entry_price': row[1],
                'exit_price': row[2],
                'side': row[3],
                'profit_usd': row[4],
                'entry_time': row[5],
                'exit_time': row[6]
            } for row in rows]
            
            self.logger.info(f"📊 Loaded {len(self.historical_data)} historical trades")
            
        except Exception as e:
            self.logger.warning(f"Could not load historical data: {e}")
    
    def simulate_strategy(self, strategy: TradingStrategy, 
                         price_data: List[Dict] = None) -> Dict:
        """Simulate strategy on price data"""
        if not price_data:
            return self._simulate_on_random_data(strategy)
        
        tp_percent = strategy.genes['take_profit_percent'].value
        sl_percent = strategy.genes['stop_loss_percent'].value
        
        trades = 0
        wins = 0
        total_profit = 0.0
        profits = []
        max_drawdown = 0.0
        peak = 0.0
        
        for i, candle in enumerate(price_data[:-1]):
            if random.random() < 0.1:
                entry_price = candle['close']
                side = random.choice(['buy', 'sell'])
                
                future_prices = [p['close'] for p in price_data[i+1:i+20]]
                
                profit = self._calculate_trade_result(
                    entry_price, future_prices, side, tp_percent, sl_percent
                )
                
                trades += 1
                total_profit += profit
                profits.append(profit)
                
                if profit > 0:
                    wins += 1
                
                if total_profit > peak:
                    peak = total_profit
                drawdown = (peak - total_profit) / max(peak, 1)
                max_drawdown = max(max_drawdown, drawdown)
        
        win_rate = wins / max(trades, 1)
        
        if len(profits) > 1:
            avg_profit = np.mean(profits)
            std_profit = np.std(profits)
            sharpe = avg_profit / max(std_profit, 0.001) * np.sqrt(252)
        else:
            sharpe = 0
        
        strategy.trades_count = trades
        strategy.win_rate = win_rate
        strategy.total_profit = total_profit
        strategy.max_drawdown = max_drawdown
        strategy.sharpe_ratio = sharpe
        
        return {
            'trades': trades,
            'wins': wins,
            'win_rate': win_rate,
            'total_profit': total_profit,
            'max_drawdown': max_drawdown,
            'sharpe_ratio': sharpe
        }
    
    def _simulate_on_random_data(self, strategy: TradingStrategy) -> Dict:
        """Simulate on generated random data for testing"""
        tp_percent = strategy.genes['take_profit_percent'].value
        sl_percent = strategy.genes['stop_loss_percent'].value
        max_trades = int(strategy.genes['max_trades_per_day'].value)
        
        trades = random.randint(10, max_trades * 5)
        
        tp_probability = tp_percent / (tp_percent + sl_percent)
        wins = sum(1 for _ in range(trades) if random.random() < tp_probability)
        losses = trades - wins
        
        avg_win = tp_percent * strategy.genes['max_position_size'].value
        avg_loss = sl_percent * strategy.genes['max_position_size'].value
        
        total_profit = (wins * avg_win) - (losses * avg_loss)
        
        total_profit *= random.uniform(0.7, 1.3)
        
        win_rate = wins / max(trades, 1)
        max_drawdown = random.uniform(0.05, 0.25)
        sharpe = (total_profit / max(trades, 1)) / max(abs(total_profit) / 10, 1)
        
        strategy.trades_count = trades
        strategy.win_rate = win_rate
        strategy.total_profit = total_profit
        strategy.max_drawdown = max_drawdown
        strategy.sharpe_ratio = sharpe
        
        return {
            'trades': trades,
            'wins': wins,
            'win_rate': win_rate,
            'total_profit': total_profit,
            'max_drawdown': max_drawdown,
            'sharpe_ratio': sharpe
        }
    
    def _calculate_trade_result(self, entry: float, future_prices: List[float],
                               side: str, tp: float, sl: float) -> float:
        """Calculate trade result from future prices"""
        for price in future_prices:
            if side == 'buy':
                change = (price - entry) / entry
                if change >= tp:
                    return tp * 100
                elif change <= -sl:
                    return -sl * 100
            else:
                change = (entry - price) / entry
                if change >= tp:
                    return tp * 100
                elif change <= -sl:
                    return -sl * 100
        
        if future_prices:
            final_price = future_prices[-1]
            if side == 'buy':
                return ((final_price - entry) / entry) * 100
            else:
                return ((entry - final_price) / entry) * 100
        return 0
    
    def calculate_fitness(self, strategy: TradingStrategy) -> float:
        """Calculate fitness score for strategy"""
        result = self.simulate_strategy(strategy)
        
        profit_score = result['total_profit'] / 100
        
        win_rate_score = (result['win_rate'] - 0.4) * 50
        
        drawdown_penalty = result['max_drawdown'] * 100
        
        sharpe_score = result['sharpe_ratio'] * 10
        
        trade_score = min(result['trades'] / 50, 1) * 10
        
        fitness = (
            profit_score * 0.4 +
            win_rate_score * 0.25 +
            sharpe_score * 0.2 +
            trade_score * 0.15 -
            drawdown_penalty * 0.3
        )
        
        return max(fitness, 0)

class ReinforcementLearner:
    """Simple RL component for strategy adaptation"""
    
    def __init__(self, learning_rate: float = 0.1, discount_factor: float = 0.95):
        self.learning_rate = learning_rate
        self.discount_factor = discount_factor
        self.q_table: Dict[str, Dict[str, float]] = {}
        self.experience_buffer = deque(maxlen=10000)
        self.logger = logging.getLogger('KRAKEN-RL')
    
    def get_state(self, market_data: Dict) -> str:
        """Convert market data to discrete state"""
        trend = 'up' if market_data.get('price_change', 0) > 0 else 'down'
        volatility = 'high' if market_data.get('volatility', 0) > 0.02 else 'low'
        volume = 'high' if market_data.get('volume_ratio', 1) > 1.5 else 'low'
        
        return f"{trend}_{volatility}_{volume}"
    
    def get_action(self, state: str, epsilon: float = 0.1) -> str:
        """Select action using epsilon-greedy"""
        actions = ['aggressive', 'conservative', 'neutral', 'skip']
        
        if random.random() < epsilon:
            return random.choice(actions)
        
        if state not in self.q_table:
            self.q_table[state] = {a: 0 for a in actions}
        
        return max(self.q_table[state], key=self.q_table[state].get)
    
    def update(self, state: str, action: str, reward: float, next_state: str):
        """Update Q-value"""
        if state not in self.q_table:
            self.q_table[state] = {'aggressive': 0, 'conservative': 0, 'neutral': 0, 'skip': 0}
        if next_state not in self.q_table:
            self.q_table[next_state] = {'aggressive': 0, 'conservative': 0, 'neutral': 0, 'skip': 0}
        
        current_q = self.q_table[state][action]
        max_next_q = max(self.q_table[next_state].values())
        
        new_q = current_q + self.learning_rate * (
            reward + self.discount_factor * max_next_q - current_q
        )
        
        self.q_table[state][action] = new_q
        
        self.experience_buffer.append((state, action, reward, next_state))
    
    def adjust_strategy(self, strategy: TradingStrategy, action: str) -> TradingStrategy:
        """Adjust strategy parameters based on RL action"""
        adjusted = deepcopy(strategy)
        
        if action == 'aggressive':
            adjusted.genes['take_profit_percent'].value *= 1.1
            adjusted.genes['max_position_size'].value *= 1.1
            
        elif action == 'conservative':
            adjusted.genes['stop_loss_percent'].value *= 0.9
            adjusted.genes['max_position_size'].value *= 0.9
            
        elif action == 'neutral':
            pass
        
        for gene in adjusted.genes.values():
            gene.value = max(gene.min_val, min(gene.max_val, gene.value))
        
        return adjusted
    
    def save(self, path: str = "kraken_ultra_data/rl_model.json"):
        """Save Q-table"""
        with open(path, 'w') as f:
            json.dump(self.q_table, f)
    
    def load(self, path: str = "kraken_ultra_data/rl_model.json"):
        """Load Q-table"""
        try:
            with open(path, 'r') as f:
                self.q_table = json.load(f)
        except FileNotFoundError:
            pass

class StrategyOptimizer:
    """Main strategy optimizer combining GA and RL"""
    
    def __init__(self):
        self.ga = GeneticAlgorithm(population_size=50, elite_count=5)
        self.backtest = BacktestEngine()
        self.rl = ReinforcementLearner()
        self.current_strategy: Optional[TradingStrategy] = None
        self.optimization_history: List[Dict] = []
        self.logger = logging.getLogger('KRAKEN-OPT')
    
    def optimize(self, generations: int = 50) -> TradingStrategy:
        """Run full optimization cycle"""
        self.logger.info(f"🧬 Starting optimization: {generations} generations")
        
        best = self.ga.run(
            fitness_func=self.backtest.calculate_fitness,
            generations=generations
        )
        
        self.current_strategy = best
        
        self.optimization_history.append({
            'timestamp': time.time(),
            'best_fitness': best.fitness,
            'strategy': best.to_dict()
        })
        
        self.logger.info(f"🏆 Optimization complete: fitness={best.fitness:.4f}")
        
        return best
    
    def adapt_to_market(self, market_data: Dict) -> TradingStrategy:
        """Use RL to adapt strategy to current market"""
        if not self.current_strategy:
            self.current_strategy = StrategyFactory.create_default_strategy()
        
        state = self.rl.get_state(market_data)
        action = self.rl.get_action(state)
        
        adapted = self.rl.adjust_strategy(self.current_strategy, action)
        
        self.logger.debug(f"🧠 RL adaptation: {state} -> {action}")
        
        return adapted
    
    def record_outcome(self, market_data: Dict, next_market_data: Dict, 
                       profit: float):
        """Record trade outcome for RL learning"""
        state = self.rl.get_state(market_data)
        next_state = self.rl.get_state(next_market_data)
        action = self.rl.get_action(state, epsilon=0)
        
        reward = profit / 10
        
        self.rl.update(state, action, reward, next_state)
    
    def save(self, path: str = "kraken_ultra_data/optimizer_state.json"):
        """Save optimizer state"""
        state = {
            'current_strategy': self.current_strategy.to_dict() if self.current_strategy else None,
            'generation': self.ga.generation,
            'history': self.optimization_history[-100:]
        }
        
        with open(path, 'w') as f:
            json.dump(state, f)
        
        self.rl.save()
    
    def load(self, path: str = "kraken_ultra_data/optimizer_state.json"):
        """Load optimizer state"""
        try:
            with open(path, 'r') as f:
                state = json.load(f)
            
            if state.get('current_strategy'):
                self.current_strategy = TradingStrategy.from_dict(
                    state['current_strategy'],
                    StrategyFactory.GENE_DEFINITIONS
                )
            
            self.ga.generation = state.get('generation', 0)
            self.optimization_history = state.get('history', [])
            
            self.rl.load()
            
            self.logger.info("📂 Optimizer state loaded")
            
        except FileNotFoundError:
            self.logger.info("No saved optimizer state found")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    optimizer = StrategyOptimizer()
    
    best_strategy = optimizer.optimize(generations=10)
    
    print(f"\n🏆 Best Strategy Found:")
    print(f"   Fitness: {best_strategy.fitness:.4f}")
    print(f"   Win Rate: {best_strategy.win_rate:.2%}")
    print(f"   Profit: ${best_strategy.total_profit:.2f}")
    print(f"   Sharpe: {best_strategy.sharpe_ratio:.2f}")
    print(f"\n📊 Strategy Parameters:")
    for name, gene in best_strategy.genes.items():
        print(f"   {name}: {gene.value:.4f}")
