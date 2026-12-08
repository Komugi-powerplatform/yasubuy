import datetime as dt
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from yasubuy import checks

ROOT = Path(__file__).resolve().parents[1]
TODAY = dt.date(2026, 12, 6)


@pytest.fixture
def repo(tmp_path):
    """本物のリポジトリを写した作業用のリポジトリ（git や仮想環境は除く）。"""
    dst = tmp_path / "repo"
    shutil.copytree(
        ROOT,
        dst,
        ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__", ".pytest_cache", "runs"),
    )
    return dst


def errors(findings):
    return [f for f in findings if f.level == "error"]


def warnings(findings):
    return [f for f in findings if f.level == "warning"]


def load(p):
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def dump(p, data):
    p.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


# ---------- 問題がない ----------


def test_real_content_has_no_errors(repo):
    findings = (
        checks.check_rules(repo)
        + checks.check_packs(repo, TODAY)
        + checks.check_spec_examples(repo)
    )
    assert errors(findings) == []


# ---------- schema ----------

POLICY_OK = yaml.safe_load((ROOT / "spec/default-policy.yaml").read_text(encoding="utf-8"))


def test_policy_with_personal_settings_is_an_error(repo):
    p = repo / "policy.yaml"
    dump(p, dict(POLICY_OK, receiver={"area": "東京"}))
    assert errors(checks.check_schema(repo, [p]))


def test_valid_policy_passes(repo):
    p = repo / "policy.yaml"
    dump(p, POLICY_OK)
    assert checks.check_schema(repo, [p]) == []


def test_l4_not_excluded_reports_line_number(repo):
    good = {
        "kind": "site",
        "ts": "2026-12-05T17:41:00+09:00",
        "channel": "fleamarket",
        "site": "x",
        "status": "ok",
        "count": 1,
    }
    bad = {
        "kind": "candidate",
        "ts": "2026-12-05T17:45:00+09:00",
        "site": "x",
        "url": "u",
        "target": "listing",
        "cost": {"本体": 1},
        "total": 1,
        "total_has_unknown": False,
        "match": {"result": "一致", "reason": "r"},
        "trust": {"tier": "L4", "l4_rule": "off_platform", "signals": {}, "unverified": []},
        "excluded": False,
    }
    p = repo / "evidence.jsonl"
    p.write_text(
        json.dumps(good, ensure_ascii=False) + "\n" + json.dumps(bad, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    errs = errors(checks.check_schema(repo, [p]))
    assert errs and all(e.where == "2行目" for e in errs)


def test_broken_json_line_is_an_error(repo):
    p = repo / "evidence.jsonl"
    p.write_text("{not json\n", encoding="utf-8")
    errs = errors(checks.check_schema(repo, [p]))
    assert errs and errs[0].where == "1行目"


def test_spec_examples_are_checked(repo):
    p = repo / "spec/policy.md"
    p.write_text(
        p.read_text(encoding="utf-8").replace("show_up_to: L3", "show_up_to: L9"), encoding="utf-8"
    )
    assert errors(checks.check_spec_examples(repo))


# ---------- rules ----------


def test_case_disagreeing_with_rules(repo):
    p = repo / "rules/cases.yaml"
    data = load(p)
    data["cases"][0]["expect"] = "L4"
    dump(p, data)
    errs = errors(checks.check_rules(repo))
    assert any(data["cases"][0]["id"] in e.message for e in errs)


def test_evidence_pointing_nowhere(repo):
    p = repo / "rules/tiers.yaml"
    data = load(p)
    data["signals"]["domain_age_years"]["evidence"] = ["no_such_source"]
    dump(p, data)
    errs = errors(checks.check_rules(repo))
    assert any("domain_age_years" in e.message and "no_such_source" in e.message for e in errs)


def test_rationale_pointing_nowhere(repo):
    p = repo / "rules/tiers.yaml"
    data = load(p)
    data["signals"]["escrow"]["rationale"] = ["no_such_note"]
    dump(p, data)
    assert any("no_such_note" in e.message for e in errors(checks.check_rules(repo)))


def test_unused_signal_in_condition(repo):
    p = repo / "rules/tiers.yaml"
    data = load(p)
    data["tiers"]["store"]["L2"]["all"].append({"signal": "cheap_tld", "eq": False})
    dump(p, data)
    assert any("cheap_tld" in e.message for e in errors(checks.check_rules(repo)))


def test_undefined_signal_in_condition(repo):
    p = repo / "rules/tiers.yaml"
    data = load(p)
    data["tiers"]["store"]["L2"]["all"].append({"signal": "no_such_signal", "eq": True})
    dump(p, data)
    assert any("no_such_signal" in e.message for e in errors(checks.check_rules(repo)))


def test_l4_condition_without_label(repo):
    p = repo / "rules/tiers.yaml"
    data = load(p)
    del data["tiers"]["listing"]["L4"]["any"][0]["label"]
    dump(p, data)
    assert errors(checks.check_rules(repo))


# ---------- packs ----------


def _sites(repo):
    return repo / "packs/jp/sites.yaml"


def test_duplicate_site_id(repo):
    data = load(_sites(repo))
    data["sites"].append(dict(data["sites"][0]))
    dump(_sites(repo), data)
    assert any(data["sites"][0]["id"] in e.message for e in errors(checks.check_packs(repo, TODAY)))


def test_genre_refers_to_missing_site(repo):
    p = repo / "packs/jp/genres.yaml"
    data = load(p)
    data["genres"]["golf"]["sites"].append("no-such-site")
    dump(p, data)
    assert any("no-such-site" in e.message for e in errors(checks.check_packs(repo, TODAY)))


@pytest.mark.parametrize("value", [0, 51, 2.5, "10", True])
def test_genre_detail_limit_out_of_range(repo, value):
    p = repo / "packs/jp/genres.yaml"
    data = load(p)
    data["genres"]["golf"]["detail_limit"] = value
    dump(p, data)
    errs = errors(checks.check_packs(repo, TODAY))
    assert any(e.where == "genres/golf" and "detail_limit" in e.message for e in errs)


@pytest.mark.parametrize("value", [1, 20, 50])
def test_genre_detail_limit_in_range(repo, value):
    p = repo / "packs/jp/genres.yaml"
    data = load(p)
    data["genres"]["golf"]["detail_limit"] = value
    dump(p, data)
    assert errors(checks.check_packs(repo, TODAY)) == []


def test_genre_without_detail_limit_is_ok(repo):
    p = repo / "packs/jp/genres.yaml"
    data = load(p)
    data["genres"]["golf"].pop("detail_limit", None)
    dump(p, data)
    assert errors(checks.check_packs(repo, TODAY)) == []


def test_tos_missing_clause(repo):
    data = load(_sites(repo))
    del data["sites"][0]["tos"]["clause"]
    dump(_sites(repo), data)
    assert errors(checks.check_packs(repo, TODAY))


def test_tos_bad_automated_access_value(repo):
    data = load(_sites(repo))
    data["sites"][0]["tos"]["automated_access"] = "maybe"
    dump(_sites(repo), data)
    assert errors(checks.check_packs(repo, TODAY))


def test_tos_null_url_must_be_unknown(repo):
    data = load(_sites(repo))
    site = next(s for s in data["sites"] if s["tos"]["automated_access"] == "conditional")
    site["tos"]["url"] = None
    dump(_sites(repo), data)
    assert any(site["id"] in e.message for e in errors(checks.check_packs(repo, TODAY)))


def _site_with(data, access):
    return next(s for s in data["sites"] if s["tos"]["automated_access"] == access)


def _age(repo, access, days):
    data = load(_sites(repo))
    site = _site_with(data, access)
    site["tos"]["checked_at"] = TODAY - dt.timedelta(days=days)
    dump(_sites(repo), data)
    return site["id"], checks.check_packs(repo, TODAY)


def test_stale_checked_at_is_a_warning(repo):
    sid, findings = _age(repo, "conditional", 91)
    assert errors(findings) == []
    assert any(sid in w.message and "90 日" in w.message for w in warnings(findings))


def test_checked_at_90_days_is_not_stale(repo):
    _, findings = _age(repo, "conditional", 90)
    assert warnings(findings) == []


def test_prohibited_site_is_stale_after_30_days(repo):
    sid, findings = _age(repo, "prohibited", 31)
    assert any(sid in w.message and "30 日" in w.message for w in warnings(findings))


def test_prohibited_site_30_days_is_not_stale(repo):
    _, findings = _age(repo, "prohibited", 30)
    assert warnings(findings) == []


def test_conditional_site_31_days_is_not_stale(repo):
    _, findings = _age(repo, "conditional", 31)
    assert warnings(findings) == []


def test_tos_ota_requires_service(repo):
    data = load(_sites(repo))
    data["sites"][0]["tos"]["ota"] = {"collection": "contrib", "document": "Terms of Service"}
    dump(_sites(repo), data)
    assert errors(checks.check_packs(repo, TODAY))


def test_tos_ota_on_ebay_is_valid(repo):
    data = load(_sites(repo))
    ebay = next(s for s in data["sites"] if s["id"] == "ebay")
    assert ebay["tos"]["ota"]["service"] == "eBay"
    assert errors(checks.check_packs(repo, TODAY)) == []


def test_scraping_code_in_pack(repo):
    p = _sites(repo)
    lines = p.read_text(encoding="utf-8").splitlines()
    lines.append("# document.querySelector('li')")
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    errs = errors(checks.check_packs(repo, TODAY))
    assert any(e.where == f"{len(lines)}行目" for e in errs)


# ---------- links ----------


def test_broken_relative_link(tmp_path):
    (tmp_path / "a.md").write_text(
        "[ok](b.md) と [ng](missing.md) と [web](https://example.com)\n", encoding="utf-8"
    )
    (tmp_path / "b.md").write_text("x\n", encoding="utf-8")
    errs = errors(checks.check_links(tmp_path))
    assert len(errs) == 1 and "missing.md" in errs[0].message


def test_links_inside_inline_code_are_ignored(tmp_path):
    (tmp_path / "a.md").write_text("Markdown の `](相対パス)` を取り出す\n", encoding="utf-8")
    assert checks.check_links(tmp_path) == []


def test_links_inside_code_blocks_are_ignored(tmp_path):
    (tmp_path / "a.md").write_text("```\n[x](missing.md)\n```\n", encoding="utf-8")
    assert checks.check_links(tmp_path) == []


# ---------- 入口 ----------

CLI = [sys.executable, str(ROOT / "tools/yasubuy_check.py")]


def run_cli(*args):
    return subprocess.run([*CLI, *args], capture_output=True, text=True)


def test_cli_unknown_subcommand_exits_2():
    assert run_cli("nope").returncode == 2


def test_cli_all_on_clean_repo_exits_0(repo):
    (repo / "README.md").write_text("[spec](spec/README.md)\n", encoding="utf-8")
    r = run_cli("--root", str(repo), "--today", "2026-12-06", "all")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "誤り 0 件" in r.stdout


def test_cli_error_exits_1(repo):
    p = repo / "rules/cases.yaml"
    data = load(p)
    data["cases"][0]["expect"] = "L4"
    dump(p, data)
    r = run_cli("--root", str(repo), "rules")
    assert r.returncode == 1
    assert data["cases"][0]["id"] in r.stdout


def test_cli_warning_only_exits_0(repo):
    data = load(_sites(repo))
    data["sites"][0]["tos"]["checked_at"] = dt.date(2026, 1, 1)
    dump(_sites(repo), data)
    r = run_cli("--root", str(repo), "--today", "2026-12-06", "packs")
    assert r.returncode == 0
    assert "警告" in r.stdout


def test_cli_schema_takes_files(repo):
    p = repo / "policy.yaml"
    dump(p, dict(POLICY_OK, receiver={"area": "東京"}))
    assert run_cli("--root", str(repo), "schema", str(p)).returncode == 1


# ---------- 0.2.0: 利用者の差分・売り場の種類・既定の方針 ----------


def test_local_file_is_checked_with_local_schema(repo):
    p = repo / "policy.local.yaml"
    dump(p, {"rules": "rules/tiers.yaml"})
    assert errors(checks.check_schema(repo, [p]))


def test_valid_local_file_passes(repo):
    p = repo / "policy.local.yaml"
    dump(
        p,
        {
            "receiver": {"area": "東京"},
            "trust": {"show_up_to": "L2"},
            "history": [
                {
                    "at": "2026-12-06T16:10:00+09:00",
                    "said": "怪しいのは出さないで",
                    "changes": [{"key": "trust.show_up_to", "from": "L3", "to": "L2"}],
                }
            ],
        },
    )
    assert checks.check_schema(repo, [p]) == []


def test_site_without_channel(repo):
    data = load(_sites(repo))
    del data["sites"][0]["channel"]
    dump(_sites(repo), data)
    assert errors(checks.check_packs(repo, TODAY))


def test_site_with_undefined_channel(repo):
    data = load(_sites(repo))
    data["sites"][0]["channel"] = "nowhere"
    dump(_sites(repo), data)
    errs = errors(checks.check_packs(repo, TODAY))
    assert any(data["sites"][0]["id"] in e.message and "nowhere" in e.message for e in errs)


def test_default_policy_is_valid(repo):
    assert errors(checks.check_default_policy(repo)) == []


def test_default_policy_with_unknown_channel(repo):
    p = repo / "spec/default-policy.yaml"
    data = load(p)
    data["scope"]["optional_channels"] = ["moon"]
    dump(p, data)
    errs = errors(checks.check_default_policy(repo))
    assert any("moon" in e.message for e in errs)
    assert any("moon" in e.message for e in errors(checks.check_all(repo, TODAY)))


def test_default_policy_schema_error(repo):
    p = repo / "spec/default-policy.yaml"
    data = load(p)
    data["trust"]["show_up_to"] = "L9"
    dump(p, data)
    assert errors(checks.check_default_policy(repo))


def test_settings_md_examples_are_checked(repo):
    p = repo / "spec/settings.md"
    p.write_text(
        p.read_text(encoding="utf-8").replace("said: 怪しいのは出さないで", "sad: x"),
        encoding="utf-8",
    )
    assert errors(checks.check_spec_examples(repo))


def test_missing_file_is_an_error_not_a_crash(repo):
    errs = errors(checks.check_schema(repo, [repo / "none.local.yaml", repo / "none.jsonl"]))
    assert len(errs) == 2 and all("ない" in e.message for e in errs)
