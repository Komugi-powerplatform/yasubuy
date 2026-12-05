# content-checks Specification

## Purpose

リポジトリの中身（仕様のスキーマ・段の規則と例・パック・文書のリンク）が、統制の文書の決まりを満たしているかを機械で検査し、誤りと警告を、場所がわかる形で報告する。

## Requirements

### Requirement: 結果は誤りと警告に分けて報告する
検査は、見つけた問題を「誤り」と「警告」に分け、それぞれにファイルと場所（行、または項目の道筋）と内容を示さなければならない (SHALL)。誤りが 1 件でもあれば終了コードは 1、警告だけなら 0、使い方を誤ったときは 2 にしなければならない (SHALL)。

#### Scenario: 問題がない
- **WHEN** 問題のないリポジトリで `all` を実行する
- **THEN** 終了コードは 0 で、誤りも警告も 0 件と報告する

#### Scenario: 知らないサブコマンド
- **WHEN** 存在しないサブコマンドを渡す
- **THEN** 使い方を示し、終了コードは 2 になる

### Requirement: 方針ファイルと証拠の記録をスキーマで検査する
`schema` は、渡された方針ファイル（YAML）を方針のスキーマで、証拠の記録（JSONL）の各行を証拠のスキーマで検査しなければならない (SHALL)。JSONL の誤りには行番号を示す。

#### Scenario: L4 なのに除外していない行
- **WHEN** 段が L4 で `excluded` が false の候補の行を含む JSONL を検査する
- **THEN** その行番号を示して誤りと報告する

#### Scenario: 個人の設定を含む方針ファイル
- **WHEN** `receiver` を含む `policy.yaml` を検査する
- **THEN** 誤りと報告する（個人の設定は `policy.local.yaml` に置く）

### Requirement: 段の規則の参照と例を検査する
`rules` は、段の規則について次を誤りとして報告しなければならない (SHALL)。
- `evidence` が `sources` にないキーを指す、または `rationale` が `notes` にないキーを指す
- 条件が、存在しない信号・しきい値を使う
- 条件が、`status: unused` の信号を使う
- L4 の条件に `id` か `label` がない

さらに、例の各件を規則で判定し、結果が `expect` と違えば誤りとして報告しなければならない (SHALL)。

#### Scenario: 例が規則と食い違う
- **WHEN** 規則では L3 になる例に `expect: L2` と書かれている
- **THEN** その例の `id`・期待した段・実際の段を示して誤りと報告する

#### Scenario: 根拠の参照先がない
- **WHEN** 信号の `evidence` が `sources` にないキーを指している
- **THEN** 信号の名前とキーを示して誤りと報告する

### Requirement: パックの必須項目と禁止事項を検査する
`packs` は、パックについて次を誤りとして報告しなければならない (SHALL)。
- サイトの `id` の重複
- ジャンルが存在しないサイトの `id` を参照している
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

### Requirement: まとめて検査し、文書のリンク切れも調べる
`all` は、リポジトリ内の方針と証拠の例（`spec/` の文書の中の例を含む）に対する `schema`、`rules`、`packs` を実行し、さらに Markdown の相対リンクが実在するファイルを指しているかを検査しなければならない (SHALL)。リンク切れは誤りとして報告する。

#### Scenario: リンク切れ
- **WHEN** Markdown に、存在しないファイルへの相対リンクがある
- **THEN** ファイルとリンク先を示して誤りと報告する

### Requirement: push と PR で自動で検査する
リポジトリは、`main` への push と PR のたびに `all` とテストを実行し、誤りがあれば失敗にしなければならない (SHALL)。

#### Scenario: 例を壊す PR
- **WHEN** 規則と食い違う例を含む PR を出す
- **THEN** 自動の検査が失敗する
