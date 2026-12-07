"""地域の台帳を引く関数（tools/yasubuy/areas.py）のテスト。本物の packs/jp を読む。"""

from pathlib import Path

import pytest

from yasubuy import areas

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def jp():
    return areas.load(ROOT, "jp")


@pytest.mark.parametrize(
    "name,code",
    [("東京", "JP-13"), ("東京都", "JP-13"), ("JP-13", "JP-13"), ("jp-13", "JP-13"),
     ("tokyo", "JP-13"), ("Kanagawa", "JP-14"), (" 大阪 ", "JP-27"), ("北海道", "JP-01"),
     ("hyogo", "JP-28")],
)
def test_resolve(jp, name, code):
    assert jp.resolve(name) == code


@pytest.mark.parametrize("name", ["東京府", "トウキョウ", "", "JP-48", "US-CA"])
def test_resolve_unknown(jp, name):
    with pytest.raises(areas.AreaError):
        jp.resolve(name)


def test_47_areas(jp):
    assert [a["code"] for a in jp.areas] == [f"JP-{i:02d}" for i in range(1, 48)]


def test_tokyo_entry(jp):
    a = jp.get("JP-13")
    assert (a["name"], a["short"], a["romaji"]) == ("東京都", "東京", "tokyo")
    assert a["neighbors"] == ["JP-11", "JP-12", "JP-14", "JP-19"]


def test_suggest_tokyo(jp):
    assert [a["name"] for a in jp.suggest("東京")] == ["埼玉県", "千葉県", "神奈川県", "山梨県"]


def test_suggest_osaka(jp):
    assert [a["name"] for a in jp.suggest("大阪")] == ["京都府", "兵庫県", "奈良県", "和歌山県"]


def test_suggest_excludes_no_road(jp):
    assert jp.suggest("沖縄") == []
    assert "JP-01" not in [a["code"] for a in jp.suggest("青森")]


def test_site_values(jp):
    sites = [
        {"id": "jimoty", "search_url": "https://jmty.jp/{area}/sale?keyword={q}", "area_key": "romaji"},
        {"id": "mercari", "search_url": "https://jp.mercari.com/search?keyword={q}"},
        {"id": "x", "search_url": None},
    ]
    assert jp.site_values(sites, "JP-27") == {"jimoty": "osaka"}


def test_site_values_real_pack(jp):
    import yaml

    sites = yaml.safe_load((ROOT / "packs/jp/sites.yaml").read_text(encoding="utf-8"))["sites"]
    assert jp.site_values(sites, jp.resolve("大阪")) == {"jimoty": "osaka"}
