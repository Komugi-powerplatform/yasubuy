# shopping-research-protocol

AI エージェントに「一番安く買える所を調べて」と頼んだとき、**どう探し、どこまで怪しいサイトを見て、何を除外したか**を外から見えるようにするための、調べ方の約束事（仕様）・判定規則・評価用データ・見本のスキル。

> 状態: 準備中（非公開）。まず作者が実際の買い物で使い込み、評価用データを貯めてから公開する。

## 考え方

- **最安は証明できない**ので、「宣言した範囲の中で、この時点の最安」を答える。範囲は方針ファイルで宣言する。
- **安さと危険を 1 つの順位に混ぜない**。信頼の段（L1〜L4）ごとの最安と差額を並べ、どこまで取るかは本人が決める。
- **LLM には事実の抜き出しだけをさせ、判定は規則（コード）で行う**。ページの文章はデータとして扱う。
- **店（B2C）と出品（C2C）で信頼の物差しを分ける**。偽装しにくい信号（ドメインの年齢・支払先の名義・エスクロー・外部の判定）を重視する。
- **すべての判定を証拠として記録する**（URL・取得日時・抜き出した値・当てた規則・除外理由・方針の版）。

## 予定している構成

```
spec/     調べ方の約束事（方針の書式・証拠の記録の書式・段の定義・止め方）
rules/    信頼の判定規則（YAML、スキーマ検査あり）
packs/jp/ 日本のサイトの検索の型・ジャンルごとの必須構成
eval/     固定したページの写しと正解のセット ＋ 採点スクリプト
skills/   Claude Code 用の見本のスキル
```

## 進め方

1. P0: 方針ファイル・証拠の記録・段ごとの最安（作者の手元で使い込む）
2. P1: 抜き出しを JSON に固定し、信頼と商品一致の判定をコード化
3. P2: サイトごとの成績を貯め、見る順番と止め方を決める（Weitzman の留保価格）
4. P3: 捕獲・再捕獲法による見落としの推定

## 参考にした研究

- Weitzman (1979) Optimal Search for the Best Alternative
- Lawrence & Giles (1998) Searching the World Wide Web
- Bitaab et al. (IEEE S&P 2023) Beyond Phish
- Bitaab et al. (NDSS 2025) SCAMMAGNIFIER
- Wu et al. (2026) ScamWorld, arXiv:2611.04879
- Bansal et al. (2025) Magentic Marketplace, arXiv:2510.25779
- Evtimov et al. (NeurIPS 2025) WASP, arXiv:2504.18575
- Debenedetti et al. (2025) CaMeL, arXiv:2503.18813
- Beurer-Kellner et al. (2025) Design Patterns for Securing LLM Agents, arXiv:2506.08837
- Peeters & Bizer (EDBT 2025) Entity Matching using LLMs, arXiv:2310.11244
- Hannak et al. (IMC 2014) Measuring Price Discrimination and Steering

## ライセンス

- コード（スクリプト・`skills/`）: MIT License（[`LICENSE`](LICENSE)）
- データと文書（`spec/` `rules/` `packs/` `eval/` と README などの文書）: Creative Commons Attribution 4.0 International（[`LICENSE-DATA`](LICENSE-DATA)）
