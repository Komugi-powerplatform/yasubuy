# 証拠の記録

1 回の調査ごとに 1 つのディレクトリを作り、`evidence.jsonl`（1 行 1 件の JSON）と、利用者に出した報告 `report.md` を置きます。

```
{evidence_dir}/{YYYYMMDD-HHMM}-{品名の短い英数字}/
├─ evidence.jsonl
└─ report.md
```

行は足すだけで、書き換えません（推奨）。行には 3 種類あります。

## 1. 調査の行（最初に 1 行）

```json
{"kind":"run","ts":"2026-12-05T17:40:00+09:00","spec_version":"0.2.0","policy_version":2,"pack":"jp","rules":"rules/tiers.yaml","query":"ゴルフ フルセット","required_composition":"アイアンとパターを含むフルセットで、アイアンがナイキ製","user_overrides":{"trust":{"show_up_to":"L2"},"scope":{"exclude_channels":["overseas"]}}}
```

`user_overrides` には、利用者の差分のうち、既定から変えた項目を書きます（[`settings.md`](settings.md)）。受け取りの地域（`receiver`）と履歴（`history`）は書きません（必須）。利用者が何も変えていなければ、`{}` にするか省きます。

## 2. サイトの行（見たサイトごとに 1 行）

0 件だったサイト、取得できなかったサイト、回らなかったサイトも書きます（必須）。

```json
{"kind":"site","ts":"2026-12-05T17:41:00+09:00","channel":"fleamarket","site":"example-flea","query":"ナイキ ゴルフ セット","status":"ok","count":42,"note":""}
```

| 項目 | 意味 |
|---|---|
| `channel` | サイトの売り場の種類（パックの `channels` の id。例: `fleamarket`） |
| `site` | パックのサイトの `id` |
| `status` | `ok` / `zero`（0 件）/ `failed`（取得できなかった）/ `skipped`（回らなかった） |
| `count` | 一覧で見えた件数。サイトが総数を出さないときは、一覧で読めた件数を書き、`note` に「総数は読めない」と書く。`ok` と `zero` では必須、`failed` と `skipped` では省いてよい |
| `note` | `failed` と `skipped` では理由を必ず書く |

## 3. 候補の行（詳しく見た候補ごとに 1 行）

除外した候補も書きます（必須）。

```json
{"kind":"candidate","ts":"2026-12-05T17:45:00+09:00","site":"example-flea","url":"https://example-flea.test/item/123","target":"listing","title":"ゴルフクラブ フルセット","receipt":"delivery","price_kind":"fixed","cost":{"本体":18000,"送料":"不明","手数料":0,"関税の概算":0},"total":18000,"total_has_unknown":true,"separate":{"ポイント還元":0},"match":{"result":"一致","reason":"説明文で、アイアンとパターがナイキ製と確認"},"trust":{"tier":"L1","signals":{"escrow":true,"seller_review_count":152,"seller_good_review_rate":0.99,"off_platform_request":false},"unverified":[]},"excluded":false,"exclude_reason":""}
```

| 項目 | 意味 |
|---|---|
| `target` | `store`（店）か `listing`（出品）。[段](tiers.md#店と出品で物差しを分ける)の物差しを決める |
| `cost` | 方針の `cost.fields` の項目ごとの金額。分からない項目は `"不明"`（必須。0 にしない） |
| `cost_basis` | 任意。費用の項目ごとの出どころ。`shown`（確認: サイトで届け先を選んで出た値、ページに書かれた値）・`estimated`（推定: 運送会社などの公開の料金表から求めた値。根拠の URL を `source` に書く。必須）・`unknown`（不明。値は `"不明"`） |
| `total` | 分かっている項目の合計。暗算せず `tools/yasubuy_cost.py` で出す |
| `total_has_unknown` | `cost` に `"不明"` が 1 つでもあれば `true` |
| `separate` | 方針の `cost.separate_fields` の項目。総額に含めない |
| `receipt` | 推奨。受け取り方。`delivery`（配送）／`handoff`（手渡し・引き取り）。手渡しの総額には、受け取りに行く交通費が入らない（決定 D-0052） |
| `price_kind` | 推奨。本体の価格の種類。`fixed`（その値で買える。定額・即決）／`current_bid`（オークションの現在価格。落札額はこれより上がる） |
| `auction` | `price_kind` が `current_bid` のとき推奨。`buy_now`（即決の価格。なければ省く）・`bids`（入札の数）・`ends_at`（終了の予定の日時。ISO 8601、時差つき）。ほかの項目は書かない |

`tools/yasubuy_check.py schema` は、`total` が `cost` の数値の合計と合うか、`total_has_unknown` が `"不明"` の有無と合うか、`cost_basis` が値と食い違わないかも確かめます。送料は表を持たず、調査のたびに利用者の届け先での値を調べます（決定 D-0033）。
| `match.result` | `一致` / `不一致` / `要確認`。必須の構成に照らした判定 |
| `trust.tier` | `L1`〜`L4` |
| `trust.l4_rule` | L4 のとき、当たった除外の条件の `id`（[`rules/tiers.yaml`](../rules/tiers.yaml)） |
| `trust.signals` | 段を決めた信号の id と、その値（id は [`rules/tiers.yaml`](../rules/tiers.yaml) の `signals`） |
| `trust.unverified` | 確かめられなかった信号の id |
| `excluded` / `exclude_reason` | 除外したかと、その理由。`match.result` が `不一致` のもの、L4 のもの、方針の `trust.show_up_to` より下の段のものは除外する |

## 書いてはいけないもの（必須）

- 出品者の本名・住所・電話番号・メールアドレス（出品者の表示名と評価件数まではよい）
- ページの本文や画像の写し（`title` は一覧に出る題名だけにする）
- 利用者の受け取りの地域や連絡先（`policy.local.yaml` の中身）

## 地域の伏せ方（必須）

候補の URL や題名に、受け取りの地域やその近くの地名が入ることがあります（決定 D-0044）。次のとおりに伏せます。

- `url` の中で、`{area}` を使うサイト（[`packs/jp/sites.yaml`](../packs/jp/sites.yaml) の `search_url`）の地域の部分は `{area}` に置き換えます。例: `https://jmty.jp/{area}/sale-fur/article-1sx8e4`。
- `title`・`match.reason`・`note` など文章の項目に入る地名（都道府県・市区町村・「都内」のような言い方）は「（地域名を省略）」に置き換えます。
- 受け渡しの場所は「受け取りの地域」「手渡しの範囲」とだけ書きます。受け取りの地域と近くの地域は区別しません。

書いたあとに、手元で `python3 tools/yasubuy_check.py privacy <記録> <報告>` を通します（決定 D-0045）。利用者の差分から受け取りの地域と手渡しの範囲を読み、その地域の台帳の名前（正式名・短い名・ローマ字・コード）と「都内」「道内」「府内」を探します。見つけた語は出力に出さず、行と項目だけを出します。市区町村の名前は台帳にないので、この検査では見つけられません。CI には利用者の差分がないので、この検査は手元でだけ使います。

## 検査

各行は [`schema/evidence.schema.json`](schema/evidence.schema.json) で検査できます。
