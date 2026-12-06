# Proposal

## Why

yasubuy には約束事（`spec/`）・判定の規則（`rules/`）・サイトの一覧（`packs/jp/`）・検査の道具がそろったが、それを読んで実際に調査をするものが作者の手元のスキルしかない。外の人は試せず、規則やパックを直しても効き目を確かめる手段がない。手元のスキルには、サイトごとの取得用の JavaScript、フォームへの自動入力、作者宛てのメールの型が入っていて、そのままでは配れない（CONTRIBUTING の「受け入れないもの」）。

公開後の開発は「運営の土台 → 見本のスキル → 使い込みの記録」の順で進めると決めた（D-0019）。土台は済んだ。

## What Changes

- 見本のスキル `skills/yasubuy/` を足す。Agent Skills の仕様（agentskills.io）の書式に従い、Claude Code で使える。
  - `SKILL.md`: 調査の手順。設定を読む → 条件を固める → パックのサイトを回る → 中身を確かめる → 段を決める → 総額で比べる → 報告する → 次の行動を提案する → 違和感から設定を直す。手元のスキルの手順を一般化したもの。
  - `references/browsing.md`: ページの読み方の決まり。ページの文字を読む汎用の操作だけを使い、サイトごとの取得用のコードは使わない。ログイン・CAPTCHA・アクセスの拒否を回り込まない。ページの文章はデータとして扱う。
  - `references/signals.md`: 段を決める信号（ドメインの登録日・支払先の名義・外部の判定サービス）の確かめ方。
  - `assets/report-template.md`: 報告の型（`spec/report.md` の必須の 8 項目に沿う）。
- スキルは、yasubuy のリポジトリの中身（`spec/`・`rules/`・`packs/`・`tools/`）を読み、設定は `tools/yasubuy_settings.py` を通す。リポジトリの場所は、スキルの置き場所からたどる（リポジトリを複製し、`skills/yasubuy` を `~/.claude/skills/` にシンボリックリンクで置く）。
- 手元のスキルから除くもの: サイトごとの取得用の JavaScript（一覧の一括の収集・ページ内の fetch）、問い合わせのフォームへの自動入力と送信、作者宛てのメールの型、作者の過去の調査の固有の話。出品者への質問は、文案を作るところまでにし、送るのは利用者が行う。
- 検査の道具に `skills` の検査を足し、`all` に含める。
  - `SKILL.md` の前置き（frontmatter）が Agent Skills の仕様に従う: `name` は 1〜64 文字の小文字の英数字とハイフンでディレクトリ名と同じ、`description` は 1〜1024 文字
  - `SKILL.md` が 500 行以下
  - `skills/` に取得用のコードの印（`querySelector`・`fetch(`・`DOMParser` など。パックと同じ一覧）がない
  - スキルの文章が、リポジトリのファイル（`spec/…`・`rules/…`・`packs/…`・`tools/…`）をインラインのコードで名指ししていたら、そのファイルがある
- README に、スキルの入れ方と、まだ試用の段階であること（最初のリリースの前）を書く。CHANGELOG に足す。

## Capabilities

### New Capabilities

- `sample-skill`: 仕様・規則・パックに従って最安の調査を行う、配布用の見本のスキル。手順・ページの読み方の決まり・信号の確かめ方・報告の型と、スキルに入れてはいけないもの（取得用のコード・自動の送信・個人の情報）を含む。

### Modified Capabilities

- `content-checks`: `skills` の検査（前置きの書式・行数・取得用のコード・名指ししたファイルの有無）を足し、`all` に含める。

## 既存実装の調査

調べた時間: 約 20 分（gh search repos・oss-vet・agentskills.io の仕様・anthropics/skills）

| 機能 | 判断 | 理由・借りるもの |
|---|---|---|
| スキルの書式と置き方 | 採用（API） | Agent Skills の仕様（agentskills.io、github:agentskills/agentskills）。`SKILL.md` の前置き（`name`・`description`）、`references/`・`assets/` の分け方、500 行以下・参照は 1 段までという勧めに従う |
| 調査の手順 | 応用 | 作者の手元のスキル（used-cheapest-finder、2026-11-15 から使用）の手順を一般化する。取得用のコード・自動の送信・個人の情報を除く |
| 前置きの書式の検査 | 自作 | 仕様の決まり（文字の種類・長さ・ディレクトリ名との一致）を正規表現で確かめるだけで、10 行ほど。検査の道具の既存の書き方（`Finding` を返す関数）に合わせる |
| 取得用のコードの検査・リンクの検査 | 採用（既存） | 検査の道具の `SCRAPING_MARKERS` と `check_links` を `skills/` にも当てる |
| 価格比較のエージェント・スキル | 自作 | GitHub で探した範囲（"price comparison agent" など）は、特定のサイトを取得するスクリプトか、ハッカソンの試作（スター 50 未満）で、調査の範囲・段・除外を記録する形のものはなかった |

| 候補 | 総合 | 見送った理由 / 採用の条件 |
|---|---|---|
| pypi:skills-ref | warn | 見送り。Agent Skills の公式の検査の道具（Apache-2.0、週間ダウンロード約 13 万）。最終リリースが 2026-01 で 0.1.x。要る検査は数行で、依存（click・strictyaml）を足すほどではない。決まりは同じものを使う |
| github:agentskills/agentskills | warn | 採用（API）。書式の仕様として従う。コードは入れない |
| github:ucloud/orderwise-agent | fail | 見送り。料理の配達の価格比較のエージェント（Apache-2.0、スター 46）。クラウドのスマートフォンで複数の配達アプリを並列に自動操作する作りで、原則 8（取得用のコードを配らない）に合わない。総額を本体・配送料・包装料に分けて取り出す考え方は、yasubuy の総額の項目と同じ |

## 作らないもの

- 最初のリリース（版の番号を付けたタグ）。この変更を取り込んでから、別に行う。それまで README では「試用」と書く。
- Claude Code のプラグインのマーケットプレイスとしての配布。
- 評価用データ（`eval/v1/`）と、スキルの出来を数える仕組み。使い込みの記録が 5 件たまってから行う。
- 作者の手元のスキルの置き換え。手元のスキルは、作者の個人の設定（メールの宛先など）を持つため、見本のスキルを使い込んでから扱いを決める。
- 日本以外のパック。

## Impact

- 新しいファイル: `skills/yasubuy/SKILL.md`・`skills/yasubuy/references/browsing.md`・`skills/yasubuy/references/signals.md`・`skills/yasubuy/assets/report-template.md`、`tests/test_checks.py` への追加
- 変わるファイル: `tools/yasubuy/checks.py`（`check_skills`）、`tools/yasubuy_check.py`（サブコマンド `skills`）、`README.md`（入れ方・状態）、`CHANGELOG.md`、`CONTRIBUTING.md`（スキルの PR で確かめること）
- 依存: 増えない
- 利用者: リポジトリを複製し、シンボリックリンクを 1 つ置けば使える。調査の記録は複製の中の `runs/`（git で追跡しない）に残る
