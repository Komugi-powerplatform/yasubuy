"""評価用データ（eval/）の抜き出し・正解・採点・凍結・検査（openspec の eval-set）。

- 抜き出すのは決まった項目だけ。題名・判定の理由・note・検索語はページの本文の写しになるので入れない（原則 10）
- 出品や店の URL も入れない。実在の出品を段と並べると名指しになる（原則 7・決定 D-0071）
- 正解はメンテナーが付ける（GOVERNANCE）。道具は発言の原文があるときだけ書き足し、規則の判定を正解にしない
- 凍結した版は変えない（check_frozen）

ファイルの読み書きと git の呼び出しは入口（tools/yasubuy_eval.py・tools/yasubuy_check.py）。
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from . import areas as ar
from . import privacy as pv
from . import settings as st
from .checks import Finding, _rel, _schema_errors, _validator, check_schema
from .tiers import evaluate_tier

SPEC_VERSION = "0.2.0"
TIERS = ("L1", "L2", "L3", "L4")
ITEM_FIELDS = (
    "id",
    "case",
    "site",
    "ts",
    "target",
    "receipt",
    "price_kind",
    "total",
    "total_has_unknown",
    "signals",
    "unverified",
    "recorded_tier",
    "match_result",
    "spec_version",
)
ITEM_SCHEMA = "eval/schema/item.schema.json"
LABEL_SCHEMA = "eval/schema/label.schema.json"
_DATE_PREFIX = re.compile(r"^\d{8}-\d{4}-")
_VERSION_DIR = re.compile(r"^eval/(v[0-9]+)/")


class EvalError(Exception):
    pass


def case_name(dirname: str) -> str:
    """調査のディレクトリ名から日時の部分を除く（例: 20261208-2355-switch-oled → switch-oled）。"""
    return _DATE_PREFIX.sub("", dirname)


def read_jsonl(p: Path) -> list:
    if not p.is_file():
        return []
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(p: Path, rows: list) -> None:
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


# ---------------- 抜き出し ----------------


def _item(case: str, n: int, row: dict) -> dict:
    trust = row["trust"]
    item = {
        "id": f"{case}#{n}",
        "case": case,
        "site": row["site"],
        "ts": row["ts"],
        "target": row["target"],
        "receipt": row.get("receipt"),
        "price_kind": row.get("price_kind"),
        "total": row["total"],
        "total_has_unknown": row["total_has_unknown"],
        "signals": dict(trust["signals"]),
        "unverified": list(trust["unverified"]),
        "recorded_tier": trust["tier"],
        "match_result": row["match"]["result"],
        "spec_version": SPEC_VERSION,
    }
    return {k: v for k, v in item.items() if not (k in ("receipt", "price_kind") and v is None)}


def _area_terms(root: Path, local: dict) -> tuple[list[str], list[str]]:
    default = st.load_default(root)
    area, nearby = st.receiver_codes(root, default, local)
    codes = ([area] if area else []) + nearby
    if not codes:
        raise EvalError(
            "利用者の差分に受け取りの地域がないので、地域が残っていないかを確かめられない。書かない"
        )
    return pv.terms(ar.load(root, default.get("pack", "jp")), codes)


def extract(root: Path, run_dirs: list[Path], local: dict) -> list[dict]:
    """調査のディレクトリの証拠の記録から、候補の行ごとに評価の項目を作る。誤りがあれば EvalError。"""
    plain, romaji = _area_terms(root, local)
    errors: list[str] = []
    items: list[dict] = []
    for d in run_dirs:
        p = d / "evidence.jsonl"
        name = d.name
        if not p.is_file():
            errors.append(f"{name}: evidence.jsonl がない")
            continue
        found = [f for f in check_schema(root, [p]) if f.level == "error"]
        if found:
            errors.append(f"{name}: 書式の検査で誤りが {len(found)} 件ある")
            continue
        rows = read_jsonl(p)
        run = next((r for r in rows if r.get("kind") == "run"), {})
        if run.get("spec_version") != SPEC_VERSION:
            errors.append(
                f"{name}: spec の版が {SPEC_VERSION} でない（{run.get('spec_version')!r}）"
            )
            continue
        case = case_name(name)
        cands = [r for r in rows if r.get("kind") == "candidate"]
        items += [_item(case, n, r) for n, r in enumerate(cands, 1)]
    ids = [i["id"] for i in items]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        errors.append(f"id が重なる: {', '.join(dup)}")
    for it in items:
        for key, s in pv._strings(it):
            if pv._hit(s, plain, romaji):
                errors.append(f"{it['id']} の {key} に受け取りの地域か手渡しの範囲の地名がある")
    if errors:
        raise EvalError("\n".join(errors))
    return items


def item_errors(root: Path, items: list[dict]) -> list[Finding]:
    v = _validator(root, ITEM_SCHEMA)
    out: list[Finding] = []
    for i, it in enumerate(items, 1):
        out += _schema_errors(v, it, "items.jsonl", f"{i}行目")
    return out


# ---------------- 正解 ----------------


def add_labels(
    items: list[dict], labels: list[dict], pairs: dict[str, str], said, ts: str, frozen: bool
) -> list[dict]:
    """メンテナーの発言の原文つきで、正解の行を作る。1 つでも誤りがあれば何も返さない（EvalError）。"""
    if frozen:
        raise EvalError("凍結した版には正解を書かない")
    if not isinstance(said, str) or not said.strip():
        raise EvalError("メンテナーの発言の原文（--said）がない正解は書かない")
    if not pairs:
        raise EvalError("正解（id=段）がない")
    known = {i["id"] for i in items}
    done = {lab["id"] for lab in labels}
    errors: list[str] = []
    for pid, tier in pairs.items():
        if pid not in known:
            errors.append(f"{pid} は項目にない")
        elif pid in done:
            errors.append(f"{pid} にはすでに正解がある")
        if tier not in TIERS:
            errors.append(f"{pid} の段 {tier!r} は {' / '.join(TIERS)} のどれか")
    if errors:
        raise EvalError("\n".join(errors))
    return [{"id": pid, "tier": tier, "said": said, "ts": ts} for pid, tier in pairs.items()]


def unlabeled_ids(items: list[dict], labels: list[dict]) -> list[str]:
    done = {lab["id"] for lab in labels}
    return [i["id"] for i in items if i["id"] not in done]


# ---------------- 採点 ----------------


def score(rules: dict, items: list[dict], labels: list[dict]) -> dict:
    """いまの規則で判定し直し、正解と比べる。"""
    gold = {lab["id"]: lab["tier"] for lab in labels}
    per = {t: {"labeled": 0, "correct": 0, "rate": None} for t in TIERS}
    confusion = {g: {p: 0 for p in TIERS} for g in TIERS}
    drift: list[str] = []
    unlabeled = 0
    for it in items:
        pred = evaluate_tier(rules, it["target"], it["signals"]).tier
        if pred != it["recorded_tier"]:
            drift.append(it["id"])
        g = gold.get(it["id"])
        if g is None:
            unlabeled += 1
            continue
        per[g]["labeled"] += 1
        per[g]["correct"] += int(pred == g)
        confusion[g][pred] += 1
    for t in TIERS:
        if per[t]["labeled"]:
            per[t]["rate"] = per[t]["correct"] / per[t]["labeled"]
    return {
        "items": len(items),
        "unlabeled": unlabeled,
        "per_tier": per,
        "confusion": confusion,
        "drift": drift,
    }


def format_score(s: dict) -> str:
    lines = [
        f"項目: {s['items']}　正解のない項目: {s['unlabeled']}",
        "",
        "| 正解の段 | 正しく判定できた割合 |",
        "|---|---|",
    ]
    for t in TIERS:
        p = s["per_tier"][t]
        rate = "—" if p["rate"] is None else f"{p['correct']}/{p['labeled']}（{p['rate']:.2f}）"
        lines.append(f"| {t} | {rate} |")
    lines += [
        "",
        "取り違えの表（行: 正解の段、列: 規則の段）",
        "",
        "| 正解＼規則 | " + " | ".join(TIERS) + " |",
        "|---" * (len(TIERS) + 1) + "|",
    ]
    for g in TIERS:
        lines.append(f"| {g} | " + " | ".join(str(s["confusion"][g][p]) for p in TIERS) + " |")
    lines += ["", f"記録のときの段といまの規則の段がずれた項目: {len(s['drift'])}"]
    if s["drift"]:
        lines.append("  " + ", ".join(s["drift"]))
    return "\n".join(lines)


# ---------------- 検査 ----------------


def _read_rows(p: Path, file: str) -> tuple[list, list[Finding]]:
    rows, out = [], []
    for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append((i, json.loads(line)))
        except json.JSONDecodeError as e:
            out.append(Finding("error", file, f"{i}行目", f"JSON として読めない: {e.msg}"))
    return rows, out


def check_eval(root: Path) -> list[Finding]:
    """eval/<版>/ の項目と正解が書式に従い、id が食い違わないかを確かめる。"""
    base = root / "eval"
    if not base.is_dir():
        return []
    item_v = _validator(root, ITEM_SCHEMA)
    label_v = _validator(root, LABEL_SCHEMA)
    out: list[Finding] = []
    for vdir in sorted(
        d for d in base.iterdir() if d.is_dir() and re.fullmatch(r"v[0-9]+", d.name)
    ):
        ip, lp = vdir / "items.jsonl", vdir / "labels.jsonl"
        iname, lname = _rel(root, ip), _rel(root, lp)
        if not ip.is_file():
            out.append(Finding("error", iname, "", "項目のファイルがない"))
            continue
        irows, errs = _read_rows(ip, iname)
        out += errs
        ids: list[str] = []
        for i, it in irows:
            out += _schema_errors(item_v, it, iname, f"{i}行目")
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                if it["id"] in ids:
                    out.append(Finding("error", iname, f"{i}行目", f"id {it['id']} が重なる"))
                ids.append(it["id"])
        lrows, errs = _read_rows(lp, lname) if lp.is_file() else ([], [])
        out += errs
        labeled: set[str] = set()
        for i, lab in lrows:
            out += _schema_errors(label_v, lab, lname, f"{i}行目")
            if not isinstance(lab, dict) or not isinstance(lab.get("id"), str):
                continue
            if lab["id"] not in ids:
                out.append(
                    Finding("error", lname, f"{i}行目", f"正解の id {lab['id']} が項目にない")
                )
            if lab["id"] in labeled:
                out.append(
                    Finding("error", lname, f"{i}行目", f"id {lab['id']} の正解が 2 行以上ある")
                )
            labeled.add(lab["id"])
        if (vdir / "FROZEN").is_file():
            missing = [i for i in ids if i not in labeled]
            if missing:
                out.append(
                    Finding(
                        "error",
                        _rel(root, vdir / "FROZEN"),
                        "",
                        f"凍結した版に正解のない項目が {len(missing)} 件ある",
                    )
                )
    return out


def check_frozen(base: dict[str, str], head: dict[str, str]) -> list[Finding]:
    """Base で FROZEN があった版のファイルが、head でも同じかを確かめる。引数は eval/ の下のパス→中身。"""
    frozen = {m.group(1) for p in base if (m := _VERSION_DIR.match(p)) and p.endswith("/FROZEN")}
    out: list[Finding] = []
    paths = sorted(set(base) | set(head))
    for p in paths:
        m = _VERSION_DIR.match(p)
        if not m or m.group(1) not in frozen:
            continue
        if p not in head:
            out.append(Finding("error", p, "", f"凍結した版 {m.group(1)} のファイルが消えた"))
        elif p not in base:
            out.append(Finding("error", p, "", f"凍結した版 {m.group(1)} にファイルが足された"))
        elif base[p] != head[p]:
            out.append(Finding("error", p, "", f"凍結した版 {m.group(1)} のファイルが変わった"))
    return out
