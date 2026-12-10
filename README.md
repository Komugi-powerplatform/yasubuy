# yasubuy

> **English summary:** yasubuy is a protocol, a set of trust rules, Japanese site packs, an evaluation set, and a reference Claude Code skill for asking an AI agent "where can I buy this cheapest?" in a transparent way. Every answer states the scope it searched, separates the cheapest option by trust tier, and records why each candidate was excluded. Japanese is the authoritative language of this project.

AI エージェントに「これを一番安く買える所を調べて」と頼んだとき、**どこを探し、どこまで怪しいサイトを見て、何をなぜ除外したか**を、外から確かめられるようにするためのプロジェクトです。調べ方の約束事（仕様）、信頼の判定規則、日本のサイトのパック、評価用データ、Claude Code 用の見本のスキルで構成します。

> **状態:** 初期の段階です。仕様・規則・日本のサイトのパック・検査の道具と、試用の段階の見本のスキル（`skills/yasubuy/`）があります。評価用データは最初の版（`eval/v1/`、110 項目）の項目があり、正解を付けている途中です。版の番号を付けた最初のリリースもまだです。パックの規約の引用は、多くがまだ人の目で原文と突き合わせていません（[`good first issue`](https://github.com/Komugi-powerplatform/yasubuy/labels/good%20first%20issue) で協力を募っています）。

## 解こうとしている問題

最安の調査を AI に任せると、次の 3 つが見えなくなります。

1. **どこまで探したか。** 店は無数にあるので、「全部見た」とは言えません。どこで止めたのかが毎回違います。
2. **安さと危険の兼ね合い。** 安い出品ほど怪しいことが多いのに、「最安」という 1 つの順位に混ぜられます。
3. **何を除外したか。** 除外した候補と、その理由が残りません。

## このプロジェクトの答え方

- 「最安」を断言しません。「**宣言した範囲の中で、この時点の最安**」を答えます。
- 安さと危険を 1 つの順位に混ぜません。信頼の段は L1〜L4 の 4 つで、**L1〜L3 の段ごとの最安**と差額を並べ、どの段まで取るかは利用者が決めます。L4 は除外し、件数と理由だけを書きます。
- LLM には**ページから事実を抜き出す作業だけ**をさせ、信頼の判定は書かれた規則で行います。
- 判定には、ドメインの登録日や支払先の名義のような**偽装しにくい信号**を使います。
- 見たサイト、除外した候補とその理由、使った方針の版（`policy_version`）を、**すべて記録**します。

この考え方を変えない原則として、[`docs/principles.md`](docs/principles.md) に根拠つきで書いています。用語は [`docs/glossary.md`](docs/glossary.md) で定義しています。

## このプロジェクトがしないこと

- **購入しません。** エージェントは候補と根拠を示すところまでで、購入・入札・出品者への連絡は利用者が行います。
- **スクレイパーではありません。** ページを自動で取得・抽出するコードは配りません。配るのは、検索 URL の型と、抜き出す項目の定義だけです。
- **店の一覧（ブラックリスト）を持ちません。** 特定の店や出品者を詐欺・危険と名指しすることはしません。個別の店の判定は、SAGICHECK などの外部のサービスに任せます。
- **アフィリエイトのリンクを入れません。**
- **投資や転売の助言はしません。**

## 免責

このプロジェクトは無保証で提供します。信頼の段は危険を下げるための目安であり、安全を保証するものではありません。外部の判定サービスも完全ではありません。購入するかどうかの判断と、その結果の責任は利用者にあります。

パックには、利用規約で AI などによる自動での閲覧を禁じているサイトも含まれます。各サイトの規約の扱いはパックに書いてあり、そのサイトを使ったときは報告で知らせます。どのサイトを使うかは、規約を読んだうえで利用者が判断してください。

## 構成

```
spec/      調べ方の約束事（方針ファイルの書式・証拠の記録の書式・段の定義・止め方）
rules/     信頼の判定規則（YAML）と、そのテストの例
packs/jp/  日本のサイトの検索 URL の型・ジャンルごとの必須の構成
eval/      評価用データ（抜き出した項目・取得日時と正解）と採点の手順
skills/    Claude Code 用の見本のスキル
docs/      原則・用語集・決定の記録・公開前のチェックリスト
```

いまあるのは `docs/`・`spec/`・`rules/`・`packs/jp/`・`skills/`・`eval/` と統制の文書です。手元の調査記録（`runs/`）は git で追跡しません。

## 見本のスキルを使う

見本のスキル [`skills/yasubuy/`](skills/yasubuy/SKILL.md) は、Claude Code で使えます（書式は [Agent Skills](https://agentskills.io/specification) に従います）。スキルは、このリポジトリの仕様・規則・パック・道具を読むので、リポジトリごと手元に置きます。

```sh
git clone https://github.com/Komugi-powerplatform/yasubuy.git ~/yasubuy
cd ~/yasubuy
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
mkdir -p ~/.claude/skills
ln -s ~/yasubuy/skills/yasubuy ~/.claude/skills/yasubuy
```

そのあと Claude Code で「〇〇を中古で一番安く探して」のように頼みます。初めての調査の前に、受け取りの地域など 3 つだけ質問されます。答えはリポジトリの外（`~/.config/yasubuy/policy.local.yaml`）に保存されます。調査の記録は `~/yasubuy/runs/` に残ります。

- **まだ試用の段階です。** 版の番号を付けたリリースができるまでは `main` を使うことになりますが、`main` は予告なく変わります。リリースができたら、タグを指定して使ってください（[GOVERNANCE](GOVERNANCE.md#スキル本体について)）。
- スキルは購入・入札・出品者への連絡をしません。質問の文案までを示します。
- スキルの文章は AI への指示です。取り込む前に、中身を読んでください。

## 進め方

| 段階 | 内容 |
|---|---|
| P0 | 方針ファイル・証拠の記録・段ごとの最安（作者の手元のスキルで使い込み中） |
| P1 | 抜き出しを決まった形の JSON にし、信頼と商品の一致の判定をコードにする |
| P2 | サイトごとの成績を貯め、見る順番と止める時点を決める（Weitzman の留保価格） |
| P3 | 捕獲・再捕獲法で、見落としの量を推定する |

## 参加するには

手伝ってほしい作業は、ラベル [`good first issue`](https://github.com/Komugi-powerplatform/yasubuy/labels/good%20first%20issue) と [`help wanted`](https://github.com/Komugi-powerplatform/yasubuy/labels/help%20wanted) の issue にまとめています。参加の手順と決め方は次のとおりです。

- 決め方と、変更の種類ごとに必要なもの: [`GOVERNANCE.md`](GOVERNANCE.md)
- 参加の手順と禁止事項: [`CONTRIBUTING.md`](CONTRIBUTING.md)
- 欠陥の報告: [`SECURITY.md`](SECURITY.md)

## ライセンス

- コード（スクリプト・テストのコード・`skills/`）: MIT License（[`LICENSE`](LICENSE)）
- データと文書（`spec/` `rules/` `packs/` `eval/` `docs/` と、README などの文書）: Creative Commons Attribution 4.0 International（[`LICENSE-DATA`](LICENSE-DATA)）

サイト名は、そのサイトを指し示すためだけに使っています。各社の商標は各社に帰属します。ロゴは使いません。

## 参考にした研究

- Weitzman (1979) Optimal Search for the Best Alternative. *Econometrica*.
- Lawrence & Giles (1998) Searching the World Wide Web. *Science*.
- Bitaab et al. (2023) Beyond Phish: Toward Detecting Fraudulent e-Commerce Websites at Scale. IEEE S&P.
- Bitaab et al. (2025) SCAMMAGNIFIER: Piercing the Veil of Fraudulent Shopping Website Campaigns. NDSS.
- Wu et al. (2026) ScamWorld: An Interactive Environment for Evaluating Web Agents Against Online Fraud. arXiv:2611.04879.
- Bansal et al. (2025) Magentic Marketplace. arXiv:2510.25779.
- Evtimov et al. (2025) WASP: Benchmarking Web Agent Security Against Prompt Injection Attacks. arXiv:2504.18575.
- Debenedetti et al. (2025) Defeating Prompt Injections by Design (CaMeL). arXiv:2503.18813.
- Beurer-Kellner et al. (2025) Design Patterns for Securing LLM Agents against Prompt Injections. arXiv:2506.08837.
- Peeters & Bizer (2025) Entity Matching using Large Language Models. EDBT. arXiv:2310.11244.
- Hannak et al. (2014) Measuring Price Discrimination and Steering on E-commerce Web Sites. IMC.
