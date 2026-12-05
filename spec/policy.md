# 方針ファイル

方針ファイルは、1 回の調査の決まりごとを、調べ始める前に宣言するものです。調査の途中で書き換えてはいけません（必須）。書き換えたくなったら、調査をやり直します。

## ファイルの分け方

| ファイル | 中身 | 公開してよいか |
|---|---|---|
| `policy.yaml` | 範囲・段・総額の項目・止める条件・記録の置き場所 | よい |
| `policy.local.yaml` | 受け取りの地域など、利用者個人の設定 | **公開しない** |

個人の設定を `policy.yaml` に書いてはいけません（必須）。`policy.local.yaml` は、評価用データにも入れません。

## `policy.yaml` の項目

| 項目 | 型 | 必須 | 意味 |
|---|---|---|---|
| `spec_version` | 文字列 | 必須 | 従う仕様の版。例: `"0.1.0"` |
| `policy_version` | 整数 | 必須 | 方針の版。中身を変えたら 1 つ上げる |
| `pack` | 文字列 | 必須 | 使うパック。例: `jp` |
| `rules` | 文字列 | 必須 | 使う段の規則のファイル。例: `rules/tiers.yaml` |
| `scope.required_groups` | 文字列の配列 | 必須 | 必ず回るサイトの区分。例: `[A, B]` |
| `scope.genre_groups` | 文字列の配列 | 必須 | ジャンルに合うものだけ回る区分 |
| `scope.optional_groups` | 文字列の配列 | 必須 | 国内に候補が少ないときなどに回る区分。空でもよい |
| `scope.stop_rule` | 文字列 | 必須 | 止める条件。途中で止めたら、報告に理由を書く |
| `trust.show_up_to` | `L1`〜`L3` | 必須 | 報告の表に載せる最も下の段。L4 は常に載せない |
| `cost.fields` | 文字列の配列 | 必須 | 総額に含める費用の項目。例: `[本体, 送料, 手数料, 関税の概算]` |
| `cost.separate_fields` | 文字列の配列 | 任意 | 総額に混ぜず、別の列にする項目。例: `[ポイント還元]` |
| `evidence_dir` | 文字列 | 必須 | 証拠の記録を置くディレクトリ |
| `changelog` | 配列 | 推奨 | 方針の版ごとの変更の記録（`version`・`date`・`note`） |

区分の名前（`A`〜`E` など）は、パックが定義します（例: [`packs/jp/sites.yaml`](../packs/jp/sites.yaml)）。

## `policy.local.yaml` の項目

| 項目 | 型 | 意味 |
|---|---|---|
| `receiver.area` | 文字列 | 受け取りの地域。送料の計算と、手渡しの範囲に使う |
| `receiver.nearby_areas` | 文字列の配列 | 手渡しで受け取りに行ける地域 |

## 止める条件について

0.1.0 では、止める条件を文章で書きます（例:「必須の区分をすべて回り、ジャンルに合う区分を回ったら止める」）。サイトごとの成績から見る順番と止める時点を決める方法（Weitzman の留保価格）は、記録が貯まってから仕様に足します。

## 検査

`policy.yaml` は [`schema/policy.schema.json`](schema/policy.schema.json) で検査できます。

## 例

```yaml
spec_version: "0.1.0"
policy_version: 1
pack: jp
rules: rules/tiers.yaml
scope:
  required_groups: [A, B]
  genre_groups: [C, D]
  optional_groups: [E]
  stop_rule: 必須の区分をすべて回り、ジャンルに合う C・D を回ったら止める。途中で止めたら理由を書く。
trust:
  show_up_to: L3
cost:
  fields: [本体, 送料, 手数料, 関税の概算]
  separate_fields: [ポイント還元]
evidence_dir: runs
changelog:
  - version: 1
    date: 2026-12-05
    note: 初版
```
