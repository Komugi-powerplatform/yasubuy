"""段の判定（spec/tiers.md・rules/tiers.yaml）。

確かめられなかった信号（signals に無いもの）を使う条件は、比べ方にかかわらず当たらない。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

OPERATORS = ("eq", "in", "gte")


class RuleError(Exception):
    """規則そのものの誤り（未定義の信号・しきい値・比べ方・対象）。"""


@dataclass(frozen=True)
class TierResult:
    tier: str
    l4_rule: dict | None = None


def evaluate_tier(rules: dict, target: str, signals: dict) -> TierResult:
    tiers = rules.get("tiers", {})
    if target not in tiers:
        raise RuleError(f"対象 {target!r} の段の規則がない")
    spec = tiers[target]
    for tier in spec["order"]:
        cond = spec[tier]
        if tier == "L4":
            for rule in cond.get("any", []):
                if _match(rules, rule, signals):
                    return TierResult("L4", {"id": rule.get("id"), "label": rule.get("label")})
            continue
        if _match(rules, cond, signals):
            return TierResult(tier)
    raise RuleError(f"対象 {target!r} の規則に otherwise の段がない")


def _match(rules: dict, cond: dict, signals: dict) -> bool:
    if cond.get("otherwise"):
        return True
    if "all" in cond:
        return all(_match(rules, c, signals) for c in cond["all"])
    if "any" in cond:
        return any(_match(rules, c, signals) for c in cond["any"])
    name = cond.get("signal")
    if name not in rules.get("signals", {}):
        raise RuleError(f"未定義の信号 {name!r}")
    ops = [op for op in cond if op not in ("signal", "id", "label")]
    if len(ops) != 1 or ops[0] not in OPERATORS:
        raise RuleError(
            f"信号 {name!r} の比べ方 {ops} は使えない（使えるのは {', '.join(OPERATORS)}）"
        )
    op = ops[0]
    expected = _resolve(rules, op, cond[op])
    if name not in signals:
        return False
    value = signals[name]
    if op == "eq":
        return value == expected
    if op == "in":
        return value in expected
    return value >= expected


def _resolve(rules: dict, op: str, value: Any) -> Any:
    if op != "gte" or not isinstance(value, str):
        return value
    thresholds = rules.get("thresholds", {})
    if value not in thresholds:
        raise RuleError(f"未定義のしきい値 {value!r}")
    return thresholds[value]["value"]
