from __future__ import annotations

import http.client
import time

from adperf.config import Settings
from adperf.contract.types import Envelope, HelloPayload

from . import state


def _call(
    info: state.ServiceInfo, method: str, path: str, timeout: float
) -> http.client.HTTPResponse | None:
    conn = http.client.HTTPConnection("127.0.0.1", info.port, timeout=timeout)
    try:
        conn.request(method, path, headers={"Authorization": f"Bearer {info.token}"})
        return conn.getresponse()
    except OSError:
        conn.close()
        return None


def hello(info: state.ServiceInfo, timeout: float = 2.0) -> Envelope[HelloPayload] | None:
    response = _call(info, "GET", "/hello", timeout)
    if response is None or response.status != 200:
        return None
    return Envelope[HelloPayload].model_validate_json(response.read())


def stop(settings: Settings, info: state.ServiceInfo, wait: float = 30.0) -> bool:
    conn = http.client.HTTPConnection("127.0.0.1", info.port, timeout=5.0)
    headers = {"Authorization": f"Bearer {info.token}", "Content-Type": "application/json"}
    try:
        conn.request("POST", "/shutdown", body=b"{}", headers=headers)
        conn.getresponse().read()
    except OSError:
        return False
    finally:
        conn.close()
    deadline = time.monotonic() + wait
    while time.monotonic() < deadline:
        if state.read_info(settings) is None:
            return True
        time.sleep(0.1)
    return False
