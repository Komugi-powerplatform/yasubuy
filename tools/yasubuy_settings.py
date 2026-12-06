#!/usr/bin/env python3
"""yasubuy の利用者の設定を見る・変える（spec/settings.md）。

    python3 tools/yasubuy_settings.py show [--changed] [--json]
    python3 tools/yasubuy_settings.py set trust.show_up_to=L2 --said "怪しいのは出さないで"
    python3 tools/yasubuy_settings.py undo --said "やっぱり元に戻して"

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

from yasubuy import settings as st  # noqa: E402

DEFAULT_LOCAL = Path("~/.config/yasubuy/policy.local.yaml")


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
            return _show(default, local, path, args)
        now = dt.datetime.now().astimezone().isoformat(timespec="seconds")
        if args.cmd == "set":
            new = st.apply_set(root, local, dict(args.assignments), args.said, now)
        else:
            new = st.apply_undo(root, local, args.said, now)
    except st.SettingsError as e:
        print(f"[誤り] {e}")
        return 1
    st.write_local(path, new)
    for c in new["history"][-1]["changes"]:
        print(f"{c['key']}: {_fmt(c['from'])} → {_fmt(c['to'])}")
    print(f"書き込んだ: {path}")
    return 0


def _show(default: dict, local: dict, path: Path, args) -> int:
    rows = st.show_rows(default, local)
    if args.json:
        out = {
            "local_path": str(path),
            "local_exists": path.exists(),
            "settings": st.resolve(default, local),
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
        print(f"{k}: {_fmt(v)}（{origin}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
