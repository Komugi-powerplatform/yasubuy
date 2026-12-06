## MODIFIED Requirements

### Requirement: 方針ファイルと証拠の記録をスキーマで検査する
`schema` は、渡されたファイルを種類に応じて検査しなければならない (SHALL)。
- 名前が `.local.yaml` で終わるファイルは、利用者の差分のスキーマで検査する
- そのほかの YAML は、方針のスキーマで検査する
- 証拠の記録（JSONL）は、各行を証拠のスキーマで検査する。誤りには行番号を示す

#### Scenario: L4 なのに除外していない行
- **WHEN** 段が L4 で `excluded` が false の候補の行を含む JSONL を検査する
- **THEN** その行番号を示して誤りと報告する

#### Scenario: 個人の設定を含む方針ファイル
- **WHEN** `receiver` を含む `policy.yaml` を検査する
- **THEN** 誤りと報告する（個人の設定は `policy.local.yaml` に置く）

#### Scenario: 差分に変えてはいけない項目がある
- **WHEN** `rules` を含む `policy.local.yaml` を検査する
- **THEN** 誤りと報告する

#### Scenario: 正しい差分
- **WHEN** 受け取りの地域・`trust.show_up_to`・履歴だけを含む `policy.local.yaml` を検査する
- **THEN** 誤りは 0 件になる

### Requirement: パックの必須項目と禁止事項を検査する
`packs` は、パックについて次を誤りとして報告しなければならない (SHALL)。
- サイトの `id` の重複
- ジャンルが存在しないサイトの `id` を参照している
- サイトに `channel` がない、またはパックの `channels` に定義されていない種類を指している
- `tos` に `checked_at`・`automated_access`・`clause` がない
- `automated_access` が `allowed`・`conditional`・`prohibited`・`unknown` 以外
- `url` がない、または null なのに `automated_access` が `unknown` でない
- パックのファイルに取得用のコード（`querySelector`・`fetch(`・`DOMParser`・`innerText` など）がある

また、`checked_at` から 90 日を過ぎた項目を警告として報告しなければならない (SHALL)。90 日の起点は、検査を実行した日とする。

#### Scenario: 確認日が古い
- **WHEN** `checked_at` が検査の日から 91 日前のサイトがある
- **THEN** そのサイトの `id` を示して警告と報告し、終了コードは 0 のままにする

#### Scenario: 取得用のコードが混ざっている
- **WHEN** パックのファイルに `document.querySelector(` を含む行がある
- **THEN** その行番号を示して誤りと報告する

#### Scenario: 定義されていない売り場の種類
- **WHEN** サイトの `channel` が、パックの `channels` にない値になっている
- **THEN** そのサイトの `id` と値を示して誤りと報告する

### Requirement: まとめて検査し、文書のリンク切れも調べる
`all` は、次をすべて実行しなければならない (SHALL)。
- リポジトリ内の方針と証拠の例（`spec/` の文書の中の例を含む）に対する `schema`
- 既定の方針 `spec/default-policy.yaml` を方針のスキーマで検査し、`scope` が指す売り場の種類がパックに定義されているかを確かめる
- `rules` と `packs`
- Markdown の相対リンクが、実在するファイルを指しているかの検査

リンク切れは誤りとして報告する。

#### Scenario: リンク切れ
- **WHEN** Markdown に、存在しないファイルへの相対リンクがある
- **THEN** ファイルとリンク先を示して誤りと報告する

#### Scenario: 既定の方針が存在しない売り場を指す
- **WHEN** 既定の方針の `scope` に、パックにない売り場の種類が書かれている
- **THEN** その値を示して誤りと報告する
