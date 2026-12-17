from __future__ import annotations

import json
import os
import re
import tempfile
from dataclasses import dataclass
from http.client import HTTPException
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

VERSION = "1.1.0"
APP_ID = "rta-passive-recorder"
POLICY_URL = "https://raw.githubusercontent.com/osjaeyoung/epicseven-rta-recorder/main/update-policy.json"
TIMEOUT = 3
MAX_BYTES = 16_384
REFRESH_SECONDS = 300


@dataclass(frozen=True)
class PolicyDecision:
    state: str
    message: str
    download_url: str
    source: str

    @property
    def allowed(self) -> bool:
        return self.state != "required"


def _version(value: str) -> tuple[int, ...]:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,6}(?:\.[0-9]{1,6}){2}", value):
        raise ValueError("잘못된 버전 번호")
    return tuple(int(part) for part in value.split("."))


def _https(value: str) -> str:
    if not isinstance(value, str) or any(c.isspace() or ord(c) < 32 or c == chr(92) for c in value):
        raise ValueError("잘못된 HTTPS 주소")
    url = urlsplit(value)
    if url.scheme != "https" or not url.hostname or url.username is not None or url.password is not None:
        raise ValueError("HTTPS 주소를 사용하세요")
    if url.port == 0:
        raise ValueError("잘못된 포트")
    return value


class _HTTPSRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, _https(newurl))


def _evaluate(data: bytes, version: str, source: str) -> PolicyDecision:
    if len(data) > MAX_BYTES:
        raise ValueError("설정 크기 초과")
    item = json.loads(data.decode("utf-8-sig"))
    if not isinstance(item, dict) or (item.get("app_id"), item.get("platform"), item.get("channel")) != (APP_ID, "windows", "stable"):
        raise ValueError("실레나 자동 기록기 Windows 안정판 설정이 아닙니다")
    minimum, latest = _version(item.get("minimum_version")), _version(item.get("latest_version"))
    if minimum > latest:
        raise ValueError("최소 버전이 최신 버전보다 높습니다")
    download = _https(item.get("download_url"))
    if download != "https://github.com/osjaeyoung/epicseven-rta-recorder/releases/latest":
        raise ValueError("공식 배포 주소를 확인하세요.")
    message = item.get("message", "")
    if not isinstance(message, str) or len(message) > 1000:
        raise ValueError("잘못된 안내 문구")
    installed = _version(version)
    if installed < minimum:
        return PolicyDecision("required", message or f"계속하려면 실레나 자동 기록기 {item['minimum_version']} 이상으로 업데이트하세요.", download, source)
    if installed < latest:
        return PolicyDecision("recommended", message or f"실레나 자동 기록기 {item['latest_version']} 버전을 사용할 수 있습니다.", download, source)
    return PolicyDecision("current", "", "", source)


def _save(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, prefix="policy-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def check_policy(*, version: str = VERSION, endpoint: str | None = None,
                 cache_path: Path | None = None) -> PolicyDecision:
    """Call in a worker. Only an explicit 'required' decision gates playback."""
    _version(version)
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    path = cache_path if cache_path is not None else base / "RtaPassiveRecorder" / "public-policy.json"
    url = endpoint if endpoint is not None else POLICY_URL
    try:
        request = Request(_https(url), headers={"Accept": "application/json", "User-Agent": f"RtaPassiveRecorder/{version}"})
        with build_opener(_HTTPSRedirect()).open(request, timeout=TIMEOUT) as response:
            data = response.read(MAX_BYTES + 1)
        decision = _evaluate(data, version, "remote")
        try:
            _save(path, data)
        except OSError:
            pass
        return decision
    except (OSError, ValueError, TypeError, UnicodeError, HTTPException, RecursionError):
        pass
    try:
        with path.open("rb") as stored:
            return _evaluate(stored.read(MAX_BYTES + 1), version, "cache")
    except (OSError, ValueError, TypeError, UnicodeError, RecursionError):
        return PolicyDecision("current", "", "", "offline")
