## 1. 提案の確かめ

- [ ] 1.1 `oss-vet review-proposal . fix-store-tiers` と `oss-vet check-proposal . fix-store-tiers` が通ることを確かめる

## 2. 規則と例（TDD）

- [ ] 2.1 `rules/cases.yaml` に、新しい条件の当たる例・当たらない例（証明書で L1、属性型で L2、`none` で L3、外部の判定がなくて L3）を足し、テストが落ちることを確かめる
- [ ] 2.2 `rules/tiers.yaml` に、信号 `domain_owner_verified` と根拠の出典（JPRS の規則・CA/Browser Forum の基準）を足し、店の L1・L2 の条件を直す。テストを通す

## 3. 文書と見本のスキル

- [ ] 3.1 `spec/tiers.md` に、店と出品の分け方（代金を誰が預かるか）と、持ち主の確認の考え方・限界を書く。`docs/glossary.md` の「店」「出品」を合わせる
- [ ] 3.2 `skills/yasubuy/references/signals.md` に `domain_owner_verified` の確かめ方（`whois` の組織名、`openssl s_client` の `O=`）を足し、`payee_type`・`payment_methods` は通常は確かめられないことを書く。`SKILL.md` の段の手順に、店と出品の分け方を 1 行足す
- [ ] 3.3 `CHANGELOG.md` に足す
- [ ] 3.4 `pytest` と `tools/yasubuy_check.py all` が通ることを確かめる

## 4. 仕上げ

- [ ] 4.1 PR を出し、CI（check・dco）が通ることを確かめる
- [ ] 4.2 `oss-vet check-proposal . fix-store-tiers --stage archive` が通る
