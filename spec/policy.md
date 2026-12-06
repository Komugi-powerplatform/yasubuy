# 方針ファイル

方針は、1 回の調査の決まりごとを、調べ始める前に宣言するものです。調査の途中で書き換えてはいけません（必須）。変えた設定は、次の調査から効きます。途中で変えたくなったら、調査をやり直します。

## 2 つの層

| 層 | ファイル | 中身 | 書く人 | 公開してよいか |
|---|---|---|---|---|
| 既定 | [`default-policy.yaml`](default-policy.yaml) | すべての項目の既定の値 | メンテナー（仕様の変更として） | よい |
| 利用者の差分 | `policy.local.yaml` | 利用者が変えた項目と、変更の履歴 | 道具（`tools/yasubuy_settings.py`）だけ | **公開しない** |

実際に使う設定は、既定に差分を重ねたものです（必須）。重ね方は次のとおりです。

- 辞書は、項目ごとに再帰的に重ねる
- 配列と値は、差分にあればそれで置き換える
- 差分にない項目は、既定のまま

差分のファイルの置き場所は、`--local` の指定、環境変数 `YASUBUY_LOCAL`、`~/.config/yasubuy/policy.local.yaml` の順に探します。リポジトリの外に置くのは、個人の設定がリポジトリに混ざらないようにするためです。差分のファイルは、評価用データにも入れません。

利用者が変えてよい項目、初回の質問、会話での直し方は [`settings.md`](settings.md) で決めます。

## 既定の方針の項目

| 項目 | 型 | 必須 | 意味 |
|---|---|---|---|
| `spec_version` | 文字列 | 必須 | 従う仕様の版。例: `"0.2.0"` |
| `policy_version` | 整数 | 必須 | 既定の方針の版。中身を変えたら 1 つ上げる |
| `pack` | 文字列 | 必須 | 使うパック。例: `jp` |
| `rules` | 文字列 | 必須 | 使う段の規則のファイル。例: `rules/tiers.yaml` |
| `scope.required_channels` | 売り場の種類の配列 | 必須 | 必ず回る売り場の種類 |
| `scope.genre_channels` | 売り場の種類の配列 | 必須 | ジャンルに合うものだけ回る種類 |
| `scope.optional_channels` | 売り場の種類の配列 | 必須 | 国内に候補が少ないときなどに回る種類。空でもよい |
| `scope.exclude_channels` | 売り場の種類の配列 | 必須 | 回らない種類。上の 3 つより優先する |
| `scope.exclude_sites` | サイトの id の配列 | 必須 | 回らないサイト。上の 3 つより優先する |
| `scope.stop_rule` | 文字列 | 必須 | 止める条件。途中で止めたら、報告に理由を書く |
| `trust.show_up_to` | `L1`〜`L3` | 必須 | 報告の表に載せる最も下の段。L4 は常に載せない |
| `tos.use_prohibited_sites` | 真偽値 | 必須 | 規約で自動での閲覧を禁じるサイト（パックの `tos.automated_access: prohibited`）を使うか。使ったら報告に書く（決定 D-0004） |
| `composition_defaults` | 品目 → 文字列 | 任意 | 品目ごとの「同じ商品と認める条件」の既定。例: `SSD: 内蔵用の単体の動作品。外付け・ジャンクは除く` |
| `cost.fields` | 文字列の配列 | 必須 | 総額に含める費用の項目。例: `[本体, 送料, 手数料, 関税の概算]` |
| `cost.separate_fields` | 文字列の配列 | 任意 | 総額に混ぜず、別の列にする項目。例: `[ポイント還元]` |
| `evidence_dir` | 文字列 | 必須 | 証拠の記録を置くディレクトリ |
| `changelog` | 配列 | 推奨 | 方針の版ごとの変更の記録（`version`・`date`・`note`） |

売り場の種類（`fleamarket` など）は、パックが `channels` で定義します（例: [`packs/jp/sites.yaml`](../packs/jp/sites.yaml)）。

## 止める条件について

0.2.0 では、止める条件を文章で書きます。サイトごとの成績から見る順番と止める時点を決める方法（Weitzman の留保価格）は、記録が貯まってから仕様に足します。

## 検査

既定の方針と、既定に差分を重ねた設定は [`schema/policy.schema.json`](schema/policy.schema.json)、差分のファイルは [`schema/policy.local.schema.json`](schema/policy.local.schema.json) で検査できます。

## 例

```yaml
spec_version: "0.2.0"
policy_version: 2
pack: jp
rules: rules/tiers.yaml
scope:
  required_channels: [fleamarket, auction, local]
  genre_channels: [reuse, mall, specialty]
  optional_channels: [overseas]
  exclude_channels: []
  exclude_sites: []
  stop_rule: 必ず回る種類をすべて回り、ジャンルに合う種類を回ったら止める。途中で止めたら理由を書く。
trust:
  show_up_to: L3
tos:
  use_prohibited_sites: true
cost:
  fields: [本体, 送料, 手数料, 関税の概算]
  separate_fields: [ポイント還元]
evidence_dir: runs
```
