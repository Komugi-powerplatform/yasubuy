# Design

## Context

使い込みの記録（`runs/`、公開しない）から、公開できる評価用データ（`eval/v1/`）を作り、規則の良し悪しを段ごとの正答の割合で測れるようにする。正解はメンテナーが付ける（GOVERNANCE）。

## Goals / Non-Goals

- Goals: 抜き出し・正解の書き込み・採点・凍結の道具と検査。`eval/v1/items.jsonl` を作る。
- Non-Goals: 正解を付けること。必須の構成の判定の採点。スキルの採点。

## Decisions

- D-0069: 項目・正解・採点・凍結の方針
- D-0071: 項目から出品や店の URL を外す（D-0069 を置き換え。原則 7）
- D-0070: 先行調査（jsonschema・evaluate_tier・privacy を採用、採点は自作、scikit-learn は見送り）

### ファイルの形

```
eval/
  README.md                書式・正解の付け方・採点の手順
  schema/item.schema.json  項目の書式（additionalProperties: false）
  schema/label.schema.json 正解の書式
  v1/items.jsonl           抜き出した項目
  v1/labels.jsonl          正解（メンテナーの発言の原文つき）
  v1/FROZEN                凍結の印（凍結したときだけ）
```

項目の書式は `additionalProperties: false` にし、入れてはいけない項目（題名など）を書式の段階で拒む。

### id の付け方

調査のディレクトリ名から日時の部分を除いたもの（例: `20261208-2355-switch-oled` → `switch-oled`）を `case` とし、`<case>#<その記録の中の候補の順番（1 から）>` を id にする。同じ `case` が 2 回あれば（例: `ssd-1tb-v2`）、ディレクトリ名のまま区別する。

### 採点

`evaluate_tier(rules, target, signals)` を項目ごとに呼び、正解の段と比べる。出力は文章と `--json`。L4 の正解は、規則の除外の条件に当たったかで比べる（段の比べ方は同じ）。

### 凍結の検査

`git show <base>:eval/<版>/FROZEN` があれば、その版のファイルを `git show <base>:<path>` と比べる。台帳の検査と同じく、CI の check の仕事で `--base` に PR の base（push では直前のコミット）を渡す。

## Risks / Trade-offs

- 正解を 110 件付けるのは、メンテナーの手間が大きい。会話で 20 件ずつ示し、まとめて答えてもらう（例: 「全部規則どおり、ただし 3 番は L2」）。原文はそのまま `--said` に入れる。
- 記録の信号は、調査員が読み取ったもの。読み違いがあれば正解とずれる。採点はそのずれも含めて測る。
