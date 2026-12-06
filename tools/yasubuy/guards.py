"""リポジトリの統制の約束を確かめる（openspec の repo-guards）。

- 決定の台帳は追記だけで変わり、足した行は GOVERNANCE の書式に従う
- PR のコミットには、作者と一致する DCO の Signed-off-by がある

ここには git を呼ばない純粋な関数だけを置く。git の呼び出しは入口（tools/yasubuy_check.py）。
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

from .checks import Finding

LEDGER = "docs/decisions/decisions.jsonl"
STATUSES = ("proposed", "decided", "withdrawn")
ADD_FIELDS = (
    "id",
    "ts",
    "status",
    "decided_by",
    "decision",
    "reason",
    "evidence",
    "supersedes",
    "refs",
    "tags",
)
STATUS_FIELDS = ("id", "ts", "status", "evidence")
_SIGNOFF = re.compile(r"^Signed-off-by:\s*(.+?)\s*<([^>]+)>\s*$", re.M)


def _err(where: str, message: str, file: str = LEDGER) -> Finding:
    return Finding("error", file, where, message)


def _line_errors(rec: object, seen: set[str], added: set[str]) -> list[str]:
    """1 行の書式の誤りを返す。seen は前の行までの id、added は前の行までに add された id。"""
    if not isinstance(rec, dict):
        return ["1 件の JSON オブジェクトではない"]
    op = rec.get("op")
    if op not in ("add", "status"):
        return [f"op は add か status（{op!r}）"]
    fields = ADD_FIELDS if op == "add" else STATUS_FIELDS
    missing = [k for k in fields if k not in rec]
    if missing:
        return [f"{op} の行に項目がない: {', '.join(missing)}"]
    out: list[str] = []
    rid = rec["id"]
    if rec["status"] not in STATUSES:
        out.append(f"status は {' / '.join(STATUSES)} のどれか（{rec['status']!r}）")
    if op == "add" and rid in seen:
        out.append(f"{rid} はすでに使われている")
    if op == "status" and rid not in added:
        out.append(f"{rid} は、それより前に add されていない")
    if rec["status"] == "decided":
        if rec.get("decided_by") != "user":
            out.append("decided にできるのは user だけ")
        if not str(rec.get("evidence") or "").strip():
            out.append("decided には根拠（evidence）が要る")
    return out


def check_ledger(base_text: str | None, head_text: str) -> list[Finding]:
    """Base の台帳が head の先頭と一致し、足した行が書式に従うかを確かめる。"""
    base_text = base_text or ""
    if not head_text.startswith(base_text):
        return [_err("", "台帳の既存の行が変わった（行は書き換えず、足すだけ）")]

    seen: set[str] = set()
    added: set[str] = set()
    base_lines = base_text.splitlines()
    for line in base_lines:  # base の行は検査しないが、id は数える
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if isinstance(rec, dict) and rec.get("id"):
            seen.add(rec["id"])
            if rec.get("op") == "add":
                added.add(rec["id"])

    findings: list[Finding] = []
    lines = head_text.splitlines()
    for n in range(len(base_lines), len(lines)):
        line = lines[n]
        where = f"{n + 1} 行目"
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            findings.append(_err(where, "JSON として読めない"))
            continue
        findings += [_err(where, m) for m in _line_errors(rec, seen, added)]
        if isinstance(rec, dict) and rec.get("id"):
            seen.add(rec["id"])
            if rec.get("op") == "add":
                added.add(rec["id"])
    return findings


@dataclass(frozen=True)
class Commit:
    sha: str
    author_name: str
    author_email: str
    subject: str
    body: str


def _norm(s: str) -> str:
    return s.strip().casefold()


def check_dco(commits: list[Commit]) -> list[Finding]:
    """各コミットに、作者と一致する Signed-off-by の行があるかを確かめる。"""
    findings: list[Finding] = []
    for c in commits:
        me = (_norm(c.author_name), _norm(c.author_email))
        signers = {(_norm(n), _norm(e)) for n, e in _SIGNOFF.findall(c.body)}
        if me not in signers:
            findings.append(
                Finding(
                    "error",
                    "DCO",
                    f"{c.sha[:7]} {c.subject}",
                    f"作者（{c.author_name} <{c.author_email}>）と一致する Signed-off-by の行がない",
                )
            )
    return findings
