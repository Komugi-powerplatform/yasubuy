"""地域の台帳の検査（check_areas）のテスト。"""

import shutil
from pathlib import Path

import pytest
import yaml

import yasubuy_check as cli
from yasubuy import checks

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def repo(tmp_path):
    dst = tmp_path / "repo"
    shutil.copytree(
        ROOT, dst,
        ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__", ".pytest_cache", "runs", "trash"),
    )
    return dst


def edit(repo, rel, fn):
    p = repo / rel
    data = yaml.safe_load(p.read_text(encoding="utf-8"))
    fn(data)
    p.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


def area(data, code):
    return next(a for a in data["areas"] if a["code"] == code)


def msgs(fs):
    return [f.message for f in fs]


def test_real_repo_ok():
    assert checks.check_areas(ROOT) == []


def test_schema_error(repo):
    edit(repo, "packs/jp/areas.yaml", lambda d: area(d, "JP-13").pop("romaji"))
    out = checks.check_areas(repo)
    assert out and out[0].level == "error" and out[0].file == "packs/jp/areas.yaml"


def test_code_must_match_region(repo):
    edit(repo, "packs/jp/areas.yaml", lambda d: d["areas"].append(
        {"code": "US-CA", "name": "カリフォルニア", "short": "加州", "romaji": "california", "neighbors": []}))
    assert any("US-CA" in m and "jp" in m for m in msgs(checks.check_areas(repo)))


def test_one_way_neighbor(repo):
    edit(repo, "packs/jp/areas.yaml", lambda d: area(d, "JP-14")["neighbors"].remove("JP-13"))
    out = checks.check_areas(repo)
    assert len(out) == 1 and "JP-13" in out[0].message and "JP-14" in out[0].message


def test_unknown_neighbor(repo):
    edit(repo, "packs/jp/areas.yaml", lambda d: area(d, "JP-13")["neighbors"].append("JP-99"))
    assert any("JP-99" in m for m in msgs(checks.check_areas(repo)))


def test_no_road_must_be_neighbors(repo):
    edit(repo, "packs/jp/areas.yaml", lambda d: d["no_road"].append({"pair": ["JP-13", "JP-47"], "reason": "x"}))
    assert any("no_road" in m for m in msgs(checks.check_areas(repo)))


def test_duplicate_name(repo):
    edit(repo, "packs/jp/areas.yaml", lambda d: area(d, "JP-14").update(short="東京"))
    assert any("東京" in m and "重" in m for m in msgs(checks.check_areas(repo)))


def test_area_site_without_area_key(repo):
    def drop(d):
        next(s for s in d["sites"] if s["id"] == "jimoty").pop("area_key")
    edit(repo, "packs/jp/sites.yaml", drop)
    out = checks.check_areas(repo)
    assert len(out) == 1 and "jimoty" in out[0].message and "area_key" in out[0].message


def test_area_key_not_in_areas(repo):
    edit(repo, "packs/jp/sites.yaml",
         lambda d: next(s for s in d["sites"] if s["id"] == "jimoty").update(area_key="slug"))
    assert any("slug" in m for m in msgs(checks.check_areas(repo)))


def test_area_site_without_areas_file(repo):
    (repo / "packs/jp/areas.yaml").unlink()
    assert any("areas.yaml" in m for m in msgs(checks.check_areas(repo)))


def test_all_includes_areas(repo):
    edit(repo, "packs/jp/areas.yaml", lambda d: area(d, "JP-14")["neighbors"].remove("JP-13"))
    assert any("JP-14" in f.message for f in checks.check_all(repo, __import__("datetime").date(2026, 12, 7)))


def test_cli_areas(repo, capsys):
    assert cli.main(["--root", str(repo), "areas"]) == 0
    edit(repo, "packs/jp/areas.yaml", lambda d: area(d, "JP-14")["neighbors"].remove("JP-13"))
    assert cli.main(["--root", str(repo), "areas"]) == 1
