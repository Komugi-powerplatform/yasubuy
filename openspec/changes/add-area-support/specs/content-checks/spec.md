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
