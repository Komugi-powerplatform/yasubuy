"""規約の見張り（tos_watch）の判定の部品のテスト。ネットワークには触れない。"""

from yasubuy import tos_watch as tw

# ---- 2.1 本文の取り出しと正規化 ----


def test_extract_text_drops_script_style_noscript_and_tags():
    html = (
        "<html><head><style>p{color:red}</style><script>var x='秘密';</script></head>"
        "<body><noscript>JSを有効に</noscript><p>第1条 本規約は&amp;適用されます。</p></body></html>"
    )
    text = tw.extract_text(html)
    assert "秘密" not in text and "color" not in text and "JSを有効に" not in text
    assert "第1条 本規約は&適用されます。" in text


def test_normalize_ignores_width_space_punctuation_and_case():
    a = tw.normalize("「自動化された手段」を、使用してはならない。 Robot")
    b = tw.normalize("自動化された\n手段を使用してはならない robot")
    assert a == b


def test_normalize_fullwidth_ascii():
    assert tw.normalize("ＡＢＣ１２３") == tw.normalize("abc123")


# ---- 2.2 引用の抜き出し ----


def test_quotes_from_kagikakko_and_double_quotes():
    clause = '第5条「ロボットその他の自動化された手段を用いる行為」と "use any robot or spider to access" を禁止'
    qs = tw.extract_quotes(clause)
    assert len(qs) == 2


def test_short_quotes_are_ignored():
    assert tw.extract_quotes("「禁止」とだけある") == []


def test_ellipsis_splits_fragments_and_drops_short_fragments():
    qs = tw.extract_quotes("「ロボットその他の自動化された手段…を用いて当社のサービスにアクセスする行為...等」")
    assert len(qs) == 1
    frags = qs[0]
    assert len(frags) == 2  # 最後の「等」は 8 文字未満なので落ちる
    assert all(len(f) >= 8 for f in frags)


def test_summary_only_clause_has_no_quotes():
    assert tw.extract_quotes("自動での閲覧を禁じる条項がある（要約）") == []


def test_count_missing_quotes():
    text = tw.normalize("当社は、ロボットその他の自動化された手段を用いる行為を禁止します。")
    clause = "「ロボットその他の自動化された手段を用いる行為」「クローラーで情報を収集する行為を禁止」"
    assert tw.count_missing(clause, text) == (1, 2)


def test_quote_matching_across_ellipsis():
    text = tw.normalize("ロボットその他の自動化された手段（クローラー等）を用いて当社のサービスにアクセスする行為")
    clause = "「ロボットその他の自動化された手段…を用いて当社のサービスにアクセスする行為」"
    assert tw.count_missing(clause, text) == (0, 1)


# ---- 2.3 状態の判定 ----

LONG = "あ" * 600


def _judge(**kw):
    base = dict(
        robots_allowed=True,
        http_error=None,
        text=tw.normalize(LONG),
        clause="要約だけ",
        previous_sha=None,
    )
    base.update(kw)
    return tw.judge(**base)


def test_robots_has_top_priority():
    r = _judge(robots_allowed=False, http_error="403", text="")
    assert r.status == tw.ROBOTS


def test_refused():
    assert _judge(http_error="403", text="").status == tw.REFUSED


def test_empty_body():
    assert _judge(text=tw.normalize("読み込み中")).status == tw.EMPTY


def test_quote_missing_beats_changed():
    r = _judge(clause="「この引用は本文にないはずの文言です」", previous_sha="different")
    assert r.status == tw.QUOTE_MISSING
    assert (r.missing, r.total) == (1, 1)


def test_changed_and_unchanged_and_first():
    text = tw.normalize(LONG)
    sha = tw.digest(text)
    assert _judge(previous_sha=None).status == tw.FIRST
    assert _judge(previous_sha=sha).status == tw.UNCHANGED
    assert _judge(previous_sha="other").status == tw.CHANGED
    assert _judge(previous_sha="other").sha256 == sha


# ---- 2.4 結果の Markdown ----


def _res(sid, status, missing=0, total=0, detail=""):
    return tw.Result(site_id=sid, url=f"https://{sid}.example.test/terms", status=status,
                     missing=missing, total=total, detail=detail)


def test_markdown_omits_unchanged_and_first():
    assert tw.render_markdown([_res("a", tw.UNCHANGED), _res("b", tw.FIRST)]) == ""


def test_markdown_orders_by_priority_and_has_no_clause_text():
    md = tw.render_markdown(
        [
            _res("c", tw.CHANGED),
            _res("q", tw.QUOTE_MISSING, 1, 2),
            _res("r", tw.REFUSED, detail="403"),
        ]
    )
    assert md.index("| r |") < md.index("| q |") < md.index("| c |")
    assert "1 / 2" in md
    assert "https://q.example.test/terms" in md
    assert "ロボット" not in md
