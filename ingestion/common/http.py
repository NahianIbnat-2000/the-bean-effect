"""Polite HTTP client shared by all open-data connectors.

Design rules
------------
* Every request carries an identifying User-Agent (required by Wikimedia).
* Requests are sequential: one in flight at a time per client.
* HTTP 429 / 503 trigger exponential backoff that honours Retry-After.
* Every attempt is recorded as a ``RequestRecord`` so the caller can write an
  ingestion audit log. Response bodies are NOT stored in the audit record.
"""
from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Callable, Optional

import requests

DEFAULT_USER_AGENT = (
    "TheBeanEffect/0.1 (independent research project; "
    "https://github.com/nahianibnat-2000) python-requests"
)
RETRY_STATUSES = {429, 500, 502, 503, 504}


@dataclass
class RequestRecord:
    url: str
    status: Optional[int]
    attempt: int
    started_at: str
    duration_s: float
    bytes: int
    sha256: Optional[str]
    error: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class FetchResult:
    url: str
    status: Optional[int]
    body: Optional[bytes]
    records: list[RequestRecord] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.status == 200 and self.body is not None


class PoliteClient:
    def __init__(
        self,
        user_agent: str = DEFAULT_USER_AGENT,
        min_interval_s: float = 1.0,
        max_attempts: int = 5,
        base_backoff_s: float = 30.0,
        max_backoff_s: float = 600.0,
        timeout_s: float = 30.0,
        session: Optional[requests.Session] = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.user_agent = user_agent
        self.min_interval_s = min_interval_s
        self.max_attempts = max_attempts
        self.base_backoff_s = base_backoff_s
        self.max_backoff_s = max_backoff_s
        self.timeout_s = timeout_s
        self.session = session or requests.Session()
        self.session.headers.update({"User-Agent": user_agent, "Accept-Encoding": "gzip"})
        self._sleep = sleep
        self._clock = clock
        self._last_request: Optional[float] = None

    def _throttle(self) -> None:
        if self._last_request is None:
            return
        wait = self.min_interval_s - (self._clock() - self._last_request)
        if wait > 0:
            self._sleep(wait)

    def _backoff(self, attempt: int, retry_after: Optional[str]) -> float:
        if retry_after:
            try:
                return min(float(retry_after), self.max_backoff_s)
            except ValueError:
                pass
        return min(self.base_backoff_s * (2 ** (attempt - 1)), self.max_backoff_s)

    def get(self, url: str, params: Optional[dict] = None) -> FetchResult:
        records: list[RequestRecord] = []
        for attempt in range(1, self.max_attempts + 1):
            self._throttle()
            started = datetime.now(timezone.utc).isoformat()
            t0 = self._clock()
            try:
                resp = self.session.get(url, params=params, timeout=self.timeout_s)
                self._last_request = self._clock()
                body = resp.content
                rec = RequestRecord(
                    url=resp.url, status=resp.status_code, attempt=attempt,
                    started_at=started, duration_s=round(self._clock() - t0, 3),
                    bytes=len(body), sha256=hashlib.sha256(body).hexdigest(),
                )
                records.append(rec)
                if resp.status_code in RETRY_STATUSES and attempt < self.max_attempts:
                    self._sleep(self._backoff(attempt, resp.headers.get("Retry-After")))
                    continue
                return FetchResult(url=resp.url, status=resp.status_code, body=body, records=records)
            except requests.RequestException as exc:  # network-level failure
                self._last_request = self._clock()
                records.append(RequestRecord(
                    url=url, status=None, attempt=attempt, started_at=started,
                    duration_s=round(self._clock() - t0, 3), bytes=0, sha256=None,
                    error=type(exc).__name__,
                ))
                if attempt < self.max_attempts:
                    self._sleep(self._backoff(attempt, None))
                    continue
                return FetchResult(url=url, status=None, body=None, records=records)
        return FetchResult(url=url, status=None, body=None, records=records)  # pragma: no cover
