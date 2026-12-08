## 1. 提案の確かめ

- [ ] 1.1 `oss-vet review-proposal . fix-evidence-and-rating` と `oss-vet check-proposal . fix-evidence-and-rating` が通ることを確かめる

## 2. 記録の項目（TDD）

- [ ] 2.1 `tests/` に、`receipt`・`price_kind`・`auction` の値の外・知らない項目・項目なしの `schema` のテストを書き、落ちることを確かめる
- [ ] 2.2 `spec/schema/evidence.schema.json` に項目を足し、テストを通す
- [ ] 2.3 `spec/evidence.md` の表と例に項目を足す

## 3. 段の規則（TDD）

- [ ] 3.1 `rules/cases.yaml` に、割合が低い出品（L2）・割合を確かめていない出品（L2）の例を足し、既存の L1 の例に割合を足す。`tests/test_tiers.py` にも同じ組を足し、落ちることを確かめる
- [ ] 3.2 `rules/tiers.yaml` に信号 `seller_good_review_rate`、しきい値 `listing_l1_min_good_review_rate`、根拠（`sources`）を足し、出品の L1 に条件を足して、テストと `check rules` を通す
- [ ] 3.3 `seller_review_count` の取り方に、メルカリ Shops はショップ全体の評価を使うと書く

## 4. 文書とスキル

- [ ] 4.1 `spec/tiers.md`・`docs/glossary.md` の強い信号の例に、良い評価の割合を足す
- [ ] 4.2 `spec/report.md`（推奨）と `skills/yasubuy/SKILL.md` に、現在価格と手渡しの候補の書き方を足す
- [ ] 4.3 `skills/yasubuy/references/signals.md` に新しい信号の取り方を足す
- [ ] 4.4 `CHANGELOG.md` に足す
- [ ] 4.5 `pytest` と `tools/yasubuy_check.py all` が通ることを確かめる

## 5. 仕上げ

- [ ] 5.1 PR を出し、CI（check・dco）が通ることを確かめる
- [ ] 5.2 `oss-vet check-proposal . fix-evidence-and-rating --stage archive` が通る
