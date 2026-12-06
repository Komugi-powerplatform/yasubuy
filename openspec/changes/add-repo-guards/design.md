# Design

## Context

- 検査の道具は `tools/yasubuy/checks.py`（判定の関数が `Finding` のリストを返す）と、`tools/yasubuy_check.py`（サブコマンドの CLI。誤りがあれば終了コード 1）に分かれている。新しい検査もこの形に合わせる。
- 台帳の行は 2 種類ある。`add`（新しい決定・提案）と、`status`（承認・取り下げ。`id`・`ts`・`status`・`evidence` を持ち、承認の行は `decided_by`、取り下げの行は `reason`・`superseded_by` も持つ）。いまの GOVERNANCE は `add` の書式しか書いていない。
- CI（`check.yml`）は `push`（main）と `pull_request` で 1 つのジョブ `check` を走らせ、ルールセットはそれを必須にしている。checkout は既定の浅い取得（深さ 1）。
- 公開前の 41 コミットには `Signed-off-by` がない。メンテナーはルールセットをバイパスして `main` に直接 push できる。

## Goals / Non-Goals

**Goals:**
- 台帳の書き換え・削除と、書式から外れた行（特に AI が `decided` にした行）を、PR の段階で止める。
- PR のすべてのコミットに、作者と一致する DCO の署名を求める。
- 判定は純粋な関数にし、git を使う部分は CLI に閉じ込めて、手元のテストで確かめられるようにする。

**Non-Goals:**
- 過去のコミットの署名の後付け、直接 push の DCO の検査、決定の中身の妥当性の判定（proposal の「作らないもの」）。

## Decisions

- **判定は新しいモジュール `tools/yasubuy/guards.py` に置く**（D-0020・D-0021）。`checks.py` はファイルの中身の検査で、git の履歴を扱わない。新しいモジュールは次の純粋な関数を持つ。
  - `check_ledger(base_text: str | None, head_text: str) -> list[Finding]`: `head_text.startswith(base_text)` で追記だけかを判定し、残りの行を 1 行ずつ書式で検査する。`id` の重複と `status` の行の参照先は、base の行も含めて数える。
  - `check_dco(commits: list[Commit]) -> list[Finding]`: `Commit` は SHA・作者の名前・メールアドレス・件名・本文を持つ。本文の `Signed-off-by:` の行を正規表現 `^Signed-off-by:\s*(.+?)\s*<([^>]+)>\s*$`（行ごと）で拾い、作者と比べる。
- **git の呼び出しは CLI に置く。** 台帳は `git show <base>:docs/decisions/decisions.jsonl`（ないときは `None`）。コミットは `git log --no-merges --format=<NUL 区切り> <base>..<head>`。マージのコミットは `--no-merges` で除く。
- **CI は 2 か所に分ける。**
  - ジョブ `check` に台帳の検査を足す。PR では `github.event.pull_request.base.sha`、push では `github.event.before` と比べる。`before` が全部 0（新しいブランチ）のときは `HEAD^` と比べる。比べる元を取るため、checkout を `fetch-depth: 0` にする。
  - 新しいジョブ `dco` を足す。PR のときだけ走り、PR の base と head の SHA を渡す。ルールセットの必須の検査に `dco` を足す。
- **Web の画面からのコミットにも署名を求める。** リポジトリの設定「web でのコミットに sign-off を求める」（`web_commit_signoff_required`）を有効にする。PR を画面で直した人が、DCO の検査で止まらないようにするため。
- **比べ方は大文字と小文字を区別しない。** メールアドレスと名前の前後の空白を除き、`casefold` して比べる。GitHub の noreply アドレスは、そのまま一致するので特別に扱わない。

## Risks / Trade-offs

- [外の人が署名を付け忘れて PR が止まる] → 誤りの出力と CONTRIBUTING に、直し方（`git commit --amend -s`、複数なら `git rebase --signoff <base>`、そのあと `git push --force-with-lease`）を書く。
- [メンテナーの直接 push は DCO の検査を通らない] → 受け入れる。直接 push はメンテナーだけで、メンテナーは `git commit -s` で署名する。台帳の検査は push でも走る。
- [`fetch-depth: 0` で checkout が遅くなる] → リポジトリは小さい（コミット 50 件ほど）。大きくなったら、base の SHA だけを取る形に変える。
- [台帳の最終行に改行がない状態で行を足す] → `startswith` での判定は変わらない。足した部分の先頭が前の行とつながった場合は、JSON として読めず誤りになる。`decide` は必ず改行を付けるので、通常は起きない。
- [スカッシュでマージすると、まとめたコミットの作者はメンテナーの設定次第] → マージの方法は「マージのコミット」か「リベース」を使う、と CONTRIBUTING には書かない（メンテナー側の運用）。スカッシュでも `main` への push には DCO の検査は走らないので、PR の段階の検査で足りる。
