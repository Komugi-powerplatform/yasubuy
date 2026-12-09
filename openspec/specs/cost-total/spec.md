# cost-total Specification

## Purpose

送料などの費用を、調査のたびに利用者の届け先で調べ、出どころ（確認・推定・不明）を付けて記録する。合計は道具で計算し、推定を含む総額に印を付けて、LLM の当て推量や暗算の誤りが最安の順位に紛れ込まないようにする。

## Requirements

### Requirement: 費用に出どころを付ける
証拠の記録の候補の行は、費用の項目ごとの出どころを `cost_basis` に書いてよい (MAY)。書くときは、各項目の `basis` を `shown`（確認）・`estimated`（推定）・`unknown`（不明）のどれかにしなければならない (SHALL)。`estimated` には根拠の URL（`source`）を書かなければならない (SHALL)。`unknown` の項目の値は `"不明"` でなければならず、`shown` と `estimated` の項目の値は数値でなければならない (SHALL)。

#### Scenario: 料金表から推定した送料
- **WHEN** 送料を運送会社の料金表から 1,200 円と推定した候補を記録する
- **THEN** `cost.送料` は 1200、`cost_basis.送料` は `{"basis": "estimated", "source": "<料金表の URL>"}` になる

#### Scenario: 不明なのに数値
- **WHEN** `cost_basis.送料.basis` が `unknown` で、`cost.送料` が 0 の行を検査する
- **THEN** 誤りと報告する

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

### Requirement: 推定を含む総額に印を付ける
報告の表と段ごとの最安では、推定の費用を含む総額に「（推定）」の印を付けなければならない (SHALL)。

#### Scenario: 推定の送料
- **WHEN** 段の最安の候補の送料が推定である
- **THEN** 報告のその総額に「（推定）」が付く
