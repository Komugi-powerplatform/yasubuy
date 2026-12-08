"""リポジトリの中身の検査（openspec の content-checks）。

各検査は Finding の一覧を返す。表示と終了コードは入口（tools/yasubuy_check.py）が決める。
"""

from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import dataclass
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

from . import cost
from .tiers import RuleError, evaluate_tier

STALE_DAYS = 90
STALE_DAYS_PROHIBITED = 30  # 自動での閲覧を禁じるサイトは、規約の変化を早く拾う
DETAIL_LIMIT_MIN, DETAIL_LIMIT_MAX = 1, 50  # ジャンルの詳細のページの上限（D-0051）
SCRAPING_MARKERS = ("querySelector", "fetch(", "DOMParser", "innerText", "document.")
ACCESS_VALUES = ("allowed", "conditional", "prohibited", "unknown")


@dataclass(frozen=True)
class Finding:
    level: str  # "error" | "warning"
    file: str
    where: str
    message: str


def _rel(root: Path, p: Path) -> str:
    try:
        return str(p.resolve().relative_to(root.resolve()))
    except ValueError:
        return str(p)


def _load_yaml(p: Path):
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def _jsonable(data):
    """YAML の日付などを JSON Schema で扱える形（文字列）にする。"""
    return json.loads(json.dumps(data, default=str, ensure_ascii=False))


def _validator(root: Path, rel: str) -> Draft202012Validator:
    return Draft202012Validator(json.loads((root / rel).read_text(encoding="utf-8")))


def _schema_errors(validator, data, file: str, where: str, label=lambda path: "") -> list[Finding]:
    out = []
    for e in sorted(validator.iter_errors(data), key=lambda e: list(e.absolute_path)):
        path = "/".join(str(x) for x in e.absolute_path) or "(全体)"
        out.append(
            Finding(
                "error", file, where or path, f"{label(list(e.absolute_path))}{path}: {e.message}"
            )
        )
    return out


# ---------------- schema ----------------


def check_schema(root: Path, files: list[Path]) -> list[Finding]:
    policy = _validator(root, "spec/schema/policy.schema.json")
    local = _validator(root, "spec/schema/policy.local.schema.json")
    evidence = _validator(root, "spec/schema/evidence.schema.json")
    out: list[Finding] = []
    for p in files:
        name = _rel(root, p)
        if not p.is_file():
            out.append(Finding("error", name, "", "ファイルがない"))
            continue
        if p.suffix == ".jsonl":
            for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError as e:
                    out.append(Finding("error", name, f"{i}行目", f"JSON として読めない: {e.msg}"))
                    continue
                out += _schema_errors(evidence, row, name, f"{i}行目")
                if isinstance(row, dict) and row.get("kind") == "candidate":
                    out += [Finding("error", name, f"{i}行目", m) for m in cost.row_errors(row)]
        elif p.name.endswith((".local.yaml", ".local.yml")):
            out += _schema_errors(local, _jsonable(_load_yaml(p) or {}), name, "")
        elif p.suffix in (".yaml", ".yml"):
            out += _schema_errors(policy, _jsonable(_load_yaml(p)), name, "")
        else:
            out.append(
                Finding(
                    "error",
                    name,
                    "",
                    "検査できるのは .yaml（方針）・.local.yaml（利用者の差分）・.jsonl（証拠の記録）だけ",
                )
            )
    return out


def check_spec_examples(root: Path) -> list[Finding]:
    """Spec の文書の中の例を、それぞれのスキーマで検査する。"""
    out: list[Finding] = []
    policy_md = root / "spec/policy.md"
    for i, block in enumerate(
        re.findall(r"```yaml\n(.*?)```", policy_md.read_text(encoding="utf-8"), re.S), 1
    ):
        out += _schema_errors(
            _validator(root, "spec/schema/policy.schema.json"),
            _jsonable(yaml.safe_load(block)),
            "spec/policy.md",
            f"yaml の例 {i}",
        )
    settings_md = root / "spec/settings.md"
    if settings_md.exists():
        for i, block in enumerate(
            re.findall(r"```yaml\n(.*?)```", settings_md.read_text(encoding="utf-8"), re.S), 1
        ):
            out += _schema_errors(
                _validator(root, "spec/schema/policy.local.schema.json"),
                _jsonable(yaml.safe_load(block)),
                "spec/settings.md",
                f"yaml の例 {i}",
            )
    evidence_md = root / "spec/evidence.md"
    validator = _validator(root, "spec/schema/evidence.schema.json")
    for i, block in enumerate(
        re.findall(r"```json\n(.*?)\n```", evidence_md.read_text(encoding="utf-8"), re.S), 1
    ):
        try:
            row = json.loads(block)
        except json.JSONDecodeError as e:
            out.append(
                Finding(
                    "error", "spec/evidence.md", f"json の例 {i}", f"JSON として読めない: {e.msg}"
                )
            )
            continue
        out += _schema_errors(validator, row, "spec/evidence.md", f"json の例 {i}")
    return out


# ---------------- rules ----------------


def _conditions(cond):
    """条件の木から、信号を使う葉をすべて取り出す。"""
    if not isinstance(cond, dict):
        return
    if "signal" in cond:
        yield cond
    for key in ("all", "any"):
        for c in cond.get(key, []):
            yield from _conditions(c)


def check_rules(root: Path) -> list[Finding]:
    f_rules, f_cases = "rules/tiers.yaml", "rules/cases.yaml"
    rules = _load_yaml(root / f_rules)
    out: list[Finding] = []
    sources, notes = rules.get("sources", {}), rules.get("notes", {})
    signals, thresholds = rules.get("signals", {}), rules.get("thresholds", {})

    for name, sig in signals.items():
        for key in sig.get("evidence", []) or []:
            if key not in sources:
                out.append(
                    Finding(
                        "error",
                        f_rules,
                        f"signals/{name}",
                        f"信号 {name} の evidence {key} が sources にない",
                    )
                )
        for key in sig.get("rationale", []) or []:
            if key not in notes:
                out.append(
                    Finding(
                        "error",
                        f_rules,
                        f"signals/{name}",
                        f"信号 {name} の rationale {key} が notes にない",
                    )
                )

    for target, spec in rules.get("tiers", {}).items():
        for tier in spec.get("order", []):
            cond = spec.get(tier, {})
            where = f"tiers/{target}/{tier}"
            if tier == "L4":
                for i, rule in enumerate(cond.get("any", [])):
                    for key in ("id", "label"):
                        if not rule.get(key):
                            out.append(
                                Finding(
                                    "error",
                                    f_rules,
                                    f"{where}/any/{i}",
                                    f"L4 の条件に {key} がない",
                                )
                            )
            for leaf in _conditions(cond):
                name = leaf["signal"]
                if name not in signals:
                    out.append(
                        Finding("error", f_rules, where, f"未定義の信号 {name} を使っている")
                    )
                elif signals[name].get("status") == "unused":
                    out.append(
                        Finding(
                            "error",
                            f_rules,
                            where,
                            f"使わないことにした信号 {name}（status: unused）を使っている",
                        )
                    )
                gte = leaf.get("gte")
                if isinstance(gte, str) and gte not in thresholds:
                    out.append(
                        Finding("error", f_rules, where, f"未定義のしきい値 {gte} を使っている")
                    )

    if any(f.level == "error" for f in out):
        return out  # 規則が壊れているあいだは、例の照合をしない

    for case in _load_yaml(root / f_cases).get("cases", []):
        cid = case.get("id", "?")
        try:
            got = evaluate_tier(rules, case["target"], case["signals"]).tier
        except RuleError as e:
            out.append(Finding("error", f_cases, cid, f"例 {cid} を判定できない: {e}"))
            continue
        if got != case.get("expect"):
            out.append(
                Finding(
                    "error",
                    f_cases,
                    cid,
                    f"例 {cid} は {case.get('expect')} のはずが、規則では {got}",
                )
            )
    return out


# ---------------- packs ----------------


def check_packs(root: Path, today: dt.date) -> list[Finding]:
    out: list[Finding] = []
    validator = _validator(root, "packs/schema/sites.schema.json")
    for sites_file in sorted((root / "packs").glob("*/sites.yaml")):
        name = _rel(root, sites_file)
        data = _jsonable(_load_yaml(sites_file))
        sites = data.get("sites", []) if isinstance(data, dict) else []

        def label(path, sites=sites):
            if (
                len(path) >= 2
                and path[0] == "sites"
                and isinstance(path[1], int)
                and path[1] < len(sites)
            ):
                return f"サイト {sites[path[1]].get('id', '?')}: "
            return ""

        out += _schema_errors(validator, data, name, "", label)

        channels = set((data.get("channels") or {}) if isinstance(data, dict) else {})
        seen: set[str] = set()
        for s in sites:
            sid = s.get("id")
            if sid in seen:
                out.append(
                    Finding("error", name, f"sites/{sid}", f"サイトの id {sid} が重複している")
                )
            seen.add(sid)
            channel = s.get("channel")
            if channel is not None and channel not in channels:
                out.append(
                    Finding(
                        "error",
                        name,
                        f"sites/{sid}",
                        f"サイト {sid} の channel {channel} が、パックの channels に定義されていない",
                    )
                )
            tos = s.get("tos") or {}
            checked = tos.get("checked_at")
            limit = (
                STALE_DAYS_PROHIBITED if tos.get("automated_access") == "prohibited" else STALE_DAYS
            )
            try:
                age = (today - dt.date.fromisoformat(str(checked))).days
            except ValueError:
                continue  # 日付の形の誤りはスキーマが報告する
            if age > limit:
                out.append(
                    Finding(
                        "warning",
                        name,
                        f"sites/{sid}",
                        f"サイト {sid} の規約の確認日 {checked} から {age} 日たっている（{limit} 日を過ぎたら未確認として扱う）",
                    )
                )

        genres_file = sites_file.with_name("genres.yaml")
        if genres_file.exists():
            for g, v in (_load_yaml(genres_file).get("genres") or {}).items():
                limit = v.get("detail_limit")
                if limit is not None and (
                    type(limit) is not int or not DETAIL_LIMIT_MIN <= limit <= DETAIL_LIMIT_MAX
                ):
                    out.append(
                        Finding(
                            "error",
                            _rel(root, genres_file),
                            f"genres/{g}",
                            f"ジャンル {g} の detail_limit {limit!r} は {DETAIL_LIMIT_MIN}〜{DETAIL_LIMIT_MAX} の整数でない",
                        )
                    )
                for sid in v.get("sites", []):
                    if sid not in seen:
                        out.append(
                            Finding(
                                "error",
                                _rel(root, genres_file),
                                f"genres/{g}",
                                f"ジャンル {g} が、ないサイト {sid} を参照している",
                            )
                        )

    for p in sorted((root / "packs").rglob("*")):
        if not p.is_file() or p.suffix not in (".yaml", ".yml", ".json", ".md", ".txt"):
            continue
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            hit = next((m for m in SCRAPING_MARKERS if m in line), None)
            if hit:
                out.append(
                    Finding(
                        "error",
                        _rel(root, p),
                        f"{i}行目",
                        f"取得用のコードと思われる記述（{hit}）がある。パックに置けるのは検索 URL の型と項目の定義だけ",
                    )
                )
    return out


# ---------------- default policy ----------------


def check_default_policy(root: Path) -> list[Finding]:
    """既定の方針を方針のスキーマで検査し、範囲がパックの売り場の種類とサイトを指すかを確かめる。"""
    f = "spec/default-policy.yaml"
    data = _jsonable(_load_yaml(root / f))
    out = _schema_errors(_validator(root, "spec/schema/policy.schema.json"), data, f, "")
    if out or not isinstance(data, dict):
        return out
    pack = _load_yaml(root / "packs" / data["pack"] / "sites.yaml") or {}
    channels = set(pack.get("channels") or {})
    sites = {s.get("id") for s in pack.get("sites", [])}
    scope = data["scope"]
    for key in ("required_channels", "genre_channels", "optional_channels", "exclude_channels"):
        for c in scope.get(key, []):
            if c not in channels:
                out.append(
                    Finding(
                        "error", f, f"scope/{key}", f"売り場の種類 {c} がパックに定義されていない"
                    )
                )
    for sid in scope.get("exclude_sites", []):
        if sid not in sites:
            out.append(Finding("error", f, "scope/exclude_sites", f"サイト {sid} がパックにない"))
    return out


# ---------------- links ----------------

LINK = re.compile(r"\]\(([^)\s#]+)(#[^)\s]*)?\)")
SKIP_DIRS = {".git", ".venv", "node_modules", ".pytest_cache"}


def check_links(root: Path) -> list[Finding]:
    out: list[Finding] = []
    for p in sorted(root.rglob("*.md")):
        if SKIP_DIRS & set(p.relative_to(root).parts):
            continue
        in_code = False
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if line.lstrip().startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                continue
            for m in LINK.finditer(re.sub(r"`[^`]*`", "", line)):  # インラインのコードは見ない
                target = m.group(1)
                if re.match(r"^[a-z][a-z0-9+.-]*:", target):
                    continue  # https: や mailto: は見ない
                if not (p.parent / target).exists():
                    out.append(
                        Finding("error", _rel(root, p), f"{i}行目", f"リンク先 {target} がない")
                    )
    return out


# ---------------- skills ----------------

SKILL_NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SKILL_MAX_LINES = 500
REPO_PATH = re.compile(r"`((?:spec|rules|packs|tools)/[^`\s{}*<>]+)`")


def _skill_front(text: str):
    """SKILL.md の前置き（YAML）を返す。なければ None。"""
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    if end < 0:
        return None
    try:
        data = yaml.safe_load(text[4:end])
    except yaml.YAMLError:
        return None
    return data if isinstance(data, dict) else None


def check_skills(root: Path) -> list[Finding]:
    """skills/ の各スキルの前置き・行数・取得用のコード・名指ししたファイルを検査する。"""
    out: list[Finding] = []
    base = root / "skills"
    if not base.is_dir():
        return out
    for skill_md in sorted(base.glob("*/SKILL.md")):
        d = skill_md.parent
        rel = _rel(root, skill_md)
        text = skill_md.read_text(encoding="utf-8")
        front = _skill_front(text)
        if front is None:
            out.append(
                Finding("error", rel, "", "YAML の前置き（--- で囲んだ name と description）がない")
            )
        else:
            name = front.get("name")
            if (
                not isinstance(name, str)
                or not (1 <= len(name) <= 64)
                or not SKILL_NAME.match(name)
            ):
                out.append(
                    Finding(
                        "error",
                        rel,
                        "name",
                        "name は 1〜64 文字の小文字の英数字とハイフン（先頭・末尾・連続のハイフンは不可）",
                    )
                )
            elif name != d.name:
                out.append(
                    Finding(
                        "error", rel, "name", f"name（{name}）がディレクトリ名（{d.name}）と違う"
                    )
                )
            desc = front.get("description")
            if not isinstance(desc, str) or not (1 <= len(desc.strip()) and len(desc) <= 1024):
                out.append(Finding("error", rel, "description", "description は 1〜1024 文字"))
        if len(text.splitlines()) > SKILL_MAX_LINES:
            out.append(Finding("error", rel, "", f"SKILL.md は {SKILL_MAX_LINES} 行以下にする"))
        for f in sorted(p for p in d.rglob("*") if p.is_file()):
            frel = _rel(root, f)
            try:
                lines = f.read_text(encoding="utf-8").splitlines()
            except UnicodeDecodeError:
                continue
            for i, line in enumerate(lines, 1):
                hits = [m for m in SCRAPING_MARKERS if m in line]
                if hits:
                    out.append(
                        Finding(
                            "error",
                            frel,
                            f"{i}行目",
                            f"取得用のコードの印 {'・'.join(hits)} がある",
                        )
                    )
                for m in REPO_PATH.finditer(line):
                    target = m.group(1).split("#")[0].rstrip(".,、。")
                    if not (root / target).exists():
                        out.append(
                            Finding(
                                "error", frel, f"{i}行目", f"名指ししたファイル {target} がない"
                            )
                        )
    return out


# ---------------- areas ----------------


def check_areas(root: Path) -> list[Finding]:
    """各パックの地域の台帳と、{area} を使うサイトの area_key を確かめる。"""
    out: list[Finding] = []
    validator = _validator(root, "packs/schema/areas.schema.json")
    for sites_file in sorted((root / "packs").glob("*/sites.yaml")):
        pack = sites_file.parent
        sites_data = _load_yaml(sites_file) or {}
        region = str(sites_data.get("region", pack.name))
        area_sites = [
            s for s in sites_data.get("sites") or [] if "{area}" in (s.get("search_url") or "")
        ]
        areas_file = pack / "areas.yaml"
        name = _rel(root, areas_file)
        if not areas_file.exists():
            if area_sites:
                out.append(
                    Finding(
                        "error",
                        _rel(root, sites_file),
                        "",
                        f"{{area}} を使うサイトがあるのに {name} がない",
                    )
                )
            continue
        data = _jsonable(_load_yaml(areas_file))
        errs = _schema_errors(validator, data, name, "")
        if errs:
            out += errs
            continue
        items = data["areas"]
        codes = {a["code"] for a in items}
        prefix = region.upper() + "-"
        names: dict[str, str] = {}
        for a in items:
            code = a["code"]
            if not code.startswith(prefix):
                out.append(
                    Finding(
                        "error",
                        name,
                        f"areas/{code}",
                        f"{code} の頭がパックの国（{region}）と合わない",
                    )
                )
            for n in (code, a["name"], a["short"], a["romaji"]):
                k = str(n).casefold()
                if k in names and names[k] != code:
                    out.append(
                        Finding(
                            "error", name, f"areas/{code}", f"名前 {n} が {names[k]} と重なっている"
                        )
                    )
                names.setdefault(k, code)
        by_code = {a["code"]: a for a in items}
        for a in items:
            for n in a["neighbors"]:
                if n not in codes:
                    out.append(
                        Finding(
                            "error",
                            name,
                            f"areas/{a['code']}",
                            f"{a['code']} の隣 {n} が台帳にない",
                        )
                    )
                elif a["code"] not in by_code[n]["neighbors"]:
                    out.append(
                        Finding(
                            "error",
                            name,
                            f"areas/{a['code']}",
                            f"{a['code']} の隣に {n} があるが、{n} の隣に {a['code']} がない（片方向）",
                        )
                    )
        for x in data.get("no_road") or []:
            p, q = x["pair"]
            if p not in by_code or q not in by_code or q not in by_code[p]["neighbors"]:
                out.append(
                    Finding("error", name, "no_road", f"no_road の組 {p}・{q} が隣の組でない")
                )
        for s in area_sites:
            key = s.get("area_key")
            if not key:
                out.append(
                    Finding(
                        "error",
                        _rel(root, sites_file),
                        f"sites/{s.get('id')}",
                        f"サイト {s.get('id')} は {{area}} を使うのに area_key がない",
                    )
                )
            elif not all(key in a for a in items):
                out.append(
                    Finding(
                        "error",
                        _rel(root, sites_file),
                        f"sites/{s.get('id')}",
                        f"サイト {s.get('id')} の area_key {key} が地域の台帳の項目にない",
                    )
                )
    return out


# ---------------- all ----------------


def check_all(root: Path, today: dt.date) -> list[Finding]:
    return (
        check_spec_examples(root)
        + check_default_policy(root)
        + check_rules(root)
        + check_packs(root, today)
        + check_skills(root)
        + check_areas(root)
        + check_links(root)
    )
