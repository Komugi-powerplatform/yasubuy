#!/usr/bin/env python3
"""パックの各サイトの規約の変化と引用のずれを、LLM を使わずに調べる。

    python3 tools/yasubuy_tos_watch.py --state tos-watch-state.json --out tos-watch.md

- robots.txt が許すときだけ、規約のページを 1 回取得する。拒まれたら再試行しない。
- 取得した本文はハッシュを取ったら捨てる。保存も出力もしない。
- Open Terms Archive の記録を指定したサイト（tos.ota）は取得せず、記録の更新日時だけを読む。
- 名乗り（User-Agent）は --user-agent → 環境変数 TOS_WATCH_USER_AGENT → tos-watch/0.1 の順。

出力: 載せるものがあれば --out に issue の本文（Markdown）を書く。なければ --out を作らない。
終了コード: 0（変化があっても 0）。使い方の誤りは 2。
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from collections.abc import Callable
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))

from yasubuy import tos_watch as tw  # noqa: E402

DEFAULT_UA = "tos-watch/0.1"
TIMEOUT = 20
HOST_GAP = 2  # 同じホストへの取得の間に空ける秒数
MAX_BYTES = 5 * 1024 * 1024

Fetch = Callable[[str, str, float], "tuple[int, str]"]


def http_get(url: str, user_agent: str, timeout: float) -> tuple[int, str]:
    """1 回だけ取得する。HTTP のエラーは (状態コード, "") で返し、通信の失敗は例外のまま上げる。"""
    req = urllib.request.Request(url, headers={"User-Agent": user_agent})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:  # noqa: S310 (https の URL だけを渡す)
            charset = res.headers.get_content_charset() or "utf-8"
            return res.status, res.read(MAX_BYTES).decode(charset, errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, ""


def ota_commits_url(ota: dict) -> str:
    path = f"{ota['service']}/{ota['document']}.md"
    q = urllib.parse.urlencode({"path": path, "per_page": 1}, quote_via=urllib.parse.quote)
    return f"https://api.github.com/repos/OpenTermsArchive/{ota['collection']}-versions/commits?{q}"


def github_last_commit(ota: dict) -> str | None:
    """Open Terms Archive の版の記録の、最後のコミットの日時を返す。本文は読まない。"""
    headers = {"Accept": "application/vnd.github+json", "User-Agent": DEFAULT_UA}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(ota_commits_url(ota), headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as res:  # noqa: S310
            commits = json.load(res)
        return commits[0]["commit"]["committer"]["date"] if commits else None
    except (OSError, ValueError, KeyError, IndexError):
        return None


def _parse_time(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def watch(
    sites: list[dict],
    state: dict,
    *,
    fetch: Fetch,
    user_agent: str,
    sleep: Callable[[float], None],
    ota_last_commit: Callable[[dict], str | None],
    now: str,
) -> tuple[list[tw.Result], dict]:
    """全サイトを調べ、(結果, 新しい前回の状態) を返す。"""
    results: list[tw.Result] = []
    new_state = {k: dict(v) for k, v in state.items()}
    # ホストごとの robots.txt。値は解析済みの規則、または読めなかった理由（文字列）。
    # robots.txt がない（404 など）ときは、空の規則（すべて許す）を置く。
    robots_cache: dict[str, urllib.robotparser.RobotFileParser | str] = {}
    contacted: set[str] = set()

    def get(url: str) -> tuple[int, str]:
        host = urllib.parse.urlsplit(url).netloc
        if host in contacted:
            sleep(HOST_GAP)
        contacted.add(host)
        return fetch(url, user_agent, TIMEOUT)

    def load_robots(base: str) -> urllib.robotparser.RobotFileParser | str:
        try:
            code, body = get(base + "/robots.txt")
        except OSError as e:
            return f"robots.txt を読めない: {type(e).__name__}"
        rp = urllib.robotparser.RobotFileParser()
        if 200 <= code < 300:
            rp.parse(body.splitlines())
        elif 400 <= code < 500 and code not in (401, 403):
            rp.parse([])  # robots.txt がない
        else:
            return f"robots.txt を読めない: HTTP {code}"
        return rp

    def robots_allows(url: str) -> tuple[bool, str]:
        parts = urllib.parse.urlsplit(url)
        base = f"{parts.scheme}://{parts.netloc}"
        if base not in robots_cache:
            robots_cache[base] = load_robots(base)
        rule = robots_cache[base]
        if isinstance(rule, str):
            return False, rule
        ok = rule.can_fetch(user_agent, url)
        return ok, "" if ok else "robots.txt が規約のページを禁じる"

    for s in sites:
        sid = s.get("id", "?")
        tos = s.get("tos") or {}
        url = tos.get("url")
        prev = state.get(sid) or {}

        ota = tos.get("ota")
        if ota:
            r = tw.Result(site_id=sid, url=url, status=tw.FIRST)
            last = ota_last_commit(ota)
            if last is None:
                r.status, r.detail = tw.REFUSED, "Open Terms Archive の記録を読めない"
            else:
                new_state[sid] = {"seen_at": now}
                if prev.get("seen_at"):
                    if _parse_time(last) > _parse_time(prev["seen_at"]):
                        r.status = tw.CHANGED
                        r.detail = f"Open Terms Archive の記録が {last[:10]} に更新"
                    else:
                        r.status = tw.UNCHANGED
            results.append(r)
            continue

        if not url:
            continue

        allowed, detail = robots_allows(url)
        http_error = None
        text = ""
        if allowed:
            try:
                code, body = get(url)
            except OSError as e:
                http_error = f"通信の失敗: {type(e).__name__}"
            else:
                if 200 <= code < 300:
                    text = tw.normalize(tw.extract_text(body))
                else:
                    http_error = f"HTTP {code}"
        r = tw.judge(
            robots_allowed=allowed,
            http_error=http_error,
            text=text,
            clause=str(tos.get("clause") or ""),
            previous_sha=prev.get("sha256"),
            site_id=sid,
            url=url,
        )
        if not allowed:
            r.detail = detail
        if r.sha256:
            new_state[sid] = {"sha256": r.sha256, "seen_at": now}
        results.append(r)
    return results, new_state


def load_sites(root: Path) -> list[dict]:
    sites: list[dict] = []
    for f in sorted((root / "packs").glob("*/sites.yaml")):
        data = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        sites += data.get("sites") or []
    return sites


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="yasubuy_tos_watch", description="規約の変化を見張る")
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument(
        "--state", type=Path, required=True, help="前回のハッシュの JSON（無ければ初回）"
    )
    ap.add_argument("--out", type=Path, required=True, help="issue の本文を書く先")
    ap.add_argument("--user-agent", default=None)
    args = ap.parse_args(argv)

    ua = args.user_agent or os.environ.get("TOS_WATCH_USER_AGENT") or DEFAULT_UA
    state = json.loads(args.state.read_text()) if args.state.exists() else {}
    now = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")
    results, new_state = watch(
        load_sites(args.root),
        state,
        fetch=http_get,
        user_agent=ua,
        sleep=time.sleep,
        ota_last_commit=github_last_commit,
        now=now,
    )
    args.state.write_text(json.dumps(new_state, ensure_ascii=False, indent=1, sort_keys=True))
    md = tw.render_markdown(results)
    if md:
        args.out.write_text(md, encoding="utf-8")
    elif args.out.exists():
        args.out.unlink()
    for r in results:
        print(f"{r.site_id}\t{r.status}\t{r.detail}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
