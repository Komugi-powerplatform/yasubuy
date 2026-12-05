#!/usr/bin/env python3
"""yasubuy の中身を検査する。

    python3 tools/yasubuy_check.py all
    python3 tools/yasubuy_check.py schema policy.yaml runs/xxx/evidence.jsonl
    python3 tools/yasubuy_check.py rules
    python3 tools/yasubuy_check.py packs [--today 2026-12-06]

終了コード: 誤りがあれば 1、警告だけなら 0、使い方の誤りは 2。
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from yasubuy import checks  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="yasubuy_check", description="yasubuy の中身を検査する")
    ap.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parents[1], help="リポジトリのルート"
    )
    ap.add_argument(
        "--today",
        type=dt.date.fromisoformat,
        default=dt.date.today(),
        help="確認日の期限を数える基準の日（YYYY-MM-DD）",
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser(
        "schema", help="方針ファイル（.yaml）と証拠の記録（.jsonl）をスキーマで検査する"
    )
    s.add_argument("files", nargs="+", type=Path)
    sub.add_parser("rules", help="段の規則の参照と、例の照合")
    sub.add_parser("packs", help="パックの必須項目・参照・期限・取得用コード")
    sub.add_parser("all", help="spec の例・rules・packs・リンク切れをまとめて検査する")
    args = ap.parse_args(argv)  # 使い方の誤りは argparse が終了コード 2 で終える

    root = args.root
    if args.cmd == "schema":
        findings = checks.check_schema(root, args.files)
    elif args.cmd == "rules":
        findings = checks.check_rules(root)
    elif args.cmd == "packs":
        findings = checks.check_packs(root, args.today)
    else:
        findings = checks.check_all(root, args.today)

    errors = [f for f in findings if f.level == "error"]
    warnings = [f for f in findings if f.level == "warning"]
    for f in errors + warnings:
        tag = "誤り" if f.level == "error" else "警告"
        where = f" {f.where}" if f.where else ""
        print(f"[{tag}] {f.file}{where}: {f.message}")
    print(f"誤り {len(errors)} 件・警告 {len(warnings)} 件")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
