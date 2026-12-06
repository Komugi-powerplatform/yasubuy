# Proposal

## Why

サイトの利用規約は、プロバイダーの都合で変わる。特に AI エージェントについての条項は、いま最も動いている部分である（eBay の「LLM-driven bots」の禁止、Amazon のエージェントの条項）。いまの仕組みは「確認日から 90 日で警告」だけで、誰かが検査を走らせないと気づかず、期限の中で規約が書き換わっても何も起きない。パックの引用 21 件のうち 19 件は、原文と突き合わせてもいない。

利用者は、LLM を使わずに GitHub Actions で規約の変化を追う仕組みを取り入れると決めた（D-0013）。手元で試したところ、20 サイト中 13 サイトは普通の取得で本文が取れ、うち 9 サイトは引用が原文にそのままあった。

## What Changes

- 規約の見張りの道具 `tools/yasubuy_tos_watch.py` を追加する。パックの各サイトについて次を行う。LLM は使わない。
  - `robots.txt` が許すときだけ、規約のページを 1 回取得する
  - HTML を取り除いて本文にし、正規化してハッシュを取る
  - パックの `tos.clause` の中の引用（「」や "" で囲んだ部分）が、本文にあるかを照らす
  - 結果をサイトごとに次のどれかに分ける: 変化なし・本文が変わった・引用が見つからない・取得を拒まれた・本文がほぼ空（JavaScript で表示）・robots.txt が禁じる
- [Open Terms Archive](https://opentermsarchive.org/) が同じ URL の規約を追っているサイトは、こちらからは取得しない。かわりに、Open Terms Archive の版の記録が前回の見張りより後に更新されたかを、GitHub の API で調べる（いまは eBay が当たる）。どのサイトを外部の記録で追うかは、パックの `tos.ota`（まとまり・サービス・文書の名前）で指定する。
- GitHub Actions のワークフロー `.github/workflows/tos-watch.yml` を追加する。毎週 1 回と手動で走らせ、結果を 1 つの issue（ラベル `tos-watch`）にまとめる。issue は、あれば更新し、なければ開く。issue には、サイト・状態・規約の URL・見つからない引用の数だけを書き、規約の本文は写さない。
- 前回のハッシュは、リポジトリに入れずに Actions のキャッシュに置く。規約の本文の写しも、リポジトリに入れない。
- 期限: パックの `tos.automated_access` が `prohibited` のサイトは、確認日から 30 日で警告する（そのほかは 90 日のまま）。
- 原則 8 に例外を書き足す。規約のページだけを、`robots.txt` を守り、週 1 回まで、名乗って取得すること。拒まれたら取りに行かず、本文は保存も公開もしない。
- 取得の名乗り（User-Agent）は、リポジトリの変数 `TOS_WATCH_USER_AGENT` で決める。設定がなければ `tos-watch/0.1` を使う。公開するまでは、リポジトリの名前や URL を名乗りに入れない。

## Capabilities

### New Capabilities

- `tos-watch`: パックの各サイトの規約の変化と、引用の照合を、LLM を使わずに定期的に調べて知らせること。取得の作法（robots.txt・頻度・名乗り）と、取得しない場合の扱いを含む。

### Modified Capabilities

- `content-checks`: `packs` の確認日の期限を、`automated_access` が `prohibited` のサイトでは 30 日にする。

## 既存実装の調査

調べた時間: 約 25 分（oss-vet・gh api で Open Terms Archive の宣言と版の記録・手元での取得の試し）

| 機能 | 判断 | 理由・借りるもの |
|---|---|---|
| 規約の変化の記録（一部のサイト） | 採用（サービス） | Open Terms Archive の Contrib のまとまりは、eBay の規約を同じ URL で追っていて、版の記録は今日も更新されている。版の記録のリポジトリのコミット（日時だけ）を GitHub の API で読む。本文は写さない。Amazon.com・Facebook（フランス語版）・Rakuten（フランス）も追っているが、パックの URL と違うので、今は使わない |
| 規約の変化を追う仕組み全体 | 応用 | Open Terms Archive のエンジンの「宣言（URL）→ 取得 → 正規化 → 差分 → 記録」という流れと、ページごとのノイズを除く考え方を借りる。エンジン自体は EUPL-1.2 で、oss-vet が fail（ライセンスが非標準・adoption）。日本のサイトはほぼ追われていない。コードは写さない |
| ページの取得 | 自作 | Python の標準の `urllib.request` で 1 ページを取るだけで、20 行ほど。新しい依存を入れない |
| robots.txt の判定 | 採用（既存） | Python の標準の `urllib.robotparser` |
| HTML から本文を取り出す | 自作 | `script`・`style` とタグを取り除いて空白を詰める。手元の試しで、13 サイトの本文と 9 サイトの引用の照合に足りた。trafilatura・beautifulsoup4 は精度が上がるが、要るのは「引用が本文にあるか」だけで、ここまでは要らない |
| issue の作成・更新 | 採用（既存） | GitHub のランナーに入っている `gh` CLI を使う。新しいアクションを足さない |
| 前回のハッシュの保存 | 採用（設定） github:actions/cache | 規約の本文の写しをリポジトリに入れないため、ハッシュだけを Actions のキャッシュに置く |

| 候補 | 総合 | 見送った理由 / 採用の条件 |
|---|---|---|
| npm:@opentermsarchive/engine | fail | 見送り。EUPL-1.2 で oss-vet のライセンスが fail、adoption もしきい値に届かない（スター 139）。Node とサーバーでの運用が前提。流れの考え方と、版の記録（サービス）だけを使う |
| github:dgtlmoon/changedetection.io | warn | 見送り。ページの変化を見張る仕組みとして広く使われている（Apache-2.0、スター約 3.6 万）が、常に動かしておくサーバーが前提。ページの差分は出せるが、要の「パックの引用が原文に残っているか」の照合は持たない |
| pypi:urlwatch | fail | 見送り。サーバーが要らない CLI で、GitHub Actions からも回せる。ただし oss-vet はライセンスの表記が非標準（fail）、最終リリースが 2024-12（warn）、推移的な依存が 20 件。urlwatch も差分を出すだけで、引用の照合は自分で書くことになる。自作の部分（取得・正規化・照合）は合わせて 100 行ほどで、依存を 20 件増やすほどではない。「設定ファイルに URL と絞り込みを書き、前回との差分を出す」という作りは参考にする |
| pypi:trafilatura | warn | 見送り。本文の抽出の精度は高いが、要るのは引用の照合だけで、依存が増える |
| pypi:beautifulsoup4 | warn | 見送り。同じ理由。正規表現でタグを除く方法で、試しの範囲は足りた |
| github:actions/cache | warn | 採用（設定）。GitHub 公式のアクションで、fail の観点はない。版をコミットの SHA で固定する |

## 作らないもの

- 判定の変更（明示して禁止・グレーへの分け直し）と、規約の扱いによる既定の変更。別の変更で行う。
- 変化の意味の判定。LLM は使わず、issue を見たメンテナーが判定とパックを直す。パックを機械で書き換えることもしない。
- 取得を拒まれたサイトの回避。拒否やボット対策を回り込まない。そうしたサイトは issue に「人の確認」と書く。
- ヘッドレスブラウザでの取得。JavaScript で表示するサイトは「本文がほぼ空」として、人の確認に回す。
- 調査のときにスキルが規約を確かめる手順。別の変更で行う。

## Impact

- 新しいファイル: `tools/yasubuy/tos_watch.py`、`tools/yasubuy_tos_watch.py`、`.github/workflows/tos-watch.yml`、`tests/test_tos_watch.py`、`tests/fixtures/tos/`（架空の規約の HTML）
- 変わるファイル: `packs/schema/sites.schema.json`・`packs/jp/sites.yaml`（eBay に、Open Terms Archive の記録を指す `tos.ota` を足す）、`tools/yasubuy/checks.py`（30 日の期限）、`docs/principles.md`（原則 8 の例外）、`GOVERNANCE.md`（パックの節に、見張りの issue の扱い）、`docs/publish-checklist.md`（公開時に名乗りを設定する項目）
- 依存: Python の依存は増えない。ワークフローに `actions/cache` を足す
- 外部への通信: 週 1 回、パックの規約の URL（最大 20 ページほど）と各サイトの `robots.txt`、GitHub の API
- 権限: ワークフローは `contents: read` と `issues: write` だけ
