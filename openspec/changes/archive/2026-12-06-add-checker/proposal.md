# Proposal

## Why

`spec/`・`rules/`・`packs/` の中身は、これまで作業のたびに使い捨てのスクリプトで検査してきた。たとえば、スキーマに通るか、規則の例が規則どおりの段になるか、パックに規約の項目がそろっているか、といった検査である。統制の文書には「規則にはテスト」「パックの確認日から 90 日で未確認」「取得用のコードを配らない」と書いたが、守られているかを確かめる仕組みがない。公開して協力者を受け入れる前に、これらを誰でも同じ結果になる検査にしておく。

## What Changes

- 検査の CLI `tools/yasubuy_check.py` を追加する。呼び方は `python3 tools/yasubuy_check.py <サブコマンド>`。サブコマンドは次の 4 つ。
  - `schema`: 方針ファイル（YAML）と証拠の記録（JSONL）を、`spec/schema/` の JSON Schema で検査する。対象のファイルは引数で渡す。
  - `rules`: `rules/tiers.yaml` の参照を検査し、`rules/cases.yaml` の全例を規則で判定して `expect` と照合する。参照の検査の中身は次のとおり。
    - 信号の `evidence` が `sources` を、`rationale` が `notes` を指している
    - しきい値の名前が存在する
    - `status: unused` の信号を条件で使っていない
    - L4 の各条件に `id` と `label` がある
  - `packs`: `packs/jp/` を検査する。中身は次のとおり。
    - サイトの `id` が重複していない
    - `genres.yaml` の参照先がある
    - `tos` の必須項目（`url`・`checked_at`・`automated_access` の値・`clause`）がそろっている
    - `checked_at` から 90 日を過ぎた項目を警告する
    - 取得用のコード（`querySelector`・`fetch(`・`DOMParser` など）がない
  - `all`: 上の 3 つ（`schema` はリポジトリ内の例を対象にする）と、Markdown の相対リンク切れの検査をまとめて行う。
- 段の判定の関数 `evaluate_tier(rules, target, signals)` を、CLI から独立したモジュール `tools/yasubuy/tiers.py` に置く。後で見本のスキルからも使えるようにするため。
- 終了コード: 誤りがあれば 1、警告だけなら 0、使い方の誤りは 2。
- GitHub Actions のワークフロー `.github/workflows/check.yml` を追加する。push と PR で、`all` とテストを走らせる。
- 依存を `requirements.txt`（実行用）と `requirements-dev.txt`（テスト用）に、版を固定して書く。

## Capabilities

### New Capabilities

- `tier-evaluation`: 信号の値と段の規則から、候補の段（L1〜L4）と当たった除外の条件を決める判定。確かめられなかった信号の扱いを含む。
- `content-checks`: リポジトリの中身（仕様のスキーマ・規則と例・パック・リンク）を検査し、誤りと警告を報告する CLI と CI。

### Modified Capabilities

（なし）

## 既存実装の調査

調べた時間: 約 30 分（gh search repos・PyPI・npm・oss-vet。別セッションの審査の指摘でリンク検査のツールを追加で調べた）

| 機能 | 判断 | 理由・借りるもの |
|---|---|---|
| YAML の読み込み | 採用 pypi:pyyaml | 解析器は間違えやすい分野。oss-vet は warn（scorecard 4.8、依存の数を取れなかった）。Python で YAML を読む事実上の標準で、推移的な依存がないので許す |
| JSON Schema での検査 | 採用 pypi:jsonschema | 仕様の解釈（draft 2020-12 の if/then・oneOf）を自分で書くと 200 行を超え、間違えやすい。oss-vet は pass |
| テストの実行 | 採用 pypi:pytest | 開発用だけ。oss-vet は pass |
| jsonschema が内部で使う依存 | 採用 pypi:referencing・pypi:jsonschema-specifications・pypi:attrs・pypi:rpds-py | jsonschema を入れると入る推移的な依存で、版を固定する。referencing と jsonschema-specifications は oss-vet が fail だが、理由はスター数だけ（週間ダウンロードは約 1.7 億、既知の脆弱性なし、jsonschema と同じ作者の組織）。ユーザーの決定で採用（D-0009） |
| 段の判定（規則の評価器） | 自作 | 必要なのは all・any・eq・in・gte と「確かめられなかった信号は当たらない」だけで、50 行ほど。候補の business-rules・rule-engine・json-logic は oss-vet がすべて fail（保守・scorecard・adoption）で、どれも「確かめられなかった信号」を扱う仕組みを持たない。all/any の条件の組という書き方は business-rules と同じ形にしてある |
| パックの項目の形（必須の項目・値の種類） | 採用 pypi:jsonschema | `packs/schema/sites.schema.json` を置き、`tos` の必須項目と `automated_access` の値を JSON Schema で検査する。上の行と同じ依存 |
| パックの参照・期限・禁止事項 | 自作 | サイトの `id` の重複・ジャンルからの参照・確認日から 90 日・取得用コードの禁止は、ファイルをまたぐ照合や日付の計算で、スキーマでは表せない。合わせて 40 行ほど |
| Markdown の相対リンク切れ | 自作 | lychee は Rust の別のバイナリを入れる必要があり、そのアクション（lychee-action）は oss-vet が fail。markdown-link-check は Node が要り、oss-vet が fail。協力者に Python 以外の環境を求めないため、相対リンクがファイルを指すかだけを 20 行ほどで調べる（外部の URL は調べない） |
| CI | 採用（設定） github:actions/checkout と github:actions/setup-python | checkout は pass。setup-python は warn（scorecard 6.6）。ランナーに入っている Python をそのまま使う方法もあるが、手元と同じ版に固定できる GitHub 公式のアクションを選ぶ。タグで固定し、権限は読み取りだけにする |

| 候補 | 総合 | 見送った理由 / 採用の条件 |
|---|---|---|
| pypi:pyyaml | warn | 採用。版を固定し、その版で oss-vet をかけ直す |
| pypi:jsonschema | pass | 採用。版を固定する |
| pypi:pytest | pass | 採用（開発用）。版を固定する |
| pypi:referencing | fail | 採用（ユーザーの決定 D-0009）。fail は adoption のスター数だけ。版 0.37.0 に固定 |
| pypi:jsonschema-specifications | fail | 採用（ユーザーの決定 D-0009）。fail は adoption のスター数だけ。版 2025.9.1 に固定 |
| pypi:attrs | pass | 採用（jsonschema の依存）。版 26.1.0 に固定 |
| pypi:rpds-py | warn | 採用（jsonschema の依存）。版 2026.9.1 に固定 |
| pypi:check-jsonschema | fail | 見送り。license が非標準、adoption がしきい値に届かない。jsonschema を直接使えば足りる |
| pypi:yamllint | warn | 見送り。GPL-3.0 で、YAML の書式の検査は今は要らない |
| pypi:business-rules | fail | 見送り。最終リリースが 2022 年（maintenance fail）、scorecard 3.1。all/any の条件の組の形だけ参考にした |
| pypi:rule-engine | fail | 見送り。adoption がしきい値に届かない。必要な機能は小さく自作で足りる |
| pypi:json-logic | fail | 見送り。最終リリースが 2017 年、scorecard 2.5 |
| github:actions/checkout | pass | 採用（設定）。版をタグで固定する |
| github:actions/setup-python | warn | 採用（設定）。GitHub 公式。版をタグで固定する |
| github:lycheeverse/lychee | warn | 見送り。Rust の別のバイナリが要り、協力者の環境が増える。必要なのは相対リンクの検査だけ |
| github:lycheeverse/lychee-action | fail | 見送り。adoption がしきい値に届かない |
| npm:markdown-link-check | fail | 見送り。adoption がしきい値に届かない。Node が要る |

## 作らないもの

- 見本のスキル（`skills/`）と評価用データ（`eval/`）。別の変更で作る。
- 規則の中身（段の条件・しきい値）の変更。この変更は検査するだけで、規則は変えない。
- サイトのページを開いて規約を確かめ直す処理。90 日の期限は警告するだけ。

## Impact

- 新しいファイル: `tools/yasubuy_check.py`、`tools/yasubuy/`（`tiers.py`・`checks.py`）、`packs/schema/sites.schema.json`、`tests/`、`.github/workflows/check.yml`、`requirements.txt`、`requirements-dev.txt`
- 依存: PyYAML・jsonschema とその推移的な依存（実行用、`requirements.txt` ですべて版を固定）、pytest（開発用、`requirements-dev.txt` で pytest の版だけを固定。pytest の推移的な依存は固定しない）。
- ライセンス: `tools/` と `tests/` のコードは MIT（README のライセンスの節のとおり）。
- CI: 非公開のリポジトリでも、GitHub Actions の無料枠で動く。
