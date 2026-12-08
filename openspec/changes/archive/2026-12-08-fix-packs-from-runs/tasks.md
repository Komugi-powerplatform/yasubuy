## 1. 提案の確かめ

- [x] 1.1 `oss-vet review-proposal . fix-packs-from-runs` と `oss-vet check-proposal . fix-packs-from-runs` が通ることを確かめる

## 2. 上限の検査（TDD）

- [x] 2.1 `tests/` に、`detail_limit` が範囲の外・整数でない・ないときの `check_packs` のテストを書き、落ちることを確かめる
- [x] 2.2 `tools/yasubuy/checks.py` の `check_packs` に検査を足し、テストを通す

## 3. パックと文書

- [x] 3.1 `packs/jp/sites.yaml` を proposal のとおりに直す（yahoo-auctions・2ndstreet・offmall・rakuten-ichiba・trefac・mercari・rakuma・surugaya）
- [x] 3.2 `packs/jp/genres.yaml` に `furniture` を足し、`pc-phone` を直して `detail_limit: 20` を書く
- [x] 3.3 `skills/yasubuy/references/browsing.md` の上限の表に、ジャンルの `detail_limit` を書く
- [x] 3.4 `CHANGELOG.md` に足す
- [x] 3.5 `pytest` と `tools/yasubuy_check.py all` が通ることを確かめる

## 4. 仕上げ

- [x] 4.1 PR を出し、CI（check・dco）が通ることを確かめる
- [x] 4.2 `oss-vet check-proposal . fix-packs-from-runs --stage archive` が通る
