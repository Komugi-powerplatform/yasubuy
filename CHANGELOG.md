# 変更の記録

版ごとの変更をここに書きます。版の付け方は [GOVERNANCE](GOVERNANCE.md#版の付け方) にあります。新しい版を上に足します。

## 未リリース

### 追加

- 仕様 0.1.0（`spec/`）: 方針ファイル、利用者の差分、証拠の記録、信頼の段、報告の書式と、それぞれの JSON Schema。
- 規則（`rules/`）: 店と出品の信頼の段（L1〜L4）の条件と信号、規則ごとの当たる例・当たらない例。
- パック（`packs/jp/`）: 日本のサイトと、ジャンルの専門店。各サイトの利用規約の URL・確認日・自動での閲覧の扱い。
- 検査の道具（`tools/yasubuy_check.py`）と CI。
- 利用者の差分を書く道具（`tools/yasubuy_settings.py`）。
- 規約の見張り（`tools/yasubuy_tos_watch.py`）と、週 1 回の GitHub Actions。
- 統制の文書、行動規範、issue のフォーム、CODEOWNERS。
- CI の検査: 決定の台帳が追記だけで変わること、PR のすべてのコミットに DCO の署名があること（`tools/yasubuy_check.py ledger`・`dco`）。
- 見本のスキル（`skills/yasubuy/`、試用）と、スキルの書式・禁止事項の検査（`tools/yasubuy_check.py skills`）。
- 地域の台帳（`packs/jp/areas.yaml`、47 都道府県・ISO 3166-2・隣接）と検査（`tools/yasubuy_check.py areas`）。受け取りの地域は名前で受けてコードで書き、`areas` で手渡しの範囲の候補とサイトごとの `{area}` の値を、`show --redact-receiver` で地域を伏せた設定を出す。離島に住むかの設定（`receiver.remote_island`）。
- 費用の出どころ（証拠の記録の `cost_basis`: 確認・推定・不明）と、総額を計算する道具（`tools/yasubuy_cost.py`）。`check schema` が総額と費用の食い違いを見つける。

### 変更

- 店の段: 強い信号 `domain_owner_verified`（属性型の JP ドメインの登録者・組織名の入った TLS 証明書）を足した。L1 に「登録から 10 年以上・持ち主が確認済み・外部の判定で危険なし」を足し、L2 の支払先の条件を「法人名か持ち主が確認済み」にした。ログインしないと確かめられない支払先のせいで、老舗の店が必ず L3 になっていたため。
- 店と出品の分け方を「代金を誰が預かるか」に決めた（運営が預かるメルカリ Shops は出品、楽天市場の出店は店）。
- 外部の判定（SAGICHECK）にはホスト名だけを入れ、結果の文言の読み方を決めた。パス付きの URL では大手の店でも「データなし」になり、店が L3 にとどまっていたため。
- モールの出店では、モールのドメインの信号（年数・持ち主・外部の判定）を記録しないことにした。
- 記録と報告の地域の伏せ方（URL の地域の部分は `{area}`、文章の地名は「（地域名を省略）」）を決め、手元で漏れを見つける検査（`tools/yasubuy_check.py privacy`）を足した。
