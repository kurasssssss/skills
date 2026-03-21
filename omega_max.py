#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════════════════════════════╗
║                                                                                          ║
║  ███╗   ██╗███████╗██╗  ██╗██╗   ██╗███████╗    ██████╗ ██████╗ ██╗███╗   ███╗███████╗ ║
║  ████╗  ██║██╔════╝╚██╗██╔╝██║   ██║██╔════╝    ██╔══██╗██╔══██╗██║████╗ ████║██╔════╝ ║
║  ██╔██╗ ██║█████╗   ╚███╔╝ ██║   ██║███████╗    ██████╔╝██████╔╝██║██╔████╔██║█████╗   ║
║  ██║╚██╗██║██╔══╝   ██╔██╗ ██║   ██║╚════██║    ██╔═══╝ ██╔══██╗██║██║╚██╔╝██║██╔══╝   ║
║  ██║ ╚████║███████╗██╔╝ ██╗╚██████╔╝███████║    ██║     ██║  ██║██║██║ ╚═╝ ██║███████╗ ║
║  ╚═╝  ╚═══╝╚══════╝╚═╝  ╚═╝ ╚═════╝ ╚══════╝    ╚═╝     ╚═╝  ╚═╝╚═╝╚═╝     ╚═╝╚══════╝ ║
║                                                                                          ║
║   ██████╗ ███╗   ███╗███████╗ ██████╗  █████╗     ███╗   ███╗ █████╗ ██╗  ██╗          ║
║  ██╔═══██╗████╗ ████║██╔════╝██╔════╝ ██╔══██╗    ████╗ ████║██╔══██╗╚██╗██╔╝          ║
║  ██║   ██║██╔████╔██║█████╗  ██║  ███╗███████║    ██╔████╔██║███████║ ╚███╔╝           ║
║  ██║   ██║██║╚██╔╝██║██╔══╝  ██║   ██║██╔══██║    ██║╚██╔╝██║██╔══██║ ██╔██╗           ║
║  ╚██████╔╝██║ ╚═╝ ██║███████╗╚██████╔╝██║  ██║    ██║ ╚═╝ ██║██║  ██║██╔╝ ██╗          ║
║   ╚═════╝ ╚═╝     ╚═╝╚══════╝ ╚═════╝ ╚═╝  ╚═╝    ╚═╝     ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝          ║
║                                                                                          ║
║  v6.0 — MAXIMUM INTEGRATION  ·  Pełna synergia wszystkich modułów systemu              ║
╚══════════════════════════════════════════════════════════════════════════════════════════╝

ARCHITEKTURA MAXIMALNA:

  WARSTWA 0 — DATA & INTELLIGENCE
  ┌─────────────────────────────────────────────────────────────────────────┐
  │  NexusDataEngine  ─  IndicatorEngine  ─  CorrelationEngine             │
  │  SentimentCollector  ─  MacroCollector  ─  WebSocketEngine             │
  │  LiveDataFeeder  ─  15 giełd  ─  zero API key dla danych               │
  └─────────────────────────────────────────────────────────────────────────┘

  WARSTWA 1 — SIGNAL GENERATION
  ┌─────────────────────────────────────────────────────────────────────────┐
  │  PatternEngine(LSTM+CNN+Orderbook)  ─  CyclicPatternDetector           │
  │  GeneticMutator  ─  SignalEngineFactory  ─  OmegaRLOrchestrator        │
  │  21 Soul Engines RL: PPO·A3C·DQN·SAC·TD3·APEX·PHANTOM·STORM·ORACLE... │
  └─────────────────────────────────────────────────────────────────────────┘

  WARSTWA 2 — TRADING MODULES (każdy oddzielny + własne połączenie)
  ┌───────────┐ ┌───────────┐ ┌───────────┐ ┌───────────┐ ┌───────────┐
  │  SWARM    │ │ ARBITRAGE │ │  SWING    │ │  BRAIN    │ │  GOD      │
  │ 1000 bots │ │cross-ex   │ │ 7-layer   │ │ 11 layers │ │8 neural   │
  │ ultra-fast│ │arb+tri+st │ │ x10 lev   │ │ meta-AI   │ │+15 RL     │
  └─────┬─────┘ └─────┬─────┘ └─────┬─────┘ └─────┬─────┘ └─────┬─────┘
        │             │             │             │             │
  WARSTWA 3 — SHARED KNOWLEDGE & CROSS-LEARNING
  ┌─────────────────────────────────────────────────────────────────────────┐
  │  SharedKnowledgeDB  ─  CrossLearningEngine  ─  AdaptiveWeightEngine    │
  │  WinningSignalPropagator  ─  SymbolScorer  ─  StrategyGenome          │
  └─────────────────────────────────────────────────────────────────────────┘

  WARSTWA 4 — EVOLUTION & SELF-IMPROVEMENT
  ┌─────────────────────────────────────────────────────────────────────────┐
  │  NexusGenesisEngine(NSGA-II + MAP-Elites + CouncilOfMinds)            │
  │  SelfHealingEngine(NeuralLogAnalyzer + OmegaAutoFixer + ClaudeHealer) │
  │  MergedGauntlet(UnifiedStressTest + AdversarialTrainer + Curriculum)  │
  │  UltimateTraining(12 regimes + 47 events + 5yr synthetic data)         │
  └─────────────────────────────────────────────────────────────────────────┘

  WARSTWA 5 — CONTROL & MONITORING
  ┌─────────────────────────────────────────────────────────────────────────┐
  │  OmegaTelegramBridge  ─  NexusOmegaAgent  ─  LiveEventPusher          │
  │  MasterConsole(live TUI)  ─  FastAPI REST  ─  WebSocket broadcast      │
  │  SelfHealingOrchestrator  ─  HealthOracle  ─  CircuitGuardian         │
  └─────────────────────────────────────────────────────────────────────────┘
"""

from __future__ import annotations

import ast
import asyncio
import contextlib
import importlib
import importlib.util
import inspect
import json
import logging
import math
import os
import random
import signal
import sqlite3
import subprocess
import sys
import textwrap
import time
import traceback
import uuid
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple, Type

import numpy as np

try:
    import ccxt.async_support as ccxt_async
    import ccxt
    HAS_CCXT = True
except ImportError:
    HAS_CCXT = False

# ─── Dirs ─────────────────────────────────────────────────────────────────────
for _d in [
    "logs", "omega_state", "omega_state/snapshots", "omega_state/modules",
    "omega_state/genomes", "omega_state/strategies", "omega_state/rl_models",
    "rl_models", "brain_state", "brain_state/models", "training_logs"
]:
    Path(_d).mkdir(parents=True, exist_ok=True)

# ─── Logging ──────────────────────────────────────────────────────────────────
_LOG_PATH = f"logs/omega_max_{int(time.time())}.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(levelname)-8s │ %(name)-26s │ %(message)s",
    datefmt="%H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(_LOG_PATH, encoding="utf-8"),
    ],
)
log = logging.getLogger("OMEGA·MAX")
UTC = timezone.utc

# ─── ANSI ─────────────────────────────────────────────────────────────────────
CY="\033[96m"; GR="\033[92m"; YE="\033[93m"; RD="\033[91m"
DM="\033[2m";  BD="\033[1m";  WH="\033[97m"; GD="\033[33m"
PU="\033[95m"; BL="\033[94m"; RS="\033[0m";  CLEAR="\033[2J\033[H"


# ══════════════════════════════════════════════════════════════════════════════
#  MODULE LOADER — dynamiczny import wszystkich modułów systemu
# ══════════════════════════════════════════════════════════════════════════════

class ModuleLoader:
    """
    Dynamicznie ładuje wszystkie moduły Nexus Prime.
    Graceful fallback — jeśli moduł nie dostępny, loguje i kontynuuje.
    """

    def __init__(self):
        self._cache: Dict[str, Any] = {}
        self._failed: Set[str] = set()
        self.log = logging.getLogger("ModuleLoader")

    def load(self, module_name: str, file_path: str) -> Optional[Any]:
        """Ładuje moduł Python z pliku. Cache'uje wynik."""
        if module_name in self._cache:
            return self._cache[module_name]
        if module_name in self._failed:
            return None

        path = Path(file_path)
        if not path.exists():
            self.log.debug(f"[{module_name}] plik nie istnieje: {file_path}")
            self._failed.add(module_name)
            return None

        try:
            spec = importlib.util.spec_from_file_location(module_name, str(path))
            if spec and spec.loader:
                mod = importlib.util.module_from_spec(spec)
                sys.modules[module_name] = mod
                spec.loader.exec_module(mod)
                self._cache[module_name] = mod
                self.log.info(f"  ✅ [{module_name}] załadowany")
                return mod
        except Exception as e:
            self.log.warning(f"  ⚠ [{module_name}] błąd ładowania: {str(e)[:80]}")
            self._failed.add(module_name)
        return None

    def get(self, name: str, attr: str, default=None):
        """Pobiera atrybut z załadowanego modułu."""
        mod = self._cache.get(name)
        return getattr(mod, attr, default) if mod else default

    @property
    def loaded(self) -> List[str]:
        return list(self._cache.keys())

    @property
    def failed(self) -> List[str]:
        return list(self._failed)


# Globalny loader
ML = ModuleLoader()


# ══════════════════════════════════════════════════════════════════════════════
#  SHARED KNOWLEDGE DATABASE — rdzeń systemu uczenia
# ══════════════════════════════════════════════════════════════════════════════

class SharedKnowledgeDB:
    """
    SQLite WAL-mode baza wiedzy wspólna dla WSZYSTKICH modułów.

    Przechowuje:
    - Wyniki każdej transakcji ze wszystkich modułów
    - Skuteczne wzorce sygnałów (które warstwy/wskaźniki były aktywne)
    - Genomy strategii z wynikami fitness (Genesis Engine)
    - Parametry RL engines po każdym treningu
    - Adaptacyjne wagi kapitałowe modułów
    - Blacklistę par i giełd z ciągłymi stratami
    - Metryki cross-module do ewolucji strategii
    """

    def __init__(self, path: str = "omega_state/omega_knowledge.db"):
        self.path = path
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA synchronous=NORMAL")
        self._init_schema()
        log.info(f"🗄  SharedKnowledgeDB: {path}")

    def _init_schema(self):
        self.conn.executescript("""
        -- ══ TRANSAKCJE — każda zamknięta pozycja ══════════════════════════
        CREATE TABLE IF NOT EXISTS trades (
            id           TEXT PRIMARY KEY,
            module       TEXT NOT NULL,
            strategy     TEXT,
            exchange     TEXT,
            symbol       TEXT,
            direction    TEXT,
            entry        REAL,
            exit_price   REAL,
            pnl_pct      REAL,
            pnl_usd      REAL,
            duration_s   REAL,
            close_why    TEXT,
            confidence   REAL,
            leverage     REAL DEFAULT 1.0,
            regime       TEXT,           -- wykryty reżim rynkowy
            signal_json  TEXT,           -- JSON aktywnych wskaźników
            rl_action    INTEGER,        -- decyzja RL engine (-1/0/1)
            rl_engine    TEXT,           -- który RL engine zdecydował
            pattern_type TEXT,           -- wzorzec cenowy jeśli wykryty
            ts_open      INTEGER,
            ts_close     INTEGER
        );
        CREATE INDEX IF NOT EXISTS idx_trades_module  ON trades(module);
        CREATE INDEX IF NOT EXISTS idx_trades_symbol  ON trades(symbol);
        CREATE INDEX IF NOT EXISTS idx_trades_ts      ON trades(ts_close);

        -- ══ SYGNAŁY WYGRYWAJĄCE — cross-module learning ════════════════════
        CREATE TABLE IF NOT EXISTS winning_signals (
            id           TEXT PRIMARY KEY,
            module       TEXT,
            symbol       TEXT,
            exchange     TEXT,
            direction    TEXT,
            signal_json  TEXT,           -- JSON wskaźników które były aktywne
            confidence   REAL,
            pnl_pct      REAL,
            regime       TEXT,
            ts           INTEGER
        );

        -- ══ GENOMY STRATEGII — Genesis Engine ══════════════════════════════
        CREATE TABLE IF NOT EXISTS strategy_genomes (
            id           TEXT PRIMARY KEY,
            source       TEXT,           -- genesis/mutation/evolution/manual
            genome_json  TEXT,           -- pełny genom jako JSON
            fitness      REAL,
            sharpe       REAL,
            max_dd       REAL,
            win_rate     REAL,
            n_trades     INTEGER,
            generation   INTEGER DEFAULT 0,
            active       INTEGER DEFAULT 0,  -- 1 = aktywnie używany
            ts_created   INTEGER,
            ts_eval      INTEGER
        );

        -- ══ PARAMETRY RL ENGINES — stan po treningu ══════════════════════════
        CREATE TABLE IF NOT EXISTS rl_snapshots (
            id           TEXT PRIMARY KEY,
            engine_name  TEXT,
            pair         TEXT,
            params_json  TEXT,           -- wagi sieci, parametry
            reward_avg   REAL,
            episodes     INTEGER,
            ts           INTEGER
        );

        -- ══ STATYSTYKI PER MODUŁ ═══════════════════════════════════════════
        CREATE TABLE IF NOT EXISTS module_stats (
            module       TEXT PRIMARY KEY,
            n_trades     INTEGER DEFAULT 0,
            n_wins       INTEGER DEFAULT 0,
            total_pnl    REAL    DEFAULT 0.0,
            avg_pnl_pct  REAL    DEFAULT 0.0,
            max_dd       REAL    DEFAULT 0.0,
            sharpe       REAL    DEFAULT 0.0,
            capital_weight REAL  DEFAULT 1.0,  -- adaptacyjna waga kapitału
            confidence_adj REAL  DEFAULT 0.0,  -- korekcja progu wejścia
            best_regime  TEXT    DEFAULT '',    -- w którym reżimie najlepszy
            last_update  INTEGER
        );

        -- ══ OCENY SYMBOLI ═══════════════════════════════════════════════════
        CREATE TABLE IF NOT EXISTS symbol_scores (
            symbol       TEXT PRIMARY KEY,
            exchange     TEXT,
            score        REAL DEFAULT 0.5,
            total_trades INTEGER DEFAULT 0,
            wins         INTEGER DEFAULT 0,
            losses       INTEGER DEFAULT 0,
            avg_pnl_pct  REAL    DEFAULT 0.0,
            best_module  TEXT    DEFAULT '',
            best_regime  TEXT    DEFAULT '',
            blacklisted  INTEGER DEFAULT 0,
            last_update  INTEGER
        );

        -- ══ PARAMETRY HOT — wymiana wiedzy w czasie rzeczywistym ════════════
        CREATE TABLE IF NOT EXISTS hot_params (
            key          TEXT PRIMARY KEY,
            value        TEXT,           -- JSON
            source       TEXT,
            ts           INTEGER
        );

        -- ══ HEARTBEATY MODUŁÓW ═══════════════════════════════════════════════
        CREATE TABLE IF NOT EXISTS module_heartbeats (
            module       TEXT PRIMARY KEY,
            pid          INTEGER,
            status       TEXT,
            n_open_pos   INTEGER DEFAULT 0,
            n_trades     INTEGER DEFAULT 0,
            pnl_usd      REAL    DEFAULT 0.0,
            win_rate     REAL    DEFAULT 0.0,
            active_pairs TEXT    DEFAULT '',
            error_msg    TEXT    DEFAULT '',
            last_hb      INTEGER
        );

        -- ══ LOGI EWOLUCJI — Genesis Engine progress ═══════════════════════
        CREATE TABLE IF NOT EXISTS evolution_log (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            generation   INTEGER,
            best_fitness REAL,
            avg_fitness  REAL,
            n_mutations  INTEGER,
            n_survivors  INTEGER,
            best_genome  TEXT,
            ts           INTEGER
        );

        -- ══ BŁĘDY I NAPRAWY — Self-Healing log ════════════════════════════
        CREATE TABLE IF NOT EXISTS heal_log (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            module       TEXT,
            error_type   TEXT,
            error_msg    TEXT,
            heal_action  TEXT,
            success      INTEGER,
            ts           INTEGER
        );

        -- ══ WYNIKI TRENINGU GAUNTLET ════════════════════════════════════════
        CREATE TABLE IF NOT EXISTS gauntlet_results (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            level        INTEGER,
            regime       TEXT,
            engine_id    TEXT,
            reward       REAL,
            win_rate     REAL,
            n_trades     INTEGER,
            ts           INTEGER
        );
        """)
        self.conn.commit()

    # ── Zapis transakcji ──────────────────────────────────────────────────────

    def record_trade(
        self, module: str, exchange: str, symbol: str,
        direction: str, entry: float, exit_price: float,
        pnl_pct: float, pnl_usd: float, duration_s: float,
        close_why: str, confidence: float = 0.0,
        leverage: float = 1.0, regime: str = "",
        signal_data: dict = None, rl_action: int = 0,
        rl_engine: str = "", pattern_type: str = "",
        strategy: str = ""
    ) -> str:
        tid = uuid.uuid4().hex[:14]
        now = int(time.time() * 1000)
        sig_json = json.dumps(signal_data or {})

        self.conn.execute("""
            INSERT OR IGNORE INTO trades VALUES
            (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (tid, module, strategy, exchange, symbol, direction,
              entry, exit_price, pnl_pct, pnl_usd, duration_s,
              close_why, confidence, leverage, regime, sig_json,
              rl_action, rl_engine, pattern_type,
              now - int(duration_s * 1000), now))

        # Aktualizuj symbol score
        w, l = (1, 0) if pnl_usd >= 0 else (0, 1)
        self.conn.execute("""
            INSERT INTO symbol_scores
            (symbol,exchange,score,total_trades,wins,losses,avg_pnl_pct,last_update)
            VALUES (?,?,0.5,1,?,?,?,?)
            ON CONFLICT(symbol) DO UPDATE SET
                total_trades = total_trades+1,
                wins   = wins+?,
                losses = losses+?,
                avg_pnl_pct = (avg_pnl_pct*(total_trades-1)+?) / total_trades,
                score  = CAST(wins+? AS REAL)/(total_trades+1),
                best_module = CASE WHEN ? > score THEN ? ELSE best_module END,
                last_update = ?
        """, (symbol, exchange, w, l, pnl_pct, now,
              w, l, pnl_pct, confidence, confidence, module, now))

        # Wzorzec wygrywający
        if pnl_pct > 0.003 and signal_data:
            self.conn.execute("""
                INSERT OR IGNORE INTO winning_signals
                VALUES (?,?,?,?,?,?,?,?,?,?)
            """, (uuid.uuid4().hex[:10], module, symbol, exchange, direction,
                  sig_json, confidence, pnl_pct, regime, now))

        self.conn.commit()
        self._update_module_stats(module)
        return tid

    def _update_module_stats(self, module: str):
        row = self.conn.execute("""
            SELECT COUNT(*),
                   SUM(CASE WHEN pnl_usd>0 THEN 1 ELSE 0 END),
                   SUM(pnl_usd), AVG(pnl_pct)
            FROM trades WHERE module=? AND ts_close > ?
        """, (module, int((time.time()-86400)*1000))).fetchone()

        if not row or not row[0]: return
        n, wins, total, avg = row
        wr = (wins or 0) / max(n, 1)
        weight = max(0.2, min(3.0, 0.3 + wr * 2.4))  # 0.2 – 3.0

        self.conn.execute("""
            INSERT INTO module_stats
            (module,n_trades,n_wins,total_pnl,avg_pnl_pct,capital_weight,last_update)
            VALUES (?,?,?,?,?,?,?)
            ON CONFLICT(module) DO UPDATE SET
                n_trades=?, n_wins=?, total_pnl=?, avg_pnl_pct=?,
                capital_weight=?, last_update=?
        """, (module, n, wins or 0, total or 0, avg or 0, weight,
              int(time.time()*1000),
              n, wins or 0, total or 0, avg or 0, weight,
              int(time.time()*1000)))
        self.conn.commit()

    # ── Zapis genomu ──────────────────────────────────────────────────────────

    def save_genome(self, genome_json: str, fitness: float,
                    sharpe: float, max_dd: float, win_rate: float,
                    n_trades: int, generation: int = 0,
                    source: str = "genesis") -> str:
        gid = uuid.uuid4().hex[:12]
        self.conn.execute("""
            INSERT OR IGNORE INTO strategy_genomes VALUES
            (?,?,?,?,?,?,?,?,?,0,?,?)
        """, (gid, source, genome_json, fitness, sharpe, max_dd,
              win_rate, n_trades, generation,
              int(time.time()*1000), int(time.time()*1000)))
        self.conn.commit()
        return gid

    def get_best_genome(self) -> Optional[Dict]:
        row = self.conn.execute("""
            SELECT genome_json, fitness, sharpe, win_rate, generation
            FROM strategy_genomes ORDER BY fitness DESC LIMIT 1
        """).fetchone()
        if not row: return None
        return {"genome": json.loads(row[0]), "fitness": row[1],
                "sharpe": row[2], "win_rate": row[3], "generation": row[4]}

    def get_top_genomes(self, n: int = 10) -> List[Dict]:
        rows = self.conn.execute("""
            SELECT genome_json, fitness, sharpe, win_rate, n_trades
            FROM strategy_genomes ORDER BY fitness DESC LIMIT ?
        """, (n,)).fetchall()
        return [{"genome": json.loads(r[0]), "fitness": r[1],
                 "sharpe": r[2], "win_rate": r[3], "n_trades": r[4]}
                for r in rows]

    # ── Hot params ────────────────────────────────────────────────────────────

    def set_param(self, key: str, value: Any, source: str = ""):
        self.conn.execute("""
            INSERT INTO hot_params VALUES (?,?,?,?)
            ON CONFLICT(key) DO UPDATE SET value=?,source=?,ts=?
        """, (key, json.dumps(value), source, int(time.time()*1000),
              json.dumps(value), source, int(time.time()*1000)))
        self.conn.commit()

    def get_param(self, key: str, default=None) -> Any:
        row = self.conn.execute(
            "SELECT value FROM hot_params WHERE key=?", (key,)).fetchone()
        if row:
            try: return json.loads(row[0])
            except: return row[0]
        return default

    # ── Heartbeat ─────────────────────────────────────────────────────────────

    def heartbeat(self, module: str, pid: int = 0, status: str = "running",
                  n_open: int = 0, n_trades: int = 0, pnl_usd: float = 0.0,
                  win_rate: float = 0.0, active_pairs: str = "",
                  error: str = ""):
        self.conn.execute("""
            INSERT INTO module_heartbeats VALUES (?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(module) DO UPDATE SET
                pid=?,status=?,n_open_pos=?,n_trades=?,pnl_usd=?,
                win_rate=?,active_pairs=?,error_msg=?,last_hb=?
        """, (module, pid, status, n_open, n_trades, pnl_usd,
              win_rate, active_pairs, error, int(time.time()*1000),
              pid, status, n_open, n_trades, pnl_usd,
              win_rate, active_pairs, error, int(time.time()*1000)))
        self.conn.commit()

    # ── Gauntlet ──────────────────────────────────────────────────────────────

    def save_gauntlet_result(self, level: int, regime: str, engine_id: str,
                              reward: float, win_rate: float, n_trades: int):
        self.conn.execute("""
            INSERT INTO gauntlet_results VALUES (NULL,?,?,?,?,?,?,?)
        """, (level, regime, engine_id, reward, win_rate, n_trades,
              int(time.time()*1000)))
        self.conn.commit()

    # ── Heal log ──────────────────────────────────────────────────────────────

    def log_heal(self, module: str, error_type: str, error_msg: str,
                 heal_action: str, success: bool):
        self.conn.execute("""
            INSERT INTO heal_log VALUES (NULL,?,?,?,?,?,?)
        """, (module, error_type, error_msg[:200], heal_action,
              1 if success else 0, int(time.time()*1000)))
        self.conn.commit()

    # ── Odczyty ───────────────────────────────────────────────────────────────

    def get_module_stats(self) -> List[Dict]:
        rows = self.conn.execute("""
            SELECT mh.module, mh.pid, mh.status, mh.n_open_pos, mh.n_trades,
                   mh.pnl_usd, mh.win_rate, mh.last_hb, mh.error_msg,
                   COALESCE(ms.capital_weight,1.0) as weight,
                   COALESCE(ms.avg_pnl_pct,0.0) as avg_pnl,
                   COALESCE(ms.sharpe,0.0) as sharpe,
                   mh.active_pairs
            FROM module_heartbeats mh
            LEFT JOIN module_stats ms ON mh.module=ms.module
            ORDER BY mh.module
        """).fetchall()
        cols = ["module","pid","status","n_open","n_trades","pnl_usd",
                "win_rate","last_hb","error","weight","avg_pnl","sharpe","pairs"]
        return [dict(zip(cols, r)) for r in rows]

    def get_top_symbols(self, n: int = 15) -> List[Dict]:
        rows = self.conn.execute("""
            SELECT symbol, exchange, score, total_trades, wins, losses,
                   avg_pnl_pct, best_module, blacklisted
            FROM symbol_scores ORDER BY score DESC, total_trades DESC LIMIT ?
        """, (n,)).fetchall()
        cols = ["symbol","exchange","score","total","wins","losses",
                "avg_pnl","best_module","blacklisted"]
        return [dict(zip(cols, r)) for r in rows]

    def get_winning_patterns(self, n: int = 50) -> List[Dict]:
        rows = self.conn.execute("""
            SELECT module,symbol,direction,signal_json,confidence,pnl_pct,regime
            FROM winning_signals ORDER BY pnl_pct DESC LIMIT ?
        """, (n,)).fetchall()
        cols = ["module","symbol","dir","signals","conf","pnl","regime"]
        return [dict(zip(cols, r)) for r in rows]

    def global_stats(self) -> Dict:
        row = self.conn.execute("""
            SELECT COUNT(*),
                   SUM(CASE WHEN pnl_usd>0 THEN 1 ELSE 0 END),
                   SUM(pnl_usd), AVG(pnl_pct), COUNT(DISTINCT module)
            FROM trades WHERE ts_close > ?
        """, (int((time.time()-86400)*1000),)).fetchone()
        n, wins, total, avg, mods = row or (0,0,0.0,0.0,0)
        return {
            "n_trades":  n or 0,
            "wins":      wins or 0,
            "win_rate":  (wins or 0)/max(n or 1, 1),
            "total_pnl": total or 0.0,
            "avg_pnl":   avg or 0.0,
            "n_modules": mods or 0,
        }

    def close(self):
        self.conn.close()


# ══════════════════════════════════════════════════════════════════════════════
#  WSKAŹNIKI TECHNICZNE (wbudowane, bez zależności)
# ══════════════════════════════════════════════════════════════════════════════

class TA:
    @staticmethod
    def ema(a, p):
        a = np.asarray(a, float)
        if len(a) < p: return np.full(len(a), float(a[-1]) if len(a) else 0.0)
        k = 2/(p+1); out = np.full(len(a), 0.0); out[p-1] = a[:p].mean()
        for i in range(p, len(a)): out[i] = a[i]*k + out[i-1]*(1-k)
        return out

    @staticmethod
    def rsi(c, p=14):
        c = np.asarray(c, float); d = np.diff(c)
        g = np.where(d>0,d,0.); ls = np.where(d<0,-d,0.)
        ag = TA.ema(g, p); al = TA.ema(ls, p)
        rs = np.where(al==0, 1e9, ag/(al+1e-10))
        return np.concatenate([[50.], 100-100/(1+rs)])

    @staticmethod
    def atr(h, l, c, p=14):
        h,l,c = [np.asarray(x,float) for x in (h,l,c)]
        tr = np.zeros(len(h)); tr[0]=h[0]-l[0]
        for i in range(1,len(h)):
            tr[i]=max(h[i]-l[i],abs(h[i]-c[i-1]),abs(l[i]-c[i-1]))
        return float(TA.ema(tr, p)[-1])

    @staticmethod
    def macd(c):
        c=np.asarray(c,float); ml=TA.ema(c,12)-TA.ema(c,26)
        return ml, TA.ema(ml,9), ml-TA.ema(ml,9)

    @staticmethod
    def bb(c, p=20, m=2.0):
        c=np.asarray(c,float); mid=np.zeros(len(c)); std=np.zeros(len(c))
        for i in range(p-1,len(c)):
            mid[i]=c[i-p+1:i+1].mean(); std[i]=c[i-p+1:i+1].std()
        return mid+m*std, mid, mid-m*std

    @staticmethod
    def score(c, h=None, l=None):
        """Szybki composite score 0-1."""
        if len(c)<30: return 0.5
        ca=np.asarray(c,float); pts=[]
        # EMA
        e20=TA.ema(ca,20)[-1]; e50=TA.ema(ca,min(50,len(ca)))[-1]
        pts.append(0.85 if ca[-1]>e20>e50 else 0.15 if ca[-1]<e20<e50 else 0.5)
        # RSI
        r=TA.rsi(ca)[-1]; pts.append(0.85 if 55<=r<=75 else 0.55 if 45<=r<55 else
                                       0.32 if r>75 else 0.65 if r<30 else 0.35)
        # MACD
        _,_,hist=TA.macd(ca)
        if len(hist)>=2 and not (np.isnan(hist[-1]) or np.isnan(hist[-2])):
            pts.append(0.9 if hist[-1]>0 and hist[-1]>hist[-2] else
                       0.65 if hist[-1]>0 else 0.35 if hist[-1]>hist[-2] else 0.1)
        # Momentum
        mom=(ca[-1]-ca[-5])/ca[-5] if len(ca)>=5 else 0
        pts.append(min(0.9, max(0.1, 0.5+mom*5)))
        return float(np.mean(pts))


# ══════════════════════════════════════════════════════════════════════════════
#  RL INTEGRATION — używa rl_engines_v2.py do decyzji
# ══════════════════════════════════════════════════════════════════════════════

class RLIntegration:
    """
    Integruje 21 Soul Engines RL z systemem.
    Każda para ma własnego orchestratora z pulą engines.
    Wyniki uczą wszystkie engines jednocześnie.
    """

    def __init__(self, db: SharedKnowledgeDB):
        self.db  = db
        self.log = logging.getLogger("RL·Integration")
        self._orch_cache: Dict[str, Any] = {}
        self._RLState = None
        self._get_orch = None
        self._save_all = None
        self._available = False
        self._n_engines = 0
        self._load()

    def _load(self):
        mod = ML.load("rl_engines_v2", "rl_engines_v2.py")
        if mod is None:
            mod = ML.load("rl_engines", "rl_engines.py")
            if mod:
                self._n_engines = 5
        else:
            self._n_engines = 21  # Wszystkie engines w v2

        if mod:
            self._RLState   = getattr(mod, "RLState", None)
            self._get_orch  = getattr(mod, "get_rl_orchestrator", None)
            self._save_all  = getattr(mod, "save_all_models", None)
            self._available = True
            self.log.info(f"✅ RL Engines: {self._n_engines} engines loaded")
        else:
            self.log.warning("⚠ RL engines niedostępne — tryb bez RL")

    def get_orchestrator(self, pair: str):
        if not self._available or not self._get_orch: return None
        if pair not in self._orch_cache:
            try:
                self._orch_cache[pair] = self._get_orch(pair)
            except Exception as e:
                self.log.debug(f"RL orch {pair}: {e}")
                return None
        return self._orch_cache.get(pair)

    def decide(self, pair: str, price_ch_1m: float, price_ch_5m: float,
               rsi: float, bb_pos: float, ob_imb: float,
               momentum: float, volatility: float, funding: float,
               regime_bull: float, regime_bear: float) -> Tuple[str, float]:
        """
        Pyta RL orchestra o decyzję.
        Zwraca (direction, confidence) lub ("hold", 0.5).
        """
        orch = self.get_orchestrator(pair)
        if not orch or not self._RLState:
            return "hold", 0.5

        try:
            state = self._RLState(
                price_change_1m  = price_ch_1m,
                price_change_5m  = price_ch_5m,
                rsi_14           = rsi,
                rsi_5            = min(1.0, rsi*1.1),
                bb_position      = bb_pos,
                ob_imbalance     = ob_imb,
                momentum_score   = momentum,
                trade_flow       = ob_imb * 0.8,
                ema_cross        = price_ch_5m * 100,
                volatility_1m    = volatility,
                regime_bull      = regime_bull,
                regime_bear      = regime_bear,
                regime_volatile  = 1.0 if volatility > 0.003 else 0.0,
            )
            dec = orch.decide(state)
            direction = dec.get("direction", "hold")
            confidence = dec.get("confidence", 0.5)
            return direction, float(confidence)
        except Exception as e:
            self.log.debug(f"RL decide {pair}: {e}")
            return "hold", 0.5

    def record_outcome(self, pair: str, reward: float, pnl_pct: float,
                       state_kwargs: dict):
        orch = self.get_orchestrator(pair)
        if not orch: return
        try:
            state = self._RLState(**state_kwargs) if self._RLState else None
            if state:
                orch.record_outcome(reward, pnl_pct, state)
        except Exception as e:
            self.log.debug(f"RL outcome {pair}: {e}")

    def save_all(self):
        if self._save_all:
            try:
                self._save_all()
                self.log.info("💾 RL models saved")
            except Exception as e:
                self.log.warning(f"RL save: {e}")

    @property
    def available(self) -> bool:
        return self._available

    @property
    def n_engines(self) -> int:
        return self._n_engines


# ══════════════════════════════════════════════════════════════════════════════
#  PATTERN ENGINE INTEGRATION
# ══════════════════════════════════════════════════════════════════════════════

class PatternIntegration:
    """
    Integruje pattern_engine.py — LSTM + CNN + Orderbook + GeneticMutator.
    Używa do generowania zaawansowanych sygnałów z wzorców cenowych.
    """

    def __init__(self, db: SharedKnowledgeDB):
        self.db  = db
        self.log = logging.getLogger("Pattern·Integration")
        self._SignalEngineFactory = None
        self._GeneticMutator = None
        self._OHLCV = None
        self._engines: Dict[str, Any] = {}
        self._available = False
        self._load()

    def _load(self):
        mod = ML.load("pattern_engine", "pattern_engine.py")
        if mod:
            self._SignalEngineFactory = getattr(mod, "SignalEngineFactory", None)
            self._GeneticMutator     = getattr(mod, "GeneticMutator", None)
            self._OHLCV              = getattr(mod, "OHLCV", None)
            self._available = True
            self.log.info("✅ PatternEngine loaded (LSTM+CNN+Orderbook+GeneticMutator)")
        else:
            self.log.warning("⚠ pattern_engine.py niedostępny — fallback TA")

    def get_engine(self, symbol: str):
        if not self._available or not self._SignalEngineFactory:
            return None
        if symbol not in self._engines:
            try:
                self._engines[symbol] = self._SignalEngineFactory.create(symbol)
            except Exception as e:
                self.log.debug(f"Pattern engine {symbol}: {e}")
                return None
        return self._engines.get(symbol)

    def analyze(self, symbol: str, ohlcv_data: List) -> Optional[Dict]:
        """Analizuje OHLCV przez LSTM+CNN+Orderbook."""
        engine = self.get_engine(symbol)
        if not engine or not self._OHLCV:
            return None
        try:
            bars = [self._OHLCV(r[0],r[1],r[2],r[3],r[4],r[5]) for r in ohlcv_data[-100:]]
            sig = engine.generate_signal(bars)
            return {
                "direction":  sig.direction,
                "confidence": sig.confidence,
                "entry":      sig.entry_price,
                "stop_loss":  sig.stop_loss,
                "target":     sig.target_price,
                "sources":    sig.sources,
                "rr":         sig.risk_reward,
            }
        except Exception as e:
            self.log.debug(f"Pattern analyze {symbol}: {e}")
            return None

    def mutate_params(self, params: Dict) -> Dict:
        """Mutuje parametry przez GeneticMutator."""
        if not self._GeneticMutator: return params
        try:
            mutator = self._GeneticMutator()
            return mutator.mutate(params)
        except: return params

    @property
    def available(self) -> bool:
        return self._available


# ══════════════════════════════════════════════════════════════════════════════
#  GENESIS ENGINE INTEGRATION — ewolucja strategii
# ══════════════════════════════════════════════════════════════════════════════

class GenesisIntegration:
    """
    Integruje nexus_genesis_engine.py.
    NSGA-II + MAP-Elites ewoluuje genomy strategii.
    CouncilOfMinds (Claude API) debatuje nad zmianami.
    Wyniki zapisywane do SharedKnowledge.
    """

    def __init__(self, db: SharedKnowledgeDB):
        self.db  = db
        self.log = logging.getLogger("Genesis·Integration")
        self._GenomeFactory   = None
        self._NSGA2           = None
        self._MAPElites       = None
        self._FitnessEvaluator= None
        self._CouncilOfMinds  = None
        self._SkillHunter     = None
        self._available       = False
        self._generation      = 0
        self._population: List[Any] = []
        self._load()

    def _load(self):
        mod = ML.load("nexus_genesis_engine", "nexus_genesis_engine.py")
        if mod:
            self._GenomeFactory    = getattr(mod, "GenomeFactory", None)
            self._NSGA2            = getattr(mod, "NSGA2", None)
            self._MAPElites        = getattr(mod, "MAPElites", None)
            self._FitnessEvaluator = getattr(mod, "FitnessEvaluator", None)
            self._CouncilOfMinds   = getattr(mod, "CouncilOfMinds", None)
            self._SkillHunter      = getattr(mod, "SkillHunter", None)
            self._available        = True
            self.log.info("✅ Genesis Engine loaded (NSGA-II+MAP-Elites+Council)")
        else:
            self.log.warning("⚠ nexus_genesis_engine.py niedostępny — wbudowana ewolucja")

    async def evolve_cycle(self, trade_history: List[Dict]) -> Optional[Dict]:
        """
        Jeden cykl ewolucji:
        1. Oceń istniejące genomy na podstawie historii handlu
        2. NSGA-II selekcja + krzyżowanie + mutacja
        3. MAP-Elites zachowuje różnorodność
        4. Zapisz najlepszy genom do SharedKnowledge
        """
        if not self._available:
            return self._builtin_evolve(trade_history)

        try:
            self._generation += 1

            # Pobierz najlepsze genomy z DB jako seed
            top_genomes = self.db.get_top_genomes(10)

            if self._GenomeFactory and self._NSGA2:
                factory = self._GenomeFactory()

                # Inicjalizuj populację z DB + nowe losowe
                population = []
                for g in top_genomes:
                    genome = factory.from_dict(g["genome"])
                    population.append(genome)

                # Uzupełnij do 20 osobników
                while len(population) < 20:
                    population.append(factory.random())

                # Ocena fitness na podstawie historii transakcji
                fitness_fn = self._FitnessEvaluator() if self._FitnessEvaluator else None

                # NSGA-II ewolucja
                nsga = self._NSGA2(population_size=20, generations=3)
                evolved = nsga.evolve(
                    population,
                    fitness_fn=fitness_fn,
                    trade_history=trade_history
                )

                # MAP-Elites zachowuje różnorodność
                if self._MAPElites:
                    elites = self._MAPElites()
                    for ind in evolved:
                        elites.add(ind)
                    evolved = elites.get_elites()

                # Zapisz najlepszy
                if evolved:
                    best = max(evolved, key=lambda g: getattr(g, "fitness", 0))
                    genome_dict = best.to_dict() if hasattr(best, "to_dict") else {}
                    fitness = getattr(best, "fitness", 0.0)
                    gid = self.db.save_genome(
                        json.dumps(genome_dict), fitness,
                        getattr(best, "sharpe", 0.0),
                        getattr(best, "max_dd", 0.0),
                        getattr(best, "win_rate", 0.0),
                        getattr(best, "n_trades", 0),
                        self._generation, "nsga2"
                    )
                    self.log.info(
                        f"🧬 Genesis cycle #{self._generation}: "
                        f"fitness={fitness:.4f} "
                        f"wr={getattr(best,'win_rate',0):.1%} "
                        f"gid={gid}"
                    )

                    # Propaguj parametry do systemu
                    params = genome_dict.get("signal_params", {})
                    if params:
                        self.db.set_param("evolved_signal_params", params, "genesis")

                    return genome_dict

        except Exception as e:
            self.log.error(f"Genesis evolve: {e}")

        return self._builtin_evolve(trade_history)

    def _builtin_evolve(self, trade_history: List[Dict]) -> Dict:
        """Wbudowana ewolucja gdy Genesis Engine niedostępny."""
        if not trade_history:
            return {}

        wins = [t for t in trade_history if t.get("pnl_usd", 0) > 0]
        if not wins: return {}

        # Analizuj co było wspólne w wygranych transakcjach
        avg_conf = np.mean([t.get("confidence", 0.7) for t in wins])
        best_dir = max(set(t.get("direction","hold") for t in wins),
                       key=lambda d: sum(1 for t in wins if t.get("direction")==d))

        genome = {
            "confidence_threshold": max(0.6, avg_conf * 0.95),
            "preferred_direction": best_dir,
            "generation": self._generation,
            "builtin": True,
        }
        self._generation += 1
        self.db.set_param("evolved_signal_params", genome, "builtin_evolve")
        return genome

    async def hunt_skills(self) -> List[str]:
        """Używa SkillHunter do odkrywania nowych bibliotek."""
        if not self._SkillHunter: return []
        try:
            hunter = self._SkillHunter()
            skills = await asyncio.to_thread(hunter.hunt, ["trading","crypto","ml"])
            self.log.info(f"🔍 SkillHunter odkrył: {skills[:5]}")
            return skills
        except: return []

    @property
    def available(self) -> bool:
        return self._available


# ══════════════════════════════════════════════════════════════════════════════
#  SELF-HEALING INTEGRATION
# ══════════════════════════════════════════════════════════════════════════════

class SelfHealingIntegration:
    """
    Integruje self_healing_engine.py.
    Automatycznie naprawia błędy w runtime, instaluje zależności,
    analizuje logi przez NLP, pyta Claude API przy głębokich błędach.
    """

    def __init__(self, db: SharedKnowledgeDB):
        self.db  = db
        self.log = logging.getLogger("SelfHeal·Integration")
        self._NeuralLogAnalyzer = None
        self._OmegaAutoFixer    = None
        self._ClaudeHealer      = None
        self._DependencyDoctor  = None
        self._HealthOracle      = None
        self._IntegrationBus    = None
        self._available         = False
        self._error_counts:  Dict[str, int] = defaultdict(int)
        self._heal_history:  List[Dict]     = []
        self._load()

    def _load(self):
        mod = ML.load("self_healing_engine", "self_healing_engine-1.py")
        if mod is None:
            mod = ML.load("self_healing_engine", "self_healing_engine.py")

        if mod:
            self._NeuralLogAnalyzer = getattr(mod, "NeuralLogAnalyzer", None)
            self._OmegaAutoFixer    = getattr(mod, "OmegaAutoFixer", None)
            self._ClaudeHealer      = getattr(mod, "ClaudeHealer", None)
            self._DependencyDoctor  = getattr(mod, "DependencyDoctor", None)
            self._HealthOracle      = getattr(mod, "HealthOracle", None)
            self._IntegrationBus    = getattr(mod, "IntegrationBus", None)
            self._available         = True
            self.log.info("✅ SelfHealingEngine loaded (NeuralNLP+AutoFixer+Claude)")
        else:
            self.log.warning("⚠ self_healing_engine niedostępny — wbudowane naprawy")

    async def heal_error(self, module: str, error: Exception,
                          context: str = "") -> bool:
        """
        Próbuje naprawić błąd.
        1. NeuralLogAnalyzer — identyfikuje typ błędu
        2. OmegaAutoFixer — 25 strategii naprawczych
        3. DependencyDoctor — instaluje brakujące pakiety
        4. ClaudeHealer — fallback do Claude API
        """
        err_str = str(error)
        err_type = type(error).__name__
        self._error_counts[module] += 1

        self.log.warning(f"[Heal] {module} {err_type}: {err_str[:80]}")

        success = False

        if self._available:
            try:
                # 1. Analiza przez NeuralLogAnalyzer
                if self._NeuralLogAnalyzer:
                    analyzer = self._NeuralLogAnalyzer()
                    analysis = analyzer.analyze(f"{err_type}: {err_str}\n{context}")
                    self.log.info(f"[Heal] Diagnoza: {analysis.get('category','?')}")

                # 2. Auto-naprawa
                if self._OmegaAutoFixer:
                    fixer = self._OmegaAutoFixer()
                    result = await asyncio.to_thread(fixer.fix, error, module)
                    if result and getattr(result, "success", False):
                        success = True
                        self.log.info(f"[Heal] ✅ AutoFixer naprawił: {module}")

                # 3. Zależności
                if not success and "ImportError" in err_type and self._DependencyDoctor:
                    doctor = self._DependencyDoctor()
                    fixed = await asyncio.to_thread(doctor.heal, err_str)
                    success = bool(fixed)

                # 4. Claude API (tylko przy poważnych błędach)
                if not success and self._error_counts[module] >= 3 and self._ClaudeHealer:
                    healer = self._ClaudeHealer()
                    res = await healer.heal(error, module, context)
                    success = bool(res)

            except Exception as heal_err:
                self.log.debug(f"[Heal] Błąd self-healing: {heal_err}")

        else:
            # Wbudowane naprawy
            success = await self._builtin_heal(module, error)

        # Zapisz do DB
        self.db.log_heal(module, err_type, err_str, "auto", success)
        self._heal_history.append({
            "module": module, "error": err_str[:100],
            "success": success, "ts": time.time()
        })

        return success

    async def _builtin_heal(self, module: str, error: Exception) -> bool:
        """Wbudowane naprawy bez self_healing_engine."""
        err_str = str(error)

        # ImportError — spróbuj zainstalować
        if isinstance(error, ImportError):
            pkg = err_str.split("'")[-2] if "'" in err_str else ""
            if pkg:
                try:
                    result = subprocess.run(
                        [sys.executable, "-m", "pip", "install", pkg, "-q"],
                        capture_output=True, timeout=60
                    )
                    if result.returncode == 0:
                        self.log.info(f"[Heal] ✅ Installed: {pkg}")
                        return True
                except: pass

        # ConnectionError — czekaj i spróbuj ponownie
        if isinstance(error, (ConnectionError, TimeoutError)):
            await asyncio.sleep(10)
            return True

        return False

    async def run_health_oracle(self, modules: List[str]) -> Dict[str, float]:
        """Predykcyjne oceny zdrowia modułów przez HealthOracle."""
        if not self._HealthOracle: return {m: 1.0 for m in modules}
        try:
            oracle = self._HealthOracle()
            return await asyncio.to_thread(oracle.score_all, modules)
        except: return {m: 1.0 for m in modules}

    @property
    def available(self) -> bool:
        return self._available


# ══════════════════════════════════════════════════════════════════════════════
#  GAUNTLET INTEGRATION — ciągły trening na 47 reżimach
# ══════════════════════════════════════════════════════════════════════════════

class GauntletIntegration:
    """
    Integruje merged_gauntlet.py + ultimate_training.py.
    Nieprzerwanie trenuje RL engines na syntetycznych danych rynkowych:
    - 12 reżimów rynkowych (bull, bear, flash crash, manipulated...)
    - 47 historycznych eventów (COVID, Luna, FTX, ETF approval...)
    - Adversarial training (bull/bear traps, stop hunts...)
    - Curriculum learning (stopniowe zwiększanie trudności)
    Wyniki zapisywane do SharedKnowledge.
    """

    def __init__(self, db: SharedKnowledgeDB, rl: RLIntegration):
        self.db  = db
        self.rl  = rl
        self.log = logging.getLogger("Gauntlet·Integration")
        self._run_curriculum  = None
        self._AdversarialTrainer = None
        self._UnifiedStressTest  = None
        self._available       = False
        self._cycle           = 0
        self._load()

    def _load(self):
        mod = ML.load("merged_gauntlet", "merged_gauntlet.py")
        if mod:
            self._run_curriculum    = getattr(mod, "run_curriculum", None)
            self._AdversarialTrainer= getattr(mod, "AdversarialTrainer", None)
            self._UnifiedStressTest = getattr(mod, "UnifiedStressTest", None)
            self._available = True
            self.log.info("✅ MergedGauntlet loaded (12 regimes + 47 events)")
        else:
            self.log.warning("⚠ merged_gauntlet.py niedostępny — wbudowany trening")

        # Spróbuj też ultimate_training
        mod2 = ML.load("ultimate_training", "ultimate_training.py")
        if mod2:
            self.log.info("✅ UltimateTraining loaded (5yr synthetic + curriculum)")

    async def run_training_cycle(self, capital: float = 100.0) -> Dict:
        """Jeden cykl treningowy Gauntlet."""
        self._cycle += 1
        results = {"cycle": self._cycle, "regimes": [], "total_reward": 0.0}

        if not self.rl.available:
            return results

        if self._available and self._run_curriculum:
            try:
                self.log.info(f"🎯 Gauntlet cycle #{self._cycle}")
                res = await asyncio.to_thread(
                    self._run_curriculum,
                    capital=capital,
                    leverage=10.0,
                    fast_mode=True,  # Skrócony tryb dla background treningu
                )
                if isinstance(res, dict):
                    results.update(res)
                    # Zapisz do DB
                    for regime, data in res.get("regimes", {}).items():
                        self.db.save_gauntlet_result(
                            self._cycle, regime, "all_engines",
                            data.get("reward", 0), data.get("win_rate", 0),
                            data.get("n_trades", 0)
                        )
                self.log.info(f"✅ Gauntlet #{self._cycle} done")
            except Exception as e:
                self.log.error(f"Gauntlet: {e}")
        else:
            results = await self._builtin_training(capital)

        # Zapisz modele RL po treningu
        self.rl.save_all()
        return results

    async def run_adversarial(self, n_sequences: int = 100) -> int:
        """Trening adversarialny — uczenie rozpoznawania pułapek."""
        if not self._available or not self._AdversarialTrainer:
            return 0
        try:
            trainer = self._AdversarialTrainer()
            # Pobierz orchestratory dla top symboli
            top_syms = [s["symbol"] for s in self.db.get_top_symbols(5)]
            orchs = {}
            for sym in top_syms:
                orch = self.rl.get_orchestrator(sym)
                if orch: orchs[sym] = orch

            if orchs:
                await asyncio.to_thread(
                    trainer.run_adversarial_session, orchs, n_sequences)
                self.log.info(f"✅ Adversarial: {n_sequences} sequences, {len(orchs)} pairs")
                return len(orchs)
        except Exception as e:
            self.log.error(f"Adversarial: {e}")
        return 0

    async def _builtin_training(self, capital: float) -> Dict:
        """Wbudowany uproszczony trening."""
        rewards = []
        # Symuluj kilka epizodów z prostym środowiskiem
        for _ in range(50):
            prices = [100.0]
            for _ in range(100):
                prices.append(prices[-1] * (1 + random.gauss(0, 0.01)))
            # Prosty reward na podstawie trafności
            wins = sum(1 for i in range(1,len(prices)) if prices[i]>prices[i-1])
            reward = (wins/100 - 0.5) * 2
            rewards.append(reward)

        avg_reward = float(np.mean(rewards))
        self.log.info(f"[Gauntlet Builtin] cycle={self._cycle} avg_reward={avg_reward:.4f}")
        return {"cycle": self._cycle, "avg_reward": avg_reward}

    @property
    def available(self) -> bool:
        return self._available


# ══════════════════════════════════════════════════════════════════════════════
#  DATA ENGINE INTEGRATION
# ══════════════════════════════════════════════════════════════════════════════

class DataEngineIntegration:
    """
    Integruje nexus_data_engine.py + live_data_feeder.py.
    Dostarcza dane rynkowe, makro, sentyment, korelacje.
    """

    def __init__(self, db: SharedKnowledgeDB):
        self.db  = db
        self.log = logging.getLogger("DataEngine·Integration")
        self._NexusDataEngine      = None
        self._IndicatorEngine      = None
        self._CorrelationEngine    = None
        self._SentimentCollector   = None
        self._MultiExchangeFeeder  = None
        self._data_engine          = None
        self._feeder               = None
        self._available            = False
        self._price_cache:  Dict   = {}   # sym → price
        self._ohlcv_cache:  Dict   = {}   # sym→ex→tf→data
        self._ticker_cache: Dict   = {}   # "ex:sym" → {price, vol, ...}
        self._funding_cache: Dict  = {}   # sym → funding_rate
        self._load()

    def _load(self):
        mod = ML.load("nexus_data_engine", "nexus_data_engine.py")
        if mod:
            self._NexusDataEngine   = getattr(mod, "NexusDataEngine", None)
            self._IndicatorEngine   = getattr(mod, "IndicatorEngine", None)
            self._CorrelationEngine = getattr(mod, "CorrelationEngine", None)
            self._SentimentCollector= getattr(mod, "SentimentCollector", None)
            self._available = True
            self.log.info("✅ NexusDataEngine loaded")

        mod2 = ML.load("live_data_feeder", "live_data_feeder.py")
        if mod2:
            self._MultiExchangeFeeder = getattr(mod2, "MultiExchangeFeeder", None)
            self.log.info("✅ LiveDataFeeder loaded")

    async def start(self, symbols: List[str]):
        """Uruchamia silniki danych."""
        if not HAS_CCXT:
            self.log.warning("ccxt niedostępny — bez live data")
            return

        # Fallback — własny data collector
        self._symbols = symbols
        asyncio.create_task(self._data_loop())
        self.log.info(f"📡 DataEngine start: {len(symbols)} symboli")

    async def _data_loop(self):
        """Własna pętla pobierania danych gdy NexusDataEngine niedostępny."""
        EX_OPTS = [
            ("binanceusdm", {"defaultType":"future"}),
            ("bybit",       {"defaultType":"linear"}),
            ("okx",         {"defaultType":"swap"}),
        ]
        exs = {}
        for eid, opts in EX_OPTS:
            cls = getattr(ccxt_async, eid, None)
            if not cls: continue
            try:
                ex = cls({"enableRateLimit":True,"timeout":12000,**opts})
                await asyncio.wait_for(ex.load_markets(), 15)
                exs[eid] = ex
                self.log.info(f"  ✅ DataEngine [{eid}]")
            except: pass

        if not exs:
            self.log.warning("DataEngine: zero giełd")
            return

        while True:
            try:
                for sym in getattr(self, "_symbols", [])[:20]:
                    for eid, ex in list(exs.items())[:2]:
                        # Resolve symbol
                        s = sym.split(":")[0]
                        try:
                            t = await asyncio.wait_for(ex.fetch_ticker(s), 8)
                            if t:
                                price = float(t.get("last") or t.get("close") or 0)
                                if price > 0:
                                    self._price_cache[sym] = price
                                    self._ticker_cache[f"{eid}:{sym}"] = {
                                        "price": price,
                                        "vol24": float(t.get("quoteVolume") or 0),
                                        "chg24": float(t.get("percentage") or 0),
                                    }
                        except: pass
                    await asyncio.sleep(0.2)
            except: pass
            await asyncio.sleep(15)

    def get_price(self, symbol: str) -> float:
        return float(self._price_cache.get(symbol, 0.0))

    def get_ticker(self, symbol: str, exchange: str = "") -> Dict:
        if exchange:
            return self._ticker_cache.get(f"{exchange}:{symbol}", {})
        # Znajdź z dowolnej giełdy
        for key, data in self._ticker_cache.items():
            if symbol in key: return data
        return {}

    def get_funding(self, symbol: str) -> float:
        return float(self._funding_cache.get(symbol, 0.0))

    def get_ohlcv(self, symbol: str, tf: str = "4h") -> List:
        return self._ohlcv_cache.get(symbol, {}).get(tf, [])

    @property
    def available(self) -> bool:
        return self._available


# ══════════════════════════════════════════════════════════════════════════════
#  TRADING MODULE BASE — baza dla każdego modułu handlowego
# ══════════════════════════════════════════════════════════════════════════════

@dataclass
class TradeResult:
    module:     str
    exchange:   str
    symbol:     str
    direction:  str
    entry:      float
    exit_price: float
    pnl_pct:    float
    pnl_usd:    float
    duration_s: float
    close_why:  str
    confidence: float = 0.0
    leverage:   float = 1.0
    regime:     str   = ""
    signal:     Dict  = field(default_factory=dict)
    rl_action:  int   = 0
    rl_engine:  str   = ""
    pattern:    str   = ""


class TradingModuleBase:
    """
    Baza dla każdego modułu handlowego.
    Wspólna infrastruktura: własne połączenia giełdowe, heartbeaty,
    cross-learning, diagnostyka, adaptive thresholds.
    """

    def __init__(
        self,
        module_id:   str,
        db:          SharedKnowledgeDB,
        rl:          RLIntegration,
        pattern:     PatternIntegration,
        data:        DataEngineIntegration,
        healer:      SelfHealingIntegration,
        dry_run:     bool = True,
    ):
        self.id       = module_id
        self.db       = db
        self.rl       = rl
        self.pattern  = pattern
        self.data_eng = data
        self.healer   = healer
        self.dry_run  = dry_run
        self.log      = logging.getLogger(f"MOD·{module_id.upper()}")

        # Stan własny
        self._running    = False
        self._positions: Dict[str, Dict] = {}
        self._n_trades   = 0
        self._n_wins     = 0
        self._total_pnl  = 0.0
        self._errors     = 0

        # Adaptacyjne progi (aktualizowane przez cross-learning)
        self._conf_threshold = 0.68
        self._min_rr         = 1.5

        # Exchange connections (własne per moduł)
        self._exs: Dict[str, Any] = {}
        self._markets: Dict[str, Dict] = {}

    # ── Połączenie z giełdami ─────────────────────────────────────────────────

    async def connect_exchanges(self, exchange_ids: List[str]):
        """Nawiązuje własne połączenia z giełdami."""
        if not HAS_CCXT:
            self.log.warning(f"[{self.id}] ccxt niedostępny")
            return

        OPTS = {
            "binanceusdm": {"defaultType":"future"},
            "bybit":       {"defaultType":"linear"},
            "okx":         {"defaultType":"swap"},
            "gate":        {"defaultType":"future"},
            "mexc":        {"defaultType":"swap"},
            "bitget":      {"defaultType":"swap"},
            "phemex":      {"defaultType":"swap"},
            "bitmex":      {},
        }

        async def _connect(eid):
            cls = getattr(ccxt_async, eid, None)
            if not cls: return
            opts = OPTS.get(eid, {})
            ex = cls({"enableRateLimit":True,"timeout":12000,**opts})
            try:
                m = await asyncio.wait_for(ex.load_markets(), 18)
                self._exs[eid] = ex
                self._markets[eid] = m
                self.log.info(f"  [{self.id}] ✅ {eid}: {len(m)} par")
            except Exception as e:
                self.log.debug(f"  [{self.id}] ✗ {eid}: {str(e)[:50]}")

        await asyncio.gather(*[_connect(e) for e in exchange_ids], return_exceptions=True)

    def _resolve(self, eid: str, sym: str) -> Optional[str]:
        m = self._markets.get(eid, {})
        if sym in m: return sym
        for v in [sym.split(":")[0], sym.replace(":USDT","")]:
            if v in m: return v
        return None

    async def _fetch_ohlcv(self, eid: str, sym: str, tf: str = "4h",
                            limit: int = 150) -> List:
        ex = self._exs.get(eid)
        if not ex: return []
        s = self._resolve(eid, sym)
        if not s: return []
        try:
            return await asyncio.wait_for(
                ex.fetch_ohlcv(s, tf, limit=limit), 10) or []
        except: return []

    async def _fetch_ticker(self, eid: str, sym: str) -> Dict:
        ex = self._exs.get(eid)
        if not ex: return {}
        s = self._resolve(eid, sym)
        if not s: return {}
        try:
            return await asyncio.wait_for(ex.fetch_ticker(s), 8) or {}
        except: return {}

    def _best_ex(self) -> List[str]:
        PRIO = {"binanceusdm":1,"bybit":1,"okx":1,"gate":2,
                "mexc":2,"bitget":2,"phemex":3,"bitmex":3}
        return sorted(self._exs.keys(), key=lambda x: PRIO.get(x, 9))

    # ── Analiza sygnałów ──────────────────────────────────────────────────────

    def _analyze_candles(self, candles: List) -> Tuple[float, str, Dict]:
        """
        Wielowarstwowa analiza świec.
        Zwraca (score 0-1, "long"/"short"/"hold", signal_dict).
        """
        if len(candles) < 30:
            return 0.5, "hold", {}

        c = np.array([r[4] for r in candles], float)
        h = np.array([r[2] for r in candles], float)
        l = np.array([r[3] for r in candles], float)
        v = np.array([r[5] for r in candles], float)

        # Adaptacyjne progi z cross-learning
        evolved = self.db.get_param("evolved_signal_params", {})

        pts = {}

        # EMA trend
        e20 = TA.ema(c, 20)[-1]; e50 = TA.ema(c, 50)[-1] if len(c)>=50 else e20
        pts["ema_bull"] = c[-1] > e20 > e50
        pts["ema_bear"] = c[-1] < e20 < e50
        ema_score = 0.85 if pts["ema_bull"] else 0.15 if pts["ema_bear"] else 0.5

        # RSI
        rsi_v = TA.rsi(c)[-1]
        pts["rsi"] = round(float(rsi_v), 1)
        rsi_score = (0.85 if 55<=rsi_v<=75 else 0.55 if 45<=rsi_v<55 else
                     0.30 if rsi_v>78 else 0.68 if rsi_v<25 else 0.38)

        # MACD
        _,_,hist = TA.macd(c)
        macd_bull = hist[-1]>0 and hist[-1]>hist[-2] if len(hist)>=2 else False
        macd_bear = hist[-1]<0 and hist[-1]<hist[-2] if len(hist)>=2 else False
        pts["macd_bull"] = macd_bull
        macd_score = 0.90 if macd_bull else 0.10 if macd_bear else 0.5

        # Bollinger
        bbu, bbm, bbl = TA.bb(c)
        bb_pos = (c[-1]-bbl[-1])/(bbu[-1]-bbl[-1]+1e-10) if bbu[-1]!=bbl[-1] else 0.5
        pts["bb_pos"] = round(float(bb_pos), 3)
        bb_score = 0.8 if 0.6<=bb_pos<=0.9 else 0.2 if bb_pos<=0.1 else 0.5

        # Volume momentum
        if len(v) >= 20:
            avg_v = float(v[-21:-1].mean())
            v_ratio = float(v[-1]) / (avg_v + 1e-10)
            pts["vol_ratio"] = round(v_ratio, 2)
            vol_score = (0.85 if v_ratio>2.0 and c[-1]>c[-2] else
                         0.65 if v_ratio>1.5 else 0.45 if v_ratio<0.5 else 0.55)
        else:
            vol_score = 0.5

        # ATR regime
        atr_v = TA.atr(h, l, c)
        pts["atr"] = round(atr_v, 6)

        # Composite score
        weights = evolved.get("weights", [0.25,0.20,0.20,0.15,0.20])
        scores  = [ema_score, rsi_score, macd_score, bb_score, vol_score]
        score   = float(np.average(scores[:len(weights)], weights=weights[:len(scores)]))

        # RL decision (jeśli dostępny)
        sym_key = f"composite_{id(candles)}"
        if self.rl.available:
            rl_dir, rl_conf = self.rl.decide(
                sym_key,
                float((c[-1]-c[-2])/c[-2]) if len(c)>=2 else 0,
                float((c[-1]-c[-5])/c[-5]) if len(c)>=5 else 0,
                rsi_v/100, bb_pos, 0.0,
                float((c[-1]-c[-5])/c[-5]) if len(c)>=5 else 0,
                atr_v / c[-1] if c[-1]>0 else 0.01,
                self.data_eng.get_funding(""),
                float(score > 0.65), float(score < 0.35),
            )
            if rl_dir in ("buy","long"): score = (score*0.6 + rl_conf*0.4)
            elif rl_dir in ("sell","short"): score = (score*0.6 + (1-rl_conf)*0.4)

        # Pattern Engine signal
        pattern_sig = None
        if self.pattern.available and len(candles) >= 50:
            pattern_sig = self.pattern.analyze("", candles[-100:])
            if pattern_sig:
                pattern_conf = pattern_sig.get("confidence", 0.5)
                if pattern_sig.get("direction") == "LONG" and score > 0.5:
                    score = (score*0.7 + pattern_conf*0.3)
                elif pattern_sig.get("direction") == "SHORT" and score < 0.5:
                    score = (score*0.7 + (1-pattern_conf)*0.3)

        # Threshold z cross-learning
        threshold = evolved.get("confidence_threshold", self._conf_threshold)

        if score >= threshold:
            direction = "long"
        elif (1-score) >= threshold:
            direction = "short"; score = 1-score
        else:
            direction = "hold"; score = 0.5

        pts["pattern"] = pattern_sig.get("sources", []) if pattern_sig else []
        return score, direction, pts

    # ── Zapis wyników ─────────────────────────────────────────────────────────

    def _record(self, result: TradeResult):
        """Zapisuje wynik transakcji do SharedKnowledge."""
        self._n_trades += 1
        if result.pnl_usd >= 0: self._n_wins += 1
        self._total_pnl += result.pnl_usd

        self.db.record_trade(
            module       = self.id,
            exchange     = result.exchange,
            symbol       = result.symbol,
            direction    = result.direction,
            entry        = result.entry,
            exit_price   = result.exit_price,
            pnl_pct      = result.pnl_pct,
            pnl_usd      = result.pnl_usd,
            duration_s   = result.duration_s,
            close_why    = result.close_why,
            confidence   = result.confidence,
            leverage     = result.leverage,
            regime       = result.regime,
            signal_data  = result.signal,
            rl_action    = result.rl_action,
            rl_engine    = result.rl_engine,
            pattern_type = result.pattern,
        )

        # Feedback do RL engines
        if self.rl.available:
            reward = result.pnl_pct * result.leverage * 10
            self.rl.record_outcome(result.symbol, reward, result.pnl_pct, {})

    def _heartbeat(self, status: str = "running"):
        pairs_str = ",".join(list(self._positions.keys())[:5])
        wr = self._n_wins/max(self._n_trades,1)
        self.db.heartbeat(
            module    = self.id,
            pid       = os.getpid(),
            status    = status,
            n_open    = len(self._positions),
            n_trades  = self._n_trades,
            pnl_usd   = self._total_pnl,
            win_rate  = wr,
            active_pairs = pairs_str,
        )

    # ── Subklasy implementują ─────────────────────────────────────────────────
    async def run(self): raise NotImplementedError


# ══════════════════════════════════════════════════════════════════════════════
#  MODULE 1: NEXUS SWARM — 1000 minibotów ultra-scalp
# ══════════════════════════════════════════════════════════════════════════════

class NexusSwarmModule(TradingModuleBase):
    """
    Implementacja NEXUS SWARM:
    - 1000 mikrobotów, każdy = 1 para walutowa
    - Własne połączenia do wszystkich dostępnych giełd
    - Cel: 0.1% per trade, setki transakcji dziennie
    - SwarmIntelligence: dzielenie wiedzy między botami przez SharedKnowledge
    - RL-driven: każdy bot używa OmegaRLOrchestrator
    """

    LABEL    = "NEXUS SWARM — 1000 UltraScalp MiniBots"
    COLOR    = "\033[96m"
    EMOJI    = "🐝"
    N_BOTS   = 1000
    TARGET_MOVE = 0.0012   # 0.12% cel
    MAX_POS     = 40

    def __init__(self, *args, **kwargs):
        super().__init__("swarm", *args, **kwargs)
        self._bot_stats: Dict[str, Dict] = {}
        self._swarm_thresholds = {"min_move": 0.0008, "ob_min": 0.15}

    async def run(self):
        self.log.info(f"🐝 {self.LABEL} START")

        # Najpierw spróbuj załadować oryginalny moduł
        mod = ML.load("nexus_swarm", "nexus_swarm.py")
        if mod:
            SwarmOrch = getattr(mod, "SwarmOrchestrator", None)
            if SwarmOrch:
                try:
                    orch = SwarmOrch()
                    self.log.info("✅ Używam oryginalnego SwarmOrchestratora")
                    # Wstrzyknij cross-learning
                    orch.db = self.db
                    orch.omega_record = self._record
                    await asyncio.gather(
                        orch.run(),
                        self._hb_loop(),
                        self._sync_knowledge_loop(),
                        return_exceptions=True
                    )
                    return
                except Exception as e:
                    self.log.warning(f"SwarmOrch error: {e} — fallback")
                    await self.healer.heal_error("swarm", e)

        # Własna implementacja SWARM
        await self.connect_exchanges(list({
            "binanceusdm","bybit","okx","gate","mexc","bitget","phemex","bitmex"
        }))

        if not self._exs:
            self.log.warning("[SWARM] Brak giełd — monitoring")
            while True:
                self._heartbeat("no_exchanges")
                await asyncio.sleep(60)

        # Zbierz wszystkie pary
        all_pairs = []
        for eid, markets in self._markets.items():
            for sym in markets:
                if "USDT" in sym:
                    all_pairs.append((eid, sym))

        random.shuffle(all_pairs)
        bot_pairs = all_pairs[:self.N_BOTS]
        self.log.info(f"🐝 {len(bot_pairs)} botów na {len(self._exs)} giełdach")

        # Aktualizacja thresholdów ze SharedKnowledge
        self.log.info(f"🐝 Uruchamiam {len(bot_pairs)} coroutines...")

        # Grupuj po 100 (throttle)
        chunk = 100
        tasks = []
        for i in range(0, len(bot_pairs), chunk):
            grp = bot_pairs[i:i+chunk]
            tasks.append(self._run_bot_group(grp, delay=i/chunk*2))

        tasks += [self._hb_loop(), self._sync_knowledge_loop()]
        await asyncio.gather(*tasks, return_exceptions=True)

    async def _run_bot_group(self, pairs: List[Tuple], delay: float = 0):
        await asyncio.sleep(delay)
        await asyncio.gather(*[self._bot(eid,sym) for eid,sym in pairs],
                             return_exceptions=True)

    async def _bot(self, eid: str, sym: str):
        """Jeden mikrobot — scalp na jednej parze."""
        pos = None
        prices = deque(maxlen=120)
        cooldown = 0
        key = f"{eid}:{sym}"

        while self._running:
            try:
                await asyncio.sleep(10 + (hash(sym) % 15))  # staggered timing
                if cooldown > 0: cooldown -= 1; continue
                if len(self._positions) >= self.MAX_POS:
                    await asyncio.sleep(30); continue

                # Pobierz cenę
                t = await self._fetch_ticker(eid, sym)
                if not t: continue
                price = float(t.get("last") or t.get("close") or 0)
                if price <= 0: continue
                prices.append(price)

                # Synchronizuj progi ze swarm intelligence (SharedKnowledge)
                thresholds = self.db.get_param("swarm_thresholds", self._swarm_thresholds)
                min_move = thresholds.get("min_move", 0.0008)

                if pos is None:
                    if len(prices) < 20: continue

                    # Sygnał: score z TA
                    c_list = list(prices)
                    score = TA.score(c_list)

                    # RL decision
                    rl_dir, rl_conf = self.rl.decide(
                        sym,
                        (prices[-1]-prices[-2])/prices[-2] if len(prices)>=2 else 0,
                        (prices[-1]-prices[-5])/prices[-5] if len(prices)>=5 else 0,
                        TA.rsi(np.array(c_list))[-1]/100,
                        0.5, 0.0, 0.0,
                        float(np.std(np.diff(c_list[-20:]))/np.mean(c_list[-20:])) if len(c_list)>=20 else 0.01,
                        0.0, float(score>0.6), float(score<0.4),
                    ) if self.rl.available else ("hold", 0.5)

                    # Finalna decyzja
                    if score > 0.68 or rl_dir in ("buy","long"):
                        direction = "long"; confidence = max(score, rl_conf)
                    elif score < 0.32 or rl_dir in ("sell","short"):
                        direction = "short"; confidence = max(1-score, rl_conf)
                    else: continue

                    sl_pct = min_move * 0.7
                    tp_pct = min_move * 1.5
                    sl = price*(1-sl_pct) if direction=="long" else price*(1+sl_pct)
                    tp = price*(1+tp_pct) if direction=="long" else price*(1-tp_pct)

                    pos = {
                        "entry":price, "dir":direction, "sl":sl, "tp":tp,
                        "open_ts":time.time(), "sym":sym, "eid":eid,
                        "conf":confidence, "price_at_open":price,
                    }
                    self._positions[key] = pos

                else:
                    d = pos["dir"]; e = pos["entry"]
                    hit = ""
                    if d=="long":
                        if price<=pos["sl"]: hit="SL"
                        elif price>=pos["tp"]: hit="TP"
                    else:
                        if price>=pos["sl"]: hit="SL"
                        elif price<=pos["tp"]: hit="TP"

                    if hit:
                        dur    = time.time() - pos["open_ts"]
                        pnl_p  = (price-e)/e * (1 if d=="long" else -1)
                        pnl_u  = pnl_p * 10.0 * (1 if hit=="TP" else -1) * abs(pnl_p/abs(pnl_p) if pnl_p else 1)
                        pnl_u  = abs(pnl_p)*10 if hit=="TP" else -abs(pnl_p)*10

                        self._record(TradeResult(
                            module=self.id, exchange=eid, symbol=sym,
                            direction=d, entry=e, exit_price=price,
                            pnl_pct=pnl_p, pnl_usd=pnl_u,
                            duration_s=dur, close_why=hit,
                            confidence=pos["conf"],
                        ))
                        self._positions.pop(key, None)
                        pos = None; cooldown = 2

                        # Aktualizuj swarm intelligence
                        self._update_swarm(sym, hit, pnl_p)

            except asyncio.CancelledError: break
            except Exception as e:
                self.log.debug(f"Bot {sym}: {e}")
                await asyncio.sleep(30)

    def _update_swarm(self, sym: str, result: str, pnl_pct: float):
        """Aktualizuje swarm intelligence — dzieli wiedzę z innymi botami."""
        if sym not in self._bot_stats:
            self._bot_stats[sym] = {"wins":0,"losses":0,"pnl":0.0}
        if result == "TP": self._bot_stats[sym]["wins"]  += 1
        else:               self._bot_stats[sym]["losses"] += 1
        self._bot_stats[sym]["pnl"] += pnl_pct

        # Co 50 transakcji aktualizuj globalne progi
        total = self._bot_stats[sym]["wins"] + self._bot_stats[sym]["losses"]
        if total % 50 == 0:
            all_win_rates = [
                v["wins"]/(v["wins"]+v["losses"])
                for v in self._bot_stats.values()
                if v["wins"]+v["losses"] > 0
            ]
            if all_win_rates:
                avg_wr = np.mean(all_win_rates)
                # Adaptuj próg
                new_min_move = max(0.0005, 0.0012 * (1.5 - avg_wr))
                self.db.set_param("swarm_thresholds",
                                  {"min_move": new_min_move, "avg_wr": float(avg_wr)},
                                  "swarm")

    async def _hb_loop(self):
        while self._running:
            self._heartbeat("running")
            await asyncio.sleep(10)

    async def _sync_knowledge_loop(self):
        """Co 60s synchronizuje z cross-learning DB."""
        while self._running:
            await asyncio.sleep(60)
            try:
                # Weź progi od Genesis Engine
                evolved = self.db.get_param("evolved_signal_params", {})
                if evolved.get("confidence_threshold"):
                    self._conf_threshold = evolved["confidence_threshold"]
                # Weź blacklistę
                blacklist = self.db.get_param("symbol_blacklist", [])
                # Usuń pozycje z blacklisty
                for key in list(self._positions.keys()):
                    sym = key.split(":",1)[1] if ":" in key else key
                    if sym in blacklist:
                        self._positions.pop(key, None)
            except: pass


# ══════════════════════════════════════════════════════════════════════════════
#  MODULE 2: ARBITRAGE ENGINE
# ══════════════════════════════════════════════════════════════════════════════

class ArbitrageModule(TradingModuleBase):
    """
    Cross-exchange arbitraż + triangular + statistical arb.
    Własne połączenia do WSZYSTKICH giełd jednocześnie.
    Monitoruje ceny w czasie rzeczywistym.
    """

    LABEL    = "ARBITRAGE ENGINE — Cross-Exchange + Triangular + Statistical"
    COLOR    = "\033[33m"
    EMOJI    = "⚡"
    MIN_SPREAD = 0.0025    # min 0.25% spread po fees
    MAX_POS    = 20

    async def run(self):
        self.log.info(f"⚡ {self.LABEL} START")

        # Spróbuj załadować arbitrage_engine.py
        mod = ML.load("arbitrage_engine", "arbitrage_engine.py")
        if mod:
            ArbitrageEng = getattr(mod, "ArbitrageEngine", None) or \
                           getattr(mod, "ArbitrageBot", None)
            if ArbitrageEng:
                try:
                    eng = ArbitrageEng()
                    eng.db = self.db
                    self.log.info("✅ Oryginalny ArbitrageEngine")
                    await asyncio.gather(eng.run(), self._hb_loop(), return_exceptions=True)
                    return
                except Exception as e:
                    self.log.warning(f"ArbitrageEng: {e}")
                    await self.healer.heal_error("arbitrage", e)

        # Własna implementacja
        await self.connect_exchanges(list({
            "binanceusdm","bybit","okx","gate","mexc","bitget"
        }))

        if len(self._exs) < 2:
            self.log.warning("[ARB] Potrzeba ≥2 giełd")
            while True:
                self._heartbeat("need_2_exchanges")
                await asyncio.sleep(60)

        self.log.info(f"⚡ ARB na {len(self._exs)} giełdach")
        await asyncio.gather(
            self._cross_ex_loop(),
            self._triangular_loop(),
            self._statistical_arb_loop(),
            self._funding_arb_loop(),
            self._hb_loop(),
            return_exceptions=True
        )

    async def _cross_ex_loop(self):
        """Arbitraż cen między giełdami."""
        BASE_SYMS = [
            "BTC/USDT:USDT","ETH/USDT:USDT","SOL/USDT:USDT",
            "BNB/USDT:USDT","AVAX/USDT:USDT","LINK/USDT:USDT",
            "ARB/USDT:USDT","OP/USDT:USDT","DOGE/USDT:USDT","XRP/USDT:USDT",
        ]

        while self._running:
            try:
                for sym in BASE_SYMS:
                    if len(self._positions) >= self.MAX_POS: break
                    prices = {}
                    # Zbierz ceny ze wszystkich giełd równolegle
                    tasks = [(eid, self._fetch_ticker(eid, sym)) for eid in self._exs]
                    results = await asyncio.gather(*[t[1] for t in tasks],
                                                   return_exceptions=True)
                    for (eid,_), r in zip(tasks, results):
                        if not isinstance(r, Exception) and r:
                            p = float(r.get("last") or r.get("close") or 0)
                            if p > 0: prices[eid] = p

                    if len(prices) < 2: continue

                    lo_ex  = min(prices, key=prices.get)
                    hi_ex  = max(prices, key=prices.get)
                    lo_p   = prices[lo_ex]; hi_p = prices[hi_ex]
                    spread = (hi_p - lo_p) / lo_p

                    if spread >= self.MIN_SPREAD:
                        profit = (spread - 0.001) * 100  # $100 notional
                        self.log.info(
                            f"⚡ ARB {sym.split('/')[0]}: "
                            f"BUY {lo_ex}@{lo_p:.4f} "
                            f"SELL {hi_ex}@{hi_p:.4f} "
                            f"spread={spread:.3%} "
                            f"≈+${profit:.2f}"
                        )
                        self._record(TradeResult(
                            module=self.id, exchange=f"{lo_ex}→{hi_ex}",
                            symbol=sym, direction="arb",
                            entry=lo_p, exit_price=hi_p,
                            pnl_pct=spread-0.001, pnl_usd=profit,
                            duration_s=0.1, close_why="spread",
                            confidence=0.9,
                            signal={"spread":spread,"lo":lo_ex,"hi":hi_ex},
                        ))
                    await asyncio.sleep(0.3)

            except Exception as e:
                self.log.debug(f"ARB cross: {e}")
            await asyncio.sleep(5)

    async def _triangular_loop(self):
        """Triangular arbitrage na jednej giełdzie."""
        TRIOS = [
            ("BTC/USDT:USDT","ETH/USDT:USDT","ETH/BTC"),
            ("BTC/USDT:USDT","BNB/USDT:USDT","BNB/BTC"),
            ("ETH/USDT:USDT","SOL/USDT:USDT","SOL/ETH"),
        ]
        while self._running:
            try:
                for eid in self._best_ex()[:2]:
                    for a,b,ab in TRIOS:
                        ta = await self._fetch_ticker(eid,a)
                        tb = await self._fetch_ticker(eid,b)
                        if not ta or not tb: continue
                        pa=float(ta.get("last") or 0); pb=float(tb.get("last") or 0)
                        if pa<=0 or pb<=0: continue
                        # Simplified: sprawdź czy ratio odbiega
                        ratio_mkt = pb/pa
                        # Arbitraż gdy ratio odbiega >0.3%
                        expected_ratio = round(ratio_mkt, 3)
                        deviation = abs(ratio_mkt - expected_ratio)/expected_ratio
                        if deviation > 0.003:
                            profit = deviation * 50
                            self._record(TradeResult(
                                module=self.id, exchange=eid,
                                symbol=f"{a}→{b}→{ab}",
                                direction="triangular", entry=pa, exit_price=pb,
                                pnl_pct=deviation, pnl_usd=profit,
                                duration_s=0.05, close_why="triangular_arb",
                                confidence=0.85,
                            ))
                        await asyncio.sleep(0.5)
            except: pass
            await asyncio.sleep(30)

    async def _statistical_arb_loop(self):
        """Statistical arb: pary o wysokiej korelacji."""
        PAIRS_CORR = [
            ("BTC/USDT:USDT","ETH/USDT:USDT"),
            ("SOL/USDT:USDT","AVAX/USDT:USDT"),
            ("ARB/USDT:USDT","OP/USDT:USDT"),
        ]
        history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=50))

        while self._running:
            try:
                for sym_a, sym_b in PAIRS_CORR:
                    eid = self._best_ex()[0] if self._best_ex() else None
                    if not eid: continue
                    ta = await self._fetch_ticker(eid, sym_a)
                    tb = await self._fetch_ticker(eid, sym_b)
                    if not ta or not tb: continue
                    pa=float(ta.get("last") or 0); pb=float(tb.get("last") or 0)
                    if pa<=0 or pb<=0: continue

                    history[sym_a].append(pa); history[sym_b].append(pb)
                    if len(history[sym_a]) < 20: continue

                    # Z-score
                    ratio = np.array(history[sym_a])/np.array(history[sym_b])
                    z = (ratio[-1]-np.mean(ratio))/np.std(ratio)
                    if abs(z) > 2.0:
                        self.log.info(
                            f"⚡ STAT ARB {sym_a.split('/')[0]}/{sym_b.split('/')[0]} "
                            f"z={z:.2f} → {'LONG A/SHORT B' if z<-2 else 'SHORT A/LONG B'}"
                        )
                    await asyncio.sleep(1)
            except: pass
            await asyncio.sleep(60)

    async def _funding_arb_loop(self):
        """Funding rate arbitraż: long spot + short perp gdy funding wysoki."""
        while self._running:
            try:
                for eid in list(self._exs.keys())[:2]:
                    ex = self._exs[eid]
                    if not hasattr(ex, "fetch_funding_rates"): continue
                    try:
                        frs = await asyncio.wait_for(ex.fetch_funding_rates([]), 8)
                        for sym, fr_data in (frs or {}).items():
                            fr = float(fr_data.get("fundingRate", 0) or 0)
                            if abs(fr) > 0.001:  # >0.1%
                                side = "short_perp" if fr>0 else "long_perp"
                                profit = abs(fr) * 100
                                self.log.info(
                                    f"⚡ FUNDING ARB {sym}: fr={fr:.4%} → {side} ≈+${profit:.2f}/8h"
                                )
                    except: pass
            except: pass
            await asyncio.sleep(300)

    async def _hb_loop(self):
        while self._running:
            self._heartbeat("running")
            await asyncio.sleep(10)


# ══════════════════════════════════════════════════════════════════════════════
#  MODULE 3: SWING ENGINE — 7-warstwowy, x10 lev
# ══════════════════════════════════════════════════════════════════════════════

class SwingModule(TradingModuleBase):
    """
    Nexus Swing Engine — średnioterminowy z 7 warstwami sygnałów.
    Dźwignia x10, SL=1.8×ATR, TP=2.8×RR.
    """

    LABEL    = "NEXUS SWING ENGINE — 7-Layer Signals x10 Leverage"
    COLOR    = "\033[92m"
    EMOJI    = "📈"
    MAX_POS  = 25
    LEVERAGE = 10

    async def run(self):
        self.log.info(f"📈 {self.LABEL} START")

        # Załaduj oryginalny swing engine
        mod = ML.load("nexus_swing_engine", "nexus_swing_engine.py")
        if mod:
            NexusSwingEng = getattr(mod, "NexusSwingEngine", None)
            if NexusSwingEng:
                try:
                    # Użyj oryginalnego ale z cross-learning
                    cfg = getattr(mod, "CONFIG", {})
                    cfg["dry_run"] = self.dry_run
                    eng = NexusSwingEng(cfg)
                    self.log.info("✅ Oryginalny NexusSwingEngine")
                    # Wstrzyknij SharedKnowledge
                    eng._omega_db = self.db
                    eng._omega_record = self._record
                    await asyncio.gather(
                        eng.run(),
                        self._hb_loop(),
                        self._knowledge_sync(),
                        return_exceptions=True
                    )
                    return
                except Exception as e:
                    self.log.warning(f"SwingEng: {e}")
                    await self.healer.heal_error("swing", e)

        # Własna implementacja
        await self.connect_exchanges(list({
            "binanceusdm","bybit","okx","gate","mexc","bitget"
        }))

        SYMBOLS = [
            "BTC/USDT:USDT","ETH/USDT:USDT","SOL/USDT:USDT","BNB/USDT:USDT",
            "AVAX/USDT:USDT","LINK/USDT:USDT","ARB/USDT:USDT","OP/USDT:USDT",
            "DOGE/USDT:USDT","SUI/USDT:USDT","XRP/USDT:USDT","ADA/USDT:USDT",
            "DOT/USDT:USDT","NEAR/USDT:USDT","APT/USDT:USDT","ATOM/USDT:USDT",
            "WIF/USDT:USDT","PEPE/USDT:USDT","INJ/USDT:USDT","TIA/USDT:USDT",
        ]

        self.log.info(f"📈 SWING: {len(self._exs)} giełd, {len(SYMBOLS)} par")
        await asyncio.gather(
            self._scan_loop(SYMBOLS),
            self._monitor_loop(),
            self._hb_loop(),
            self._knowledge_sync(),
            return_exceptions=True
        )

    async def _scan_loop(self, symbols: List[str]):
        """Co 3 minuty analizuje wszystkie pary na wszystkich giełdach."""
        while self._running:
            t0 = time.time()
            try:
                for eid in self._best_ex()[:4]:
                    for sym in symbols:
                        if not self._running: break
                        if len(self._positions) >= self.MAX_POS: break

                        # Pobierz świece 1h + 4h + 1d
                        c1h, c4h, c1d = await asyncio.gather(
                            self._fetch_ohlcv(eid, sym, "1h", 150),
                            self._fetch_ohlcv(eid, sym, "4h", 150),
                            self._fetch_ohlcv(eid, sym, "1d", 100),
                        )
                        if len(c4h) < 50: continue

                        # Analiza primary TF
                        score_4h, dir_4h, sig_4h = self._analyze_candles(c4h)
                        score_1d, dir_1d, _       = self._analyze_candles(c1d) if len(c1d)>=30 else (0.5,"hold",{})
                        score_1h, dir_1h, _       = self._analyze_candles(c1h) if len(c1h)>=30 else (0.5,"hold",{})

                        # Cross-TF agreement
                        bull_tfs = sum(1 for d in [dir_4h,dir_1d,dir_1h] if d=="long")
                        bear_tfs = sum(1 for d in [dir_4h,dir_1d,dir_1h] if d=="short")

                        # Evolved threshold
                        thr = self.db.get_param("evolved_signal_params", {}).get(
                            "confidence_threshold", 0.72)

                        if bull_tfs >= 2 and score_4h >= thr:
                            direction = "long"; confidence = (score_4h+score_1d*0.5+score_1h*0.3)/1.8
                        elif bear_tfs >= 2 and (1-score_4h) >= thr:
                            direction = "short"; confidence = ((1-score_4h)+(1-score_1d)*0.5+(1-score_1h)*0.3)/1.8
                        else: continue

                        # Cena + ATR
                        price = float(c4h[-1][4])
                        h_arr = [r[2] for r in c4h[-30:]]
                        l_arr = [r[3] for r in c4h[-30:]]
                        c_arr = [r[4] for r in c4h[-30:]]
                        atr_v = TA.atr(h_arr, l_arr, c_arr)

                        sl_dist = atr_v * 1.8
                        tp_dist = sl_dist * 2.8
                        sl = price - sl_dist if direction=="long" else price + sl_dist
                        tp = price + tp_dist if direction=="long" else price - tp_dist

                        key = f"{eid}:{sym}"
                        if key not in self._positions:
                            self._positions[key] = {
                                "entry":price,"dir":direction,"sl":sl,"tp":tp,
                                "trail":None,"open_ts":time.time(),
                                "sym":sym,"eid":eid,"conf":confidence,
                                "atr":atr_v,"sig":sig_4h,
                            }
                            self.log.info(
                                f"📈 SWING {'LONG' if direction=='long' else 'SHORT'} "
                                f"{sym} @{eid} "
                                f"entry={price:.4f} sl={sl:.4f} tp={tp:.4f} "
                                f"conf={confidence:.3f}"
                            )
                        await asyncio.sleep(0.5)

            except Exception as e:
                self.log.error(f"SWING scan: {e}")
                await self.healer.heal_error("swing", e)

            await asyncio.sleep(max(0, 180 - (time.time()-t0)))

    async def _monitor_loop(self):
        """Co 30s monitoruje otwarte pozycje."""
        while self._running:
            await asyncio.sleep(30)
            to_close = []
            for key, pos in list(self._positions.items()):
                t = await self._fetch_ticker(pos["eid"], pos["sym"])
                price = float(t.get("last") or t.get("close") or 0) if t else 0
                if price <= 0: continue

                # Trailing stop
                if pos["dir"] == "long":
                    if not pos["trail"] and price > pos["entry"]*(1 + pos["atr"]/pos["entry"]*1.5):
                        pos["trail"] = price - pos["atr"]*1.2
                    elif pos["trail"] and price - pos["atr"]*1.2 > pos["trail"]:
                        pos["trail"] = price - pos["atr"]*1.2
                else:
                    if not pos["trail"] and price < pos["entry"]*(1 - pos["atr"]/pos["entry"]*1.5):
                        pos["trail"] = price + pos["atr"]*1.2
                    elif pos["trail"] and price + pos["atr"]*1.2 < pos["trail"]:
                        pos["trail"] = price + pos["atr"]*1.2

                # SL/TP/Trail check
                hit = ""
                if pos["dir"]=="long":
                    if price<=pos["sl"]: hit="SL"
                    elif price>=pos["tp"]: hit="TP"
                    elif pos["trail"] and price<=pos["trail"]: hit="TRAIL"
                else:
                    if price>=pos["sl"]: hit="SL"
                    elif price<=pos["tp"]: hit="TP"
                    elif pos["trail"] and price>=pos["trail"]: hit="TRAIL"

                if hit:
                    dur = time.time() - pos["open_ts"]
                    pnl_pct = (price-pos["entry"])/pos["entry"] * (1 if pos["dir"]=="long" else -1)
                    pnl_usd = pnl_pct * self.LEVERAGE * (self.db.global_stats().get("avg_pnl",100) or 100)

                    self._record(TradeResult(
                        module=self.id, exchange=pos["eid"], symbol=pos["sym"],
                        direction=pos["dir"], entry=pos["entry"], exit_price=price,
                        pnl_pct=pnl_pct, pnl_usd=pnl_usd,
                        duration_s=dur, close_why=hit,
                        confidence=pos["conf"], leverage=self.LEVERAGE,
                        signal=pos.get("sig",{}),
                    ))
                    to_close.append(key)

            for k in to_close: self._positions.pop(k, None)

    async def _hb_loop(self):
        while self._running:
            self._heartbeat("running")
            await asyncio.sleep(15)

    async def _knowledge_sync(self):
        while self._running:
            await asyncio.sleep(120)
            try:
                evolved = self.db.get_param("evolved_signal_params", {})
                if evolved.get("confidence_threshold"):
                    self._conf_threshold = evolved["confidence_threshold"]
            except: pass


# ══════════════════════════════════════════════════════════════════════════════
#  MODULE 4: KRAKEN GOD — 8 neural + 15 RL
# ══════════════════════════════════════════════════════════════════════════════

class KrakenGodModule(TradingModuleBase):
    """Kraken God — apex entity z 8 architekturami neural + 15 RL."""

    LABEL  = "KRAKEN GOD — 8 Neural Architectures + 21 RL Soul Engines"
    COLOR  = "\033[91m"
    EMOJI  = "🔱"

    async def run(self):
        self.log.info(f"🔱 {self.LABEL} START")

        mod = ML.load("kraken_god", "kraken_god.py")
        if mod:
            KrakenGod = getattr(mod, "KrakenGod", None)
            if KrakenGod:
                try:
                    god = KrakenGod()
                    # Cross-learning injection
                    if hasattr(god, "shared_db"): god.shared_db = self.db
                    self.log.info("✅ Oryginalny KrakenGod")
                    await asyncio.gather(
                        god.run(),
                        self._hb_loop(),
                        return_exceptions=True
                    )
                    return
                except Exception as e:
                    self.log.warning(f"KrakenGod: {e}")
                    await self.healer.heal_error("god", e)

        # Fallback: używa RL + Pattern
        await self.connect_exchanges(["binanceusdm","bybit","okx"])
        SYMBOLS = [
            "BTC/USDT:USDT","ETH/USDT:USDT","SOL/USDT:USDT","BNB/USDT:USDT",
            "AVAX/USDT:USDT","LINK/USDT:USDT","ARB/USDT:USDT","XRP/USDT:USDT",
        ]
        self.log.info(f"🔱 GOD Fallback: {self.rl.n_engines} RL engines")
        await asyncio.gather(
            self._god_loop(SYMBOLS),
            self._hb_loop(),
            return_exceptions=True
        )

    async def _god_loop(self, symbols):
        while self._running:
            for eid in self._best_ex()[:2]:
                for sym in symbols:
                    if len(self._positions) >= 20: break
                    raw = await self._fetch_ohlcv(eid, sym, "1h", 100)
                    if len(raw) < 50: continue
                    score, direction, sig = self._analyze_candles(raw)
                    if direction == "hold": continue
                    price = float(raw[-1][4])
                    h=[r[2] for r in raw[-30:]]; l=[r[3] for r in raw[-30:]]; c=[r[4] for r in raw[-30:]]
                    atr_v = TA.atr(h,l,c)
                    sl = price-atr_v*1.8 if direction=="long" else price+atr_v*1.8
                    tp = price+atr_v*3.5 if direction=="long" else price-atr_v*3.5
                    key = f"{eid}:{sym}"
                    if key not in self._positions:
                        self._positions[key] = {
                            "entry":price,"dir":direction,"sl":sl,"tp":tp,
                            "open_ts":time.time(),"sym":sym,"eid":eid,"conf":score
                        }
                        self.log.info(f"🔱 GOD {direction.upper()} {sym} conf={score:.3f}")
                    await asyncio.sleep(0.5)

            # Monitor
            to_rm = []
            for key, pos in list(self._positions.items()):
                t = await self._fetch_ticker(pos["eid"], pos["sym"])
                p = float(t.get("last") or 0) if t else 0
                if p <= 0: continue
                hit = ""
                if pos["dir"]=="long":
                    if p<=pos["sl"]: hit="SL"
                    elif p>=pos["tp"]: hit="TP"
                else:
                    if p>=pos["sl"]: hit="SL"
                    elif p<=pos["tp"]: hit="TP"
                if hit:
                    dur=time.time()-pos["open_ts"]
                    pnl_pct=(p-pos["entry"])/pos["entry"]*(1 if pos["dir"]=="long" else -1)
                    self._record(TradeResult(
                        self.id,pos["eid"],pos["sym"],pos["dir"],
                        pos["entry"],p,pnl_pct,pnl_pct*100,
                        dur,hit,pos["conf"]
                    ))
                    to_rm.append(key)
            for k in to_rm: self._positions.pop(k, None)
            await asyncio.sleep(120)

    async def _hb_loop(self):
        while self._running:
            self._heartbeat("running")
            await asyncio.sleep(15)


# ══════════════════════════════════════════════════════════════════════════════
#  MODULE 5: NEXUS PRIME BRAIN
# ══════════════════════════════════════════════════════════════════════════════

class NexusBrainModule(TradingModuleBase):
    """Nexus Prime Brain — 11 warstw AI, meta-learning."""

    LABEL = "NEXUS PRIME BRAIN — 11-Layer AI Meta-Intelligence"
    COLOR = "\033[95m"
    EMOJI = "🧠"

    async def run(self):
        self.log.info(f"🧠 {self.LABEL} START")

        mod = ML.load("nexus_prime_brain", "nexus_prime_brain.py")
        if mod:
            NexusBrain = getattr(mod, "NexusPrimeBrain", None)
            if NexusBrain:
                try:
                    from nexus_prime_brain import BrainMode
                    brain = NexusBrain(mode=BrainMode.PAPER if self.dry_run else BrainMode.LIVE)
                    # Cross-learning
                    if hasattr(brain, "memory"): brain._omega_db = self.db
                    self.log.info("✅ NexusPrimeBrain (11 layers)")
                    await asyncio.gather(
                        brain.start(pairs=[
                            "BTC/USDT","ETH/USDT","SOL/USDT","BNB/USDT",
                            "AVAX/USDT","LINK/USDT","ARB/USDT","OP/USDT",
                        ]),
                        self._hb_loop(),
                        return_exceptions=True
                    )
                    return
                except Exception as e:
                    self.log.warning(f"NexusBrain: {e}")
                    await self.healer.heal_error("brain", e)

        # Fallback
        await self._brain_fallback()

    async def _brain_fallback(self):
        await self.connect_exchanges(["binanceusdm","bybit","okx"])
        SYMS = ["BTC/USDT:USDT","ETH/USDT:USDT","SOL/USDT:USDT","BNB/USDT:USDT"]
        self.log.info("🧠 BRAIN Fallback: meta-ensemble")
        while self._running:
            for eid in self._best_ex()[:2]:
                for sym in SYMS:
                    if len(self._positions)>=12: break
                    raw4h = await self._fetch_ohlcv(eid,sym,"4h",150)
                    if len(raw4h)<50: continue
                    score, direction, sig = self._analyze_candles(raw4h)
                    # Brain wymaga wyższego confidence
                    if direction=="hold" or score<0.80: continue
                    price=float(raw4h[-1][4])
                    h=[r[2] for r in raw4h[-30:]]; l=[r[3] for r in raw4h[-30:]]; c=[r[4] for r in raw4h[-30:]]
                    atr_v=TA.atr(h,l,c)
                    sl=price-atr_v*2.0 if direction=="long" else price+atr_v*2.0
                    tp=price+atr_v*4.0 if direction=="long" else price-atr_v*4.0
                    key=f"{eid}:{sym}"
                    if key not in self._positions:
                        self._positions[key]={"entry":price,"dir":direction,"sl":sl,"tp":tp,
                                               "open_ts":time.time(),"sym":sym,"eid":eid,"conf":score}
                        self.log.info(f"🧠 BRAIN {direction.upper()} {sym} conf={score:.3f}")
                    await asyncio.sleep(1)
            await asyncio.sleep(300)

    async def _hb_loop(self):
        while self._running:
            self._heartbeat("running")
            await asyncio.sleep(15)


# ══════════════════════════════════════════════════════════════════════════════
#  CROSS-LEARNING ENGINE — serce systemu uczenia
# ══════════════════════════════════════════════════════════════════════════════

class CrossLearningEngine:
    """
    Serce systemu adaptacji.
    Co 5 minut:
    1. Zbiera wzorce wygrywających transakcji ze wszystkich modułów
    2. Propaguje skuteczne sygnały do hot_params
    3. Aktualizuje wagi kapitałowe na podstawie win-rate
    4. Uruchamia cykl ewolucji Genesis Engine
    5. Aktualizuje blacklistę problematycznych symboli
    6. Wywołuje trening Gauntlet w tle
    """

    def __init__(
        self,
        db:       SharedKnowledgeDB,
        genesis:  GenesisIntegration,
        gauntlet: GauntletIntegration,
        rl:       RLIntegration,
        healer:   SelfHealingIntegration,
    ):
        self.db       = db
        self.genesis  = genesis
        self.gauntlet = gauntlet
        self.rl       = rl
        self.healer   = healer
        self.log      = logging.getLogger("CrossLearn")
        self._cycle   = 0
        self._gauntlet_cycles = 0

    async def run(self):
        """Główna pętla cross-learning."""
        self.log.info("🔄 CrossLearningEngine START")

        while True:
            await asyncio.sleep(300)   # co 5 minut
            self._cycle += 1

            try:
                # 1. Propaguj wygrywające sygnały
                await self._propagate_winners()

                # 2. Aktualizuj wagi
                self._update_capital_weights()

                # 3. Aktualizuj blacklistę
                self._update_blacklist()

                # 4. Co 3 cykle — ewolucja Genesis
                if self._cycle % 3 == 0:
                    await self._run_genesis_evolution()

                # 5. Co 6 cykli — Gauntlet trening
                if self._cycle % 6 == 0:
                    asyncio.create_task(self._run_gauntlet())

                # 6. Co 12 cykli — SkillHunter
                if self._cycle % 12 == 0:
                    asyncio.create_task(self._skill_hunt())

                # 7. Co 24 cyklu — Adversarial trening
                if self._cycle % 24 == 0:
                    asyncio.create_task(self._run_adversarial())

                # 8. Health check
                if self._cycle % 4 == 0:
                    await self._health_check()

                self.log.info(
                    f"🔄 CrossLearn cycle #{self._cycle} done — "
                    f"trades: {self.db.global_stats()['n_trades']}"
                )

            except Exception as e:
                self.log.error(f"CrossLearn: {e}")

    async def _propagate_winners(self):
        """Propaguje wzorce wygrywających transakcji."""
        winners = self.db.get_winning_patterns(50)
        if not winners: return

        from collections import Counter

        # Najskuteczniejsze kierunki per symbol
        dir_counts = Counter()
        for w in winners:
            if float(w.get("pnl",0)) > 0.004:
                dir_counts[f"{w['symbol']}:{w['dir']}"] += 1
        if dir_counts:
            self.db.set_param("top_directions", dict(dir_counts.most_common(15)), "cross_learn")

        # Które wskaźniki były aktywne
        indicator_counts = Counter()
        for w in winners[:50]:
            try:
                sig = json.loads(w.get("signals","{}"))
                for k,v in sig.items():
                    if v: indicator_counts[k] += 1
            except: pass
        if indicator_counts:
            self.db.set_param("active_indicators",
                              dict(indicator_counts.most_common(10)), "cross_learn")

        # Zaktualizuj próg confidence (average winning confidence)
        avg_conf = np.mean([float(w.get("conf",0.7)) for w in winners[:20]])
        self.db.set_param("winning_avg_confidence", float(avg_conf), "cross_learn")
        self.log.info(f"🔄 Winners propagated: avg_conf={avg_conf:.3f}")

    def _update_capital_weights(self):
        """Adaptacyjne wagi kapitałowe — lepszy moduł = więcej kapitału."""
        stats = self.db.get_module_stats()
        if not stats: return

        weights = {}
        for s in stats:
            if s["n_trades"] > 0:
                wr    = s["win_rate"]
                weight = max(0.3, min(3.0, 0.5 + wr*2.5))
            else:
                weight = 1.0
            weights[s["module"]] = round(weight, 3)

        self.db.set_param("capital_weights", weights, "cross_learn")

        # Log top moduł
        if weights:
            best = max(weights, key=weights.get)
            self.log.info(f"🔄 Weights: best={best} ({weights[best]:.2f}x)")

    def _update_blacklist(self):
        """Identyfikuje problematyczne symbole."""
        rows = self.db.conn.execute("""
            SELECT symbol FROM symbol_scores
            WHERE losses > 5 AND score < 0.30
            ORDER BY score ASC LIMIT 15
        """).fetchall()
        blacklist = [r[0] for r in rows]
        self.db.set_param("symbol_blacklist", blacklist, "cross_learn")
        if blacklist:
            self.log.info(f"🔄 Blacklist: {blacklist[:5]}")

    async def _run_genesis_evolution(self):
        """Uruchamia cykl ewolucji Genesis Engine."""
        try:
            # Pobierz ostatnią historię transakcji do oceny fitness
            rows = self.db.conn.execute("""
                SELECT module, symbol, direction, pnl_pct, pnl_usd, confidence,
                       signal_json, regime
                FROM trades WHERE ts_close > ?
                ORDER BY ts_close DESC LIMIT 200
            """, (int((time.time()-3600)*1000),)).fetchall()

            trade_history = [
                {"module":r[0],"symbol":r[1],"direction":r[2],"pnl_pct":r[3],
                 "pnl_usd":r[4],"confidence":r[5],"signal":r[6],"regime":r[7]}
                for r in rows
            ]

            best_genome = await self.genesis.evolve_cycle(trade_history)
            if best_genome:
                self.log.info(f"🧬 Genesis evolved genome: {str(best_genome)[:80]}")

        except Exception as e:
            self.log.error(f"Genesis evolution: {e}")

    async def _run_gauntlet(self):
        """Uruchamia Gauntlet trening w tle."""
        try:
            self._gauntlet_cycles += 1
            self.log.info(f"🎯 Gauntlet training cycle #{self._gauntlet_cycles}")
            await self.gauntlet.run_training_cycle(capital=100.0)
        except Exception as e:
            self.log.error(f"Gauntlet: {e}")

    async def _run_adversarial(self):
        """Adversarial trening — rozpoznawanie pułapek."""
        try:
            n = await self.gauntlet.run_adversarial(n_sequences=50)
            if n > 0:
                self.log.info(f"🎭 Adversarial: {n} pairs trained")
        except Exception as e:
            self.log.error(f"Adversarial: {e}")

    async def _skill_hunt(self):
        """Odkrywa nowe biblioteki przez SkillHunter."""
        try:
            skills = await self.genesis.hunt_skills()
            if skills:
                self.log.info(f"🔍 SkillHunter: {skills[:3]}")
        except Exception as e:
            self.log.debug(f"SkillHunt: {e}")

    async def _health_check(self):
        """Sprawdza zdrowie modułów."""
        try:
            stats = self.db.get_module_stats()
            for s in stats:
                last_hb = s.get("last_hb", 0)
                if last_hb and (time.time()*1000 - last_hb) > 120_000:
                    self.log.warning(f"⚠ [{s['module']}] brak heartbeat >2min")
        except: pass


# ══════════════════════════════════════════════════════════════════════════════
#  MASTER CONSOLE
# ══════════════════════════════════════════════════════════════════════════════

class OmegaConsole:
    """TUI dla całego systemu — widać WSZYSTKIE moduły i ich statystyki."""

    def __init__(self, db: SharedKnowledgeDB):
        self.db = db
        self._started = time.time()

    def render(self, modules: List[TradingModuleBase]):
        now = datetime.now(UTC)
        uptime = time.time() - self._started
        uh,um,us = int(uptime//3600),int((uptime%3600)//60),int(uptime%60)
        stats = self.db.get_module_stats()
        stats_map = {s["module"]:s for s in stats}
        totals = self.db.global_stats()
        top_syms = self.db.get_top_symbols(8)
        best_genome = self.db.get_best_genome()

        lines = [CLEAR]

        # ── HEADER ─────────────────────────────────────────────────────────
        lines.append(f"{CY}{BD}{'═'*96}{RS}")
        lines.append(
            f"  {WH}{BD}NEXUS PRIME OMEGA — MAXIMUM INTEGRATION{RS}  "
            f"{YE}◎ DRY RUN{RS}  "
            f"{DM}⏱ {uh:02d}:{um:02d}:{us:02d}  "
            f"{now.strftime('%H:%M:%S UTC')}{RS}"
        )
        lines.append(f"{CY}{'─'*96}{RS}")

        # ── GLOBAL STATS ────────────────────────────────────────────────────
        gs = totals
        wr_c = GR if gs['win_rate']>=0.5 else RD
        pnl_c = GR if gs['total_pnl']>=0 else RD
        lines.append(
            f"  Transakcje dziś: {WH}{BD}{gs['n_trades']:,}{RS}  │  "
            f"WR: {wr_c}{gs['win_rate']:.1%}{RS}  │  "
            f"PnL: {pnl_c}{gs['total_pnl']:+.2f}${RS}  │  "
            f"Avg PnL: {pnl_c}{gs['avg_pnl']*100:+.3f}%{RS}  │  "
            f"Moduły: {WH}{gs['n_modules']}{RS}"
        )

        # ── CROSS-LEARNING STATUS ───────────────────────────────────────────
        weights = self.db.get_param("capital_weights", {})
        bl_len  = len(self.db.get_param("symbol_blacklist", []))
        top_dir = self.db.get_param("top_directions", {})
        top_d   = list(top_dir.items())[0][0].split(":") if top_dir else ["?","?"]
        lines.append(
            f"  {PU}Cross-Learn:{RS} "
            f"weights={len(weights)}  "
            f"blacklist={bl_len}  "
            f"best_dir={GD}{top_d[0].split('/')[0] if '/' in top_d[0] else top_d[0]}:{top_d[1]}{RS}  "
            f"genesis={'✅' if best_genome else '⏳'}"
            + (f"(fit={best_genome['fitness']:.4f})" if best_genome else "")
        )
        lines.append(f"{CY}{'─'*96}{RS}")

        # ── MODULE TABLE ────────────────────────────────────────────────────
        lines.append(
            f"  {DM}{'Moduł':<26} {'Status':<12} {'Pos':>4} {'Trades':>7} "
            f"{'WR':>6} {'PnL$':>10} {'Avg%':>7} {'HB':>5} {'Weight':>7}{RS}"
        )
        lines.append(f"  {DM}{'─'*92}{RS}")

        for mod in modules:
            st = stats_map.get(mod.id, {})
            status  = st.get("status", "unknown")
            n_open  = st.get("n_open", 0)
            n_tr    = st.get("n_trades", 0)
            wr      = st.get("win_rate", 0.0)
            pnl     = st.get("pnl_usd", 0.0)
            avg     = st.get("avg_pnl", 0.0)
            hb      = st.get("last_hb", 0)
            weight  = weights.get(mod.id, 1.0)
            err     = st.get("error","")

            age = int(time.time() - hb/1000) if hb else 9999
            age_s = f"{age}s" if age<60 else f"{age//60}m"
            age_c = DM if age<30 else YE if age<120 else RD

            st_c = GR if status=="running" else YE if "fallback" in status else RD
            wrc  = GR if wr>=0.55 else YE if wr>=0.45 else RD
            pc   = GR if pnl>=0 else RD
            wt_c = GR if weight>=1.5 else YE if weight>=0.8 else RD

            label = f"{mod.COLOR}{mod.EMOJI} {mod.id:<18}{RS}"
            lines.append(
                f"  {label} {st_c}{status:<12}{RS} "
                f"{n_open:>4} {n_tr:>7,} "
                f"{wrc}{wr:>5.1%}{RS} {pc}{pnl:>+10.2f}{RS} "
                f"{pc}{avg*100:>+6.3f}%{RS} "
                f"{age_c}{age_s:>5}{RS} "
                f"{wt_c}{weight:>6.2f}x{RS}"
            )
            if err:
                lines.append(f"    {RD}{DM}{err[:80]}{RS}")

        # ── TOP SYMBOLS ─────────────────────────────────────────────────────
        lines.append(f"\n  {DM}TOP SYMBOLE (score):{RS}")
        sym_line = "  "
        for s in top_syms[:8]:
            score = float(s.get("score",0.5))
            c = GR if score>=0.6 else YE if score>=0.45 else RD
            sym_line += f" {c}{s['symbol'].split('/')[0]}{RS}({score:.2f})"
        lines.append(sym_line)

        # ── LOADED MODULES ──────────────────────────────────────────────────
        lines.append(f"\n  {DM}Załadowane moduły Python: {', '.join(ML.loaded[:8])}{RS}")
        if ML.failed:
            lines.append(f"  {DM}Fallback (plik brak): {', '.join(ML.failed[:6])}{RS}")

        lines.append(
            f"\n  {DM}Log: {_LOG_PATH}  │  DB: omega_state/omega_knowledge.db  │  "
            f"Ctrl+C = graceful shutdown{RS}"
        )
        lines.append(f"{CY}{BD}{'═'*96}{RS}\n")

        print("\n".join(lines), flush=True)

    async def run(self, modules: List[TradingModuleBase]):
        while True:
            try: self.render(modules)
            except Exception as e: log.debug(f"Console: {e}")
            await asyncio.sleep(6)


# ══════════════════════════════════════════════════════════════════════════════
#  NEXUS OMEGA MAX — GŁÓWNY ORCHESTRATOR
# ══════════════════════════════════════════════════════════════════════════════

class NexusOmegaMax:
    """
    Master orchestrator całego systemu MAXIMUM.
    Uruchamia wszystkie moduły + infrastrukturę + cross-learning.
    Każdy moduł = osobna coroutine z własnym połączeniem giełdowym.
    """

    def __init__(self, dry_run: bool = True, no_display: bool = False):
        self.dry_run    = dry_run
        self.no_display = no_display
        self._running   = False

        log.info("🚀 NexusOmegaMax init...")

        # ── Ładowanie wszystkich modułów Python ───────────────────────────
        log.info("📦 Ładowanie modułów systemu...")
        self._load_all_modules()

        # ── Core infrastructure ──────────────────────────────────────────
        self.db      = SharedKnowledgeDB()
        self.rl      = RLIntegration(self.db)
        self.pattern = PatternIntegration(self.db)
        self.data    = DataEngineIntegration(self.db)
        self.healer  = SelfHealingIntegration(self.db)
        self.genesis = GenesisIntegration(self.db)
        self.gauntlet= GauntletIntegration(self.db, self.rl)

        # ── Trading modules ──────────────────────────────────────────────
        _args = (self.db, self.rl, self.pattern, self.data, self.healer, dry_run)
        self.modules: List[TradingModuleBase] = [
            NexusSwarmModule(*_args),
            ArbitrageModule(*_args),
            SwingModule(*_args),
            KrakenGodModule(*_args),
            NexusBrainModule(*_args),
        ]

        # ── Cross-learning ───────────────────────────────────────────────
        self.learner = CrossLearningEngine(
            self.db, self.genesis, self.gauntlet, self.rl, self.healer
        )

        # ── Console ──────────────────────────────────────────────────────
        self.console = OmegaConsole(self.db)

    def _load_all_modules(self):
        """Dynamiczny import wszystkich dostępnych modułów."""
        to_load = [
            ("rl_engines_v2",      "rl_engines_v2.py"),
            ("rl_engines_v2",      "rl_engines_v2-2.py"),
            ("nexus_genesis_engine","nexus_genesis_engine.py"),
            ("self_healing_engine","self_healing_engine-1.py"),
            ("self_healing_engine","self_healing_engine.py"),
            ("merged_gauntlet",    "merged_gauntlet.py"),
            ("ultimate_training",  "ultimate_training.py"),
            ("pattern_engine",     "pattern_engine.py"),
            ("nexus_data_engine",  "nexus_data_engine.py"),
            ("live_data_feeder",   "live_data_feeder.py"),
            ("nexus_swarm",        "nexus_swarm.py"),
            ("nexus_swing_engine", "nexus_swing_engine.py"),
            ("kraken_god",         "kraken_god.py"),
            ("nexus_prime_brain",  "nexus_prime_brain.py"),
            ("nexus_genesis_engine","nexus_genesis_engine.py"),
            ("omega_telegram_bridge","omega_telegram_bridge-1.py"),
            ("connector",          "connector.py"),
            ("position_manager",   "position_manager.py"),
            ("arbitrage_engine",   "arbitrage_engine.py"),
            ("genetic_optimizer",  "genetic_optimizer.py"),
        ]
        for name, path in to_load:
            if name not in ML.loaded:
                ML.load(name, path)

        log.info(f"📦 Załadowane: {ML.loaded}")
        if ML.failed:
            log.info(f"📦 Fallback (brak pliku): {ML.failed}")

    async def start(self):
        """Uruchamia CAŁY system."""
        self._print_banner()
        self._running = True

        # Inicjalny heartbeat
        for mod in self.modules:
            mod._running = True
            self.db.heartbeat(mod.id, os.getpid(), "starting")

        # Uruchom data engine
        all_symbols = [
            "BTC/USDT:USDT","ETH/USDT:USDT","SOL/USDT:USDT","BNB/USDT:USDT",
            "AVAX/USDT:USDT","LINK/USDT:USDT","ARB/USDT:USDT","OP/USDT:USDT",
            "DOGE/USDT:USDT","SUI/USDT:USDT","XRP/USDT:USDT","ADA/USDT:USDT",
        ]
        await self.data.start(all_symbols)

        # Pełna lista tasków
        tasks = [
            # Trading modules
            asyncio.create_task(m.run(), name=f"MOD_{m.id}")
            for m in self.modules
        ] + [
            # Infrastructure
            asyncio.create_task(self.learner.run(),        name="CrossLearn"),
            asyncio.create_task(self._health_loop(),       name="HealthLoop"),
            asyncio.create_task(self._snapshot_loop(),     name="Snapshots"),
            asyncio.create_task(self._rl_save_loop(),      name="RLSave"),
        ]

        if not self.no_display:
            tasks.append(asyncio.create_task(
                self.console.run(self.modules), name="Console"))

        log.info(f"🚀 {len(tasks)} tasków aktywnych — SYSTEM ONLINE")
        await asyncio.gather(*tasks, return_exceptions=True)

    async def _health_loop(self):
        """Monitoruje zdrowie modułów, restart przy awarii."""
        while self._running:
            await asyncio.sleep(30)
            try:
                scores = await self.healer.run_health_oracle([m.id for m in self.modules])
                for mod in self.modules:
                    health = scores.get(mod.id, 1.0)
                    if health < 0.3:
                        log.warning(f"⚠ [{mod.id}] HealthOracle: score={health:.2f}")
            except: pass

    async def _snapshot_loop(self):
        """Co 15 minut zapisuje snapshot systemu."""
        while self._running:
            await asyncio.sleep(900)
            try:
                snap = {
                    "ts": int(time.time()),
                    "modules": [{"id":m.id,"trades":m._n_trades,"pnl":m._total_pnl,
                                  "wins":m._n_wins} for m in self.modules],
                    "totals": self.db.global_stats(),
                    "loaded_modules": ML.loaded,
                    "best_genome": self.db.get_best_genome(),
                    "capital_weights": self.db.get_param("capital_weights", {}),
                    "rl_engines": self.rl.n_engines,
                }
                path = f"omega_state/snapshots/snap_{int(time.time())}.json"
                Path(path).write_text(json.dumps(snap, indent=2))
                snaps = sorted(Path("omega_state/snapshots").glob("snap_*.json"))
                for old in snaps[:-30]: old.unlink(missing_ok=True)
            except Exception as e:
                log.error(f"Snapshot: {e}")

    async def _rl_save_loop(self):
        """Co 30 minut zapisuje modele RL."""
        while self._running:
            await asyncio.sleep(1800)
            self.rl.save_all()

    async def stop(self):
        log.info("🛑 Zatrzymuję NEXUS OMEGA MAX...")
        self._running = False
        for mod in self.modules:
            mod._running = False
        self.rl.save_all()
        self.db.close()
        log.info("✅ System zatrzymany. Modele RL zapisane.")

    def _print_banner(self):
        mode = "◎ DRY RUN" if self.dry_run else "⚡ LIVE TRADING"
        print(f"""
{CY}{BD}{'╔'+'═'*94+'╗'}
║{'NEXUS PRIME OMEGA — MAXIMUM INTEGRATION  v6.0':^94}║
║{f'Tryb: {mode}  │  Moduły: {len(self.modules)}  │  RL: {self.rl.n_engines} engines':^94}║
║{f'Python: {sys.version.split()[0]}  │  Log: {_LOG_PATH}':^94}║
{'╚'+'═'*94+'╝'}{RS}

{WH}Załadowane komponenty:{RS}
  RL Engines:  {GR if self.rl.available else RD}{"✅ "+str(self.rl.n_engines)+" Soul Engines" if self.rl.available else "⚠ Fallback"}{RS}
  Pattern:     {GR if self.pattern.available else YE}{"✅ LSTM+CNN+Genetic" if self.pattern.available else "⚠ Builtin TA"}{RS}
  Genesis:     {GR if self.genesis.available else YE}{"✅ NSGA-II+MAP-Elites+Council" if self.genesis.available else "⚠ Builtin evolve"}{RS}
  Gauntlet:    {GR if self.gauntlet.available else YE}{"✅ 12 regimes+47 events" if self.gauntlet.available else "⚠ Builtin training"}{RS}
  SelfHeal:    {GR if self.healer.available else YE}{"✅ NeuralNLP+AutoFixer+Claude" if self.healer.available else "⚠ Builtin repairs"}{RS}

{WH}Moduły handlowe:{RS}
""")
        for m in self.modules:
            print(f"  {m.COLOR}{m.EMOJI} {m.LABEL}{RS}")
        print(f"""
{YE}Inicjalizacja... (~30s){RS}
{DM}Ctrl+C = graceful shutdown{RS}
""")


# ══════════════════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════

async def main():
    import argparse
    parser = argparse.ArgumentParser(
        description="NEXUS PRIME OMEGA MAXIMUM — v6.0",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Tryby:
  python omega_max.py               # DRY RUN — pełny system
  python omega_max.py --no-display  # bez TUI (tylko logi)
  python omega_max.py --live        # LIVE (wymaga kluczy API)

Co system robi AUTOMATYCZNIE:
  • Ładuje wszystkie dostępne moduły Python (.py)
  • Używa 21 Soul Engines RL do decyzji handlowych
  • PatternEngine (LSTM+CNN) generuje zaawansowane sygnały
  • Genesis Engine ewoluuje strategie co 15 minut (NSGA-II)
  • Gauntlet trenuje RL engines na 12 reżimach co 30 minut
  • Self-Healing naprawia błędy automatycznie
  • Cross-Learning propaguje wiedzę między modułami co 5 minut
  • SharedKnowledge DB synchronizuje wszystkie moduły
  • Adaptive weights: lepszy moduł = więcej kapitału
        """
    )
    parser.add_argument("--live",       action="store_true")
    parser.add_argument("--no-display", action="store_true")
    args = parser.parse_args()

    if args.live:
        print(f"\n{'!'*64}")
        print("  ⚠  LIVE TRADING — PRAWDZIWY KAPITAŁ")
        print(f"{'!'*64}")
        if input("  Wpisz 'URUCHOM LIVE': ").strip() != "URUCHOM LIVE":
            print("Anulowano."); return

    system = NexusOmegaMax(dry_run=not args.live, no_display=args.no_display)

    def _shutdown(sig, frame):
        log.info("\n⌛ Shutdown signal...")
        asyncio.ensure_future(system.stop())

    signal.signal(signal.SIGINT,  _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    await system.start()


if __name__ == "__main__":
    asyncio.run(main())
