"""Recruiter access codes: 16-character alphanumeric codes that unlock live demos.

Only a SHA-256 hash of each code is stored, so the codes file is not a secret.
The plain code is shown once, when the admin creates it.
"""
from __future__ import annotations

import hashlib
import json
import secrets
import threading
import time
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path

# Uppercase letters and digits without look-alikes (0/O, 1/I/L) so codes survive email and phones.
ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
CODE_LENGTH = 16


def generate_code() -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(CODE_LENGTH))


def normalize(code: str) -> str:
    return "".join(ch for ch in (code or "").upper() if ch.isalnum())


def _hash(code: str) -> str:
    return hashlib.sha256(normalize(code).encode()).hexdigest()


@dataclass
class AccessCode:
    id: str
    label: str
    code_hash: str
    hint: str  # last 4 characters, to tell codes apart in the console
    created_at: float
    expires_at: float
    token_budget: int  # 0 = no per-code cap
    tokens_used: int = 0
    uses: int = 0
    last_used_at: float = 0.0
    revoked: bool = False

    @property
    def expired(self) -> bool:
        return time.time() >= self.expires_at

    @property
    def active(self) -> bool:
        return not self.revoked and not self.expired

    @property
    def budget_left(self) -> int | None:
        return None if self.token_budget <= 0 else max(0, self.token_budget - self.tokens_used)


class AccessCodeStore:
    def __init__(self, path: Path | None = None):
        self._path = path
        self._lock = threading.Lock()
        self._codes: dict[str, AccessCode] = {}
        self._load()

    # ---- persistence -------------------------------------------------------
    def _load(self) -> None:
        if not self._path or not self._path.exists():
            return
        try:
            data = json.loads(self._path.read_text())
            self._codes = {c["id"]: AccessCode(**c) for c in data}
        except (OSError, ValueError, TypeError):
            self._codes = {}

    def _save(self) -> None:
        if not self._path:
            return
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self._path.with_suffix(".tmp")
            tmp.write_text(json.dumps([asdict(c) for c in self._codes.values()], indent=2))
            tmp.replace(self._path)
        except OSError:
            pass  # read-only filesystem: keep working in memory

    # ---- admin operations --------------------------------------------------
    def create(self, label: str, days: int, token_budget: int = 0) -> tuple[str, AccessCode]:
        plain = generate_code()
        now = time.time()
        rec = AccessCode(
            id=uuid.uuid4().hex[:12],
            label=label.strip() or "Unlabelled",
            code_hash=_hash(plain),
            hint=plain[-4:],
            created_at=now,
            expires_at=now + max(1, days) * 86400,
            token_budget=max(0, token_budget),
        )
        with self._lock:
            self._codes[rec.id] = rec
            self._save()
        return plain, rec

    def revoke(self, code_id: str) -> None:
        with self._lock:
            if code_id in self._codes:
                self._codes[code_id].revoked = True
                self._save()

    def delete(self, code_id: str) -> None:
        with self._lock:
            self._codes.pop(code_id, None)
            self._save()

    def all(self) -> list[AccessCode]:
        with self._lock:
            return sorted(self._codes.values(), key=lambda c: c.created_at, reverse=True)

    def get(self, code_id: str) -> AccessCode | None:
        return self._codes.get(code_id)

    # ---- visitor operations ------------------------------------------------
    def redeem(self, code: str) -> AccessCode | None:
        """Return the active code record for a valid code, else None."""
        if len(normalize(code)) != CODE_LENGTH:
            return None
        digest = _hash(code)
        with self._lock:
            for rec in self._codes.values():
                if secrets.compare_digest(rec.code_hash, digest) and rec.active:
                    rec.uses += 1
                    rec.last_used_at = time.time()
                    self._save()
                    return rec
        return None

    def record_tokens(self, code_id: str, tokens: int) -> None:
        with self._lock:
            rec = self._codes.get(code_id)
            if rec:
                rec.tokens_used += tokens
                self._save()
