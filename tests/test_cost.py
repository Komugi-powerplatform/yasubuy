"""費用の出どころと総額（tools/yasubuy/cost.py・tools/yasubuy_cost.py・check schema）のテスト。"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from yasubuy import checks, cost

ROOT = Path(__file__).resolve().parents[1]
CLI = [sys.executable, str(ROOT / "tools/yasubuy_cost.py")]
URL = "https://example.test/rates"


# ---------- 合計 ----------


def test_total_with_unknown():
    r = cost.compute({"本体": 9800, "送料": "不明", "手数料": 0})
    assert r == {"total": 9800, "total_has_unknown": True, "has_estimated": False}


def test_total_with_estimated():
    r = cost.compute(
        {"本体": 9800, "送料": 1200},
        {"本体": {"basis": "shown"}, "送料": {"basis": "estimated", "source": URL}},
    )
    assert r == {"total": 11000, "total_has_unknown": False, "has_estimated": True}


@pytest.mark.parametrize(
    "c,b,word",
    [
        ({"送料": 0}, {"送料": {"basis": "unknown"}}, "不明"),
        ({"送料": "不明"}, {"送料": {"basis": "shown"}}, "数値"),
        ({"送料": 1200}, {"送料": {"basis": "estimated"}}, "source"),
        ({"送料": 1200}, {"送料": {"basis": "guess"}}, "basis"),
        ({"送料": 1200}, {"関税": {"basis": "shown"}}, "関税"),
        ({"送料": "たぶん0"}, None, "送料"),
    ],
)
def test_bad_basis_is_error(c, b, word):
    with pytest.raises(cost.CostError, match=word):
        cost.compute(c, b)


# ---------- 記録の行の検査 ----------


def row(**kw):
    base = {
        "kind": "candidate", "ts": "2026-12-07T20:00:00+09:00", "site": "s", "url": "https://s.test/1",
        "target": "listing", "title": "t",
        "cost": {"本体": 9800, "送料": 1200, "手数料": 0, "関税の概算": 0},
        "total": 11000, "total_has_unknown": False,
        "match": {"result": "一致", "reason": "r"},
        "trust": {"tier": "L3", "signals": {}, "unverified": []},
        "excluded": False, "exclude_reason": "",
    }
    base.update(kw)
    return base


def check_rows(tmp_path, *rows):
    p = tmp_path / "evidence.jsonl"
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return checks.check_schema(ROOT, [p])


def test_row_ok(tmp_path):
    assert check_rows(tmp_path, row()) == []


def test_row_wrong_total(tmp_path):
    out = check_rows(tmp_path, row(), row(total=10800))
    assert len(out) == 1 and out[0].where == "2行目" and "11000" in out[0].message


def test_row_wrong_unknown_flag(tmp_path):
    c = {"本体": 9800, "送料": "不明", "手数料": 0, "関税の概算": 0}
    out = check_rows(tmp_path, row(cost=c, total=9800, total_has_unknown=False))
    assert len(out) == 1 and "total_has_unknown" in out[0].message


def test_row_basis_mismatch(tmp_path):
    out = check_rows(tmp_path, row(cost_basis={"送料": {"basis": "estimated"}}))
    assert len(out) == 1 and "source" in out[0].message


def test_row_with_good_basis(tmp_path):
    b = {"本体": {"basis": "shown"}, "送料": {"basis": "estimated", "source": URL}}
    assert check_rows(tmp_path, row(cost_basis=b)) == []


def _runs(pattern):
    # runs/ は git で追跡しない（実際の調査の記録）。手元に記録があるときだけ確かめる。
    files = sorted(ROOT.glob(pattern))
    if not files:
        pytest.skip("runs/ に記録がない（CI など）")
    return files


def test_existing_runs_totals_ok():
    # 2026-12-06 の SSD の記録は spec 0.2.0 より前の書式でスキーマに通らない（この変更の前から）。
    # ここでは、新しい総額の検査が今ある記録の候補の行を誤りにしないことだけを確かめる。
    rows = [
        json.loads(line)
        for p in _runs("runs/*/evidence.jsonl")
        for line in p.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    cands = [r for r in rows if r.get("kind") == "candidate"]
    assert cands and [m for r in cands for m in cost.row_errors(r)] == []


def test_canon_run_passes_schema():
    assert checks.check_schema(ROOT, _runs("runs/20261207-*/evidence.jsonl")) == []


# ---------- 道具 ----------


def run(*args, stdin=None):
    return subprocess.run([*CLI, *args], input=stdin, capture_output=True, text=True)


def test_cli_total():
    r = run(json.dumps({"cost": {"本体": 9800, "送料": "不明"}}, ensure_ascii=False))
    assert r.returncode == 0, r.stdout + r.stderr
    assert json.loads(r.stdout) == {"total": 9800, "total_has_unknown": True, "has_estimated": False}


def test_cli_stdin():
    payload = {"cost": {"本体": 9800, "送料": 1200}, "cost_basis": {"送料": {"basis": "estimated", "source": URL}}}
    r = run(stdin=json.dumps(payload, ensure_ascii=False))
    assert r.returncode == 0 and json.loads(r.stdout)["has_estimated"] is True


def test_cli_error():
    r = run(json.dumps({"cost": {"送料": 1}, "cost_basis": {"送料": {"basis": "unknown"}}}))
    assert r.returncode == 1 and "誤り" in r.stdout


def test_cli_bad_json():
    assert run("{x").returncode == 2


# ---------- 出どころの形の誤り（D-0058） ----------


@pytest.mark.parametrize(
    "basis",
    [{"本体": "shown"}, "shown", ["shown"], {"本体": None}],
)
def test_malformed_basis_is_error_not_crash(basis):
    with pytest.raises(cost.CostError):
        cost.compute({"本体": 9800}, basis)


@pytest.mark.parametrize(
    "payload",
    [
        {"cost": {"本体": 9800}, "cost_basis": {"本体": "shown"}},
        {"cost": {"本体": 9800}, "cost_basis": "shown"},
    ],
)
def test_cli_malformed_basis_exits_1(payload):
    r = subprocess.run(
        [*CLI, json.dumps(payload, ensure_ascii=False)], capture_output=True, text=True
    )
    assert r.returncode == 1, r.stdout + r.stderr
    assert r.stdout.startswith("[誤り]")
    assert "Traceback" not in r.stderr


def test_check_schema_reports_malformed_basis(tmp_path):
    row = {
        "kind": "candidate",
        "ts": "2026-12-09T00:00:00+09:00",
        "site": "example-flea",
        "url": "https://example-flea.test/item/1",
        "target": "listing",
        "cost": {"本体": 9800},
        "cost_basis": {"本体": "shown"},
        "total": 9800,
        "total_has_unknown": False,
        "match": {"result": "一致", "reason": "x"},
        "trust": {"tier": "L3", "signals": {}, "unverified": []},
        "excluded": False,
    }
    p = tmp_path / "evidence.jsonl"
    p.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
    errs = [f for f in checks.check_schema(ROOT, [p]) if f.level == "error"]
    assert errs
