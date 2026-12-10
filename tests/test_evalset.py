"""評価用データ（eval/）の抜き出し・正解・採点・凍結・検査のテスト（openspec の eval-set・repo-guards）。"""

import json
from pathlib import Path

import pytest
import yaml

from yasubuy import evalset as ev

ROOT = Path(__file__).resolve().parents[1]
LOCAL = {"receiver": {"area": "JP-13", "nearby_areas": ["JP-12"]}}
TS = "2026-12-10T12:00:00+09:00"
RULES = yaml.safe_load((ROOT / "rules/tiers.yaml").read_text(encoding="utf-8"))


def _run_row(**kw):
    row = {
        "kind": "run",
        "ts": "2026-12-10T00:38:26+09:00",
        "spec_version": "0.2.0",
        "policy_version": 2,
        "pack": "jp",
        "rules": "rules/tiers.yaml",
        "query": "検索語のひみつ",
        "required_composition": "本体",
    }
    row.update(kw)
    return row


def _cand(**kw):
    row = {
        "kind": "candidate",
        "ts": "2026-12-10T00:41:00+09:00",
        "site": "mercari",
        "url": "https://jp.mercari.com/item/m1",
        "target": "listing",
        "title": "題名のひみつ",
        "cost": {"本体": 1000, "送料": 0},
        "total": 1000,
        "total_has_unknown": False,
        "match": {"result": "一致", "reason": "理由のひみつ"},
        "trust": {
            "tier": "L1",
            "signals": {
                "off_platform_request": False,
                "escrow": True,
                "seller_review_count": 10,
                "seller_good_review_rate": 1.0,
            },
            "unverified": [],
        },
        "excluded": False,
        "exclude_reason": "",
        "note": "メモのひみつ",
        "receipt": "delivery",
        "price_kind": "fixed",
    }
    row.update(kw)
    return row


def _area_cand():
    """抜き出す項目（信号の値）に、受け取りの地域のローマ字が残った候補。"""
    row = _cand()
    row["trust"] = {**row["trust"], "signals": {**row["trust"]["signals"], "external_verdict": "tokyo"}}
    return row


def _write_run(tmp_path, name, rows):
    d = tmp_path / "runs" / name
    d.mkdir(parents=True)
    (d / "evidence.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8"
    )
    return d


# ---------------- 抜き出し ----------------


def test_case_name_drops_date_and_time():
    assert ev.case_name("20261208-2355-switch-oled") == "switch-oled"
    assert ev.case_name("20261207-2139-ssd-1tb-v2") == "ssd-1tb-v2"


def test_extract_keeps_only_fixed_fields(tmp_path):
    d = _write_run(
        tmp_path,
        "20261210-0040-kindle-pw11",
        [_run_row(), _cand(), _cand(url="https://jp.mercari.com/item/m2")],
    )
    items = ev.extract(ROOT, [d], LOCAL)
    assert [i["id"] for i in items] == ["kindle-pw11#1", "kindle-pw11#2"]
    it = items[0]
    assert set(it) == set(ev.ITEM_FIELDS)
    assert it["recorded_tier"] == "L1"
    assert it["match_result"] == "一致"
    assert it["signals"]["seller_review_count"] == 10
    assert it["spec_version"] == "0.2.0"
    assert "url" not in it  # 実在の出品を段と並べて名指ししない（原則 7・D-0071）
    text = json.dumps(items, ensure_ascii=False)
    for secret in ("題名のひみつ", "理由のひみつ", "メモのひみつ", "検索語のひみつ", "mercari.com"):
        assert secret not in text


def test_extract_omits_optional_fields_when_absent(tmp_path):
    row = _cand()
    del row["receipt"], row["price_kind"]
    d = _write_run(tmp_path, "20261210-0040-x", [_run_row(), row])
    (it,) = ev.extract(ROOT, [d], LOCAL)
    assert "receipt" not in it and "price_kind" not in it


def test_extracted_items_pass_item_schema(tmp_path):
    d = _write_run(tmp_path, "20261210-0040-x", [_run_row(), _cand()])
    items = ev.extract(ROOT, [d], LOCAL)
    assert ev.item_errors(ROOT, items) == []


def test_extract_rejects_old_format(tmp_path):
    run = _run_row()
    del run["spec_version"]
    d = _write_run(tmp_path, "20261206-0033-ssd-1tb", [run, _cand()])
    with pytest.raises(ev.EvalError):
        ev.extract(ROOT, [d], LOCAL)


def test_extract_rejects_schema_errors(tmp_path):
    d = _write_run(
        tmp_path, "20261210-0040-x", [_run_row(), _cand(total=999)]
    )  # 総額が費用と合わない
    with pytest.raises(ev.EvalError):
        ev.extract(ROOT, [d], LOCAL)


def test_extract_stops_on_area_without_naming_it(tmp_path):
    d = _write_run(
        tmp_path,
        "20261210-0040-x",
        [_run_row(), _area_cand()],
    )
    with pytest.raises(ev.EvalError) as e:
        ev.extract(ROOT, [d], LOCAL)
    assert "tokyo" not in str(e.value).casefold()
    assert "x#1" in str(e.value)


def test_extract_refuses_without_receiver_area(tmp_path):
    d = _write_run(tmp_path, "20261210-0040-x", [_run_row(), _cand()])
    with pytest.raises(ev.EvalError):
        ev.extract(ROOT, [d], {})


# ---------------- 正解 ----------------


def _items(n=3, case="c"):
    return [
        {
            "id": f"{case}#{i}",
            "case": case,
            "site": "mercari",
            "ts": TS,
            "target": "listing",
            "total": 1000,
            "total_has_unknown": False,
            "signals": {
                "off_platform_request": False,
                "escrow": True,
                "seller_review_count": 10,
                "seller_good_review_rate": 1.0,
            },
            "unverified": [],
            "recorded_tier": "L1",
            "match_result": "一致",
            "spec_version": "0.2.0",
        }
        for i in range(1, n + 1)
    ]


def test_add_labels_with_said():
    rows = ev.add_labels(_items(), [], {"c#3": "L2"}, "3 番は L2", TS, frozen=False)
    assert rows == [{"id": "c#3", "tier": "L2", "said": "3 番は L2", "ts": TS}]


@pytest.mark.parametrize("said", ["", "   ", None])
def test_add_labels_without_said_is_error(said):
    with pytest.raises(ev.EvalError):
        ev.add_labels(_items(), [], {"c#1": "L1"}, said, TS, frozen=False)


def test_add_labels_unknown_id_is_error():
    with pytest.raises(ev.EvalError):
        ev.add_labels(_items(), [], {"c#9": "L1"}, "9 番は L1", TS, frozen=False)


def test_add_labels_duplicate_is_error():
    old = [{"id": "c#1", "tier": "L1", "said": "x", "ts": TS}]
    with pytest.raises(ev.EvalError):
        ev.add_labels(_items(), old, {"c#1": "L2"}, "1 番は L2", TS, frozen=False)


def test_add_labels_bad_tier_is_error():
    with pytest.raises(ev.EvalError):
        ev.add_labels(_items(), [], {"c#1": "L5"}, "1 番は L5", TS, frozen=False)


def test_add_labels_frozen_is_error():
    with pytest.raises(ev.EvalError):
        ev.add_labels(_items(), [], {"c#1": "L1"}, "1 番は L1", TS, frozen=True)


def test_add_labels_is_all_or_nothing():
    with pytest.raises(ev.EvalError):
        ev.add_labels(_items(), [], {"c#1": "L1", "c#9": "L1"}, "まとめて", TS, frozen=False)


# ---------------- 採点 ----------------


def test_score_rate_and_confusion():
    items = _items(2)
    items[1]["signals"] = {**items[1]["signals"], "seller_review_count": 0}  # 規則では L2 になる
    labels = [
        {"id": "c#1", "tier": "L1", "said": "x", "ts": TS},
        {"id": "c#2", "tier": "L1", "said": "x", "ts": TS},
    ]
    s = ev.score(RULES, items, labels)
    assert s["per_tier"]["L1"] == {"labeled": 2, "correct": 1, "rate": 0.5}
    assert s["confusion"]["L1"]["L2"] == 1
    assert s["confusion"]["L1"]["L1"] == 1
    assert s["unlabeled"] == 0


def test_score_counts_unlabeled_and_drift():
    items = _items(3)
    items[2]["recorded_tier"] = "L3"  # いまの規則では L1
    labels = [{"id": "c#1", "tier": "L1", "said": "x", "ts": TS}]
    s = ev.score(RULES, items, labels)
    assert s["unlabeled"] == 2
    assert s["per_tier"]["L1"]["labeled"] == 1
    assert s["drift"] == ["c#3"]


def test_score_text_mentions_rate_and_unlabeled():
    s = ev.score(RULES, _items(2), [{"id": "c#1", "tier": "L1", "said": "x", "ts": TS}])
    text = ev.format_score(s)
    assert "L1" in text and "1/1" in text and "正解のない項目: 1" in text


# ---------------- 凍結 ----------------


def test_freeze_missing_labels():
    labels = [{"id": "c#1", "tier": "L1", "said": "x", "ts": TS}]
    assert ev.unlabeled_ids(_items(3), labels) == ["c#2", "c#3"]


# ---------------- 検査 ----------------


def _eval_dir(tmp_path, items, labels, frozen=False):
    (tmp_path / "eval/schema").mkdir(parents=True)
    for n in ("item.schema.json", "label.schema.json"):
        (tmp_path / "eval/schema" / n).write_text(
            (ROOT / "eval/schema" / n).read_text(encoding="utf-8"), encoding="utf-8"
        )
    v = tmp_path / "eval/v1"
    v.mkdir()
    ev.write_jsonl(v / "items.jsonl", items)
    ev.write_jsonl(v / "labels.jsonl", labels)
    if frozen:
        (v / "FROZEN").write_text("{}\n", encoding="utf-8")
    return tmp_path


def test_check_eval_ok(tmp_path):
    root = _eval_dir(tmp_path, _items(2), [{"id": "c#1", "tier": "L1", "said": "x", "ts": TS}])
    assert ev.check_eval(root) == []


def test_check_eval_label_id_not_in_items(tmp_path):
    root = _eval_dir(tmp_path, _items(2), [{"id": "c#9", "tier": "L1", "said": "x", "ts": TS}])
    assert any("c#9" in f.message for f in ev.check_eval(root))


def test_check_eval_duplicate_label(tmp_path):
    lab = {"id": "c#1", "tier": "L1", "said": "x", "ts": TS}
    root = _eval_dir(tmp_path, _items(2), [lab, {**lab, "tier": "L2"}])
    assert any("c#1" in f.message for f in ev.check_eval(root))


def test_check_eval_forbidden_field(tmp_path):
    items = _items(1)
    items[0]["title"] = "題名"
    root = _eval_dir(tmp_path, items, [])
    assert any(f.level == "error" for f in ev.check_eval(root))


def test_check_eval_duplicate_item_id(tmp_path):
    root = _eval_dir(tmp_path, _items(1) + _items(1), [])
    assert any("c#1" in f.message for f in ev.check_eval(root))


def test_check_eval_frozen_needs_all_labels(tmp_path):
    root = _eval_dir(
        tmp_path, _items(2), [{"id": "c#1", "tier": "L1", "said": "x", "ts": TS}], frozen=True
    )
    assert any(f.level == "error" for f in ev.check_eval(root))


def test_check_eval_without_eval_dir(tmp_path):
    assert ev.check_eval(tmp_path) == []


# ---------------- 凍結した版は変わらない ----------------

BASE = {
    "eval/v1/FROZEN": "{}\n",
    "eval/v1/items.jsonl": "a\n",
    "eval/v1/labels.jsonl": "b\n",
    "eval/v2/items.jsonl": "c\n",
}


def test_frozen_unchanged_ok():
    assert ev.check_frozen(BASE, dict(BASE)) == []


def test_frozen_label_rewritten_is_error():
    head = {**BASE, "eval/v1/labels.jsonl": "B\n"}
    errs = ev.check_frozen(BASE, head)
    assert [f.file for f in errs] == ["eval/v1/labels.jsonl"]


def test_frozen_file_removed_or_added_is_error():
    head = {k: v for k, v in BASE.items() if k != "eval/v1/FROZEN"}
    head["eval/v1/extra.jsonl"] = "x\n"
    files = sorted(f.file for f in ev.check_frozen(BASE, head))
    assert files == ["eval/v1/FROZEN", "eval/v1/extra.jsonl"]


def test_unfrozen_version_may_change():
    head = {**BASE, "eval/v2/items.jsonl": "C\n", "eval/v2/labels.jsonl": "d\n"}
    assert ev.check_frozen(BASE, head) == []
