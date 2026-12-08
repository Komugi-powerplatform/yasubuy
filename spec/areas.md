# 地域の台帳

受け取りの地域と手渡しの範囲は、パックごとの地域の台帳（`packs/<国>/areas.yaml`）で扱います（決定 D-0028・D-0029）。利用者は地域の名前を 1 つ答えるだけで、隣の地域の候補と、サイトごとの地域の書き方が決まります。エージェントは地域の書き方を推し量りません。

## 台帳の書式

スキーマは [`packs/schema/areas.schema.json`](../packs/schema/areas.schema.json) です。日本の台帳は [`packs/jp/areas.yaml`](../packs/jp/areas.yaml) です。

| 項目 | 意味 |
|---|---|
| `region` | パックの国（`sites.yaml` の `region` と同じ。例: `jp`） |
| `source` | 隣の地域の出どころ。名前・URL・取得日と、取り直せるよう問い合わせの文を書く（必須） |
| `no_road` | 隣の組のうち、道でつながらないもの（例: 海を挟む組）。手渡しの範囲の候補から外す。理由を書く |
| `areas[].code` | ISO 3166-2 のコード（例: `JP-13`）。頭はパックの国 |
| `areas[].name` / `short` / `romaji` | 正式名（東京都）・短い名（東京）・ローマ字（`tokyo`） |
| `areas[].neighbors` | 隣の地域のコード。両方向に書く |

検査（`tools/yasubuy_check.py areas`、`all` に含まれる）は、次を誤りにします。

- スキーマに合わない
- コードの頭がパックの国と合わない
- 隣の地域が台帳にない、または片方向にしか書かれていない
- `no_road` の組が隣の組でない
- 名前が重なる

## 名前の読み替え

設定の `receiver.area` と `receiver.nearby_areas` には、コード・正式名・短い名・ローマ字のどれで書いてもかまいません（大文字と小文字は区別しません）。`tools/yasubuy_settings.py set` は、台帳でコードに読み替えて書きます。台帳にない名前は書かずに誤りを返します。

## 手渡しの範囲の候補

候補は、その地域の隣の地域から `no_road` の組を除いたものです。候補は提案にとどめ、手渡しで行ける範囲は利用者が決めます。

```sh
python3 tools/yasubuy_settings.py areas --suggest 大阪
```

## サイトでの地域の書き方

`search_url` に `{area}` を含むサイトは、`area_key` で、台帳のどの項目を `{area}` に入れるかを示します（必須）。ジモティーは `romaji` です。サイトごとに別の書き方が要るときは、台帳の各地域に項目を足し、`area_key` でそれを指します。

エージェントは、回る地域とサイトごとの値を道具から取ります。

```sh
python3 tools/yasubuy_settings.py areas --json
```

## 日本以外の国を足す

1. `packs/<国>/sites.yaml` と同じ場所に `areas.yaml` を置き、その国の行政区分（ISO 3166-2）を書く。
2. 隣の地域は、出どころ（例: Wikidata の「接している」P47）から取り出し、`source` に問い合わせと取得日を書く。道でつながらない組を `no_road` に書く。
3. `{area}` を使うサイトに `area_key` を書く。
4. `tools/yasubuy_check.py all` を通す。

## 地域を残さない

受け取りの地域（`receiver` の下の項目）は、証拠の記録にも報告にも残しません（[`evidence.md`](evidence.md)・[`report.md`](report.md)）。報告の「今回効いた設定」は、`show --changed --redact-receiver` の出力を写します。この出力では、地域の値が「（設定あり）」になります。候補の URL や題名に入る地名の伏せ方と、漏れを見つける検査（`yasubuy_check.py privacy`）は [`evidence.md`](evidence.md#地域の伏せ方必須) にあります。
