# NEXUS PRIME / QUANTUM TRADER — System

## Overview
Autonomiczny system tradingowy kryptowalut z wieloma silnikami AI/ML.

**Status:** ✓ ATE v2.1 zintegrowany — działa bez API keys, pierwsze sygnały ~60-90s  
**Silnik:** ATE v2.1 — 8 równoległych pętli, 7-warstwowy engine sygnałów  
**Trading pairs:** 18 symboli (BTC, ETH, SOL…) + auto-discovery  
**Giełdy:** 8 publicznych (Binance, Bybit, OKX, Gate, MEXC, Bitget, Phemex, BitMEX)  
**Capital:** $10,000 wirtualnych (DRY RUN) — konfig w `Cfg.virtual_capital`

## Uruchamianie

### ✅ Natychmiastowy Start — Pełny System (Paper Mode)
Oba workflow powinny być **już uruchomione** w tle:

1. **Dashboard** — port 5000 (cyberpunk UI)
2. **Live Paper Trader** — ATE w DRY RUN na danych live

```bash
# Wstaw do Preview pane — pokazuje się od razu na porcie 5000
```

### Dashboard + Monitoring (Alternative)
```bash
python run.py                   # Port 5000 — cyberpunk dashboard
```

### Paper Trading (Alternative)
```bash
python autonomous_trading_engine.py     # DRY RUN — paper mode (live data, bez API keys)
```

### Autonomous Trading Engine (ATE) — Silnik Główny
Aby zmienić zachowanie z shella:
```bash
python ate.py                           # DRY RUN (test mode, bezpieczny)
python ate.py --live                    # LIVE TRADING (wymaga API keys w Secrets)
python ate.py --confidence 0.90         # Wyższy próg sygnałów
python ate.py --leverage 5              # Niższa dźwignia
python ate.py --symbols BTC ETH SOL     # Własna lista symboli
python ate.py --max-pos 8               # Max 8 pozycji jednocześnie
python ate.py --port 8765               # REST API na porcie 8765
```

## Struktura projektu

### Entry Points
```
/
├── run.py                           # Dashboard na porcie 5000
├── ate.py                           # Autonomous Trading Engine (główny silnik)
├── install_deps.py                  # Instalator zależności
```

### Core Trading Engines
```
├── autonomous_trading_engine.py      # ATE v1.0 — 8 równoległych pętli (2279 lin)
├── main.py                          # Quantum Trader v3 orchestrator
├── quantum_trader.py                # Orkiestrator multi-giełdowy
├── kraken_ultra.py                  # Kraken Ultra (1000 botów)
├── kraken_god.py                    # KrakenGOD bot
├── ai_trading_brain.py              # AI Trading Brain (GPT-5)
```

### Strategy & Analysis Engines
```
├── advanced_trading.py              # Zaawansowane strategie (multi-timeframe)
├── arbitrage_engine.py              # 500 botów arbitrażu (cross-pair, triangular)
├── nexus_swarm.py                   # Rój 1000 botów
├── nexus_prime_brain.py             # Brain centralny
├── nexus_data_engine.py             # Silnik danych rynkowych + cache
├── nexus_genesis_engine.py          # Silnik ewolucji strategii
├── nexus_swing_engine.py            # Silnik swing tradingu
├── neural_network.py                # LSTM + Transformer (ceny)
├── genetic_optimizer.py             # Optymalizator genetyczny
├── rl_engines_v2.py                 # 25 silników RL (PPO, A3C, DQN, SAC, TD3)
```

### Utilities & Support
```
├── self_healing_engine.py           # Auto-naprawa systemu
├── live_data_feeder.py              # WebSocket feed danych
├── omega_telegram_bridge.py         # Telegram bot (Kraken theme)
├── telegram_interface.py            # Interfejs Telegram
├── merged_gauntlet.py               # Training gauntlet
├── ultimate_training.py             # Trening modeli
├── stress_test_10y.py               # Test 10-letni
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

## Quick Commands

```bash
# 🚀 Autonomous Trading Engine (GŁÓWNY SILNIK)
python ate.py                   # DRY RUN (test mode)
python ate.py --live            # LIVE TRADING

# 📊 Dashboard + Monitoring
python run.py                   # Port 5000

# 🔧 Zaawansowane motory
python main.py                  # Quantum Trader v3
python kraken_ultra.py          # Kraken Ultra (1000 botów)
python kraken_god.py            # KrakenGOD
python ultimate_training.py     # Trening modeli

# 📦 Zarządzanie zależnościami
python install_deps.py          # Sprawdzenie/instalacja zależności
python install_deps.py --check  # Tylko sprawdzenie
python install_deps.py --fast   # Pomiń ciężkie ML paczki
```

## Architektura ATE (Autonomous Trading Engine)

ATE to główny autonomiczny silnik handlu z 8 równoległymi pętlami:

1. **LiveDataBus** — agreguje ticki z WSZYSTKICH giełd równocześnie
2. **TickProcessor** — buduje feature vector z każdego tiku (7 warstw)
3. **SignalEngine** — ensemble 7-warstwowy z confidence gate ≥0.87
4. **RiskGate** — portfolio guard, circuit breakers, korelacja
5. **TradeExecutor** — market orders, SL/TP, retry logic
6. **PositionMonitor** — trailing stop, forced exit, PnL tracking
7. **HealthGuard** — self-healing, reconnect, error recovery
8. **TelemetryServer** — live metrics, REST API status, konsola

**Wspierane giełdy:** Binance, Bybit, OKX, Kraken, Gate, MEXC, Bitget, Phemex  
**Domyślnie:** DRY RUN (test mode) — LIVE mode wymaga flagi `--live`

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
