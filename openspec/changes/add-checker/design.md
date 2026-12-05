# Design

## Context

- 中身は `spec/schema/*.json`（JSON Schema draft 2020-12）、`rules/tiers.yaml`・`rules/cases.yaml`、`packs/jp/sites.yaml`・`genres.yaml`、Markdown の文書。
- これまでの検査は、会話の中で使い捨ての Python で行っていた。照合の考え方（`all`・`any`・`eq`・`in`・`gte`、確かめられなかった信号は当たらない）は、そのとき確かめたものをそのまま使う。
- 実行環境は macOS の手元と、GitHub Actions の ubuntu。Python 3.12 以上を前提にする。

## Goals / Non-Goals

**Goals:**
- 統制の文書に書いた決まりのうち、機械で確かめられるものを、誰が実行しても同じ結果になる検査にする。
- 段の判定を、見本のスキルや評価用データの採点からも使える形で独立させる。

**Non-Goals:**
- 規則の中身を変えること。
- ウェブを開いて規約や検索 URL を確かめ直すこと（ネットワークは使わない）。
- パッケージとして配ること（PyPI への公開）。

## Decisions

- **置き場所と呼び方:** `tools/yasubuy/`（`tiers.py`・`checks.py`）に処理を置き、`tools/yasubuy_check.py` を入口にする。`python3 tools/yasubuy_check.py all` のように、インストールせずに動く形にする。理由: 協力者が環境を作る手間を最小にするため。
- **判定の関数:** `evaluate_tier(rules: dict, target: str, signals: dict) -> TierResult`。`TierResult` は `tier` と、L4 のときの `l4_rule`（`id`・`label`）を持つ。規則の誤り（未定義の信号・しきい値・比べ方）は `RuleError` を投げる。理由: 判定と検査を分け、スキルから判定だけを使えるようにするため。
- **結果の形:** 検査は `Finding(level, file, where, message)` の一覧を返し、入口で表示と終了コードを決める。`level` は `error` か `warning`。理由: 誤りと警告を分けて数え、テストで中身を比べやすくするため。
- **日付:** 90 日の判定は、検査の関数に「今日」を引数で渡す（既定は実行した日）。理由: テストで日付を固定するため。
- **Markdown の中の例:** `spec/policy.md` の YAML の例と、`spec/evidence.md` の JSON の例を取り出して、スキーマで検査する。理由: 文書の例が仕様とずれるのを防ぐため。
- **パックの形の検査:** `packs/schema/sites.schema.json` を置き、各サイトの必須の項目（`id`・`group`・`target`・`tos.checked_at`・`tos.automated_access`・`tos.clause`）と値の種類を JSON Schema で検査する。ファイルをまたぐ照合（`id` の重複・ジャンルからの参照）と日付の計算は自作の検査で行う。理由: 形の検査を採用済みの jsonschema に任せ、自作の範囲を狭めるため。
- **リンク切れの検査:** Markdown の `](相対パス)` を取り出し、ファイルが実在するかだけを見る。コードブロックの中は対象外にする。外部の URL・アンカー・参照形式のリンクは調べない。理由: 協力者に Python 以外の環境を求めないため。
- **取得用のコードの検出:** `packs/` のファイルを行ごとに見て、`querySelector`・`fetch(`・`DOMParser`・`innerText`・`document.` を含む行を誤りにする。理由: 原則 8 を機械で守るため。誤検出はまれで、パックに JavaScript を書く理由はない。
- **依存:** `requirements.txt` に `PyYAML==6.0.4` と `jsonschema==4.26.0`、`requirements-dev.txt` に `pytest==9.2.0` を固定する（いずれも oss-vet で評価した版）。pip の `--uploaded-prior-to`（クールダウン）は CI では使わず、固定した版で代える。
- **CI:** `.github/workflows/check.yml`。`actions/checkout`・`actions/setup-python` をコミットの SHA で固定（タグはコメントに残す）、Python 3.12、依存を入れて `python3 tools/yasubuy_check.py all` と `pytest -q` を実行する。権限は `contents: read` だけにする。

## Risks / Trade-offs

- [スキーマのライブラリの版の違いで結果が変わる] → 版を固定し、CI と手元で同じ版を使う。
- [90 日の警告が、ある日突然 CI の出力に増える] → 警告は終了コードを 0 のままにし、CI を止めない。
- [取得用コードの検出の誤検出] → 対象を `packs/` に限る。誤検出が出たら、語の一覧を見直す。
- [actions/setup-python の scorecard が 6.6（warn）] → GitHub 公式で代わりがない。コミットの SHA で固定し、権限を読み取りだけにする。
