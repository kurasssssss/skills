"""
╔═══════════════════════════════════════════════════════════════════════════════╗
║                                                                               ║
║  ████████╗███████╗██╗     ███████╗ ██████╗ ██████╗  █████╗ ███╗   ███╗      ║
║     ██║   ██╔════╝██║     ██╔════╝██╔════╝ ██╔══██╗██╔══██╗████╗ ████║      ║
║     ██║   █████╗  ██║     █████╗  ██║  ███╗██████╔╝███████║██╔████╔██║      ║
║     ██║   ██╔══╝  ██║     ██╔══╝  ██║   ██║██╔══██╗██╔══██║██║╚██╔╝██║      ║
║     ██║   ███████╗███████╗███████╗╚██████╔╝██║  ██║██║  ██║██║ ╚═╝ ██║      ║
║     ╚═╝   ╚══════╝╚══════╝╚══════╝ ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝     ╚═╝      ║
║                                                                               ║
║  N E X U S   P R I M E   T E L E G R A M   I N T E R F A C E               ║
║                                                                               ║
║  Samoedytujący się panel kontrolny wszystkich modułów systemu               ║
║                                                                               ║
║  Ekrany:                                                                      ║
║  ● Dashboard     — portfel, PnL dzienny, zmiana % vs wczoraj                ║
║  ● Moduły        — wszystkie 11 modułów, health, status, uptime             ║
║  ● Giełdy        — połączone giełdy, wolumen, latencja, status              ║
║  ● Swarm         — 1000 botów, top/worst, pary, transakcje/dobę            ║
║  ● Brain         — NexusPrimeBrain, reżim, sygnały, pewność                 ║
║  ● Ewolucja      — mutacje, generacje, fitness, MAP-Elites                  ║
║  ● Omega         — self-healing, XP, poziom, ostatnie naprawy               ║
║  ● Pozycje       — otwarte pozycje, auto-odświeżanie 2s                    ║
║  ● Historia      — ostatnie transakcje z PnL                                ║
║  ● Alerty        — powiadomienia real-time                                   ║
║  ● Ustawienia    — konfiguracja, tryb live/paper, emergency stop            ║
║  ● Czat AI       — Claude-powered asystent z pełnym kontekstem              ║
║                                                                               ║
╚═══════════════════════════════════════════════════════════════════════════════╝
"""

from __future__ import annotations

import asyncio
import json
import logging
import math
import os
import sqlite3
import sys
import time
import traceback
from collections import defaultdict, deque
from contextlib import suppress
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set

# ── telegram ──────────────────────────────────────────────────────────────────
try:
    from telegram import (
        Update, InlineKeyboardButton, InlineKeyboardMarkup, Bot,
    )
    from telegram.ext import (
        Application, CommandHandler, CallbackQueryHandler,
        MessageHandler, filters, ContextTypes,
    )
    from telegram.error import TelegramError, RetryAfter, BadRequest
    TELEGRAM_OK = True
except ImportError:
    TELEGRAM_OK = False
    print("❌ python-telegram-bot not installed: pip install python-telegram-bot>=20.0")

# ── anthropic (Claude AI chat) ─────────────────────────────────────────────────
try:
    import anthropic as _anthropic_sdk
    CLAUDE_OK = True
except ImportError:
    CLAUDE_OK = False

UTC  = timezone.utc
_NOW = lambda: datetime.now(UTC)
_TS  = lambda: time.time()

# ── logging ───────────────────────────────────────────────────────────────────
log = logging.getLogger("NEXUS·TG")

# ── directories ───────────────────────────────────────────────────────────────
Path("logs").mkdir(exist_ok=True)
Path("tg_data").mkdir(exist_ok=True)


# ══════════════════════════════════════════════════════════════════════════════
#  UNIVERSAL DATA AGGREGATOR
#  Reads live data from ALL Nexus modules (or their DBs if not running)
# ══════════════════════════════════════════════════════════════════════════════

class NexusAggregator:
    """
    Single point of truth for all dashboard data.
    Tries live module instances first, falls back to SQLite DBs,
    then synthetic demo data.
    """

    def __init__(self):
        # Live module references (set by connect_module)
        self._modules: Dict[str, Any] = {}
        # DB connection cache
        self._dbs: Dict[str, sqlite3.Connection] = {}
        # Yesterday's snapshot for % change calculation
        self._yesterday: Dict[str, float] = self._load_yesterday()

    def connect(self, name: str, instance: Any):
        self._modules[name] = instance
        log.info(f"📡 TG Aggregator: {name} connected")

    def _db(self, path: str) -> Optional[sqlite3.Connection]:
        if path not in self._dbs:
            p = Path(path)
            if p.exists():
                try:
                    c = sqlite3.connect(str(p), check_same_thread=False,
                                        timeout=3)
                    c.execute("PRAGMA journal_mode=WAL")
                    self._dbs[path] = c
                except Exception:
                    return None
        return self._dbs.get(path)

    def _load_yesterday(self) -> Dict[str, float]:
        p = Path("tg_data/yesterday.json")
        if p.exists():
            try:
                return json.loads(p.read_text())
            except Exception:
                pass
        return {}

    def _save_snapshot(self, key: str, value: float):
        self._yesterday[key] = value
        Path("tg_data/yesterday.json").write_text(
            json.dumps(self._yesterday), encoding="utf-8"
        )

    def pct_change(self, key: str, current: float) -> float:
        prev = self._yesterday.get(key)
        if prev and prev != 0:
            return (current - prev) / abs(prev) * 100
        return 0.0

    # ── Portfolio ──────────────────────────────────────────────────────────────

    def get_portfolio(self) -> Dict:
        brain = self._modules.get("nexus_prime_brain")
        swarm = self._modules.get("nexus_swarm")

        total = 0.0
        daily_pnl = 0.0
        n_trades = 0
        n_wins   = 0

        if brain and hasattr(brain, "pos_mgr"):
            pm = brain.pos_mgr
            total     += float(pm.current_equity)
            daily_pnl += float(brain.daily_pnl)
            trades     = brain.memory.get_recent_trades(limit=200)
            n_trades   += len(trades)
            n_wins     += sum(1 for t in trades if t.get("pnl", 0) > 0)

        if swarm and hasattr(swarm, "bots"):
            sw_cap = sum(b.executor.capital for b in swarm.bots.values())
            sw_pnl = sum(b.executor.session_pnl for b in swarm.bots.values())
            sw_t   = sum(b.executor.session_trades for b in swarm.bots.values())
            sw_w   = sum(b.executor.session_wins   for b in swarm.bots.values())
            total     += sw_cap
            daily_pnl += sw_pnl
            n_trades  += sw_t
            n_wins    += sw_w

        # Fallback: read from swarm DB
        if total == 0:
            db = self._db("swarm_data/db/swarm.db")
            if db:
                try:
                    row = db.execute(
                        "SELECT SUM(capital), SUM(daily_pnl), "
                        "SUM(n_trades), SUM(n_wins) FROM bots"
                    ).fetchone()
                    if row and row[0]:
                        total     = float(row[0] or 0)
                        daily_pnl = float(row[1] or 0)
                        n_trades  = int(row[2] or 0)
                        n_wins    = int(row[3] or 0)
                except Exception:
                    pass

        # Fallback: brain DB
        if total == 0:
            db = self._db("brain_state/prime_memory.db")
            if db:
                try:
                    row = db.execute(
                        "SELECT SUM(pnl) FROM trades WHERE "
                        "closed_at > datetime('now','-1 day')"
                    ).fetchone()
                    daily_pnl = float(row[0] or 0) if row else 0.0
                except Exception:
                    pass
                total = 200.0 + daily_pnl

        if total == 0:
            total = 200.0   # demo

        win_rate  = n_wins / max(n_trades, 1) * 100
        daily_pct = daily_pnl / max(total - daily_pnl, 1) * 100
        vs_yesterday = self.pct_change("total_equity", total)
        self._save_snapshot("total_equity", total)

        return {
            "total":          round(total, 2),
            "daily_pnl":      round(daily_pnl, 4),
            "daily_pct":      round(daily_pct, 3),
            "vs_yesterday":   round(vs_yesterday, 3),
            "n_trades":       n_trades,
            "win_rate":       round(win_rate, 1),
            "n_wins":         n_wins,
            "n_losses":       n_trades - n_wins,
        }

    # ── Modules status ─────────────────────────────────────────────────────────

    def get_modules(self) -> List[Dict]:
        KNOWN = [
            ("nexus_prime_brain",   "🧠 NexusPrimeBrain",   "brain_state/prime_memory.db"),
            ("nexus_swarm",         "🐝 NexusSwarm",         "swarm_data/db/swarm.db"),
            ("nexus_data_engine",   "📡 DataEngine",         None),
            ("nexus_genesis_engine","🧬 GenesisEngine",      "nexus_data/nexus_knowledge.db"),
            ("self_healing_engine", "🩺 OmegaHealer",        "omega_data/omega.db"),
            ("kraken_god",          "🦑 KrakenGod",          None),
            ("rl_engines_v2",       "⚡ RLEngines",          "rl_models"),
            ("quantum_trader",      "⚛️  QuantumTrader",      None),
            ("advanced_trading",    "📈 AdvancedTrading",     None),
            ("ai_trading_brain",    "🤖 AIBrain",             None),
            ("ultimate_training",   "🏋️  Training",           "training_logs"),
        ]
        result = []
        for name, label, db_hint in KNOWN:
            inst  = self._modules.get(name)
            file_ = f"{name}.py"
            if name == "rl_engines_v2":
                file_ = "rl_engines_v2-1.py"
            elif name == "ai_trading_brain":
                file_ = "ai_trading_brain__1_.py"

            file_exists = (Path(file_).exists() or
                           (db_hint and Path(db_hint).exists()))

            if inst is not None:
                status = "🟢 LIVE"
                health = 100
                if hasattr(inst, "health_score"):
                    health = int(getattr(inst, "health_score", 100))
                elif hasattr(inst, "pos_mgr"):
                    dd = getattr(inst.pos_mgr, "drawdown_pct", 0)
                    health = max(0, int(100 - dd * 2))
            elif file_exists:
                status = "🟡 ZAŁADOWANY"
                health = 75
            else:
                status = "⚫ BRAK PLIKU"
                health = 0

            # Extra stats per module
            extra = ""
            if name == "nexus_prime_brain" and inst:
                gen = getattr(inst, "tick_count", 0)
                extra = f" | ticki: {gen:,}"
            elif name == "nexus_swarm":
                db = self._db("swarm_data/db/swarm.db")
                if db:
                    try:
                        row = db.execute(
                            "SELECT COUNT(*), SUM(n_trades) FROM bots"
                        ).fetchone()
                        if row:
                            extra = f" | boty: {row[0]} | t: {row[1] or 0:,}"
                    except Exception:
                        pass
            elif name == "nexus_genesis_engine":
                db = self._db("nexus_data/nexus_knowledge.db")
                if db:
                    try:
                        row = db.execute(
                            "SELECT MAX(generation), MAX(fitness) FROM genome_log"
                        ).fetchone()
                        if row and row[0]:
                            extra = f" | gen: {row[0]} fit: {row[1]:.2f}"
                    except Exception:
                        pass
            elif name == "self_healing_engine":
                db = self._db("omega_data/omega.db")
                if db:
                    try:
                        row = db.execute(
                            "SELECT MAX(level), SUM(xp) FROM rewards"
                        ).fetchone()
                        if row and row[0]:
                            extra = f" | Lv{row[0]} XP:{row[1]}"
                    except Exception:
                        pass

            result.append({
                "name":   name,
                "label":  label,
                "status": status,
                "health": health,
                "extra":  extra,
            })
        return result

    # ── Exchanges ──────────────────────────────────────────────────────────────

    def get_exchanges(self) -> List[Dict]:
        data_eng = self._modules.get("nexus_data_engine")
        if data_eng and hasattr(data_eng, "exchange_collector"):
            ex_coll = data_eng.exchange_collector
            result = []
            for ex_id, ex in ex_coll.exchanges.items():
                n_sym = len(getattr(ex, "symbols", []))
                result.append({
                    "name":    ex_id,
                    "symbols": n_sym,
                    "status":  "🟢",
                    "tickers": 0,
                })
            return result
        # Fallback: read from DB
        db = self._db("nexus_data/nexus_market_data.db")
        if db:
            try:
                rows = db.execute(
                    "SELECT exchange, COUNT(DISTINCT symbol), COUNT(*) "
                    "FROM tickers GROUP BY exchange "
                    "ORDER BY COUNT(*) DESC LIMIT 15"
                ).fetchall()
                return [{"name": r[0], "symbols": r[1],
                         "tickers": r[2], "status": "🟡"} for r in rows]
            except Exception:
                pass
        # Static list with demo status
        exchanges = [
            "kraken","bybit","binance","okx","coinbasepro",
            "huobi","kucoin","gate","bitget","mexc",
            "bitmex","deribit","phemex","bitfinex","poloniex"
        ]
        return [{"name": e, "symbols": 0, "tickers": 0,
                 "status": "⚫"} for e in exchanges]

    # ── Swarm bots ─────────────────────────────────────────────────────────────

    def get_swarm_stats(self) -> Dict:
        swarm = self._modules.get("nexus_swarm")
        if swarm and hasattr(swarm, "bots"):
            bots = list(swarm.bots.values())
            total   = len(bots)
            active  = sum(1 for b in bots
                         if b.state.status.value not in ("dead","disabled"))
            in_pos  = sum(1 for b in bots if b.executor.open)
            t_total = sum(b.executor.session_trades for b in bots)
            t_wins  = sum(b.executor.session_wins   for b in bots)
            t_pnl   = sum(b.executor.session_pnl    for b in bots)

            # Top 5 bots by PnL
            sorted_bots = sorted(bots,
                                  key=lambda b: b.executor.session_pnl,
                                  reverse=True)
            top5 = [{"id": b.bot_id, "sym": b.symbol,
                      "pnl": round(b.executor.session_pnl, 4),
                      "n": b.executor.session_trades,
                      "wr": round(b.executor.win_rate * 100, 0)}
                    for b in sorted_bots[:5]]
            worst5 = [{"id": b.bot_id, "sym": b.symbol,
                       "pnl": round(b.executor.session_pnl, 4),
                       "n": b.executor.session_trades,
                       "wr": round(b.executor.win_rate * 100, 0)}
                      for b in sorted_bots[-5:]]

            # Unique pairs
            pairs = list({b.symbol for b in bots})[:20]

            return {
                "total":    total, "active": active, "in_pos": in_pos,
                "t_total":  t_total, "t_wins": t_wins,
                "win_rate": round(t_wins / max(t_total, 1) * 100, 1),
                "total_pnl":round(t_pnl, 4),
                "top5":     top5, "worst5": worst5,
                "pairs":    pairs,
                "tph":      round(t_total / max((swarm._start_ts
                            if hasattr(swarm, "_start_ts") else _TS()) / 3600, 1), 1),
            }

        # DB fallback
        db = self._db("swarm_data/db/swarm.db")
        if db:
            try:
                row = db.execute(
                    "SELECT COUNT(*), SUM(n_trades), SUM(n_wins), "
                    "SUM(total_pnl) FROM bots"
                ).fetchone()
                top5r = db.execute(
                    "SELECT bot_id, symbol, total_pnl, n_trades, win_rate "
                    "FROM bots ORDER BY total_pnl DESC LIMIT 5"
                ).fetchall()
                w5r = db.execute(
                    "SELECT bot_id, symbol, total_pnl, n_trades, win_rate "
                    "FROM bots ORDER BY total_pnl ASC LIMIT 5"
                ).fetchall()
                def _fmt(rows):
                    return [{"id": r[0], "sym": r[1], "pnl": round(r[2],4),
                             "n": r[3], "wr": round(r[4]*100,0)} for r in rows]
                if row and row[0]:
                    return {
                        "total":    row[0] or 0,
                        "active":   row[0] or 0,
                        "in_pos":   0,
                        "t_total":  row[1] or 0,
                        "t_wins":   row[2] or 0,
                        "win_rate": round((row[2] or 0)/max(row[1] or 1,1)*100,1),
                        "total_pnl":round(row[3] or 0, 4),
                        "top5":     _fmt(top5r),
                        "worst5":   _fmt(w5r),
                        "pairs":    [],
                        "tph":      0,
                    }
            except Exception:
                pass

        return {"total": 0, "active": 0, "in_pos": 0,
                "t_total": 0, "t_wins": 0, "win_rate": 0,
                "total_pnl": 0.0, "top5": [], "worst5": [],
                "pairs": [], "tph": 0}

    # ── Brain ──────────────────────────────────────────────────────────────────

    def get_brain_stats(self) -> Dict:
        brain = self._modules.get("nexus_prime_brain")
        if brain:
            status = brain.get_status()
            pairs  = list(brain.brains.keys())
            regimes= {p: brain.brains[p].oracle._current
                      for p in pairs[:8]}
            confs  = {p: round(brain.brains[p].oracle._confidence, 2)
                      for p in pairs[:8]}
            return {
                "equity":   status["equity"],
                "pnl_pct":  status["pnl_pct"],
                "win_rate": status["win_rate"] * 100,
                "n_trades": status["n_trades"],
                "n_pairs":  status["n_pairs"],
                "dd_pct":   status["drawdown_pct"],
                "pairs":    pairs,
                "regimes":  regimes,
                "confs":    confs,
                "cb_safe":  status["circuit_safe"],
                "tick_count":status["tick_count"],
                "conf_min": status["confidence_min"],
                "open_pos": status["open_positions"],
            }
        # DB fallback
        db = self._db("brain_state/prime_memory.db")
        if db:
            try:
                row = db.execute(
                    "SELECT COUNT(*), "
                    "SUM(CASE WHEN pnl>0 THEN 1 ELSE 0 END), "
                    "SUM(pnl) FROM trades"
                ).fetchone()
                if row and row[0]:
                    wr = (row[1] or 0) / max(row[0], 1) * 100
                    return {"equity": 200 + (row[2] or 0),
                            "pnl_pct": 0, "win_rate": round(wr, 1),
                            "n_trades": row[0], "n_pairs": 0,
                            "dd_pct": 0, "pairs": [], "regimes": {},
                            "confs": {}, "cb_safe": True,
                            "tick_count": 0, "conf_min": 0.55,
                            "open_pos": 0}
            except Exception:
                pass
        return {"equity": 0, "pnl_pct": 0, "win_rate": 0,
                "n_trades": 0, "n_pairs": 0, "dd_pct": 0,
                "pairs": [], "regimes": {}, "confs": {},
                "cb_safe": True, "tick_count": 0,
                "conf_min": 0.55, "open_pos": 0}

    # ── Genesis Engine ─────────────────────────────────────────────────────────

    def get_genesis_stats(self) -> Dict:
        ge = self._modules.get("nexus_genesis_engine")
        if ge:
            rep = ge.get_report()
            return {
                "generation": rep.get("generation", 0),
                "best_fitness": round(rep.get("best_fitness", 0), 4),
                "map_size":   rep.get("map_elites_size", 0),
                "modules":    rep.get("modules_created", 0),
                "lessons":    rep.get("lessons_learned", 0),
                "top_strategy": (rep.get("best_genome", {}) or {})
                                  .get("genes", {}).get("strategy_type", "—"),
                "top_sharpe": round(((rep.get("best_genome", {}) or {})
                               .get("fitness_scores", {}) or {})
                               .get("sharpe", 0), 3),
                "top_profit": round(((rep.get("best_genome", {}) or {})
                               .get("fitness_scores", {}) or {})
                               .get("profit_pct", 0), 2),
            }
        # DB fallback
        db = self._db("nexus_data/nexus_knowledge.db")
        if db:
            try:
                row = db.execute(
                    "SELECT MAX(generation), MAX(fitness), COUNT(*) "
                    "FROM genome_log"
                ).fetchone()
                mods = db.execute(
                    "SELECT COUNT(*) FROM modules"
                ).fetchone()
                if row:
                    return {"generation": row[0] or 0,
                            "best_fitness": round(row[1] or 0, 4),
                            "map_size": 0, "modules": mods[0] if mods else 0,
                            "lessons": 0, "top_strategy": "—",
                            "top_sharpe": 0, "top_profit": 0}
            except Exception:
                pass
        return {"generation": 0, "best_fitness": 0, "map_size": 0,
                "modules": 0, "lessons": 0, "top_strategy": "—",
                "top_sharpe": 0, "top_profit": 0}

    # ── Omega Healer ───────────────────────────────────────────────────────────

    def get_omega_stats(self) -> Dict:
        omega = self._modules.get("self_healing_engine")
        # handle SelfHealingEngine wrapper
        if omega and hasattr(omega, "omega"):
            omega = omega.omega
        if omega and hasattr(omega, "reward"):
            rs = omega.reward.status()
            hs = omega.oracle.compute_system_health()
            err_sum = omega.analyzer.get_summary(hours=1)
            recur   = omega.analyzer.get_recurring()[:3]
            return {
                "level":    rs["level"],
                "level_name": rs["level_name"],
                "xp":       rs["xp"],
                "xp_next":  rs["xp_to_next"],
                "streak":   rs["streak"],
                "streak_b": rs["streak_bonus"],
                "total_heals": rs["total_heals"],
                "succ_heals":  rs["successful_heals"],
                "health":   hs["score"],
                "health_st":hs["status"],
                "errors_1h":err_sum.get("total", 0),
                "critical": err_sum.get("critical", 0),
                "autonomy": rs["autonomy"],
                "recurring":recur,
            }
        # DB fallback
        db = self._db("omega_data/omega.db")
        if db:
            try:
                rw = db.execute(
                    "SELECT MAX(level), SUM(xp) FROM rewards"
                ).fetchone()
                hl = db.execute(
                    "SELECT COUNT(*), "
                    "SUM(CASE WHEN result='success' THEN 1 ELSE 0 END) "
                    "FROM heals"
                ).fetchone()
                return {"level": rw[0] or 1, "level_name": "—",
                        "xp": rw[1] or 0, "xp_next": 0,
                        "streak": 0, "streak_b": 1.0,
                        "total_heals": hl[0] or 0,
                        "succ_heals":  hl[1] or 0,
                        "health": 75, "health_st": "DEGRADED",
                        "errors_1h": 0, "critical": 0,
                        "autonomy": 0.0, "recurring": []}
            except Exception:
                pass
        return {"level": 1, "level_name": "OBSERVER", "xp": 0, "xp_next": 100,
                "streak": 0, "streak_b": 1.0, "total_heals": 0,
                "succ_heals": 0, "health": 0, "health_st": "OFFLINE",
                "errors_1h": 0, "critical": 0, "autonomy": 0.0,
                "recurring": []}

    # ── Open positions ─────────────────────────────────────────────────────────

    def get_open_positions(self) -> List[Dict]:
        brain = self._modules.get("nexus_prime_brain")
        if brain and hasattr(brain, "pos_mgr"):
            return [
                {
                    "sym":   p.symbol,
                    "side":  p.side,
                    "entry": p.entry_price,
                    "curr":  p.last_price or p.entry_price,
                    "pnl":   round(p.unrealized_pnl, 4),
                    "conf":  round(p.confidence, 2),
                    "regime":p.regime,
                }
                for p in brain.pos_mgr.positions.values()
            ]
        return []

    # ── Recent trades ──────────────────────────────────────────────────────────

    def get_recent_trades(self, limit: int = 15) -> List[Dict]:
        brain = self._modules.get("nexus_prime_brain")
        if brain:
            return brain.memory.get_recent_trades(limit=limit)
        db = self._db("brain_state/prime_memory.db")
        if db:
            try:
                rows = db.execute(
                    "SELECT symbol, side, entry_price, exit_price, "
                    "pnl, pnl_pct, exit_reason, closed_at "
                    "FROM trades ORDER BY closed_at DESC LIMIT ?",
                    (limit,)
                ).fetchall()
                return [{"symbol": r[0], "side": r[1],
                         "entry_price": r[2], "exit_price": r[3],
                         "pnl": r[4], "pnl_pct": r[5],
                         "exit_reason": r[6], "closed_at": r[7]}
                        for r in rows]
            except Exception:
                pass
        # Swarm trades
        db2 = self._db("swarm_data/db/swarm.db")
        if db2:
            try:
                rows = db2.execute(
                    "SELECT symbol, side, entry_price, exit_price, "
                    "pnl, pnl_pct, exit_reason, exit_ts "
                    "FROM trades ORDER BY exit_ts DESC LIMIT ?",
                    (limit,)
                ).fetchall()
                return [{"symbol": r[0], "side": r[1],
                         "entry_price": r[2], "exit_price": r[3],
                         "pnl": r[4], "pnl_pct": r[5],
                         "exit_reason": r[6], "closed_at": str(r[7])}
                        for r in rows]
            except Exception:
                pass
        return []

    # ── Alerts ─────────────────────────────────────────────────────────────────

    def get_active_alerts(self) -> List[Dict]:
        alerts = []
        # Drawdown alert
        brain = self._modules.get("nexus_prime_brain")
        if brain and hasattr(brain, "pos_mgr"):
            dd = brain.pos_mgr.drawdown_pct
            if dd > 5:
                alerts.append({"level": "⚠️", "msg": f"Brain drawdown {dd:.1f}%"})
            if not brain.breakers.all_clear:
                alerts.append({"level": "🚨", "msg": "Brain circuit breaker aktywny!"})

        # Omega critical errors
        db = self._db("omega_data/omega.db")
        if db:
            try:
                row = db.execute(
                    "SELECT COUNT(*) FROM errors "
                    "WHERE severity IN ('CRITICAL','FATAL') "
                    "AND resolved=0 AND ts > ?",
                    (_TS() - 3600,)
                ).fetchone()
                if row and row[0] > 0:
                    alerts.append({"level": "🚨",
                                   "msg": f"{row[0]} nierozwiązanych błędów krytycznych"})
            except Exception:
                pass

        # Swarm halted
        swarm = self._modules.get("nexus_swarm")
        if swarm and getattr(swarm, "_global_halt", False):
            alerts.append({"level": "🛑", "msg": "Swarm zatrzymany (global halt)"})

        if not alerts:
            alerts.append({"level": "✅", "msg": "Wszystkie systemy sprawne"})
        return alerts


# ══════════════════════════════════════════════════════════════════════════════
#  SCREEN RENDERER  (builds all message texts + keyboards)
# ══════════════════════════════════════════════════════════════════════════════

LOGO = "🦑 *NEXUS PRIME CONTROL*\n━━━━━━━━━━━━━━━━━━━━━━━\n"


class ScreenRenderer:

    def __init__(self, agg: NexusAggregator):
        self.agg = agg

    # ── helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def _bar(value: float, max_val: float = 100, width: int = 10) -> str:
        filled = int(value / max(max_val, 1) * width)
        return "█" * filled + "░" * (width - filled)

    @staticmethod
    def _pct_arrow(pct: float) -> str:
        if pct > 0.5:  return f"📈 +{pct:.2f}%"
        if pct < -0.5: return f"📉 {pct:.2f}%"
        return f"➡️ {pct:+.2f}%"

    @staticmethod
    def _ts_str() -> str:
        return datetime.now().strftime("%H:%M:%S")

    # ── MENU ──────────────────────────────────────────────────────────────────

    def render_menu(self) -> tuple:
        port = self.agg.get_portfolio()
        alerts = self.agg.get_active_alerts()
        alert_str = "\n".join(f"{a['level']} {a['msg']}" for a in alerts[:2])

        vs = self._pct_arrow(port["vs_yesterday"])
        txt = (
            f"{LOGO}"
            f"💰 Łączne aktywa: *€{port['total']:,.2f}*\n"
            f"{vs} dzienny: *€{port['daily_pnl']:+,.4f}*\n"
            f"🎯 WR: *{port['win_rate']:.1f}%* ({port['n_trades']} transakcji)\n"
            f"\n{alert_str}\n"
            f"\n_⏰ {self._ts_str()} — wybierz widok:_"
        )
        kb = [
            [
                InlineKeyboardButton("📊 Dashboard",    callback_data="s:dashboard"),
                InlineKeyboardButton("🔩 Moduły",       callback_data="s:modules"),
            ],
            [
                InlineKeyboardButton("🏦 Giełdy",       callback_data="s:exchanges"),
                InlineKeyboardButton("🐝 Swarm",         callback_data="s:swarm"),
            ],
            [
                InlineKeyboardButton("🧠 Brain",         callback_data="s:brain"),
                InlineKeyboardButton("🧬 Ewolucja",      callback_data="s:genesis"),
            ],
            [
                InlineKeyboardButton("🩺 Omega",         callback_data="s:omega"),
                InlineKeyboardButton("📋 Pozycje",       callback_data="s:positions"),
            ],
            [
                InlineKeyboardButton("📜 Historia",      callback_data="s:history"),
                InlineKeyboardButton("🔔 Alerty",        callback_data="s:alerts"),
            ],
            [
                InlineKeyboardButton("⚙️ Ustawienia",    callback_data="s:settings"),
                InlineKeyboardButton("💬 Czat AI",       callback_data="s:chat"),
            ],
        ]
        return txt, kb

    # ── DASHBOARD ─────────────────────────────────────────────────────────────

    def render_dashboard(self) -> tuple:
        port = self.agg.get_portfolio()
        vs   = self._pct_arrow(port["vs_yesterday"])
        d_arrow = "📈" if port["daily_pnl"] >= 0 else "📉"
        bar  = self._bar(port["win_rate"], 100)

        txt = (
            f"{LOGO}"
            f"*📊 DASHBOARD*\n\n"
            f"*💰 PORTFEL*\n"
            f"├ Łączne aktywa:  *€{port['total']:,.2f}*\n"
            f"├ {vs} vs wczoraj\n"
            f"└ {d_arrow} Dzisiaj: *€{port['daily_pnl']:+,.4f}* "
            f"({port['daily_pct']:+.3f}%)\n\n"
            f"*🎯 SKUTECZNOŚĆ*\n"
            f"├ Transakcji:     *{port['n_trades']:,}*\n"
            f"├ Wygrane:        *{port['n_wins']}* ✅\n"
            f"├ Przegrane:      *{port['n_losses']}* ❌\n"
            f"├ Win Rate:       *{port['win_rate']:.1f}%*\n"
            f"└ {bar} {port['win_rate']:.0f}%\n\n"
        )
        # Quick module summary
        mods = self.agg.get_modules()
        live = sum(1 for m in mods if "LIVE" in m["status"])
        load = sum(1 for m in mods if "ZAŁADOWANY" in m["status"])
        txt += (
            f"*🔩 MODUŁY*\n"
            f"├ Aktywne:       *{live}*\n"
            f"├ Załadowane:    *{load}*\n"
            f"└ Łącznie:       *{len(mods)}*\n\n"
            f"_⏰ {self._ts_str()}_"
        )
        kb = [
            [
                InlineKeyboardButton("🔔 Alerty",  callback_data="s:alerts"),
                InlineKeyboardButton("📋 Pozycje", callback_data="s:positions"),
            ],
            [InlineKeyboardButton("◀️ Menu", callback_data="s:menu")],
        ]
        return txt, kb

    # ── MODULES ───────────────────────────────────────────────────────────────

    def render_modules(self) -> tuple:
        mods = self.agg.get_modules()
        txt = f"{LOGO}*🔩 MODUŁY SYSTEMU*\n\n"
        for m in mods:
            bar = self._bar(m["health"], 100, 8)
            txt += (
                f"{m['label']}\n"
                f"├ {m['status']}  {bar} {m['health']}%"
                f"{m['extra']}\n\n"
            )
        txt += f"_⏰ {self._ts_str()}_"
        kb = [
            [InlineKeyboardButton("🔄 Odśwież", callback_data="s:modules"),
             InlineKeyboardButton("◀️ Menu",    callback_data="s:menu")],
        ]
        return txt, kb

    # ── EXCHANGES ─────────────────────────────────────────────────────────────

    def render_exchanges(self) -> tuple:
        exs = self.agg.get_exchanges()
        txt = f"{LOGO}*🏦 POŁĄCZONE GIEŁDY*\n\n"
        connected = sum(1 for e in exs if e["status"] != "⚫")
        txt += f"Połączonych: *{connected}/{len(exs)}*\n\n"
        for e in exs:
            syms = f"{e['symbols']} par" if e["symbols"] else "—"
            t    = f" | {e['tickers']} tickerów" if e.get("tickers") else ""
            txt += f"{e['status']} *{e['name'].upper():<16}* {syms}{t}\n"
        txt += f"\n_⏰ {self._ts_str()}_"
        kb = [
            [InlineKeyboardButton("🔄 Odśwież", callback_data="s:exchanges"),
             InlineKeyboardButton("◀️ Menu",    callback_data="s:menu")],
        ]
        return txt, kb

    # ── SWARM ─────────────────────────────────────────────────────────────────

    def render_swarm(self) -> tuple:
        s = self.agg.get_swarm_stats()
        wr_bar = self._bar(s["win_rate"], 100)
        pnl_emoji = "📈" if s["total_pnl"] >= 0 else "📉"

        txt = (
            f"{LOGO}"
            f"*🐝 NEXUS SWARM — {s['total']} BOTÓW*\n\n"
            f"*STAN ROJU*\n"
            f"├ Aktywne:      *{s['active']}*\n"
            f"├ W pozycji:    *{s['in_pos']}*\n"
            f"├ Transakcji:   *{s['t_total']:,}*\n"
            f"├ Win Rate:     *{s['win_rate']:.1f}%*\n"
            f"├ {wr_bar}\n"
            f"└ {pnl_emoji} Łączny PnL: *€{s['total_pnl']:+.4f}*\n\n"
        )

        if s["top5"]:
            txt += "*🏆 TOP 5 BOTÓW*\n"
            for i, b in enumerate(s["top5"], 1):
                txt += (f"  {i}. Bot#{b['id']:04d} {b['sym']:<14} "
                        f"€{b['pnl']:+.4f} ({b['wr']:.0f}%)\n")
            txt += "\n"

        if s["worst5"]:
            txt += "*📉 NAJSŁABSZE 5*\n"
            for b in s["worst5"]:
                txt += (f"  ● Bot#{b['id']:04d} {b['sym']:<14} "
                        f"€{b['pnl']:+.4f} ({b['wr']:.0f}%)\n")
            txt += "\n"

        if s["pairs"]:
            top_pairs = " · ".join(s["pairs"][:10])
            txt += f"*🔑 PARY ({len(s['pairs'])})*\n{top_pairs}\n\n"

        txt += f"_⏰ {self._ts_str()}_"
        kb = [
            [InlineKeyboardButton("🔄 Odśwież", callback_data="s:swarm"),
             InlineKeyboardButton("◀️ Menu",    callback_data="s:menu")],
        ]
        return txt, kb

    # ── BRAIN ─────────────────────────────────────────────────────────────────

    def render_brain(self) -> tuple:
        b = self.agg.get_brain_stats()
        cb_emoji = "✅" if b["cb_safe"] else "🚨"
        dd_bar = self._bar(min(b["dd_pct"], 20), 20, 10)

        txt = (
            f"{LOGO}"
            f"*🧠 NEXUS PRIME BRAIN*\n\n"
            f"*PORTFEL*\n"
            f"├ Equity:      *€{b['equity']:,.2f}*\n"
            f"├ PnL:         *{b['pnl_pct']:+.3f}%*\n"
            f"└ Drawdown:    *{b['dd_pct']:.1f}%* {dd_bar}\n\n"
            f"*HANDEL*\n"
            f"├ Transakcji:  *{b['n_trades']:,}*\n"
            f"├ Win Rate:    *{b['win_rate']:.1f}%*\n"
            f"├ Otwarte:     *{b['open_pos']}*\n"
            f"├ Pary:        *{b['n_pairs']}*\n"
            f"├ Min conf:    *{b['conf_min']:.2f}*\n"
            f"└ Ticków:      *{b['tick_count']:,}*\n\n"
            f"*CIRCUIT BREAKER:* {cb_emoji}\n\n"
        )

        if b["regimes"]:
            txt += "*REŻIMY RYNKOWE*\n"
            for pair, regime in list(b["regimes"].items())[:6]:
                conf = b["confs"].get(pair, 0)
                txt += f"  `{pair:<12}` {regime} ({conf:.0%})\n"
            txt += "\n"

        txt += f"_⏰ {self._ts_str()}_"
        kb = [
            [InlineKeyboardButton("🔄 Odśwież", callback_data="s:brain"),
             InlineKeyboardButton("📋 Pozycje", callback_data="s:positions")],
            [InlineKeyboardButton("◀️ Menu",    callback_data="s:menu")],
        ]
        return txt, kb

    # ── GENESIS ───────────────────────────────────────────────────────────────

    def render_genesis(self) -> tuple:
        g = self.agg.get_genesis_stats()
        txt = (
            f"{LOGO}"
            f"*🧬 GENESIS EVOLUTION ENGINE*\n\n"
            f"*EWOLUCJA*\n"
            f"├ Generacja:     *{g['generation']:,}*\n"
            f"├ Best fitness:  *{g['best_fitness']:.4f}*\n"
            f"├ MAP-Elites:    *{g['map_size']} komórek*\n"
            f"├ Strategia:     *{g['top_strategy']}*\n"
            f"├ Best Sharpe:   *{g['top_sharpe']:.3f}*\n"
            f"└ Best Profit:   *{g['top_profit']:+.2f}%*\n\n"
            f"*WIEDZA*\n"
            f"├ Moduły kodu:   *{g['modules']}*\n"
            f"└ Lekcje:        *{g['lessons']}*\n\n"
            f"_⏰ {self._ts_str()}_"
        )
        kb = [
            [InlineKeyboardButton("🔄 Odśwież", callback_data="s:genesis"),
             InlineKeyboardButton("◀️ Menu",    callback_data="s:menu")],
        ]
        return txt, kb

    # ── OMEGA ─────────────────────────────────────────────────────────────────

    def render_omega(self) -> tuple:
        o = self.agg.get_omega_stats()
        xp_bar  = self._bar(
            min(o["xp"], 12000), 12000, 12
        )
        health_emoji = (
            "🟢" if o["health"] > 80 else
            "🟡" if o["health"] > 50 else "🔴"
        )
        txt = (
            f"{LOGO}"
            f"*🩺 NEXUS OMEGA — SELF-HEALING*\n\n"
            f"*POZIOM*\n"
            f"├ Poziom:   *{o['level']} — {o['level_name']}*\n"
            f"├ XP:       *{o['xp']:,}* (+{o['xp_next']} do awansu)\n"
            f"├ {xp_bar}\n"
            f"├ Seria:    *{o['streak']}* ×{o['streak_b']:.1f} bonus\n"
            f"└ Autonomia:*{o['autonomy']:.0%}*\n\n"
            f"*ZDROWIE SYSTEMU*\n"
            f"├ {health_emoji} Status: *{o['health_st']}* "
            f"({o['health']:.0f}%)\n"
            f"├ Błędy 1h: *{o['errors_1h']}*\n"
            f"└ Krytyczne:*{o['critical']}*\n\n"
            f"*NAPRAWY*\n"
            f"├ Łącznie:  *{o['total_heals']}*\n"
            f"└ Udane:    *{o['succ_heals']}*\n\n"
        )
        if o["recurring"]:
            txt += "*POWRACAJĄCE PROBLEMY*\n"
            for r in o["recurring"][:3]:
                txt += f"  ● {r.get('key','?')[:35]} ×{r.get('count',0)}\n"
            txt += "\n"
        txt += f"_⏰ {self._ts_str()}_"
        kb = [
            [InlineKeyboardButton("🔄 Odśwież", callback_data="s:omega"),
             InlineKeyboardButton("◀️ Menu",    callback_data="s:menu")],
        ]
        return txt, kb

    # ── POSITIONS ─────────────────────────────────────────────────────────────

    def render_positions(self) -> tuple:
        positions = self.agg.get_open_positions()
        txt = f"{LOGO}*📋 OTWARTE POZYCJE*\n\n"
        if positions:
            for p in positions[:12]:
                side_emoji = "⚔️" if p["side"] == "long" else "🛡️"
                pnl_e = "📈" if p["pnl"] >= 0 else "📉"
                pct = (p["pnl"] / (p["entry"] + 1e-10) * 100)
                txt += (
                    f"{side_emoji} *{p['sym']}*\n"
                    f"├ Wejście:  `{p['entry']:.6g}`\n"
                    f"├ Obecna:   `{p['curr']:.6g}`\n"
                    f"├ {pnl_e} PnL:     *€{p['pnl']:+.4f}* ({pct:+.2f}%)\n"
                    f"├ Reżim:    {p['regime']}\n"
                    f"└ Pewność:  {p['conf']:.0%}\n\n"
                )
            total_pnl = sum(p["pnl"] for p in positions)
            txt += f"*Łączny PnL: €{total_pnl:+.4f}*\n\n"
        else:
            txt += "_Brak otwartych pozycji_\n\n"
        txt += f"_🔄 auto-odśwież 3s | ⏰ {self._ts_str()}_"
        kb = [
            [
                InlineKeyboardButton("🔄 Odśwież", callback_data="s:positions"),
                InlineKeyboardButton("⏹️ Stop",    callback_data="stop_auto"),
            ],
            [InlineKeyboardButton("◀️ Menu", callback_data="s:menu")],
        ]
        return txt, kb

    # ── HISTORY ───────────────────────────────────────────────────────────────

    def render_history(self) -> tuple:
        trades = self.agg.get_recent_trades(15)
        txt = f"{LOGO}*📜 OSTATNIE TRANSAKCJE*\n\n"
        if trades:
            for t in trades:
                pnl   = t.get("pnl", 0) or 0
                ppct  = t.get("pnl_pct", 0) or 0
                emoji = "✅" if pnl > 0 else "❌"
                side  = "L" if (t.get("side","") or "").lower() == "long" else "S"
                reason= (t.get("exit_reason","") or "")[:12]
                sym   = (t.get("symbol","") or "")[:12]
                txt += (
                    f"{emoji} *{sym:<12}* [{side}] "
                    f"€{pnl:+.4f} ({ppct:+.2f}%) `{reason}`\n"
                )
        else:
            txt += "_Brak historii transakcji_\n"
        txt += f"\n_⏰ {self._ts_str()}_"
        kb = [
            [InlineKeyboardButton("🔄 Odśwież", callback_data="s:history"),
             InlineKeyboardButton("◀️ Menu",    callback_data="s:menu")],
        ]
        return txt, kb

    # ── ALERTS ────────────────────────────────────────────────────────────────

    def render_alerts(self) -> tuple:
        alerts = self.agg.get_active_alerts()
        txt = f"{LOGO}*🔔 ALERTY SYSTEMU*\n\n"
        for a in alerts:
            txt += f"{a['level']} {a['msg']}\n"
        txt += f"\n_⏰ {self._ts_str()}_"
        kb = [
            [InlineKeyboardButton("🔄 Odśwież", callback_data="s:alerts"),
             InlineKeyboardButton("◀️ Menu",    callback_data="s:menu")],
        ]
        return txt, kb

    # ── SETTINGS ──────────────────────────────────────────────────────────────

    def render_settings(self) -> tuple:
        brain = self._agg_modules()
        mode  = "🟢 PAPER (demo)" if self._is_paper() else "🔴 LIVE (prawdziwy)"
        kraken_key = "✅" if os.getenv("KRAKEN_API_KEY") else "❌"
        bybit_key  = "✅" if os.getenv("BYBIT_API_KEY")  else "❌"
        claude_key = "✅" if os.getenv("ANTHROPIC_API_KEY") else "❌"
        openai_key = "✅" if (os.getenv("OPENAI_API_KEY") or
                              os.getenv("AI_INTEGRATIONS_OPENAI_API_KEY")) else "❌"

        txt = (
            f"{LOGO}"
            f"*⚙️ USTAWIENIA*\n\n"
            f"*TRYB HANDLU*\n"
            f"└ {mode}\n\n"
            f"*KLUCZE API*\n"
            f"├ Kraken:   {kraken_key}\n"
            f"├ Bybit:    {bybit_key}\n"
            f"├ Claude:   {claude_key}\n"
            f"└ OpenAI:   {openai_key}\n\n"
            f"*MODUŁY AKTYWNE*\n"
            f"└ {len(self.agg.get_modules())} zdefiniowanych\n\n"
            f"⚠️ Ustawienia środowiskowe:\n"
            f"`TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`\n"
            f"`ANTHROPIC_API_KEY`, `KRAKEN_API_KEY`\n"
        )
        mode_btn = "🔴 Przełącz LIVE" if self._is_paper() else "🟢 Przełącz PAPER"
        kb = [
            [InlineKeyboardButton(mode_btn, callback_data="toggle_mode")],
            [InlineKeyboardButton("🚨 EMERGENCY STOP", callback_data="emergency_stop")],
            [InlineKeyboardButton("◀️ Menu", callback_data="s:menu")],
        ]
        return txt, kb

    def _agg_modules(self): return self.agg._modules
    def _is_paper(self) -> bool:
        brain = self.agg._modules.get("nexus_prime_brain")
        if brain:
            return getattr(brain, "mode", None) and \
                   getattr(brain.mode, "value", "") == "paper"
        swarm = self.agg._modules.get("nexus_swarm")
        if swarm:
            return getattr(swarm, "paper", True)
        return True

    # ── CHAT INTRO ────────────────────────────────────────────────────────────

    def render_chat_intro(self) -> tuple:
        txt = (
            f"{LOGO}"
            f"*💬 CZAT Z NEXUS AI*\n\n"
            f"Asystent ma dostęp do wszystkich danych systemu.\n"
            f"Możesz pytać o:\n"
            f"• 📊 Status portfela i transakcji\n"
            f"• 🧠 Status modułów i botów\n"
            f"• 📈 Strategie i analizę\n"
            f"• 🩺 Błędy i naprawy systemu\n"
            f"• 💡 Cokolwiek innego!\n\n"
            f"_Pisz normalnie. Wpisz /menu aby wrócić._"
        )
        kb = [[InlineKeyboardButton("🚪 Zakończ czat", callback_data="s:menu")]]
        return txt, kb


# ══════════════════════════════════════════════════════════════════════════════
#  CLAUDE AI ASSISTANT
# ══════════════════════════════════════════════════════════════════════════════

class NexusAIAssistant:
    """Claude-powered assistant with full system context."""

    def __init__(self, agg: NexusAggregator):
        self.agg  = agg
        self._cli = None
        self._history: Dict[int, List[Dict]] = defaultdict(list)
        self._daily_calls = 0
        self._daily_limit = 100
        if CLAUDE_OK and os.getenv("ANTHROPIC_API_KEY"):
            try:
                self._cli = _anthropic_sdk.Anthropic(
                    api_key=os.getenv("ANTHROPIC_API_KEY")
                )
                log.info("🧠 Claude AI assistant ready")
            except Exception as e:
                log.warning(f"Claude init: {e}")

    def _system_prompt(self) -> str:
        port = self.agg.get_portfolio()
        sw   = self.agg.get_swarm_stats()
        br   = self.agg.get_brain_stats()
        om   = self.agg.get_omega_stats()
        return (
            "Jesteś NEXUS AI — inteligentnym asystentem systemu tradingowego "
            "Nexus Prime. Odpowiadasz TYLKO po polsku. "
            "Jesteś ekspertem od kryptowalut, tradingu algorytmicznego i AI.\n\n"
            f"AKTUALNY STAN SYSTEMU:\n"
            f"- Łączne aktywa: €{port['total']:,.2f}\n"
            f"- Dziennie: €{port['daily_pnl']:+,.4f} ({port['daily_pct']:+.3f}%)\n"
            f"- Win Rate: {port['win_rate']:.1f}% ({port['n_trades']} transakcji)\n"
            f"- Swarm: {sw['total']} botów, {sw['t_total']} transakcji, "
            f"WR {sw['win_rate']:.1f}%\n"
            f"- Brain equity: €{br['equity']:.2f}, DD: {br['dd_pct']:.1f}%\n"
            f"- Omega: Lv{om['level']} {om['level_name']}, XP:{om['xp']}, "
            f"zdrowie: {om['health_st']}\n\n"
            "Odpowiadaj zwięźle i konkretnie. Używaj emoji dla czytelności."
        )

    async def chat(self, chat_id: int, message: str) -> str:
        if self._daily_calls >= self._daily_limit:
            return "⚠️ Dzienny limit zapytań do AI wyczerpany. Spróbuj jutro."
        if not self._cli:
            return (
                "⚠️ Claude AI niedostępny.\n"
                "Ustaw `ANTHROPIC_API_KEY` w zmiennych środowiskowych.\n\n"
                f"*Stan systemu:*\n{self._fallback_status()}"
            )
        hist = self._history[chat_id]
        hist.append({"role": "user", "content": message})
        if len(hist) > 20:
            hist[:] = hist[-20:]
        try:
            resp = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self._cli.messages.create(
                    model="claude-sonnet-4-20250514",
                    max_tokens=800,
                    system=self._system_prompt(),
                    messages=hist,
                )
            )
            self._daily_calls += 1
            answer = resp.content[0].text
            hist.append({"role": "assistant", "content": answer})
            return answer
        except Exception as e:
            log.warning(f"Claude API error: {e}")
            return f"⚠️ Błąd AI: {str(e)[:100]}\n\n{self._fallback_status()}"

    def _fallback_status(self) -> str:
        port = self.agg.get_portfolio()
        return (
            f"💰 Aktywa: €{port['total']:,.2f}\n"
            f"📈 Dziennie: €{port['daily_pnl']:+,.4f}\n"
            f"🎯 WR: {port['win_rate']:.1f}%"
        )

    def reset(self, chat_id: int):
        self._history[chat_id] = []


# ══════════════════════════════════════════════════════════════════════════════
#  TELEGRAM BOT — THE SELF-EDITING INTERFACE
# ══════════════════════════════════════════════════════════════════════════════

class NexusTelegramInterface:
    """
    Samoedytujący się interfejs Telegram.

    • Każdy ekran rejestruje się jako aktywny dla danego chatu
    • Tło co N sekund re-renderuje aktywne ekrany i edytuje wiadomość
    • Obsługuje 12 różnych widoków z pełnymi danymi na żywo
    • Powiadomienia push przy alertach krytycznych
    • Czat z Claude z pełnym kontekstem systemu
    """

    REFRESH_INTERVALS: Dict[str, float] = {
        "s:positions": 3.0,
        "s:dashboard": 15.0,
        "s:swarm":     10.0,
        "s:brain":     10.0,
        "s:modules":   20.0,
        "s:alerts":    8.0,
        "s:omega":     15.0,
    }

    def __init__(self):
        self.token   = os.getenv("TELEGRAM_BOT_TOKEN", "")
        self.admin_id= os.getenv("TELEGRAM_CHAT_ID",  "")
        self.app:    Optional[Application] = None

        self.agg     = NexusAggregator()
        self.renderer= ScreenRenderer(self.agg)
        self.ai      = NexusAIAssistant(self.agg)

        # Per-chat state
        self._current_msg:  Dict[int, int]   = {}   # chat_id → message_id
        self._active_screen:Dict[int, str]   = {}   # chat_id → screen_name
        self._chat_mode:    Dict[int, bool]  = {}   # chat_id → in_chat
        self._auto_tasks:   Dict[int, asyncio.Task] = {}

        self._running = False
        self._alert_task: Optional[asyncio.Task] = None
        self._last_alert_hash = ""

        log.info("🚀 NexusTelegramInterface initialized")

    # ── Public API ────────────────────────────────────────────────────────────

    def connect_module(self, name: str, instance: Any):
        self.agg.connect(name, instance)

    async def send_alert(self, message: str):
        """Push critical alert to admin chat."""
        if self.app and self.admin_id:
            with suppress(Exception):
                await self.app.bot.send_message(
                    chat_id=int(self.admin_id),
                    text=f"🚨 *ALERT*\n\n{message}",
                    parse_mode="Markdown",
                )

    # ── Init & Start ──────────────────────────────────────────────────────────

    async def start(self):
        if not TELEGRAM_OK:
            log.error("python-telegram-bot nie zainstalowany!")
            return
        if not self.token:
            log.error("Brak TELEGRAM_BOT_TOKEN w env vars!")
            return

        self.app = Application.builder().token(self.token).build()

        self.app.add_handler(CommandHandler("start",  self._cmd_start))
        self.app.add_handler(CommandHandler("menu",   self._cmd_start))
        self.app.add_handler(CommandHandler("status", self._cmd_status))
        self.app.add_handler(CommandHandler("alert",  self._cmd_alert))
        self.app.add_handler(CallbackQueryHandler(self._on_callback))
        self.app.add_handler(
            MessageHandler(
                filters.TEXT & ~filters.COMMAND, self._on_message
            )
        )
        self.app.add_error_handler(self._on_error)

        self._running = True

        await self.app.initialize()
        await self.app.start()
        await self.app.updater.start_polling(drop_pending_updates=True)

        # Start alert monitor
        self._alert_task = asyncio.create_task(
            self._alert_monitor_loop(), name="alert_monitor"
        )

        if self.admin_id:
            with suppress(Exception):
                await self.app.bot.send_message(
                    chat_id=int(self.admin_id),
                    text=(
                        "🦑 *NEXUS PRIME ONLINE*\n\n"
                        "Interfejs Telegram uruchomiony.\n"
                        "/start — otwórz panel kontrolny"
                    ),
                    parse_mode="Markdown",
                )

        log.info("✅ NexusTelegramInterface ONLINE")

    async def stop(self):
        self._running = False
        for task in self._auto_tasks.values():
            task.cancel()
        if self._alert_task:
            self._alert_task.cancel()
        if self.app:
            await self.app.updater.stop()
            await self.app.stop()
            await self.app.shutdown()
        log.info("🛑 NexusTelegramInterface stopped")

    async def run_forever(self):
        await self.start()
        try:
            while self._running:
                await asyncio.sleep(1)
        except asyncio.CancelledError:
            pass
        finally:
            await self.stop()

    # ── Command handlers ──────────────────────────────────────────────────────

    async def _cmd_start(self, update: Update,
                          context: ContextTypes.DEFAULT_TYPE):
        chat_id = update.effective_chat.id
        self._chat_mode[chat_id]     = False
        self._active_screen[chat_id] = "s:menu"
        self._cancel_auto(chat_id)
        txt, kb = self.renderer.render_menu()
        await self._send_or_edit(chat_id, txt, kb, context.bot)

    async def _cmd_status(self, update: Update,
                           context: ContextTypes.DEFAULT_TYPE):
        port = self.agg.get_portfolio()
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=(
                f"📊 *SZYBKI STATUS*\n\n"
                f"💰 Aktywa: *€{port['total']:,.2f}*\n"
                f"📈 Dziennie: *€{port['daily_pnl']:+,.4f}*\n"
                f"🎯 WR: *{port['win_rate']:.1f}%* "
                f"({port['n_trades']} transakcji)\n"
                f"⏰ {ScreenRenderer._ts_str()}"
            ),
            parse_mode="Markdown",
        )

    async def _cmd_alert(self, update: Update,
                          context: ContextTypes.DEFAULT_TYPE):
        txt, kb = self.renderer.render_alerts()
        await self._send_or_edit(
            update.effective_chat.id, txt, kb, context.bot
        )

    # ── Callback handler ──────────────────────────────────────────────────────

    SCREEN_RENDERERS = {
        "s:menu":      "render_menu",
        "s:dashboard": "render_dashboard",
        "s:modules":   "render_modules",
        "s:exchanges": "render_exchanges",
        "s:swarm":     "render_swarm",
        "s:brain":     "render_brain",
        "s:genesis":   "render_genesis",
        "s:omega":     "render_omega",
        "s:positions": "render_positions",
        "s:history":   "render_history",
        "s:alerts":    "render_alerts",
        "s:settings":  "render_settings",
        "s:chat":      "render_chat_intro",
    }

    async def _on_callback(self, update: Update,
                            context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        chat_id = update.effective_chat.id
        data    = query.data

        # Cancel auto-refresh when navigating away (except within same screen)
        if data not in ("stop_auto",) and \
           self._active_screen.get(chat_id) != data:
            self._cancel_auto(chat_id)

        if data in self.SCREEN_RENDERERS:
            if data == "s:chat":
                self._chat_mode[chat_id] = True
                self.ai.reset(chat_id)
            else:
                self._chat_mode[chat_id] = False

            self._active_screen[chat_id] = data
            render_fn = getattr(self.renderer, self.SCREEN_RENDERERS[data])
            txt, kb   = render_fn()
            await self._send_or_edit(chat_id, txt, kb, context.bot)

            # Start auto-refresh if interval defined
            interval = self.REFRESH_INTERVALS.get(data)
            if interval and data not in ("s:menu", "s:history",
                                          "s:genesis", "s:exchanges",
                                          "s:settings", "s:chat"):
                self._start_auto(chat_id, data, interval, context.bot)

        elif data == "stop_auto":
            self._cancel_auto(chat_id)
            # Re-render without auto
            screen = self._active_screen.get(chat_id, "s:menu")
            if screen in self.SCREEN_RENDERERS:
                render_fn = getattr(self.renderer, self.SCREEN_RENDERERS[screen])
                txt, kb   = render_fn()
                await self._send_or_edit(chat_id, txt, kb, context.bot)

        elif data == "toggle_mode":
            await self._toggle_mode(chat_id, context.bot)

        elif data == "emergency_stop":
            await self._emergency_stop(chat_id, context.bot)

    # ── Message handler (chat) ────────────────────────────────────────────────

    async def _on_message(self, update: Update,
                           context: ContextTypes.DEFAULT_TYPE):
        chat_id = update.effective_chat.id
        text    = (update.message.text or "").strip()

        if text.lower() in ("/start", "/menu", "menu"):
            self._chat_mode[chat_id] = False
            await self._cmd_start(update, context)
            return

        if not self._chat_mode.get(chat_id):
            return

        # Delete user message to keep chat clean
        with suppress(Exception):
            await update.message.delete()

        # Show typing indicator
        thinking = await context.bot.send_message(
            chat_id=chat_id, text="🤔 _Myślę..._",
            parse_mode="Markdown"
        )

        answer = await self.ai.chat(chat_id, text)

        # Delete thinking message
        with suppress(Exception):
            await context.bot.delete_message(chat_id, thinking.message_id)

        kb = [
            [
                InlineKeyboardButton("🔄 Nowe pytanie", callback_data="s:chat"),
                InlineKeyboardButton("◀️ Menu",         callback_data="s:menu"),
            ]
        ]
        await context.bot.send_message(
            chat_id=chat_id,
            text=f"🤖 {answer}",
            reply_markup=InlineKeyboardMarkup(kb),
            parse_mode="Markdown",
        )

    # ── Auto-refresh ──────────────────────────────────────────────────────────

    def _start_auto(self, chat_id: int, screen: str,
                    interval: float, bot: Bot):
        self._cancel_auto(chat_id)
        self._auto_tasks[chat_id] = asyncio.create_task(
            self._auto_refresh_loop(chat_id, screen, interval, bot),
            name=f"auto_{chat_id}",
        )

    def _cancel_auto(self, chat_id: int):
        task = self._auto_tasks.pop(chat_id, None)
        if task:
            task.cancel()

    async def _auto_refresh_loop(self, chat_id: int, screen: str,
                                   interval: float, bot: Bot):
        try:
            while True:
                await asyncio.sleep(interval)
                if self._active_screen.get(chat_id) != screen:
                    break
                if self._chat_mode.get(chat_id):
                    break
                render_fn = getattr(
                    self.renderer,
                    self.SCREEN_RENDERERS.get(screen, "render_menu")
                )
                txt, kb = render_fn()
                await self._send_or_edit(chat_id, txt, kb, bot)
        except asyncio.CancelledError:
            pass
        except Exception as e:
            log.debug(f"auto_refresh error [{chat_id}]: {e}")

    # ── Alert monitor ─────────────────────────────────────────────────────────

    async def _alert_monitor_loop(self):
        """Push critical alerts to admin without user requesting."""
        while self._running:
            await asyncio.sleep(30)
            try:
                alerts = self.agg.get_active_alerts()
                critical = [a for a in alerts
                            if a["level"] in ("🚨", "🛑")]
                if not critical:
                    continue
                h = "|".join(a["msg"] for a in critical)
                if h == self._last_alert_hash:
                    continue
                self._last_alert_hash = h
                if self.admin_id and self.app:
                    msg = "\n".join(f"{a['level']} {a['msg']}"
                                    for a in critical)
                    with suppress(Exception):
                        await self.app.bot.send_message(
                            chat_id=int(self.admin_id),
                            text=f"🚨 *ALERT SYSTEMU*\n\n{msg}",
                            parse_mode="Markdown",
                        )
            except Exception:
                pass

    # ── Control actions ───────────────────────────────────────────────────────

    async def _toggle_mode(self, chat_id: int, bot: Bot):
        brain = self.agg._modules.get("nexus_prime_brain")
        swarm = self.agg._modules.get("nexus_swarm")
        changed = False
        if brain:
            from nexus_prime_brain import BrainMode
            brain.mode = (BrainMode.LIVE if brain.mode == BrainMode.PAPER
                          else BrainMode.PAPER)
            changed = True
        if swarm:
            swarm.paper = not swarm.paper
            changed = True
        mode = "PAPER" if self.renderer._is_paper() else "LIVE"
        txt  = (
            f"🔄 *Tryb zmieniony na: {mode}*\n"
            f"{'⚠️ UWAGA: Prawdziwy handel!' if mode == 'LIVE' else '✅ Tryb bezpieczny.'}"
        )
        with suppress(Exception):
            await bot.send_message(chat_id=chat_id, text=txt,
                                    parse_mode="Markdown")
        if changed:
            txt2, kb2 = self.renderer.render_settings()
            await self._send_or_edit(chat_id, txt2, kb2, bot)

    async def _emergency_stop(self, chat_id: int, bot: Bot):
        stopped = []
        for name, inst in self.agg._modules.items():
            for attr in ["running", "_running"]:
                if hasattr(inst, attr):
                    setattr(inst, attr, False)
                    stopped.append(name)
                    break
        swarm = self.agg._modules.get("nexus_swarm")
        if swarm:
            swarm._global_halt = True
        txt = (
            f"🚨 *EMERGENCY STOP WYKONANY*\n\n"
            f"Zatrzymane moduły:\n"
            + "\n".join(f"  ❌ {m}" for m in stopped) +
            f"\n\n_Aby wznowić — zrestartuj system._"
        )
        await bot.send_message(chat_id=chat_id, text=txt,
                                parse_mode="Markdown")
        log.warning(f"🚨 EMERGENCY STOP wykonany przez {chat_id}")

    # ── Core send/edit ────────────────────────────────────────────────────────

    async def _send_or_edit(self, chat_id: int, text: str,
                              keyboard: list, bot: Bot,
                              parse_mode: str = "Markdown"):
        markup = InlineKeyboardMarkup(keyboard) if keyboard else None
        # Trim text to Telegram limit
        if len(text) > 4096:
            text = text[:4090] + "\n_..._"

        if chat_id in self._current_msg:
            try:
                await bot.edit_message_text(
                    chat_id=chat_id,
                    message_id=self._current_msg[chat_id],
                    text=text,
                    reply_markup=markup,
                    parse_mode=parse_mode,
                )
                return
            except BadRequest as e:
                if "message is not modified" in str(e).lower():
                    return   # Same content, skip
            except RetryAfter as e:
                await asyncio.sleep(e.retry_after + 1)
            except TelegramError:
                pass   # Fall through to delete & resend

        # Delete old message
        if chat_id in self._current_msg:
            with suppress(Exception):
                await bot.delete_message(
                    chat_id=chat_id,
                    message_id=self._current_msg[chat_id]
                )

        try:
            msg = await bot.send_message(
                chat_id=chat_id,
                text=text,
                reply_markup=markup,
                parse_mode=parse_mode,
            )
            self._current_msg[chat_id] = msg.message_id
        except Exception as e:
            log.error(f"send_message [{chat_id}]: {e}")

    # ── Error handler ─────────────────────────────────────────────────────────

    async def _on_error(self, update: Any,
                         context: ContextTypes.DEFAULT_TYPE):
        err = context.error
        log.warning(f"Telegram error: {err}")
        if update and hasattr(update, "effective_chat") and update.effective_chat:
            with suppress(Exception):
                await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text="⚠️ Wystąpił błąd. Wpisz /start aby wrócić.",
                )


# ══════════════════════════════════════════════════════════════════════════════
#  SINGLETON & INTEGRATION HELPER
# ══════════════════════════════════════════════════════════════════════════════

_instance: Optional[NexusTelegramInterface] = None


def get_interface() -> NexusTelegramInterface:
    global _instance
    if _instance is None:
        _instance = NexusTelegramInterface()
    return _instance


def connect_all_modules(
    brain=None, swarm=None, data_engine=None,
    genesis=None, omega=None, kraken_god=None,
    quantum_trader=None, advanced_trading=None,
    ai_brain=None,
) -> NexusTelegramInterface:
    """
    One-call setup: wire all running module instances to the TG interface.

    Example:
        from telegram_interface import connect_all_modules
        tg = connect_all_modules(brain=my_brain, swarm=my_swarm)
        await tg.start()
    """
    iface = get_interface()
    mapping = {
        "nexus_prime_brain":    brain,
        "nexus_swarm":          swarm,
        "nexus_data_engine":    data_engine,
        "nexus_genesis_engine": genesis,
        "self_healing_engine":  omega,
        "kraken_god":           kraken_god,
        "quantum_trader":       quantum_trader,
        "advanced_trading":     advanced_trading,
        "ai_trading_brain":     ai_brain,
    }
    for name, inst in mapping.items():
        if inst is not None:
            iface.connect_module(name, inst)
    return iface


# ══════════════════════════════════════════════════════════════════════════════
#  BACKWARD COMPATIBILITY  (drop-in for old KrakenTelegramInterface)
# ══════════════════════════════════════════════════════════════════════════════

class KrakenTelegramInterface(NexusTelegramInterface):
    """Drop-in replacement for the original interface."""
    def __init__(self, trading_system=None):
        super().__init__()
        if trading_system:
            self.connect_module("nexus_prime_brain", trading_system)
            self.connect_module("nexus_swarm",       trading_system)


def get_kraken_interface(trading_system=None) -> KrakenTelegramInterface:
    return KrakenTelegramInterface(trading_system)


# ══════════════════════════════════════════════════════════════════════════════
#  CLI ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════

async def _main():
    import argparse
    parser = argparse.ArgumentParser(
        description="NEXUS PRIME Telegram Interface"
    )
    parser.add_argument("--demo", action="store_true",
                        help="Uruchom w trybie demo (bez modułów)")
    args = parser.parse_args()

    if not os.getenv("TELEGRAM_BOT_TOKEN"):
        print("❌ Brak TELEGRAM_BOT_TOKEN\n"
              "   Ustaw: export TELEGRAM_BOT_TOKEN=your_token_here")
        return

    iface = get_interface()

    if args.demo:
        log.info("🎮 Tryb demo — bez podłączonych modułów")
    else:
        # Try to auto-import available modules
        for mod_name, cls_name in [
            ("nexus_prime_brain",    "NexusPrimeBrain"),
            ("nexus_swarm",         "SwarmOrchestrator"),
            ("nexus_genesis_engine","NexusGenesisEngine"),
            ("self_healing_engine", "SelfHealingEngine"),
        ]:
            try:
                mod = __import__(mod_name)
                log.info(f"📦 Imported {mod_name}")
            except ImportError:
                pass

    log.info("🚀 Starting NEXUS PRIME Telegram Interface...")
    await iface.run_forever()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s │ %(name)-20s │ %(levelname)-8s │ %(message)s"
    )
    asyncio.run(_main())
