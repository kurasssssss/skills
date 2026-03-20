#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════════════════════╗
║         NEXUS PRIME — DEPENDENCY INSTALLER v1.0                                ║
║         "Install everything. Regret nothing."                                   ║
║                                                                                  ║
║  Instaluje WSZYSTKIE zależności systemu handlowego Nexus Prime / Kraken Ultra   ║
║  w prawidłowej kolejności z weryfikacją, fallbackami i diagnostyką.             ║
╚══════════════════════════════════════════════════════════════════════════════════╝

Użycie:
    python install_deps.py                  # pełna instalacja
    python install_deps.py --check          # tylko sprawdź co brakuje
    python install_deps.py --group core     # tylko jedna grupa
    python install_deps.py --fast           # pomiń ciężkie ML paczki
    python install_deps.py --verbose        # pełny output pip
"""

from __future__ import annotations

import argparse
import importlib
import importlib.util
import json
import os
import platform
import subprocess
import sys
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

# ── Kolory terminala ──────────────────────────────────────────────────────────

class C:
    RESET  = "\033[0m"
    BOLD   = "\033[1m"
    DIM    = "\033[2m"
    CYAN   = "\033[96m"
    GREEN  = "\033[92m"
    YELLOW = "\033[93m"
    RED    = "\033[91m"
    BLUE   = "\033[94m"
    PURPLE = "\033[95m"
    GOLD   = "\033[33m"
    WHITE  = "\033[97m"

def c(color: str, text: str) -> str:
    return f"{color}{text}{C.RESET}"

def ok(msg):    print(f"  {c(C.GREEN,  '✓')}  {msg}")
def fail(msg):  print(f"  {c(C.RED,    '✗')}  {msg}")
def warn(msg):  print(f"  {c(C.YELLOW, '⚠')}  {msg}")
def info(msg):  print(f"  {c(C.CYAN,   '·')}  {msg}")
def head(msg):  print(f"\n{c(C.BOLD+C.WHITE, msg)}")
def skip(msg):  print(f"  {c(C.DIM,    '○')}  {c(C.DIM, msg)}")


# ══════════════════════════════════════════════════════════════════════════════
#  DEFINICJE PACZEK — pogrupowane tematycznie
# ══════════════════════════════════════════════════════════════════════════════

@dataclass
class Package:
    pip_name:    str                    # nazwa do pip install
    import_name: str                    # nazwa do import (może się różnić)
    description: str
    required:    bool = True            # False = opcjonalna ale przydatna
    alternatives: List[str] = field(default_factory=list)  # fallback pip names
    post_install: Optional[str] = None  # komenda do wykonania po instalacji
    min_version:  Optional[str] = None


PACKAGE_GROUPS: Dict[str, Dict] = {

    # ──────────────────────────────────────────────────────────────────────────
    # 1. CORE — absolutnie wymagane do uruchomienia czegokolwiek
    # ──────────────────────────────────────────────────────────────────────────
    "core": {
        "label": "CORE — Fundamenty systemu",
        "color": C.CYAN,
        "packages": [
            Package("numpy",            "numpy",    "Obliczenia numeryczne — WSZYSTKIE wskaźniki",          True),
            Package("asyncio",          "asyncio",  "Async event loop (stdlib Python 3.4+)",                True),
            Package("aiohttp",          "aiohttp",  "Async HTTP + WebSocket — live dane giełdowe",          True),
            Package("ccxt",             "ccxt",     "Multi-exchange REST API — 100+ giełd",                 True),
            Package("python-dotenv",    "dotenv",   "Zmienne środowiskowe z pliku .env",                    True),
            Package("pydantic",         "pydantic", "Walidacja danych i konfiguracji",                      True),
            Package("orjson",           "orjson",   "Ultraszybki JSON parser (10× szybszy od stdlib)",      True),
            Package("msgpack",          "msgpack",  "Binarny serializer — wydajniejszy niż JSON",           False),
        ]
    },

    # ──────────────────────────────────────────────────────────────────────────
    # 2. EXCHANGE — komunikacja z giełdami
    # ──────────────────────────────────────────────────────────────────────────
    "exchange": {
        "label": "EXCHANGE — Komunikacja z giełdami",
        "color": C.GREEN,
        "packages": [
            Package("websockets",            "websockets",     "WebSocket client dla live streamingu ticków",       True),
            Package("websocket-client",      "websocket",      "Alternatywny WS client (Binance/Bybit direct API)", True),
            Package("httpx",                 "httpx",          "Async HTTP z HTTP/2 — szybsze niż requests",        True),
            Package("requests",              "requests",       "Sync HTTP fallback dla REST API",                   True),
            Package("aiofiles",              "aiofiles",       "Async file I/O — logi i zapis modeli",             True),
            Package("certifi",               "certifi",        "SSL certyfikaty — bezpieczne połączenia HTTPS",     True),
            Package("cryptography",          "cryptography",   "HMAC-SHA256 — podpisywanie requestów giełdowych",   True),
            Package("PyNaCl",                "nacl",           "Kryptografia — ED25519 dla niektórych giełd",       False),
        ]
    },

    # ──────────────────────────────────────────────────────────────────────────
    # 3. DATA — przetwarzanie danych rynkowych
    # ──────────────────────────────────────────────────────────────────────────
    "data": {
        "label": "DATA — Przetwarzanie danych rynkowych",
        "color": C.BLUE,
        "packages": [
            Package("pandas",           "pandas",       "DataFrames — OHLCV processing, backtesting",           True),
            Package("pandas-ta",        "pandas_ta",    "200+ wskaźników TA zbudowanych na Pandas",             True),
            Package("ta-lib",           "talib",        "TA-Lib C bindings — najszybsze wskaźniki",             False,
                    alternatives=["TA-Lib", "ta-lib-binary"]),
            Package("ta",               "ta",           "Pure-Python TA fallback gdy brak ta-lib",              True),
            Package("polars",           "polars",       "Ultra-szybki DataFrame (Rust) — duże OHLCV",          False),
            Package("pyarrow",          "pyarrow",      "Apache Arrow — columnar storage, Parquet",             True),
            Package("tables",           "tables",       "HDF5 storage — masowe dane historyczne",               False),
            Package("h5py",             "h5py",         "HDF5 Python bindings — alternatywny storage",          False),
            Package("lmdb",             "lmdb",         "Lightning Memory-Mapped DB — cache ticków",            False),
            Package("zarr",             "zarr",         "Chunked array storage — modele ML",                    False),
            Package("scipy",            "scipy",        "Naukowe algorytmy — optymalizacja, statystyki",        True),
            Package("statsmodels",      "statsmodels",  "ARIMA, GARCH, Hurst, kointegracja",                    True),
            Package("arch",             "arch",         "GARCH modele zmienności — volatility forecasting",     True),
        ]
    },

    # ──────────────────────────────────────────────────────────────────────────
    # 4. ML — Machine Learning i AI
    # ──────────────────────────────────────────────────────────────────────────
    "ml": {
        "label": "ML — Machine Learning / AI engines",
        "color": C.PURPLE,
        "packages": [
            Package("scikit-learn",     "sklearn",          "Klasyczne ML — SVM, RF, clustering, preprocessing",  True),
            Package("xgboost",          "xgboost",          "Gradient Boosting — ensemble trading signals",        True),
            Package("lightgbm",         "lightgbm",         "LightGBM — szybszy XGBoost dla dużych danych",       True),
            Package("catboost",         "catboost",         "CatBoost — categorical features handler",             False),
            Package("torch",            "torch",            "PyTorch — LSTM, Transformer, neural networks",        False,
                    alternatives=["torch --index-url https://download.pytorch.org/whl/cpu"]),
            Package("tensorflow",       "tensorflow",       "TensorFlow — alternatywne DNN",                       False,
                    alternatives=["tensorflow-cpu"]),
            Package("keras",            "keras",            "Keras high-level API dla TF/torch",                   False),
            Package("stable-baselines3","stable_baselines3","PPO, SAC, TD3, A2C — RL algorytmy",                  True),
            Package("gymnasium",        "gymnasium",        "OpenAI Gym v2 — środowiska RL",                       True,
                    alternatives=["gym"]),
            Package("optuna",           "optuna",           "Hyperparameter optimization — Bayesian search",       True),
            Package("hyperopt",         "hyperopt",         "Alternatywny HPO — TPE algorithm",                    False),
            Package("ray[tune]",        "ray",              "Distributed training — skalowanie RL",                False,
                    alternatives=["ray"]),
            Package("empyrical",        "empyrical",        "Portfolio metrics — Sharpe, Sortino, Calmar",         True),
            Package("pyfolio-reloaded", "pyfolio",          "Tearsheet analiza portfela",                          False,
                    alternatives=["pyfolio"]),
        ]
    },

    # ──────────────────────────────────────────────────────────────────────────
    # 5. SIGNAL — sygnały i wskaźniki techniczne
    # ──────────────────────────────────────────────────────────────────────────
    "signal": {
        "label": "SIGNAL — Wskaźniki i analiza techniczna",
        "color": C.GOLD,
        "packages": [
            Package("finta",            "finta",            "Financial Technical Analysis — 80+ wskaźników",       True),
            Package("hurst",            "hurst",            "Hurst exponent — trend vs mean-reversion",            True),
            Package("stockstats",       "stockstats",       "Stock statistics z Pandas",                           False),
            Package("vectorbt",         "vectorbt",         "Ultra-szybki backtesting z numpy",                    False),
            Package("backtesting",      "backtesting",      "Backtesting.py — szybki prototyping strategii",       True),
            Package("zipline-reloaded", "zipline",          "Quantopian-style backtesting",                        False,
                    alternatives=["zipline"]),
            Package("pykalman",         "pykalman",         "Kalman Filter — price smoothing, pairs trading",      True),
            Package("filterpy",         "filterpy",         "Rozszerzony Kalman Filter (EKF, UKF)",                False),
            Package("numba",            "numba",            "JIT compiler — 100× szybsze wskaźniki numpy",         True),
            Package("bottleneck",       "bottleneck",       "Szybkie numpy funkcje (nan-aware)",                   True),
        ]
    },

    # ──────────────────────────────────────────────────────────────────────────
    # 6. API — serwery i komunikacja z systemem
    # ──────────────────────────────────────────────────────────────────────────
    "api": {
        "label": "API — Serwery i interfejsy",
        "color": C.GREEN,
        "packages": [
            Package("fastapi",          "fastapi",          "FastAPI — REST API + WebSocket dashboard",             True),
            Package("uvicorn[standard]","uvicorn",          "ASGI server dla FastAPI",                              True,
                    alternatives=["uvicorn"]),
            Package("starlette",        "starlette",        "ASGI framework (FastAPI dependency)",                  True),
            Package("python-multipart", "multipart",        "Form data support dla FastAPI",                        True),
            Package("sse-starlette",    "sse_starlette",    "Server-Sent Events — live push bez WS",               False),
            Package("hypercorn",        "hypercorn",        "HTTP/2 ASGI server — alternatywa dla uvicorn",         False),
            Package("gunicorn",         "gunicorn",         "Production WSGI/ASGI process manager",                 False),
        ]
    },

    # ──────────────────────────────────────────────────────────────────────────
    # 7. TELEGRAM — bot i powiadomienia
    # ──────────────────────────────────────────────────────────────────────────
    "telegram": {
        "label": "TELEGRAM — Omega Bridge i powiadomienia",
        "color": C.CYAN,
        "packages": [
            Package("python-telegram-bot","telegram",        "Telegram Bot API — pełna integracja Omega",           True,
                    alternatives=["python-telegram-bot[webhooks]"]),
            Package("aiogram",           "aiogram",          "Alternatywny async Telegram bot framework",           False),
            Package("telethon",          "telethon",          "Telegram MTProto client — zaawansowane funkcje",      False),
        ]
    },

    # ──────────────────────────────────────────────────────────────────────────
    # 8. AI / LLM — Claude, GPT i inne LLM
    # ──────────────────────────────────────────────────────────────────────────
    "ai": {
        "label": "AI / LLM — Claude API i Self-Healing",
        "color": C.PURPLE,
        "packages": [
            Package("anthropic",        "anthropic",        "Claude API — Self-Healing, Genesis, Omega Agent",      True),
            Package("openai",           "openai",           "OpenAI API — fallback LLM dla code repair",            False),
            Package("tiktoken",         "tiktoken",         "Token counter — szacowanie kosztów API",               False),
            Package("langchain",        "langchain",        "LLM orchestration — chain of thought",                 False),
            Package("langchain-anthropic","langchain_anthropic","LangChain Anthropic provider",                     False),
        ]
    },

    # ──────────────────────────────────────────────────────────────────────────
    # 9. DATABASE — przechowywanie danych
    # ──────────────────────────────────────────────────────────────────────────
    "database": {
        "label": "DATABASE — Persistencja danych",
        "color": C.BLUE,
        "packages": [
            Package("redis",            "redis",            "Redis — cache ticków, shared memory swarm",            False),
            Package("aioredis",         "aioredis",         "Async Redis client",                                   False),
            Package("sqlalchemy",       "sqlalchemy",       "ORM — trade history, pozycje, metryki",               True),
            Package("alembic",          "alembic",          "Database migrations dla SQLAlchemy",                   False),
            Package("psycopg2-binary",  "psycopg2",         "PostgreSQL driver — produkcyjna baza",                 False,
                    alternatives=["psycopg2"]),
            Package("asyncpg",          "asyncpg",          "Async PostgreSQL — najszybszy PG driver",              False),
            Package("motor",            "motor",            "Async MongoDB driver — document store",                False),
            Package("influxdb-client",  "influxdb_client",  "InfluxDB — time-series dla cen",                       False),
            Package("pymongo",          "pymongo",          "MongoDB Python driver",                                 False),
        ]
    },

    # ──────────────────────────────────────────────────────────────────────────
    # 10. MONITORING — metryki i logi
    # ──────────────────────────────────────────────────────────────────────────
    "monitoring": {
        "label": "MONITORING — Metryki, logi, diagnostyka",
        "color": C.YELLOW,
        "packages": [
            Package("loguru",           "loguru",           "Structured logging — zastępuje logging stdlib",        True),
            Package("rich",             "rich",             "Terminal UI — progress bars, tabele, syntax hl",       True),
            Package("colorlog",         "colorlog",         "Kolorowe logi w terminalu (lżejszy niż rich)",         True),
            Package("icecream",         "icecream",         "Debug print z kontekstem — ic() zamiast print()",      False),
            Package("prometheus-client","prometheus_client", "Metryki Prometheus — trading KPIs",                   False),
            Package("sentry-sdk",       "sentry_sdk",       "Error tracking Sentry — alerty o crashach",            False),
            Package("structlog",        "structlog",        "Structured logging z JSON output",                     False),
            Package("tqdm",             "tqdm",             "Progress bars — training, batch processing",           True),
        ]
    },

    # ──────────────────────────────────────────────────────────────────────────
    # 11. VISUALIZATION — wykresy i dashboard
    # ──────────────────────────────────────────────────────────────────────────
    "visualization": {
        "label": "VISUALIZATION — Wykresy i dashboardy",
        "color": C.GOLD,
        "packages": [
            Package("plotly",           "plotly",           "Interaktywne wykresy — candlestick, equity curve",     True),
            Package("matplotlib",       "matplotlib",       "Static plots — backtest charts, confusion matrices",   True),
            Package("seaborn",          "seaborn",          "Statistical visualization na matplotlib",              False),
            Package("dash",             "dash",             "Web dashboards na Plotly — live monitoring",           False),
            Package("bokeh",            "bokeh",            "Alternatywny interactive plotting",                    False),
            Package("mplfinance",       "mplfinance",       "Matplotlib finansowe — candlestick charts",            True),
        ]
    },

    # ──────────────────────────────────────────────────────────────────────────
    # 12. SCHEDULING — harmonogramowanie zadań
    # ──────────────────────────────────────────────────────────────────────────
    "scheduling": {
        "label": "SCHEDULING — Harmonogramowanie i kolejki",
        "color": C.CYAN,
        "packages": [
            Package("apscheduler",      "apscheduler",      "Advanced Python Scheduler — cron jobs, interwały",     True),
            Package("celery",           "celery",           "Distributed task queue — background jobs",             False),
            Package("rq",               "rq",               "Redis Queue — prostsza alternatywa dla Celery",        False),
            Package("pyzmq",            "zmq",              "ZeroMQ — message passing między procesami",            False),
            Package("asyncio-mqtt",     "asyncio_mqtt",     "MQTT broker — IoT-style event bus",                    False),
        ]
    },

    # ──────────────────────────────────────────────────────────────────────────
    # 13. RISK — zaawansowane narzędzia ryzyka
    # ──────────────────────────────────────────────────────────────────────────
    "risk": {
        "label": "RISK — Zaawansowane zarządzanie ryzykiem",
        "color": C.RED,
        "packages": [
            Package("quantlib",         "QuantLib",         "QuantLib — opcje, instrumenty pochodne, wycena",       False,
                    alternatives=["QuantLib-Python"]),
            Package("riskfolio-lib",    "riskfolio",        "Portfolio optimization — CVaR, Mean-Variance",         False,
                    alternatives=["Riskfolio-Lib"]),
            Package("PyPortfolioOpt",   "pypfopt",          "Portfolio optimization — Black-Litterman, HRP",        True,
                    alternatives=["pyportfolioopt"]),
            Package("cvxpy",            "cvxpy",            "Convex optimization — portfolio constraints",           False),
            Package("cvxopt",           "cvxopt",           "Convex optimization solver",                           False),
        ]
    },

    # ──────────────────────────────────────────────────────────────────────────
    # 14. NLP / SENTIMENT — analiza sentymentu
    # ──────────────────────────────────────────────────────────────────────────
    "nlp": {
        "label": "NLP — Analiza sentymentu i newsy",
        "color": C.PURPLE,
        "packages": [
            Package("transformers",     "transformers",     "HuggingFace — BERT, sentiment analysis na newsy",      False),
            Package("sentence-transformers","sentence_transformers","Sentence embeddings — semantic search",        False),
            Package("textblob",         "textblob",         "Prosty NLP — sentiment scoring tweetów",              False),
            Package("vaderSentiment",   "vaderSentiment",   "VADER — social media sentiment (crypto-ready)",       False,
                    alternatives=["vadersentiment"]),
            Package("feedparser",       "feedparser",       "RSS/Atom — pobieranie newsów z giełdowych blogów",    True),
            Package("beautifulsoup4",   "bs4",              "HTML scraping — dane z CoinMarketCap etc.",            True,
                    alternatives=["beautifulsoup4"]),
            Package("lxml",             "lxml",             "Szybki XML/HTML parser dla BeautifulSoup",             True),
            Package("tweepy",           "tweepy",           "Twitter API — crypto sentiment z X/Twitter",           False),
        ]
    },

    # ──────────────────────────────────────────────────────────────────────────
    # 15. ON-CHAIN — dane blockchain
    # ──────────────────────────────────────────────────────────────────────────
    "onchain": {
        "label": "ON-CHAIN — Dane blockchain i DeFi",
        "color": C.BLUE,
        "packages": [
            Package("web3",             "web3",             "Web3.py — Ethereum/EVM chain data",                   False),
            Package("eth-abi",          "eth_abi",          "Ethereum ABI encoder/decoder",                         False),
            Package("python-binance",   "binance",          "Binance SDK — alternatywa do CCXT dla Binance",       False),
        ]
    },

    # ──────────────────────────────────────────────────────────────────────────
    # 16. UTILS — narzędzia pomocnicze
    # ──────────────────────────────────────────────────────────────────────────
    "utils": {
        "label": "UTILS — Narzędzia pomocnicze",
        "color": C.WHITE,
        "packages": [
            Package("click",            "click",            "CLI framework — command line interface",               True),
            Package("typer",            "typer",            "Typer — nowoczesny CLI z type hints",                  False),
            Package("python-dateutil",  "dateutil",         "Parsowanie dat — strefy czasowe, delta",               True),
            Package("pytz",             "pytz",             "Strefy czasowe — UTC handling",                        True),
            Package("arrow",            "arrow",            "Nowoczesny datetime — user-friendly API",              False),
            Package("pendulum",         "pendulum",         "Pendulum — zaawansowane datetime z TZ",                False),
            Package("pyyaml",           "yaml",             "YAML — pliki konfiguracyjne",                          True),
            Package("toml",             "toml",             "TOML — alternatywny format konfiguracji",              False,
                    alternatives=["tomli", "tomllib"]),
            Package("python-slugify",   "slugify",          "Slugify strings — nazwy plików z symboli",             False),
            Package("tabulate",         "tabulate",         "ASCII tabele — logi czytelne w terminalu",             True),
            Package("humanize",         "humanize",         "Human-readable numbers — $1.5M zamiast 1500000",       True),
            Package("retry",            "retry",            "Decorator retry — automatic retries na API calls",     True),
            Package("tenacity",         "tenacity",         "Zaawansowane retry z exponential backoff",             True),
            Package("cachetools",       "cachetools",       "LRU cache, TTL cache — cache API responses",           True),
            Package("diskcache",        "diskcache",        "Disk-based cache — persystentny cache OHLCV",          False),
            Package("joblib",           "joblib",           "Parallel computing + model serialization",             True),
            Package("dill",             "dill",             "Extended pickle — serializacja lambda, closures",       True),
            Package("psutil",           "psutil",           "System stats — CPU/RAM monitoring",                    True),
            Package("memory-profiler",  "memory_profiler",  "Memory profiling — wykrywanie memory leaks",           False),
            Package("py-spy",           "py_spy",           "Profiler — hot path detection (sampling)",             False),
            Package("line-profiler",    "line_profiler",    "Line-level profiling — optymalizacja bottlenecks",     False),
            Package("objgraph",         "objgraph",         "Object graph — wykrywanie circular references",        False),
            Package("ujson",            "ujson",            "Ultra-fast JSON — alternatywa do orjson",              False),
            Package("simplejson",       "simplejson",       "JSON z decimal support — dokładne ceny",               True),
            Package("uuid",             "uuid",             "UUID generation (stdlib Python 3.x)",                  True),
            Package("more-itertools",   "more_itertools",   "Extended itertools — chunked, windowed",               True),
            Package("toolz",            "toolz",            "Functional tools — curry, compose, memoize",           False),
            Package("attrs",            "attrs",            "Attrs — alternatywa dla dataclasses",                  False),
            Package("cattrs",           "cattr",            "Converter dla attrs/dataclasses ↔ dict/JSON",          False),
        ]
    },

    # ──────────────────────────────────────────────────────────────────────────
    # 17. SECURITY — bezpieczeństwo i klucze
    # ──────────────────────────────────────────────────────────────────────────
    "security": {
        "label": "SECURITY — Bezpieczeństwo i szyfrowanie",
        "color": C.RED,
        "packages": [
            Package("cryptography",     "cryptography",     "Fernet, RSA, ECDSA — szyfrowanie kluczy API",         True),
            Package("python-jose[cryptography]","jose",     "JWT tokens — autoryzacja dashboardu",                 False,
                    alternatives=["python-jose"]),
            Package("passlib[bcrypt]",  "passlib",          "Hashing haseł — dostęp do dashboardu",                False,
                    alternatives=["passlib"]),
            Package("keyring",          "keyring",          "System keychain — bezpieczne przechowywanie API keys", False),
            Package("python-gnupg",     "gnupg",            "GPG szyfrowanie — backupy konfiguracji",               False),
        ]
    },

    # ──────────────────────────────────────────────────────────────────────────
    # 18. CLOUD — opcjonalne integracje cloud
    # ──────────────────────────────────────────────────────────────────────────
    "cloud": {
        "label": "CLOUD — Opcjonalne integracje (AWS/GCP/Azure)",
        "color": C.DIM,
        "packages": [
            Package("boto3",            "boto3",            "AWS SDK — S3 backup, SQS alerts",                     False),
            Package("google-cloud-storage","google.cloud.storage","GCS — backup modeli na Google Cloud",           False),
            Package("azure-storage-blob","azure.storage.blob","Azure Blob Storage",                                False),
        ]
    },

}


# ══════════════════════════════════════════════════════════════════════════════
#  INSTALLER
# ══════════════════════════════════════════════════════════════════════════════

class DependencyInstaller:

    def __init__(self, verbose: bool = False, dry_run: bool = False):
        self.verbose  = verbose
        self.dry_run  = dry_run
        self.results: Dict[str, str] = {}   # pkg_name → "ok"|"fail"|"skip"|"already"

    # ── Sprawdzanie ───────────────────────────────────────────────────────────

    def is_installed(self, pkg: Package) -> bool:
        """Sprawdza czy paczka jest dostępna do importu."""
        try:
            # Dla nazw z kropką (np. google.cloud.storage) użyj import_module
            if "." in pkg.import_name:
                importlib.import_module(pkg.import_name)
                return True
            spec = importlib.util.find_spec(pkg.import_name)
            return spec is not None
        except (ModuleNotFoundError, ValueError):
            return False

    def get_version(self, import_name: str) -> Optional[str]:
        try:
            mod = importlib.import_module(import_name)
            return getattr(mod, "__version__", None)
        except Exception:
            return None

    # ── Instalacja ────────────────────────────────────────────────────────────

    def pip_install(self, pip_name: str) -> Tuple[bool, str]:
        """Uruchamia pip install i zwraca (sukces, output)."""
        cmd = [sys.executable, "-m", "pip", "install",
               pip_name, "--upgrade", "--quiet",
               "--disable-pip-version-check"]
        if not self.verbose:
            cmd.append("--quiet")

        try:
            result = subprocess.run(
                cmd,
                capture_output=not self.verbose,
                text=True,
                timeout=300,
            )
            return result.returncode == 0, result.stderr or ""
        except subprocess.TimeoutExpired:
            return False, "TIMEOUT"
        except Exception as e:
            return False, str(e)

    def install_package(self, pkg: Package) -> str:
        """
        Instaluje jedną paczkę.
        Zwraca: 'already' | 'ok' | 'fail' | 'skip'
        """
        # Sprawdź czy już zainstalowane
        if self.is_installed(pkg):
            v = self.get_version(pkg.import_name)
            ver_str = f" ({v})" if v else ""
            skip(f"{pkg.pip_name}{ver_str} — już zainstalowane")
            return "already"

        if self.dry_run:
            warn(f"{pkg.pip_name} — brakuje (dry-run, nie instaluję)")
            return "missing"

        info(f"Instaluję: {c(C.BOLD, pkg.pip_name)} — {pkg.description}")

        # Próbuj główną nazwę
        success, err = self.pip_install(pkg.pip_name)

        # Fallback na alternatywy
        if not success and pkg.alternatives:
            for alt in pkg.alternatives:
                warn(f"  Próbuję alternatywę: {alt}")
                success, err = self.pip_install(alt)
                if success:
                    break

        if success:
            # Sprawdź czy import działa
            if self.is_installed(pkg):
                v = self.get_version(pkg.import_name)
                ver_str = f" ({v})" if v else ""
                ok(f"{pkg.pip_name}{ver_str}")
                return "ok"
            else:
                warn(f"{pkg.pip_name} — zainstalowany ale import nie działa (inne import_name?)")
                return "ok_no_import"
        else:
            if pkg.required:
                fail(f"{pkg.pip_name} — BŁĄD INSTALACJI: {err[:100]}")
                return "fail"
            else:
                warn(f"{pkg.pip_name} — opcjonalny, pominięto ({err[:60]})")
                return "skip"

    # ── Grupy ─────────────────────────────────────────────────────────────────

    def install_group(self, group_id: str, group: dict) -> Dict[str, int]:
        """Instaluje grupę paczek. Zwraca statystyki."""
        stats = {"ok": 0, "already": 0, "fail": 0, "skip": 0, "missing": 0}
        color = group["color"]
        label = group["label"]

        print(f"\n  {color}{'─' * 60}{C.RESET}")
        print(f"  {color}{C.BOLD}  {label}{C.RESET}")
        print(f"  {color}{'─' * 60}{C.RESET}")

        for pkg in group["packages"]:
            result = self.install_package(pkg)
            self.results[pkg.pip_name] = result
            stats[result] = stats.get(result, 0) + 1

        return stats

    # ── Główna funkcja ────────────────────────────────────────────────────────

    def run(
        self,
        groups:   Optional[List[str]] = None,
        required_only: bool = False,
        fast_mode: bool = False,
    ) -> bool:
        """Instaluje wszystkie zależności."""

        self._print_banner()
        self._check_python()

        # Filtruj grupy
        target_groups = groups or list(PACKAGE_GROUPS.keys())

        # Fast mode: pomiń ciężkie paczki
        skip_in_fast = {"ml_heavy", "cloud", "onchain"}
        if fast_mode:
            warn("Fast mode: pomijam torch, tensorflow, transformers, cloud, onchain")

        total_stats = {"ok": 0, "already": 0, "fail": 0, "skip": 0, "missing": 0}

        for group_id in target_groups:
            if group_id not in PACKAGE_GROUPS:
                warn(f"Nieznana grupa: {group_id}")
                continue

            group = PACKAGE_GROUPS[group_id]

            # W fast mode filtruj ciężkie paczki ML
            if fast_mode and group_id == "ml":
                heavy = {"torch", "tensorflow", "keras", "transformers",
                         "sentence-transformers", "ray[tune]"}
                group = dict(group)
                group["packages"] = [
                    p for p in group["packages"]
                    if p.pip_name not in heavy
                ]

            # Opcjonalne-only filter
            if required_only:
                group = dict(group)
                group["packages"] = [p for p in group["packages"] if p.required]

            stats = self.install_group(group_id, group)
            for k, v in stats.items():
                total_stats[k] = total_stats.get(k, 0) + v

        self._print_summary(total_stats)
        self._write_requirements()
        self._run_verify()

        return total_stats.get("fail", 0) == 0

    # ── Diagnostyka ───────────────────────────────────────────────────────────

    def _check_python(self):
        ver = sys.version_info
        if ver < (3, 9):
            fail(f"Python {ver.major}.{ver.minor} wykryty — wymagany Python 3.9+")
            sys.exit(1)
        ok(f"Python {ver.major}.{ver.minor}.{ver.micro} ✓")

        # Sprawdź pip
        try:
            result = subprocess.run(
                [sys.executable, "-m", "pip", "--version"],
                capture_output=True, text=True
            )
            ok(f"pip dostępny: {result.stdout.strip()[:60]}")
        except Exception:
            fail("pip niedostępny — zainstaluj pip")
            sys.exit(1)

        # Sprawdź platformę
        plat = platform.system()
        arch = platform.machine()
        info(f"Platforma: {plat} {arch}")

        if plat == "Windows":
            warn("Windows wykryty — niektóre paczki mogą wymagać Visual C++ Build Tools")
            warn("Pobierz z: https://visualstudio.microsoft.com/visual-cpp-build-tools/")
        elif plat == "Darwin" and "arm" in arch.lower():
            warn("Apple Silicon (M1/M2) — torch zainstaluje się z MPS support")

    def _print_banner(self):
        print(f"""
{c(C.CYAN + C.BOLD, '╔══════════════════════════════════════════════════════════════════╗')}
{c(C.CYAN + C.BOLD, '║')}  {c(C.GOLD + C.BOLD, 'NEXUS PRIME — DEPENDENCY INSTALLER v1.0')}                      {c(C.CYAN + C.BOLD, '║')}
{c(C.CYAN + C.BOLD, '║')}  {c(C.WHITE, 'Instaluje wszystkie zależności systemu handlowego')}           {c(C.CYAN + C.BOLD, '║')}
{c(C.CYAN + C.BOLD, '║')}  {c(C.DIM, f'Python {sys.version.split()[0]} · {platform.system()} · {platform.machine()}')}                             {c(C.CYAN + C.BOLD, '║')}
{c(C.CYAN + C.BOLD, '╚══════════════════════════════════════════════════════════════════╝')}
""")

    def _print_summary(self, stats: dict):
        total = sum(stats.values())
        print(f"""
{c(C.BOLD + C.WHITE, '═' * 70)}
{c(C.BOLD + C.WHITE, '  PODSUMOWANIE INSTALACJI')}
{c(C.BOLD + C.WHITE, '═' * 70)}
  {c(C.GREEN,  '✓ Zainstalowane:  ')}{c(C.BOLD, str(stats.get('ok', 0)))}
  {c(C.DIM,    '○ Już były:       ')}{c(C.DIM, str(stats.get('already', 0)))}
  {c(C.YELLOW, '⚠ Pominięte opt.: ')}{stats.get('skip', 0)}
  {c(C.RED,    '✗ Błędy:          ')}{c(C.BOLD + C.RED, str(stats.get('fail', 0)))}
  {c(C.DIM,    '  Razem:          ')}{total}
{c(C.BOLD + C.WHITE, '═' * 70)}
""")
        if stats.get("fail", 0) > 0:
            warn("Niektóre paczki nie zostały zainstalowane.")
            warn("Spróbuj ręcznie lub sprawdź logi powyżej.")
        else:
            ok("Wszystkie wymagane zależności zainstalowane pomyślnie!")

    def _write_requirements(self):
        """Zapisuje requirements.txt z zainstalowanymi paczkami."""
        req_path = "requirements_nexus.txt"
        lines = [
            "# NEXUS PRIME — Auto-generated requirements",
            f"# Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}",
            "# python install_deps.py  →  reinstalacja",
            "",
        ]

        for group_id, group in PACKAGE_GROUPS.items():
            lines.append(f"# ── {group['label']} ──")
            for pkg in group["packages"]:
                comment = "  # optional" if not pkg.required else ""
                lines.append(f"{pkg.pip_name}{comment}")
            lines.append("")

        with open(req_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        ok(f"Zapisano: {req_path}")

    def _run_verify(self):
        """Weryfikuje kluczowe importy po instalacji."""
        print(f"\n{c(C.BOLD + C.WHITE, '  WERYFIKACJA KLUCZOWYCH IMPORTÓW')}")
        print(f"  {'─' * 50}")

        critical = [
            ("numpy",         "numpy",           "Numerics"),
            ("ccxt",          "ccxt",            "Exchanges"),
            ("aiohttp",       "aiohttp",          "WebSocket"),
            ("pandas",        "pandas",           "DataFrames"),
            ("fastapi",       "fastapi",          "REST API"),
            ("anthropic",     "anthropic",        "Claude API"),
            ("telegram",      "telegram",         "Telegram Bot"),
            ("sklearn",       "sklearn",          "ML (scikit)"),
            ("stable_baselines3","stable_baselines3","RL engines"),
            ("empyrical",     "empyrical",        "Portfolio metrics"),
            ("loguru",        "loguru",           "Logging"),
            ("rich",          "rich",             "Terminal UI"),
            ("sqlalchemy",    "sqlalchemy",       "ORM/SQLite"),
            ("optuna",        "optuna",           "HPO"),
            ("pykalman",      "pykalman",         "Kalman Filter"),
        ]

        passed = failed = 0
        for import_name, display, desc in critical:
            try:
                mod = importlib.import_module(import_name)
                ver = getattr(mod, "__version__", "?")
                ok(f"{display:<28} {c(C.DIM, ver):<20} {c(C.DIM, desc)}")
                passed += 1
            except ImportError:
                fail(f"{display:<28} {'BRAK':<20} {desc}")
                failed += 1

        print(f"\n  Wynik: {c(C.GREEN, str(passed))} / {passed + failed} zaimportowanych\n")


# ══════════════════════════════════════════════════════════════════════════════
#  QUICK CHECK — tylko listuje braki bez instalacji
# ══════════════════════════════════════════════════════════════════════════════

def check_only():
    """Sprawdza co jest a czego brakuje — bez instalacji."""
    installer = DependencyInstaller(dry_run=True)
    installer._print_banner()
    installer._check_python()

    missing_required = []
    missing_optional = []

    for group_id, group in PACKAGE_GROUPS.items():
        for pkg in group["packages"]:
            if not installer.is_installed(pkg):
                if pkg.required:
                    missing_required.append(pkg)
                else:
                    missing_optional.append(pkg)

    head("BRAKUJĄCE WYMAGANE:")
    if missing_required:
        for pkg in missing_required:
            fail(f"{pkg.pip_name:<35} — {pkg.description}")
    else:
        ok("Wszystkie wymagane paczki zainstalowane!")

    head("BRAKUJĄCE OPCJONALNE:")
    if missing_optional:
        for pkg in missing_optional:
            warn(f"{pkg.pip_name:<35} — {pkg.description}")
    else:
        ok("Wszystkie opcjonalne paczki zainstalowane!")

    print(f"\n  Brakuje: {c(C.RED, str(len(missing_required)))} wymaganych, "
          f"{c(C.YELLOW, str(len(missing_optional)))} opcjonalnych\n")

    if missing_required:
        print(f"  Uruchom: {c(C.CYAN, 'python install_deps.py')} aby zainstalować\n")


# ══════════════════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(
        description="NEXUS PRIME — Dependency Installer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Grupy dostępne:
  core          Fundamenty (numpy, aiohttp, ccxt)
  exchange      Komunikacja z giełdami (websockets, httpx)
  data          Dane rynkowe (pandas, scipy, arch, ta)
  ml            Machine Learning (sklearn, xgboost, stable-baselines3)
  signal        Wskaźniki TA (finta, hurst, vectorbt, numba)
  api           Serwery (fastapi, uvicorn)
  telegram      Omega Bridge (python-telegram-bot)
  ai            LLM (anthropic, openai)
  database      Bazy danych (sqlalchemy, redis)
  monitoring    Logi (loguru, rich, prometheus)
  visualization Wykresy (plotly, matplotlib)
  scheduling    Harmonogramowanie (apscheduler, celery)
  risk          Ryzyko (PyPortfolioOpt, cvxpy)
  nlp           Sentiment (feedparser, vaderSentiment)
  onchain       Blockchain (web3)
  utils         Narzędzia (click, tabulate, tenacity)
  security      Bezpieczeństwo (cryptography, jose)
  cloud         Cloud (boto3, gcs) [opcjonalne]

Przykłady:
  python install_deps.py                        # wszystko
  python install_deps.py --check                # tylko sprawdź
  python install_deps.py --group core exchange  # wybrane grupy
  python install_deps.py --fast                 # bez torch/tf
  python install_deps.py --required             # tylko wymagane
  python install_deps.py --verbose              # pełny pip output
        """
    )
    parser.add_argument("--check",    action="store_true", help="Tylko sprawdź, nie instaluj")
    parser.add_argument("--group",    nargs="+",           help="Instaluj tylko te grupy")
    parser.add_argument("--fast",     action="store_true", help="Pomiń ciężkie ML paczki")
    parser.add_argument("--required", action="store_true", help="Tylko wymagane paczki")
    parser.add_argument("--verbose",  action="store_true", help="Pełny output pip")
    parser.add_argument("--dry-run",  action="store_true", help="Pokaż co by zainstalował")
    args = parser.parse_args()

    if args.check:
        check_only()
        return

    installer = DependencyInstaller(
        verbose=args.verbose,
        dry_run=args.dry_run,
    )

    success = installer.run(
        groups        = args.group,
        required_only = args.required,
        fast_mode     = args.fast,
    )

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
