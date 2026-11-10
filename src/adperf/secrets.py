"""API tokens kept out of the repo and out of `.env`.

A token is read from the environment variable first (`ADPERF_<NAME>`), then from the
OS credential store through `keyring`: Windows Credential Manager, macOS Keychain, or the
Secret Service on Linux. Nothing here writes a token to disk in plain text.
"""

from __future__ import annotations

import os
from typing import Literal

SERVICE = "adperf"
SECRETS: dict[str, str] = {
    "meta-token": "Meta Graph API access token for the Ad Library (ads_archive).",
}
Name = Literal["meta-token"]


class SecretError(RuntimeError):
    pass


def _env_var(name: str) -> str:
    return "ADPERF_" + name.upper().replace("-", "_")


def _keyring():
    try:
        import keyring
    except ImportError as exc:
        raise SecretError("keyring is not installed: pip install 'adperf[secrets]'") from exc
    return keyring


def _check(name: str) -> None:
    if name not in SECRETS:
        raise SecretError(f"unknown secret {name!r}; known: {sorted(SECRETS)}")


def get_secret(name: str) -> str | None:
    _check(name)
    if value := os.environ.get(_env_var(name)):
        return value
    try:
        return _keyring().get_password(SERVICE, name)
    except SecretError:
        return None


def require_secret(name: str) -> str:
    value = get_secret(name)
    if not value:
        raise SecretError(f"no {name} set. Run `adperf secret set {name}` or set {_env_var(name)}.")
    return value


def set_secret(name: str, value: str) -> None:
    _check(name)
    value = value.strip()
    if not value:
        raise SecretError("empty value")
    _keyring().set_password(SERVICE, name, value)


def delete_secret(name: str) -> bool:
    _check(name)
    kr = _keyring()
    try:
        kr.delete_password(SERVICE, name)
    except kr.errors.PasswordDeleteError:
        return False
    return True


def describe(name: str) -> str:
    """Where a secret would come from, without revealing it."""
    _check(name)
    if os.environ.get(_env_var(name)):
        return f"set via {_env_var(name)}"
    try:
        stored = _keyring().get_password(SERVICE, name)
    except SecretError as exc:
        return str(exc)
    if not stored:
        return "not set"
    return f"set in the OS credential store (ends …{stored[-4:]})"
