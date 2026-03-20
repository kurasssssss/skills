# NEXUS PRIME / QUANTUM TRADER — System

## Overview
Autonomiczny system tradingowy kryptowalut z wieloma silnikami AI/ML.

**Status:** ✓ Integracja zakończona — wszystkie moduły załadowują się poprawnie  
**Architektura:** 1000 botów (500 Trading + 500 Arbitraż) na wszystkich dostępnych parach  
**Trading pairs:** 20 symboli (BTC, ETH, SOL, BNB, etc.)  
**Capital:** $1000 (konfigurowalne przez `CAPITAL_USD` env var)

## Uruchamianie
- **Punkt startowy:** `run.py`
- **Dashboard:** http://localhost:5000 (cyberpunk UI)
- **Polecenie:** `python run.py`

## Struktura projektu

```
/
├── run.py                        # Punkt startowy — uruchamia dashboard
├── main.py                       # Quantum Trader v3 orchestrator (główny silnik)
├── quantum_trader.py             # Orkiestrator multi-giełdowy
├── kraken_ultra.py               # Kraken Ultra główny bot
├── kraken_god.py                 # KrakenGOD bot
├── ai_trading_brain.py           # AI Trading Brain (GPT-5)
├── advanced_trading.py           # Zaawansowane strategie tradingowe
├── arbitrage_engine.py           # 500 botów arbitrażu
├── nexus_swarm.py                # Rój 1000 botów
├── nexus_prime_brain.py          # Brain centralny
├── nexus_data_engine.py          # Silnik danych rynkowych
├── nexus_genesis_engine.py       # Silnik ewolucji
├── nexus_swing_engine.py         # Silnik swing tradingu
├── neural_network.py             # LSTM + Transformer
├── genetic_optimizer.py          # Optymalizator genetyczny
├── rl_engines_v2.py              # 25 silników RL (PPO, A3C, DQN, SAC, TD3)
├── self_healing_engine.py        # Auto-naprawa systemu
├── live_data_feeder.py           # WebSocket feed danych
├── omega_telegram_bridge.py      # Telegram bot (Kraken theme)
├── telegram_interface.py         # Interfejs Telegram
├── merged_gauntlet.py            # Training gauntlet
├── ultimate_training.py          # Trening modeli
├── stress_test_10y.py            # Test 10-letni
│
├── config/
│   └── settings.py               # Centralna konfiguracja (klucze z env vars)
│
├── exchange/
│   ├── connector.py              # ExchangeManager (CCXT multi-giełda)
│   └── intelligence/
│       ├── manager.py            # ExchangeIntelligenceManager
│       ├── dna_profiler.py       # ExchangeDNA (pamięć giełdy)
│       ├── pair_discovery.py     # Autodiscovery par
│       └── strategy_optimizer.py # Per-exchange optymalizacja
│
├── ml/
│   ├── pattern_engine.py         # SignalEngineFactory + OHLCV
│   └── advanced/
│       ├── regime_engine.py      # RegimeManager (HMM/GARCH)
│       ├── dynamic_ensemble.py   # DynamicEnsemble + FundingRateMonitor
│       └── ultra_mutator.py      # UltraMutationOrchestrator (CMA-ES)
│
├── risk/
│   ├── position_manager.py       # PositionManager (Kelly, trailing)
│   └── advanced/
│       └── ultra_risk.py         # UltraPositionSizer + CircuitBreaker
│
├── dashboard/
│   └── server.py                 # Dashboard webowy (FastAPI + WebSocket)
│
└── logs/                         # Logi systemu
```

## Konfiguracja (Environment Variables / Secrets)

Ustaw w Replit Secrets:
- `BINANCE_API_KEY` / `BINANCE_API_SECRET`
- `BYBIT_API_KEY` / `BYBIT_API_SECRET`
- `OKX_API_KEY` / `OKX_API_SECRET` / `OKX_PASSPHRASE`
- `KRAKEN_API_KEY` / `KRAKEN_API_SECRET`
- `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID`
- `CAPITAL_USD` — kapitał tradingowy (domyślnie 1000)
- `MAX_POSITIONS` — maks. jednoczesnych pozycji (domyślnie 5)

## Uruchamianie komponentów

```bash
# Dashboard (domyślnie startuje z run.py)
python run.py

# Główny trading engine
python main.py

# Kraken Ultra (1000 botów)
python kraken_ultra.py

# Trening modeli
python ultimate_training.py
```

## Zależności
Zainstalowane:
- **Core:** `numpy`, `asyncio`, `aiohttp`, `ccxt`, `pydantic`
- **Web:** `fastapi`, `uvicorn`, `websockets`
- **Data:** `pandas`, `scipy`, `statsmodels`, `pyarrow`
- **ML:** `scikit-learn`, `xgboost`, `lightgbm`, `torch`, `gymnasium`
- **Signals:** `pandas-ta`, `ta`, `hurst`, `finta`
- **Backtesting:** `backtesting`, `pykalman`
- **Telegram:** `python-telegram-bot`, `tenacity`
- **Utils:** `sqlalchemy`, `colorlog`, `tqdm`, `plotly`, `matplotlib`

**Pełna instalacja (opcjonalne):**
```bash
python install_deps.py              # wszystkie zależności
python install_deps.py --check      # sprawdź co brakuje
python install_deps.py --fast       # pomiń ciężkie ML paczki
```
