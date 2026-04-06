
import pytest
from nexus_swing_engine import RiskManager, CONFIG

def test_check_daily_risk_zero_capital():
    cfg = CONFIG.copy()
    cfg["max_daily_loss_pct"] = 0.04
    risk_mgr = RiskManager(cfg)

    # Capital is zero, it should return False
    assert risk_mgr.check_daily_risk(0.0) is False

def test_check_daily_risk_negative_capital():
    cfg = CONFIG.copy()
    cfg["max_daily_loss_pct"] = 0.04
    risk_mgr = RiskManager(cfg)

    # Capital is negative, it should return False
    assert risk_mgr.check_daily_risk(-100.0) is False

def test_check_daily_risk_positive_capital():
    cfg = CONFIG.copy()
    cfg["max_daily_loss_pct"] = 0.04
    risk_mgr = RiskManager(cfg)

    # Normal case
    assert risk_mgr.check_daily_risk(1000.0) is True

def test_check_daily_risk_loss_exceeded():
    cfg = CONFIG.copy()
    cfg["max_daily_loss_pct"] = 0.04
    risk_mgr = RiskManager(cfg)

    # 4% of 1000 is 40.
    # Set daily_pnl_usd to -50
    risk_mgr.daily_pnl_usd = -50.0
    assert risk_mgr.check_daily_risk(1000.0) is False

def test_check_daily_risk_drawdown_exceeded():
    cfg = CONFIG.copy()
    cfg["max_drawdown_pct"] = 0.10
    risk_mgr = RiskManager(cfg)

    # First call sets peak_capital to 1000
    risk_mgr.check_daily_risk(1000.0)

    # Drop to 800 (20% DD)
    assert risk_mgr.check_daily_risk(800.0) is False
