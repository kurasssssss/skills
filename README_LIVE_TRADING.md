# NEXUS PRIME — Live Paper Trading

## 🚀 Natychmiastowy Start

```bash
# Paper trader (symulacja na live danych) — BEZ kluczy API
python live_paper_trader.py

# Dashboard + Paper trader razem
python start_all.py

# Lub ręcznie w dwóch terminalach:
# Terminal 1:
python run.py                    # Dashboard port 5000

# Terminal 2:
python live_paper_trader.py      # Paper trading
```

## ✓ Co dzieje się od razu

1. **Publiczne dane ze wszystkich giełd:**
   - Binance Futures
   - Bybit
   - OKX
   - Gate.io
   - MEXC
   - Phemex
   - Bitget
   - BitMEX

2. **Auto-discovery par** — system automatycznie znajduje i rankuje pary wg:
   - Volume (płynność)
   - Volatility (potencjał zysku)
   - Spread (koszt wejścia)

3. **8 równoległych pętli handlu:**
   - Live data bus (ticki z wszystkich giełd)
   - Tick processor (feature engineering)
   - Signal engine (ensemble 7 wskaźników)
   - Risk gate (portfolio guard)
   - Trade executor (symulacja)
   - Position monitor (tracking)
   - Health guard (recovery)
   - Telemetry server (metrics)

4. **Paper mode (DRY RUN):**
   - Żadne prawdziwe transakcje
   - Symulacja na live danych
   - Pełny P&L tracking
   - Risk management

## 📊 Monitoring

Podczas handlu:
- Terminal: logi transakcji, sygnały, P&L
- Dashboard http://localhost:5000: live metryki, equity curve
- REST API port 8765: detalne stats

## 🎯 Parametry Handlu

```python
# W live_paper_trader.py — dostosuj:
cfg = ATEConfig(
    auto_discover_pairs=True,      # Nowe pary
    max_watched_symbols=50,        # Ile par monitorować
    confidence_threshold=0.80,     # Min confidence do wejścia
    leverage=5,                    # Dźwignia
    capital_max_pct=0.15,         # Max per trade
    max_positions=10,             # Max pozycji
)
```

## 🔄 Przejście na LIVE Trading

```bash
# Gdy będziesz pewny:
python ate.py --live --capital-min 0.05 --capital-max 0.15

# Pamiętaj:
# 1. Paper trading minimum 48-72 godziny
# 2. Upewnij się że kluczy API w Replit Secrets
# 3. Zacznij z małą dźwignią (2-3x)
# 4. Monitor equity curve codziennie
```

## 🚨 Bezpieczeństwo

- **Paper mode jest domyślny** — żadne ryzyka finansowe
- **Public data** — nie wymagają kluczy API
- **Circuit breakers** — system zatrzymuje się przy max drawdown
- **Daily loss limit** — maksymalna strata dziennie
- **Position limits** — maksymalna liczba pozycji otwartych

## 📝 Logi

```bash
# Logi handlu
tail -f logs/ate_*.log

# Logi dashboard
tail -f logs/system.log

# Stan trades
ls -la ate_state/trades/
```

## ✓ System Status

Domyślnie:
- ✓ Dashboard: http://localhost:5000
- ✓ Paper Trading: live_paper_trader.py (brak kluczy API)
- ✓ Auto-discovery: włączony
- ✓ 8 giełd publicznych: monitorowane
- ✓ Confidence gate: 0.80 (80% pewności przed wejściem)
EOF
cat README_LIVE_TRADING.md
