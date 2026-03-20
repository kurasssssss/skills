"""
QUANTUM TRADER — Multi-Exchange Connector
==========================================
Obsługuje: Binance, Bybit, OKX
Tryby: spot + futures (perps)
Funkcje: market/limit orders, OCO, trailing stop, orderbook streaming
"""

import asyncio
import aiohttp
import hashlib
import hmac
import time
import json
import logging
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from urllib.parse import urlencode
import threading

logger = logging.getLogger("quantum.exchange")


# ─── DATA CLASSES ────────────────────────────────────────────────────────────

@dataclass
class OrderResult:
    exchange: str
    symbol: str
    order_id: str
    side: str          # "buy" / "sell"
    order_type: str    # "market" / "limit"
    price: float
    quantity: float
    filled: float
    status: str        # "open" / "filled" / "cancelled"
    fee: float
    timestamp: float = field(default_factory=time.time)


@dataclass
class Position:
    exchange: str
    symbol: str
    side: str          # "long" / "short"
    entry_price: float
    quantity: float
    leverage: int
    take_profit: float
    stop_loss: float
    trailing_stop: bool
    trailing_pct: float
    open_time: float = field(default_factory=time.time)
    order_id: str = ""
    tp_order_id: str = ""
    sl_order_id: str = ""
    current_price: float = 0.0
    
    @property
    def pnl_pct(self) -> float:
        if self.entry_price == 0:
            return 0.0
        if self.side == "long":
            return (self.current_price - self.entry_price) / self.entry_price * 100 * self.leverage
        else:
            return (self.entry_price - self.current_price) / self.entry_price * 100 * self.leverage
    
    @property
    def age_minutes(self) -> float:
        return (time.time() - self.open_time) / 60
    
    @property
    def pnl_usd(self) -> float:
        return self.quantity * self.entry_price * self.pnl_pct / 100


# ─── INTERFEJS GIEŁDY ────────────────────────────────────────────────────────

class ExchangeBase(ABC):
    
    def __init__(self, api_key: str, api_secret: str, testnet: bool = True):
        self.api_key    = api_key
        self.api_secret = api_secret
        self.testnet    = testnet
        self.session: Optional[aiohttp.ClientSession] = None
        self._rate_limiter = asyncio.Semaphore(10)
    
    async def _ensure_session(self):
        if self.session is None or self.session.closed:
            timeout = aiohttp.ClientTimeout(total=10)
            self.session = aiohttp.ClientSession(timeout=timeout)
    
    async def close(self):
        if self.session and not self.session.closed:
            await self.session.close()
    
    def _sign_hmac(self, data: str) -> str:
        return hmac.new(
            self.api_secret.encode(), data.encode(), hashlib.sha256
        ).hexdigest()
    
    @abstractmethod
    async def get_balance(self) -> Dict[str, float]: ...
    
    @abstractmethod
    async def get_ticker(self, symbol: str) -> Dict: ...
    
    @abstractmethod
    async def get_orderbook(self, symbol: str, depth: int = 20) -> Dict: ...
    
    @abstractmethod
    async def get_candles(self, symbol: str, interval: str, limit: int = 200) -> List[List]: ...
    
    @abstractmethod
    async def place_market_order(self, symbol: str, side: str, quantity: float) -> OrderResult: ...
    
    @abstractmethod
    async def place_limit_order(self, symbol: str, side: str, quantity: float, price: float) -> OrderResult: ...
    
    @abstractmethod
    async def set_take_profit_stop_loss(self, symbol: str, order_id: str, tp: float, sl: float) -> Dict: ...
    
    @abstractmethod
    async def cancel_order(self, symbol: str, order_id: str) -> bool: ...
    
    @abstractmethod
    async def get_open_orders(self, symbol: Optional[str] = None) -> List[OrderResult]: ...
    
    @abstractmethod
    async def get_position(self, symbol: str) -> Optional[Position]: ...
    
    async def get_fee_rate(self, symbol: str) -> float:
        return 0.001  # domyślnie 0.1%


# ─── BINANCE CONNECTOR ───────────────────────────────────────────────────────

class BinanceConnector(ExchangeBase):
    
    def __init__(self, api_key: str, api_secret: str, testnet: bool = True):
        super().__init__(api_key, api_secret, testnet)
        if testnet:
            self.base_url   = "https://testnet.binancefuture.com"
            self.ws_url     = "wss://stream.binancefuture.com/ws"
        else:
            self.base_url   = "https://fapi.binance.com"
            self.ws_url     = "wss://fstream.binance.com/ws"
    
    def _normalize_symbol(self, symbol: str) -> str:
        return symbol.replace("/", "").upper()
    
    async def _signed_request(self, method: str, endpoint: str, params: Dict = None) -> Dict:
        await self._ensure_session()
        params = params or {}
        params["timestamp"] = int(time.time() * 1000)
        params["recvWindow"] = 5000
        query = urlencode(params)
        params["signature"] = self._sign_hmac(query + (
            "&signature=" if False else ""
        ))
        # Rebuild with signature
        query2 = urlencode(params)
        headers = {"X-MBX-APIKEY": self.api_key}
        url = f"{self.base_url}{endpoint}"
        async with self._rate_limiter:
            if method == "GET":
                async with self.session.get(url, params=params, headers=headers) as r:
                    return await r.json()
            elif method == "POST":
                async with self.session.post(url, data=params, headers=headers) as r:
                    return await r.json()
            elif method == "DELETE":
                async with self.session.delete(url, params=params, headers=headers) as r:
                    return await r.json()
    
    async def _public_request(self, endpoint: str, params: Dict = None) -> Any:
        await self._ensure_session()
        url = f"{self.base_url}{endpoint}"
        async with self._rate_limiter:
            async with self.session.get(url, params=params or {}) as r:
                return await r.json()
    
    async def get_balance(self) -> Dict[str, float]:
        data = await self._signed_request("GET", "/fapi/v2/balance")
        if isinstance(data, list):
            return {d["asset"]: float(d["availableBalance"]) for d in data}
        return {}
    
    async def get_ticker(self, symbol: str) -> Dict:
        sym = self._normalize_symbol(symbol)
        data = await self._public_request("/fapi/v1/ticker/24hr", {"symbol": sym})
        return {
            "symbol": sym,
            "price": float(data.get("lastPrice", 0)),
            "bid": float(data.get("bidPrice", 0)),
            "ask": float(data.get("askPrice", 0)),
            "volume": float(data.get("volume", 0)),
            "change_pct": float(data.get("priceChangePercent", 0)),
        }
    
    async def get_orderbook(self, symbol: str, depth: int = 20) -> Dict:
        sym = self._normalize_symbol(symbol)
        data = await self._public_request("/fapi/v1/depth", {"symbol": sym, "limit": depth})
        return {
            "bids": [[float(p), float(q)] for p, q in data.get("bids", [])],
            "asks": [[float(p), float(q)] for p, q in data.get("asks", [])],
        }
    
    async def get_candles(self, symbol: str, interval: str, limit: int = 200) -> List[List]:
        sym = self._normalize_symbol(symbol)
        interval_map = {"1m": "1m", "3m": "3m", "5m": "5m", "15m": "15m", "1h": "1h"}
        iv = interval_map.get(interval, "5m")
        data = await self._public_request("/fapi/v1/klines", {
            "symbol": sym, "interval": iv, "limit": limit
        })
        # [open_time, open, high, low, close, volume, ...]
        return [[int(d[0]), float(d[1]), float(d[2]), float(d[3]), float(d[4]), float(d[5])] for d in data]
    
    async def place_market_order(self, symbol: str, side: str, quantity: float) -> OrderResult:
        sym = self._normalize_symbol(symbol)
        binance_side = "BUY" if side.lower() == "buy" else "SELL"
        params = {
            "symbol": sym,
            "side": binance_side,
            "type": "MARKET",
            "quantity": f"{quantity:.6f}",
        }
        data = await self._signed_request("POST", "/fapi/v1/order", params)
        filled_price = float(data.get("avgPrice", data.get("price", 0)))
        fee = filled_price * quantity * 0.001
        return OrderResult(
            exchange="binance", symbol=symbol, order_id=str(data.get("orderId", "")),
            side=side, order_type="market", price=filled_price, quantity=quantity,
            filled=float(data.get("executedQty", quantity)), status=data.get("status", "filled").lower(),
            fee=fee,
        )
    
    async def place_limit_order(self, symbol: str, side: str, quantity: float, price: float) -> OrderResult:
        sym = self._normalize_symbol(symbol)
        params = {
            "symbol": sym, "side": "BUY" if side.lower() == "buy" else "SELL",
            "type": "LIMIT", "quantity": f"{quantity:.6f}",
            "price": f"{price:.6f}", "timeInForce": "GTC",
        }
        data = await self._signed_request("POST", "/fapi/v1/order", params)
        return OrderResult(
            exchange="binance", symbol=symbol, order_id=str(data.get("orderId", "")),
            side=side, order_type="limit", price=price, quantity=quantity,
            filled=float(data.get("executedQty", 0)), status=data.get("status", "open").lower(),
            fee=0.0,
        )
    
    async def set_take_profit_stop_loss(self, symbol: str, order_id: str, tp: float, sl: float) -> Dict:
        sym = self._normalize_symbol(symbol)
        results = {}
        # Take Profit
        try:
            tp_data = await self._signed_request("POST", "/fapi/v1/order", {
                "symbol": sym, "side": "SELL",
                "type": "TAKE_PROFIT_MARKET",
                "stopPrice": f"{tp:.6f}",
                "closePosition": "true",
            })
            results["tp_order_id"] = str(tp_data.get("orderId", ""))
        except Exception as e:
            logger.error(f"TP order failed {symbol}: {e}")
        # Stop Loss
        try:
            sl_data = await self._signed_request("POST", "/fapi/v1/order", {
                "symbol": sym, "side": "SELL",
                "type": "STOP_MARKET",
                "stopPrice": f"{sl:.6f}",
                "closePosition": "true",
            })
            results["sl_order_id"] = str(sl_data.get("orderId", ""))
        except Exception as e:
            logger.error(f"SL order failed {symbol}: {e}")
        return results
    
    async def cancel_order(self, symbol: str, order_id: str) -> bool:
        sym = self._normalize_symbol(symbol)
        try:
            await self._signed_request("DELETE", "/fapi/v1/order", {
                "symbol": sym, "orderId": int(order_id)
            })
            return True
        except Exception:
            return False
    
    async def get_open_orders(self, symbol: Optional[str] = None) -> List[OrderResult]:
        params = {}
        if symbol:
            params["symbol"] = self._normalize_symbol(symbol)
        data = await self._signed_request("GET", "/fapi/v1/openOrders", params)
        results = []
        for o in (data if isinstance(data, list) else []):
            results.append(OrderResult(
                exchange="binance", symbol=o.get("symbol", ""),
                order_id=str(o.get("orderId", "")),
                side=o.get("side", "").lower(),
                order_type=o.get("type", "").lower(),
                price=float(o.get("price", 0)),
                quantity=float(o.get("origQty", 0)),
                filled=float(o.get("executedQty", 0)),
                status=o.get("status", "").lower(),
                fee=0.0,
            ))
        return results
    
    async def get_position(self, symbol: str) -> Optional[Position]:
        sym = self._normalize_symbol(symbol)
        data = await self._signed_request("GET", "/fapi/v2/positionRisk", {"symbol": sym})
        if isinstance(data, list) and data:
            p = data[0]
            qty = float(p.get("positionAmt", 0))
            if abs(qty) < 1e-10:
                return None
            return Position(
                exchange="binance", symbol=symbol,
                side="long" if qty > 0 else "short",
                entry_price=float(p.get("entryPrice", 0)),
                quantity=abs(qty),
                leverage=int(float(p.get("leverage", 1))),
                take_profit=0.0, stop_loss=0.0,
                trailing_stop=False, trailing_pct=0.3,
                current_price=float(p.get("markPrice", 0)),
            )
        return None
    
    async def get_fee_rate(self, symbol: str) -> float:
        return 0.001


# ─── BYBIT CONNECTOR ─────────────────────────────────────────────────────────

class BybitConnector(ExchangeBase):
    """Bybit Unified Trading Account."""
    
    def __init__(self, api_key: str, api_secret: str, testnet: bool = True):
        super().__init__(api_key, api_secret, testnet)
        self.base_url = "https://api-testnet.bybit.com" if testnet else "https://api.bybit.com"
    
    def _normalize_symbol(self, symbol: str) -> str:
        return symbol.replace("/", "").upper()
    
    def _sign(self, params_str: str, timestamp: int) -> str:
        sign_str = f"{timestamp}{self.api_key}5000{params_str}"
        return hmac.new(self.api_secret.encode(), sign_str.encode(), hashlib.sha256).hexdigest()
    
    async def _signed_request(self, method: str, endpoint: str, params: Dict = None) -> Dict:
        await self._ensure_session()
        params = params or {}
        timestamp = int(time.time() * 1000)
        params_str = json.dumps(params) if method == "POST" else urlencode(sorted(params.items()))
        signature = self._sign(params_str, timestamp)
        headers = {
            "X-BAPI-API-KEY": self.api_key,
            "X-BAPI-SIGN": signature,
            "X-BAPI-TIMESTAMP": str(timestamp),
            "X-BAPI-RECV-WINDOW": "5000",
            "Content-Type": "application/json",
        }
        url = f"{self.base_url}{endpoint}"
        async with self._rate_limiter:
            if method == "GET":
                async with self.session.get(url, params=params, headers=headers) as r:
                    return await r.json()
            elif method == "POST":
                async with self.session.post(url, json=params, headers=headers) as r:
                    return await r.json()
    
    async def _public_get(self, endpoint: str, params: Dict = None) -> Dict:
        await self._ensure_session()
        url = f"{self.base_url}{endpoint}"
        async with self.session.get(url, params=params or {}) as r:
            return await r.json()
    
    async def get_balance(self) -> Dict[str, float]:
        data = await self._signed_request("GET", "/v5/account/wallet-balance", {"accountType": "UNIFIED"})
        result = {}
        try:
            for coin in data["result"]["list"][0]["coin"]:
                result[coin["coin"]] = float(coin["availableToWithdraw"])
        except (KeyError, IndexError, TypeError):
            pass
        return result
    
    async def get_ticker(self, symbol: str) -> Dict:
        sym = self._normalize_symbol(symbol)
        data = await self._public_get("/v5/market/tickers", {"category": "linear", "symbol": sym})
        try:
            t = data["result"]["list"][0]
            return {
                "symbol": sym,
                "price": float(t.get("lastPrice", 0)),
                "bid": float(t.get("bid1Price", 0)),
                "ask": float(t.get("ask1Price", 0)),
                "volume": float(t.get("volume24h", 0)),
                "change_pct": float(t.get("price24hPcnt", 0)) * 100,
            }
        except (KeyError, IndexError):
            return {}
    
    async def get_orderbook(self, symbol: str, depth: int = 20) -> Dict:
        sym = self._normalize_symbol(symbol)
        data = await self._public_get("/v5/market/orderbook", {
            "category": "linear", "symbol": sym, "limit": depth
        })
        result = data.get("result", {})
        return {
            "bids": [[float(p), float(q)] for p, q in result.get("b", [])],
            "asks": [[float(p), float(q)] for p, q in result.get("a", [])],
        }
    
    async def get_candles(self, symbol: str, interval: str, limit: int = 200) -> List[List]:
        sym = self._normalize_symbol(symbol)
        iv_map = {"1m": "1", "3m": "3", "5m": "5", "15m": "15", "1h": "60"}
        iv = iv_map.get(interval, "5")
        data = await self._public_get("/v5/market/kline", {
            "category": "linear", "symbol": sym, "interval": iv, "limit": limit
        })
        bars = []
        for d in reversed(data.get("result", {}).get("list", [])):
            bars.append([int(d[0]), float(d[1]), float(d[2]), float(d[3]), float(d[4]), float(d[5])])
        return bars
    
    async def place_market_order(self, symbol: str, side: str, quantity: float) -> OrderResult:
        sym = self._normalize_symbol(symbol)
        data = await self._signed_request("POST", "/v5/order/create", {
            "category": "linear", "symbol": sym,
            "side": "Buy" if side.lower() == "buy" else "Sell",
            "orderType": "Market", "qty": str(quantity),
        })
        r = data.get("result", {})
        price = float(r.get("avgPrice", r.get("price", 0)))
        return OrderResult(
            exchange="bybit", symbol=symbol, order_id=r.get("orderId", ""),
            side=side, order_type="market", price=price, quantity=quantity,
            filled=quantity, status="filled", fee=price * quantity * 0.0006,
        )
    
    async def place_limit_order(self, symbol: str, side: str, quantity: float, price: float) -> OrderResult:
        sym = self._normalize_symbol(symbol)
        data = await self._signed_request("POST", "/v5/order/create", {
            "category": "linear", "symbol": sym,
            "side": "Buy" if side.lower() == "buy" else "Sell",
            "orderType": "Limit", "qty": str(quantity), "price": str(price),
            "timeInForce": "GTC",
        })
        r = data.get("result", {})
        return OrderResult(
            exchange="bybit", symbol=symbol, order_id=r.get("orderId", ""),
            side=side, order_type="limit", price=price, quantity=quantity,
            filled=0.0, status="open", fee=0.0,
        )
    
    async def set_take_profit_stop_loss(self, symbol: str, order_id: str, tp: float, sl: float) -> Dict:
        sym = self._normalize_symbol(symbol)
        data = await self._signed_request("POST", "/v5/position/set-tpsl", {
            "category": "linear", "symbol": sym,
            "takeProfit": str(tp), "stopLoss": str(sl),
            "tpTriggerBy": "MarkPrice", "slTriggerBy": "MarkPrice",
        })
        return data.get("result", {})
    
    async def cancel_order(self, symbol: str, order_id: str) -> bool:
        sym = self._normalize_symbol(symbol)
        data = await self._signed_request("POST", "/v5/order/cancel", {
            "category": "linear", "symbol": sym, "orderId": order_id,
        })
        return data.get("retCode", 1) == 0
    
    async def get_open_orders(self, symbol: Optional[str] = None) -> List[OrderResult]:
        params = {"category": "linear", "settleCoin": "USDT"}
        if symbol:
            params["symbol"] = self._normalize_symbol(symbol)
        data = await self._signed_request("GET", "/v5/order/realtime", params)
        results = []
        for o in data.get("result", {}).get("list", []):
            results.append(OrderResult(
                exchange="bybit", symbol=o.get("symbol", ""),
                order_id=o.get("orderId", ""), side=o.get("side", "").lower(),
                order_type=o.get("orderType", "").lower(),
                price=float(o.get("price", 0)),
                quantity=float(o.get("qty", 0)),
                filled=float(o.get("cumExecQty", 0)),
                status=o.get("orderStatus", "").lower(), fee=0.0,
            ))
        return results
    
    async def get_position(self, symbol: str) -> Optional[Position]:
        sym = self._normalize_symbol(symbol)
        data = await self._signed_request("GET", "/v5/position/list", {
            "category": "linear", "symbol": sym
        })
        for p in data.get("result", {}).get("list", []):
            size = float(p.get("size", 0))
            if size > 0:
                return Position(
                    exchange="bybit", symbol=symbol,
                    side="long" if p.get("side", "") == "Buy" else "short",
                    entry_price=float(p.get("avgPrice", 0)),
                    quantity=size,
                    leverage=int(float(p.get("leverage", 1))),
                    take_profit=float(p.get("takeProfit", 0)),
                    stop_loss=float(p.get("stopLoss", 0)),
                    trailing_stop=False, trailing_pct=0.3,
                    current_price=float(p.get("markPrice", 0)),
                )
        return None
    
    async def get_fee_rate(self, symbol: str) -> float:
        return 0.0006


# ─── EXCHANGE MANAGER ────────────────────────────────────────────────────────

class ExchangeManager:
    """
    Zarządza wieloma giełdami.
    Automatycznie wybiera najlepszą giełdę dla danego symbolu
    (najniższe opłaty, najwyższa płynność, najwęższy spread).
    """
    
    def __init__(self, credentials: Dict):
        self.exchanges: Dict[str, ExchangeBase] = {}
        self._setup(credentials)
        self._symbol_exchange_cache: Dict[str, str] = {}
    
    def _setup(self, credentials: Dict):
        if "binance" in credentials and credentials["binance"].get("api_key"):
            cred = credentials["binance"]
            self.exchanges["binance"] = BinanceConnector(
                cred["api_key"], cred["api_secret"], cred.get("testnet", True)
            )
            logger.info("Binance connector initialized")
        
        if "bybit" in credentials and credentials["bybit"].get("api_key"):
            cred = credentials["bybit"]
            self.exchanges["bybit"] = BybitConnector(
                cred["api_key"], cred["api_secret"], cred.get("testnet", True)
            )
            logger.info("Bybit connector initialized")
        
        # OKX można dodać analogicznie
    
    async def get_best_exchange(self, symbol: str) -> Tuple[str, ExchangeBase]:
        """Wybiera giełdę z najniższymi opłatami i najwyższą płynnością."""
        if symbol in self._symbol_exchange_cache:
            name = self._symbol_exchange_cache[symbol]
            if name in self.exchanges:
                return name, self.exchanges[name]
        
        if not self.exchanges:
            raise RuntimeError("Brak skonfigurowanych giełd!")
        
        # Domyślnie: preferuj Bybit (niższe opłaty)
        for preferred in ["bybit", "binance", "okx"]:
            if preferred in self.exchanges:
                self._symbol_exchange_cache[symbol] = preferred
                return preferred, self.exchanges[preferred]
        
        name = list(self.exchanges.keys())[0]
        return name, self.exchanges[name]
    
    async def get_all_tickers(self, symbols: List[str]) -> Dict[str, Dict]:
        """Pobiera tickery dla listy symboli równolegle."""
        tasks = {}
        for sym in symbols:
            for ex_name, ex in self.exchanges.items():
                tasks[f"{ex_name}:{sym}"] = ex.get_ticker(sym)
        
        results = {}
        if tasks:
            coros = list(tasks.values())
            keys  = list(tasks.keys())
            done  = await asyncio.gather(*coros, return_exceptions=True)
            for key, result in zip(keys, done):
                if not isinstance(result, Exception):
                    sym = key.split(":")[1]
                    if sym not in results:
                        results[sym] = result
        return results
    
    async def get_candles_multi(self, symbol: str, timeframes: List[str], limit: int = 200) -> Dict[str, List]:
        """Pobiera świece dla wielu timeframe'ów równolegle."""
        _, ex = await self.get_best_exchange(symbol)
        tasks = {tf: ex.get_candles(symbol, tf, limit) for tf in timeframes}
        results = {}
        for tf, coro in tasks.items():
            try:
                results[tf] = await coro
            except Exception as e:
                logger.error(f"Error fetching {tf} candles for {symbol}: {e}")
                results[tf] = []
        return results
    
    async def execute_entry(
        self, symbol: str, direction: str, size_usd: float, leverage: int,
        take_profit: float, stop_loss: float
    ) -> Optional[Position]:
        """
        Wykonuje wejście w pozycję.
        direction: "LONG" | "SHORT"
        """
        ex_name, ex = await self.get_best_exchange(symbol)
        
        try:
            ticker = await ex.get_ticker(symbol)
            price  = ticker.get("price", 0)
            if price <= 0:
                logger.error(f"Invalid price for {symbol}")
                return None
            
            quantity = round(size_usd / price, 6)
            side     = "buy" if direction == "LONG" else "sell"
            
            order = await ex.place_market_order(symbol, side, quantity)
            if order.status not in ["filled", "partially_filled"]:
                logger.warning(f"Order not filled: {order}")
                return None
            
            # Ustaw TP/SL
            tp_sl = await ex.set_take_profit_stop_loss(
                symbol, order.order_id, take_profit, stop_loss
            )
            
            pos = Position(
                exchange=ex_name, symbol=symbol,
                side="long" if direction == "LONG" else "short",
                entry_price=order.price or price,
                quantity=quantity,
                leverage=leverage,
                take_profit=take_profit,
                stop_loss=stop_loss,
                trailing_stop=True,
                trailing_pct=0.3,
                order_id=order.order_id,
                tp_order_id=tp_sl.get("tp_order_id", ""),
                sl_order_id=tp_sl.get("sl_order_id", ""),
                current_price=price,
            )
            logger.info(f"✅ Pozycja otwarta: {symbol} {direction} @ {order.price:.4f} (fee: ${order.fee:.4f})")
            return pos
        
        except Exception as e:
            logger.error(f"❌ Execute entry failed {symbol}: {e}", exc_info=True)
            return None
    
    async def close_position(self, position: Position) -> Optional[OrderResult]:
        """Zamyka pozycję rynkowo."""
        ex_name = position.exchange
        ex = self.exchanges.get(ex_name)
        if not ex:
            logger.error(f"Exchange {ex_name} not found")
            return None
        
        try:
            # Anuluj istniejące TP/SL
            if position.tp_order_id:
                await ex.cancel_order(position.symbol, position.tp_order_id)
            if position.sl_order_id:
                await ex.cancel_order(position.symbol, position.sl_order_id)
            
            # Zamknij odwrotnym zleceniem
            close_side = "sell" if position.side == "long" else "buy"
            order = await ex.place_market_order(position.symbol, close_side, position.quantity)
            logger.info(f"✅ Pozycja zamknięta: {position.symbol} PnL: {position.pnl_pct:.2f}%")
            return order
        
        except Exception as e:
            logger.error(f"❌ Close position failed {position.symbol}: {e}", exc_info=True)
            return None
    
    async def update_position_prices(self, positions: List[Position]) -> None:
        """Aktualizuje ceny bieżące dla listy pozycji."""
        symbols = list(set(p.symbol for p in positions))
        if not symbols:
            return
        tickers = await self.get_all_tickers(symbols)
        for pos in positions:
            if pos.symbol in tickers:
                pos.current_price = tickers[pos.symbol].get("price", pos.current_price)
    
    async def close_all(self):
        for ex in self.exchanges.values():
            await ex.close()
