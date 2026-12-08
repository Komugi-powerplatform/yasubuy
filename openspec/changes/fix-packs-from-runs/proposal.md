# Proposal

## Why

使い込みの記録 5 件（`runs/` の 2026-12-07・12-08 の 3 件を中心に）で、パックとジャンルの記述が実際と合わない点と、足りない点が見つかった。

- **Yahoo!オークションのストア**: パックは Yahoo!オークション全体を `escrow: true`・`listing` にしている。公式のヘルプ（2026-12-08 確認）では、ストアの商品は Yahoo!かんたん決済の対象外で、代金は支払いの手続きのあとすぐにストアへ渡る。返金の申請と「商品満足サポート」もストアの商品は対象外。4 件目の記録では、エージェントが店か出品かを決めきれなかった。
- **検索 URL**: 2nd STREET の安い順の指定（`sortBy=price&sortOrder=asc`）が効かず、おすすめ順のままだった。トレファクと楽天市場は `search_url` が null のまま。調査の中で画面の操作から分かった URL の形と絞り込みの指定が、パックに戻っていない。
- **サイトの説明**: 駿河屋を「本・ゲーム・ホビー」としているが、スマホも扱う。
- **ジャンル**: 家具のジャンルがなく、2 人用・屋外用・こたつなどのよくある外れを書く場所がない。スマホの必須の構成（ネットワーク利用制限・バッテリー）の決め方もない。
- **詳細のページの上限**: 1 サイトで開く詳細は 10 件まで（`references/browsing.md`）。中古スマホはジャンクの出品が多く、4 件目では 10 件の中に一致が 1 件もなく、上限を超えて 17 件開いた。

## What Changes

- **`packs/jp/sites.yaml`**
  - `yahoo-auctions`: `escrow` を `partial` にする。notes に「ストアの出品は運営が代金を預からないので店（`store`）として判定し、モールの購入保護は効かない（`mall_buyer_protection: false`）。モールの出店なのでドメインの信号は記録しない」と、根拠のページを書く。絞り込みの指定（`min`）を notes に足す。
  - `2ndstreet`: `search_url` を `https://www.2ndstreet.jp/search?keyword={q}&sortBy=cost-low` にする（2026-12-08 に画面で選び、安い順に並ぶことを確かめた）。価格の絞り込み（`minPrice`・`maxPrice`）を notes に足す。
  - `offmall`: `search_url` に安い順の指定（`s=3`）を足す。
  - `rakuten-ichiba`: `search_url` を `https://search.rakuten.co.jp/search/mall/{q}/?s=11`（安い順・価格＋送料）にする。
  - `trefac`: `search_url` を `https://ec.treasure-f.com/search?q={q}&searchbox=1` にする。
  - `mercari`・`rakuma`: 絞り込みの指定（メルカリの `price_min`・`price_max`・`category_id`・`shipping_payer_id=2`、ラクマの `min`・`max`・`excluded_query`）と、メルカリの一覧の先頭に広告が混ざり安い順に並ばないことを notes に足す。
  - `surugaya`: notes に、スマホなども扱うことを足す。
  - URL の形の出どころ（どの調査の画面の操作で分かったか）を notes に書く。
- **`packs/jp/genres.yaml`**
  - `furniture`（家具）を足す。専門店はないので `sites` は空。必須の構成の例と、よくある外れ（2 人用・屋外用・こたつ・ローテーブル・天板だけ・新品の転売）、大型の送料の注意を書く。
  - `pc-phone` に、必須の構成の例（ネットワーク利用制限が「◯」、記載のないものは「要確認」、バッテリーの最大容量は指定がなければ問わず報告に書く）と、よくある外れを足す。
  - ジャンルごとの **詳細のページの上限**（`detail_limit`）を書けるようにし、`pc-phone` は 20 にする。書かなければ今までどおり 10。
- **検査**（`tools/yasubuy/checks.py` の `packs`）: `detail_limit` が 1〜50 の整数でなければ誤りにする。
- **見本のスキル**: `references/browsing.md` の上限の表に、ジャンルの `detail_limit` があればそれを使うと書く。
- CHANGELOG に足す。

## Capabilities

### New Capabilities

（なし）

### Modified Capabilities

- `content-checks`: ジャンルの詳細のページの上限を検査する。
- `sample-skill`: 詳細のページの上限をジャンルで変えられる。

## 既存実装の調査

調べた時間: 約 25 分（LINEヤフーのヘルプ・ガイド、2nd STREET の画面、5 件の記録、既存の検査）

| 機能 | 判断 | 理由・借りるもの |
|---|---|---|
| ストアの取引の扱い | 採用（サービス） | LINEヤフーの公式のヘルプ・ガイド（https://auctions.yahoo.co.jp/special/html/shiharaikanri/ 、https://support.yahoo-net.jp/PccAuctions/s/article/H000005222 、https://support.yahoo-net.jp/PccAuctions/s/article/H000013198 ）。2026-12-08 確認 |
| 検索 URL の形 | 採用（サービス） | 各サイトの画面の操作で分かった形。2nd STREET は 2026-12-08 に私が確かめ、ほかは 3〜5 件目の記録の報告（`runs/` の「次の行動の案」）から写す |
| ジャンルの記述 | 自作 | 既存の `genres.yaml` の書式に足す |
| 上限の検査 | 採用（既存） | 既存の `check_packs` に数行足す。YAML は既存の依存（pypi:pyyaml）で読む |

既存で足りない点: パックの `escrow` はサイト全体で 1 つの値で、同じサイトの中で取引によって代金の扱いが変わる場合の書き方が notes にしかない（`partial` はあるが、Yahoo!オークションに使っていない）。詳細のページの上限はスキルの文書に 1 つの値で書かれ、ジャンルで変えられない。

| 候補 | 総合 | 見送った理由 / 採用の条件 |
|---|---|---|
| pypi:pyyaml | warn | 採用（既存の依存のまま。版は変えない）。`genres.yaml` を読むのに使っている。warn はスコアカード（4.8）と依存の情報の未取得によるもので、この変更で新しく入れる依存ではないので許す |
| pypi:jsonschema | pass | 見送り。`genres.yaml` にスキーマを作れば上限を検査できるが、項目 1 つのために新しいスキーマは要らない。既存の検査に足す |

新しい依存はない。

## 作らないもの

- イオシスの検索 URL（`https://iosys.co.jp/items?t=g&q={q}`）の追加。パックの notes のとおり、robots.txt で検索結果の URL が除外されているので、`search_url` には入れない（トップページの検索窓から探す）。
- じゃんぱらの記述の変更。2026-12-07・12-08 もメンテナンス中で、新しく分かったことがない。
- 「中古」に新品・未使用の転売を含めるかの既定。品目ごとの条件（`composition_defaults`）で利用者が決める。
- 記録の書式（受け取り方・オークションの現在価格）と、出品者の評価の中身を見る規則。別の変更にする。
- Amazon が開けない件。ブラウザの道具の制限で、パックでは直せない。
