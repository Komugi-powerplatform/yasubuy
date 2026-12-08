## ADDED Requirements

### Requirement: ジャンルの詳細のページの上限を検査する
`packs` は、ジャンルに `detail_limit` があるとき、それが 1〜50 の整数でなければ誤りとして報告しなければならない (SHALL)。`detail_limit` がないジャンルは誤りにしない。

#### Scenario: 上限が範囲の外
- **WHEN** ジャンルの `detail_limit` が 0 か 51、または整数でない
- **THEN** そのジャンルを示して誤りと報告する

#### Scenario: 上限がない
- **WHEN** ジャンルに `detail_limit` がない
- **THEN** 誤りにしない
