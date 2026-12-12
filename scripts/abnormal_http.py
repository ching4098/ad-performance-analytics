from __future__ import annotations

import json
import os
import re
import threading
from collections.abc import Callable, Iterator
from dataclasses import replace
from datetime import date, timedelta
from typing import Any
from urllib.parse import quote, unquote

from abnormal_world import (
    HTTP_DEADLINE,
    Case,
    Expect,
    Reply,
    Seen,
    World,
    preview_text,
    seed_service,
    seed_text,
    seen_http,
)

from adperf.inputs import limits

if os.name == "nt":
    SYSTEM_FILE = "C:\\Windows\\win.ini"
    TRAVERSAL_TAIL = "\\..\\..\\..\\..\\Windows\\win.ini"
    LONG_PREFIX = "C:\\"
    LONG_SEP = "\\"
else:
    SYSTEM_FILE = "/etc/passwd"
    TRAVERSAL_TAIL = "/../../../../etc/passwd"
    LONG_PREFIX = "/"
    LONG_SEP = "/"
NOTE_LIMIT = limits.NOTE_LIMIT
ID_LIMIT = limits.RECOMMENDATION_ID_LIMIT
CLIENT_DAY = re.compile(limits.DAY_PATTERN)
CountRange = tuple[int, int]
LIMIT_RANGE: CountRange = (limits.LIMIT_MIN, limits.LIMIT_MAX)
OFFSET_RANGE: CountRange = (0, limits.OFFSET_MAX)


def client_day(text: str) -> Expect | None:
    if not CLIENT_DAY.fullmatch(text):
        return "refuse"
    try:
        day = date.fromisoformat(text)
    except ValueError:
        return "refuse"
    if day < limits.EARLIEST_DAY:
        return "refuse"
    forwarded_to_a_context_rule = day > date.today() + limits.FUTURE_SLACK
    return None if forwarded_to_a_context_rule else "handle"


def client_segment(text: str) -> Expect:
    allowed = all(c.isascii() and (c.isalnum() or c in "-_.:~") for c in text)
    sized = 0 < len(text) <= limits.ROUTE_ID_LIMIT
    return "handle" if sized and allowed and set(text) != {"."} else "refuse"


def client_id(text: str) -> Expect:
    ok = bool(text) and len(text.encode()) <= ID_LIMIT
    return (
        "handle"
        if ok and all(c.isascii() and (c.isalnum() or c == "-") for c in text)
        else "refuse"
    )


def client_note(text: str) -> Expect:
    if len(text) > NOTE_LIMIT or any(0xD800 <= ord(c) <= 0xDFFF for c in text):
        return "refuse"
    return (
        "refuse"
        if any((ord(c) < 32 and c != "\n") or 127 <= ord(c) < 160 for c in text)
        else "handle"
    )


def client_count(text: str, bounds: CountRange) -> Expect:
    if text == "-0":
        value = 0
    elif text.isascii() and text.isdigit():
        value = int(text)
    else:
        return "refuse"
    low, high = bounds
    return "handle" if low <= value <= high else "refuse"


def enc(value: str) -> str:
    return quote(value, safe="")


AS_OF: list[tuple[str, str, Expect]] = [
    ("empty", "", "refuse"),
    ("text", "not-a-date", "refuse"),
    ("feb30", "2026-02-30", "refuse"),
    ("month13", "2026-13-01", "refuse"),
    ("zero", "0000-00-00", "refuse"),
    ("year_one", "0001-01-01", "either"),
    ("before_data", "1900-01-01", "either"),
    ("future", "2099-01-01", "either"),
    ("far_future", "9999-12-31", "either"),
    ("tz_offset", "2026-09-15T00:00:00+14:00", "refuse"),
    ("compact", "20260915", "refuse"),
    ("iso_week", "2026-W37-1", "refuse"),
    ("unpadded", "2026-9-5", "refuse"),
    ("fullwidth", "２０２６-０９-１５", "refuse"),
    ("rtl_mark", "‮2026-09-15", "refuse"),
    ("nul", "2026-09-15\x00", "refuse"),
    ("padded", " 2026-09-15", "refuse"),
    ("sql", "2026-09-15' OR 1=1--", "refuse"),
    ("huge", "9" * 5000, "refuse"),
    ("recent", "{recent}", "handle"),
]

NUMBERS: list[tuple[str, str, Expect]] = [
    ("empty", "", "refuse"),
    ("negative", "-1", "refuse"),
    ("zero", "0", "either"),
    ("one", "1", "handle"),
    ("word", "abc", "refuse"),
    ("float", "1.5", "refuse"),
    ("exponent", "1e3", "refuse"),
    ("hex", "0x10", "refuse"),
    ("nan", "NaN", "refuse"),
    ("nul", "\x00", "refuse"),
    ("huge", "99999999999999999999", "either"),
    ("int32_over", "2147483648", "either"),
    ("u32_over", "4294967296", "either"),
    ("leading_space", " 5", "refuse"),
    ("plus_sign", "+5", "refuse"),
    ("underscore", "5_0", "refuse"),
    ("arabic_digit", "٣", "refuse"),
    ("negative_zero", "-0", "either"),
]

SEGMENTS: list[tuple[str, str]] = [
    ("dot", "."),
    ("dotdot", ".."),
    ("traversal", "..%2F..%2Fhello"),
    ("encoded_slash", "c1%2Fx"),
    ("space", "c%201"),
    ("rtl", "%E2%80%AEc1"),
    ("nul", "c1%00"),
    ("emoji", "%F0%9F%98%80"),
    ("length_3000", "a" * 3000),
    ("length_70000", "a" * 70000),
    ("lone_percent", "%"),
    ("query_char", "c1%3Fx"),
    ("hash_char", "c1%23x"),
    ("backslash", "c1%5Cx"),
    ("tab", "c1%09"),
    ("newline", "c1%0A"),
    ("trailing_slash", "c1/"),
    ("double_slash", "c1//x"),
    ("unknown", "nope"),
    ("wrong_case", "C1"),
]


def get(target: str, deadline: float = HTTP_DEADLINE) -> Callable[..., Reply]:
    return lambda w: w.svc.get(target, deadline)


def case(
    id: str,
    entry: str,
    family: str,
    input: str,
    expect: Expect,
    send: Callable[..., Reply],
    *,
    group: str | None = None,
    client: Expect | None = None,
    follow: bool = True,
    dropped_ok: bool = False,
    deadline: float = HTTP_DEADLINE,
) -> Case:
    def run(w: World) -> Seen:
        return seen_http(w.svc, send(w), follow=follow, dropped_ok=dropped_ok)

    return Case(id, entry, "service", family, input, expect, run, group, client, deadline)


def custom(
    id: str,
    entry: str,
    family: str,
    input: str,
    expect: Expect,
    run: Callable[[World], Seen],
    deadline: float = 120.0,
    group: str | None = None,
    client: Expect | None = None,
) -> Case:
    return Case(id, entry, "service", family, input, expect, run, group, client, deadline)


def resolved(value: str, w: World) -> str:
    return (w.today - timedelta(days=1)).isoformat() if value == "{recent}" else value


def date_cases() -> Iterator[Case]:
    routes = [
        ("run", "run", "run", False),
        ("readiness", "readiness", "capabilities", False),
        ("track-record", "track-record", "track-record", False),
        ("recommendations", "recommendations", "brief", False),
        ("changes", "changes", "changes", False),
        ("home", "home", "home", True),
        ("campaigns/c1", "campaigns/{id}", "campaign", True),
        ("segments/c1", "segments/{id}", "segments", True),
    ]
    for path, entry, op, client_has in routes:
        for name, value, expect in AS_OF:
            shown = value if value != "{recent}" else "yesterday"
            lookup = path.startswith(("campaigns", "segments"))
            yield case(
                f"http.{op}.as_of.{name}",
                f"GET /{entry}",
                "param.as_of",
                f"as_of={shown[:60]!r}",
                "either" if lookup and name == "recent" else expect,
                lambda w, p=path, v=value: w.svc.get(f"{p}?as_of={enc(resolved(v, w))}"),
                group=f"{op}|as_of={name}",
                client=client_day(value) if client_has and value != "{recent}" else None,
            )
    for name, value, expect in AS_OF:
        shown = value if value != "{recent}" else "yesterday"
        yield case(
            f"http.changes.since.{name}",
            "GET /changes",
            "param.since",
            f"since={shown[:60]!r}",
            expect,
            lambda w, v=value: w.svc.get(f"changes?since={enc(resolved(v, w))}"),
            group=f"changes|since={name}",
            client=client_day(value) if value != "{recent}" else None,
        )
    yield case(
        "http.changes.since_after_as_of",
        "GET /changes",
        "param.since",
        "since later than as_of",
        "refuse",
        lambda w: w.svc.get("changes?since=2098-06-01"),
        group="changes|since_after_as_of",
    )
    yield case(
        "http.run.as_of.repeated",
        "GET /run",
        "param.as_of",
        "as_of given twice, second one bad",
        "refuse",
        lambda w: w.svc.get("run?as_of=2026-01-01&as_of=nope"),
    )


def number_cases() -> Iterator[Case]:
    targets: list[tuple[str, str, str, str, CountRange | None]] = [
        ("run", "run", "show", "run", None),
        ("recommendations", "recommendations", "limit", "brief", LIMIT_RANGE),
        ("home", "home", "limit", "home", LIMIT_RANGE),
        ("home", "home", "offset", "home", OFFSET_RANGE),
        ("events", "events", "after", "events", None),
    ]
    for path, entry, param, op, client_bounds in targets:
        for name, value, expect in NUMBERS:
            if path == "home" and param == "limit" and value in ("0", "-0"):
                expect = "refuse"
            if path == "home" and param == "offset" and value == "0":
                expect = "handle"
            if path == "events" and value in ("-1", "-0"):
                expect = "either"
            yield case(
                f"http.{op}.{param}.{name}",
                f"GET /{entry}",
                f"param.{param}",
                f"{param}={value[:40]!r}",
                expect,
                lambda w, p=path, k=param, v=value: w.svc.get(f"{p}?{k}={enc(v)}"),
                group=f"{op}|{param}={name}",
                client=client_count(value, client_bounds) if client_bounds else None,
            )
    waits: list[tuple[str, str, Expect]] = [
        ("negative", "-1", "refuse"),
        ("nan", "nan", "refuse"),
        ("inf", "inf", "refuse"),
        ("overflow", "1e999", "refuse"),
        ("word", "abc", "refuse"),
        ("empty", "", "refuse"),
        ("zero", "0", "handle"),
        ("short", "0.2", "handle"),
        ("one_billion", "1000000000", "either"),
    ]
    for name, value, expect in waits:
        yield case(
            f"http.events.wait.{name}",
            "GET /events",
            "param.wait",
            f"wait={value!r}",
            expect,
            lambda w, v=value: w.svc.get(f"events?after=999999&wait={enc(v)}", 45),
            deadline=45,
        )


def segment_cases() -> Iterator[Case]:
    for route, entry in (
        ("campaigns", "campaigns/{id}"),
        ("segments", "segments/{id}"),
        ("why", "why/{id}"),
        ("jobs", "jobs/{id}"),
    ):
        for name, value in SEGMENTS:
            yield case(
                f"http.{route}.id.{name}",
                f"GET /{entry}",
                "path.id",
                f"id={value[:40]!r}",
                "refuse",
                lambda w, r=route, v=value: w.svc.get(f"{r}/{v}"),
                group=f"{route}|id={name}",
                client=client_segment(unquote(value)),
            )
    yield case(
        "http.campaigns.id.valid",
        "GET /campaigns/{id}",
        "path.id",
        "id='c1'",
        "handle",
        get("campaigns/c1"),
        client="handle",
    )
    yield case(
        "http.segments.id.valid",
        "GET /segments/{id}",
        "path.id",
        "id='c1'",
        "handle",
        get("segments/c1"),
        client="handle",
    )
    yield case(
        "http.why.id.valid",
        "GET /why/{id}",
        "path.id",
        "a real estimate id",
        "handle",
        lambda w: w.svc.get(f"why/{w.ests[0]}"),
    )
    yield case(
        "http.campaigns.id.empty",
        "GET /campaigns/{id}",
        "path.id",
        "campaigns/ with no id",
        "refuse",
        get("campaigns/"),
    )
    yield case(
        "http.campaigns.future_as_of_known_id",
        "GET /campaigns/{id}",
        "param.as_of",
        "known campaign, as_of before its first day",
        "refuse",
        get("campaigns/c1?as_of=2000-01-01"),
    )

    def duplicate(w: World) -> Seen:
        svc = w.fresh_service("dupid")
        if not svc.start():
            return Seen("silent", "fixture service did not start")
        rows = (
            "date,account_id,campaign_id,campaign_name,device,impressions,clicks,spend,currency\n"
            + "".join(
                f"{(w.today - timedelta(days=i)).isoformat()},{a},dup,Dup,mobile,1000,10,5.0,USD\n"
                for i in range(1, 15)
                for a in ("a1", "a2")
            )
        )
        _recs, _ests, problem = seed_service(svc, "dup.csv", rows)
        logged = (svc.get("uploads").json() or {}).get("data", {}).get("uploads", [])
        if not any(u.get("file") == "dup.csv" for u in logged):
            return Seen("crash", f"fixture upload of dup.csv was not logged: {problem}")
        return seen_http(svc, svc.get("campaigns/dup"))

    yield custom(
        "http.campaigns.id.shared_by_two_accounts",
        "GET /campaigns/{id}",
        "path.id",
        "one campaign id under two accounts",
        "refuse",
        duplicate,
    )


def transport_cases() -> Iterator[Case]:
    def raw(payload: bytes | Callable[[World], bytes], **kw: object) -> Callable[..., Reply]:
        from abnormal_world import exchange

        def send(w: World) -> Reply:
            blob = payload(w) if callable(payload) else payload
            return exchange(w.svc.port, blob, HTTP_DEADLINE)

        return send

    def req(w: World, method: str, target: str | bytes, **kw: Any) -> bytes:
        return w.svc.request_bytes(method, target, **kw)

    paths = [
        ("root", "/"),
        ("unknown", "/nope"),
        ("double_slash", "//hello"),
        ("trailing_slash", "/hello/"),
        ("upper", "/HELLO"),
        ("extra_segment", "/hello/extra"),
        ("dotdot", "/../hello"),
        ("encoded_dotdot", "/%2e%2e/hello"),
        ("encoded_nul", "/hello%00"),
        ("encoded_slash", "/campaigns%2Fc1"),
        ("fragment", "/hello#x"),
        ("absolute_uri", "http://127.0.0.1/hello"),
        ("asterisk", "*"),
    ]
    for name, path in paths:
        expect: Expect = "handle" if name in ("fragment",) else "refuse"
        yield case(
            f"http.transport.path.{name}",
            "transport",
            "transport.path",
            f"GET {path}",
            "either" if name in ("fragment", "trailing_slash", "double_slash") else expect,
            lambda w, p=path: w.svc.call("GET", p),
        )
    yield case(
        "http.transport.path.raw_high_bytes",
        "transport",
        "transport.path",
        "request path with raw 0xff bytes",
        "refuse",
        lambda w: w.svc.call("GET", b"/\xff\xfe"),
    )
    yield case(
        "http.transport.path.length_70000",
        "transport",
        "transport.path",
        "request line over 64 KiB",
        "refuse",
        lambda w: w.svc.call("GET", "/" + "a" * 70000),
    )
    yield case(
        "http.transport.query.length_70000",
        "transport",
        "transport.path",
        "query string over 64 KiB",
        "refuse",
        lambda w: w.svc.call("GET", "/run?" + "a=1&" * 20000),
    )
    for method, target in [
        ("POST", "/hello"),
        ("POST", "/run"),
        ("POST", "/jobs"),
        ("POST", "/home"),
        ("GET", "/decision"),
        ("GET", "/uploads/preview"),
        ("GET", "/uploads/commit"),
        ("GET", "/shutdown"),
        ("PUT", "/decision"),
        ("DELETE", "/jobs/j1"),
        ("PATCH", "/hello"),
        ("OPTIONS", "/hello"),
        ("HEAD", "/hello"),
        ("TRACE", "/hello"),
        ("CONNECT", "/hello"),
        ("BREW", "/hello"),
    ]:
        yield case(
            f"http.transport.method.{method.lower()}{target.replace('/', '_')}",
            "transport",
            "transport.method",
            f"{method} {target}",
            "either" if method == "HEAD" else "refuse",
            lambda w, m=method, t=target: w.svc.call(m, t, content_type="application/json"),
            dropped_ok=method in ("CONNECT",),
        )
    auth: list[tuple[str, Callable[[World], bytes]]] = [
        ("missing", lambda w: req(w, "GET", "/hello", auth=False)),
        (
            "wrong_token",
            lambda w: req(w, "GET", "/hello", auth=False, headers={"Authorization": "Bearer nope"}),
        ),
        (
            "scheme_only",
            lambda w: req(w, "GET", "/hello", auth=False, headers={"Authorization": "Bearer"}),
        ),
        (
            "lowercase_scheme",
            lambda w: req(
                w, "GET", "/hello", auth=False, headers={"Authorization": f"bearer {w.svc.token}"}
            ),
        ),
        (
            "basic_scheme",
            lambda w: req(
                w, "GET", "/hello", auth=False, headers={"Authorization": f"Basic {w.svc.token}"}
            ),
        ),
        (
            "unicode_token",
            lambda w: req(w, "GET", "/hello", auth=False, headers={"Authorization": "Bearer é€"}),
        ),
        (
            "huge_header",
            lambda w: req(
                w, "GET", "/hello", auth=False, headers={"Authorization": "Bearer " + "a" * 70000}
            ),
        ),
        ("wrong_host", lambda w: req(w, "GET", "/hello", host="evil.example")),
        ("localhost_host", lambda w: req(w, "GET", "/hello", host=f"localhost:{w.svc.port}")),
        ("empty_host", lambda w: req(w, "GET", "/hello", host="")),
        (
            "foreign_origin",
            lambda w: req(w, "GET", "/hello", headers={"Origin": "http://evil.example"}),
        ),
        ("null_origin", lambda w: req(w, "GET", "/hello", headers={"Origin": "null"})),
    ]
    for name, build in auth:
        yield case(
            f"http.transport.gate.{name}",
            "transport",
            "transport.gate",
            name.replace("_", " "),
            "refuse",
            raw(build),
        )
    many = "".join(f"X-Pad-{i}: 1\r\n" for i in range(300)).encode()
    garbage: list[tuple[str, Callable[[World], bytes]]] = [
        ("garbage", lambda w: b"\x00\x01\x02garbage\r\n\r\n"),
        ("http2_preface", lambda w: b"PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n"),
        (
            "http10",
            lambda w: (
                f"GET /hello HTTP/1.0\r\nAuthorization: Bearer {w.svc.token}\r\n\r\n".encode()
            ),
        ),
        ("bare_method", lambda w: b"GET\r\n\r\n"),
        (
            "lf_only",
            lambda w: (
                f"GET /hello HTTP/1.1\nHost: 127.0.0.1:{w.svc.port}\nAuthorization: Bearer {w.svc.token}\n\n".encode()
            ),
        ),
        (
            "header_without_colon",
            lambda w: req(w, "GET", "/hello", headers={"Broken": ""}).replace(
                b"Broken: ", b"Broken"
            ),
        ),
        ("header_with_nul", lambda w: req(w, "GET", "/hello", headers={"X-A": "a\x00b"})),
        (
            "many_headers",
            lambda w: req(w, "GET", "/hello").replace(
                b"\r\n\r\n", b"\r\n" + many.rstrip(b"\r\n") + b"\r\n\r\n", 1
            ),
        ),
        (
            "duplicate_authorization",
            lambda w: req(w, "GET", "/hello", headers={"Authorization": "Bearer other"}),
        ),
        (
            "duplicate_content_length",
            lambda w: req(
                w,
                "POST",
                "/decision",
                body=b"{}",
                content_type="application/json",
                headers={"Content-Length": "2"},
            ),
        ),
    ]
    for name, build in garbage:
        yield case(
            f"http.transport.malformed.{name}",
            "transport",
            "transport.malformed",
            name.replace("_", " "),
            "either" if name in ("http10", "duplicate_authorization", "lf_only") else "refuse",
            raw(build),
            dropped_ok=name in ("http2_preface", "garbage", "bare_method"),
        )


def body_headers_cases() -> Iterator[Case]:
    shapes: list[tuple[str, dict[str, object]]] = [
        ("no_length", {"length": None}),
        ("negative_length", {"length": "-1"}),
        ("word_length", {"length": "abc"}),
        ("huge_length", {"length": "99999999999999999999"}),
        ("over_cap_length", {"length": "1048577"}),
        ("short_body", {"length": "100", "body": b"{}"}),
    ]
    for name, kw in shapes:
        yield case(
            f"http.decision.framing.{name}",
            "POST /decision",
            "body.framing",
            name.replace("_", " "),
            "refuse",
            lambda w, k=kw: w.svc.call(
                "POST",
                "/decision",
                body=k.get("body", b""),  # type: ignore[arg-type]
                content_type="application/json",
                length=k["length"],  # type: ignore[arg-type]
                deadline=20,
            ),
            dropped_ok=name in ("short_body",),
        )
    yield case(
        "http.decision.framing.chunked",
        "POST /decision",
        "body.framing",
        "Transfer-Encoding chunked",
        "refuse",
        lambda w: w.svc.call(
            "POST",
            "/decision",
            body=b"2\r\n{}\r\n0\r\n\r\n",
            content_type="application/json",
            headers={"Transfer-Encoding": "chunked"},
            length="",
        ),
    )
    for name, ctype, expect in [
        ("none", None, "refuse"),
        ("text_plain", "text/plain", "refuse"),
        ("form", "application/x-www-form-urlencoded", "refuse"),
        ("upper_case", "APPLICATION/JSON", "handle"),
        ("charset", "application/json; charset=utf-8", "handle"),
        ("charset_latin1", "application/json; charset=latin-1", "either"),
        ("multipart", "multipart/form-data; boundary=x", "refuse"),
        ("json_variant", "application/vnd.api+json", "refuse"),
    ]:
        yield case(
            f"http.decision.content_type.{name}",
            "POST /decision",
            "body.content_type",
            f"Content-Type {ctype!r}",
            expect,  # type: ignore[arg-type]
            lambda w, c=ctype: w.svc.call(
                "POST",
                "/decision",
                body=json.dumps({"id": w.recs[0], "verdict": "approved"}).encode(),
                content_type=c,
            ),
        )


def decision_cases() -> Iterator[Case]:
    def payload(w: World, **fields: object) -> bytes:
        base: dict[str, object] = {"id": w.recs[0], "verdict": "approved"}
        base.update(fields)
        return json.dumps(base).encode()

    def post(body: Callable[..., bytes]) -> Callable[..., Reply]:
        return lambda w: w.svc.call(
            "POST", "/decision", body=body(w), content_type="application/json"
        )

    def decided_alone(w: World, extra: dict[str, object]) -> Seen:
        svc = w.fresh_service("note")
        if not svc.start():
            return Seen("silent", "fixture service did not start")
        recs, _ests, problem = seed_service(svc)
        if problem or not recs:
            svc.stop()
            return Seen("silent", f"fixture seed failed: {problem}")
        body = json.dumps({"id": recs[0], "verdict": "approved", **extra}).encode()
        reply = svc.call("POST", "/decision", body=body, content_type="application/json")
        seen = seen_http(svc, reply)
        svc.stop()
        return seen

    raw_bodies: list[tuple[str, bytes, Expect]] = [
        ("empty_body", b"", "refuse"),
        ("json_null", b"null", "refuse"),
        ("json_array", b"[]", "refuse"),
        ("json_string", b'"x"', "refuse"),
        ("empty_object", b"{}", "refuse"),
        ("truncated", b'{"id": "r-1", "verd', "refuse"),
        ("invalid_utf8", b'{"id": "\xff\xfe", "verdict": "approved"}', "refuse"),
        ("utf8_bom", b'\xef\xbb\xbf{"id": "r-1", "verdict": "approved"}', "refuse"),
        ("nan_literal", b'{"id": "r-1", "verdict": "approved", "note": NaN}', "refuse"),
        ("deep_nesting", b'{"id":' + b"[" * 5000 + b"]" * 5000 + b"}", "refuse"),
        ("body_1000000_brackets", b"[" * 1000000, "refuse"),
    ]
    for name, blob, expect in raw_bodies:
        yield case(
            f"http.decision.body.{name}",
            "POST /decision",
            "body.json",
            name.replace("_", " "),
            expect,
            post(lambda w, b=blob: b),
        )
    yield case(
        "http.decision.body.duplicate_keys",
        "POST /decision",
        "body.json",
        "id given twice",
        "either",
        post(
            lambda w: b'{"id": "bogus", "id": "' + w.recs[0].encode() + b'", "verdict": "approved"}'
        ),
    )
    fields: list[tuple[str, dict[str, object], Expect]] = [
        ("id_int", {"id": 5}, "refuse"),
        ("id_null", {"id": None}, "refuse"),
        ("id_list", {"id": []}, "refuse"),
        ("id_empty", {"id": ""}, "refuse"),
        ("id_space", {"id": " "}, "refuse"),
        ("id_unknown", {"id": "r-0000000000"}, "refuse"),
        ("id_traversal", {"id": "../../etc/passwd"}, "refuse"),
        ("id_underscore", {"id": "r_1"}, "refuse"),
        ("id_inner_space", {"id": "r 1"}, "refuse"),
        ("id_rtl", {"id": "‮r-1"}, "refuse"),
        ("id_nul", {"id": "r-1\u0000"}, "refuse"),
        ("id_emoji", {"id": "r-😀"}, "refuse"),
        ("id_65_chars", {"id": "a" * 65}, "refuse"),
        ("id_100000_chars", {"id": "a" * 100000}, "refuse"),
        ("id_sql", {"id": "x' OR '1'='1"}, "refuse"),
        ("verdict_unknown", {"verdict": "maybe"}, "refuse"),
        ("verdict_case", {"verdict": "APPROVED"}, "refuse"),
        ("verdict_empty", {"verdict": ""}, "refuse"),
        ("verdict_null", {"verdict": None}, "refuse"),
        ("verdict_int", {"verdict": 5}, "refuse"),
        ("verdict_pending", {"verdict": "pending"}, "handle"),
        ("note_int", {"note": 5}, "refuse"),
        ("note_null", {"note": None}, "refuse"),
        ("note_empty", {"note": ""}, "handle"),
        ("note_500", {"note": "n" * 500}, "handle"),
        ("note_501", {"note": "n" * 501}, "refuse"),
        ("note_400000", {"note": "n" * 400000}, "refuse"),
        ("note_tab", {"note": "a\tb"}, "refuse"),
        ("note_newline", {"note": "later\nplease"}, "handle"),
        ("note_cr", {"note": "a\rb"}, "refuse"),
        ("note_bel", {"note": "a\u0007b"}, "refuse"),
        ("note_nul", {"note": "a\u0000b"}, "refuse"),
        ("note_rtl", {"note": "‮evil"}, "either"),
        ("note_emoji", {"note": "ok 😀"}, "handle"),
        ("note_lone_surrogate", {"note": "a\ud800b"}, "refuse"),
        ("as_of_text", {"as_of": "soon"}, "refuse"),
        ("as_of_int", {"as_of": 5}, "refuse"),
        ("as_of_future", {"as_of": "2099-01-01"}, "refuse"),
        ("as_of_before_data", {"as_of": "1900-01-01"}, "refuse"),
        ("as_of_tz", {"as_of": "2026-09-15T00:00:00Z"}, "refuse"),
        ("extra_path", {"path": "/shutdown"}, "refuse"),
        ("extra_nested", {"x": {"y": [1, 2]}}, "refuse"),
    ]
    for name, extra, expect in fields:
        id_value = extra.get("id")
        raw_note = extra.get("note")
        note = raw_note if isinstance(raw_note, str) else None
        client: Expect | None = None
        if isinstance(id_value, str):
            client = client_id(id_value)
        elif "note" in extra and (note is not None or extra["note"] is None):
            client = "refuse" if note is None else client_note(note)
        if "note" in extra and expect != "refuse":
            yield custom(
                f"http.decision.field.{name}",
                "POST /decision",
                f"body.{name.split('_')[0]}",
                f"{name.replace('_', ' ')}",
                expect,
                lambda w, e=extra: decided_alone(w, e),
                group=f"decision|{name}",
                client=client,
            )
            continue
        yield case(
            f"http.decision.field.{name}",
            "POST /decision",
            f"body.{name.split('_')[0]}",
            f"{name.replace('_', ' ')}",
            expect,
            post(lambda w, e=extra: payload(w, **e)),
            group=f"decision|{name}",
            client=client,
        )
    yield case(
        "http.decision.valid",
        "POST /decision",
        "body.valid",
        "a real recommendation, approved",
        "handle",
        post(lambda w: payload(w, id=w.recs[1])),
    )

    def repeated(w: World) -> Seen:
        svc = w.fresh_service("repeat")
        if not svc.start():
            return Seen("silent", "fixture service did not start")
        recs, _ests, problem = seed_service(svc)
        if problem or not recs:
            svc.stop()
            return Seen("silent", f"fixture seed failed: {problem}")

        def send(note: str) -> Reply:
            body = json.dumps({"id": recs[0], "verdict": "approved", "note": note}).encode()
            return svc.call("POST", "/decision", body=body, content_type="application/json")

        seen_http(svc, send("first"))
        again = send("second")
        seen = seen_http(svc, again)
        blob = again.json() or {}
        outcome = (blob.get("data") or {}).get("outcome")
        svc.stop()
        if again.status == 200 and outcome != "already_recorded":
            return Seen("silent", f"a repeat verdict answered {outcome!r}, not already_recorded")
        return seen

    yield custom(
        "http.decision.repeat_same",
        "POST /decision",
        "body.valid",
        "the same decision twice",
        "handle",
        repeated,
    )
    yield case(
        "http.decision.flip",
        "POST /decision",
        "body.valid",
        "approve, then reject",
        "either",
        post(lambda w: payload(w, id=w.recs[1], verdict="rejected")),
    )


def upload_param_cases() -> Iterator[Case]:
    body = preview_text().encode()

    def preview(w: World, query: str, blob: bytes = body, **kw: object) -> Reply:
        return w.svc.call(
            "POST",
            f"/uploads/preview?{query}",
            body=blob,
            content_type=str(kw.pop("content_type", "application/octet-stream")),
            deadline=60,
        )

    for name, value, expect in [
        ("auto", "auto", "handle"),
        ("empty", "", "handle"),
        ("generic", "generic", "handle"),
        ("bogus", "bogus", "refuse"),
        ("wrong_case", "META", "refuse"),
        ("google_on_generic_file", "google_ads", "either"),
        ("traversal", "../../x", "refuse"),
        ("nul", "\x00", "refuse"),
        ("long", "p" * 5000, "refuse"),
        ("rtl", "‮meta", "refuse"),
    ]:
        yield case(
            f"http.preview.platform.{name}",
            "POST /uploads/preview",
            "param.platform",
            f"platform={value[:30]!r}",
            expect,  # type: ignore[arg-type]
            lambda w, v=value: preview(w, f"platform={enc(v)}"),
            group=f"upload|platform={name}",
            follow=False,
        )
    for name, value, expect in AS_OF:
        yield case(
            f"http.preview.known_at.{name}",
            "POST /uploads/preview",
            "param.known_at",
            f"known_at={value[:40]!r}",
            "refuse" if name in ("future", "far_future", "before_data", "year_one") else expect,
            lambda w, v=value: preview(w, f"platform=generic&known_at={enc(resolved(v, w))}"),
            group=f"upload|known_at={name}",
            follow=False,
        )
    nocur = preview_text(False).encode()
    for name, value, expect in [
        ("usd", "USD", "handle"),
        ("lower", "usd", "handle"),
        ("empty", "", "either"),
        ("unknown_code", "ZZZ", "either"),
        ("words", "US DOLLAR", "refuse"),
        ("symbol", "€", "refuse"),
        ("digits", "123", "refuse"),
        ("nul", "\x00", "refuse"),
        ("long", "U" * 10000, "refuse"),
        ("rtl", "‮USD", "refuse"),
        ("sql", "USD'; DROP TABLE x;--", "refuse"),
    ]:
        yield case(
            f"http.preview.currency.{name}",
            "POST /uploads/preview",
            "param.currency",
            f"currency={value[:30]!r}",
            expect,  # type: ignore[arg-type]
            lambda w, v=value: preview(w, f"platform=generic&currency={enc(v)}", nocur),
            group=f"upload|currency={name}",
            follow=False,
        )
    for name, query, expect in [
        ("no_equals", "dimension=bad", "refuse"),
        ("empty_name", "dimension=%3Dx", "refuse"),
        ("empty_header", "dimension=device%3D", "refuse"),
        ("unknown_name", "dimension=unknown%3Ddevice", "refuse"),
        ("missing_header", "dimension=age%3DAge", "refuse"),
        ("typo_header", "dimension=device%3Ddevise", "refuse"),
        ("upper_name", "dimension=DEVICE%3Ddevice", "either"),
        ("custom_name", "dimension=x_foo%3Ddevice", "either"),
        ("repeated_same", "dimension=device%3Ddevice&dimension=device%3Ddevice", "either"),
        ("equals_in_header", "dimension=device%3Da%3Db", "refuse"),
        ("many", "&".join(f"dimension=d{i}%3Dx" for i in range(500)), "refuse"),
    ]:
        yield case(
            f"http.preview.dimension.{name}",
            "POST /uploads/preview",
            "param.dimension",
            name.replace("_", " "),
            expect,  # type: ignore[arg-type]
            lambda w, q=query: preview(w, f"platform=generic&{q}"),
            group=f"upload|dimension={name}",
            follow=False,
        )
    for name, value, expect in [
        ("traversal", "../../x.csv", "handle"),
        ("windows_traversal", "..\\..\\x.csv", "handle"),
        ("absolute", "C:\\Windows\\x.csv", "handle"),
        ("reserved_con", "con", "either"),
        ("reserved_nul", "nul.csv", "either"),
        ("stream", "a:b.csv", "either"),
        ("long_300", "x" * 300 + ".csv", "either"),
        ("nul_byte", "\x00x.csv", "either"),
        ("trailing_dot", "x.csv.", "handle"),
        ("trailing_space", "x.csv ", "handle"),
        ("dotdot", "..", "either"),
        ("unicode", "広告データ.csv", "handle"),
        ("rtl", "‮vsc.csv", "handle"),
        ("empty", "", "handle"),
    ]:
        yield case(
            f"http.preview.name.{name}",
            "POST /uploads/preview",
            "param.name",
            f"name={value[:30]!r}",
            expect,  # type: ignore[arg-type]
            lambda w, v=value: preview(w, f"platform=generic&name={enc(v)}"),
            follow=False,
        )
    for name, ctype in [
        ("csv", "text/csv"),
        ("multipart", "multipart/form-data; boundary=x"),
        ("none", ""),
        ("json_with_csv_body", "application/json"),
    ]:
        yield case(
            f"http.preview.content_type.{name}",
            "POST /uploads/preview",
            "body.content_type",
            f"Content-Type {ctype!r}",
            "refuse",
            lambda w, c=ctype: w.svc.call(
                "POST",
                "/uploads/preview?platform=generic",
                body=body,
                content_type=c or None,
            ),
            follow=False,
        )
    for name, length in [
        ("declared_1gb", str(1024**3)),
        ("declared_over_cap", str(256 * 1024 * 1024 + 1)),
        ("declared_negative", "-5"),
        ("declared_word", "lots"),
        ("declared_1_exabyte", str(1024**6)),
    ]:
        yield case(
            f"http.preview.size.{name}",
            "POST /uploads/preview",
            "body.size",
            f"Content-Length {length}",
            "refuse",
            lambda w, n=length: w.svc.call(
                "POST",
                "/uploads/preview?platform=generic",
                content_type="application/octet-stream",
                length=n,
            ),
            follow=False,
        )
    yield case(
        "http.preview.size.empty_body",
        "POST /uploads/preview",
        "body.size",
        "zero-length body",
        "refuse",
        lambda w: preview(w, "platform=generic", b""),
        follow=False,
    )


def json_path_cases() -> Iterator[Case]:
    def post(fields: Callable[..., object]) -> Callable[..., Reply]:
        return lambda w: w.svc.call(
            "POST",
            "/uploads/preview",
            body=json.dumps(fields(w)).encode(),
            content_type="application/json",
            deadline=45,
        )

    def fixture(name: str, blob: bytes) -> Callable[[World], str]:
        def make(w: World) -> str:
            target = w.fixtures / name
            target.write_bytes(blob)
            return str(target)

        return make

    paths: list[tuple[str, Callable[[World], str], Expect]] = [
        ("missing_file", lambda w: str(w.fixtures / "absent.csv"), "refuse"),
        ("directory", lambda w: str(w.fixtures), "refuse"),
        ("empty_string", lambda w: "", "refuse"),
        ("nul_in_path", lambda w: str(w.fixtures / "x") + "\x00.csv", "refuse"),
        ("windows_ini", lambda w: SYSTEM_FILE, "refuse"),
        ("traversal", lambda w: str(w.fixtures) + TRAVERSAL_TAIL, "refuse"),
        ("relative", lambda w: "seed.csv", "refuse"),
        ("service_state_file", lambda w: str(w.svc.state / "service.json"), "refuse"),
        ("ledger_file", lambda w: str(w.svc.data / "ledger.duckdb"), "refuse"),
        (
            "long_path",
            lambda w: LONG_PREFIX + LONG_SEP.join(["a"] * 5000) + LONG_SEP + "x.csv",
            "refuse",
        ),
        ("device_nul", lambda w: "NUL", "refuse"),
        ("valid_file", fixture("valid.csv", seed_text(20).encode()), "handle"),
        ("empty_file", fixture("empty.csv", b""), "refuse"),
    ]
    for name, build, expect in paths:
        yield case(
            f"http.preview.path.{name}",
            "POST /uploads/preview",
            "body.path",
            f"path = {name.replace('_', ' ')}",
            expect,
            post(lambda w, b=build: {"path": b(w), "platform": "generic"}),
            follow=False,
            deadline=60,
        )
    yield replace(
        case(
            "http.preview.path.unc_dead_host",
            "POST /uploads/preview",
            "body.path",
            "path = unc dead host",
            "refuse",
            post(lambda w: {"path": "\\\\10.255.255.1\\share\\x.csv", "platform": "generic"}),
            follow=False,
            deadline=60,
        ),
        platforms=("nt",),
    )
    shapes: list[tuple[str, object, Expect]] = [
        ("path_int", {"path": 5}, "refuse"),
        ("path_null", {"path": None}, "refuse"),
        ("path_missing", {"platform": "generic"}, "refuse"),
        ("extra_field", {"path": "x", "mapping": "evil.yaml"}, "refuse"),
        ("dimensions_list", {"path": "x", "dimensions": ["a"]}, "refuse"),
        ("dimensions_int_value", {"path": "x", "dimensions": {"a": 1}}, "refuse"),
        ("platform_int", {"path": "x", "platform": 3}, "refuse"),
        ("known_at_int", {"path": "x", "known_at": 20260101}, "refuse"),
        ("known_at_future", {"path": "{valid}", "known_at": "2099-01-01"}, "refuse"),
        ("array_body", [1, 2], "refuse"),
    ]
    for name, value, expect in shapes:
        yield case(
            f"http.preview.json.{name}",
            "POST /uploads/preview",
            "body.json_shape",
            name.replace("_", " "),
            expect,
            post(
                lambda w, v=value: (
                    {**v, "path": str(w.fixtures / "valid.csv")}  # type: ignore[dict-item]
                    if isinstance(v, dict) and v.get("path") == "{valid}"
                    else v
                )
            ),
            follow=False,
        )


def commit_cases() -> Iterator[Case]:
    for name, value, expect in [
        ("empty_body", b"", "refuse"),
        ("unknown_id", json.dumps({"upload_id": "0000000000000000"}).encode(), "refuse"),
        ("id_int", json.dumps({"upload_id": 7}).encode(), "refuse"),
        ("id_null", json.dumps({"upload_id": None}).encode(), "refuse"),
        ("id_empty", json.dumps({"upload_id": ""}).encode(), "refuse"),
        ("id_long", json.dumps({"upload_id": "a" * 200000}).encode(), "refuse"),
        ("id_nul", json.dumps({"upload_id": "ab\u0000cd"}).encode(), "refuse"),
        ("extra", json.dumps({"upload_id": "x", "force": True}).encode(), "refuse"),
    ]:
        yield case(
            f"http.commit.{name}",
            "POST /uploads/commit",
            "body.upload_id",
            name.replace("_", " "),
            expect,  # type: ignore[arg-type]
            lambda w, b=value: w.svc.call(
                "POST", "/uploads/commit", body=b, content_type="application/json"
            ),
        )


def shutdown_cases() -> Iterator[Case]:
    for name, body, ctype, expect in [
        ("junk_body", b"not json at all", "application/json", "either"),
        ("wrong_type", b"{}", "text/plain", "refuse"),
        ("no_auth", b"{}", "application/json", "refuse"),
    ]:

        def run(w: World, b: bytes = body, c: str = ctype, n: str = name) -> Seen:
            svc = w.fresh_service("shut")
            if not svc.start():
                return Seen("silent", "fixture service did not start")
            reply = svc.call("POST", "/shutdown", body=b, content_type=c, auth=n != "no_auth")
            seen = seen_http(svc, reply, follow=False)
            svc.stop()
            return seen

        yield custom(
            f"http.shutdown.{name}",
            "POST /shutdown",
            "body.shutdown",
            name.replace("_", " "),
            expect,  # type: ignore[arg-type]
            run,
        )


def plain_cases() -> Iterator[Case]:
    for route in ("hello", "jobs", "uploads"):
        for name, suffix in [("query_noise", "?x=1&y=%00"), ("long_query", "?" + "z=1&" * 5000)]:
            yield case(
                f"http.{route}.{name}",
                f"GET /{route}",
                "param.unused",
                f"{route} with {name.replace('_', ' ')}",
                "handle",
                get(f"{route}{suffix}"),
            )


def stress_cases() -> Iterator[Case]:
    def burst(w: World, make: Callable[[int], Reply], count: int = 12) -> list[Reply]:
        out: list[Reply | None] = [None] * count

        def one(i: int) -> None:
            out[i] = make(i)

        threads = [threading.Thread(target=one, args=(i,)) for i in range(count)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        return [r for r in out if r is not None]

    def same_decision(w: World) -> Seen:
        rec = w.recs[2]
        replies = burst(
            w,
            lambda i: w.svc.post_json(
                "decision", {"id": rec, "verdict": "approved" if i % 2 else "rejected"}
            ),
        )
        seen = [seen_http(w.svc, r) for r in replies]
        bad = [s for s in seen if s.verdict in ("crash", "hang", "silent")]
        if bad:
            return bad[0]
        brief, failed = w.svc.settle(w.svc.get("recommendations?limit=50"))
        text = brief.body.decode("utf-8", "replace")
        if failed:
            return Seen("silent", failed)
        return Seen(
            "handled", f"{len(seen)} racing decisions all answered; final read ok: {rec in text}"
        )

    yield custom(
        "http.concurrent.decisions_same_rec",
        "POST /decision",
        "concurrency",
        "12 simultaneous approve/reject on one recommendation",
        "handle",
        same_decision,
    )

    def same_commit(w: World) -> Seen:
        svc = w.fresh_service("race")
        if not svc.start():
            return Seen("silent", "fixture service did not start")
        text = seed_text(10)
        preview = svc.call(
            "POST",
            "/uploads/preview?platform=generic&name=r.csv",
            body=text.encode(),
            content_type="application/octet-stream",
        )
        blob = preview.json()
        if not blob:
            return Seen("silent", f"fixture preview failed {preview.status}")
        upload_id = blob["data"]["upload_id"]
        expected = blob["data"]["rows"]
        replies = burst(w, lambda i: svc.post_json("uploads/commit", {"upload_id": upload_id}))
        seen = [seen_http(svc, r) for r in replies]
        bad = [s for s in seen if s.verdict in ("crash", "hang", "silent")]
        if bad:
            return bad[0]
        listing = svc.get("uploads").json() or {}
        uploads = listing.get("data", {}).get("uploads", [])
        rows = sum(u["rows"] for u in uploads)
        if len(uploads) != 1 or rows != expected:
            return Seen(
                "silent", f"{len(uploads)} upload rows, {rows} rows stored, expected {expected}"
            )
        return Seen("handled", "12 racing commits stored the rows once")

    yield custom(
        "http.concurrent.commit_same_upload",
        "POST /uploads/commit",
        "concurrency",
        "12 simultaneous commits of one upload",
        "handle",
        same_commit,
    )

    def different_uploads(w: World) -> Seen:
        svc = w.fresh_service("race")
        if not svc.start():
            return Seen("silent", "fixture service did not start")
        base = seed_text(10)

        def go(i: int) -> Reply:
            text = base.replace("c1", f"k{i}").replace("c2", f"m{i}").replace("c3", f"n{i}")
            pre = svc.call(
                "POST",
                f"/uploads/preview?platform=generic&name=u{i}.csv",
                body=text.encode(),
                content_type="application/octet-stream",
            )
            blob = pre.json()
            if not blob:
                return pre
            return svc.post_json("uploads/commit", {"upload_id": blob["data"]["upload_id"]})

        replies = burst(w, go, 8)
        seen = [seen_http(svc, r) for r in replies]
        bad = [s for s in seen if s.verdict in ("crash", "hang", "silent")]
        if bad:
            return bad[0]
        uploads = (svc.get("uploads").json() or {}).get("data", {}).get("uploads", [])
        taken = sum(1 for s in seen if s.verdict == "handled")
        evicted = sum(1 for s in seen if s.code == "409")
        if len(uploads) != taken:
            return Seen("silent", f"{taken} commits accepted, {len(uploads)} uploads stored")
        return Seen(
            "handled",
            f"{taken} of 8 parallel pairs stored, {evicted} refused with 409 (the service keeps 4 previews)",
        )

    yield custom(
        "http.concurrent.commit_different_uploads",
        "POST /uploads/commit",
        "concurrency",
        "8 parallel preview and commit pairs",
        "handle",
        different_uploads,
    )

    def read_burst(w: World) -> Seen:
        replies = burst(w, lambda i: w.svc.get("run?show=3"), 12)
        seen = [seen_http(w.svc, r) for r in replies]
        bad = [s for s in seen if s.verdict in ("crash", "hang", "silent")]
        return bad[0] if bad else Seen("handled", "12 parallel run reads answered")

    yield custom(
        "http.concurrent.run_reads",
        "GET /run",
        "concurrency",
        "12 simultaneous run reads",
        "handle",
        read_burst,
    )

    def big_valid(w: World) -> Seen:
        svc = w.fresh_service("big")
        if not svc.start():
            return Seen("silent", "fixture service did not start")
        header = b"date,campaign_id,campaign_name,impressions,clicks,spend,currency\n"
        row = b"2026-09-01,c1,Camp,100,5,2.5,USD\n"
        target = 40 * 1024 * 1024
        blocks = target // (len(row) * 4096)
        reply = svc.call(
            "POST",
            "/uploads/preview?platform=generic&name=big.csv",
            content_type="application/octet-stream",
            length=str(len(header) + blocks * len(row) * 4096),
            stream=iter([header] + [row * 4096] * blocks),
            deadline=170,
        )
        seen = seen_http(svc, reply, follow=False)
        svc.stop()
        return seen

    yield custom(
        "http.size.streamed_40mb_valid_rows",
        "POST /uploads/preview",
        "body.size",
        "40 MB of valid rows, one repeated day (generated, never on disk)",
        "either",
        big_valid,
        deadline=180,
    )


def liveness(w: World) -> Seen:
    reply = w.svc.get("hello")
    if reply.state != "ok" or reply.status != 200:
        return Seen(
            "crash", f"service stopped answering after the sweep: {reply.state} {reply.status}"
        )
    return Seen("handled", "service still answers hello")


def all_cases() -> list[Case]:
    groups = (
        date_cases,
        number_cases,
        segment_cases,
        transport_cases,
        body_headers_cases,
        decision_cases,
        upload_param_cases,
        json_path_cases,
        commit_cases,
        shutdown_cases,
        plain_cases,
        stress_cases,
    )
    out = [c for g in groups for c in g()]
    out.append(
        custom(
            "http.liveness.after_sweep",
            "transport",
            "liveness",
            "hello after all abuse",
            "handle",
            liveness,
        )
    )
    return out
