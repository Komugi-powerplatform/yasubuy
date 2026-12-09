## 1. 提案の確かめ

- [x] 1.1 `oss-vet review-proposal . fix-seeds-from-switch-run` と `oss-vet check-proposal . fix-seeds-from-switch-run` が通ることを確かめる
- [x] 1.2 承認を受けて、D-0057〜D-0059・D-0061 を承認し、D-0060 を `--supersedes D-0053` の decided（D-0062）として起票し直す

## 2. 総額の道具（TDD）

- [ ] 2.1 `tests/test_cost.py` に、出どころが文字列・`cost_basis` が辞書でないときの関数と CLI のテスト、`check schema` が落ちないテストを書き、落ちることを確かめる
- [ ] 2.2 `tools/yasubuy/cost.py` の `errors()` を直し、テストを通す

## 3. 段の規則

- [ ] 3.1 `rules/cases.yaml` と `tests/test_tiers.py` に、直近 100 件の割合 1.00 の出品が L1 になる例を足す
- [ ] 3.2 `rules/tiers.yaml` の `seller_good_review_rate` の `how` に、直近の一部しか出ないサイトと、数が 3 つ並ぶサイトの取り方を足す。`references/signals.md` も合わせる

## 4. スキルと報告

- [ ] 4.1 `SKILL.md` の手順 1 を `show --json --redact-receiver` に変え、段ごとの最安を定額の候補から選ぶと書く
- [ ] 4.2 `references/browsing.md` の上限の表に、評価のページを数えないことを足す
- [ ] 4.3 `spec/report.md` の段ごとの最安と、`assets/report-template.md` を直す

## 5. パックと記録の書き方

- [ ] 5.1 `packs/jp/sites.yaml`: 駿河屋・ブックオフの `search_url`、ヤフオクの `min` の注記、ジモティー・トレファクの並び順の注記
- [ ] 5.2 `packs/jp/genres.yaml` に `game-console` を足す
- [ ] 5.3 `spec/evidence.md` の `count` の説明に、総数が出ないときの書き方を足す
- [ ] 5.4 `CHANGELOG.md` に足し、`pytest` と `tools/yasubuy_check.py all` が通ることを確かめる

## 6. 仕上げ

- [ ] 6.1 PR を出し、CI（check・dco）が通ることを確かめる
- [ ] 6.2 `oss-vet check-proposal . fix-seeds-from-switch-run --stage archive` が通る
