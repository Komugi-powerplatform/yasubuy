"""記録と報告に受け取りの地域が残っていないかを探す（openspec の content-checks）。

利用者の差分から受け取りの地域と手渡しの範囲を読み、その地域の台帳の名前と「都内」のような
言い方を探す。見つけた語は出力に出さない（端末の記録に地域が残らないよう、位置だけを返す）。
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from . import areas as ar
from . import settings as st
from .checks import Finding, _rel

REGION_WORDS = {"都": "都内", "道": "道内", "府": "府内"}
MESSAGE = "受け取りの地域か手渡しの範囲の地名がある。URL の地域は {area}、文章の地名は「（地域名を省略）」に置き換える"


def terms(table: ar.Areas, codes: list[str]) -> tuple[list[str], list[str]]:
    """探す語。漢字とコード（部分一致で当てる）と、ローマ字（英字の語の境目で当てる）に分ける。"""
    plain: list[str] = []
    romaji: list[str] = []
    for code in codes:
        a = table.get(code)
        plain += [a["name"], a["short"], a["code"]]
        word = REGION_WORDS.get(a["name"][-1])
        if word:
            plain.append(word)
        romaji.append(str(a["romaji"]).casefold())
    return sorted(set(plain)), sorted(set(romaji))


def _hit(text: str, plain: list[str], romaji: list[str]) -> bool:
    if any(t in text for t in plain):
        return True
    low = text.casefold()
    return any(re.search(rf"(?<![a-z0-9-]){re.escape(r)}(?![a-z0-9-])", low) for r in romaji)


def _strings(value, path: str = ""):
    """JSON の値から、文字列とその項目の名前（例: match.reason）を取り出す。"""
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, dict):
        for k, v in value.items():
            yield from _strings(v, f"{path}.{k}" if path else str(k))
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from _strings(v, f"{path}[{i}]")


def _scan(p: Path, plain: list[str], romaji: list[str]) -> list[str]:
    where: list[str] = []
    for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        if p.suffix == ".jsonl" and line.strip():
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                if _hit(line, plain, romaji):
                    where.append(f"{i}行目")
                continue
            where += [f"{i}行目 {k}" for k, s in _strings(row) if _hit(s, plain, romaji)]
        elif _hit(line, plain, romaji):
            where.append(f"{i}行目")
    return where


def check_privacy(root: Path, files: list[Path], local: dict) -> list[Finding]:
    default = st.load_default(root)
    area, nearby = st.receiver_codes(root, default, local)
    codes = ([area] if area else []) + nearby
    if not codes:
        return [
            Finding("warning", "", "", "利用者の差分に受け取りの地域がないので、検査しなかった")
        ]
    plain, romaji = terms(ar.load(root, default.get("pack", "jp")), codes)
    out: list[Finding] = []
    for p in files:
        name = _rel(root, p)
        if not p.is_file():
            out.append(Finding("error", name, "", "ファイルがない"))
            continue
        out += [Finding("error", name, w, MESSAGE) for w in _scan(p, plain, romaji)]
    return out
