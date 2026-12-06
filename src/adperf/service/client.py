from __future__ import annotations

import http.client
import time
from dataclasses import dataclass
from typing import Literal

from pydantic import ValidationError

from adperf.config import Settings
from adperf.contract.types import Envelope, HelloPayload

from . import state

CONNECT_WAIT = 10.0

Verdict = Literal["up", "busy", "stale", "foreign"]


@dataclass(frozen=True)
class Probe:
    verdict: Verdict
    hello: Envelope[HelloPayload] | None = None


def probe(info: state.ServiceInfo, timeout: float = 2.0) -> Probe:
    if not state.pid_alive(info.pid):
        return Probe("stale")
    conn = http.client.HTTPConnection("127.0.0.1", info.port, timeout=CONNECT_WAIT)
    try:
        conn.connect()
        conn.sock.settimeout(timeout)
        conn.request("GET", "/hello", headers={"Authorization": f"Bearer {info.token}"})
        response = conn.getresponse()
        body = response.read()
    except ConnectionRefusedError:
        return Probe("stale")
    except OSError:
        return Probe("busy")
    except http.client.HTTPException:
        return Probe("foreign")
    finally:
        conn.close()
    if response.status != 200:
        return Probe("foreign")
    try:
        return Probe("up", Envelope[HelloPayload].model_validate_json(body, extra="ignore"))
    except ValidationError:
        return Probe("foreign")


def stop(settings: Settings, info: state.ServiceInfo, wait: float = 30.0) -> bool:
    conn = http.client.HTTPConnection("127.0.0.1", info.port, timeout=5.0)
    headers = {"Authorization": f"Bearer {info.token}", "Content-Type": "application/json"}
    try:
        conn.request("POST", "/shutdown", body=b"{}", headers=headers)
        response = conn.getresponse()
        response.read()
    except (OSError, http.client.HTTPException):
        return False
    finally:
        conn.close()
    if response.status != 202:
        return False
    deadline = time.monotonic() + wait
    while time.monotonic() < deadline:
        if state.read_info(settings) is None:
            return True
        time.sleep(0.1)
    return False
