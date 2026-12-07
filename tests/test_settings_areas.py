"""受け取りの地域を台帳で確かめる設定と、areas / --redact-receiver の道具のテスト。"""

import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from yasubuy import settings as st

ROOT = Path(__file__).resolve().parents[1]
NOW = "2026-12-07T20:00:00+09:00"
CLI = [sys.executable, str(ROOT / "tools/yasubuy_settings.py")]


def run_cli(*args):
    return subprocess.run([*CLI, *args], capture_output=True, text=True)


# ---------- set で台帳を引いてコードで書く ----------


def test_set_area_by_name_writes_code():
    new = st.apply_set(ROOT, {}, {"receiver.area": "東京", "receiver.nearby_areas": ["神奈川", "saitama"]}, "東京と隣", NOW)
    assert new["receiver"] == {"area": "JP-13", "nearby_areas": ["JP-14", "JP-11"]}
    assert new["history"][-1]["changes"][0] == {"key": "receiver.area", "from": None, "to": "JP-13"}


def test_set_unknown_area_is_error():
    with pytest.raises(st.SettingsError, match="台帳"):
        st.apply_set(ROOT, {}, {"receiver.area": "トウキョウ"}, "x", NOW)


def test_set_unknown_nearby_is_error():
    with pytest.raises(st.SettingsError, match="東京府"):
        st.apply_set(ROOT, {}, {"receiver.area": "東京", "receiver.nearby_areas": ["東京府"]}, "x", NOW)


def test_old_style_local_still_valid():
    default = st.load_default(ROOT)
    local = {"receiver": {"area": "東京", "nearby_areas": ["神奈川", "埼玉", "千葉"]}}
    st.validate(ROOT, default, local)  # 誤りにならない
    assert st.receiver_codes(ROOT, default, local) == ("JP-13", ["JP-14", "JP-11", "JP-12"])


def test_old_style_local_with_unknown_area_is_error():
    default = st.load_default(ROOT)
    with pytest.raises(st.SettingsError):
        st.validate(ROOT, default, {"receiver": {"area": "どこか"}})


def test_remote_island_adjustable():
    new = st.apply_set(ROOT, {}, {"receiver.remote_island": True}, "離島に住んでいる", NOW)
    assert new["receiver"] == {"remote_island": True}


def test_remote_island_must_be_bool():
    with pytest.raises(st.SettingsError):
        st.apply_set(ROOT, {}, {"receiver.remote_island": "はい"}, "x", NOW)


def test_undo_area():
    a = st.apply_set(ROOT, {}, {"receiver.area": "大阪"}, "大阪", NOW)
    b = st.apply_undo(ROOT, a, "戻して", NOW)
    assert "receiver" not in b


# ---------- 道具 ----------


def write_local(tmp_path, said="東京と神奈川"):
    p = str(tmp_path / "policy.local.yaml")
    r = run_cli("--local", p, "set", "receiver.area=東京", "receiver.nearby_areas=[神奈川]",
                "trust.show_up_to=L2", "--said", said)
    assert r.returncode == 0, r.stdout + r.stderr
    return p


def test_cli_areas_json(tmp_path):
    p = write_local(tmp_path)
    data = json.loads(run_cli("--local", p, "areas", "--json").stdout)
    assert data["receiver"] == {"code": "JP-13", "name": "東京都", "sites": {"jimoty": "tokyo"}}
    assert data["nearby"] == [{"code": "JP-14", "name": "神奈川県", "sites": {"jimoty": "kanagawa"}}]
    assert data["remote_island"] is False


def test_cli_areas_without_area(tmp_path):
    r = run_cli("--local", str(tmp_path / "x.yaml"), "areas", "--json")
    assert r.returncode == 0
    assert json.loads(r.stdout)["receiver"] is None


def test_cli_suggest(tmp_path):
    r = run_cli("--local", str(tmp_path / "x.yaml"), "areas", "--suggest", "大阪")
    assert r.returncode == 0
    for n in ("京都府", "兵庫県", "奈良県", "和歌山県"):
        assert n in r.stdout


def test_cli_suggest_unknown(tmp_path):
    r = run_cli("--local", str(tmp_path / "x.yaml"), "areas", "--suggest", "東京府")
    assert r.returncode == 1 and "誤り" in r.stdout


def test_cli_redact_receiver(tmp_path):
    p = write_local(tmp_path)
    out = run_cli("--local", p, "show", "--changed", "--redact-receiver").stdout
    assert "receiver.area: （設定あり）" in out
    assert "trust.show_up_to: L2" in out
    for leak in ("JP-13", "JP-14", "東京", "神奈川", "tokyo"):
        assert leak not in out


def test_cli_redact_receiver_json(tmp_path):
    p = write_local(tmp_path)
    out = run_cli("--local", p, "show", "--json", "--redact-receiver").stdout
    assert "JP-13" not in out and "東京" not in out
    assert json.loads(out)["changed"]["receiver.area"] == "（設定あり）"


def test_cli_show_names_area(tmp_path):
    p = write_local(tmp_path)
    out = run_cli("--local", p, "show", "--changed").stdout
    assert "receiver.area: JP-13（東京都）" in out
