"""
QUANTUM TRADER — Risk & Position Manager
=========================================
Zarządza wszystkimi otwartymi pozycjami:
- Auto-close przy 1% zysku netto
- Trailing stop
- Force-close po time limicie
- Dzienny limit strat
- Max pozycji
- Kalkulacja rozmiaru pozycji (Kelly Criterion)
"""

import time
import logging
import asyncio
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from collections import deque
import json
import os

from exchange.connector import ExchangeManager, Position, OrderResult
from config.settings import capital as cap_cfg, profit as prf_cfg

logger = logging.getLogger("quantum.risk")


# ─── ZARZĄDZANIE POZYCJĄ ─────────────────────────────────────────────────────

class TrailingStopManager:
    """Zarządza trailing stopami."""
    
    def __init__(self):
        self.high_watermarks: Dict[str, float] = {}  # symbol -> best price reached
    
    def update(self, pos: Position) -> Optional[float]:
        """
        Aktualizuje trailing stop.
        Zwraca nowy stop_loss jeśli powinien być zaktualizowany, else None.
        """
        key = f"{pos.exchange}:{pos.symbol}:{pos.order_id}"
        cur = pos.current_price
        
        if pos.side == "long":
            prev_high = self.high_watermarks.get(key, pos.entry_price)
            if cur > prev_high:
                self.high_watermarks[key] = cur
                new_sl = cur * (1 - pos.trailing_pct / 100)
                if new_sl > pos.stop_loss:
                    return new_sl
        else:
            prev_low = self.high_watermarks.get(key, pos.entry_price)
            if cur < prev_low:
                self.high_watermarks[key] = cur
                new_sl = cur * (1 + pos.trailing_pct / 100)
                if new_sl < pos.stop_loss:
                    return new_sl
        return None
    
    def should_activate(self, pos: Position) -> bool:
        """Trailing aktywuje się po minimalnym zysku."""
        trigger = prf_cfg.trailing_trigger_pct
        if pos.side == "long":
            return pos.current_price >= pos.entry_price * (1 + trigger / 100)
        else:
            return pos.current_price <= pos.entry_price * (1 - trigger / 100)
    
    def cleanup(self, order_id: str):
        keys_to_del = [k for k in self.high_watermarks if order_id in k]
        for k in keys_to_del:
            del self.high_watermarks[k]


# ─── KALKULACJA ROZMIARU POZYCJI ─────────────────────────────────────────────

class PositionSizer:
    """
    Kelly Criterion + ograniczenia ryzyka.
    """
    
    def __init__(self):
        self.win_rate_history: deque = deque(maxlen=100)
        self.avg_win_pct_history: deque = deque(maxlen=100)
        self.avg_loss_pct_history: deque = deque(maxlen=100)
    
    def record_trade(self, was_win: bool, pnl_pct: float):
        self.win_rate_history.append(1 if was_win else 0)
        if was_win:
            self.avg_win_pct_history.append(abs(pnl_pct))
        else:
            self.avg_loss_pct_history.append(abs(pnl_pct))
    
    @property
    def win_rate(self) -> float:
        if not self.win_rate_history:
            return 0.55  # optymistyczny default
        return sum(self.win_rate_history) / len(self.win_rate_history)
    
    @property
    def avg_win(self) -> float:
        if not self.avg_win_pct_history:
            return prf_cfg.target_profit_pct
        return sum(self.avg_win_pct_history) / len(self.avg_win_pct_history)
    
    @property
    def avg_loss(self) -> float:
        if not self.avg_loss_pct_history:
            return prf_cfg.stop_loss_pct
        return sum(self.avg_loss_pct_history) / len(self.avg_loss_pct_history)
    
    def kelly_fraction(self) -> float:
        """Kelly Criterion: f* = W - (1-W)/R."""
        w = self.win_rate
        r = self.avg_win / max(self.avg_loss, 0.01)
        kelly = w - (1 - w) / r
        # Używamy 1/4 Kelly dla bezpieczeństwa
        return max(0.01, min(0.25, kelly * 0.25))
    
    def compute_size(
        self,
        total_capital: float,
        current_open_positions: int,
        confidence: float,
        volatility_adj: float = 1.0,
    ) -> float:
        """
        Zwraca rozmiar pozycji w USD.
        """
        max_positions = cap_cfg.max_concurrent_positions
        if current_open_positions >= max_positions:
            return 0.0
        
        kelly = self.kelly_fraction()
        
        # Bazowy rozmiar na pozycję
        base_size = total_capital * kelly
        
        # Koryguj pewnością sygnału
        confidence_mult = 0.5 + confidence * 0.5  # [0.5, 1.0]
        
        # Koryguj volatility (mniejsza pozycja przy wysokiej vol)
        vol_mult = 1.0 / max(volatility_adj, 1.0)
        
        size = base_size * confidence_mult * vol_mult
        
        # Limity
        size = max(cap_cfg.min_trade_usd, min(cap_cfg.max_trade_usd, size))
        
        # Nie angażuj więcej niż X% kapitału w jedną pozycję
        size = min(size, total_capital * cap_cfg.max_position_size_pct)
        
        return round(size, 2)


# ─── DZIENNIK TRANSAKCJI ─────────────────────────────────────────────────────

@dataclass
class TradeRecord:
    symbol: str
    exchange: str
    direction: str
    entry_price: float
    exit_price: float
    quantity: float
    pnl_usd: float
    pnl_pct: float
    fees_paid: float
    duration_min: float
    exit_reason: str  # "TP" | "SL" | "TRAILING" | "TIMEOUT" | "MANUAL"
    signal_confidence: float
    signal_sources: List[str]
    timestamp: float = field(default_factory=time.time)
    
    def to_dict(self) -> Dict:
        return {
            "symbol": self.symbol, "exchange": self.exchange,
            "direction": self.direction, "entry": self.entry_price,
            "exit": self.exit_price, "qty": self.quantity,
            "pnl_usd": round(self.pnl_usd, 4), "pnl_pct": round(self.pnl_pct, 4),
            "fees": round(self.fees_paid, 6), "duration_min": round(self.duration_min, 1),
            "exit_reason": self.exit_reason, "confidence": self.signal_confidence,
            "sources": self.signal_sources, "ts": self.timestamp,
        }


class TradeJournal:
    """Zapisuje i analizuje wszystkie transakcje."""
    
    def __init__(self, log_path: str = "logs/trades.json"):
        self.log_path = log_path
        self.records: List[TradeRecord] = []
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        self._load()
    
    def _load(self):
        try:
            if os.path.exists(self.log_path):
                with open(self.log_path) as f:
                    data = json.load(f)
                    # Minimal load for stats
                    self.records = []  # Keep only in-memory last session
        except Exception:
            pass
    
    def record(self, trade: TradeRecord):
        self.records.append(trade)
        self._append_to_file(trade)
    
    def _append_to_file(self, trade: TradeRecord):
        try:
            existing = []
            if os.path.exists(self.log_path):
                with open(self.log_path) as f:
                    try:
                        existing = json.load(f)
                    except Exception:
                        existing = []
            existing.append(trade.to_dict())
            with open(self.log_path, "w") as f:
                json.dump(existing[-10000:], f, indent=2)  # max 10k records
        except Exception as e:
            logger.error(f"Failed to write trade log: {e}")
    
    def get_daily_stats(self) -> Dict:
        cutoff = time.time() - 86400
        today = [r for r in self.records if r.timestamp > cutoff]
        if not today:
            return {"trades": 0, "win_rate": 0, "pnl_usd": 0, "pnl_pct": 0, "fees": 0}
        
        wins = [r for r in today if r.pnl_usd > 0]
        return {
            "trades":    len(today),
            "wins":      len(wins),
            "losses":    len(today) - len(wins),
            "win_rate":  round(len(wins) / len(today) * 100, 1),
            "pnl_usd":   round(sum(r.pnl_usd for r in today), 2),
            "pnl_pct":   round(sum(r.pnl_pct for r in today), 2),
            "fees":      round(sum(r.fees_paid for r in today), 4),
            "avg_duration_min": round(sum(r.duration_min for r in today) / len(today), 1),
            "best_trade":  round(max(r.pnl_pct for r in today), 3),
            "worst_trade": round(min(r.pnl_pct for r in today), 3),
        }


# ─── MANAGER POZYCJI ─────────────────────────────────────────────────────────

class PositionManager:
    """
    Centralny zarządca wszystkich otwartych pozycji.
    Monitoruje ceny, zarządza TP/SL, zamyka pozycje automatycznie.
    """
    
    def __init__(self, exchange_manager: ExchangeManager):
        self.exchange   = exchange_manager
        self.positions: Dict[str, Position] = {}  # key: symbol+exchange
        self.trailing   = TrailingStopManager()
        self.sizer      = PositionSizer()
        self.journal    = TradeJournal()
        self._lock      = asyncio.Lock()
        self._daily_pnl = 0.0
        self._day_start = time.time()
        
        # Fee rates per exchange
        self.fee_rates = {
            "binance": 0.001,
            "bybit":   0.0006,
            "okx":     0.0008,
        }
    
    @property
    def open_count(self) -> int:
        return len(self.positions)
    
    @property
    def daily_pnl_pct(self) -> float:
        """Dzienny P&L jako % kapitału."""
        return self._daily_pnl
    
    def _pos_key(self, pos: Position) -> str:
        return f"{pos.exchange}:{pos.symbol}"
    
    def can_open_position(self, symbol: str) -> Tuple[bool, str]:
        """Sprawdza czy można otworzyć nową pozycję."""
        # Max pozycji
        if self.open_count >= cap_cfg.max_concurrent_positions:
            return False, f"Max pozycji ({cap_cfg.max_concurrent_positions}) osiągnięte"
        
        # Dzienny limit strat
        if self._daily_pnl < -prf_cfg.max_daily_loss_pct:
            return False, f"Dzienny limit strat ({prf_cfg.max_daily_loss_pct}%) osiągnięty"
        
        # Symbol nie ma otwartej pozycji
        for key in self.positions:
            if symbol in key:
                return False, f"Pozycja na {symbol} już otwarta"
        
        return True, "OK"
    
    def calculate_fee(self, exchange: str, quantity: float, price: float) -> float:
        rate = self.fee_rates.get(exchange, 0.001)
        return quantity * price * rate
    
    async def open_position(
        self,
        symbol: str,
        direction: str,
        confidence: float,
        take_profit: float,
        stop_loss: float,
        signal_sources: List[str],
        total_capital: float,
    ) -> Optional[Position]:
        """Otwiera nową pozycję."""
        
        ok, reason = self.can_open_position(symbol)
        if not ok:
            logger.debug(f"Nie można otworzyć pozycji {symbol}: {reason}")
            return None
        
        # Oblicz rozmiar
        size_usd = self.sizer.compute_size(
            total_capital=total_capital,
            current_open_positions=self.open_count,
            confidence=confidence,
        )
        
        if size_usd < cap_cfg.min_trade_usd:
            logger.debug(f"Rozmiar pozycji za mały: ${size_usd:.2f}")
            return None
        
        leverage = cap_cfg.default_leverage
        
        async with self._lock:
            pos = await self.exchange.execute_entry(
                symbol=symbol,
                direction=direction,
                size_usd=size_usd,
                leverage=leverage,
                take_profit=take_profit,
                stop_loss=stop_loss,
            )
            
            if pos:
                key = self._pos_key(pos)
                self.positions[key] = pos
                logger.info(
                    f"📈 [{direction}] {symbol} | Rozmiar: ${size_usd:.2f} | "
                    f"Entry: {pos.entry_price:.4f} | TP: {take_profit:.4f} | SL: {stop_loss:.4f}"
                )
                return pos
        
        return None
    
    async def close_position(self, pos: Position, reason: str) -> Optional[TradeRecord]:
        """Zamyka pozycję i zapisuje wynik."""
        key = self._pos_key(pos)
        
        order = await self.exchange.close_position(pos)
        if order is None:
            return None
        
        async with self._lock:
            if key in self.positions:
                del self.positions[key]
        
        # Oblicz PnL
        exit_price = order.price if order.price > 0 else pos.current_price
        if pos.side == "long":
            gross_pnl_pct = (exit_price - pos.entry_price) / pos.entry_price * 100 * pos.leverage
        else:
            gross_pnl_pct = (pos.entry_price - exit_price) / pos.entry_price * 100 * pos.leverage
        
        entry_fee = self.calculate_fee(pos.exchange, pos.quantity, pos.entry_price)
        exit_fee  = self.calculate_fee(pos.exchange, pos.quantity, exit_price)
        total_fee = entry_fee + exit_fee
        fee_pct   = total_fee / (pos.quantity * pos.entry_price) * 100
        net_pnl_pct = gross_pnl_pct - fee_pct * pos.leverage
        pnl_usd   = pos.quantity * pos.entry_price * gross_pnl_pct / 100 - total_fee
        
        trade = TradeRecord(
            symbol=pos.symbol,
            exchange=pos.exchange,
            direction="long" if pos.side == "long" else "short",
            entry_price=pos.entry_price,
            exit_price=exit_price,
            quantity=pos.quantity,
            pnl_usd=pnl_usd,
            pnl_pct=net_pnl_pct,
            fees_paid=total_fee,
            duration_min=pos.age_minutes,
            exit_reason=reason,
            signal_confidence=0.0,
            signal_sources=[],
        )
        
        self.journal.record(trade)
        self.sizer.record_trade(net_pnl_pct > 0, net_pnl_pct)
        self._daily_pnl += net_pnl_pct / 100  # przybliżenie
        self.trailing.cleanup(pos.order_id)
        
        emoji = "💰" if net_pnl_pct > 0 else "💸"
        logger.info(
            f"{emoji} [{reason}] {pos.symbol} | PnL: {net_pnl_pct:.3f}% (${pnl_usd:.2f}) | "
            f"Czas: {pos.age_minutes:.1f}min | Fees: ${total_fee:.4f}"
        )
        return trade
    
    async def monitor_positions(self) -> None:
        """
        Główna pętla monitorowania pozycji.
        Wywołuj co kilka sekund.
        """
        if not self.positions:
            return
        
        positions = list(self.positions.values())
        
        # Aktualizuj ceny
        await self.exchange.update_position_prices(positions)
        
        to_close = []
        
        for pos in positions:
            pnl = pos.pnl_pct
            age = pos.age_minutes
            
            # ── TAKE PROFIT (1% netto) ─────────────────────────────────
            target_pct = prf_cfg.target_profit_pct
            if pnl >= target_pct:
                to_close.append((pos, "TP"))
                continue
            
            # ── STOP LOSS ──────────────────────────────────────────────
            if pnl <= -prf_cfg.stop_loss_pct:
                to_close.append((pos, "SL"))
                continue
            
            # ── TRAILING STOP ──────────────────────────────────────────
            if pos.trailing_stop and self.trailing.should_activate(pos):
                new_sl = self.trailing.update(pos)
                if new_sl is not None:
                    pos.stop_loss = new_sl
                    # Sprawdź czy trailing stop uderzył
                    if pos.side == "long" and pos.current_price < new_sl:
                        to_close.append((pos, "TRAILING"))
                        continue
                    elif pos.side == "short" and pos.current_price > new_sl:
                        to_close.append((pos, "TRAILING"))
                        continue
            
            # ── TIMEOUT ────────────────────────────────────────────────
            if age > prf_cfg.max_position_duration_min:
                to_close.append((pos, "TIMEOUT"))
                continue
        
        # Zamknij pozycje
        for pos, reason in to_close:
            await self.close_position(pos, reason)
        
        # Reset dziennego PnL po północy
        if time.time() - self._day_start > 86400:
            self._daily_pnl = 0.0
            self._day_start = time.time()
    
    def get_stats(self) -> Dict:
        """Zwraca statystyki bieżące."""
        daily = self.journal.get_daily_stats()
        open_pnl = sum(p.pnl_pct for p in self.positions.values())
        return {
            "open_positions": self.open_count,
            "open_pnl_pct": round(open_pnl, 3),
            "daily": daily,
            "win_rate_rolling": round(self.sizer.win_rate * 100, 1),
            "kelly_fraction":   round(self.sizer.kelly_fraction() * 100, 2),
            "daily_pnl_pct":    round(self._daily_pnl * 100, 3),
            "trading_allowed":  self._daily_pnl > -prf_cfg.max_daily_loss_pct / 100,
        }
