"""記録と報告に受け取りの地域が残っていないかの検査（privacy）のテスト。"""

import json
import subprocess
import sys
from pathlib import Path

import yaml

from yasubuy import areas as ar
from yasubuy import privacy as pv

ROOT = Path(__file__).resolve().parents[1]
CLI = [sys.executable, str(ROOT / "tools/yasubuy_check.py")]
TABLE = ar.load(ROOT, "jp")
LOCAL = {"receiver": {"area": "JP-13", "nearby_areas": ["JP-12"]}}


def _row(**kw):
    row = {
        "kind": "candidate",
        "site": "jimoty",
        "url": "https://jmty.jp/{area}/sale-fur/article-1",
    }
    row.update(kw)
    return json.dumps(row, ensure_ascii=False)


def _write(tmp_path, name, text):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return p


def _errors(findings):
    return [f for f in findings if f.level == "error"]


def test_title_with_area_word_is_error_and_word_not_shown(tmp_path):
    p = _write(tmp_path, "evidence.jsonl", _row(title="ダイニングテーブル 都内手渡し") + "\n")
    errs = _errors(pv.check_privacy(ROOT, [p], LOCAL))
    assert len(errs) == 1
    assert errs[0].where == "1行目 title"
    assert "都内" not in errs[0].message and "東京" not in errs[0].message


def test_url_with_area_romaji_is_error(tmp_path):
    p = _write(
        tmp_path, "evidence.jsonl", _row(url="https://jmty.jp/tokyo/sale-fur/article-1") + "\n"
    )
    errs = _errors(pv.check_privacy(ROOT, [p], LOCAL))
    assert [e.where for e in errs] == ["1行目 url"]
    assert "tokyo" not in errs[0].message


def test_redacted_record_has_no_error(tmp_path):
    p = _write(tmp_path, "evidence.jsonl", _row(title="テーブル（地域名を省略）手渡し") + "\n")
    assert _errors(pv.check_privacy(ROOT, [p], LOCAL)) == []


def test_romaji_inside_an_english_word_is_not_matched(tmp_path):
    p = _write(
        tmp_path,
        "evidence.jsonl",
        _row(site="rakuten-ichiba", url="https://item.rakuten.co.jp/x/1/") + "\n",
    )
    assert _errors(pv.check_privacy(ROOT, [p], LOCAL)) == []


def test_nearby_area_and_code_are_matched(tmp_path):
    p = _write(tmp_path, "evidence.jsonl", _row(note="千葉県で手渡し", title="JP-12") + "\n")
    errs = _errors(pv.check_privacy(ROOT, [p], LOCAL))
    assert sorted(e.where for e in errs) == ["1行目 note", "1行目 title"]


def test_nested_fields_are_checked(tmp_path):
    p = _write(
        tmp_path,
        "evidence.jsonl",
        _row(match={"result": "一致", "reason": "東京で受け取り"}) + "\n",
    )
    errs = _errors(pv.check_privacy(ROOT, [p], LOCAL))
    assert [e.where for e in errs] == ["1行目 match.reason"]


def test_report_markdown_is_checked_by_line(tmp_path):
    p = _write(tmp_path, "report.md", "# 報告\n\n手渡しは東京都の中で受け取る。\n")
    errs = _errors(pv.check_privacy(ROOT, [p], LOCAL))
    assert [e.where for e in errs] == ["3行目"]
    assert "東京" not in errs[0].message


def test_no_receiver_area_gives_one_warning(tmp_path):
    p = _write(tmp_path, "report.md", "東京都\n")
    findings = pv.check_privacy(ROOT, [p], {})
    assert [f.level for f in findings] == ["warning"]


def test_terms_include_region_words():
    plain, romaji = pv.terms(TABLE, ["JP-13", "JP-01", "JP-27"])
    assert {"東京都", "東京", "JP-13", "都内", "道内", "府内"} <= set(plain)
    assert {"tokyo", "hokkaido", "osaka"} <= set(romaji)


def test_cli_reads_local_file_and_hides_word(tmp_path):
    local = _write(tmp_path, "policy.local.yaml", yaml.safe_dump(LOCAL))
    p = _write(tmp_path, "evidence.jsonl", _row(title="都内手渡し") + "\n")
    r = subprocess.run(
        [*CLI, "privacy", "--local", str(local), str(p)], capture_output=True, text=True
    )
    assert r.returncode == 1
    assert "都内" not in r.stdout + r.stderr
    clean = _write(tmp_path, "ok.jsonl", _row(title="（地域名を省略）") + "\n")
    r = subprocess.run(
        [*CLI, "privacy", "--local", str(local), str(clean)], capture_output=True, text=True
    )
    assert r.returncode == 0, r.stdout + r.stderr
