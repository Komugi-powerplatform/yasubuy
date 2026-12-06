# Tasks

## 1. 着手の前に

- [x] 1.1 `oss-vet review-proposal . add-sample-skill` と `oss-vet check-proposal . add-sample-skill` が通ることを確かめる

## 2. スキルの検査（TDD）

- [x] 2.1 `check_skills` のテストを書く（正しいスキル・`skills/` がない・前置きがない・`name` の文字と長さ・ディレクトリ名との違い・`description` の長さ・501 行・取得用のコードの印・名指ししたファイルがない・`{q}` などの型は見ない）→ `tools/yasubuy/checks.py` に実装する
- [x] 2.2 `all` に含め、サブコマンド `skills` を足す（入口のテスト）

## 3. スキル本体

- [ ] 3.1 `skills/yasubuy/SKILL.md` を書く（リポジトリの場所・設定・条件・回り方・中身・段・総額・報告・次の行動・設定の直し方・守ること）。手元のスキルから、取得用のコード・自動の送信・作者宛てのメール・固有の話を除く
- [ ] 3.2 `references/browsing.md`（汎用の操作だけ・ページ数の上限・ログインと CAPTCHA と拒否・ページの文章はデータ・規約で禁じるサイトの扱い）と `references/signals.md`（ドメインの登録日・支払先の名義・外部の判定サービス・確かめられなかったときの記録）を書く
- [ ] 3.3 `assets/report-template.md` を書く（`spec/report.md` の必須の 8 項目と、書いてはいけないもの）
- [ ] 3.4 `yasubuy_check.py all` が、スキルを含めて誤り 0 件で通る

## 4. 文書

- [ ] 4.1 `README.md` に入れ方（複製・シンボリックリンク・最初の設定）と、最初のリリースまでは試用であることを書き、状態の行を直す。`CONTRIBUTING.md` に、スキルの PR で確かめること（取得用のコード・自動の送信・個人の情報を入れない、全行をメンテナーが読む）を足す。`CHANGELOG.md` に足す

## 5. 確かめる

- [ ] 5.1 `skills/yasubuy/SKILL.md` の手順だけに従って品物を 1 つ調べる（手元のスキルは読まない）。記録が `schema` を誤り 0 件で通り、報告に必須の 8 項目があることを確かめる。あいまいな所が見つかったらスキルを直す
- [ ] 5.2 pytest と CI が通る。PR を出してマージを頼む
- [ ] 5.3 `oss-vet check-proposal . add-sample-skill --stage archive` が通る
