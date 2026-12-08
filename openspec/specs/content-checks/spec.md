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
- サイトに `channel` がない、またはパックの `channels` に定義されていない種類を指している
- `tos` に `checked_at`・`automated_access`・`clause` がない
- `automated_access` が `allowed`・`conditional`・`prohibited`・`unknown` 以外
- `url` がない、または null なのに `automated_access` が `unknown` でない
- パックのファイルに取得用のコード（`querySelector`・`fetch(`・`DOMParser`・`innerText` など）がある

確認日の期限は、別の要件「規約の確認日の期限を、扱いで変える」で決める。

#### Scenario: 確認日が古い
- **WHEN** `automated_access` が `conditional` で、`checked_at` が検査の日から 91 日前のサイトがある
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

### Requirement: push と PR で自動で検査する
リポジトリは、`main` への push と PR のたびに `all` とテストを実行し、誤りがあれば失敗にしなければならない (SHALL)。

#### Scenario: 例を壊す PR
- **WHEN** 規則と食い違う例を含む PR を出す
- **THEN** 自動の検査が失敗する

### Requirement: 規約の確認日の期限を、扱いで変える
`packs` は、確認日（`checked_at`）から期限を過ぎた項目を警告として報告しなければならない (SHALL)。期限は、`automated_access` が `prohibited` の項目では 30 日、それ以外では 90 日とする。起点は、検査を実行した日とする。警告には、期限の日数を示す。

#### Scenario: 禁止のサイトは 30 日で古くなる
- **WHEN** `automated_access` が `prohibited` で、`checked_at` が検査の日から 31 日前のサイトがある
- **THEN** そのサイトの `id` と期限の 30 日を示して警告と報告する

#### Scenario: 禁止でないサイトは 31 日では古くない
- **WHEN** `automated_access` が `conditional` で、`checked_at` が検査の日から 31 日前のサイトがある
- **THEN** 警告しない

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

### Requirement: 地域の台帳を検査する
`areas` は、各パックの地域の台帳を検査し、次のどれかに当たれば誤りとして報告しなければならない (SHALL)。
- 台帳がスキーマに合わない
- コードの頭がパックの国（`region`）と合わない
- 隣の地域が台帳にない、または片方向にしか書かれていない
- `no_road` の組が、隣の組でない
- コード・正式名・短い名・ローマ字が、ほかの地域の名前と重なる
- `search_url` に `{area}` を含むサイトに `area_key` がない、または台帳にない項目を指す

`all` は `areas` も実行しなければならない (SHALL)。

#### Scenario: 片方向の隣
- **WHEN** `JP-13` の隣に `JP-14` があり、`JP-14` の隣に `JP-13` がない
- **THEN** 両方のコードを示して誤りと報告する

#### Scenario: area_key がない
- **WHEN** `search_url` に `{area}` を含み、`area_key` がないサイトがある
- **THEN** そのサイトの `id` を示して誤りと報告する

#### Scenario: all に含まれる
- **WHEN** `all` を実行する
- **THEN** `areas` の検査も実行し、その誤りも数える

### Requirement: 証拠の記録の総額を確かめる
`schema` は、証拠の記録の候補の行について、次に当たれば行番号を示して誤りとして報告しなければならない (SHALL)。
- `total` が `cost` の数値の項目の合計と合わない
- `total_has_unknown` が、`cost` に `"不明"` があるかと合わない
- `cost_basis` の出どころが値と食い違う（`unknown` なのに数値、`shown`・`estimated` なのに `"不明"`、`estimated` なのに `source` がない）

#### Scenario: 合計の誤り
- **WHEN** `cost` が本体 9800・送料 1200 で、`total` が 10800 の行を検査する
- **THEN** その行番号を示して誤りと報告する

#### Scenario: 出どころのない記録
- **WHEN** `cost_basis` を持たず、合計の合う行を検査する
- **THEN** 誤りにならない

### Requirement: 記録と報告に受け取りの地域が残っていないかを手元で検査する
検査の道具は、利用者の差分から受け取りの地域と手渡しの範囲を読み、その地域の台帳の名前（正式名・短い名・ローマ字・コード）と、「都内」「道内」「府内」のような言い方を、指定した記録（`.jsonl`）と報告（`.md`）から探さなければならない (SHALL)。見つかったら誤りにする。ローマ字は、英字の語の一部では当ててはならない (SHALL NOT)。出力には、見つけた語を出してはならない (SHALL NOT)。差分に地域がなければ、検査しない旨を警告で返す。

#### Scenario: 題名に受け取りの地域の名前がある
- **WHEN** 受け取りの地域が東京都の利用者が、題名に「都内手渡し」とある候補の行を含む記録を検査する
- **THEN** 誤りになり、行と項目の位置が出る。「都内」の語は出力に出ない

#### Scenario: URL の地域の部分を伏せていない
- **WHEN** 受け取りの地域が東京都の利用者が、`url` が `https://jmty.jp/tokyo/sale-fur/article-1` の記録を検査する
- **THEN** 誤りになる

#### Scenario: 伏せてある
- **WHEN** `url` が `https://jmty.jp/{area}/sale-fur/article-1` で、題名の地名が「（地域名を省略）」になっている記録を検査する
- **THEN** 誤りはない

#### Scenario: 英字の語の一部
- **WHEN** 手渡しの範囲に千葉県を含む利用者が、`site` が `rakuten-ichiba` の行を含む記録を検査する
- **THEN** `chiba` には当たらず、誤りはない

#### Scenario: 地域が設定されていない
- **WHEN** 差分に受け取りの地域がない利用者が記録を検査する
- **THEN** 警告を 1 件返し、誤りはない

### Requirement: ジャンルの詳細のページの上限を検査する
`packs` は、ジャンルに `detail_limit` があるとき、それが 1〜50 の整数でなければ誤りとして報告しなければならない (SHALL)。`detail_limit` がないジャンルは誤りにしない。

#### Scenario: 上限が範囲の外
- **WHEN** ジャンルの `detail_limit` が 0 か 51、または整数でない
- **THEN** そのジャンルを示して誤りと報告する

#### Scenario: 上限がない
- **WHEN** ジャンルに `detail_limit` がない
- **THEN** 誤りにしない

### Requirement: 候補の受け取り方と価格の種類をスキーマで検査する
`schema` は、候補の行の任意の項目 `receipt`（`delivery`／`handoff`）・`price_kind`（`fixed`／`current_bid`）・`auction`（`buy_now`・`bids`・`ends_at`）を、証拠の記録のスキーマで検査しなければならない (SHALL)。決まった値の外や、`auction` の知らない項目は誤りにする。これらの項目がない行は誤りにしない。

#### Scenario: 決まった値の外
- **WHEN** 候補の行の `receipt` が `pickup`、または `price_kind` が `estimate`
- **THEN** その行を示して誤りと報告する

#### Scenario: オークションの項目
- **WHEN** 候補の行が `price_kind: current_bid` で、`auction` に `buy_now: 29800`・`bids: 1`・`ends_at: "2026-12-09T21:31:00+09:00"` を持つ
- **THEN** 誤りにしない

#### Scenario: 項目のない 0.2.0 の記録
- **WHEN** 候補の行に `receipt`・`price_kind`・`auction` がない
- **THEN** 誤りにしない
