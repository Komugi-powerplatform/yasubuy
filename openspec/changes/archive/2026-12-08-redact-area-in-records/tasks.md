## 1. 提案の確かめ

- [x] 1.1 `oss-vet review-proposal . redact-area-in-records` と `oss-vet check-proposal . redact-area-in-records` が通ることを確かめる

## 2. 漏れの検査（TDD）

- [x] 2.1 `tests/test_privacy.py` に、spec のシナリオ（題名・URL・伏せてある・英字の語の一部・地域なし・語を出力に出さない）のテストを書き、落ちることを確かめる
- [x] 2.2 `tools/yasubuy/privacy.py` に、語の一覧を作る関数と、ファイルから漏れを探す関数を作り、テストを通す
- [x] 2.3 `tools/yasubuy_check.py` に `privacy` のサブコマンド（`--local` と探す順）を足し、CLI のテストを通す

## 3. 文書と見本のスキル

- [x] 3.1 `spec/evidence.md` と `spec/report.md` に伏せ方（`{area}`・「（地域名を省略）」・受け渡しの場所の書き方）と、`privacy` の検査、市区町村は見つけられないことを書く。`spec/areas.md` の「地域を残さない」から参照する
- [x] 3.2 `skills/yasubuy/SKILL.md` に、記録と報告を書いたあと `privacy` を通す手順を足す
- [x] 3.3 `CHANGELOG.md` に足す
- [x] 3.4 `pytest` と `tools/yasubuy_check.py all` が通ることを確かめる

## 4. 仕上げ

- [x] 4.1 PR を出し、CI（check・dco）が通ることを確かめる
- [x] 4.2 `oss-vet check-proposal . redact-area-in-records --stage archive` が通る
