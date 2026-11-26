from __future__ import annotations

import pytest


def test_package_type_checks():
    api = pytest.importorskip("mypy.api", reason="mypy is in the dev extra")
    files_and_options_from_pyproject: list[str] = []
    out, err, status = api.run(files_and_options_from_pyproject)
    assert status == 0, out + err
