"""台帳の検査と DCO の検査の入口のテスト。一時的な git リポジトリで実際の git を動かす。"""

import json
import subprocess

import pytest
import yasubuy_check as cli

NAME, EMAIL = "Alice Example", "alice@example.test"


def git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-q", "-b", "main")
    git(tmp_path, "config", "user.name", NAME)
    git(tmp_path, "config", "user.email", EMAIL)
    git(tmp_path, "config", "commit.gpgsign", "false")
    (tmp_path / "README.md").write_text("x\n")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-q", "-m", "最初")
    return tmp_path


def line(i, **kw):
    rec = {
        "op": "add",
        "id": f"D-{i:04d}",
        "ts": "2026-12-06T10:00:00+09:00",
        "status": "proposed",
        "decided_by": "agent",
        "decision": "d",
        "reason": "r",
        "evidence": "",
        "supersedes": None,
        "refs": [],
        "tags": [],
    }
    rec.update(kw)
    return json.dumps(rec, ensure_ascii=False) + "\n"


def write_ledger(repo, content, msg="台帳", signoff=True):
    p = repo / "docs" / "decisions" / "decisions.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content)
    git(repo, "add", ".")
    git(repo, "commit", "-q", *(["-s"] if signoff else []), "-m", msg)
    return git(repo, "rev-parse", "HEAD")


def run(repo, *args):
    return cli.main(["--root", str(repo), *args])


# ---------- ledger ----------


def test_ledger_append_ok(repo, capsys):
    base = write_ledger(repo, line(1))
    write_ledger(repo, line(1) + line(2))
    assert run(repo, "ledger", "--base", base) == 0
    assert "誤り 0 件" in capsys.readouterr().out


def test_ledger_rewrite_fails(repo, capsys):
    base = write_ledger(repo, line(1))
    write_ledger(repo, line(1, decision="書き換え"))
    assert run(repo, "ledger", "--base", base) == 1
    assert "既存の行が変わった" in capsys.readouterr().out


def test_ledger_base_without_ledger(repo):
    base = git(repo, "rev-parse", "HEAD")
    write_ledger(repo, line(1))
    assert run(repo, "ledger", "--base", base) == 0


def test_ledger_checks_working_tree_not_head(repo):
    base = write_ledger(repo, line(1))
    (repo / "docs/decisions/decisions.jsonl").write_text(
        line(1) + line(2, status="decided", evidence="x")
    )
    assert run(repo, "ledger", "--base", base) == 1


def test_ledger_unknown_base_is_usage_error(repo, capsys):
    write_ledger(repo, line(1))
    assert run(repo, "ledger", "--base", "0" * 40) == 2


# ---------- dco ----------


def test_dco_signed_range_ok(repo, capsys):
    base = git(repo, "rev-parse", "HEAD")
    write_ledger(repo, line(1), msg="1")
    head = write_ledger(repo, line(1) + line(2), msg="2")
    assert run(repo, "dco", "--base", base, "--head", head) == 0


def test_dco_unsigned_commit_fails_with_hint(repo, capsys):
    base = git(repo, "rev-parse", "HEAD")
    write_ledger(repo, line(1), msg="署名あり")
    head = write_ledger(repo, line(1) + line(2), msg="署名なし", signoff=False)
    assert run(repo, "dco", "--base", base, "--head", head) == 1
    out = capsys.readouterr().out
    assert head[:7] in out and "署名なし" in out and "署名あり" not in out
    assert "git commit --amend -s" in out and "git rebase --signoff" in out


def test_dco_skips_merge_commits(repo):
    base = git(repo, "rev-parse", "HEAD")
    git(repo, "switch", "-q", "-c", "topic")
    write_ledger(repo, line(1), msg="topic")
    git(repo, "switch", "-q", "main")
    (repo / "other.txt").write_text("y\n")
    git(repo, "add", ".")
    git(repo, "commit", "-q", "-s", "-m", "main 側")
    git(repo, "switch", "-q", "topic")
    git(repo, "merge", "-q", "--no-edit", "main")  # 署名のないマージのコミット
    head = git(repo, "rev-parse", "HEAD")
    assert run(repo, "dco", "--base", base, "--head", head) == 0


def test_dco_empty_range_ok(repo):
    head = git(repo, "rev-parse", "HEAD")
    assert run(repo, "dco", "--base", head, "--head", head) == 0
