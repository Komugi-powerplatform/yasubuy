"""利用者の設定（openspec の user-settings）。

既定の方針（spec/default-policy.yaml）に、利用者の差分（policy.local.yaml）を重ねて
実際の設定を決める。差分を書くのはこのモジュールだけで、変更ごとに履歴を残す。
重ね方の考え方は Dynaconf・Hydra に倣った（コードは写していない）。
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

from . import areas as ar

ADJUSTABLE = (
    "receiver.area",
    "receiver.nearby_areas",
    "receiver.remote_island",
    "scope.exclude_channels",
    "scope.exclude_sites",
    "trust.show_up_to",
    "tos.use_prohibited_sites",
)
COMPOSITION = "composition_defaults"
HEADER = "# 利用者の差分（yasubuy）。tools/yasubuy_settings.py が書く。手で書き換えない。\n"
_MISSING = object()


class SettingsError(Exception):
    pass


# ---------------- 読み書き ----------------


def _read_yaml(p: Path):
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def load_default(root: Path) -> dict:
    return _read_yaml(root / "spec/default-policy.yaml")


def load_local(path: Path) -> dict:
    if not path.exists():
        return {}
    return _read_yaml(path) or {}


def write_local(path: Path, local: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    body = yaml.safe_dump(local, allow_unicode=True, sort_keys=False)
    path.write_text(HEADER + body, encoding="utf-8")


# ---------------- 重ね合わせ ----------------


def merge(base, over):
    """辞書は項目ごとに再帰的に重ね、配列と値は over で置き換える。"""
    if isinstance(base, dict) and isinstance(over, dict):
        out = dict(base)
        for k, v in over.items():
            out[k] = merge(base[k], v) if k in base else copy.deepcopy(v)
        return out
    return copy.deepcopy(over)


def user_overrides(local: dict) -> dict:
    """証拠の記録に残す、利用者が変えた項目（受け取りの地域と履歴を除く）。"""
    return {k: copy.deepcopy(v) for k, v in local.items() if k not in ("receiver", "history")}


def resolve(default: dict, local: dict) -> dict:
    over = {k: v for k, v in local.items() if k != "history"}
    return merge(default, over)


def _flatten(d: dict, prefix: str = ""):
    for k, v in d.items():
        key = f"{prefix}{k}"
        if isinstance(v, dict) and v:
            yield from _flatten(v, key + ".")
        else:
            yield key, v


def show_rows(default: dict, local: dict) -> list[tuple[str, object, str]]:
    changed = dict(_flatten({k: v for k, v in local.items() if k != "history"}))
    return [
        (k, v, "利用者" if k in changed else "既定") for k, v in _flatten(resolve(default, local))
    ]


# ---------------- 道筋での読み書き ----------------


def _get(d: dict, key: str):
    cur = d
    for part in key.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return _MISSING
        cur = cur[part]
    return cur


def _set(d: dict, key: str, value) -> None:
    parts = key.split(".")
    cur = d
    for part in parts[:-1]:
        cur = cur.setdefault(part, {})
    cur[parts[-1]] = copy.deepcopy(value)


def _delete(d: dict, key: str) -> None:
    parts = key.split(".")
    chain = [d]
    for part in parts[:-1]:
        nxt = chain[-1].get(part)
        if not isinstance(nxt, dict):
            return
        chain.append(nxt)
    chain[-1].pop(parts[-1], None)
    for i in range(len(parts) - 1, 0, -1):  # 空になった辞書を消す
        if not chain[i]:
            chain[i - 1].pop(parts[i - 1], None)


def _value(x):
    return None if x is _MISSING else copy.deepcopy(x)


# ---------------- 検査 ----------------


def _check_key(key: str) -> None:
    if key in ADJUSTABLE:
        return
    parts = key.split(".")
    if parts[0] == COMPOSITION and len(parts) == 2 and parts[1]:
        return
    if key == COMPOSITION:
        raise SettingsError(f"{COMPOSITION} は品目ごとに {COMPOSITION}.<品目> の形で変える")
    raise SettingsError(
        f"{key} は利用者の設定では変えられない（変えてよい項目は spec/settings.md）"
    )


def _schema(root: Path, rel: str) -> Draft202012Validator:
    return Draft202012Validator(json.loads((root / rel).read_text(encoding="utf-8")))


def _pack(root: Path, default: dict) -> dict:
    return _read_yaml(root / "packs" / default["pack"] / "sites.yaml")


def validate(root: Path, default: dict, local: dict) -> None:
    def jsonable(x):  # YAML の日付などを文字列にする
        return json.loads(json.dumps(x, default=str, ensure_ascii=False))

    errs = list(_schema(root, "spec/schema/policy.local.schema.json").iter_errors(jsonable(local)))
    eff = jsonable({k: v for k, v in resolve(default, local).items() if k != "receiver"})
    errs += list(_schema(root, "spec/schema/policy.schema.json").iter_errors(eff))
    if errs:
        e = errs[0]
        path = ".".join(str(x) for x in e.absolute_path) or "(全体)"
        raise SettingsError(f"{path}: {e.message}")
    receiver_codes(root, default, local)
    pack = _pack(root, default)
    channels = set(pack.get("channels") or {})
    sites = {s["id"] for s in pack.get("sites", [])}
    scope = local.get("scope") or {}
    for c in scope.get("exclude_channels", []):
        if c not in channels:
            raise SettingsError(f"売り場の種類 {c} はパックにない（{', '.join(sorted(channels))}）")
    for s in scope.get("exclude_sites", []):
        if s not in sites:
            raise SettingsError(f"サイト {s} はパックにない")


# ---------------- 受け取りの地域 ----------------


def _areas(root: Path, default: dict) -> ar.Areas:
    try:
        return ar.load(root, default["pack"])
    except ar.AreaError as e:
        raise SettingsError(str(e)) from e


def receiver_codes(root: Path, default: dict, local: dict) -> tuple[str | None, list[str]]:
    """差分の受け取りの地域と手渡しの範囲を、台帳のコードに読み替える（前の書き方の名前も読む）。"""
    rec = local.get("receiver") or {}
    if "area" not in rec and "nearby_areas" not in rec:
        return None, []
    table = _areas(root, default)
    try:
        area = table.resolve(rec["area"]) if "area" in rec else None
        nearby = [table.resolve(n) for n in rec.get("nearby_areas") or []]
    except ar.AreaError as e:
        raise SettingsError(f"受け取りの地域: {e}") from e
    return area, nearby


def _normalize_areas(root: Path, assignments: dict) -> dict:
    """receiver.area と receiver.nearby_areas の値を、台帳のコードに直す。"""
    out = dict(assignments)
    keys = [k for k in ("receiver.area", "receiver.nearby_areas") if out.get(k) is not None]
    if not keys:
        return out
    table = _areas(root, load_default(root))
    try:
        if out.get("receiver.area") is not None:
            out["receiver.area"] = table.resolve(out["receiver.area"])
        if isinstance(out.get("receiver.nearby_areas"), list):
            out["receiver.nearby_areas"] = [table.resolve(n) for n in out["receiver.nearby_areas"]]
    except ar.AreaError as e:
        raise SettingsError(f"受け取りの地域: {e}") from e
    return out


# ---------------- 変更 ----------------


def _apply(root: Path, local: dict, assignments: dict, said: str, now: str, undo_of=None) -> dict:
    if not said or not said.strip():
        raise SettingsError("発言の原文（--said）がない変更は書かない")
    default = load_default(root)
    new = copy.deepcopy(local)
    history = new.pop("history", [])
    changes = []
    for key, value in assignments.items():
        before = _get(resolve(default, new), key)
        if value is None or value == _get(default, key):
            _delete(new, key)
        else:
            _set(new, key, value)
        after = _get(resolve(default, new), key)
        changes.append({"key": key, "from": _value(before), "to": _value(after)})
    entry: dict = {"at": now, "said": said}
    if undo_of is not None:
        entry["undo_of"] = undo_of
    entry["changes"] = changes
    new["history"] = history + [entry]
    validate(root, default, new)
    return new


def apply_set(root: Path, local: dict, assignments: dict, said: str, now: str) -> dict:
    if not assignments:
        raise SettingsError("変える項目がない")
    for key in assignments:
        _check_key(key)
    return _apply(root, local, _normalize_areas(root, assignments), said, now)


def apply_undo(root: Path, local: dict, said: str, now: str) -> dict:
    history = local.get("history", [])
    undone = {h["undo_of"] for h in history if "undo_of" in h}
    targets = [i for i, h in enumerate(history) if "undo_of" not in h and i not in undone]
    if not targets:
        raise SettingsError("打ち消せる変更がない")
    i = targets[-1]
    assignments = {c["key"]: c["from"] for c in reversed(history[i]["changes"])}
    return _apply(root, local, assignments, said, now, undo_of=i)
