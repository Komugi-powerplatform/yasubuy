"""規約の見張りの入口のテスト。取得を差し替え、架空の HTML を返す。"""

import json
from pathlib import Path

import yasubuy_tos_watch as cli
from yasubuy import tos_watch as tw

FIX = Path(__file__).parent / "fixtures" / "tos"
OK = (FIX / "terms_ok.html").read_text()
CHANGED = (FIX / "terms_changed.html").read_text()
EMPTY = (FIX / "terms_empty.html").read_text()
QUOTE = "「ロボットその他の自動化された手段を用いて当社のサービスにアクセスしてはなりません」"


def site(sid, url="https://{sid}.example.test/terms", clause=QUOTE, ota=None):
    tos = {"url": url.format(sid=sid) if url else None, "clause": clause,
           "checked_at": "2026-12-01", "automated_access": "conditional"}
    if ota:
        tos["ota"] = ota
    return {"id": sid, "tos": tos}


class FakeNet:
    def __init__(self, pages):
        self.pages = pages
        self.calls = []

    def __call__(self, url, user_agent, timeout):
        self.calls.append((url, user_agent))
        r = self.pages.get(url, (404, ""))
        if isinstance(r, Exception):
            raise r
        return r


def run(sites, pages, state=None, ota_dates=None):
    net = FakeNet(pages)
    results, new_state = cli.watch(
        sites, state or {}, fetch=net, user_agent="tos-watch/0.1",
        sleep=lambda s: None, ota_last_commit=lambda o: (ota_dates or {}).get(o["service"]),
        now="2026-12-06T00:00:00+00:00",
    )
    return {r.site_id: r for r in results}, new_state, net


def test_robots_disallow_skips_page():
    pages = {"https://a.example.test/robots.txt": (200, "User-agent: *\nDisallow: /terms\n")}
    res, _, net = run([site("a")], pages)
    assert res["a"].status == tw.ROBOTS
    assert all(u.endswith("robots.txt") for u, _ in net.calls)


def test_robots_missing_404_allows():
    pages = {"https://a.example.test/terms": (200, OK)}
    res, state, _ = run([site("a")], pages)
    assert res["a"].status == tw.FIRST
    assert state["a"]["sha256"]


def test_unreadable_robots_does_not_fetch():
    pages = {"https://a.example.test/robots.txt": (503, "")}
    res, _, net = run([site("a")], pages)
    assert res["a"].status == tw.ROBOTS
    assert len(net.calls) == 1


def test_robots_network_error_does_not_fetch():
    pages = {"https://a.example.test/robots.txt": OSError("timeout")}
    res, _, net = run([site("a")], pages)
    assert res["a"].status == tw.ROBOTS
    assert len(net.calls) == 1


def test_403_is_refused_without_retry():
    pages = {"https://a.example.test/terms": (403, "")}
    res, _, net = run([site("a")], pages)
    assert res["a"].status == tw.REFUSED
    assert "403" in res["a"].detail
    assert sum(1 for u, _ in net.calls if u.endswith("/terms")) == 1


def test_user_agent_is_sent():
    _, _, net = run([site("a")], {"https://a.example.test/terms": (200, OK)})
    assert all(ua == "tos-watch/0.1" for _, ua in net.calls)


def test_state_roundtrip_unchanged_then_changed():
    _, state, _ = run([site("a")], {"https://a.example.test/terms": (200, OK)})
    res, state2, _ = run([site("a")], {"https://a.example.test/terms": (200, OK)}, state)
    assert res["a"].status == tw.UNCHANGED
    res, _, _ = run([site("a")], {"https://a.example.test/terms": (200, CHANGED)}, state2)
    assert res["a"].status == tw.CHANGED


def test_quote_missing_and_empty():
    res, _, _ = run(
        [site("q", clause="「この文言は架空の規約にない文言です」"), site("e")],
        {"https://q.example.test/terms": (200, OK), "https://e.example.test/terms": (200, EMPTY)},
    )
    assert res["q"].status == tw.QUOTE_MISSING and (res["q"].missing, res["q"].total) == (1, 1)
    assert res["e"].status == tw.EMPTY


def test_site_without_url_is_skipped():
    res, _, net = run([site("n", url=None)], {})
    assert "n" not in res and net.calls == []


def test_failed_fetch_keeps_previous_state():
    prev = {"a": {"sha256": "x", "seen_at": "2026-11-29T00:00:00+00:00"}}
    _, state, _ = run([site("a")], {"https://a.example.test/terms": (403, "")}, prev)
    assert state["a"] == prev["a"]


# ---- 3.2 Open Terms Archive ----

OTA = {"collection": "contrib", "service": "eBay", "document": "Terms of Service"}


def test_ota_site_is_not_fetched_and_first_time_is_first():
    res, state, net = run([site("ebay", ota=OTA)], {}, ota_dates={"eBay": "2026-12-01T00:00:00Z"})
    assert net.calls == []
    assert res["ebay"].status == tw.FIRST
    assert state["ebay"]["seen_at"] == "2026-12-06T00:00:00+00:00"


def test_ota_updated_after_last_watch_is_changed():
    prev = {"ebay": {"seen_at": "2026-11-29T00:00:00+00:00"}}
    res, _, _ = run([site("ebay", ota=OTA)], {}, prev, {"eBay": "2026-12-03T10:00:00Z"})
    assert res["ebay"].status == tw.CHANGED
    assert "Open Terms Archive" in res["ebay"].detail and "2026-12-03" in res["ebay"].detail


def test_ota_not_updated_is_unchanged():
    prev = {"ebay": {"seen_at": "2026-11-29T00:00:00+00:00"}}
    res, _, _ = run([site("ebay", ota=OTA)], {}, prev, {"eBay": "2026-11-20T10:00:00Z"})
    assert res["ebay"].status == tw.UNCHANGED


def test_ota_lookup_failure_is_refused():
    prev = {"ebay": {"seen_at": "2026-11-29T00:00:00+00:00"}}
    res, state, _ = run([site("ebay", ota=OTA)], {}, prev, {})
    assert res["ebay"].status == tw.REFUSED
    assert state["ebay"] == prev["ebay"]


def test_ota_commits_url_is_built_from_pack_fields():
    url = cli.ota_commits_url(OTA)
    assert url.startswith("https://api.github.com/repos/OpenTermsArchive/contrib-versions/commits?")
    assert "path=eBay%2FTerms%20of%20Service.md" in url


# ---- main ----


def test_main_writes_markdown_and_state(tmp_path, monkeypatch):
    root = tmp_path
    (root / "packs" / "xx").mkdir(parents=True)
    (root / "packs" / "xx" / "sites.yaml").write_text(
        "sites:\n  - id: a\n    tos:\n      url: https://a.example.test/terms\n"
        "      clause: '「この文言は架空の規約にない文言です」'\n"
    )
    monkeypatch.setattr(cli, "http_get", FakeNet({"https://a.example.test/terms": (200, OK)}))
    monkeypatch.setattr(cli.time, "sleep", lambda s: None)
    state, out = tmp_path / "state.json", tmp_path / "out.md"
    rc = cli.main(["--root", str(root), "--state", str(state), "--out", str(out)])
    assert rc == 0
    assert "| a |" in out.read_text() and "ロボット" not in out.read_text()
    assert "a" in json.loads(state.read_text())
