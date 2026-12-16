"""HTTP client for the EIKON LogicBuilder REST API."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any
from urllib.parse import quote

import httpx


class EikonApiError(RuntimeError):
    """A non-2xx response or a transport failure from the EIKON API."""

    def __init__(
        self,
        message: str,
        *,
        status: int | None = None,
        code: str | None = None,
        details: Any = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.details = details


def _error_from_response(
    response: httpx.Response, method: str, path: str
) -> EikonApiError:
    code = None
    details = None
    message = response.text
    try:
        payload = response.json()
        error = payload.get("error", payload) if isinstance(payload, dict) else payload
        if isinstance(error, dict):
            code = error.get("code")
            details = error.get("details")
            message = error.get("message") or message
        elif isinstance(error, str):
            message = error
    except ValueError:
        pass
    return EikonApiError(
        f"EIKON API {method} {path} failed ({response.status_code}): {message}",
        status=response.status_code,
        code=code,
        details=details,
    )


def _read_handshake(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise EikonApiError(
            f"EIKON API handshake not found at {path}. "
            "Run eikon-rest-server.logic-script inside EIKON with the EIKON API "
            "script plugin, or set EIKON_HANDSHAKE / EIKON_API_URL+EIKON_API_TOKEN."
        )
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise EikonApiError(f"Could not read EIKON API handshake {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise EikonApiError(f"EIKON API handshake {path} must be a JSON object")
    return data


def _handshake_host(raw_host: Any) -> str:
    host = str(raw_host or "127.0.0.1").strip() or "127.0.0.1"
    if host in {"0.0.0.0", "::", "[::]"}:
        host = "127.0.0.1"
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"
    return host


def default_handshake_path() -> Path:
    explicit = os.environ.get("EIKON_HANDSHAKE")
    if explicit:
        return Path(explicit).expanduser()
    api_home = os.environ.get("EIKON_API_HOME")
    if api_home:
        return Path(api_home).expanduser() / "handshake.json"
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        return Path(local_app_data) / "EikonRestApi" / "handshake.json"
    # Match the server's fallback: user.home/EikonRestApi.
    return Path.home() / "EikonRestApi" / "handshake.json"


class EikonClient:
    """Talks to the loopback server started by eikon-rest-server.logic-script.

    If EIKON_API_URL and EIKON_API_TOKEN are set, they take precedence over the
    handshake file. Otherwise the handshake file is re-read for every request,
    so restarting the EIKON server needs no wrapper restart.
    """

    def __init__(
        self,
        *,
        handshake_path: Path | None = None,
        base_url: str | None = None,
        token: str | None = None,
        timeout: float = 180.0,
    ) -> None:
        self._handshake_path = Path(handshake_path).expanduser() if handshake_path else None
        self._base_url = base_url or os.environ.get("EIKON_API_URL")
        self._token = token or os.environ.get("EIKON_API_TOKEN")
        self._timeout = timeout
        self._client = httpx.Client(
            timeout=timeout,
            trust_env=False,
            headers={"Accept": "application/json"},
        )

    def close(self) -> None:
        self._client.close()

    def _handshake(self) -> Path:
        return self._handshake_path or default_handshake_path()

    def _discover(self) -> tuple[str, str]:
        if self._base_url or self._token:
            if not (self._base_url and self._token):
                raise EikonApiError(
                    "Set both EIKON_API_URL and EIKON_API_TOKEN, or neither; "
                    "partial overrides would mix discovery sources."
                )
            return self._base_url.rstrip("/"), self._token

        path = self._handshake()
        data = _read_handshake(path)

        port = data.get("port")
        token = data.get("token")
        if port is None or port == "" or token is None or token == "":
            raise EikonApiError(f"EIKON API handshake {path} is missing port or token")
        if isinstance(port, bool):
            raise EikonApiError(f"EIKON API handshake {path} has invalid port: {port!r}")
        if isinstance(port, float) and not port.is_integer():
            raise EikonApiError(f"EIKON API handshake {path} has invalid port: {port!r}")
        try:
            port_number = int(port)
        except (TypeError, ValueError) as exc:
            raise EikonApiError(
                f"EIKON API handshake {path} has invalid port: {port!r}"
            ) from exc
        if not 1 <= port_number <= 65535:
            raise EikonApiError(
                f"EIKON API handshake {path} has out-of-range port: {port_number}"
            )
        if not isinstance(token, str) or not token.strip():
            raise EikonApiError(f"EIKON API handshake {path} has an invalid token")
        base_url = self._base_url or f"http://{_handshake_host(data.get('host'))}:{port_number}"
        return base_url.rstrip("/"), self._token or token

    def request(
        self,
        method: str,
        path: str,
        *,
        json_body: Any = None,
        timeout: float | None = None,
    ) -> httpx.Response:
        base_url, token = self._discover()
        headers = {"Authorization": f"Bearer {token}"}
        try:
            response = self._client.request(
                method,
                f"{base_url}{path}",
                json=json_body,
                headers=headers,
                timeout=self._timeout if timeout is None else timeout,
            )
        except httpx.TimeoutException as exc:
            raise EikonApiError(
                f"Timed out waiting for the EIKON API at {base_url}: {exc}. "
                "The action may still complete; check state before retrying."
            ) from exc
        except httpx.HTTPError as exc:
            raise EikonApiError(
                f"Could not reach the EIKON API at {base_url}: {exc}. "
                "Is EIKON running and the REST server script active?"
            ) from exc

        if response.status_code >= 400:
            raise _error_from_response(response, method, path)
        return response

    def json(self, method: str, path: str, *, json_body: Any = None) -> dict[str, Any]:
        response = self.request(method, path, json_body=json_body)
        try:
            value = response.json()
        except ValueError as exc:
            raise EikonApiError(f"EIKON API returned non-JSON for {method} {path}") from exc
        if not isinstance(value, dict):
            return {"result": value}
        return value

    def text(self, path: str) -> str:
        return self.request("GET", path).text

    def png(self, path: str, *, timeout: float | None = None) -> bytes:
        response = self.request("GET", path, timeout=timeout)
        content_type = response.headers.get("Content-Type", "")
        if not content_type.startswith("image/"):
            raise EikonApiError(
                f"EIKON API did not return an image for {path}: {content_type or 'unknown'}"
            )
        return response.content


def quote_id(value: str) -> str:
    text = str(value)
    if text == ".":
        return "%2E"
    if text == "..":
        return "%2E%2E"
    return quote(text, safe="")


def encode_scope(scope: str | None) -> str:
    value = str(scope or "").strip()
    if not value or value.lower() == "root":
        return "root"
    if value.lower() == "active":
        return "active"
    parts = value.split("/")
    if parts[0].strip().lower() != "root" or len(parts) < 2 or any(
        not part.strip() for part in parts[1:]
    ):
        raise ValueError(
            "scope must be 'root', 'active', or 'root/<microblock-id>"
            f"[/<embedded-microblock-id>...]', got {scope!r}"
        )
    return "root/" + "/".join(quote(part.strip(), safe="") for part in parts[1:])
