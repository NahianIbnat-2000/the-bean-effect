"""Policy decision layer.

``evaluate`` answers one question: may this operation run on data of this
(source, data_category) right now? It never raises for unknown inputs; unknown
sources, categories and operations return BLOCK. Callers must check
``decision.permitted`` before acting, or use ``enforce`` to raise.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Optional

from compliance.registry import Registry


class Verdict(str, Enum):
    ALLOW = "allow"
    ALLOW_UNTIL = "allow_until"
    BLOCK = "block"
    REQUIRE_PERMISSION = "require_permission"
    REQUIRE_REVIEW = "require_review"


@dataclass(frozen=True)
class Decision:
    verdict: Verdict
    source_id: str
    data_category: str
    operation: str
    reason: str
    policy_url: Optional[str] = None
    policy_version: Optional[str] = None
    registry_version: Optional[str] = None
    expires_at: Optional[str] = None

    @property
    def permitted(self) -> bool:
        return self.verdict in (Verdict.ALLOW, Verdict.ALLOW_UNTIL)

    def to_dict(self) -> dict:
        d = self.__dict__.copy()
        d["verdict"] = self.verdict.value
        d["permitted"] = self.permitted
        return d


class PolicyViolation(RuntimeError):
    def __init__(self, decision: Decision):
        super().__init__(f"{decision.operation} on {decision.source_id}.{decision.data_category}: "
                         f"{decision.verdict.value} ({decision.reason})")
        self.decision = decision


def evaluate(registry: Registry, source_id: str, data_category: str, operation: str,
             now: Optional[datetime] = None) -> Decision:
    now = now or datetime.now(timezone.utc)
    base = dict(source_id=source_id, data_category=data_category, operation=operation,
                registry_version=registry.version)

    if not registry.has(source_id):
        return Decision(Verdict.BLOCK, reason="unknown source: default deny", **base)
    if not registry.has(source_id, data_category):
        return Decision(Verdict.BLOCK, reason="unknown data category: default deny", **base)

    pol = registry.category(source_id, data_category)
    base.update(policy_url=pol.policy_url, policy_version=pol.policy_version)
    rule = pol.operations.get(operation)
    if rule is None:
        return Decision(Verdict.BLOCK, reason="operation not listed: default deny", **base)

    if rule == "block":
        return Decision(Verdict.BLOCK, reason="blocked by source policy", **base)

    if rule == "require_permission":
        missing = [d for d in pol.approval_dependencies if not registry.approval_granted(d)]
        if missing or not pol.approval_dependencies:
            return Decision(Verdict.REQUIRE_PERMISSION,
                            reason=f"missing approvals: {missing or ['<none declared>']}", **base)
        # all approvals granted -> fall through as allow_until if retention is limited
        rule = "allow_until" if pol.max_days else "allow"

    if rule == "require_review":
        if registry.review_signed(source_id, data_category, operation):
            rule = "allow_until" if pol.max_days else "allow"
        else:
            return Decision(Verdict.REQUIRE_REVIEW, reason="manual review not recorded", **base)

    if rule == "allow_until":
        if not pol.max_days:
            return Decision(Verdict.BLOCK, reason="allow_until without max_days: misconfigured", **base)
        exp = (now + timedelta(days=pol.max_days)).isoformat()
        return Decision(Verdict.ALLOW_UNTIL, reason=f"retain at most {pol.max_days} days",
                        expires_at=exp, **base)

    if rule == "allow":
        if pol.max_days:
            exp = (now + timedelta(days=pol.max_days)).isoformat()
            return Decision(Verdict.ALLOW_UNTIL, reason=f"retain at most {pol.max_days} days",
                            expires_at=exp, **base)
        return Decision(Verdict.ALLOW, reason="permitted by source policy", **base)

    return Decision(Verdict.BLOCK, reason=f"unrecognised rule {rule!r}: default deny", **base)


def enforce(registry: Registry, source_id: str, data_category: str, operation: str,
            now: Optional[datetime] = None) -> Decision:
    d = evaluate(registry, source_id, data_category, operation, now)
    if not d.permitted:
        raise PolicyViolation(d)
    return d
