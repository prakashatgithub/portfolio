"""Google Authenticator (RFC 6238 TOTP) verification with replay protection."""
from __future__ import annotations

import io
import threading
import time

import pyotp


class TotpVerifier:
    """Verifies 6-digit codes; each accepted time-step can only be used once."""

    def __init__(self, secret: str, valid_window: int = 1, clock=time.time):
        self._totp = pyotp.TOTP(secret) if secret else None
        self._valid_window = valid_window
        self._clock = clock
        self._last_used_step = -1
        self._lock = threading.Lock()

    @property
    def configured(self) -> bool:
        return self._totp is not None

    def verify(self, code: str) -> bool:
        if not self._totp:
            return False
        code = (code or "").strip().replace(" ", "")
        if not (code.isdigit() and len(code) == 6):
            return False
        now = self._clock()
        interval = self._totp.interval
        current_step = int(now // interval)
        for offset in range(-self._valid_window, self._valid_window + 1):
            step = current_step + offset
            if self._totp.at(step * interval) == code:
                with self._lock:
                    if step <= self._last_used_step:
                        return False  # replayed or older code
                    self._last_used_step = step
                return True
        return False


def new_secret() -> str:
    return pyotp.random_base32()


def provisioning_uri(secret: str, account: str, issuer: str) -> str:
    return pyotp.TOTP(secret).provisioning_uri(name=account, issuer_name=issuer)


def qr_png(data: str) -> bytes:
    import qrcode

    img = qrcode.make(data)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
