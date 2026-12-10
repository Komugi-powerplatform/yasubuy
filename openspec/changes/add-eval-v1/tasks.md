## 1. 提案の確かめ

- [x] 1.1 `oss-vet review-proposal . add-eval-v1` と `oss-vet check-proposal . add-eval-v1` が通る
- [x] 1.2 承認を受けて、決定を台帳に起票し、design.md に番号を書く

## 2. 書式と抜き出し（TDD）

- [x] 2.1 `eval/schema/item.schema.json`・`label.schema.json` を書き、抜き出しのテスト（入れない項目・古い書式・地域の残り）を書いて落ちることを確かめる
- [x] 2.2 `tools/yasubuy/evalset.py` の抜き出しと、`tools/yasubuy_eval.py extract` を書き、テストを通す

## 3. 正解・採点・凍結（TDD）

- [x] 3.1 正解の書き込み（原文なし・id なし・重複・凍結済み）、採点（割合・取り違えの表・正解なし・ずれ）、凍結（足りない）のテストを書き、落ちることを確かめる
- [x] 3.2 `label`・`score`・`freeze` を書き、テストを通す

## 4. 検査（TDD）

- [x] 4.1 `check eval` と `check eval-frozen` のテストを書き、落ちることを確かめる
- [x] 4.2 `tools/yasubuy_check.py` に足し、`all` に `eval` を入れ、CI に `eval-frozen` を足す

## 5. データと文書

- [x] 5.1 6 件の記録から `eval/v1/items.jsonl` を作り、`check eval` と地域の検査を通す。中身を目で見て、題名や地名がないことを確かめる
- [x] 5.2 `eval/README.md` を書き、CONTRIBUTING・GOVERNANCE・README・CHANGELOG を直す
- [x] 5.3 `pytest` と `tools/yasubuy_check.py all` が通る

## 6. 仕上げ

- [ ] 6.1 PR を出し、CI（check・dco）が通る
- [ ] 6.2 `oss-vet check-proposal . add-eval-v1 --stage archive` が通る
