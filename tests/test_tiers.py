from pathlib import Path

import pytest
import yaml
from yasubuy.tiers import RuleError, evaluate_tier

ROOT = Path(__file__).resolve().parents[1]
RULES = yaml.safe_load((ROOT / "rules/tiers.yaml").read_text(encoding="utf-8"))
CASES = yaml.safe_load((ROOT / "rules/cases.yaml").read_text(encoding="utf-8"))["cases"]


def test_exclusion_is_checked_before_l1():
    r = evaluate_tier(
        RULES, "listing", {"escrow": True, "seller_review_count": 300, "off_platform_request": True}
    )
    assert r.tier == "L4"


def test_falls_through_to_otherwise():
    r = evaluate_tier(
        RULES,
        "store",
        {"domain_age_years": 3, "payee_type": "corporate", "external_verdict": "no_warning"},
    )
    assert r.tier == "L3"
    assert r.l4_rule is None


def test_unverified_signal_does_not_match_store():
    r = evaluate_tier(
        RULES,
        "store",
        {
            "domain_age_years": 15,
            "payee_type": "corporate",
            "payment_methods": "card_or_cod_or_postpay",
        },
    )
    assert r.tier == "L3"


def test_unverified_signal_does_not_match_listing():
    r = evaluate_tier(RULES, "listing", {"escrow": True, "seller_review_count": 152})
    assert r.tier == "L3"


def test_l4_returns_matched_rule():
    r = evaluate_tier(
        RULES, "store", {"payment_methods": "bank_transfer_only", "payee_type": "individual"}
    )
    assert r.tier == "L4"
    assert r.l4_rule == {
        "id": "bank_only_personal_payee",
        "label": "銀行振込のみで、支払先が個人名か別名義",
    }


def test_threshold_is_resolved_by_name():
    r = evaluate_tier(
        RULES,
        "store",
        {"domain_age_years": 7, "payee_type": "corporate", "external_verdict": "no_warning"},
    )
    assert r.tier == "L2"


def _rules_with(condition):
    return {
        "signals": {"known": {"target": "store", "strength": "strong"}},
        "thresholds": {},
        "tiers": {"store": {"order": ["L1", "L3"], "L1": condition, "L3": {"otherwise": True}}},
    }


def test_undefined_signal_is_an_error():
    with pytest.raises(RuleError):
        evaluate_tier(
            _rules_with({"signal": "unknown_signal", "eq": True}), "store", {"unknown_signal": True}
        )


def test_undefined_threshold_is_an_error():
    with pytest.raises(RuleError):
        evaluate_tier(
            _rules_with({"signal": "known", "gte": "no_such_threshold"}), "store", {"known": 3}
        )


def test_undefined_operator_is_an_error():
    with pytest.raises(RuleError):
        evaluate_tier(_rules_with({"signal": "known", "between": [1, 2]}), "store", {"known": 1})


def test_unknown_target_is_an_error():
    with pytest.raises(RuleError):
        evaluate_tier(RULES, "warehouse", {})


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_repository_cases_match_rules(case):
    assert evaluate_tier(RULES, case["target"], case["signals"]).tier == case["expect"]


def test_listing_l1_needs_good_review_rate():
    base = {"escrow": True, "seller_review_count": 152, "off_platform_request": False}
    assert evaluate_tier(RULES, "listing", {**base, "seller_good_review_rate": 0.95}).tier == "L1"
    assert evaluate_tier(RULES, "listing", {**base, "seller_good_review_rate": 0.94}).tier == "L2"
    assert evaluate_tier(RULES, "listing", base).tier == "L2"


def test_listing_l1_with_recent_100_rate():
    """直近 100 件の割合を使うサイト（メルカリ）でも、割合 1.00 なら L1（D-0062）。"""
    sig = {"escrow": True, "seller_review_count": 476, "seller_good_review_rate": 1.0,
           "off_platform_request": False}
    assert evaluate_tier(RULES, "listing", sig).tier == "L1"


@pytest.mark.parametrize("count, rate", [(3175, 1.0), (115, 0.98)])
def test_listing_l1_with_count_denominator(count, rate):
    """ヤフオクの件数（D-0064）・Yahoo!フリマの「すべて」（D-0066）を分母にした割合でも L1。"""
    sig = {"escrow": True, "seller_review_count": count, "seller_good_review_rate": rate,
           "off_platform_request": False}
    assert evaluate_tier(RULES, "listing", sig).tier == "L1"
