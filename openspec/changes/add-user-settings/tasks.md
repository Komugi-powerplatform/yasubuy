## 1. 準備

- [ ] 1.1 `oss-vet review-proposal . add-user-settings` と `oss-vet check-proposal . add-user-settings` が通ることを確かめる
- [ ] 1.2 依存が増えないことを確かめる（`requirements*.txt` を変えない。PyYAML 6.0.4・jsonschema 4.26.0 を流用）

## 2. 仕様とパック（書式 0.2.0）

- [ ] 2.1 `packs/schema/sites.schema.json` に `channels` と各サイトの `channel`（必須）を足し、`group`・`groups` を消す。`packs/jp/sites.yaml` を design の表のとおりに書き換える
- [ ] 2.2 `spec/default-policy.yaml` を作り、`spec/schema/policy.schema.json` を 0.2.0 の `scope`・`tos`・`composition_defaults` に合わせる
- [ ] 2.3 `spec/schema/policy.local.schema.json` を作る（変えてよい項目・`receiver`・`history` だけ）
- [ ] 2.4 `spec/schema/evidence.schema.json` の run の行に `user_overrides` を足す（`receiver` を拒む）
- [ ] 2.5 `spec/policy.md` を 2 層の書式に書き直し、`spec/settings.md`（変えてよい項目・初回の質問・違和感の対応表・履歴）を新設し、`spec/report.md` に「今回効いた設定」、`spec/evidence.md` に `user_overrides` を足す
- [ ] 2.6 `spec/README.md`・`rules/`・`packs/` の版の表記を 0.2.0 にし、変更の記録を書く

## 3. 道具（TDD）

- [ ] 3.1 重ね合わせのテストを書く（差分なし・一部の項目・配列の置き換え・出どころ）→ `tools/yasubuy/settings.py` に実装する
- [ ] 3.2 `set` のテストを書く（変えてはいけない項目・値の誤り・パックにない種類やサイト・`--said` なし・履歴の追記・既定と同じ値は差分から消える）→ 実装する
- [ ] 3.3 `undo` のテストを書く（打ち消しの追記・2 回続けた undo・打ち消すものがない）→ 実装する
- [ ] 3.4 `tools/yasubuy_settings.py`（`show`・`show --changed`・`set`・`undo`、終了コード）のテストを書く → 実装する
- [ ] 3.5 検査のテストを書く（`.local.yaml` を差分のスキーマで検査・`channel` がない／定義にない・既定の方針がパックにない種類を指す）→ `tools/yasubuy/checks.py` を直す
- [ ] 3.6 `python3 tools/yasubuy_check.py all` と `pytest` がすべて通る

## 4. 文書

- [ ] 4.1 `docs/glossary.md` に「売り場の種類」「既定の方針」「利用者の差分」を足す
- [ ] 4.2 `CONTRIBUTING.md` の検査の節に、差分のファイルの検査と `yasubuy_settings.py` を書く

## 5. 手元のスキル

- [ ] 5.1 `~/.claude/skills/used-cheapest-finder/SKILL.md`（手順 0・5・7）と `templates/report.md` を design の 9 のとおりに直す
- [ ] 5.2 スキルの `policy.yaml` を `trash/` に移し、`references/` の中の `policy.yaml` への参照を直す

## 6. 確かめる

- [ ] 6.1 一時ディレクトリの差分のファイルで、初回の 3 問の答えを `set` → `show --changed` → 違和感からの `set` → `undo` の流れを通し、履歴と差分の中身を確かめる
- [ ] 6.2 CI（GitHub Actions）が通ることを確かめる
- [ ] 6.3 `oss-vet check-proposal . add-user-settings --stage archive` が通る
