## ADDED Requirements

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
