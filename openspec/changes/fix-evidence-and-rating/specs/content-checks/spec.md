## ADDED Requirements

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
