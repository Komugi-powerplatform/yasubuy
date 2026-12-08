"""候補の行の受け取り方・価格の種類・オークションの項目（D-0052）のテスト。"""

import json
from pathlib import Path

import pytest

from yasubuy import checks

ROOT = Path(__file__).resolve().parents[1]


def _candidate(**kw):
    row = {
        "kind": "candidate",
        "ts": "2026-12-08T21:20:00+09:00",
        "site": "yahoo-auctions",
        "url": "https://auctions.example.test/1",
        "target": "listing",
        "cost": {"本体": 25800, "送料": 0},
        "total": 25800,
        "total_has_unknown": False,
        "match": {"result": "一致", "reason": "r"},
        "trust": {"tier": "L1", "signals": {}, "unverified": []},
        "excluded": False,
    }
    row.update(kw)
    return row


def _errors(tmp_path, row):
    p = tmp_path / "evidence.jsonl"
    p.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
    return [f for f in checks.check_schema(ROOT, [p]) if f.level == "error"]


@pytest.mark.parametrize(
    "extra",
    [
        {"receipt": "pickup"},
        {"price_kind": "estimate"},
        {"price_kind": "current_bid", "auction": {"buy_now": 29800, "reserve": 1}},
        {"price_kind": "current_bid", "auction": {"bids": -1}},
        {"price_kind": "current_bid", "auction": {"ends_at": "明日"}},
    ],
)
def test_bad_values_are_errors(tmp_path, extra):
    errs = _errors(tmp_path, _candidate(**extra))
    assert errs and all(e.where == "1行目" for e in errs)


@pytest.mark.parametrize(
    "extra",
    [
        {},
        {"receipt": "delivery", "price_kind": "fixed"},
        {"receipt": "handoff"},
        {
            "receipt": "delivery",
            "price_kind": "current_bid",
            "auction": {"buy_now": 29800, "bids": 1, "ends_at": "2026-12-09T21:31:00+09:00"},
        },
        {"price_kind": "current_bid", "auction": {"bids": 0, "ends_at": "2026-12-10T20:59:00+09:00"}},
    ],
)
def test_good_values_pass(tmp_path, extra):
    assert _errors(tmp_path, _candidate(**extra)) == []
