## MODIFIED Requirements

### Requirement: 利用者が変えてよい項目を制限する
差分のファイルには、変えてよい項目（受け取りの地域、手渡しの範囲、離島に住むか、使わない売り場の種類とサイト、表に出す段、規約で自動での閲覧を禁じるサイトを使うか、品目ごとの「同じ商品と認める条件」の既定）と変更の履歴だけを書けなければならない (SHALL)。ほかの項目を変えようとしたときは、書き込まずに誤りを返さなければならない (SHALL)。

#### Scenario: 変えてはいけない項目
- **WHEN** `rules` を変える変更を書き込もうとする
- **THEN** 差分のファイルを変えずに、その項目は利用者の設定では変えられないと誤りを返す

#### Scenario: 値の誤り
- **WHEN** `trust.show_up_to` に `L9` を書き込もうとする
- **THEN** 差分のファイルを変えずに誤りを返す

#### Scenario: 存在しない売り場の種類
- **WHEN** パックにない売り場の種類を `scope.exclude_channels` に書き込もうとする
- **THEN** 差分のファイルを変えずに誤りを返す

#### Scenario: 離島に住む
- **WHEN** 発言とともに `receiver.remote_island=true` を書き込む
- **THEN** 差分に `receiver.remote_island: true` が残る

## ADDED Requirements

### Requirement: 受け取りの地域を台帳で確かめ、コードで書く
`receiver.area` と `receiver.nearby_areas` を書き込むときは、各値をパックの地域の台帳でコードに読み替え、コードで書かなければならない (SHALL)。読み替えられない値が 1 つでもあれば、何も書かずに誤りを返さなければならない (SHALL)。差分に読み替える前の名前（`東京` など）が残っていても、読み替えて使えなければならない (SHALL)。

#### Scenario: 名前で書く
- **WHEN** `receiver.area=東京` と `receiver.nearby_areas=[神奈川, 埼玉]` を書き込む
- **THEN** 差分には `JP-13` と `[JP-14, JP-11]` が残る

#### Scenario: 台帳にない地域
- **WHEN** `receiver.area=トウキョウ` を書き込もうとする
- **THEN** 差分のファイルを変えずに、台帳にない地域だと誤りを返す

#### Scenario: 前の書き方の差分
- **WHEN** 差分に `receiver.area: 東京` がある状態で設定を検査する
- **THEN** 誤りにならず、地域は `JP-13` として扱われる

### Requirement: 回る地域と、サイトごとの値を出す
道具は、受け取りの地域と手渡しの範囲を、それぞれのコード・正式名と、`{area}` を使うサイトごとの値をつけて出さなければならない (SHALL)。地域を指定すれば、その地域の手渡しの範囲の候補を出さなければならない (SHALL)。

#### Scenario: 回る地域
- **WHEN** 受け取りの地域が `JP-13`、手渡しの範囲が `[JP-14]` で `areas --json` を実行する
- **THEN** `JP-13`（東京都、ジモティーは `tokyo`）と `JP-14`（神奈川県、ジモティーは `kanagawa`）が出る

#### Scenario: 候補
- **WHEN** `areas --suggest 大阪` を実行する
- **THEN** 大阪府の隣の候補（京都府・兵庫県・奈良県・和歌山県）が出る

### Requirement: 地域を伏せて設定を出せる
道具は、受け取りの地域（`receiver` の下の項目）の値を「（設定あり）」に置き換えて設定を出せなければならない (SHALL)。ほかの項目の値は、そのまま出す。

#### Scenario: 報告に写す
- **WHEN** 受け取りの地域と `trust.show_up_to: L2` を変えた差分で `show --changed --redact-receiver` を実行する
- **THEN** `receiver.area` は「（設定あり）」と出て、地域の名前もコードも出ず、`trust.show_up_to` は L2 と出る
