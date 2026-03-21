"""
QUANTUM TRADER — Dashboard Web (FastAPI + WebSocket)
====================================================
Uruchom: python dashboard/server.py
Otwórz:  http://localhost:8080
"""

import asyncio
import json
import time
import os
import sys
from pathlib import Path

# Minimal server using built-in http.server + websockets
# Falls back gracefully if FastAPI not available

try:
    from fastapi import FastAPI, WebSocket
    from fastapi.responses import HTMLResponse
    import uvicorn
    HAS_FASTAPI = True
except ImportError:
    HAS_FASTAPI = False

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="pl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>QUANTUM TRADER — Dashboard</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@300;400;600;700&family=Syne:wght@700;800&display=swap');
  
  :root {
    --bg: #040810;
    --surface: #070d1a;
    --surface2: #0d1629;
    --accent: #00d4ff;
    --green: #00ff88;
    --red: #ff3366;
    --gold: #ffd700;
    --muted: #4a5568;
    --text: #e2e8f0;
    --border: rgba(0,212,255,0.15);
  }

  * { margin:0; padding:0; box-sizing:border-box; }
  
  body {
    background: var(--bg);
    color: var(--text);
    font-family: 'JetBrains Mono', monospace;
    min-height: 100vh;
    overflow-x: hidden;
  }

  /* Animated background grid */
  body::before {
    content: '';
    position: fixed;
    inset: 0;
    background-image:
      linear-gradient(rgba(0,212,255,0.03) 1px, transparent 1px),
      linear-gradient(90deg, rgba(0,212,255,0.03) 1px, transparent 1px);
    background-size: 40px 40px;
    animation: gridMove 20s linear infinite;
    pointer-events: none;
    z-index: 0;
  }
  @keyframes gridMove {
    0% { background-position: 0 0; }
    100% { background-position: 40px 40px; }
  }

  .wrapper { position: relative; z-index: 1; max-width: 1600px; margin: 0 auto; padding: 20px; }

  /* Header */
  header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 16px 24px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    margin-bottom: 20px;
  }
  .logo {
    font-family: 'Syne', sans-serif;
    font-size: 1.5rem;
    font-weight: 800;
    background: linear-gradient(135deg, var(--accent), var(--green));
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    letter-spacing: -0.02em;
  }
  .status-badge {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 0.75rem;
    color: var(--green);
    text-transform: uppercase;
    letter-spacing: 0.1em;
  }
  .pulse {
    width: 8px; height: 8px;
    border-radius: 50%;
    background: var(--green);
    box-shadow: 0 0 10px var(--green);
    animation: pulse 1.5s ease-in-out infinite;
  }
  @keyframes pulse {
    0%,100% { opacity:1; transform:scale(1); }
    50% { opacity:0.5; transform:scale(0.7); }
  }

  /* KPI Cards */
  .kpi-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 14px;
    margin-bottom: 20px;
  }
  .kpi {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 16px 18px;
    position: relative;
    overflow: hidden;
    transition: border-color 0.3s;
  }
  .kpi:hover { border-color: var(--accent); }
  .kpi::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 2px;
    background: linear-gradient(90deg, var(--accent), var(--green));
  }
  .kpi-label {
    font-size: 0.65rem;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    color: var(--muted);
    margin-bottom: 8px;
  }
  .kpi-value {
    font-size: 1.6rem;
    font-weight: 700;
    line-height: 1;
  }
  .kpi-sub {
    font-size: 0.7rem;
    color: var(--muted);
    margin-top: 4px;
  }
  .positive { color: var(--green); }
  .negative { color: var(--red); }
  .neutral  { color: var(--accent); }
  .gold     { color: var(--gold); }

  /* Main Grid */
  .main-grid {
    display: grid;
    grid-template-columns: 1fr 380px;
    gap: 16px;
    margin-bottom: 20px;
  }

  .card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    overflow: hidden;
  }
  .card-header {
    padding: 12px 18px;
    border-bottom: 1px solid var(--border);
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 0.7rem;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: var(--accent);
  }
  .card-body { padding: 0; }

  /* Positions Table */
  .positions-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.75rem;
  }
  .positions-table th {
    padding: 8px 12px;
    text-align: left;
    color: var(--muted);
    font-size: 0.65rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    border-bottom: 1px solid var(--border);
    background: rgba(0,212,255,0.03);
  }
  .positions-table td {
    padding: 9px 12px;
    border-bottom: 1px solid rgba(255,255,255,0.03);
  }
  .positions-table tr:hover td { background: rgba(0,212,255,0.04); }
  .positions-table tr:last-child td { border-bottom: none; }

  .side-long  { color: var(--green); font-weight: 600; }
  .side-short { color: var(--red);   font-weight: 600; }
  
  .pnl-positive { color: var(--green); }
  .pnl-negative { color: var(--red); }

  /* Trade log */
  .trade-log {
    height: 320px;
    overflow-y: auto;
    padding: 0;
  }
  .trade-log::-webkit-scrollbar { width: 4px; }
  .trade-log::-webkit-scrollbar-track { background: transparent; }
  .trade-log::-webkit-scrollbar-thumb { background: var(--muted); border-radius: 2px; }

  .log-entry {
    padding: 8px 14px;
    border-bottom: 1px solid rgba(255,255,255,0.03);
    font-size: 0.72rem;
    display: flex;
    gap: 8px;
    align-items: flex-start;
    animation: slideIn 0.3s ease;
  }
  @keyframes slideIn {
    from { opacity:0; transform:translateX(-10px); }
    to   { opacity:1; transform:translateX(0); }
  }
  .log-time { color: var(--muted); flex-shrink: 0; font-size: 0.65rem; padding-top: 1px; }
  .log-icon { flex-shrink: 0; }
  .log-text  { flex: 1; line-height: 1.5; }

  /* Chart placeholder */
  .chart-area {
    position: relative;
    height: 200px;
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
  }
  canvas#pnlChart { position: absolute; inset: 0; }

  /* Bottom stats */
  .stats-row {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
    gap: 12px;
    margin-bottom: 20px;
  }
  .stat-mini {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 12px 14px;
    font-size: 0.72rem;
  }
  .stat-mini-label { color: var(--muted); font-size: 0.62rem; margin-bottom: 4px; text-transform: uppercase; letter-spacing: 0.08em; }

  /* Cyclic heatmap */
  .heatmap {
    display: grid;
    grid-template-columns: repeat(24, 1fr);
    gap: 2px;
    padding: 14px;
  }
  .heatmap-cell {
    height: 28px;
    border-radius: 3px;
    position: relative;
    cursor: default;
  }
  .heatmap-cell::after {
    content: attr(data-hour);
    position: absolute;
    bottom: -14px;
    left: 50%;
    transform: translateX(-50%);
    font-size: 9px;
    color: var(--muted);
  }

  /* Signals panel */
  .signal-item {
    padding: 8px 14px;
    border-bottom: 1px solid rgba(255,255,255,0.03);
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 0.72rem;
  }
  .confidence-bar {
    flex: 1;
    height: 4px;
    background: var(--surface2);
    border-radius: 2px;
    overflow: hidden;
  }
  .confidence-fill {
    height: 100%;
    border-radius: 2px;
    transition: width 0.4s ease;
  }

  /* Footer */
  footer {
    text-align: center;
    color: var(--muted);
    font-size: 0.65rem;
    padding: 16px;
    letter-spacing: 0.05em;
  }
  .warning-banner {
    background: rgba(255,51,102,0.08);
    border: 1px solid rgba(255,51,102,0.3);
    border-radius: 8px;
    padding: 10px 14px;
    font-size: 0.7rem;
    color: var(--red);
    margin-bottom: 16px;
    display: flex;
    align-items: center;
    gap: 8px;
  }

  @media (max-width: 1100px) {
    .main-grid { grid-template-columns: 1fr; }
  }
</style>
</head>
<body>
<div class="wrapper">
  
  <header>
    <div class="logo">⚡ QUANTUM TRADER</div>
    <div style="display:flex;gap:24px;align-items:center">
      <span id="clock" style="font-size:0.8rem;color:var(--muted)">--:--:--</span>
      <div class="status-badge">
        <div class="pulse"></div>
        <span id="sys-status">Łączenie...</span>
      </div>
    </div>
  </header>

  <div class="warning-banner">
    ⚠️ UWAGA: Handel kryptowalutami wiąże się z wysokim ryzykiem utraty kapitału.
    Używaj wyłącznie środków, których utratę możesz sobie pozwolić. Testuj najpierw na testnecie!
  </div>

  <!-- KPI Row -->
  <div class="kpi-grid">
    <div class="kpi">
      <div class="kpi-label">Pozycje Open</div>
      <div class="kpi-value neutral" id="kpi-positions">0</div>
      <div class="kpi-sub" id="kpi-positions-sub">/ 40 max</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">PnL Dzisiaj</div>
      <div class="kpi-value" id="kpi-pnl-day">+0.00%</div>
      <div class="kpi-sub" id="kpi-pnl-usd">$0.00</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Open PnL</div>
      <div class="kpi-value" id="kpi-open-pnl">+0.00%</div>
      <div class="kpi-sub">Niezrealizowany</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Win Rate (24h)</div>
      <div class="kpi-value gold" id="kpi-winrate">0%</div>
      <div class="kpi-sub" id="kpi-trades">0 transakcji</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Transakcje 24h</div>
      <div class="kpi-value" id="kpi-trade-count">0</div>
      <div class="kpi-sub" id="kpi-trade-breakdown">W:0 L:0</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Kelly Fraction</div>
      <div class="kpi-value neutral" id="kpi-kelly">0%</div>
      <div class="kpi-sub">Pozycjonowanie</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Opłaty (24h)</div>
      <div class="kpi-value" id="kpi-fees" style="color:var(--red)">$0.00</div>
      <div class="kpi-sub">Koszt transakcji</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Śr. Czas Pozycji</div>
      <div class="kpi-value neutral" id="kpi-avg-time">0min</div>
      <div class="kpi-sub">Avg duration</div>
    </div>
  </div>

  <!-- Main Grid -->
  <div class="main-grid">
    
    <!-- Positions -->
    <div class="card">
      <div class="card-header">
        <span>📊 Otwarte Pozycje</span>
        <span id="positions-updated" style="color:var(--muted);font-size:0.6rem">—</span>
      </div>
      <div class="card-body">
        <table class="positions-table">
          <thead>
            <tr>
              <th>Symbol</th>
              <th>Strona</th>
              <th>Entry</th>
              <th>Bieżąca</th>
              <th>PnL%</th>
              <th>TP</th>
              <th>SL</th>
              <th>Czas</th>
              <th>Giełda</th>
            </tr>
          </thead>
          <tbody id="positions-tbody">
            <tr><td colspan="9" style="text-align:center;padding:20px;color:var(--muted);font-size:0.75rem">
              Brak otwartych pozycji
            </td></tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Trade Log -->
    <div class="card">
      <div class="card-header">
        <span>📋 Log Transakcji</span>
        <span id="log-count" style="color:var(--muted);font-size:0.6rem">0 wpisów</span>
      </div>
      <div class="trade-log" id="trade-log">
        <div class="log-entry">
          <span class="log-time">--:--</span>
          <span class="log-icon">🔄</span>
          <span class="log-text">Czekam na połączenie z backendem...</span>
        </div>
      </div>
    </div>

  </div>

  <!-- Stats Row -->
  <div class="stats-row">
    <div class="stat-mini">
      <div class="stat-mini-label">Najlepsza transakcja</div>
      <div id="stat-best" class="positive">+0.000%</div>
    </div>
    <div class="stat-mini">
      <div class="stat-mini-label">Najgorsza transakcja</div>
      <div id="stat-worst" class="negative">-0.000%</div>
    </div>
    <div class="stat-mini">
      <div class="stat-mini-label">Win Rate (rolling)</div>
      <div id="stat-rolling-wr" class="gold">0.0%</div>
    </div>
    <div class="stat-mini">
      <div class="stat-mini-label">Handel dozwolony</div>
      <div id="stat-trading-ok" class="positive">✅ TAK</div>
    </div>
    <div class="stat-mini">
      <div class="stat-mini-label">Sygnały (sesja)</div>
      <div id="stat-signals" class="neutral">0 gen / 0 exe</div>
    </div>
    <div class="stat-mini">
      <div class="stat-mini-label">Dzienna strata max</div>
      <div id="stat-daily-limit" style="color:var(--red)">-3.0%</div>
    </div>
  </div>

  <!-- PnL Chart -->
  <div class="card" style="margin-bottom:16px">
    <div class="card-header"><span>📈 Krzywa PnL (Sesja)</span></div>
    <div class="chart-area">
      <canvas id="pnlChart"></canvas>
      <div id="chart-empty" style="color:var(--muted);font-size:0.75rem">Brak danych — start sesji</div>
    </div>
  </div>

</div>

<footer>
  QUANTUM TRADER v2.0 | Multimodalny System Scalping AI | 
  ⚠️ Używaj odpowiedzialnie | Testuj na testnecie
</footer>

<script>
  // ── CLOCK ──────────────────────────────────────────────────────────────────
  function updateClock() {
    const now = new Date();
    document.getElementById('clock').textContent = 
      now.toTimeString().slice(0,8) + ' UTC' + (now.getTimezoneOffset() < 0 ? '+' : '-') + 
      Math.abs(now.getTimezoneOffset()/60);
  }
  setInterval(updateClock, 1000);
  updateClock();

  // ── PNL CHART ──────────────────────────────────────────────────────────────
  const canvas = document.getElementById('pnlChart');
  const ctx    = canvas.getContext('2d');
  let pnlData  = [0];
  
  function resizeCanvas() {
    canvas.width  = canvas.parentElement.clientWidth;
    canvas.height = canvas.parentElement.clientHeight;
    drawChart();
  }
  window.addEventListener('resize', resizeCanvas);
  
  function drawChart() {
    const w = canvas.width, h = canvas.height;
    ctx.clearRect(0, 0, w, h);
    if (pnlData.length < 2) return;
    
    document.getElementById('chart-empty').style.display = 'none';
    
    const min = Math.min(...pnlData);
    const max = Math.max(...pnlData);
    const range = Math.max(max - min, 0.001);
    const pad = 20;
    
    const toX = i => pad + (i / (pnlData.length - 1)) * (w - 2*pad);
    const toY = v => h - pad - ((v - min) / range) * (h - 2*pad);
    
    // Zero line
    const zeroY = toY(0);
    ctx.strokeStyle = 'rgba(255,255,255,0.08)';
    ctx.lineWidth = 1;
    ctx.setLineDash([4,4]);
    ctx.beginPath();
    ctx.moveTo(pad, zeroY);
    ctx.lineTo(w-pad, zeroY);
    ctx.stroke();
    ctx.setLineDash([]);
    
    // Gradient fill
    const gradient = ctx.createLinearGradient(0, 0, 0, h);
    const lastVal = pnlData[pnlData.length-1];
    const color = lastVal >= 0 ? '0,255,136' : '255,51,102';
    gradient.addColorStop(0, `rgba(${color},0.25)`);
    gradient.addColorStop(1, `rgba(${color},0.0)`);
    
    ctx.beginPath();
    ctx.moveTo(toX(0), toY(pnlData[0]));
    for (let i = 1; i < pnlData.length; i++) {
      ctx.lineTo(toX(i), toY(pnlData[i]));
    }
    const lastX = toX(pnlData.length-1);
    ctx.lineTo(lastX, h-pad);
    ctx.lineTo(pad, h-pad);
    ctx.closePath();
    ctx.fillStyle = gradient;
    ctx.fill();
    
    // Line
    ctx.strokeStyle = lastVal >= 0 ? '#00ff88' : '#ff3366';
    ctx.lineWidth = 2;
    ctx.shadowColor = lastVal >= 0 ? '#00ff88' : '#ff3366';
    ctx.shadowBlur = 8;
    ctx.beginPath();
    ctx.moveTo(toX(0), toY(pnlData[0]));
    for (let i = 1; i < pnlData.length; i++) {
      ctx.lineTo(toX(i), toY(pnlData[i]));
    }
    ctx.stroke();
    ctx.shadowBlur = 0;
    
    // Last value dot
    ctx.fillStyle = lastVal >= 0 ? '#00ff88' : '#ff3366';
    ctx.shadowColor = ctx.fillStyle;
    ctx.shadowBlur = 12;
    ctx.beginPath();
    ctx.arc(lastX, toY(lastVal), 4, 0, Math.PI*2);
    ctx.fill();
    ctx.shadowBlur = 0;
  }
  
  setTimeout(resizeCanvas, 100);

  // ── HELPERS ────────────────────────────────────────────────────────────────
  function setEl(id, text, cls) {
    const el = document.getElementById(id);
    if (!el) return;
    el.textContent = text;
    if (cls) {
      el.className = '';
      el.classList.add(cls);
    }
  }
  
  function formatPct(v) {
    const sign = v > 0 ? '+' : '';
    return `${sign}${v.toFixed(3)}%`;
  }
  
  function pctClass(v) {
    return v > 0 ? 'positive' : v < 0 ? 'negative' : 'neutral';
  }

  function timeAgo(seconds) {
    if (seconds < 60) return `${Math.round(seconds)}s`;
    if (seconds < 3600) return `${Math.round(seconds/60)}min`;
    return `${(seconds/3600).toFixed(1)}h`;
  }

  // ── LOG MANAGER ────────────────────────────────────────────────────────────
  const logEntries = [];
  
  function addLog(icon, text, time) {
    const log = document.getElementById('trade-log');
    const div  = document.createElement('div');
    div.className = 'log-entry';
    div.innerHTML = `
      <span class="log-time">${time || new Date().toTimeString().slice(0,8)}</span>
      <span class="log-icon">${icon}</span>
      <span class="log-text">${text}</span>
    `;
    log.insertBefore(div, log.firstChild);
    while (log.children.length > 100) log.removeChild(log.lastChild);
    setEl('log-count', `${log.children.length} wpisów`);
  }

  // ── UPDATE FROM STATS JSON ─────────────────────────────────────────────────
  async function fetchStats() {
    try {
      const r = await fetch('/stats');
      if (!r.ok) return;
      const data = await r.json();
      updateDashboard(data);
    } catch(e) {
      // Backend not available — demo mode
      updateDemoMode();
    }
  }
  
  let demoTick = 0;
  let demoPnl  = 0;
  
  function updateDemoMode() {
    demoTick++;
    document.getElementById('sys-status').textContent = 'DEMO MODE';
    
    // Simulate some activity
    if (demoTick % 5 === 0) {
      const symbols = ['BTC/USDT','ETH/USDT','SOL/USDT','BNB/USDT'];
      const sym = symbols[Math.floor(Math.random()*symbols.length)];
      const dir = Math.random() > 0.5 ? 'LONG' : 'SHORT';
      const conf = (Math.random()*0.3+0.65).toFixed(2);
      addLog('🎯', `[DEMO] Sygnał: ${sym} [${dir}] | Pewność: ${conf}`);
    }
    if (demoTick % 12 === 0) {
      const win = Math.random() > 0.38;
      const pct = win ? +(Math.random()*0.7+0.8).toFixed(3) : -(Math.random()*0.35+0.1).toFixed(3);
      demoPnl += pct;
      pnlData.push(demoPnl);
      if (pnlData.length > 200) pnlData.shift();
      addLog(win ? '💰' : '💸', `[DEMO] ${win?'TP':'SL'}: ${pct>0?'+':''}${pct}%`);
      drawChart();
      
      setEl('kpi-pnl-day', formatPct(demoPnl), pctClass(demoPnl));
    }
    setEl('kpi-positions', Math.floor(Math.random()*8+2), 'neutral');
    setEl('kpi-winrate', `${Math.floor(Math.random()*15+58)}%`, 'gold');
  }
  
  function updateDashboard(data) {
    const daily = data.daily || {};
    
    document.getElementById('sys-status').textContent = data.trading_allowed ? 'AKTYWNY' : 'ZATRZYMANY';
    
    // KPIs
    const pnlDay = daily.pnl_pct || 0;
    setEl('kpi-positions', data.open_positions || 0, 'neutral');
    setEl('kpi-pnl-day', formatPct(pnlDay), pctClass(pnlDay));
    setEl('kpi-pnl-usd', `$${(daily.pnl_usd||0).toFixed(2)}`);
    
    const openPnl = data.open_pnl_pct || 0;
    setEl('kpi-open-pnl', formatPct(openPnl), pctClass(openPnl));
    setEl('kpi-winrate', `${(daily.win_rate||0).toFixed(1)}%`, 'gold');
    setEl('kpi-trades', `${daily.trades||0} transakcji`);
    setEl('kpi-trade-count', daily.trades || 0);
    setEl('kpi-trade-breakdown', `W:${daily.wins||0} L:${daily.losses||0}`);
    setEl('kpi-kelly', `${(data.kelly_fraction||0).toFixed(1)}%`, 'neutral');
    setEl('kpi-fees', `$${(daily.fees||0).toFixed(4)}`);
    setEl('kpi-avg-time', `${(daily.avg_duration_min||0).toFixed(0)}min`, 'neutral');
    
    // Stats row
    setEl('stat-best', formatPct(daily.best_trade||0), 'positive');
    setEl('stat-worst', formatPct(daily.worst_trade||0), 'negative');
    setEl('stat-rolling-wr', `${(data.win_rate_rolling||0).toFixed(1)}%`, 'gold');
    setEl('stat-trading-ok', data.trading_allowed ? '✅ TAK' : '❌ NIE', 
          data.trading_allowed ? 'positive' : 'negative');
    setEl('stat-signals', `${data.signals_generated||0} gen / ${data.signals_executed||0} exe`);
    
    // PnL chart update
    if (pnlDay !== 0 || pnlData.length > 1) {
      pnlData.push(pnlDay);
      if (pnlData.length > 300) pnlData.shift();
      drawChart();
    }
    
    setEl('positions-updated', `Odświeżono: ${new Date().toTimeString().slice(0,8)}`);
  }

  // ── WEBSOCKET (optional) ───────────────────────────────────────────────────
  function connectWS() {
    try {
      const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:';
      const ws = new WebSocket(`${protocol}//${location.host}/ws`);
      ws.onmessage = e => {
        try {
          const msg = JSON.parse(e.data);
          if (msg.type === 'stats') updateDashboard(msg.data);
          if (msg.type === 'trade') addLog(msg.icon, msg.text);
          if (msg.type === 'signal') addLog('🎯', msg.text);
        } catch(_) {}
      };
      ws.onclose = () => setTimeout(connectWS, 3000);
      ws.onerror = () => {};
    } catch(_) {}
  }

  // ── INIT ──────────────────────────────────────────────────────────────────
  fetchStats();
  setInterval(fetchStats, 5000);
  connectWS();
  
  addLog('🚀', 'QUANTUM TRADER Dashboard załadowany');
  addLog('🔗', 'Łączenie z backendem...');
</script>
</body>
</html>"""


def _empty_stats():
    return {
        "open_positions": 0, "open_pnl_pct": 0,
        "daily": {"trades": 0, "wins": 0, "losses": 0, "win_rate": 0,
                  "pnl_usd": 0, "pnl_pct": 0, "fees": 0,
                  "avg_duration_min": 0, "best_trade": 0, "worst_trade": 0},
        "win_rate_rolling": 0, "kelly_fraction": 0,
        "daily_pnl_pct": 0, "trading_allowed": True,
        "signals_generated": 0, "signals_executed": 0,
    }


def _ate_stats_from_db():
    """Pobiera statystyki z bazy SQLite ATE v2.1 (ate_state/ate.db)."""
    import sqlite3, os, time as _time

    db_paths = ["ate_state/ate.db", "../ate_state/ate.db"]
    db_path  = next((p for p in db_paths if os.path.exists(p)), None)

    if not db_path:
        # Fallback — stary performance.json
        import json
        for jp in ["logs/performance.json", "../logs/performance.json"]:
            if os.path.exists(jp):
                with open(jp) as f:
                    return json.load(f)
        return _empty_stats()

    con = sqlite3.connect(db_path, check_same_thread=False, timeout=3)
    con.row_factory = sqlite3.Row
    try:
        day_start = int((_time.time() - 86400) * 1000)

        # Pozycje
        rows = con.execute(
            "SELECT * FROM positions WHERE state != 'closed'"
        ).fetchall()
        open_pos   = len(rows)
        open_upnl  = sum(r["upnl"] for r in rows)
        cap_virtual = 10000.0

        # Zamknięte pozycje z dzisiaj
        closed = con.execute(
            "SELECT * FROM positions WHERE state='closed' AND cts >= ?",
            (day_start,)
        ).fetchall()
        wins   = [r for r in closed if r["rpnl"] > 0]
        losses = [r for r in closed if r["rpnl"] <= 0]
        day_pnl    = sum(r["rpnl"] for r in closed)
        best_trade = max((r["rpnl"] for r in closed), default=0)
        worst_trade= min((r["rpnl"] for r in closed), default=0)

        # Czas pozycji (min)
        durations = []
        for r in closed:
            if r["cts"] and r["ots"]:
                durations.append((r["cts"] - r["ots"]) / 60000)
        avg_dur = sum(durations) / len(durations) if durations else 0

        # Win rate (rolling — wszystkie czasy)
        all_closed = con.execute(
            "SELECT rpnl FROM positions WHERE state='closed'"
        ).fetchall()
        all_wins = sum(1 for r in all_closed if r["rpnl"] > 0)
        wr_rolling = (all_wins / len(all_closed) * 100) if all_closed else 0

        # Sygnały (z 24h)
        sig_gen = con.execute(
            "SELECT COUNT(*) FROM signals WHERE ts >= ? AND action='SIGNAL'",
            (day_start,)
        ).fetchone()[0]
        sig_exe = con.execute(
            "SELECT COUNT(*) FROM signals WHERE ts >= ? AND action='EXECUTED'",
            (day_start,)
        ).fetchone()[0]

        # Łączny PnL
        total_pnl_row = con.execute(
            "SELECT SUM(rpnl) FROM positions WHERE state='closed'"
        ).fetchone()
        total_pnl = float(total_pnl_row[0] or 0)

        # Najnowszy rekord metryk
        met = con.execute(
            "SELECT * FROM metrics ORDER BY ts DESC LIMIT 1"
        ).fetchone()

        day_pnl_pct = (day_pnl / cap_virtual * 100) if cap_virtual else 0

        return {
            "open_positions":   open_pos,
            "open_pnl_pct":     open_upnl / cap_virtual * 100 if cap_virtual else 0,
            "total_pnl_usd":    total_pnl,
            "trading_allowed":  True,
            "daily_pnl_pct":    day_pnl_pct,
            "win_rate_rolling": wr_rolling,
            "kelly_fraction":   min(wr_rolling / 100, 0.25),
            "signals_generated": sig_gen,
            "signals_executed":  sig_exe,
            "ate_version":      "v2.1",
            "exchanges_online": met["n_ex"] if met else 0,
            "symbols_watched":  met["n_sym"] if met else 0,
            "daily": {
                "trades":          len(closed),
                "wins":            len(wins),
                "losses":          len(losses),
                "win_rate":        len(wins) / len(closed) * 100 if closed else 0,
                "pnl_usd":         day_pnl,
                "pnl_pct":         day_pnl_pct,
                "fees":            0,
                "avg_duration_min": round(avg_dur, 1),
                "best_trade":      best_trade,
                "worst_trade":     worst_trade,
            },
        }
    finally:
        con.close()


def create_dashboard_server():
    """Tworzy prosty serwer HTTP z dashboardem."""
    import http.server
    import json
    import os
    
    class DashboardHandler(http.server.BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass  # Suppress access logs
        
        def do_GET(self):
            if self.path == '/':
                self.send_response(200)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.end_headers()
                self.wfile.write(DASHBOARD_HTML.encode('utf-8'))
            
            elif self.path == '/stats':
                stats = {}
                try:
                    stats = _ate_stats_from_db()
                except Exception:
                    stats = _empty_stats()
                
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps(stats).encode())
            
            else:
                self.send_response(404)
                self.end_headers()
    
    return DashboardHandler


if __name__ == "__main__":
    import http.server
    port = int(os.getenv("PORT", "5000"))
    handler = create_dashboard_server()
    server  = http.server.HTTPServer(('0.0.0.0', port), handler)
    print(f"🌐 Dashboard uruchomiony: http://localhost:{port}")
    print("   Ctrl+C aby zatrzymać")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n✅ Dashboard zatrzymany")
