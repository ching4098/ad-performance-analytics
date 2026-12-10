from __future__ import annotations

import contextlib
import json
import os
import re
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Literal

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
PYTHON = sys.executable
ENGINE = Path(PYTHON).with_name("adperf-engine.exe" if os.name == "nt" else "adperf-engine")
HTTP_DEADLINE = 25.0
COMMAND_DEADLINE = 150.0
SERVE_DEADLINE = 90.0

Verdict = Literal["refused", "handled", "crash", "hang", "silent"]
Expect = Literal["refuse", "handle", "either"]


@dataclass(frozen=True)
class Seen:
    verdict: Verdict
    detail: str
    code: str = ""


@dataclass(frozen=True)
class Case:
    id: str
    entry: str
    surface: str
    family: str
    input: str
    expect: Expect
    run: Callable[..., Seen]
    group: str | None = None
    client: Expect | None = None
    deadline: float = HTTP_DEADLINE
    platforms: tuple[str, ...] = ()


ANSI = re.compile(r"\[[0-9;?]*[ -/]*[@-~]")


def plain(text: str) -> str:
    return ANSI.sub("", text)


def clean_env(**overrides: str) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("ADPERF_")}
    env["PYTHONPATH"] = str(SRC)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["NO_COLOR"] = "1"
    env.pop("FORCE_COLOR", None)
    env["TERM"] = "dumb"
    env["ADPERF_CONTACT"] = "sweep@example.invalid"
    env.update(overrides)
    return env


def seed_text(days: int = 70) -> str:
    start = date.today() - timedelta(days=days)
    rows = ["date,campaign_id,campaign_name,device,impressions,clicks,spend,currency,conversions"]
    for i in range(days):
        for n, c in enumerate(("c1", "c2", "c3")):
            for d, (lift, name) in enumerate(((1.0, "mobile"), (1.6, "desktop"))):
                imp = 20000 + 370 * ((i * 7 + n * 13 + d * 5) % 11)
                clk = int((300 + (i * 5 + n * 3 + d) % 17) * lift)
                rows.append(
                    f"{(start + timedelta(i)).isoformat()},{c},Camp {c},{name},{imp},{clk},"
                    f"{clk * 0.5:.2f},USD,{1 + (i + n + d) % 5}"
                )
    return "\n".join(rows) + "\n"


@dataclass
class Reply:
    state: Literal["ok", "hang", "dropped"]
    status: int = 0
    headers: dict[str, str] = field(default_factory=dict)
    body: bytes = b""
    elapsed: float = 0.0

    def json(self) -> dict[str, Any] | None:
        try:
            value = json.loads(self.body)
        except ValueError:
            return None
        return value if isinstance(value, dict) else None


def _parse(blob: bytes) -> tuple[int, dict[str, str], bytes]:
    head, _, rest = blob.partition(b"\r\n\r\n")
    lines = head.decode("latin-1").split("\r\n")
    status = int(lines[0].split()[1])
    headers = {}
    for line in lines[1:]:
        key, _, value = line.partition(":")
        headers[key.strip().lower()] = value.strip()
    return status, headers, rest


def exchange(
    port: int,
    payload: bytes,
    deadline: float,
    stream: Iterable[bytes] = (),
) -> Reply:
    started = time.monotonic()
    sock = socket.socket()
    sock.settimeout(deadline)
    try:
        sock.connect(("127.0.0.1", port))
        sock.sendall(payload)
        try:
            for chunk in stream:
                sock.sendall(chunk)
        except OSError:
            pass
        blob = b""
        while b"\r\n\r\n" not in blob:
            piece = sock.recv(65536)
            if not piece:
                return Reply("dropped", elapsed=time.monotonic() - started)
            blob += piece
        status, headers, rest = _parse(blob)
        want = int(headers.get("content-length", "0") or 0)
        while len(rest) < want:
            piece = sock.recv(65536)
            if not piece:
                break
            rest += piece
        return Reply("ok", status, headers, rest, time.monotonic() - started)
    except TimeoutError:
        return Reply("hang", elapsed=time.monotonic() - started)
    except (ConnectionError, OSError):
        return Reply("dropped", elapsed=time.monotonic() - started)
    finally:
        sock.close()


@dataclass
class CommandRun:
    code: int | None
    out: str
    err: str
    elapsed: float


def run_command(
    args: list[str],
    env: dict[str, str],
    cwd: Path,
    stdin: bytes = b"",
    deadline: float = COMMAND_DEADLINE,
) -> CommandRun:
    started = time.monotonic()
    proc = subprocess.Popen(
        [PYTHON, "-m", "adperf.commands", *args],
        env=env,
        cwd=cwd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        out, err = proc.communicate(stdin, timeout=deadline)
    except subprocess.TimeoutExpired:
        proc.kill()
        out, err = proc.communicate()
        return CommandRun(
            None,
            plain(out.decode("utf-8", "replace")),
            plain(err.decode("utf-8", "replace")),
            deadline,
        )
    return CommandRun(
        proc.returncode,
        plain(out.decode("utf-8", "replace")),
        plain(err.decode("utf-8", "replace")),
        time.monotonic() - started,
    )


class Service:
    def __init__(self, root: Path, name: str, data_files: dict[str, bytes] | None = None) -> None:
        self.root = root / name
        self.data = self.root / "data"
        self.state = self.root / "state"
        self.data.mkdir(parents=True)
        self.state.mkdir(parents=True)
        for rel, blob in (data_files or {}).items():
            (self.data / rel).write_bytes(blob)
        self.env = clean_env(ADPERF_DATA_DIR=str(self.data), ADPERF_SERVICE_DIR=str(self.state))
        self.proc: subprocess.Popen[bytes] | None = None
        self.port = 0
        self.token = ""
        self.exit: CommandRun | None = None
        self.out_file = self.root / "stdout.log"
        self.err_file = self.root / "stderr.log"

    def start(self, deadline: float = SERVE_DEADLINE) -> bool:
        self.proc = subprocess.Popen(
            [str(ENGINE), "serve"],
            env=self.env,
            cwd=self.root,
            stdin=subprocess.DEVNULL,
            stdout=self.out_file.open("wb"),
            stderr=self.err_file.open("wb"),
        )
        info = self.state / "service.json"
        end = time.monotonic() + deadline
        while time.monotonic() < end:
            if self.proc.poll() is not None:
                return False
            if info.exists():
                try:
                    blob = json.loads(info.read_text(encoding="utf-8"))
                    self.port, self.token = int(blob["port"]), str(blob["token"])
                except (ValueError, KeyError, OSError):
                    time.sleep(0.2)
                    continue
                if self.get("hello").status == 200:
                    return True
            time.sleep(0.3)
        return False

    def collect_exit(self) -> CommandRun:
        assert self.proc is not None
        try:
            self.proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.exit = CommandRun(
            self.proc.returncode,
            plain(self.out_file.read_text(encoding="utf-8", errors="replace")),
            plain(self.err_file.read_text(encoding="utf-8", errors="replace")),
            0.0,
        )
        return self.exit

    def stop(self) -> None:
        if self.proc is None:
            return
        if self.proc.poll() is None and self.port:
            self.call("POST", "/shutdown", body=b"{}", content_type="application/json", deadline=10)
            with contextlib.suppress(subprocess.TimeoutExpired):
                self.proc.wait(timeout=20)
        if self.proc.poll() is None:
            self.proc.kill()
            self.proc.wait()

    def request_bytes(
        self,
        method: str,
        target: str | bytes,
        *,
        body: bytes = b"",
        content_type: str | None = None,
        headers: dict[str, str] | None = None,
        auth: bool = True,
        host: str | None = None,
        length: str | None = None,
    ) -> bytes:
        raw = target.encode("utf-8") if isinstance(target, str) else target
        lines = [method.encode() + b" " + raw + b" HTTP/1.1"]
        lines.append(f"Host: {host if host is not None else f'127.0.0.1:{self.port}'}".encode())
        if auth:
            lines.append(f"Authorization: Bearer {self.token}".encode())
        if content_type is not None:
            lines.append(f"Content-Type: {content_type}".encode())
        if length is None and (body or method == "POST"):
            length = str(len(body))
        if length is not None:
            lines.append(f"Content-Length: {length}".encode())
        for key, value in (headers or {}).items():
            lines.append(f"{key}: {value}".encode())
        lines.append(b"Connection: close")
        return b"\r\n".join(lines) + b"\r\n\r\n" + body

    def call(
        self,
        method: str,
        target: str | bytes,
        *,
        body: bytes = b"",
        content_type: str | None = None,
        headers: dict[str, str] | None = None,
        auth: bool = True,
        host: str | None = None,
        length: str | None = None,
        stream: Iterable[bytes] = (),
        deadline: float = HTTP_DEADLINE,
    ) -> Reply:
        payload = self.request_bytes(
            method,
            target,
            body=body,
            content_type=content_type,
            headers=headers,
            auth=auth,
            host=host,
            length=length,
        )
        return exchange(self.port, payload, deadline, stream)

    def get(self, target: str, deadline: float = HTTP_DEADLINE) -> Reply:
        return self.call("GET", "/" + target.lstrip("/"), deadline=deadline)

    def post_json(self, target: str, value: object, deadline: float = HTTP_DEADLINE) -> Reply:
        return self.call(
            "POST",
            "/" + target.lstrip("/"),
            body=json.dumps(value).encode(),
            content_type="application/json",
            deadline=deadline,
        )

    def settle(self, reply: Reply, deadline: float = 120.0) -> tuple[Reply, str | None]:
        end = time.monotonic() + deadline
        failed: str | None = None
        while reply.state == "ok" and reply.status == 202:
            blob = reply.json()
            data = blob.get("data") if blob else None
            job = data.get("job", data) if isinstance(data, dict) else None
            job_id = job.get("id") if isinstance(job, dict) else None
            if not isinstance(job_id, str):
                return reply, "202 without a job id"
            if time.monotonic() > end:
                return Reply("hang", elapsed=deadline), None
            polled = self.get(f"jobs/{job_id}")
            if polled.state != "ok":
                return polled, None
            pdata = (polled.json() or {}).get("data")
            state = pdata.get("state") if isinstance(pdata, dict) else None
            if state == "failed":
                say = pdata.get("say") if isinstance(pdata, dict) else None
                text = say.get("text") if isinstance(say, dict) else ""
                failed = f"job {job_id} failed after 202: {text}"
                return polled, failed
            if state == "done":
                return polled, None
            time.sleep(0.2)
        return reply, failed


def scratch_root() -> Path:
    return Path(tempfile.mkdtemp(prefix="adperf-sweep-"))


def unlock(func: Callable[[str], object], target: str, _: object) -> None:
    os.chmod(target, stat.S_IRWXU)
    func(target)


def drop(path: Path) -> None:
    shutil.rmtree(path, onexc=unlock)


def message_of(reply: Reply) -> str:
    blob = reply.json()
    data = blob.get("data") if blob else None
    say = data.get("say") if isinstance(data, dict) else None
    if isinstance(data, dict) and isinstance(data.get("text"), str):
        return f"{data.get('code', '')}: {data['text']}"[:200]
    if isinstance(say, dict) and isinstance(say.get("text"), str):
        code = say.get("code", "")
        return f"{code}: {say['text']}"[:200]
    return reply.body[:160].decode("utf-8", "replace").replace("\n", " ")


def seen_http(svc: Service, reply: Reply, *, follow: bool = True, dropped_ok: bool = False) -> Seen:
    if reply.state == "hang":
        return Seen("hang", f"no answer within {reply.elapsed:.0f}s")
    if reply.state == "dropped":
        if dropped_ok:
            return Seen("refused", "connection closed without a reply")
        return Seen("crash", "connection dropped without any reply")
    if reply.status == 501:
        return Seen("refused", "untyped 501: " + message_of(reply)[:80], "501")
    if reply.status >= 500:
        return Seen("crash", message_of(reply), str(reply.status))
    if reply.status >= 400:
        typed = reply.json() is not None
        return Seen(
            "refused", ("" if typed else "untyped body: ") + message_of(reply), str(reply.status)
        )
    if reply.status == 202 and follow:
        done, failed = svc.settle(reply)
        if done.state == "hang":
            return Seen("hang", "job did not finish in time", "202")
        if failed:
            return Seen("silent", failed, "202")
        return Seen("handled", "202 then job done", "202")
    return Seen("handled", message_of(reply)[:120], str(reply.status))


def seed_service(
    svc: Service, name: str = "seed.csv", text: str | None = None
) -> tuple[list[str], list[str], str]:
    reply = svc.call(
        "POST",
        f"/uploads/preview?platform=generic&name={name}&dimension=device%3Ddevice",
        body=(text or seed_text()).encode(),
        content_type="application/octet-stream",
    )
    blob = reply.json()
    if reply.status != 200 or not blob:
        return [], [], f"seed preview failed: {reply.status} {reply.body[:200]!r}"
    upload_id = blob["data"]["upload_id"]
    _committed, failed = svc.settle(svc.post_json("uploads/commit", {"upload_id": upload_id}))
    if failed:
        return [], [], failed
    _ran, failed = svc.settle(svc.get("run?show=1"))
    if failed:
        return [], [], failed
    brief, failed = svc.settle(svc.get("recommendations?limit=50"))
    if failed:
        return [], [], failed
    data = (brief.json() or {}).get("data", {})
    result = data.get("result", {}).get("data", {}) if isinstance(data, dict) else {}
    items = result.get("items", []) if isinstance(result, dict) else []
    recs = [i["recommendation_id"] for i in items]
    ests = [i["favoured"]["estimate_id"] for i in items]
    return recs, ests, ""


class World:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.svc = Service(root, "main")
        self.recs: list[str] = []
        self.ests: list[str] = []
        self.counter = 0
        self.lock = threading.Lock()
        self.today = date.today()
        self.fixtures = root / "fixtures"
        self.fixtures.mkdir()
        self.live: list[Service] = []

    def unique(self, prefix: str) -> str:
        with self.lock:
            self.counter += 1
            return f"{prefix}{self.counter}"

    def fresh_service(
        self, prefix: str = "svc", data_files: dict[str, bytes] | None = None
    ) -> Service:
        svc = Service(self.root, self.unique(prefix), data_files)
        with self.lock:
            self.live.append(svc)
        return svc

    def command_env(self, prefix: str = "cmd", seeded: bool = True) -> tuple[dict[str, str], Path]:
        base = self.root / self.unique(prefix)
        data, state = base / "data", base / "state"
        state.mkdir(parents=True)
        if seeded:
            shutil.copytree(self.root / "cmdseed" / "data", data)
        else:
            data.mkdir(parents=True)
        env = clean_env(ADPERF_DATA_DIR=str(data), ADPERF_SERVICE_DIR=str(state))
        return env, base

    def prepare(self) -> str:
        if not self.svc.start():
            return "main service did not start"
        self.recs, self.ests, problem = seed_service(self.svc)
        if problem or not self.recs:
            return problem or "seed produced no recommendations"
        seed_file = self.fixtures / "seed.csv"
        seed_file.write_text(seed_text(), encoding="utf-8")
        seed_dir = self.root / "cmdseed"
        (seed_dir / "data").mkdir(parents=True)
        (seed_dir / "state").mkdir()
        env = clean_env(
            ADPERF_DATA_DIR=str(seed_dir / "data"), ADPERF_SERVICE_DIR=str(seed_dir / "state")
        )
        up = run_command(
            [
                "ingest",
                "upload",
                str(seed_file),
                "--platform",
                "generic",
                "--dimension",
                "device=device",
                "--yes",
            ],
            env,
            seed_dir,
        )
        if up.code != 0:
            return f"command seed upload failed: {up.err[-300:]}"
        ran = run_command(["run"], env, seed_dir)
        return "" if ran.code == 0 else f"command seed run failed: {ran.err[-300:]}"

    def close(self) -> None:
        for svc in self.live:
            svc.stop()
        self.svc.stop()


def preview_text(currency: bool = True) -> str:
    head = "date,campaign_id,campaign_name,device,impressions,clicks,spend"
    head += ",currency" if currency else ""
    rows = [head]
    for d in range(1, 11):
        for device in ("mobile", "desktop"):
            tail = ",USD" if currency else ""
            rows.append(f"2026-09-{d:02d},c1,Camp,{device},100,5,2.5{tail}")
    return "\n".join(rows) + "\n"
