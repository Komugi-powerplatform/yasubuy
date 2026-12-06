"""スキルの書式と禁止事項の検査（check_skills）のテスト。"""

import datetime as dt
import shutil
from pathlib import Path

import pytest

from yasubuy import checks

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def repo(tmp_path):
    dst = tmp_path / "repo"
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__", ".pytest_cache", "runs", "trash"))
    return dst

GOOD = """---
name: yasubuy
description: 最安の調査をする。
---

# 手順

設定は `tools/yasubuy_settings.py` で読む。検索は `{q}` を置き換える。`spec/*.md` を読む。
"""


def make(root: Path, name="yasubuy", body=GOOD, extra=None):
    d = root / "skills" / name
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text(body, encoding="utf-8")
    for rel, text in (extra or {}).items():
        p = d / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    (root / "tools").mkdir(exist_ok=True)
    (root / "tools" / "yasubuy_settings.py").write_text("")
    return d


def msgs(fs):
    return [f.message for f in fs]


def test_good_skill_ok(tmp_path):
    make(tmp_path)
    assert checks.check_skills(tmp_path) == []


def test_no_skills_dir_ok(tmp_path):
    assert checks.check_skills(tmp_path) == []


def test_missing_frontmatter(tmp_path):
    make(tmp_path, body="# 手順\n")
    out = checks.check_skills(tmp_path)
    assert len(out) == 1 and "前置き" in out[0].message and out[0].level == "error"


def test_name_must_match_dir(tmp_path):
    make(tmp_path, body=GOOD.replace("name: yasubuy", "name: yasubuy-skill"))
    assert any("ディレクトリ" in m for m in msgs(checks.check_skills(tmp_path)))


def test_name_charset(tmp_path):
    for bad in ("Yasubuy", "-yasubuy", "yasu--buy", "yasubuy-", "やすぶい"):
        root = tmp_path / bad.replace("/", "_")
        make(root, name="x", body=GOOD.replace("name: yasubuy", f"name: {bad}"))
        assert any("name" in m for m in msgs(checks.check_skills(root))), bad


def test_name_length(tmp_path):
    long = "a" * 65
    make(tmp_path, name=long, body=GOOD.replace("name: yasubuy", f"name: {long}"))
    assert any("name" in m for m in msgs(checks.check_skills(tmp_path)))


def test_description_length(tmp_path):
    make(tmp_path, body=GOOD.replace("最安の調査をする。", "あ" * 1025))
    assert any("description" in m for m in msgs(checks.check_skills(tmp_path)))
    root = tmp_path / "empty"
    make(root, body=GOOD.replace("最安の調査をする。", '""'))
    assert any("description" in m for m in msgs(checks.check_skills(root)))


def test_too_many_lines(tmp_path):
    make(tmp_path, body=GOOD + "行\n" * 500)
    assert any("500 行" in m for m in msgs(checks.check_skills(tmp_path)))


def test_scraping_marker_in_reference(tmp_path):
    make(tmp_path, extra={"references/x.md": "前置き\n\n```js\ndocument.querySelector('a')\n```\n"})
    out = checks.check_skills(tmp_path)
    assert len(out) == 1
    assert out[0].file.endswith("references/x.md") and out[0].where == "4行目"


def test_named_repo_file_must_exist(tmp_path):
    make(tmp_path, body=GOOD + "\n`spec/missing.md` を読む。\n")
    out = checks.check_skills(tmp_path)
    assert len(out) == 1 and "spec/missing.md" in out[0].message


def test_patterns_and_placeholders_are_not_checked(tmp_path):
    make(tmp_path, body=GOOD + "\n`packs/<地域>/sites.yaml` と `runs/{日時}` と `tools/yasubuy_check.py schema <ファイル>` を使う。\n")
    assert checks.check_skills(tmp_path) == []


def test_all_includes_skills(repo):
    d = repo / "skills" / "bad"
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text("# 前置きなし\n")
    assert any(f.file.startswith("skills/") for f in checks.check_all(repo, dt.date(2026, 12, 6)))


def test_cli_skills_subcommand(tmp_path, capsys):
    import yasubuy_check as cli

    make(tmp_path, body="# 前置きなし\n")
    assert cli.main(["--root", str(tmp_path), "skills"]) == 1
    assert "前置き" in capsys.readouterr().out
