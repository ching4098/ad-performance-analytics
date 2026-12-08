from __future__ import annotations

import contextlib
from datetime import date

import pytest
from hypothesis import given
from hypothesis import strategies as st

from adperf import engine

HEADER = "date,campaign_id,spend,impressions,clicks\n"
ROW = "2026-09-01,c1,10.5,1000,20\n"

XFAIL = pytest.mark.xfail(
    strict=True,
    reason="the reader raises KeyError on malformed files until phase 1 of the design",
)


def mutate(data: bytes, ending: bytes, cut: int | None, junk: bytes) -> bytes:
    text = data.replace(b"\n", ending)
    if cut is not None:
        text = text[: cut % (len(text) + 1)]
    return text + junk


@given(st.binary(max_size=2000))
def test_arbitrary_bytes_are_read_or_refused(tmp_path_factory: pytest.TempPathFactory, blob: bytes):
    path = tmp_path_factory.mktemp("blob") / "export.csv"
    path.write_bytes(blob)
    with contextlib.suppress(ValueError):
        engine.prepare_upload(path, platform="auto", known_at=date(2026, 12, 1), dimensions={})


@XFAIL
@given(
    st.sampled_from([b"\n", b"\r\n", b"\r"]),
    st.one_of(st.none(), st.integers(min_value=0, max_value=400)),
    st.binary(max_size=40),
    st.integers(min_value=0, max_value=6),
)
def test_mutated_export_is_read_or_refused(
    tmp_path_factory: pytest.TempPathFactory,
    ending: bytes,
    cut: int | None,
    junk: bytes,
    rows: int,
):
    base = (HEADER + ROW * rows).encode()
    path = tmp_path_factory.mktemp("mutated") / "export.csv"
    path.write_bytes(mutate(base, ending, cut, junk))
    with contextlib.suppress(ValueError):
        engine.prepare_upload(path, platform="auto", known_at=date(2026, 12, 1), dimensions={})
