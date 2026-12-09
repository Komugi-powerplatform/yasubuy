## 1. 提案の確かめ

- [x] 1.1 `oss-vet review-proposal . fix-seeds-from-kindle-run` と `oss-vet check-proposal . fix-seeds-from-kindle-run` が通ることを確かめる

## 2. 段の規則

- [x] 2.1 `rules/cases.yaml` と `tests/test_tiers.py` に、件数 3,175・割合 1.0 のヤフオクの出品（L1）と、件数 115・割合 0.98 の Yahoo!フリマの出品（L1）の例を足す
- [x] 2.2 `rules/tiers.yaml` の `seller_review_count` と `seller_good_review_rate` の `how`、`references/signals.md` を直す

## 3. スキルと報告

- [x] 3.1 `references/browsing.md` に、評価のページの数え方と送料の行の写し方を足す
- [x] 3.2 `spec/report.md`・`SKILL.md`・`assets/report-template.md` に、段ごとの最安を一致の候補から選ぶことを足す

## 4. パック

- [x] 4.1 `packs/jp/sites.yaml`: メルカリ・Yahoo!フリマの評価一覧の形、オフモール・トレファクの売り切れ、Amazon の注記
- [x] 4.2 `packs/jp/genres.yaml` に `e-reader` を足す
- [x] 4.3 `CHANGELOG.md` に足し、`pytest` と `tools/yasubuy_check.py all` が通ることを確かめる

## 5. 仕上げ

- [ ] 5.1 PR を出し、CI（check・dco）が通ることを確かめる
- [ ] 5.2 `oss-vet check-proposal . fix-seeds-from-kindle-run --stage archive` が通る
