"""評価用データの入口（tools/yasubuy_eval.py）と、検査の入口の eval・eval-frozen のテスト。"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml
import yasubuy_check as check_cli
import yasubuy_eval as cli
from test_evalset import _area_cand, _cand, _run_row, _write_run

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def root(tmp_path):
    """規則・スキーマ・パックだけを写した、仮のリポジトリのルート。"""
    r = tmp_path / "repo"
    for d in ("spec", "rules", "packs", "eval/schema"):
        shutil.copytree(ROOT / d, r / d)
    local = tmp_path / "policy.local.yaml"
    local.write_text(yaml.safe_dump({"receiver": {"area": "JP-13"}}), encoding="utf-8")
    return r, local


def _extract(r, local, tmp_path, *rows_list):
    dirs = [
        str(_write_run(tmp_path, f"20261210-00{i:02d}-case{i}", [_run_row(), *rows]))
        for i, rows in enumerate(rows_list)
    ]
    return cli.main(["--root", str(r), "extract", "--local", str(local), *dirs])


def test_extract_writes_items(root, tmp_path):
    r, local = root
    assert _extract(r, local, tmp_path, [_cand(), _cand()]) == 0
    items = [
        json.loads(x) for x in (r / "eval/v1/items.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert [i["id"] for i in items] == ["case0#1", "case0#2"]


def test_extract_old_format_writes_nothing(root, tmp_path, capsys):
    r, local = root
    run = _run_row()
    del run["spec_version"]
    d = _write_run(tmp_path, "20261206-0033-old", [run, _cand()])
    assert cli.main(["--root", str(r), "extract", "--local", str(local), str(d)]) == 1
    assert not (r / "eval/v1/items.jsonl").exists()


def test_extract_area_left_writes_nothing(root, tmp_path, capsys):
    r, local = root
    rows = [_area_cand()]
    assert _extract(r, local, tmp_path, rows) == 1
    assert not (r / "eval/v1/items.jsonl").exists()
    out = capsys.readouterr()
    assert "tokyo" not in (out.out + out.err).casefold()


def test_extract_refuses_when_labels_exist(root, tmp_path):
    r, local = root
    assert _extract(r, local, tmp_path, [_cand()]) == 0
    assert cli.main(["--root", str(r), "label", "--said", "1 番は L1", "case0#1=L1"]) == 0
    assert (
        cli.main(
            [
                "--root",
                str(r),
                "extract",
                "--local",
                str(local),
                str(tmp_path / "runs/20261210-0000-case0"),
            ]
        )
        == 1
    )


def test_label_score_freeze(root, tmp_path, capsys):
    r, local = root
    assert _extract(r, local, tmp_path, [_cand(), _cand()]) == 0
    with pytest.raises(SystemExit) as e:  # --said がない
        cli.main(["--root", str(r), "label", "case0#1=L1"])
    assert e.value.code == 2
    assert cli.main(["--root", str(r), "label", "--said", "1 番は L1", "case0#1=L1"]) == 0
    assert cli.main(["--root", str(r), "label", "--said", "もう一度", "case0#1=L2"]) == 1
    labels = (r / "eval/v1/labels.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(labels) == 1 and json.loads(labels[0])["said"] == "1 番は L1"

    assert cli.main(["--root", str(r), "freeze"]) == 1  # 正解が足りない
    assert not (r / "eval/v1/FROZEN").exists()
    assert "case0#2" in capsys.readouterr().out

    capsys.readouterr()
    assert cli.main(["--root", str(r), "score", "--json"]) == 0
    s = json.loads(capsys.readouterr().out)
    assert s["unlabeled"] == 1 and s["per_tier"]["L1"]["correct"] == 1

    assert cli.main(["--root", str(r), "label", "--said", "2 番も L1", "case0#2=L1"]) == 0
    assert cli.main(["--root", str(r), "freeze"]) == 0
    assert (r / "eval/v1/FROZEN").exists()
    assert cli.main(["--root", str(r), "label", "--said", "x", "case0#2=L2"]) == 1


def test_label_bad_pair_is_usage_error(root, tmp_path):
    r, local = root
    assert _extract(r, local, tmp_path, [_cand()]) == 0
    with pytest.raises(SystemExit) as e:
        cli.main(["--root", str(r), "label", "--said", "x", "case0#1"])
    assert e.value.code == 2


# ---------------- 検査の入口 ----------------


def git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


def test_check_eval_and_frozen(root, tmp_path):
    r, local = root
    assert _extract(r, local, tmp_path, [_cand()]) == 0
    assert check_cli.main(["--root", str(r), "eval"]) == 0

    git(r, "init", "-q", "-b", "main")
    git(r, "config", "user.name", "A")
    git(r, "config", "user.email", "a@example.test")
    git(r, "config", "commit.gpgsign", "false")
    git(r, "add", ".")
    git(r, "commit", "-q", "-m", "a")
    base = git(r, "rev-parse", "HEAD")
    # まだ凍結していないので、正解を足してもよい
    assert cli.main(["--root", str(r), "label", "--said", "1 番は L1", "case0#1=L1"]) == 0
    assert check_cli.main(["--root", str(r), "eval-frozen", "--base", base]) == 0
    assert cli.main(["--root", str(r), "freeze"]) == 0
    git(r, "add", ".")
    git(r, "commit", "-q", "-m", "b")
    base = git(r, "rev-parse", "HEAD")
    assert check_cli.main(["--root", str(r), "eval-frozen", "--base", base]) == 0
    # 凍結した版の正解を書き換える
    p = r / "eval/v1/labels.jsonl"
    p.write_text(p.read_text(encoding="utf-8").replace('"L1"', '"L2"'), encoding="utf-8")
    assert check_cli.main(["--root", str(r), "eval-frozen", "--base", base]) == 1
    assert check_cli.main(["--root", str(r), "eval-frozen", "--base", "no-such-ref"]) == 2
