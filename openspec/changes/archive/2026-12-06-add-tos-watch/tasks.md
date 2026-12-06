## 1. 準備

- [x] 1.1 `oss-vet review-proposal . add-tos-watch` と `oss-vet check-proposal . add-tos-watch` が通ることを確かめる
- [x] 1.2 `actions/cache` の版をコミットの SHA で固定し、その版で oss-vet をかけ直す（Python の依存は増やさない）

## 2. 判定の部品（TDD）

- [x] 2.1 本文の取り出しと正規化のテストを書く（script・style を除く・文字参照・全角と半角・空白）→ `tools/yasubuy/tos_watch.py` に実装する
- [x] 2.2 引用の抜き出しのテストを書く（「」と ""・10 文字未満を除く・「…」での分割・要約だけ）→ 実装する
- [x] 2.3 状態の判定のテストを書く（優先順・初回・本文がほぼ空・引用が見つからない数）→ 実装する
- [x] 2.4 結果の Markdown のテストを書く（変化なしと初回は載せない・本文や引用の原文を載せない）→ 実装する

## 3. 入口（TDD）

- [x] 3.1 入口のテストを書く。取得を差し替え、ローカルの架空の HTML（`tests/fixtures/tos/`）を返す。見るもの: robots.txt が禁じる・403・読めない robots.txt・前回のハッシュの読み書き・`tos.url` がないサイト → `tools/yasubuy_tos_watch.py` を実装する
- [x] 3.2 Open Terms Archive の記録の判定のテストを書く（記録の日時を差し替える）→ 実装する
- [x] 3.3 パックのスキーマに `tos.ota` を足し、`packs/jp/sites.yaml` の eBay に書く

## 4. 検査の期限

- [x] 4.1 30 日の期限のテストを書く（prohibited で 31 日は警告・30 日は警告なし・conditional で 31 日は警告なし）→ `tools/yasubuy/checks.py` を直す

## 5. ワークフローと文書

- [x] 5.1 `.github/workflows/tos-watch.yml` を書く（毎週と手動・`contents: read`・`issues: write`・キャッシュ・名乗りの変数・issue の作成と更新）
- [x] 5.2 `docs/principles.md` の原則 8 に例外を足し、`GOVERNANCE.md` のパックの節に見張りの issue の扱いを、`docs/publish-checklist.md` に名乗りの設定を足す

## 6. 確かめる

- [x] 6.1 手元で入口を実際のパックに対して 1 回動かし、状態の分かれ方が試しの結果と合うかを見る（取得は各サイト 1 回）
- [x] 6.2 ワークフローを手動で起動し、issue が 1 つでき、規約の本文が載っていないことを確かめる。もう一度起動して、同じ issue が更新されることを確かめる
- [x] 6.3 `yasubuy_check.py all` と pytest と CI が通る
- [x] 6.4 `oss-vet check-proposal . add-tos-watch --stage archive` が通る
