#!/usr/bin/env python3
"""yasubuy の利用者の設定を見る・変える（spec/settings.md）。

    python3 tools/yasubuy_settings.py show [--changed] [--json]
    python3 tools/yasubuy_settings.py set trust.show_up_to=L2 --said "怪しいのは出さないで"
    python3 tools/yasubuy_settings.py undo --said "やっぱり元に戻して"
    python3 tools/yasubuy_settings.py show --changed --redact-receiver   # 報告に写す（地域を伏せる）
    python3 tools/yasubuy_settings.py areas [--json]                     # 回る地域とサイトごとの {area} の値
    python3 tools/yasubuy_settings.py areas --suggest 大阪               # 手渡しの範囲の候補

差分のファイルは --local → 環境変数 YASUBUY_LOCAL → ~/.config/yasubuy/policy.local.yaml の順に探す。
終了コード: 誤りがあれば 1、使い方の誤りは 2。
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))

from yasubuy import areas as ar  # noqa: E402
from yasubuy import settings as st  # noqa: E402

DEFAULT_LOCAL = Path("~/.config/yasubuy/policy.local.yaml")
REDACTED = "（設定あり）"


def _local_path(arg: Path | None) -> Path:
    if arg:
        return arg.expanduser()
    env = os.environ.get("YASUBUY_LOCAL")
    return Path(env).expanduser() if env else DEFAULT_LOCAL.expanduser()


def _assignment(text: str) -> tuple[str, object]:
    key, sep, value = text.partition("=")
    if not sep or not key:
        raise argparse.ArgumentTypeError(f"KEY=VALUE の形で書く: {text}")
    return key.strip(), yaml.safe_load(value)


def _fmt(v) -> str:
    return (
        json.dumps(v, ensure_ascii=False, default=str)
        if isinstance(v, (list, dict, bool)) or v is None
        else str(v)
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="yasubuy_settings", description="利用者の設定を見る・変える")
    ap.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parents[1], help="リポジトリのルート"
    )
    ap.add_argument("--local", type=Path, help="差分のファイル")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("show", help="実際の設定を、項目ごとに出どころ（既定／利用者）つきで出す")
    s.add_argument("--changed", action="store_true", help="利用者が変えた項目だけを出す")
    s.add_argument("--json", action="store_true", help="JSON で出す")
    s.add_argument(
        "--redact-receiver",
        action="store_true",
        help="受け取りの地域（receiver の下）の値を伏せる。報告にはこの出力を写す",
    )
    s = sub.add_parser("areas", help="回る地域と、サイトごとの {area} の値を出す")
    s.add_argument("--json", action="store_true", help="JSON で出す")
    s.add_argument("--suggest", metavar="地域", help="その地域の手渡しの範囲の候補を出す")
    s = sub.add_parser("set", help="変えてよい項目を変え、履歴を残す")
    s.add_argument("assignments", nargs="+", type=_assignment, metavar="KEY=VALUE")
    s.add_argument("--said", required=True, help="利用者の発言の原文")
    s = sub.add_parser("undo", help="最後の変更を打ち消す")
    s.add_argument("--said", required=True, help="利用者の発言の原文")
    args = ap.parse_args(argv)

    root, path = args.root, _local_path(args.local)
    try:
        default = st.load_default(root)
        local = st.load_local(path)
        if args.cmd == "show":
            return _show(root, default, local, path, args)
        if args.cmd == "areas":
            return _areas(root, default, local, args)
        now = dt.datetime.now().astimezone().isoformat(timespec="seconds")
        if args.cmd == "set":
            new = st.apply_set(root, local, dict(args.assignments), args.said, now)
        else:
            new = st.apply_undo(root, local, args.said, now)
    except (st.SettingsError, ar.AreaError) as e:
        print(f"[誤り] {e}")
        return 1
    st.write_local(path, new)
    for c in new["history"][-1]["changes"]:
        print(f"{c['key']}: {_fmt(c['from'])} → {_fmt(c['to'])}")
    print(f"書き込んだ: {path}")
    return 0


def _is_receiver(key: str) -> bool:
    return key == "receiver" or key.startswith("receiver.")


def _redact(value):
    """受け取りの地域の値を伏せる（辞書なら receiver の下を伏せる）。"""
    if isinstance(value, dict):
        return {k: (REDACTED if k == "receiver" else v) for k, v in value.items()}
    return REDACTED


def _named(root: Path, default: dict, key: str, value):
    """受け取りの地域のコードに正式名を添える。"""
    if key not in ("receiver.area", "receiver.nearby_areas"):
        return _fmt(value)
    try:
        table = ar.load(root, default["pack"])
        vals = value if isinstance(value, list) else [value]
        named = [f"{table.get(v)['code']}（{table.get(v)['name']}）" for v in vals]
    except (ar.AreaError, KeyError):
        return _fmt(value)
    return "[" + ", ".join(named) + "]" if isinstance(value, list) else named[0]


def _show(root: Path, default: dict, local: dict, path: Path, args) -> int:
    rows = st.show_rows(default, local)
    if args.redact_receiver:
        rows = [(k, REDACTED if _is_receiver(k) else v, o) for k, v, o in rows]
    if args.json:
        out = {
            "local_path": str(path),
            "local_exists": path.exists(),
            "settings": (
                _redact(st.resolve(default, local))
                if args.redact_receiver
                else st.resolve(default, local)
            ),
            "origins": {k: o for k, _, o in rows},
            "changed": {k: v for k, v, o in rows if o == "利用者"},
            "user_overrides": st.user_overrides(local),
        }
        print(json.dumps(out, ensure_ascii=False, indent=2, default=str))
        return 0
    if args.changed:
        rows = [r for r in rows if r[2] == "利用者"]
        if not rows:
            print("既定のまま（利用者が変えた項目はない）")
            return 0
    print(f"差分のファイル: {path}{'' if path.exists() else '（まだない）'}")
    for k, v, origin in rows:
        shown = _fmt(v) if args.redact_receiver else _named(root, default, k, v)
        print(f"{k}: {shown}（{origin}）")
    return 0


def _entry(table: ar.Areas, sites: list[dict], code: str) -> dict:
    a = table.get(code)
    return {"code": a["code"], "name": a["name"], "sites": table.site_values(sites, a["code"])}


def _areas(root: Path, default: dict, local: dict, args) -> int:
    table = ar.load(root, default["pack"])
    sites = st._pack(root, default).get("sites", [])
    if args.suggest:
        out = [_entry(table, sites, a["code"]) for a in table.suggest(args.suggest)]
        if args.json:
            print(json.dumps(out, ensure_ascii=False, indent=2))
        elif not out:
            print(f"{table.get(args.suggest)['name']}: 道でつながる隣の地域はない")
        else:
            print(f"{table.get(args.suggest)['name']} の手渡しの範囲の候補:")
            for e in out:
                print(f"- {e['code']} {e['name']}")
        return 0
    area, nearby = st.receiver_codes(root, default, local)
    data = {
        "receiver": _entry(table, sites, area) if area else None,
        "nearby": [_entry(table, sites, c) for c in nearby],
        "remote_island": bool((local.get("receiver") or {}).get("remote_island", False)),
    }
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    if not area:
        print("受け取りの地域はまだない（set receiver.area=<地域> で書く）")
        return 0
    for label, e in [("受け取り", data["receiver"])] + [("手渡し", e) for e in data["nearby"]]:
        vals = "・".join(f"{k}={v}" for k, v in e["sites"].items()) or "なし"
        print(f"{label}: {e['code']} {e['name']}（{{area}}: {vals}）")
    print(f"離島: {'はい' if data['remote_island'] else 'いいえ'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
