"""費用の出どころと総額（openspec の cost-total）。

総額は LLM に暗算させず、ここで計算する。記録の検査（check schema）も同じ関数で食い違いを探す。
"""

from __future__ import annotations

UNKNOWN = "不明"
BASES = ("shown", "estimated", "unknown")


class CostError(Exception):
    pass


def _is_number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def errors(cost: dict, basis: dict | None = None) -> list[str]:
    """費用の値と出どころの食い違いを返す。"""
    out: list[str] = []
    for k, v in cost.items():
        if not _is_number(v) and v != UNKNOWN:
            out.append(f"費用 {k} の値 {v!r} は数値か「{UNKNOWN}」にする")
    if basis is not None and not isinstance(basis, dict):
        out.append(
            f'cost_basis は項目ごとの辞書にする（例: {{"送料": {{"basis": "shown"}}}}。{basis!r}）'
        )
        return out
    for k, b in (basis or {}).items():
        if k not in cost:
            out.append(f"出どころ {k} に当たる費用がない")
            continue
        if b is not None and not isinstance(b, dict):
            out.append(f'{k} の出どころは {{"basis": …}} の辞書にする（{b!r}）')
            continue
        kind = (b or {}).get("basis")
        if kind not in BASES:
            out.append(f"{k} の basis は {' / '.join(BASES)} のどれか（{kind!r}）")
        elif kind == "unknown" and cost[k] != UNKNOWN:
            out.append(f"{k} は出どころが unknown なのに、値が「{UNKNOWN}」でない")
        elif kind in ("shown", "estimated") and not _is_number(cost[k]):
            out.append(f"{k} は出どころが {kind} なのに、値が数値でない")
        if kind == "estimated" and not str((b or {}).get("source") or "").strip():
            out.append(f"{k} は推定（estimated）なのに、根拠の URL（source）がない")
    return out


def compute(cost: dict, basis: dict | None = None) -> dict:
    """数値の合計・不明を含むか・推定を含むかを返す。食い違いがあれば CostError。"""
    errs = errors(cost, basis)
    if errs:
        raise CostError("; ".join(errs))
    total = sum(v for v in cost.values() if _is_number(v))
    return {
        "total": total,
        "total_has_unknown": any(v == UNKNOWN for v in cost.values()),
        "has_estimated": any((b or {}).get("basis") == "estimated" for b in (basis or {}).values()),
    }


def row_errors(row: dict) -> list[str]:
    """証拠の記録の候補の行で、総額・不明の印・出どころが費用と合うかを確かめる。"""
    c = row.get("cost")
    if not isinstance(c, dict):
        return []
    errs = errors(c, row.get("cost_basis"))
    if errs:
        return errs
    want = compute(c, row.get("cost_basis"))
    out = []
    if row.get("total") != want["total"]:
        out.append(f"total {row.get('total')} が費用の数値の合計 {want['total']} と合わない")
    if row.get("total_has_unknown") != want["total_has_unknown"]:
        out.append(
            f"total_has_unknown は {str(want['total_has_unknown']).lower()} のはず（費用に「{UNKNOWN}」が{'ある' if want['total_has_unknown'] else 'ない'}）"
        )
    return out
