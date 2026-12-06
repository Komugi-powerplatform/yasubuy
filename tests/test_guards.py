"""台帳の追記だけの検査と、DCO の検査（判定の関数）のテスト。"""

import json

from yasubuy.guards import Commit, check_dco, check_ledger


def add(i, status="proposed", by="agent", evidence=""):
    return {
        "op": "add",
        "id": f"D-{i:04d}",
        "ts": "2026-12-06T10:00:00+09:00",
        "status": status,
        "decided_by": by,
        "decision": "決定",
        "reason": "理由",
        "evidence": evidence,
        "supersedes": None,
        "refs": [],
        "tags": [],
    }


def approve(i, by="user", evidence="user:「承認」"):
    return {
        "op": "status",
        "id": f"D-{i:04d}",
        "ts": "2026-12-06T11:00:00+09:00",
        "status": "decided",
        "decided_by": by,
        "evidence": evidence,
    }


def withdraw(i):
    return {
        "op": "status",
        "id": f"D-{i:04d}",
        "ts": "2026-12-06T12:00:00+09:00",
        "status": "withdrawn",
        "reason": "置き換え",
        "evidence": "",
        "superseded_by": None,
    }


def text(*recs):
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs)


def msgs(findings):
    return [f.message for f in findings]


# ---------- 台帳: 追記だけ ----------


def test_ledger_append_only_ok():
    base = text(add(1))
    assert check_ledger(base, base + text(add(2), approve(2))) == []


def test_ledger_no_change_ok():
    base = text(add(1))
    assert check_ledger(base, base) == []


def test_ledger_rewritten_line_is_error():
    base = text(add(1), add(2))
    changed = dict(add(1), decision="書き換えた")
    out = check_ledger(base, text(changed, add(2)))
    assert len(out) == 1 and "既存の行が変わった" in out[0].message


def test_ledger_deleted_line_is_error():
    base = text(add(1), add(2))
    out = check_ledger(base, text(add(1)))
    assert len(out) == 1 and "既存の行が変わった" in out[0].message


def test_ledger_no_base_checks_all_lines():
    assert check_ledger(None, text(add(1), approve(1))) == []
    out = check_ledger(None, text(add(1, status="decided", by="agent", evidence="x")))
    assert out and out[0].where == "1 行目"


# ---------- 台帳: 足した行の書式 ----------


def test_ledger_invalid_json_with_line_number():
    base = text(add(1))
    out = check_ledger(base, base + "{壊れた行\n")
    assert len(out) == 1 and out[0].where == "2 行目" and "JSON" in out[0].message


def test_ledger_unknown_op():
    out = check_ledger("", text(dict(add(1), op="edit")))
    assert any("op" in m for m in msgs(out))


def test_ledger_unknown_status_value():
    out = check_ledger("", text(add(1, status="done")))
    assert any("status" in m for m in msgs(out))


def test_ledger_add_missing_field():
    rec = add(1)
    del rec["reason"]
    out = check_ledger("", text(rec))
    assert any("reason" in m for m in msgs(out))


def test_ledger_duplicate_id_counts_base_lines():
    base = text(add(1))
    out = check_ledger(base, base + text(add(1)))
    assert len(out) == 1 and out[0].where == "2 行目" and "D-0001" in out[0].message


def test_ledger_status_must_refer_to_earlier_add():
    out = check_ledger("", text(approve(9)))
    assert len(out) == 1 and "D-0009" in out[0].message


def test_ledger_status_missing_field():
    rec = approve(1)
    del rec["evidence"]
    out = check_ledger(text(add(1)), text(add(1), rec))
    assert any("evidence" in m for m in msgs(out))


def test_ledger_withdraw_line_without_decided_by_ok():
    base = text(add(1))
    assert check_ledger(base, base + text(withdraw(1))) == []


# ---------- 台帳: 決定にできるのは人だけ ----------


def test_ledger_agent_cannot_decide():
    out = check_ledger("", text(add(1, status="decided", by="agent", evidence="x")))
    assert len(out) == 1 and "user だけ" in out[0].message


def test_ledger_agent_cannot_approve():
    base = text(add(1))
    out = check_ledger(base, base + text(approve(1, by="agent")))
    assert len(out) == 1 and "user だけ" in out[0].message


def test_ledger_decided_needs_evidence():
    base = text(add(1))
    out = check_ledger(base, base + text(approve(1, evidence="  ")))
    assert len(out) == 1 and "根拠" in out[0].message


def test_ledger_errors_are_errors():
    out = check_ledger("", "{\n")
    assert out[0].level == "error" and out[0].file == "docs/decisions/decisions.jsonl"


# ---------- DCO ----------


def commit(
    sha="a" * 40, name="Alice Example", email="alice@example.test", subject="件名", body=None
):
    if body is None:
        body = f"{subject}\n\nSigned-off-by: {name} <{email}>\n"
    return Commit(sha=sha, author_name=name, author_email=email, subject=subject, body=body)


def test_dco_signed_ok():
    assert check_dco([commit(), commit(sha="b" * 40)]) == []


def test_dco_missing_signoff_reports_sha_and_subject():
    c = commit(sha="1234567" + "0" * 33, subject="規則を足す", body="規則を足す\n")
    out = check_dco([commit(), c])
    assert len(out) == 1
    assert "1234567" in out[0].where and "規則を足す" in out[0].where
    assert out[0].level == "error"


def test_dco_other_name_is_error():
    c = commit(body="x\n\nSigned-off-by: Bob <alice@example.test>\n")
    assert len(check_dco([c])) == 1


def test_dco_other_email_is_error():
    c = commit(body="x\n\nSigned-off-by: Alice Example <bob@example.test>\n")
    assert len(check_dco([c])) == 1


def test_dco_case_and_spaces_ignored():
    c = commit(body="x\n\nSigned-off-by:   alice example   <ALICE@Example.TEST>  \n")
    assert check_dco([c]) == []


def test_dco_one_of_several_signoffs_matches():
    c = commit(
        body="x\n\nSigned-off-by: Bob <bob@example.test>\nSigned-off-by: Alice Example <alice@example.test>\n"
    )
    assert check_dco([c]) == []


def test_dco_signoff_must_be_its_own_line():
    c = commit(body="x と書いた Signed-off-by: Alice Example <alice@example.test> のつもり\n")
    assert len(check_dco([c])) == 1
