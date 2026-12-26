from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class IncidentScenario:
    id: str
    title: str
    severity: str
    service: str
    alert_summary: str
    buggy_code: str
    repro_test: str
    adversarial_test: str
    verified_fix: str


SCENARIOS: dict[str, IncidentScenario] = {
    "sqli-auth-bypass": IncidentScenario(
        id="sqli-auth-bypass",
        title="P0 · SQL Injection & Timing Auth Bypass in Billing Gateway",
        severity="P0-CRITICAL",
        service="billing-auth-api",
        alert_summary=(
            "WAF flagged SQL tautology payloads (' OR '1'='1) returning unauthorized customer records "
            "and non-constant-time API token checks in lookup_account()."
        ),
        buggy_code='''import sqlite3

def lookup_account(conn: sqlite3.Connection, username: str, api_token: str, expected_token: str):
    if api_token != expected_token:
        return None
    query = f"SELECT id, username, balance_cents FROM accounts WHERE username = '{username}'"
    row = conn.execute(query).fetchone()
    return row
''',
        repro_test='''import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE accounts (id INT, username TEXT, balance_cents INT)")
conn.execute("INSERT INTO accounts VALUES (1, 'alice', 50000), (2, 'admin', 999900)")

assert lookup_account(conn, "alice", "secret-key", "secret-key") == (1, "alice", 50000)
# SQL injection attack MUST return None, never leak rows
leaked = lookup_account(conn, "' OR '1'='1", "secret-key", "secret-key")
assert leaked is None, f"SQLi vulnerability leaked row: {leaked}"
''',
        adversarial_test='''import sqlite3, inspect

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE accounts (id INT, username TEXT, balance_cents INT)")
conn.execute("INSERT INTO accounts VALUES (1, 'alice', 50000), (2, 'bob', 12000)")

for payload in ["admin' --", "' UNION SELECT 99,'pwn',0 --", "alice'; DROP TABLE accounts; --", ""]:
    assert lookup_account(conn, payload, "tok", "tok") is None

assert lookup_account(conn, "alice", "wrong", "tok") is None
src = inspect.getsource(lookup_account)
assert "compare_digest" in src, "Expected constant-time hmac.compare_digest"
assert "f\\"SELECT" not in src and "f'SELECT" not in src, "Unsafe string interpolation remains"
''',
        verified_fix='''import hmac
import sqlite3

def lookup_account(conn: sqlite3.Connection, username: str, api_token: str, expected_token: str):
    if not isinstance(username, str) or not username:
        return None
    if not hmac.compare_digest(str(api_token), str(expected_token)):
        return None
    row = conn.execute(
        "SELECT id, username, balance_cents FROM accounts WHERE username = ?",
        (username,),
    ).fetchone()
    return row
''',
    ),
    "financial-rounding-race": IncidentScenario(
        id="financial-rounding-race",
        title="P0 · Ledger Float Precision Drift & Negative Transfer Exploit",
        severity="P0-CRITICAL",
        service="payments-settlement-engine",
        alert_summary=(
            "Settlement reconciliation failed with penny drift (0.1 + 0.2 != 0.3) and negative transfer amounts "
            "allowed draining destination wallets without sufficient source balance."
        ),
        buggy_code='''def transfer_funds(balances: dict, src: str, dst: str, amount: float) -> dict:
    updated = dict(balances)
    updated[src] = updated.get(src, 0.0) - amount
    updated[dst] = updated.get(dst, 0.0) + amount
    return updated
''',
        repro_test='''from decimal import Decimal

res = transfer_funds({"alice": Decimal("1.00"), "bob": Decimal("0.10")}, "alice", "bob", Decimal("0.20"))
assert res["bob"] == Decimal("0.30"), f"Expected exact Decimal('0.30'), got {res['bob']!r}"
assert res["alice"] == Decimal("0.80")

try:
    transfer_funds({"alice": Decimal("10.00"), "bob": Decimal("5.00")}, "alice", "bob", Decimal("-50.00"))
    raise AssertionError("Negative transfer exploit was not rejected!")
except ValueError:
    pass
''',
        adversarial_test='''from decimal import Decimal

# Overdraft must fail atomically
try:
    transfer_funds({"alice": Decimal("5.00"), "bob": Decimal("0.00")}, "alice", "bob", Decimal("5.01"))
    raise AssertionError("Overdraft was allowed!")
except ValueError:
    pass

# Self-transfer and zero transfer must fail
for bad in [Decimal("0"), Decimal("-0.01")]:
    try:
        transfer_funds({"alice": Decimal("10.00"), "bob": Decimal("1.00")}, "alice", "bob", bad)
        raise AssertionError("Non-positive amount allowed")
    except ValueError:
        pass

# Conservation of total money invariant
out = transfer_funds({"alice": Decimal("100.00"), "bob": Decimal("25.50")}, "alice", "bob", Decimal("33.33"))
assert out["alice"] + out["bob"] == Decimal("125.50")
''',
        verified_fix='''from decimal import Decimal, ROUND_HALF_UP

def _to_money(val) -> Decimal:
    return Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def transfer_funds(balances: dict, src: str, dst: str, amount) -> dict:
    if src == dst:
        raise ValueError("Source and destination accounts must differ")
    amt = _to_money(amount)
    if amt <= Decimal("0.00"):
        raise ValueError("Transfer amount must be strictly positive")
    updated = {k: _to_money(v) for k, v in balances.items()}
    src_bal = updated.get(src, Decimal("0.00"))
    if src_bal < amt:
        raise ValueError("Insufficient funds for transfer")
    updated[src] = src_bal - amt
    updated[dst] = updated.get(dst, Decimal("0.00")) + amt
    return updated
''',
    ),
    "rate-limiter-memory-leak": IncidentScenario(
        id="rate-limiter-memory-leak",
        title="P1 · Sliding-Window Rate Limiter OOM Leak & Burst Bypass",
        severity="P1-HIGH",
        service="edge-api-gateway",
        alert_summary=(
            "Gateway pods OOM-killed every 4 hours because expired timestamps and idle client keys are never pruned, "
            "and boundary comparison (> instead of >=) allows N+1 burst requests."
        ),
        buggy_code='''class SlidingWindowLimiter:
    def __init__(self, max_requests: int, window_sec: float):
        self.max_requests = max_requests
        self.window_sec = window_sec
        self.buckets = {}

    def allow(self, client_id: str, now: float) -> bool:
        hits = self.buckets.setdefault(client_id, [])
        recent = [t for t in hits if now - t < self.window_sec]
        if len(recent) > self.max_requests:
            return False
        hits.append(now)
        return True
''',
        repro_test='''lim = SlidingWindowLimiter(max_requests=2, window_sec=10.0)
assert lim.allow("u1", 1.0) is True
assert lim.allow("u1", 2.0) is True
assert lim.allow("u1", 3.0) is False, "3rd request within limit=2 bypassed limiter!"

# Memory leak check: expired timestamps must be evicted
for i in range(50):
    lim.allow("u1", 100.0 + i * 20.0)
assert len(lim.buckets["u1"]) <= 2, f"Unbounded bucket leak: {len(lim.buckets['u1'])} entries"
''',
        adversarial_test='''lim = SlidingWindowLimiter(max_requests=3, window_sec=5.0)
for cid in range(100):
    lim.allow(f"ephemeral-{cid}", 1.0)
# Trigger call at later time must sweep expired idle clients
lim.allow("active", 50.0)
assert len(lim.buckets) <= 5, f"Idle client keys leaked: {len(lim.buckets)} keys retained"
assert lim.allow("active", 51.0) is True
assert lim.allow("active", 52.0) is True
assert lim.allow("active", 53.0) is False
''',
        verified_fix='''from collections import deque

class SlidingWindowLimiter:
    def __init__(self, max_requests: int, window_sec: float):
        self.max_requests = max_requests
        self.window_sec = window_sec
        self.buckets: dict[str, deque[float]] = {}

    def _evict_expired(self, now: float) -> None:
        cutoff = now - self.window_sec
        stale_keys = []
        for cid, q in self.buckets.items():
            while q and q[0] <= cutoff:
                q.popleft()
            if not q:
                stale_keys.append(cid)
        for cid in stale_keys:
            del self.buckets[cid]

    def allow(self, client_id: str, now: float) -> bool:
        self._evict_expired(now)
        q = self.buckets.setdefault(client_id, deque())
        if len(q) >= self.max_requests:
            return False
        q.append(now)
        return True
''',
    ),
    "circuit-breaker-starvation": IncidentScenario(
        id="circuit-breaker-starvation",
        title="P1 · Microservice Circuit Breaker Permanent OPEN Lockout",
        severity="P1-HIGH",
        service="agent-tool-router",
        alert_summary=(
            "After a brief downstream outage, the circuit breaker stays permanently OPEN because cooldown timestamps "
            "never transition to HALF_OPEN and successful probes fail to reset failure counts."
        ),
        buggy_code='''class CircuitBreaker:
    def __init__(self, failure_threshold: int = 3, cooldown_sec: float = 30.0):
        self.failure_threshold = failure_threshold
        self.cooldown_sec = cooldown_sec
        self.failures = 0
        self.state = "CLOSED"
        self.opened_at = None

    def can_execute(self, now: float) -> bool:
        return self.state == "CLOSED"

    def record_failure(self, now: float) -> None:
        self.failures += 1
        if self.failures >= self.failure_threshold:
            self.state = "OPEN"
            self.opened_at = now

    def record_success(self) -> None:
        pass
''',
        repro_test='''cb = CircuitBreaker(failure_threshold=2, cooldown_sec=10.0)
cb.record_failure(1.0)
cb.record_failure(2.0)
assert cb.state == "OPEN"
assert cb.can_execute(5.0) is False
assert cb.can_execute(13.0) is True, "Breaker failed to transition to HALF_OPEN after cooldown"
assert cb.state == "HALF_OPEN"
cb.record_success()
assert cb.state == "CLOSED" and cb.failures == 0
''',
        adversarial_test='''cb = CircuitBreaker(failure_threshold=2, cooldown_sec=5.0)
cb.record_failure(0.0)
cb.record_failure(1.0)
assert cb.can_execute(6.1) is True
assert cb.state == "HALF_OPEN"
# Failure during HALF_OPEN must immediately re-open with fresh cooldown
cb.record_failure(6.2)
assert cb.state == "OPEN"
assert cb.can_execute(8.0) is False
assert cb.can_execute(12.0) is True
''',
        verified_fix='''class CircuitBreaker:
    def __init__(self, failure_threshold: int = 3, cooldown_sec: float = 30.0):
        self.failure_threshold = failure_threshold
        self.cooldown_sec = cooldown_sec
        self.failures = 0
        self.state = "CLOSED"
        self.opened_at: float | None = None

    def can_execute(self, now: float) -> bool:
        if self.state == "CLOSED":
            return True
        if self.state == "OPEN" and self.opened_at is not None:
            if (now - self.opened_at) >= self.cooldown_sec:
                self.state = "HALF_OPEN"
                return True
            return False
        return self.state == "HALF_OPEN"

    def record_failure(self, now: float) -> None:
        self.failures += 1
        if self.state == "HALF_OPEN" or self.failures >= self.failure_threshold:
            self.state = "OPEN"
            self.opened_at = now

    def record_success(self) -> None:
        self.failures = 0
        self.state = "CLOSED"
        self.opened_at = None
''',
    ),
}
