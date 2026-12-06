"""規約の見張りの判定の部品。ネットワークに触れない純粋な関数だけを置く。

LLM は使わない。本文を取り出して正規化し、ハッシュと引用の照合で状態を決める。
"""

from __future__ import annotations

import hashlib
import html as html_lib
import re
import unicodedata
from dataclasses import dataclass

EMPTY_THRESHOLD = 500  # 正規化した本文がこれより短ければ「本文がほぼ空」
MIN_QUOTE = 10  # これより短い引用は数えない
MIN_FRAGMENT = 8  # 「…」で分けたかけらのうち、これより短いものは照合に使わない

# 状態（上ほど優先）
ROBOTS = "robots.txt が禁じる"
REFUSED = "取得を拒まれた"
EMPTY = "本文がほぼ空"
QUOTE_MISSING = "引用が見つからない"
CHANGED = "本文が変わった"
UNCHANGED = "変化なし"
FIRST = "初回"

PRIORITY = [ROBOTS, REFUSED, EMPTY, QUOTE_MISSING, CHANGED, UNCHANGED, FIRST]
QUIET = {UNCHANGED, FIRST}

_DROP_BLOCKS = re.compile(r"<(script|style|noscript)\b[^>]*>.*?</\1\s*>", re.I | re.S)
_COMMENT = re.compile(r"<!--.*?-->", re.S)
_TAG = re.compile(r"<[^>]+>")
_SPACES = re.compile(r"\s+")
_QUOTE = re.compile(r"「([^」]*)」|“([^”]*)”|\"([^\"]*)\"")
_ELLIPSIS = re.compile(r"\.{3,}|…+")


def extract_text(html: str) -> str:
    """HTML から本文の文字だけを取り出す（script・style・noscript は中身ごと除く）。"""
    s = _DROP_BLOCKS.sub(" ", html)
    s = _COMMENT.sub(" ", s)
    s = _TAG.sub(" ", s)
    s = html_lib.unescape(s)
    return _SPACES.sub(" ", s).strip()


def normalize(text: str) -> str:
    """NFKC にし、空白と句読点・かっこ・引用符などの記号を除き、英字を小文字にする。"""
    s = unicodedata.normalize("NFKC", text).casefold()
    return "".join(
        ch for ch in s if not ch.isspace() and not unicodedata.category(ch).startswith(("P", "Z"))
    )


def digest(normalized_text: str) -> str:
    return hashlib.sha256(normalized_text.encode("utf-8")).hexdigest()


def extract_quotes(clause: str) -> list[list[str]]:
    """Clause の引用を、照合に使うかけらのリストにして返す。"""
    out: list[list[str]] = []
    for m in _QUOTE.finditer(clause):
        q = next(g for g in m.groups() if g is not None)
        if len(q.strip()) < MIN_QUOTE:
            continue
        frags = [
            f
            for f in (normalize(p) for p in _ELLIPSIS.split(unicodedata.normalize("NFKC", q)))
            if len(f) >= MIN_FRAGMENT
        ]
        if frags:
            out.append(frags)
    return out


def count_missing(clause: str, normalized_text: str) -> tuple[int, int]:
    """(見つからない引用の数, 引用の数) を返す。かけらが 1 つでも無ければ見つからないとする。"""
    quotes = extract_quotes(clause)
    missing = sum(1 for frags in quotes if not all(f in normalized_text for f in frags))
    return missing, len(quotes)


@dataclass
class Result:
    site_id: str
    url: str | None
    status: str
    missing: int = 0
    total: int = 0
    detail: str = ""
    sha256: str | None = None


def judge(
    *,
    robots_allowed: bool,
    http_error: str | None,
    text: str,
    clause: str,
    previous_sha: str | None,
    site_id: str = "",
    url: str | None = None,
) -> Result:
    """1 サイトの状態を優先順に従って決める。text は normalize 済みの本文。"""
    r = Result(site_id=site_id, url=url, status=FIRST)
    if not robots_allowed:
        r.status = ROBOTS
        return r
    if http_error:
        r.status, r.detail = REFUSED, http_error
        return r
    if len(text) < EMPTY_THRESHOLD:
        r.status = EMPTY
        return r
    r.sha256 = digest(text)
    r.missing, r.total = count_missing(clause, text)
    if r.missing:
        r.status = QUOTE_MISSING
    elif previous_sha is None:
        r.status = FIRST
    elif previous_sha != r.sha256:
        r.status = CHANGED
    else:
        r.status = UNCHANGED
    return r


_HUMAN = {ROBOTS, REFUSED, EMPTY}


def render_markdown(results: list[Result]) -> str:
    """Issue の本文を返す。載せるものがなければ空の文字列。規約の本文や引用の原文は載せない。"""
    shown = [r for r in results if r.status not in QUIET]
    if not shown:
        return ""
    shown.sort(key=lambda r: (PRIORITY.index(r.status), r.site_id))
    lines = [
        "規約の見張りの結果です。パックの `tos` を見直し、直したらこの issue を閉じてください。",
        "",
        "| サイト | 状態 | 規約 | 見つからない引用 |",
        "|---|---|---|---|",
    ]
    for r in shown:
        status = r.status
        if r.detail:
            status += f"（{r.detail}）"
        if r.status in _HUMAN:
            status += "。人が確かめる"
        missing = f"{r.missing} / {r.total}" if r.status == QUOTE_MISSING else "—"
        lines.append(f"| {r.site_id} | {status} | {r.url or '—'} | {missing} |")
    return "\n".join(lines) + "\n"
