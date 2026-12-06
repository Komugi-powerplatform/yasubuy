# Spec Delta

## MODIFIED Requirements

### Requirement: まとめて検査し、文書のリンク切れも調べる
`all` は、次をすべて実行しなければならない (SHALL)。
- リポジトリ内の方針と証拠の例（`spec/` の文書の中の例を含む）に対する `schema`
- 既定の方針 `spec/default-policy.yaml` を方針のスキーマで検査し、`scope` が指す売り場の種類がパックに定義されているかを確かめる
- `rules` と `packs`
- `skills`
- Markdown の相対リンクが、実在するファイルを指しているかの検査

リンク切れは誤りとして報告する。

#### Scenario: リンク切れ
- **WHEN** Markdown に、存在しないファイルへの相対リンクがある
- **THEN** ファイルとリンク先を示して誤りと報告する

#### Scenario: 既定の方針が存在しない売り場を指す
- **WHEN** 既定の方針の `scope` に、パックにない売り場の種類が書かれている
- **THEN** その値を示して誤りと報告する

#### Scenario: スキルも検査する
- **WHEN** `all` を実行する
- **THEN** `skills` の検査も実行し、その誤りも数える

## ADDED Requirements

### Requirement: スキルの書式と禁止事項を検査する
`skills` は、`skills/` の下の各スキル（`SKILL.md` を持つディレクトリ）について、次を検査しなければならない (SHALL)。当たれば誤りとして報告する。
- `SKILL.md` が YAML の前置き（frontmatter）で始まり、`name` が 1〜64 文字の小文字の英数字とハイフン（先頭と末尾のハイフン・連続したハイフンは不可）で、ディレクトリ名と同じ
- `description` が 1〜1024 文字
- `SKILL.md` が 500 行以下
- スキルのファイルに、取得用のコードの印（パックの検査と同じ一覧）がない
- スキルの文章がインラインのコードで名指しする、リポジトリの `spec/`・`rules/`・`packs/`・`tools/` の下のファイルが実在する

#### Scenario: 名前がディレクトリと違う
- **WHEN** `skills/yasubuy/SKILL.md` の `name` が `yasubuy-skill`
- **THEN** ファイルを示して誤りと報告する

#### Scenario: 取得用のコード
- **WHEN** スキルの参照の文書に `document.querySelector` を含むコードがある
- **THEN** ファイルと行を示して誤りと報告する

#### Scenario: 名指ししたファイルがない
- **WHEN** `SKILL.md` に `` `spec/missing.md` `` と書いてあり、そのファイルがない
- **THEN** ファイルと行を示して誤りと報告する

#### Scenario: スキルがない
- **WHEN** `skills/` がない
- **THEN** 誤りも警告も出さない
