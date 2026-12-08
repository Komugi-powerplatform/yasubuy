## ADDED Requirements

### Requirement: 出品の L1 には良い評価の割合を求める
出品の L1 の条件は、外部への誘導がないこと・エスクロー・評価の件数に加えて、出品者の良い評価の割合（`seller_good_review_rate`）がしきい値 `listing_l1_min_good_review_rate`（0.95、仮の値）以上であることを求めなければならない (SHALL)。割合を確かめていないときは L1 に当たらない。L2 の条件は変えない。

#### Scenario: 良い評価の割合が高い
- **WHEN** 出品の信号が `escrow: true`・`seller_review_count: 152`・`seller_good_review_rate: 0.99`・`off_platform_request: false`
- **THEN** 結果は L1 になる

#### Scenario: 良い評価の割合が低い
- **WHEN** 出品の信号が `escrow: true`・`seller_review_count: 3`・`seller_good_review_rate: 0.67`・`off_platform_request: false`
- **THEN** 結果は L2 になる

#### Scenario: 割合を確かめていない
- **WHEN** 出品の信号が `escrow: true`・`seller_review_count: 152`・`off_platform_request: false` で、`seller_good_review_rate` がない
- **THEN** 結果は L2 になる
