## 1. 提案の確かめ

- [x] 1.1 `oss-vet review-proposal . add-area-support` と `oss-vet check-proposal . add-area-support` が通ることを確かめる

## 2. 地域の台帳と書式

- [ ] 2.1 `packs/schema/areas.schema.json`（パックのスキーマと同じ場所） と `spec/areas.md`（書式・出どころの書き方・ほかの国の足し方）を書く
- [x] 2.2 Wikidata の問い合わせの結果から `packs/jp/areas.yaml`（47 件・`no_road`・出どころ）を作る。ローマ字を足す
- [x] 2.3 ジモティーの地域の一覧のページを 1 回だけ開き、47 件のローマ字を突き合わせる（投稿は集めない）
- [x] 2.4 `packs/jp/sites.yaml` のジモティーに `area_key: romaji` を足し、`notes` の書き方の説明を台帳への参照に直す。パックのスキーマに `area_key` を足す

## 3. 台帳を引く関数（TDD）

- [x] 3.1 読み替え（コード・正式名・短い名・ローマ字、大文字と小文字を区別しない、台帳にない名前は誤り）のテストを書き、`tools/yasubuy/areas.py` を作る
- [x] 3.2 手渡しの範囲の候補（隣から `no_road` を除く）と、サイトごとの `{area}` の値のテストを書き、作る

## 4. 検査（TDD）

- [x] 4.1 `areas` の検査（スキーマ・国のコード・隣の実在と両方向・`no_road`・名前の重なり・`area_key`）のテストを書き、`checks.py` に作る
- [x] 4.2 `tools/yasubuy_check.py` に `areas` を足し、`all` に含める。本物のリポジトリで誤り 0 件を確かめる

## 5. 設定（TDD）

- [x] 5.1 `receiver.area`・`receiver.nearby_areas` を台帳で確かめてコードで書くテスト（台帳にない地域・前の書き方の差分を含む）を書き、`settings.py` を直す
- [x] 5.2 `receiver.remote_island` を変えてよい項目と差分のスキーマに足す
- [x] 5.3 `yasubuy_settings.py areas [--json] [--suggest 地域]` と `show --redact-receiver` のテストを書き、作る

## 6. 費用の出どころと総額（TDD）

- [ ] 6.1 証拠のスキーマに `cost_basis` を足す（書かなくてもよい項目）
- [ ] 6.2 `check schema` の総額と出どころの食い違いの検査のテストを書き、作る。今ある記録 2 件が通ることを確かめる
- [ ] 6.3 `tools/yasubuy/cost.py` と `tools/yasubuy_cost.py`（JSON を受けて合計を出す）のテストを書き、作る

## 7. 文書と見本のスキル

- [ ] 7.1 `spec/settings.md`（変えてよい項目・初回の質問・違和感の表・道具の使い方）、`spec/policy.md` の関わるところ、`CONTRIBUTING.md`（パックに地域の台帳を足すこと）、`spec/evidence.md`（`cost_basis`）、`spec/report.md`（推定の印）を直す
- [ ] 7.2 `skills/yasubuy/SKILL.md` を直す。初回の質問で候補を示す、`{area}` は `areas --json` から取る、報告は `--redact-receiver` を写す、離島の送料、送料の調べ方の順と `yasubuy_cost.py` での合計
- [ ] 7.3 `CHANGELOG.md` の「未リリース」に足す
- [ ] 7.4 `pytest` と `tools/yasubuy_check.py all` が通ることを確かめる

## 8. 仕上げ

- [ ] 8.1 PR を出し、CI（check・dco）が通ることを確かめる
- [ ] 8.2 `oss-vet check-proposal . add-area-support --stage archive` が通る
