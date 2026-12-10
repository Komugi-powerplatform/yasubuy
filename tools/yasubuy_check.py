#!/usr/bin/env python3
"""yasubuy の中身を検査する。

    python3 tools/yasubuy_check.py all
    python3 tools/yasubuy_check.py schema policy.yaml runs/xxx/evidence.jsonl
    python3 tools/yasubuy_check.py rules
    python3 tools/yasubuy_check.py packs [--today 2026-12-06]
    python3 tools/yasubuy_check.py skills
    python3 tools/yasubuy_check.py areas
    python3 tools/yasubuy_check.py privacy [--local 差分] runs/xxx/evidence.jsonl runs/xxx/report.md
    python3 tools/yasubuy_check.py ledger --base <コミット>
    python3 tools/yasubuy_check.py dco --base <コミット> --head <コミット>
    python3 tools/yasubuy_check.py eval
    python3 tools/yasubuy_check.py eval-frozen --base <コミット>

終了コード: 誤りがあれば 1、警告だけなら 0、使い方の誤りは 2。
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from yasubuy import checks, evalset, guards, privacy  # noqa: E402
from yasubuy import settings as st  # noqa: E402

DCO_HINT = """直し方: 最後のコミットだけなら `git commit --amend -s --no-edit`、
複数なら `git rebase --signoff <PR の base>` で署名を付け、`git push --force-with-lease` で送り直す。
詳しくは CONTRIBUTING.md の「DCO」。"""


class GitError(Exception):
    pass


def _git(root: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise GitError(r.stderr.strip() or f"git {' '.join(args)} が失敗した")
    return r.stdout


def _ledger_at(root: Path, ref: str) -> str | None:
    _git(root, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")  # 無い ref は使い方の誤り
    try:
        return _git(root, "show", f"{ref}:{guards.LEDGER}")
    except GitError:
        return None  # その時点では台帳がない


def _eval_files_at(root: Path, ref: str) -> dict[str, str]:
    """ref の時点の eval/ の下のファイル（パス→中身）。"""
    _git(root, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
    names = _git(root, "ls-tree", "-r", "--name-only", ref, "--", "eval/").splitlines()
    return {n: _git(root, "show", f"{ref}:{n}") for n in names if n}


def _eval_files_now(root: Path) -> dict[str, str]:
    base = root / "eval"
    if not base.is_dir():
        return {}
    return {
        p.relative_to(root).as_posix(): p.read_text(encoding="utf-8")
        for p in sorted(base.rglob("*"))
        if p.is_file() and "__pycache__" not in p.parts
    }


def _commits(root: Path, base: str, head: str) -> list[guards.Commit]:
    out = _git(root, "log", "--no-merges", "--format=%H%x00%an%x00%ae%x00%s%x00%B%x1e", f"{base}..{head}")
    commits = []
    for chunk in out.split("\x1e"):
        chunk = chunk.strip("\n")
        if not chunk:
            continue
        sha, name, email, subject, body = chunk.split("\x00", 4)
        commits.append(guards.Commit(sha, name, email, subject, body))
    return commits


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
    sub.add_parser("skills", help="skills/ の前置き・行数・取得用のコード・名指ししたファイル")
    sub.add_parser("areas", help="パックの地域の台帳と、{area} を使うサイトの area_key")
    sub.add_parser("eval", help="評価用データの項目と正解の書式・id の食い違い")
    sub.add_parser("all", help="spec の例・rules・packs・skills・areas・eval・リンク切れをまとめて検査する")
    pv = sub.add_parser(
        "privacy", help="記録と報告に、受け取りの地域と手渡しの範囲の地名が残っていないか（手元で使う）"
    )
    pv.add_argument("--local", type=Path, help="差分のファイル（既定: 環境変数 YASUBUY_LOCAL → ~/.config/yasubuy/policy.local.yaml）")
    pv.add_argument("files", nargs="+", type=Path)
    lg = sub.add_parser("ledger", help="台帳が base から追記だけで変わり、足した行が書式に従うか")
    lg.add_argument("--base", required=True, help="比べる元のコミット")
    dc = sub.add_parser("dco", help="base..head のコミット（マージを除く）に DCO の署名があるか")
    dc.add_argument("--base", required=True)
    dc.add_argument("--head", required=True)
    ef = sub.add_parser("eval-frozen", help="base で凍結されていた評価用データの版が変わっていないか")
    ef.add_argument("--base", required=True, help="比べる元のコミット")
    args = ap.parse_args(argv)  # 使い方の誤りは argparse が終了コード 2 で終える

    root = args.root
    if args.cmd == "schema":
        findings = checks.check_schema(root, args.files)
    elif args.cmd == "rules":
        findings = checks.check_rules(root)
    elif args.cmd == "packs":
        findings = checks.check_packs(root, args.today)
    elif args.cmd == "skills":
        findings = checks.check_skills(root)
    elif args.cmd == "areas":
        findings = checks.check_areas(root)
    elif args.cmd == "privacy":
        local_path = args.local or Path(
            os.environ.get("YASUBUY_LOCAL") or "~/.config/yasubuy/policy.local.yaml"
        )
        try:
            local = st.load_local(local_path.expanduser())
            findings = privacy.check_privacy(root, args.files, local)
        except st.SettingsError as e:
            print(f"使い方の誤り: {e}", file=sys.stderr)
            return 2
    elif args.cmd == "eval":
        findings = evalset.check_eval(root)
    elif args.cmd in ("ledger", "dco", "eval-frozen"):
        try:
            if args.cmd == "eval-frozen":
                findings = evalset.check_frozen(_eval_files_at(root, args.base), _eval_files_now(root))
            elif args.cmd == "ledger":
                head = (root / guards.LEDGER).read_text(encoding="utf-8")
                findings = guards.check_ledger(_ledger_at(root, args.base), head)
            else:
                findings = guards.check_dco(_commits(root, args.base, args.head))
        except (GitError, OSError) as e:
            print(f"使い方の誤り: {e}", file=sys.stderr)
            return 2
    else:
        findings = checks.check_all(root, args.today) + evalset.check_eval(root)

    errors = [f for f in findings if f.level == "error"]
    warnings = [f for f in findings if f.level == "warning"]
    for f in errors + warnings:
        tag = "誤り" if f.level == "error" else "警告"
        where = f" {f.where}" if f.where else ""
        print(f"[{tag}] {f.file}{where}: {f.message}")
    print(f"誤り {len(errors)} 件・警告 {len(warnings)} 件")
    if args.cmd == "dco" and errors:
        print(DCO_HINT)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
