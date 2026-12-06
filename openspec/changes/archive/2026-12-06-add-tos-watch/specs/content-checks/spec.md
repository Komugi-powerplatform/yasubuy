## MODIFIED Requirements

### Requirement: パックの必須項目と禁止事項を検査する
`packs` は、パックについて次を誤りとして報告しなければならない (SHALL)。
- サイトの `id` の重複
- ジャンルが存在しないサイトの `id` を参照している
- サイトに `channel` がない、またはパックの `channels` に定義されていない種類を指している
- `tos` に `checked_at`・`automated_access`・`clause` がない
- `automated_access` が `allowed`・`conditional`・`prohibited`・`unknown` 以外
- `url` がない、または null なのに `automated_access` が `unknown` でない
- パックのファイルに取得用のコード（`querySelector`・`fetch(`・`DOMParser`・`innerText` など）がある

確認日の期限は、別の要件「規約の確認日の期限を、扱いで変える」で決める。

#### Scenario: 確認日が古い
- **WHEN** `automated_access` が `conditional` で、`checked_at` が検査の日から 91 日前のサイトがある
- **THEN** そのサイトの `id` を示して警告と報告し、終了コードは 0 のままにする

#### Scenario: 取得用のコードが混ざっている
- **WHEN** パックのファイルに `document.querySelector(` を含む行がある
- **THEN** その行番号を示して誤りと報告する

#### Scenario: 定義されていない売り場の種類
- **WHEN** サイトの `channel` が、パックの `channels` にない値になっている
- **THEN** そのサイトの `id` と値を示して誤りと報告する

## ADDED Requirements

### Requirement: 規約の確認日の期限を、扱いで変える
`packs` は、確認日（`checked_at`）から期限を過ぎた項目を警告として報告しなければならない (SHALL)。期限は、`automated_access` が `prohibited` の項目では 30 日、それ以外では 90 日とする。起点は、検査を実行した日とする。警告には、期限の日数を示す。

#### Scenario: 禁止のサイトは 30 日で古くなる
- **WHEN** `automated_access` が `prohibited` で、`checked_at` が検査の日から 31 日前のサイトがある
- **THEN** そのサイトの `id` と期限の 30 日を示して警告と報告する

#### Scenario: 禁止でないサイトは 31 日では古くない
- **WHEN** `automated_access` が `conditional` で、`checked_at` が検査の日から 31 日前のサイトがある
- **THEN** 警告しない
