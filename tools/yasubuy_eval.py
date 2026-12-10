#!/usr/bin/env python3
"""評価用データ（eval/）を作り、正解を書き、採点し、凍結する（openspec の eval-set）。

    python3 tools/yasubuy_eval.py extract runs/20261208-2355-switch-oled runs/...
    python3 tools/yasubuy_eval.py label --said "メンテナーの発言の原文" switch-oled#3=L2 switch-oled#4=L1
    python3 tools/yasubuy_eval.py score [--json]
    python3 tools/yasubuy_eval.py freeze

正解はメンテナーが付ける（GOVERNANCE）。label は発言の原文（--said）があるときだけ書く。
終了コード: 誤りがあれば 1、使い方の誤りは 2。
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import yaml  # noqa: E402

from yasubuy import evalset as ev  # noqa: E402
from yasubuy import settings as st  # noqa: E402


def _pair(text: str) -> tuple[str, str]:
    pid, sep, tier = text.partition("=")
    if not sep or not pid or not tier:
        raise argparse.ArgumentTypeError(f"正解は id=段 の形で書く（{text!r}）")
    return pid, tier


def _now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="yasubuy_eval", description="評価用データを作り、採点する")
    ap.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parents[1], help="リポジトリのルート"
    )
    ap.add_argument("--version", default="v1", help="評価用データの版（既定: v1）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    ex = sub.add_parser(
        "extract", help="調査の記録から項目を抜き出し、eval/<版>/items.jsonl に書く"
    )
    ex.add_argument(
        "--local",
        type=Path,
        help="差分のファイル（既定: 環境変数 YASUBUY_LOCAL → ~/.config/yasubuy/policy.local.yaml）",
    )
    ex.add_argument("runs", nargs="+", type=Path, help="調査のディレクトリ")
    lb = sub.add_parser("label", help="メンテナーの発言の原文つきで正解を書き足す")
    lb.add_argument("--said", required=True, help="メンテナーの発言の原文")
    lb.add_argument("pairs", nargs="+", type=_pair, help="id=段（例: switch-oled#3=L2）")
    sc = sub.add_parser("score", help="いまの規則で判定し直し、正解と比べる")
    sc.add_argument("--json", action="store_true", help="JSON で出す")
    sub.add_parser("freeze", help="すべての項目に正解があれば、版を凍結する")
    args = ap.parse_args(argv)  # 使い方の誤りは argparse が終了コード 2 で終える

    vdir = args.root / "eval" / args.version
    items_p, labels_p, frozen_p = vdir / "items.jsonl", vdir / "labels.jsonl", vdir / "FROZEN"
    try:
        if args.cmd == "extract":
            if frozen_p.exists():
                raise ev.EvalError(f"{args.version} は凍結してあるので、書き直さない")
            if ev.read_jsonl(labels_p):
                raise ev.EvalError(
                    f"{args.version} には正解があるので、項目を書き直さない（id がずれるため）"
                )
            local_path = args.local or Path(
                os.environ.get("YASUBUY_LOCAL") or "~/.config/yasubuy/policy.local.yaml"
            )
            local = st.load_local(local_path.expanduser())
            items = ev.extract(args.root, [p.resolve() for p in args.runs], local)
            vdir.mkdir(parents=True, exist_ok=True)
            ev.write_jsonl(items_p, items)
            print(f"{len(items)} 件を {items_p.relative_to(args.root)} に書いた")
        elif args.cmd == "label":
            items, labels = ev.read_jsonl(items_p), ev.read_jsonl(labels_p)
            pairs = dict(args.pairs)
            if len(pairs) != len(args.pairs):
                raise ev.EvalError("同じ id が 2 回ある")
            new = ev.add_labels(items, labels, pairs, args.said, _now(), frozen_p.exists())
            ev.write_jsonl(labels_p, labels + new)
            print(
                f"{len(new)} 件の正解を書いた（正解のない項目: {len(ev.unlabeled_ids(items, labels + new))}）"
            )
        elif args.cmd == "score":
            rules = yaml.safe_load((args.root / "rules/tiers.yaml").read_text(encoding="utf-8"))
            s = ev.score(rules, ev.read_jsonl(items_p), ev.read_jsonl(labels_p))
            print(json.dumps(s, ensure_ascii=False, indent=2) if args.json else ev.format_score(s))
        else:
            items = ev.read_jsonl(items_p)
            if not items:
                raise ev.EvalError(f"{args.version} に項目がない")
            missing = ev.unlabeled_ids(items, ev.read_jsonl(labels_p))
            if missing:
                raise ev.EvalError(
                    f"正解のない項目が {len(missing)} 件あるので凍結しない: {', '.join(missing)}"
                )
            frozen_p.write_text(
                json.dumps({"ts": _now(), "items": len(items)}) + "\n", encoding="utf-8"
            )
            print(f"{args.version} を凍結した（{len(items)} 件）")
    except ev.EvalError as e:
        print(f"誤り: {e}")
        return 1
    except st.SettingsError as e:
        print(f"使い方の誤り: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
