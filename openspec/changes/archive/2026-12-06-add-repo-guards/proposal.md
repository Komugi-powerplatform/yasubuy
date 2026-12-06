# Proposal

## Why

公開して、外の人が PR を出せるようになった。しかし、統制の文書が約束している 2 つの決まりは、まだ機械で確かめていない。

- 決定の台帳（`docs/decisions/decisions.jsonl`）は「行を書き換えず、足すだけ」と GOVERNANCE に書いたが、PR で過去の行を書き換えても止まらない。台帳は「今の決定」の唯一の根拠なので、書き換えは決定の改ざんと同じである。
- CONTRIBUTING は「公開と同時に `Signed-off-by` を自動の検査で確かめる」と約束したが、まだ入っていない。

## What Changes

- 検査の道具 `tools/yasubuy_check.py` に、サブコマンドを 2 つ足す。
  - `ledger --base <コミット>`: base の台帳の内容が、いまの台帳の先頭とバイト単位で一致すること（追記だけ）を確かめる。足した行は、GOVERNANCE の書式（`op` が `add` か `status`、必須の項目、`status` の値）に従い、`decided` の行は `decided_by` が `user` で `evidence` が空でないこと。`status` の行の `id` は、それより前に `add` された決定を指すこと。
  - `dco --base <コミット> --head <コミット>`: その範囲のすべてのコミット（マージのコミットを除く）に、作者の名前とメールアドレスに一致する `Signed-off-by:` の行があることを確かめる。
- CI（`.github/workflows/check.yml`）に、2 つの検査を足す。PR では PR の base と head を比べる。`main` への push では、台帳だけを直前のコミットと比べる。DCO の検査は PR だけで走らせる。
- ルールセット「main を守る」の必須の検査に、DCO の検査を足す。
- CONTRIBUTING の DCO の節を、いまの形（すべての PR で必須・付け忘れたときの直し方）に書き直す。GOVERNANCE の決定の記録の節に、`status` の行の書式と、CI で追記だけを確かめていることを書き足す。
- DCO App は入れない。決定 D-0003（「DCO App で強制する」）を、自作の検査で強制する決定で置き換える（ユーザーの承認が要る）。

## Capabilities

### New Capabilities

- `repo-guards`: リポジトリの統制の約束（台帳は追記だけ・DCO）を、PR と push のたびに機械で確かめること。

### Modified Capabilities

なし（`content-checks` の検査の中身は変えない。サブコマンドを足すだけ）

## 既存実装の調査

調べた時間: 約 15 分（oss-vet・gh で DCO の検査の候補・台帳の書式の実物）

| 機能 | 判断 | 理由・借りるもの |
|---|---|---|
| DCO の判定（`Signed-off-by` が作者と一致するか） | 自作 | 候補はすべて oss-vet で fail（下の表）。要るのは「コミットのメッセージの末尾に、作者と同じ名前とメールアドレスの `Signed-off-by:` があるか」だけで、30 行ほど。判定の決まり（作者との一致・マージのコミットを除く）は DCO App の考え方を借りる |
| コミットの範囲の取り出し | 採用（既存） | `git log --format` で作者・メッセージを取り出す。GitHub のランナーの `git` を使い、新しい依存を入れない |
| 台帳の追記だけの判定 | 自作 | 合う既存の道具がない。`git show <base>:<path>` の内容が、いまのファイルの先頭と一致するかを比べるだけで、10 行ほど |
| 台帳の行の書式の検査 | 自作 | 書式は GOVERNANCE に書いたこのプロジェクト独自のもの。JSON Schema にするほどの量ではなく、検査の道具の既存の書き方（`Finding` を返す関数）に合わせる |
| 検査を必須にする | 採用（設定） | GitHub のルールセットの必須の検査（`required_status_checks`）。すでに `check` を必須にしている |

| 候補 | 総合 | 見送った理由 / 採用の条件 |
|---|---|---|
| github:dcoapp/app | fail | 見送り。DCO の検査として最も使われている GitHub App（ISC）。oss-vet は adoption が fail（スター 351）。外部のアプリにリポジトリの権限を渡すことになり、判定を手元のテストで確かめられない。判定の決まりだけを借りる |
| pypi:dco-check | fail | 見送り。Apache-2.0 で保守もされているが、scorecard 3.8 と adoption（スター 15）が fail。要る判定は 30 行ほどで、依存を足すほどではない |
| github:tim-actions/dco | fail | 見送り。ライセンスの表示がなく、最終 push が 2023-07 |

## 作らないもの

- 過去のコミットへの `Signed-off-by` の後付け。公開より前の 41 コミットは、履歴を書き換えないため検査の対象外にする（PR の範囲だけを見る）。
- メンテナーがルールセットをバイパスして `main` に直接 push したコミットの DCO の検査。台帳の検査は push でも走る。
- 台帳の中身の正しさ（決定が妥当か、根拠の発言が本当か）。書式と追記だけを確かめる。
- 行動規範の報告の窓口。別に決める。

## Impact

- 変わるファイル: `tools/yasubuy/checks.py`（または新しい `tools/yasubuy/guards.py`）、`tools/yasubuy_check.py`、`.github/workflows/check.yml`、`CONTRIBUTING.md`、`GOVERNANCE.md`、`docs/publish-checklist.md`
- 新しいテスト: `tests/test_guards.py`（一時的な git リポジトリを作って試す）
- 依存: 増えない
- 設定: ルールセットの必須の検査に DCO の検査（ジョブ名 `dco`）を足す
- 外の人への影響: PR のすべてのコミットに `git commit -s` が要る。付け忘れたら PR が止まる（直し方を CONTRIBUTING に書く）
