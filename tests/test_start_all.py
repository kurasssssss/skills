import sys
import unittest.mock
import pytest

from start_all import check_env

def test_check_env_ccxt_import_error(capsys):
    """
    Test that check_env handles ccxt ImportError properly,
    returns False and prints the expected error message.
    """
    # Mock sys.modules to simulate ccxt not being installed
    # Using patch.dict properly preserves and restores the original module state
    with unittest.mock.patch.dict('sys.modules', {'ccxt': None}):
        result = check_env()

        # Should return False when ccxt import fails
        assert result is False

        # Should print the error message
        captured = capsys.readouterr()
        assert "ccxt nie zainstalowane" in captured.out

def test_check_env_numpy_import_error(capsys):
    """
    Test that check_env handles numpy ImportError properly,
    and prints the expected error message.
    """
    # Temporarily mock ccxt to pass the first check
    ccxt_mock = unittest.mock.MagicMock()
    ccxt_mock.__version__ = "1.0.0"

    # Mock sys.modules to simulate numpy not being installed
    with unittest.mock.patch.dict('sys.modules', {'ccxt': ccxt_mock, 'numpy': None}):
        # In start_all.py, failing numpy import doesn't return False, just prints.
        # But we still want to hit the exception block.
        check_env()

        captured = capsys.readouterr()
        assert "numpy nie zainstalowane" in captured.out
