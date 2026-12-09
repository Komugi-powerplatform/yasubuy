## MODIFIED Requirements

### Requirement: 総額は道具で計算する
道具 `tools/yasubuy_cost.py` は、費用の項目と出どころを受け取り、数値の項目の合計（`total`）、`"不明"` を含むか（`total_has_unknown`）、推定を含むか（`has_estimated`）を出さなければならない (SHALL)。出どころの書き方が誤っていれば、合計を出さずに誤りを返さなければならない (SHALL)。`cost_basis` が辞書でないときや、項目の出どころが辞書でないときも、トレースバックで落ちてはならず (SHALL NOT)、誤り（終了コード 1）を返さなければならない (SHALL)。記録の検査（`tools/yasubuy_check.py schema`）も、同じ形の誤りを誤りとして報告しなければならない (SHALL)。

#### Scenario: 不明を含む
- **WHEN** `{"本体": 9800, "送料": "不明", "手数料": 0}` を渡す
- **THEN** `total` は 9800、`total_has_unknown` は true になる

#### Scenario: 推定を含む
- **WHEN** 本体 9800（確認）と送料 1200（推定・根拠の URL つき）を渡す
- **THEN** `total` は 11000、`has_estimated` は true になる

#### Scenario: 出どころが文字列
- **WHEN** `{"cost": {"本体": 9800}, "cost_basis": {"本体": "shown"}}` を渡す
- **THEN** 落ちずに `[誤り]` で始まる文を出し、終了コード 1 を返す

#### Scenario: cost_basis が辞書でない
- **WHEN** `{"cost": {"本体": 9800}, "cost_basis": "shown"}` を渡す
- **THEN** 落ちずに `[誤り]` で始まる文を出し、終了コード 1 を返す
