import time

import pyotp

from core.access_codes import ALPHABET, CODE_LENGTH, AccessCodeStore, generate_code
from core.client import resolve_ip
from core.lockout import LockoutManager
from core.totp import TotpVerifier
from core.usage import UsageGuard


class FakeClock:
    def __init__(self, t=1_700_000_000.0):
        self.t = t

    def __call__(self):
        return self.t


def test_lockout_after_three_failures_then_expires():
    clock = FakeClock()
    lock = LockoutManager(3, 300, clock=clock)
    assert lock.register_failure("ip:1", "session:a") == 2
    assert lock.register_failure("ip:1", "session:a") == 1
    assert lock.register_failure("ip:1", "session:a") == 0
    assert lock.is_blocked("ip:1")
    assert lock.is_blocked("session:a")
    assert lock.is_blocked("ip:1", "session:other")  # same IP, new session: still blocked
    clock.t += 301
    assert not lock.is_blocked("ip:1", "session:a")


def test_lockout_success_resets_counter():
    lock = LockoutManager(3, 300, clock=FakeClock())
    lock.register_failure("k")
    lock.register_failure("k")
    lock.register_success("k")
    assert lock.register_failure("k") == 2


def test_admin_unblock():
    lock = LockoutManager(1, 300, clock=FakeClock())
    lock.register_failure("ip:9")
    assert "ip:9" in lock.blocked()
    lock.unblock("ip:9")
    assert not lock.is_blocked("ip:9")


def test_totp_accepts_current_code_once():
    secret = pyotp.random_base32()
    clock = FakeClock()
    v = TotpVerifier(secret, clock=clock)
    code = pyotp.TOTP(secret).at(clock.t)
    assert v.verify(code)
    assert not v.verify(code), "a used code must not be replayable"
    clock.t += 30
    assert v.verify(pyotp.TOTP(secret).at(clock.t))


def test_totp_rejects_garbage_and_unconfigured():
    assert not TotpVerifier("").verify("123456")
    v = TotpVerifier(pyotp.random_base32())
    assert not v.verify("abc")
    assert not v.verify("12345")


def test_access_code_shape():
    code = generate_code()
    assert len(code) == CODE_LENGTH == 16
    assert all(c in ALPHABET for c in code)


def test_access_code_lifecycle(tmp_path):
    path = tmp_path / "codes.json"
    store = AccessCodeStore(path)
    plain, rec = store.create("Acme recruiter", days=14, token_budget=1000)
    assert plain not in path.read_text(), "plain codes must never be stored"
    assert store.redeem(plain.lower()).id == rec.id  # case-insensitive
    assert store.redeem("X" * 16) is None
    store.record_tokens(rec.id, 1200)
    assert store.get(rec.id).budget_left == 0
    # persisted across restarts
    again = AccessCodeStore(path)
    assert again.get(rec.id).uses == 1
    again.revoke(rec.id)
    assert again.redeem(plain) is None


def test_access_code_expiry(tmp_path):
    store = AccessCodeStore(tmp_path / "c.json")
    plain, rec = store.create("x", days=1)
    rec.expires_at = time.time() - 1
    assert store.redeem(plain) is None


def test_resolve_ip_prefers_cloudflare_header():
    h = {"CF-Connecting-IP": "203.0.113.7", "X-Forwarded-For": "198.51.100.1, 10.0.0.1"}
    assert resolve_ip(h, "10.0.0.2", True) == "203.0.113.7"
    assert resolve_ip({"X-Forwarded-For": "198.51.100.1, 10.0.0.1"}, "10.0.0.2", True) == "198.51.100.1"
    assert resolve_ip(h, "10.0.0.2", False) == "10.0.0.2"
    assert resolve_ip({"CF-Connecting-IP": "not-an-ip"}, None, True) == "unknown"


def test_usage_guard_rate_limit_and_budget():
    clock = FakeClock()
    g = UsageGuard(calls_per_ip_per_hour=2, daily_token_budget=1000, daily_cost_budget=100, clock=clock)
    assert g.check("1.1.1.1", "p") is None
    g.record("1.1.1.1", "p", "claude-opus-5-5", 10, 10)
    g.record("1.1.1.1", "p", "claude-opus-5-5", 10, 10)
    assert "hourly limit" in g.check("1.1.1.1", "p")
    assert g.check("2.2.2.2", "p") is None
    clock.t += 3601
    assert g.check("1.1.1.1", "p") is None
    g.record("3.3.3.3", "p", "claude-opus-5-5", 1000, 0)
    assert "budget" in g.check("4.4.4.4", "p")
    g.demos_enabled = False
    assert "paused" in g.check("4.4.4.4", "p")
