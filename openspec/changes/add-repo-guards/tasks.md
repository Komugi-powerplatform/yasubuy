# Tasks

## 1. 着手の前に

- [x] 1.1 `oss-vet review-proposal . add-repo-guards` と `oss-vet check-proposal . add-repo-guards` が通ることを確かめる

## 2. 台帳の検査（TDD）

- [x] 2.1 `check_ledger` のテストを書く（足しただけ・書き換え・削除・base に台帳がない・JSON として読めない行・`op` の値・`add` の必須の項目・`id` の重複・`status` の行の参照先・`decided` で `agent`・`decided` で根拠が空・行の番号）→ `tools/yasubuy/guards.py` に実装する
- [x] 2.2 いまの台帳全体を `check_ledger(None, いまの台帳)` に通し、既存の 30 行ほどが誤りにならないことを確かめる（誤りが出たら、検査ではなく書式の読み違いを疑い、GOVERNANCE と突き合わせる）

## 3. DCO の検査（TDD）

- [x] 3.1 `check_dco` のテストを書く（署名あり・署名なし・名前違い・メールアドレス違い・大文字と小文字の違いは通す・署名の行が複数・誤りに短い SHA と件名）→ 実装する

## 4. 入口（TDD）

- [x] 4.1 入口のテストを書く。一時的な git リポジトリを作り、`ledger --base` と `dco --base --head` を実際の git で動かす（追記だけ・書き換え・base に台帳がない・署名なしのコミット・マージのコミットは除く・終了コード・直し方の表示）→ `tools/yasubuy_check.py` にサブコマンドを足す

## 5. CI・設定・文書

- [x] 5.1 `.github/workflows/check.yml` を直す: checkout を `fetch-depth: 0` に、ジョブ `check` に台帳の検査（PR は base の SHA、push は `before`、全部 0 なら `HEAD^`）、PR だけで走るジョブ `dco` を足す
- [x] 5.2 `CONTRIBUTING.md` の DCO の節を、いまの形（すべての PR で必須・付け忘れたときの直し方）に書き直す。`GOVERNANCE.md` の決定の記録の節に、`status` の行の書式と CI での検査を書き足す。`docs/publish-checklist.md` の 2 項目を済みにする
- [ ] 5.3 ルールセット「main を守る」の必須の検査に `dco` を足し、リポジトリの設定 `web_commit_signoff_required` を有効にする

## 6. 確かめる

- [ ] 6.1 `yasubuy_check.py all` と pytest が通る
- [ ] 6.2 ブランチから PR を出し、`check` と `dco` が通ることを確かめる。同じ PR に署名のないコミットを足して `dco` が失敗し、マージできない表示になることを確かめてから、そのコミットを直す
- [ ] 6.3 `oss-vet check-proposal . add-repo-guards --stage archive` が通る
