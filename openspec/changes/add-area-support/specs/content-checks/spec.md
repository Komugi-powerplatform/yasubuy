## ADDED Requirements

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
