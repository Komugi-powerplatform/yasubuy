"""地域の台帳を引く（openspec の areas）。

パックの areas.yaml を読み、地域の名前（コード・正式名・短い名・ローマ字）を 1 つのコードに
読み替える。手渡しの範囲の候補と、サイトの {area} に入れる値も、ここで台帳から決める。
"""

from __future__ import annotations

from pathlib import Path

import yaml


class AreaError(Exception):
    pass


def _key(s: str) -> str:
    return str(s).strip().casefold()


class Areas:
    def __init__(self, data: dict):
        self.data = data
        self.areas: list[dict] = list(data.get("areas") or [])
        self._by_code = {a["code"]: a for a in self.areas}
        self._names: dict[str, str] = {}
        for a in self.areas:
            for n in (a["code"], a["name"], a["short"], a["romaji"]):
                self._names.setdefault(_key(n), a["code"])
        self._no_road = {
            frozenset(x["pair"]) for x in (data.get("no_road") or []) if len(x.get("pair", [])) == 2
        }

    def resolve(self, name: str) -> str:
        """名前をコードに読み替える。台帳にない名前は AreaError。"""
        code = self._names.get(_key(name)) if str(name).strip() else None
        if code is None:
            raise AreaError(f"{name!r} は地域の台帳にない（例: 東京・東京都・tokyo・JP-13）")
        return code

    def get(self, code: str) -> dict:
        return self._by_code[self.resolve(code)]

    def suggest(self, name: str) -> list[dict]:
        """手渡しの範囲の候補: 隣の地域から、道でつながらない組を除く。"""
        code = self.resolve(name)
        return [
            self._by_code[n]
            for n in self._by_code[code]["neighbors"]
            if n in self._by_code and frozenset((code, n)) not in self._no_road
        ]

    def site_values(self, sites: list[dict], code: str) -> dict[str, str]:
        """{area} を使うサイトごとに、その地域で {area} に入れる値。"""
        area = self.get(code)
        out = {}
        for s in sites:
            if "{area}" in (s.get("search_url") or "") and s.get("area_key") in area:
                out[s["id"]] = str(area[s["area_key"]])
        return out


def load(root: Path, pack: str) -> Areas:
    p = root / "packs" / pack / "areas.yaml"
    if not p.exists():
        raise AreaError(f"パック {pack} に地域の台帳（{p.name}）がない")
    return Areas(yaml.safe_load(p.read_text(encoding="utf-8")) or {})
