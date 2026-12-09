# 信号の確かめ方

段の条件と信号の一覧は `rules/tiers.yaml` が正。ここには、よく使う信号の確かめ方だけを書く。確かめた値は候補の行の `trust.signals` に、確かめられなかった信号の id は `trust.unverified` に書く。

## 出品（listing）

| 信号の id | 確かめ方 |
|---|---|
| `escrow` | パックのサイトの `escrow`。場の取引の仕組みで、代金が出品者に直接渡らないか |
| `seller_review_count` | 出品者のページの評価の件数（表示名と件数だけを書く）。メルカリ Shops は、ショップ全体の評価の件数を使い、商品ごとの評価の欄は使わない。ヤフオクは評価のページの件数（良い・どちらでもない・悪いの合計）を使い、総合評価（点）は使わない。割合の分母と同じ数を書く |
| `seller_good_review_rate` | 出品者のページの評価の内訳で、良い評価の件数を評価の総数で割った値（0〜1。小数 2 桁）。「普通」は分母に入れる。メルカリ Shops は、ショップ全体の評価の「良かった」の割合。メルカリ（Shops でない）は評価一覧に直近 100 件の内訳しか出ないので、その割合を使い、報告の「確かめていないこと」に「割合は直近 100 件のもの」と書く。ヤフオクは、評価のページに並ぶ総合評価・人数・件数のうち件数を分母にする。Yahoo!フリマは、評価のページ（`/user/{ユーザーID}/rating`）の「すべて」の件数を分母、「良い」を分子にする。評価が 0 件なら記録せず `unverified` に入れる。確かめなければ L1 にならない。報告には件数と割合の両方を書く |
| `handoff_in_person` | 出品の受け渡しの条件（手渡しで、受け取るときに払えるか） |
| `off_platform_request` | 説明文とページの情報に、場の外での支払いや連絡への誘導があるか。見当たらなければ `false`。出品者に連絡して確かめることはしない |

## 店（store）

| 信号の id | 確かめ方 |
|---|---|
| `domain_age_years` | ドメインの登録日から数えた年数。`.jp` は `whois -h whois.jprs.jp "<ドメイン>/e"` の `[Created on]`（`.co.jp` などの属性型は `[Registered Date]`）、それ以外は `whois <ドメイン>` の `Creation Date` |
| `domain_owner_verified` | 属性型の JP ドメイン（`co.jp`・`or.jp` など）は `whois -h whois.jprs.jp "<ドメイン>/e"` の `[Organization]` があれば `registry_verified`。それ以外は `echo \| openssl s_client -connect <ホスト>:443 -servername <ホスト> 2>/dev/null \| openssl x509 -noout -subject` に `O=`（組織名）があれば `certificate_verified`。どちらもなければ `none`。特定商取引法の表記の会社名では確かめたことにしない |
| `external_verdict` | SAGICHECK に**ホスト名だけ**を入れた結果（`https://sagicheck.jp/check/<ホスト名>`）。パスや検索語を付けると「サイトのデータが見つかりませんでした」になる。「正規のものであるように思われます」は `no_warning`、危険や詐欺の疑いを示す結果は `dangerous`。「サイトのデータが見つかりませんでした」やそのほかの結果は値を入れず `unverified` に入れる |
| `mall_buyer_protection` | モールの出店なら、モールの購入保護の規約と、注文画面の表示 |
| `payee_type` | 購入手続きの中で、決済の画面に出る支払先の名義。**購入を確定しない。** ログインや個人の情報の入力が要るところまでは進まず、その場合は `unverified` に入れる |
| `payment_methods` | 購入手続きの中で、実際に選べる支払方法。案内のページの記載だけでは確かめたことにしない |

モールの運営以外の事業者の出店（例: 楽天市場の出店）では、`domain_age_years`・`domain_owner_verified`・`external_verdict` を記録しない。モールのドメインの値になり、出店者の信頼を表さないため。段は `mall_buyer_protection` などで決める。モールの運営自身の販売（例: Amazon が販売する商品）では使ってよい。

`payee_type` と `payment_methods` は決済の画面まで進まないと見えず、ログインが要ることがほとんどなので、通常は確かめられない（`unverified` に入れる）。そのため、自前のサイトの店が L1・L2 になるのは、多くの場合 `domain_owner_verified` による。

## 確かめられなかったとき

- その信号を使う条件は「当たらない」として扱う（`spec/tiers.md`）。段を上げる方向に推測しない。
- 除外（L4）の信号を確かめていない候補は、L3 にとどまる。
- 何が理由で確かめられなかったか（ログインが要る・ページがない など）は、候補の行の `match.reason` ではなく、報告の「確かめていないこと」に書く。
