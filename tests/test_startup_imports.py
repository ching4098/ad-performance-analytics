from __future__ import annotations

import subprocess
import sys

import pytest

MODULES = ["adperf.commands", "adperf.ledger", "adperf.service.app", "adperf.service.server"]


@pytest.mark.parametrize("module", MODULES)
def test_starting_the_service_or_a_script_command_does_not_load_pandas(module):
    code = f"import sys, {module}; sys.exit(int('pandas' in sys.modules))"
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
