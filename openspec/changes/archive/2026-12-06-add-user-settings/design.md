# Design

## Context

- 方針は「最初は少しだけ聞き、使いながら直す」（D-0010）。依存は増やさず、重ね合わせと履歴は自作する（D-0011、提案中）。
- いまの `spec/policy.md` は `policy.yaml` に全項目を必須で書かせ、`policy.local.yaml` には `receiver` しか置けない。手元のスキルの `policy.yaml` は spec に沿っておらず、スキーマの誤りが 5 件ある。
- 「調査の途中で方針を書き換えない」という決まり（`spec/policy.md`）は残す。違和感から直した設定は、次の調査から効く。

## Goals / Non-Goals

**Goals**
- 利用者は何も書かずに使い始められ、初回の 3 問で自分の差分ができる
- 会話での直しは必ず道具（`set`）を通り、発言の原文と前後の値が残り、戻せる
- 範囲を会話の言葉（「フリマ」「手渡し」）で指定できる
- 報告で、利用者の設定が何を変えたかが分かる

**Non-Goals**
- 商品のリスク区分（`add-risk-classes` で作る）
- 規則の中身の変更、0.1.0 の書式を読む互換の仕組み

## Decisions

### 1. ファイルの置き場所と重ね方

| 層 | ファイル | 書く人 |
|---|---|---|
| 既定 | `spec/default-policy.yaml`（リポジトリ。公開する） | メンテナー（仕様の変更として） |
| 利用者の差分 | `--local` で指定 → 環境変数 `YASUBUY_LOCAL` → `~/.config/yasubuy/policy.local.yaml` の順に探す（公開しない） | 道具だけ |

重ね方: 辞書は再帰的に重ね、配列と値は置き換える。差分にない項目は既定のまま。`receiver` と `history` は差分にだけある。

差分のファイルをリポジトリの外の既定の場所に置くのは、リポジトリを公開しても個人の設定が混ざらないようにするため。

### 2. 既定の方針の形（0.2.0）

```yaml
spec_version: "0.2.0"
policy_version: 2
pack: jp
rules: rules/tiers.yaml
scope:
  required_channels: [fleamarket, auction, local]
  genre_channels: [reuse, mall, specialty]
  optional_channels: [overseas]
  exclude_channels: []
  exclude_sites: []
  stop_rule: 必ず回る種類をすべて回り、ジャンルに合う種類を回ったら止める。途中で止めたら理由を書く。
trust:
  show_up_to: L3
tos:
  use_prohibited_sites: true   # D-0004 のとおり。使ったら報告する
composition_defaults: {}        # 品目 → 同じ商品と認める条件の一文
cost:
  fields: [本体, 送料, 手数料, 関税の概算]
  separate_fields: [ポイント還元]
evidence_dir: runs
```

`exclude_channels`・`exclude_sites` は、`required`・`genre`・`optional` のどれよりも優先する（除外が勝つ）。

### 3. 売り場の種類（パックの `channels`）

| id | 表記 | jp のサイト |
|---|---|---|
| `fleamarket` | フリマ | メルカリ・Yahoo!フリマ・ラクマ |
| `auction` | オークション | ヤフオク |
| `local` | 手渡し・地域 | ジモティー・Facebook マーケットプレイス |
| `reuse` | リユース店 | 2nd STREET・オフモール・駿河屋・ブックオフ・トレファク |
| `mall` | モール | 楽天市場・Amazon |
| `specialty` | 専門店 | ゴルフ・カメラ・PC とスマホ・楽器の各店（どのジャンルで回るかは `genres.yaml`） |
| `overseas` | 海外 | eBay |

種類はパックが `channels: {id: {label}}` で定義し、サイトは `channel: <id>` で指す。`group` は消す。

### 4. 変えてよい項目

`receiver.area`・`receiver.nearby_areas`・`scope.exclude_channels`・`scope.exclude_sites`・`trust.show_up_to`・`tos.use_prohibited_sites`・`composition_defaults.<品目>`。差分のスキーマ（`spec/schema/policy.local.schema.json`、`additionalProperties: false`）でこれ以外を拒む。`set` は書く前に、差分のスキーマと、重ねたあとの設定に対する方針のスキーマの両方で検査する。さらに、売り場の種類とサイトの id がパックにあるかを確かめる。

### 5. 履歴

```yaml
history:
  - at: "2026-12-06T16:10:00+09:00"
    said: "怪しいのは出さないで"
    changes: [{key: trust.show_up_to, from: L3, to: L2}]
  - at: "2026-12-06T16:12:00+09:00"
    said: "やっぱり元に戻して"
    undo_of: 0
    changes: [{key: trust.show_up_to, from: L2, to: L3}]
```

- 追記だけにする。`undo` は、まだ打ち消されていない変更のうち最後のもの（それ自体が `undo_of` を持たないもの）を打ち消す。
- 値が既定と同じになった項目は差分から消し、空になった辞書も消す。
- `from` には、変更の前に実際に効いていた値を書く（既定の値のこともある）。

### 6. 道具 `tools/yasubuy_settings.py`

| サブコマンド | 動き |
|---|---|
| `show [--changed] [--json]` | 実際の設定を、項目ごとに出どころ（既定／利用者）つきで出す。`--changed` は利用者が変えた項目だけを出す（報告の「今回効いた設定」に使う） |
| `set KEY=VALUE ... --said "原文"` | VALUE は YAML として読む（`L2`・`true`・`[fleamarket]`）。検査に通ったら差分を書き、履歴を足す。`--said` がなければ使い方の誤り |
| `undo --said "原文"` | 最後の変更を打ち消す |

終了コードは `yasubuy_check.py` と同じ（誤り 1・使い方の誤り 2）。重ね合わせ・検査・履歴の処理は `tools/yasubuy/settings.py` に置き、入口は表示と終了コードだけを受け持つ。

### 7. 初回の質問と、違和感の対応表

`spec/settings.md` に表として置く。スキルはこの表に従う。

**初回の質問**（差分のファイルがないときだけ。答えを 1 回の `set` で書き、`--said` には 3 つの答えの原文をつなげて入れる）

| 質問 | 項目 |
|---|---|
| 受け取りの地域と、手渡しで受け取りに行ける範囲は？ | `receiver.area`・`receiver.nearby_areas` |
| 規約で自動での閲覧を禁じるサイト（ジモティーなど）も見ますか？ | `tos.use_prohibited_sites` |
| 信頼の信号が足りない候補（L3）も表に出しますか？ | `trust.show_up_to`（出す: L3、出さない: L2） |

`add-risk-classes` では、この表に行を足す。

**違和感の対応表**（抜粋。全体は `spec/settings.md`）

| 発言の型 | 項目 | 案の向き |
|---|---|---|
| 「〇〇を見てない」「範囲が狭い」 | `scope.exclude_channels`・`exclude_sites` | 除外を外す |
| 「〇〇は見なくていい」「怖いから使いたくない」 | 同上 | 除外に足す |
| 「怪しいのは要らない」 | `trust.show_up_to` | 1 段上げる |
| 「候補が少なすぎる」 | `trust.show_up_to` | 1 段下げる（L3 まで） |
| 「規約で禁じているところは使わないで」 | `tos.use_prohibited_sites` | false にする |
| 「外付けでもいい」「ジャンクは要らない」（仮定への訂正） | `composition_defaults.<品目>` | 品目の条件を保存する |
| 「この段はおかしい」 | （個人の設定ではない） | 規則への issue の文案 |

案は 1 回に 1 つ。影響のいちばん小さい変更を先に出す。案には「項目・前と後・影響する範囲・次回から何が変わるか」を書く。

### 8. 報告と証拠の記録

- `spec/report.md` の必須項目に「8. 今回効いた設定」を足す（`show --changed` の中身と、除外で回らなかったサイト）。
- 証拠の記録の run の行に `user_overrides`（変えた項目 → 値。`receiver` は除く）を足す。

### 9. 手元のスキルの直し

- `SKILL.md` の手順 0: `yasubuy_settings.py show` で設定を読む。差分のファイルがなければ、初回の 3 問を聞いて `set` する。
- 手順 5: 報告に「今回効いた設定」を書く。
- 手順 7 を新設: 違和感の発言には、`spec/settings.md` の対応表で案を出し、了承を得てから `set` する。段への違和感には issue の文案を出す。
- `policy.yaml` は `trash/` に移す。受け取りの地域は移さず、次の調査の初回の質問で聞き直す（発言の原文のない書き込みを作らないため）。

### 10. コミットの分け方

GOVERNANCE の「1 つの PR に 1 種類」に合わせて、仕様・パック・規則（版の表記だけ）・道具とテスト・統制の文書に分けてコミットする。

## Risks / Trade-offs

- **書式の互換性を壊す**（`group`→`channel`、`scope` の項目名）: 公開前で、0.1.0 で作った利用者の設定がないため許す。過去の証拠の記録（`runs/`）は git で追跡しておらず、読み直す仕組みも作らない。
- **差分のファイルのコメントが消える**: 道具だけが書く前提にし、ファイルの先頭に「手で書き換えない」の 1 行を道具が入れる。
- **違和感の取り違え**: どの項目に当たるかは LLM が判断するため、外れることがある。そのため必ず案を見せ、了承を得てから書き、戻せるようにする。
- **既定で禁止サイトを使う**: D-0004 の扱いを既定に残す。初回の質問で、利用者が必ず選ぶ。
