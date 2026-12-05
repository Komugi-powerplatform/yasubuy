# Tasks

## 1. 着手前の確認

- [ ] 1.1 `oss-vet review-proposal . add-checker` と `oss-vet check-proposal . add-checker` が通ることを確かめる

## 2. 依存

- [ ] 2.1 `requirements.txt`（`PyYAML==6.0.4`・`jsonschema==4.26.0`）と `requirements-dev.txt`（`pytest==9.2.0`）を置き、版を固定する
- [ ] 2.2 固定した版で `oss-vet pypi:pyyaml@6.0.4 pypi:jsonschema@4.26.0 pypi:pytest@9.2.0` をかけ直し、fail がないことを確かめる。クールダウン（7 日）を満たしていることを確かめる
- [ ] 2.3 手元に仮想環境を作り、固定した版を入れる

## 3. 段の判定（TDD）

- [ ] 3.1 `tests/test_tiers.py` に、spec の各シナリオ（順序・確かめられなかった信号・L4 の条件・しきい値の参照・規則の誤り）のテストを書き、失敗することを確かめる
- [ ] 3.2 `tools/yasubuy/tiers.py` に `evaluate_tier` と `RuleError` を実装し、テストを通す
- [ ] 3.3 `rules/cases.yaml` の全例が `evaluate_tier` で `expect` どおりになることを、テストで確かめる

## 4. 検査（TDD）

- [ ] 4.1 `tests/test_checks.py` に、`schema`・`rules`・`packs`・リンク切れの各シナリオのテストを書き（問題のある小さな作業用のリポジトリを `tmp_path` に作る）、失敗することを確かめる
- [ ] 4.2 `packs/schema/sites.schema.json` を書き、`tools/yasubuy/checks.py` に各検査を実装し、テストを通す
- [ ] 4.3 `tools/yasubuy_check.py`（入口）を実装する。サブコマンド・表示・終了コード（0 / 1 / 2）のテストを通す

## 5. リポジトリへの適用

- [ ] 5.1 `python3 tools/yasubuy_check.py all` をこのリポジトリで実行し、誤り 0 件になることを確かめる（誤りが出たら、中身の誤りか検査の誤りかを切り分けて直す）
- [ ] 5.2 `.github/workflows/check.yml` を追加し、push して GitHub Actions が成功することを確かめる
- [ ] 5.3 わざと規則と食い違う例を入れた一時的なブランチで CI が失敗することを確かめ、そのブランチを消す
- [ ] 5.4 `CONTRIBUTING.md` に、PR の前に `python3 tools/yasubuy_check.py all` を実行することを書く

## 6. 完了

- [ ] 6.1 `oss-vet check-proposal . add-checker --stage archive` が通る
