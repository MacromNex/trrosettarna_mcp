"""Pytest configuration for the trRosettaRNA test suite.

``tests/test_integration.py`` imports the prediction scripts, which require
torch. That dependency only exists in the legacy environment
(``env_py3.8``), so when the suite is collected with the main environment
(``./env``, which has no torch) that module is skipped instead of reported
as a hard failure. Run it with the legacy interpreter to execute it:

    ./env_py3.8/bin/python -m pytest tests/test_integration.py -v
"""
import importlib.util

collect_ignore = []
if importlib.util.find_spec("torch") is None:
    collect_ignore.append("test_integration.py")


def pytest_collection_modifyitems(config, items):
    """Mark the legacy integration module as slow (it runs real inference)."""
    import pytest

    for item in items:
        if str(getattr(item, "fspath", item.nodeid)).endswith("test_integration.py"):
            item.add_marker(pytest.mark.slow)
