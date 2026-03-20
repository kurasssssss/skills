"""
████████████████████████████████████████████████████████████████████████████████
█                                                                              █
█  ★ KR √¡\ K - ADVANCED TRADING MODULE                                       █
█  Maximum Profit & Minimum Risk Trading Strategies                           █
█                                                                              █
████████████████████████████████████████████████████████████████████████████████
"""

import numpy as np
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from collections import deque
from datetime import datetime
import time

logger = logging.getLogger('KRAKEN-ADVANCED')


@dataclass
class MarketRegime:
    """Market regime classification"""
    regime: str  # 'trending_up', 'trending_down', 'ranging', 'volatile', 'calm'
    strength: float  # 0-1
    confidence: float  # 0-1
    recommended_strategy: str


class MultiTimeframeAnalyzer:
    """Analyze price action across multiple timeframes for confluence"""
    
    def __init__(self, pair: str):
        self.pair = pair
        self.timeframes = {
            '1m': deque(maxlen=120),   # 2 hours of 1-minute data
            '5m': deque(maxlen=100),   # 8+ hours of 5-minute data
            '15m': deque(maxlen=100),  # 25 hours of 15-minute data
            '1h': deque(maxlen=100),   # 4+ days of hourly data
        }
        self.last_aggregation = {tf: 0 for tf in self.timeframes}
        self.aggregation_periods = {'1m': 60, '5m': 300, '15m': 900, '1h': 3600}
        self.tick_prices = deque(maxlen=3600)  # Last hour of tick data
        
    def update(self, price: float, timestamp: float = None):
        """Update with new price tick"""
        timestamp = timestamp or time.time()
        self.tick_prices.append((timestamp, price))
        
        for tf, period in self.aggregation_periods.items():
            if timestamp - self.last_aggregation[tf] >= period:
                if len(self.tick_prices) > 0:
                    tf_prices = [p for t, p in self.tick_prices if t >= timestamp - period]
                    if tf_prices:
                        ohlc = {
                            'open': tf_prices[0],
                            'high': max(tf_prices),
                            'low': min(tf_prices),
                            'close': tf_prices[-1],
                            'timestamp': timestamp
                        }
                        self.timeframes[tf].append(ohlc)
                        self.last_aggregation[tf] = timestamp
    
    def get_trend(self, timeframe: str) -> Tuple[str, float]:
        """Get trend direction and strength for a timeframe"""
        data = list(self.timeframes[timeframe])
        if len(data) < 20:
            return 'neutral', 0.0
        
        closes = [d['close'] for d in data[-20:]]
        
        ema_fast = self._ema(closes, 8)
        ema_slow = self._ema(closes, 21)
        
        if ema_fast > ema_slow:
            direction = 'up'
            strength = min((ema_fast - ema_slow) / ema_slow * 100, 1.0)
        elif ema_fast < ema_slow:
            direction = 'down'
            strength = min((ema_slow - ema_fast) / ema_slow * 100, 1.0)
        else:
            direction = 'neutral'
            strength = 0.0
        
        return direction, strength
    
    def get_confluence(self) -> Dict:
        """Get multi-timeframe confluence signal"""
        signals = {}
        weights = {'1m': 1, '5m': 2, '15m': 3, '1h': 4}
        
        total_weight = 0
        bullish_weight = 0
        bearish_weight = 0
        
        for tf, weight in weights.items():
            direction, strength = self.get_trend(tf)
            signals[tf] = {'direction': direction, 'strength': strength}
            
            if direction == 'up':
                bullish_weight += weight * strength
            elif direction == 'down':
                bearish_weight += weight * strength
            
            total_weight += weight
        
        if total_weight == 0:
            return {'signal': 'neutral', 'confidence': 0, 'timeframes': signals}
        
        bullish_score = bullish_weight / total_weight
        bearish_score = bearish_weight / total_weight
        
        if bullish_score > bearish_score + 0.2:
            signal = 'buy'
            confidence = min(bullish_score, 1.0)
        elif bearish_score > bullish_score + 0.2:
            signal = 'sell'
            confidence = min(bearish_score, 1.0)
        else:
            signal = 'neutral'
            confidence = 0.0
        
        return {
            'signal': signal,
            'confidence': confidence,
            'bullish_score': bullish_score,
            'bearish_score': bearish_score,
            'timeframes': signals
        }
    
    def _ema(self, prices: List[float], period: int) -> float:
        """Calculate EMA"""
        if len(prices) < period:
            return prices[-1] if prices else 0
        
        multiplier = 2 / (period + 1)
        ema = prices[0]
        for price in prices[1:]:
            ema = (price * multiplier) + (ema * (1 - multiplier))
        return ema


class MarketRegimeDetector:
    """Detect current market regime for strategy adaptation"""
    
    def __init__(self):
        self.price_history = deque(maxlen=500)
        self.volatility_history = deque(maxlen=100)
        self.current_regime = None
    
    def update(self, price: float):
        """Update with new price"""
        self.price_history.append(price)
        
        if len(self.price_history) >= 20:
            returns = np.diff(list(self.price_history)[-20:])
            volatility = np.std(returns) / np.mean(list(self.price_history)[-20:]) * 100
            self.volatility_history.append(volatility)
    
    def detect_regime(self) -> MarketRegime:
        """Detect current market regime"""
        if len(self.price_history) < 50:
            return MarketRegime('unknown', 0, 0, 'wait')
        
        prices = np.array(list(self.price_history))
        
        ema_20 = self._ema(prices, 20)
        ema_50 = self._ema(prices, 50)
        
        returns = np.diff(prices[-50:])
        volatility = np.std(returns) / np.mean(prices[-50:]) * 100
        avg_volatility = np.mean(list(self.volatility_history)) if self.volatility_history else volatility
        
        trend_strength = (ema_20[-1] - ema_50[-1]) / ema_50[-1] * 100
        
        price_range = (max(prices[-20:]) - min(prices[-20:])) / np.mean(prices[-20:]) * 100
        
        if volatility > avg_volatility * 1.5:
            regime = 'volatile'
            strategy = 'reduce_size'
            strength = min(volatility / avg_volatility, 2.0) / 2.0
        elif volatility < avg_volatility * 0.5:
            regime = 'calm'
            strategy = 'breakout_watch'
            strength = 1 - volatility / avg_volatility
        elif abs(trend_strength) > 0.5:
            if trend_strength > 0:
                regime = 'trending_up'
                strategy = 'trend_follow_long'
            else:
                regime = 'trending_down'
                strategy = 'trend_follow_short'
            strength = min(abs(trend_strength), 2.0) / 2.0
        else:
            regime = 'ranging'
            strategy = 'mean_reversion'
            strength = 1 - abs(trend_strength) / 0.5
        
        confidence = 0.8 if len(self.price_history) >= 200 else 0.5
        
        self.current_regime = MarketRegime(regime, strength, confidence, strategy)
        return self.current_regime
    
    def _ema(self, prices: np.ndarray, period: int) -> np.ndarray:
        """Calculate EMA series"""
        multiplier = 2 / (period + 1)
        ema = np.zeros(len(prices))
        ema[0] = prices[0]
        for i in range(1, len(prices)):
            ema[i] = (prices[i] * multiplier) + (ema[i-1] * (1 - multiplier))
        return ema


class KellyCriterion:
    """Kelly Criterion for optimal position sizing"""
    
    def __init__(self):
        self.wins = deque(maxlen=100)
        self.losses = deque(maxlen=100)
        self.win_amounts = deque(maxlen=100)
        self.loss_amounts = deque(maxlen=100)
    
    def record_trade(self, pnl: float):
        """Record trade result"""
        if pnl > 0:
            self.wins.append(1)
            self.win_amounts.append(pnl)
        else:
            self.losses.append(1)
            self.loss_amounts.append(abs(pnl))
    
    def calculate_kelly(self) -> float:
        """Calculate Kelly fraction"""
        total_trades = len(self.wins) + len(self.losses)
        if total_trades < 10:
            return 0.02  # Default 2% until enough data
        
        win_rate = len(self.wins) / total_trades
        avg_win = np.mean(list(self.win_amounts)) if self.win_amounts else 1
        avg_loss = np.mean(list(self.loss_amounts)) if self.loss_amounts else 1
        
        if avg_loss == 0:
            return 0.02
        
        win_loss_ratio = avg_win / avg_loss
        
        kelly = win_rate - ((1 - win_rate) / win_loss_ratio)
        
        kelly = max(0, min(kelly * 0.25, 0.1))  # Quarter Kelly, max 10%
        
        return kelly
    
    def get_position_size(self, capital: float, price: float) -> float:
        """Get optimal position size in units"""
        kelly = self.calculate_kelly()
        position_value = capital * kelly
        return position_value / price


class OrderFlowAnalyzer:
    """Analyze order flow for whale detection and market manipulation"""
    
    def __init__(self, pair: str):
        self.pair = pair
        self.order_imbalance_history = deque(maxlen=100)
        self.large_orders = deque(maxlen=50)
        self.cumulative_delta = 0
        self.delta_history = deque(maxlen=100)
    
    def update(self, bids: List[Tuple[float, float]], asks: List[Tuple[float, float]]):
        """Update with orderbook data"""
        if not bids or not asks:
            return
        
        bid_volume = sum(b[1] for b in bids[:10])
        ask_volume = sum(a[1] for a in asks[:10])
        
        total_volume = bid_volume + ask_volume
        if total_volume > 0:
            imbalance = (bid_volume - ask_volume) / total_volume
            self.order_imbalance_history.append(imbalance)
        
        avg_bid_size = np.mean([b[1] for b in bids[:10]]) if bids else 0
        avg_ask_size = np.mean([a[1] for a in asks[:10]]) if asks else 0
        
        for bid in bids[:10]:
            if bid[1] > avg_bid_size * 5:  # 5x average = large order
                self.large_orders.append(('bid', bid[0], bid[1], time.time()))
        
        for ask in asks[:10]:
            if ask[1] > avg_ask_size * 5:
                self.large_orders.append(('ask', ask[0], ask[1], time.time()))
    
    def update_delta(self, price_change: float, volume: float):
        """Update cumulative volume delta"""
        if price_change > 0:
            self.cumulative_delta += volume
        elif price_change < 0:
            self.cumulative_delta -= volume
        
        self.delta_history.append(self.cumulative_delta)
    
    def get_signal(self) -> Tuple[str, float]:
        """Get order flow signal"""
        if len(self.order_imbalance_history) < 10:
            return 'neutral', 0.0
        
        recent_imbalance = list(self.order_imbalance_history)[-10:]
        avg_imbalance = np.mean(recent_imbalance)
        
        recent_large = [o for o in self.large_orders if time.time() - o[3] < 300]  # Last 5 min
        bid_walls = [o for o in recent_large if o[0] == 'bid']
        ask_walls = [o for o in recent_large if o[0] == 'ask']
        
        delta_trend = 0
        if len(self.delta_history) >= 10:
            delta_change = self.delta_history[-1] - self.delta_history[-10]
            delta_trend = 1 if delta_change > 0 else -1 if delta_change < 0 else 0
        
        score = avg_imbalance * 0.5 + delta_trend * 0.3
        
        if len(bid_walls) > len(ask_walls) * 2:
            score += 0.2
        elif len(ask_walls) > len(bid_walls) * 2:
            score -= 0.2
        
        if score > 0.3:
            return 'buy', min(abs(score), 1.0)
        elif score < -0.3:
            return 'sell', min(abs(score), 1.0)
        else:
            return 'neutral', 0.0
    
    def detect_whale_activity(self) -> Dict:
        """Detect potential whale activity"""
        recent_large = [o for o in self.large_orders if time.time() - o[3] < 300]
        
        return {
            'large_bid_orders': len([o for o in recent_large if o[0] == 'bid']),
            'large_ask_orders': len([o for o in recent_large if o[0] == 'ask']),
            'cumulative_delta': self.cumulative_delta,
            'whale_detected': len(recent_large) >= 3
        }


class ManipulationDetector:
    """Detect potential market manipulation patterns"""
    
    def __init__(self, pair: str):
        self.pair = pair
        self.price_history = deque(maxlen=500)
        self.volume_history = deque(maxlen=500)
        self.orderbook_snapshots = deque(maxlen=60)
        self.alerts = deque(maxlen=20)
    
    def update(self, price: float, volume: float, bids: List, asks: List):
        """Update with market data"""
        self.price_history.append(price)
        self.volume_history.append(volume)
        self.orderbook_snapshots.append({
            'bids': bids[:20] if bids else [],
            'asks': asks[:20] if asks else [],
            'timestamp': time.time()
        })
    
    def detect_spoofing(self) -> bool:
        """Detect order spoofing (large orders that disappear)"""
        if len(self.orderbook_snapshots) < 5:
            return False
        
        snapshots = list(self.orderbook_snapshots)[-5:]
        
        for i in range(len(snapshots) - 1):
            prev_bids = {b[0]: b[1] for b in snapshots[i]['bids'][:10]}
            curr_bids = {b[0]: b[1] for b in snapshots[i+1]['bids'][:10]}
            
            for price, size in prev_bids.items():
                avg_size = np.mean([b[1] for b in snapshots[i]['bids'][:10]]) if snapshots[i]['bids'] else 1
                if size > avg_size * 5 and price not in curr_bids:
                    self.alerts.append({
                        'type': 'spoofing_bid',
                        'price': price,
                        'size': size,
                        'timestamp': time.time()
                    })
                    return True
        
        return False
    
    def detect_pump_pattern(self) -> bool:
        """Detect potential pump patterns"""
        if len(self.price_history) < 60:
            return False
        
        prices = list(self.price_history)[-60:]
        volumes = list(self.volume_history)[-60:]
        
        price_change = (prices[-1] - prices[0]) / prices[0] * 100
        avg_volume_old = np.mean(volumes[:30])
        avg_volume_new = np.mean(volumes[30:])
        
        if price_change > 5 and avg_volume_new > avg_volume_old * 3:
            self.alerts.append({
                'type': 'pump_pattern',
                'price_change': price_change,
                'volume_increase': avg_volume_new / avg_volume_old,
                'timestamp': time.time()
            })
            return True
        
        return False
    
    def detect_dump_pattern(self) -> bool:
        """Detect potential dump patterns"""
        if len(self.price_history) < 60:
            return False
        
        prices = list(self.price_history)[-60:]
        volumes = list(self.volume_history)[-60:]
        
        price_change = (prices[-1] - prices[0]) / prices[0] * 100
        avg_volume_old = np.mean(volumes[:30])
        avg_volume_new = np.mean(volumes[30:])
        
        if price_change < -5 and avg_volume_new > avg_volume_old * 3:
            self.alerts.append({
                'type': 'dump_pattern',
                'price_change': price_change,
                'volume_increase': avg_volume_new / avg_volume_old,
                'timestamp': time.time()
            })
            return True
        
        return False
    
    def is_safe_to_trade(self) -> Tuple[bool, str]:
        """Check if it's safe to trade"""
        spoofing = self.detect_spoofing()
        pump = self.detect_pump_pattern()
        dump = self.detect_dump_pattern()
        
        if spoofing:
            return False, "Spoofing detected - order book manipulation"
        if pump:
            return False, "Pump pattern detected - high risk"
        if dump:
            return False, "Dump pattern detected - high risk"
        
        return True, "Market conditions normal"


class SmartEntryExit:
    """Smart entry and exit strategies for maximum profit"""
    
    def __init__(self, pair: str):
        self.pair = pair
        self.support_levels = []
        self.resistance_levels = []
        self.price_history = deque(maxlen=500)
        
    def update(self, price: float):
        """Update with new price"""
        self.price_history.append(price)
        
        if len(self.price_history) >= 100 and len(self.price_history) % 50 == 0:
            self._calculate_levels()
    
    def _calculate_levels(self):
        """Calculate support and resistance levels"""
        prices = np.array(list(self.price_history))
        
        local_mins = []
        local_maxs = []
        
        for i in range(2, len(prices) - 2):
            if prices[i] < prices[i-1] and prices[i] < prices[i-2] and \
               prices[i] < prices[i+1] and prices[i] < prices[i+2]:
                local_mins.append(prices[i])
            
            if prices[i] > prices[i-1] and prices[i] > prices[i-2] and \
               prices[i] > prices[i+1] and prices[i] > prices[i+2]:
                local_maxs.append(prices[i])
        
        self.support_levels = sorted(set([round(p, 2) for p in local_mins]))[-5:]
        self.resistance_levels = sorted(set([round(p, 2) for p in local_maxs]))[:5]
    
    def get_optimal_entry(self, side: str, current_price: float) -> Dict:
        """Get optimal entry point"""
        if side == 'buy':
            nearby_support = [s for s in self.support_levels if s < current_price * 1.01]
            if nearby_support:
                optimal_entry = max(nearby_support)
                distance = (current_price - optimal_entry) / current_price * 100
                
                if distance < 0.5:
                    return {
                        'entry_now': True,
                        'reason': 'Price near support',
                        'support': optimal_entry
                    }
                else:
                    return {
                        'entry_now': False,
                        'wait_for': optimal_entry,
                        'reason': f'Wait for support at {optimal_entry:.2f}'
                    }
        else:
            nearby_resistance = [r for r in self.resistance_levels if r > current_price * 0.99]
            if nearby_resistance:
                optimal_entry = min(nearby_resistance)
                distance = (optimal_entry - current_price) / current_price * 100
                
                if distance < 0.5:
                    return {
                        'entry_now': True,
                        'reason': 'Price near resistance',
                        'resistance': optimal_entry
                    }
                else:
                    return {
                        'entry_now': False,
                        'wait_for': optimal_entry,
                        'reason': f'Wait for resistance at {optimal_entry:.2f}'
                    }
        
        return {'entry_now': True, 'reason': 'No clear level'}
    
    def calculate_scaled_entries(self, side: str, total_size: float, current_price: float, num_orders: int = 3) -> List[Dict]:
        """Calculate scaled entry orders"""
        orders = []
        
        if side == 'buy':
            levels = self.support_levels[-num_orders:] if self.support_levels else []
            if not levels:
                levels = [current_price * (1 - 0.002 * i) for i in range(num_orders)]
        else:
            levels = self.resistance_levels[:num_orders] if self.resistance_levels else []
            if not levels:
                levels = [current_price * (1 + 0.002 * i) for i in range(num_orders)]
        
        weights = [0.5, 0.3, 0.2][:len(levels)]
        
        for i, (level, weight) in enumerate(zip(levels, weights)):
            orders.append({
                'price': level,
                'size': total_size * weight,
                'order_num': i + 1
            })
        
        return orders
    
    def calculate_take_profits(self, entry_price: float, side: str, num_targets: int = 3) -> List[Dict]:
        """Calculate multiple take profit levels"""
        targets = []
        
        if side == 'buy':
            levels = [r for r in self.resistance_levels if r > entry_price][:num_targets]
            if len(levels) < num_targets:
                for i in range(num_targets - len(levels)):
                    levels.append(entry_price * (1 + 0.01 * (i + 1)))
        else:
            levels = [s for s in self.support_levels if s < entry_price][-num_targets:]
            if len(levels) < num_targets:
                for i in range(num_targets - len(levels)):
                    levels.append(entry_price * (1 - 0.01 * (i + 1)))
        
        portions = [0.4, 0.35, 0.25][:len(levels)]
        
        for i, (level, portion) in enumerate(zip(levels, portions)):
            profit_pct = abs(level - entry_price) / entry_price * 100
            targets.append({
                'price': level,
                'portion': portion,
                'profit_pct': profit_pct,
                'target_num': i + 1
            })
        
        return targets


class AdvancedTradingEngine:
    """Main advanced trading engine combining all modules"""
    
    def __init__(self, pair: str):
        self.pair = pair
        self.logger = logging.getLogger(f'ADVANCED-{pair}')
        
        self.mtf_analyzer = MultiTimeframeAnalyzer(pair)
        self.regime_detector = MarketRegimeDetector()
        self.kelly = KellyCriterion()
        self.order_flow = OrderFlowAnalyzer(pair)
        self.manipulation = ManipulationDetector(pair)
        self.smart_entry = SmartEntryExit(pair)
        
        self.last_price = 0
    
    def update(self, price: float, volume: float, bids: List, asks: List):
        """Update all analyzers with new data"""
        timestamp = time.time()
        
        self.mtf_analyzer.update(price, timestamp)
        self.regime_detector.update(price)
        self.order_flow.update(bids, asks)
        self.smart_entry.update(price)
        
        if self.last_price > 0:
            price_change = price - self.last_price
            self.order_flow.update_delta(price_change, volume)
        
        self.manipulation.update(price, volume, bids, asks)
        self.last_price = price
    
    def record_trade_result(self, pnl: float):
        """Record trade result for Kelly calculation"""
        self.kelly.record_trade(pnl)
    
    def get_advanced_signal(self) -> Dict:
        """Get comprehensive trading signal with all factors"""
        
        safe, reason = self.manipulation.is_safe_to_trade()
        if not safe:
            return {
                'signal': 'hold',
                'confidence': 0,
                'reason': reason,
                'risk': 'high'
            }
        
        regime = self.regime_detector.detect_regime()
        
        mtf = self.mtf_analyzer.get_confluence()
        
        of_signal, of_confidence = self.order_flow.get_signal()
        
        signals = []
        weights = []
        
        if mtf['signal'] != 'neutral':
            signals.append(1 if mtf['signal'] == 'buy' else -1)
            weights.append(mtf['confidence'] * 2)  # MTF gets 2x weight
        
        if of_signal != 'neutral':
            signals.append(1 if of_signal == 'buy' else -1)
            weights.append(of_confidence * 1.5)  # Order flow gets 1.5x weight
        
        if not signals:
            return {
                'signal': 'hold',
                'confidence': 0,
                'reason': 'No clear signal',
                'regime': regime.regime
            }
        
        weighted_sum = sum(s * w for s, w in zip(signals, weights))
        total_weight = sum(weights)
        final_score = weighted_sum / total_weight if total_weight > 0 else 0
        
        if regime.regime == 'volatile':
            final_score *= 0.5
        elif regime.regime in ['trending_up', 'trending_down']:
            if (regime.regime == 'trending_up' and final_score > 0) or \
               (regime.regime == 'trending_down' and final_score < 0):
                final_score *= 1.2
        
        if final_score > 0.3:
            signal = 'buy'
        elif final_score < -0.3:
            signal = 'sell'
        else:
            signal = 'hold'
        
        kelly_fraction = self.kelly.calculate_kelly()
        
        return {
            'signal': signal,
            'confidence': min(abs(final_score), 1.0),
            'regime': regime.regime,
            'regime_strategy': regime.recommended_strategy,
            'mtf_confluence': mtf,
            'order_flow': of_signal,
            'kelly_fraction': kelly_fraction,
            'whale_activity': self.order_flow.detect_whale_activity(),
            'risk': 'high' if regime.regime == 'volatile' else 'normal'
        }
    
    def get_entry_plan(self, side: str, capital: float, current_price: float) -> Dict:
        """Get complete entry plan"""
        kelly_size = self.kelly.get_position_size(capital, current_price)
        optimal_entry = self.smart_entry.get_optimal_entry(side, current_price)
        scaled_entries = self.smart_entry.calculate_scaled_entries(side, kelly_size, current_price)
        take_profits = self.smart_entry.calculate_take_profits(current_price, side)
        
        regime = self.regime_detector.detect_regime()
        position_multiplier = 0.5 if regime.regime == 'volatile' else 1.0
        
        return {
            'side': side,
            'optimal_size': kelly_size * position_multiplier,
            'entry_strategy': optimal_entry,
            'scaled_entries': scaled_entries,
            'take_profits': take_profits,
            'risk_adjustment': position_multiplier
        }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    engine = AdvancedTradingEngine("PF_XBTUSD")
    
    base_price = 100000
    for i in range(200):
        price = base_price + np.random.normal(0, 100) + 10 * np.sin(i / 20)
        volume = np.random.uniform(100, 1000)
        
        bids = [(price - 10 - j, np.random.uniform(1, 10)) for j in range(20)]
        asks = [(price + 10 + j, np.random.uniform(1, 10)) for j in range(20)]
        
        engine.update(price, volume, bids, asks)
    
    signal = engine.get_advanced_signal()
    print(f"Signal: {signal['signal']} | Confidence: {signal['confidence']:.2%}")
    print(f"Regime: {signal['regime']} | Strategy: {signal['regime_strategy']}")
    
    if signal['signal'] != 'hold':
        plan = engine.get_entry_plan(signal['signal'], 10000, price)
        print(f"\nEntry Plan:")
        print(f"  Size: {plan['optimal_size']:.4f}")
        print(f"  Take Profits: {len(plan['take_profits'])} levels")
