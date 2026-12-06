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
