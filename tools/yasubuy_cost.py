#!/usr/bin/env python3
"""費用の項目と出どころから、総額を計算する（spec/evidence.md）。合計は暗算せず、これで出す。

    python3 tools/yasubuy_cost.py '{"cost": {"本体": 9800, "送料": 1200}, "cost_basis": {"送料": {"basis": "estimated", "source": "https://…"}}}'
    echo '{"cost": {...}}' | python3 tools/yasubuy_cost.py

出力（JSON）の total・total_has_unknown を、証拠の記録の候補の行に写す。has_estimated が true なら報告の総額に「（推定）」を付ける。
終了コード: 出どころと値が食い違えば 1、JSON が読めないなど使い方の誤りは 2。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from yasubuy import cost  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    text = argv[0] if argv else sys.stdin.read()
    try:
        data = json.loads(text)
        c = data["cost"]
        if not isinstance(c, dict):
            raise TypeError
    except (ValueError, KeyError, TypeError):
        print('[使い方] {"cost": {...}, "cost_basis": {...}} の JSON を渡す', file=sys.stderr)
        return 2
    try:
        out = cost.compute(c, data.get("cost_basis"))
    except cost.CostError as e:
        print(f"[誤り] {e}")
        return 1
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
