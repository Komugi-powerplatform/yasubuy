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

### Requirement: ドメインの持ち主の確認で店の段を決められる
店の規則は、ドメインの持ち主を書類で確かめた第三者の確認（`domain_owner_verified`）を、強い信号として使わなければならない (SHALL)。値は、属性型の JP ドメインの登録者（`registry_verified`）、組織名の入った TLS 証明書（`certificate_verified`）、どちらでもない（`none`）のどれかとする。店の段は、次の条件で決めなければならない (SHALL)。
- L1: モールの購入保護が効く。または、登録から 10 年以上・支払先が法人名・カードなどの支払方法・外部の判定で危険なし。または、登録から 10 年以上・持ち主が確認済み（`registry_verified` か `certificate_verified`）・外部の判定で危険なし
- L2: 登録から 5 年以上・支払先が法人名か持ち主が確認済み・外部の判定で危険なし

#### Scenario: 組織名の入った証明書の老舗
- **WHEN** 登録から 20 年・`domain_owner_verified` が `certificate_verified`・外部の判定で危険なしで、支払先と支払方法を確かめていない店を判定する
- **THEN** L1 になる

#### Scenario: 属性型の JP ドメインで中くらいの年数
- **WHEN** 登録から 7 年・`domain_owner_verified` が `registry_verified`・外部の判定で危険なしの店を判定する
- **THEN** L2 になる

#### Scenario: 持ち主を確かめられない
- **WHEN** 登録から 20 年・`domain_owner_verified` が `none`・外部の判定で危険なしで、支払先と支払方法を確かめていない店を判定する
- **THEN** L3 になる

#### Scenario: 外部の判定を確かめていない
- **WHEN** 登録から 20 年・`domain_owner_verified` が `registry_verified` で、外部の判定を確かめていない店を判定する
- **THEN** L3 になる（推測で段を上げない）

### Requirement: 代金を誰が預かるかで、店と出品を分ける
候補に当てる物差しは、代金を誰が預かるかで決めなければならない (SHALL)。
- 場の運営が代金を預かり、受け取りの評価の後に売り手に渡す（エスクロー）なら、売り手が事業者でも出品（`listing`）とする
- 店が代金を受け取るなら店（`store`）とし、モールが補償するときはモールの購入保護を信号として数える

#### Scenario: フリマの中の事業者の出店
- **WHEN** フリマの運営が代金を預かる、事業者の出店（例: メルカリ Shops）の候補を記録する
- **THEN** `target` は `listing` になり、出品の物差しで段を決める

#### Scenario: モールの出店
- **WHEN** 店が代金を受け取り、モールが購入保護で補償する出店の候補を記録する
- **THEN** `target` は `store` になり、`mall_buyer_protection` を信号として数える

### Requirement: 外部の判定はホスト名で確かめ、決まった文言だけを値に読む
外部の判定サービスにはホスト名だけを入れなければならない (SHALL)。パスや検索語を付けた URL を入れてはならない。結果は次のとおりに読まなければならない (SHALL)。
- 正規のサイトと判定された結果（SAGICHECK の「正規のものであるように思われます」）は `no_warning`
- 危険や詐欺の疑いを示す結果は `dangerous`
- データが見つからない結果や、そのほかの結果は、確かめられなかった信号とし、値を入れない

#### Scenario: パス付きの URL で「データなし」になった
- **WHEN** 一覧のページの URL を入れて「サイトのデータが見つかりませんでした」になった
- **THEN** ホスト名だけで入れ直し、その結果で値を決める

#### Scenario: ホスト名でもデータがない
- **WHEN** ホスト名だけで入れても「サイトのデータが見つかりませんでした」になった店を判定する
- **THEN** `external_verdict` は確かめられなかった信号になり、店は L1・L2 にならない

### Requirement: モールの出店ではモールのドメインの信号を使わない
モールの運営以外の事業者がモールで売る候補では、ドメインの信号（`domain_age_years`・`domain_owner_verified`・`external_verdict`）を記録してはならない (SHALL NOT)。段は、モールの購入保護などの、その出店に効く信号で決める。モールの運営自身が売る候補では、運営のドメインの信号を使ってよい。

#### Scenario: 購入保護のないモールの出店
- **WHEN** モールの購入保護が効かない出店者の候補を、ドメインの信号なしで判定する
- **THEN** L3 になる

#### Scenario: 購入保護のあるモールの出店
- **WHEN** モールの購入保護が効く出店者の候補を判定する
- **THEN** ドメインの信号がなくても L1 になる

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

### Requirement: 良い評価の割合はサイトの評価の出し方に合わせて取る
規則の `seller_good_review_rate` の取り方は、評価の内訳が直近の一部しか出ないサイトでは、その表示の良い評価の割合を使い、報告に範囲を書くよう定めなければならない (SHALL)。総合評価・人数・件数が並ぶサイトでは、評価の件数を分母、良い評価の件数を分子にするよう定めなければならない (SHALL)。「すべて・良い・悪い」の件数が出るサイトでは、「すべて」を分母、「良い」を分子にするよう定めなければならない (SHALL)。`seller_review_count` には割合の分母と同じ件数を入れ、総合評価（良い−悪いの点）を入れてはならない (SHALL NOT)。しきい値と段の条件は変えない。

#### Scenario: 直近 100 件だけが出るサイト
- **WHEN** 出品者の評価一覧が「良かった 100・残念だった 0」の直近 100 件だけを出し、エスクローがあり、評価の件数が 476、外部への誘導がない
- **THEN** 割合は 1.00 として記録でき、結果は L1 になり、報告に「割合は直近 100 件のもの」と書く

#### Scenario: 数が 3 つ並ぶサイト
- **WHEN** 評価のページに総合評価 2,771 と、良い 3,160・どちらでもない 10・悪い 5 の件数が出る
- **THEN** `seller_review_count` は 3,175、割合は 3,160 ÷ 3,175（約 1.00）とする

#### Scenario: すべて・良い・悪いが出るサイト
- **WHEN** 評価のページに「すべて（115）・良い（113）・悪い（1）」が出る
- **THEN** `seller_review_count` は 115、割合は 113 ÷ 115（約 0.98）とする
