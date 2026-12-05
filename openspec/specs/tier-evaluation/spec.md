# tier-evaluation Specification

## Purpose

候補の信号の値と段の規則（`rules/tiers.yaml`）から、候補の段（L1〜L4）と、L4 のときに当たった除外の条件を、誰が判定しても同じ結果になるように決める。

## Requirements

### Requirement: 段の判定は規則の順序に従う
判定は、規則の `order` に並ぶ段の条件を順に当て、最初に当たった段を結果としなければならない (SHALL)。どの段の条件にも当たらないときは、`otherwise` を持つ段を結果とする。

#### Scenario: 除外の条件が先に当たる
- **WHEN** 出品の信号が `escrow: true`・`seller_review_count: 300`・`off_platform_request: true` で判定する
- **THEN** 結果は L4 になる（L1 の条件も満たすが、`order` で先の L4 が当たる）

#### Scenario: どれにも当たらない
- **WHEN** 店の信号が `domain_age_years: 3`・`payee_type: corporate`・`external_verdict: no_warning` で判定する
- **THEN** 結果は L3 になる

### Requirement: 確かめられなかった信号は条件に当たらない
信号の値が与えられていないとき、その信号を使う条件は、比べ方（eq・in・gte）にかかわらず当たらないものとしなければならない (SHALL)。段を上げる方向にも、除外の方向にも推測しない。

#### Scenario: 外部の判定を確かめていない店
- **WHEN** 店の信号が `domain_age_years: 15`・`payee_type: corporate`・`payment_methods: card_or_cod_or_postpay` で、`external_verdict` がない
- **THEN** 結果は L3 になる（L1 も L2 も `external_verdict` を必要とする）

#### Scenario: 外部への誘導を確かめていない出品
- **WHEN** 出品の信号が `escrow: true`・`seller_review_count: 152` で、`off_platform_request` がない
- **THEN** 結果は L3 になる

### Requirement: L4 のときは当たった除外の条件を返す
結果が L4 のとき、判定は当たった除外の条件の `id` と `label` を返さなければならない (SHALL)。複数の条件に当たったときは、規則に書かれた順で最初のものを返す。

#### Scenario: 銀行振込のみで支払先が個人名
- **WHEN** 店の信号が `payment_methods: bank_transfer_only`・`payee_type: individual` を含む
- **THEN** 結果は L4、当たった条件の `id` は `bank_only_personal_payee` になる

### Requirement: しきい値は名前で参照できる
条件の比べる値がしきい値の名前（`thresholds` のキー）のとき、判定はその `value` を使わなければならない (SHALL)。

#### Scenario: 年数のしきい値
- **WHEN** 店の L2 の条件が `domain_age_years` を `store_l2_domain_age_years`（値 5）と比べ、信号が `domain_age_years: 7` で、ほかの L2 の条件も満たす
- **THEN** 結果は L2 になる

### Requirement: 規則の誤りは判定せずに知らせる
規則が存在しない信号・しきい値・比べ方を使っているとき、判定は結果を返さず、誤りとして知らせなければならない (SHALL)。

#### Scenario: 未定義の信号
- **WHEN** 規則の条件が `signals` にない信号を使っている
- **THEN** 判定は誤りを知らせ、段を返さない
