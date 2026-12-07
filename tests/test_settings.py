import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from yasubuy import settings as st

ROOT = Path(__file__).resolve().parents[1]
NOW = "2026-12-06T16:10:00+09:00"


@pytest.fixture
def default():
    return st.load_default(ROOT)


# ---------- 重ね合わせ ----------


def test_no_local_equals_default(default):
    eff = st.resolve(default, {})
    assert eff == {k: v for k, v in default.items()}
    rows = st.show_rows(default, {})
    assert rows and all(origin == "既定" for _, _, origin in rows)


def test_partial_override(default):
    local = {"trust": {"show_up_to": "L2"}}
    eff = st.resolve(default, local)
    assert eff["trust"]["show_up_to"] == "L2"
    assert eff["scope"] == default["scope"]
    origins = {k: o for k, _, o in st.show_rows(default, local)}
    assert origins["trust.show_up_to"] == "利用者"
    assert origins["scope.required_channels"] == "既定"


def test_list_is_replaced(default):
    local = {"scope": {"exclude_channels": ["fleamarket"]}}
    assert st.resolve(default, local)["scope"]["exclude_channels"] == ["fleamarket"]


def test_history_is_not_part_of_settings(default):
    local = {"trust": {"show_up_to": "L2"}, "history": [{"at": NOW, "said": "x", "changes": []}]}
    assert "history" not in st.resolve(default, local)


def test_receiver_comes_from_local(default):
    eff = st.resolve(default, {"receiver": {"area": "東京"}})
    assert eff["receiver"] == {"area": "東京"}


def test_user_overrides_drop_receiver_and_history():
    local = {
        "receiver": {"area": "東京"},
        "trust": {"show_up_to": "L2"},
        "history": [{"at": NOW, "said": "x", "changes": []}],
    }
    assert st.user_overrides(local) == {"trust": {"show_up_to": "L2"}}


# ---------- set ----------


def test_set_records_history(default):
    local = st.apply_set(ROOT, {}, {"trust.show_up_to": "L2"}, "怪しいのは出さないで", NOW)
    assert local["trust"] == {"show_up_to": "L2"}
    assert local["history"] == [
        {
            "at": NOW,
            "said": "怪しいのは出さないで",
            "changes": [{"key": "trust.show_up_to", "from": "L3", "to": "L2"}],
        }
    ]


def test_set_several_keys_at_once():
    local = st.apply_set(
        ROOT,
        {},
        {"receiver.area": "東京", "tos.use_prohibited_sites": False},
        "東京。禁止のところは見ないで",
        NOW,
    )
    assert local["receiver"] == {"area": "JP-13"}  # 名前は台帳のコードに直して書く
    assert local["tos"] == {"use_prohibited_sites": False}
    assert len(local["history"]) == 1 and len(local["history"][0]["changes"]) == 2


def test_set_forbidden_key():
    with pytest.raises(st.SettingsError, match="rules"):
        st.apply_set(ROOT, {}, {"rules": "x.yaml"}, "変えて", NOW)


def test_set_bad_value():
    with pytest.raises(st.SettingsError):
        st.apply_set(ROOT, {}, {"trust.show_up_to": "L9"}, "変えて", NOW)


def test_set_unknown_channel():
    with pytest.raises(st.SettingsError, match="no-such"):
        st.apply_set(ROOT, {}, {"scope.exclude_channels": ["no-such"]}, "変えて", NOW)


def test_set_unknown_site():
    with pytest.raises(st.SettingsError, match="nosuchsite"):
        st.apply_set(ROOT, {}, {"scope.exclude_sites": ["nosuchsite"]}, "変えて", NOW)


def test_set_requires_said():
    with pytest.raises(st.SettingsError):
        st.apply_set(ROOT, {}, {"trust.show_up_to": "L2"}, "  ", NOW)


def test_set_composition_default():
    local = st.apply_set(
        ROOT, {}, {"composition_defaults.SSD": "内蔵用の単体の動作品"}, "外付けは要らない", NOW
    )
    assert local["composition_defaults"] == {"SSD": "内蔵用の単体の動作品"}
    assert local["history"][0]["changes"][0]["from"] is None


def test_composition_default_needs_item_name():
    with pytest.raises(st.SettingsError):
        st.apply_set(ROOT, {}, {"composition_defaults": {"SSD": "x"}}, "変えて", NOW)


def test_value_equal_to_default_is_pruned():
    local = st.apply_set(ROOT, {}, {"trust.show_up_to": "L2"}, "a", NOW)
    local = st.apply_set(ROOT, local, {"trust.show_up_to": "L3"}, "b", NOW)
    assert "trust" not in local
    assert len(local["history"]) == 2


def test_null_restores_default():
    local = st.apply_set(ROOT, {}, {"composition_defaults.SSD": "x"}, "a", NOW)
    local = st.apply_set(ROOT, local, {"composition_defaults.SSD": None}, "b", NOW)
    assert "composition_defaults" not in local


def test_failed_set_does_not_change_input():
    local = {"trust": {"show_up_to": "L2"}}
    before = json.dumps(local)
    with pytest.raises(st.SettingsError):
        st.apply_set(ROOT, local, {"trust.show_up_to": "L9"}, "x", NOW)
    assert json.dumps(local) == before


# ---------- undo ----------


def test_undo_appends_reverting_entry():
    local = st.apply_set(ROOT, {}, {"trust.show_up_to": "L2"}, "怪しいのは出さないで", NOW)
    local = st.apply_undo(ROOT, local, "やっぱり元に戻して", NOW)
    assert "trust" not in local
    assert len(local["history"]) == 2
    last = local["history"][1]
    assert last["undo_of"] == 0
    assert last["changes"] == [{"key": "trust.show_up_to", "from": "L2", "to": "L3"}]


def test_undo_twice_goes_further_back():
    local = st.apply_set(ROOT, {}, {"trust.show_up_to": "L2"}, "a", NOW)
    local = st.apply_set(ROOT, local, {"scope.exclude_channels": ["overseas"]}, "b", NOW)
    local = st.apply_undo(ROOT, local, "戻して", NOW)
    assert "scope" not in local and local["trust"]["show_up_to"] == "L2"
    local = st.apply_undo(ROOT, local, "もっと戻して", NOW)
    assert "trust" not in local
    assert [h.get("undo_of") for h in local["history"]] == [None, None, 1, 0]


def test_undo_with_nothing_to_undo():
    with pytest.raises(st.SettingsError):
        st.apply_undo(ROOT, {}, "戻して", NOW)


# ---------- 読み書き ----------


def test_write_and_load_roundtrip(tmp_path):
    p = tmp_path / "policy.local.yaml"
    local = st.apply_set(ROOT, {}, {"receiver.area": "東京"}, "東京", NOW)
    st.write_local(p, local)
    assert p.read_text(encoding="utf-8").startswith("#")
    assert st.load_local(p) == local


def test_load_missing_local_is_empty(tmp_path):
    assert st.load_local(tmp_path / "none.yaml") == {}


# ---------- 入口 ----------

CLI = [sys.executable, str(ROOT / "tools/yasubuy_settings.py")]


def run_cli(*args):
    return subprocess.run([*CLI, *args], capture_output=True, text=True)


def test_cli_flow(tmp_path):
    p = str(tmp_path / "policy.local.yaml")
    r = run_cli("--local", p, "show", "--json")
    assert r.returncode == 0, r.stderr
    data = json.loads(r.stdout)
    assert data["local_exists"] is False and data["changed"] == {}

    r = run_cli(
        "--local",
        p,
        "set",
        "trust.show_up_to=L2",
        "scope.exclude_channels=[fleamarket]",
        "--said",
        "フリマは怖い。怪しいのも要らない",
    )
    assert r.returncode == 0, r.stdout + r.stderr

    r = run_cli("--local", p, "show", "--changed")
    assert "trust.show_up_to: L2" in r.stdout and "利用者" in r.stdout

    data = json.loads(run_cli("--local", p, "show", "--json").stdout)
    assert data["local_exists"] is True
    assert data["user_overrides"] == {
        "trust": {"show_up_to": "L2"},
        "scope": {"exclude_channels": ["fleamarket"]},
    }

    assert run_cli("--local", p, "undo", "--said", "戻して").returncode == 0
    saved = yaml.safe_load(Path(p).read_text(encoding="utf-8"))
    assert "trust" not in saved and len(saved["history"]) == 2


def test_cli_show_changed_when_nothing_changed(tmp_path):
    r = run_cli("--local", str(tmp_path / "x.yaml"), "show", "--changed")
    assert r.returncode == 0 and "既定のまま" in r.stdout


def test_cli_error_exits_1_and_keeps_file(tmp_path):
    p = tmp_path / "policy.local.yaml"
    r = run_cli("--local", str(p), "set", "rules=x.yaml", "--said", "変えて")
    assert r.returncode == 1 and "誤り" in r.stdout
    assert not p.exists()


def test_cli_set_without_said_exits_2(tmp_path):
    r = run_cli("--local", str(tmp_path / "x.yaml"), "set", "trust.show_up_to=L2")
    assert r.returncode == 2


def test_cli_bad_assignment_exits_2(tmp_path):
    r = run_cli("--local", str(tmp_path / "x.yaml"), "set", "trust.show_up_to", "--said", "x")
    assert r.returncode == 2


def test_cli_local_from_env(tmp_path):
    p = tmp_path / "env.local.yaml"
    env = {"YASUBUY_LOCAL": str(p), "PATH": "/usr/bin:/bin", "HOME": str(tmp_path)}
    r = subprocess.run(
        [*CLI, "set", "trust.show_up_to=L2", "--said", "x"], capture_output=True, text=True, env=env
    )
    assert r.returncode == 0, r.stdout + r.stderr
    assert p.exists()


def test_cli_plain_show_lists_every_setting(tmp_path):
    r = run_cli("--local", str(tmp_path / "x.yaml"), "show")
    assert r.returncode == 0, r.stderr
    assert "（まだない）" in r.stdout
    assert "trust.show_up_to: L3（既定）" in r.stdout
