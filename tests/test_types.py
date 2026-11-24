"""The package's modules share typed contracts. A change to one (a return type, a required
field) must not break another unnoticed, so the type check runs with the tests."""

from __future__ import annotations

import pytest


def test_package_type_checks():
    api = pytest.importorskip("mypy.api", reason="mypy is in the dev extra")
    out, err, status = api.run([])  # files and options come from [tool.mypy] in pyproject
    assert status == 0, out + err
