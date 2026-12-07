## 1. 提案の確かめ

- [ ] 1.1 `oss-vet review-proposal . add-area-support` と `oss-vet check-proposal . add-area-support` が通ることを確かめる

## 2. 地域の台帳と書式

- [ ] 2.1 `spec/schema/areas.schema.json` と `spec/areas.md`（書式・出どころの書き方・ほかの国の足し方）を書く
- [ ] 2.2 Wikidata の問い合わせの結果から `packs/jp/areas.yaml`（47 件・`no_road`・出どころ）を作る。ローマ字を足す
- [ ] 2.3 ジモティーの地域の一覧のページを 1 回だけ開き、47 件のローマ字を突き合わせる（投稿は集めない）
- [ ] 2.4 `packs/jp/sites.yaml` のジモティーに `area_key: romaji` を足し、`notes` の書き方の説明を台帳への参照に直す。パックのスキーマに `area_key` を足す

## 3. 台帳を引く関数（TDD）

- [ ] 3.1 読み替え（コード・正式名・短い名・ローマ字、大文字と小文字を区別しない、台帳にない名前は誤り）のテストを書き、`tools/yasubuy/areas.py` を作る
- [ ] 3.2 手渡しの範囲の候補（隣から `no_road` を除く）と、サイトごとの `{area}` の値のテストを書き、作る

## 4. 検査（TDD）

- [ ] 4.1 `areas` の検査（スキーマ・国のコード・隣の実在と両方向・`no_road`・名前の重なり・`area_key`）のテストを書き、`checks.py` に作る
- [ ] 4.2 `tools/yasubuy_check.py` に `areas` を足し、`all` に含める。本物のリポジトリで誤り 0 件を確かめる

## 5. 設定（TDD）

- [ ] 5.1 `receiver.area`・`receiver.nearby_areas` を台帳で確かめてコードで書くテスト（台帳にない地域・前の書き方の差分を含む）を書き、`settings.py` を直す
- [ ] 5.2 `receiver.remote_island` を変えてよい項目と差分のスキーマに足す
- [ ] 5.3 `yasubuy_settings.py areas [--json] [--suggest 地域]` と `show --redact-receiver` のテストを書き、作る

## 6. 文書と見本のスキル

- [ ] 6.1 `spec/settings.md`（変えてよい項目・初回の質問・違和感の表・道具の使い方）、`spec/policy.md` の関わるところ、`CONTRIBUTING.md`（パックに地域の台帳を足すこと）を直す
- [ ] 6.2 `skills/yasubuy/SKILL.md` を直す。初回の質問で候補を示す、`{area}` は `areas --json` から取る、報告は `--redact-receiver` を写す、離島の送料
- [ ] 6.3 `CHANGELOG.md` の「未リリース」に足す
- [ ] 6.4 `pytest` と `tools/yasubuy_check.py all` が通ることを確かめる

## 7. 仕上げ

- [ ] 7.1 PR を出し、CI（check・dco）が通ることを確かめる
- [ ] 7.2 `oss-vet check-proposal . add-area-support --stage archive` が通る
