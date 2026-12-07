## 1. 提案の確かめ

- [x] 1.1 `oss-vet review-proposal . fix-verdict-and-mall-domain` と `oss-vet check-proposal . fix-verdict-and-mall-domain` が通ることを確かめる

## 2. 例と規則（TDD）

- [x] 2.1 `rules/cases.yaml` に、モールの出店の例（購入保護なしでドメインの信号なし → L3、購入保護あり → L1）を足し、テストで照らし合わせる
- [x] 2.2 `rules/tiers.yaml` の `external_verdict` の `how` を、ホスト名だけを入れること・結果の読み方に直す。テストを通す

## 3. 文書と見本のスキル

- [x] 3.1 `spec/tiers.md` に、モールの出店でドメインの信号を使わないことと、外部の判定の入れ方を書く
- [x] 3.2 `skills/yasubuy/references/signals.md` の `external_verdict` の行に、入れ方と結果の文言の読み方を書き、モールの出店の注意を足す。`SKILL.md` の段の手順に 1 行足す
- [x] 3.3 `CHANGELOG.md` に足す
- [x] 3.4 `pytest` と `tools/yasubuy_check.py all` が通ることを確かめる

## 4. 仕上げ

- [ ] 4.1 PR を出し、CI（check・dco）が通ることを確かめる
- [ ] 4.2 `oss-vet check-proposal . fix-verdict-and-mall-domain --stage archive` が通る
