# repo-guards Specification

## Purpose

統制の文書が約束する 2 つの決まり（決定の台帳は追記だけ・すべてのコミットに DCO の `Signed-off-by`）を、PR と push のたびに機械で確かめ、破れていれば CI を止める。外部のアプリに権限を渡さず、判定は手元のテストで確かめられる形にする。

## Requirements

### Requirement: 台帳は追記だけで変わる
台帳の検査は、比べる元のコミット（base）の `docs/decisions/decisions.jsonl` の内容が、いまの台帳の先頭とバイト単位で一致することを確かめなければならない (SHALL)。一致しなければ、誤りとして終了コード 1 で終えなければならない (SHALL)。base に台帳がないときは、いまの台帳全体を足した行として扱う。

#### Scenario: 行を足しただけ
- **WHEN** base の台帳の末尾に、書式どおりの行を 1 行足した
- **THEN** 誤りは 0 件で、終了コード 0 で終える

#### Scenario: 過去の行を書き換えた
- **WHEN** base の台帳にある行の `decision` を書き換えた
- **THEN** 「台帳の既存の行が変わった」を誤りとして出し、終了コード 1 で終える

#### Scenario: 過去の行を消した
- **WHEN** base の台帳の行を 1 行消した
- **THEN** 誤りとして出し、終了コード 1 で終える

### Requirement: 足した行は書式に従う
台帳の検査は、足した行のそれぞれが 1 行 1 件の JSON で、`op` が `add` か `status` であり、`status` の値が `proposed`・`decided`・`withdrawn` のどれかであることを確かめなければならない (SHALL)。`add` の行は GOVERNANCE の書式の項目をすべて持ち、`id` はそれより前の行で使われていてはならない (SHALL NOT)。`status` の行は `id`・`ts`・`status`・`evidence` を持ち、`id` はそれより前に `add` された決定を指さなければならない (SHALL)。誤りには行の番号と理由を示す。

#### Scenario: ない決定の状態を変えた
- **WHEN** 足した `status` の行の `id` が、それより前のどの `add` の行にもない
- **THEN** 行の番号つきの誤りとして出す

#### Scenario: JSON として読めない
- **WHEN** 足した行が JSON として読めない
- **THEN** 行の番号つきの誤りとして出す

### Requirement: 決定にできるのは人だけ
台帳の検査は、足した行のうち `status` が `decided` のものについて、`decided_by` が `user` で、`evidence` が空でないことを確かめなければならない (SHALL)。

#### Scenario: AI が決定にした
- **WHEN** 足した行が `"status": "decided"` で `"decided_by": "agent"`
- **THEN** 「decided にできるのは user だけ」を、行の番号つきの誤りとして出す

#### Scenario: 根拠のない決定
- **WHEN** 足した行が `decided` で `evidence` が空
- **THEN** 誤りとして出す

### Requirement: PR のすべてのコミットに DCO の署名がある
DCO の検査は、base から head までのコミットのうちマージのコミットを除くすべてについて、メッセージに `Signed-off-by: 名前 <メールアドレス>` の行があり、その名前とメールアドレスが作者と一致する（大文字と小文字、前後の空白を区別しない）ことを確かめなければならない (SHALL)。一致する行がないコミットは、短い SHA と件名を添えて誤りとして出し、終了コード 1 で終えなければならない (SHALL)。誤りがあるときは、直し方（`git commit --amend -s` または `git rebase --signoff`）を示さなければならない (SHALL)。

#### Scenario: 署名がある
- **WHEN** PR の 2 つのコミットが、どちらも作者と同じ `Signed-off-by` を持つ
- **THEN** 誤りは 0 件で、終了コード 0 で終える

#### Scenario: 署名がない
- **WHEN** PR のコミットの 1 つに `Signed-off-by` がない
- **THEN** そのコミットの短い SHA と件名を誤りとして出し、直し方を示して、終了コード 1 で終える

#### Scenario: 別の人の署名
- **WHEN** `Signed-off-by` の名前かメールアドレスが、作者と違う
- **THEN** 誤りとして出す

#### Scenario: マージのコミット
- **WHEN** 範囲に、`main` を取り込むマージのコミットがあり、それに署名がない
- **THEN** そのコミットは調べず、誤りにしない

### Requirement: CI で必ず走る
CI は、PR のたびに台帳の検査と DCO の検査を、PR の base と head の範囲で走らせなければならない (SHALL)。`main` への push では、台帳の検査を直前のコミットと比べて走らせなければならない (SHALL)。DCO の検査は、`main` のルールセットの必須の検査に入れなければならない (SHALL)。

#### Scenario: 署名のない PR
- **WHEN** 署名のないコミットを含む PR を出す
- **THEN** DCO の検査が失敗し、ルールセットにより PR はマージできない

### Requirement: 凍結した評価用データは変わらない
凍結の検査は、比べる元のコミット（base）で凍結の印があった評価用データの版について、その版のファイルが base と同じ内容であることを確かめなければならない (SHALL)。変わっていれば、誤りとして終了コード 1 で終えなければならない (SHALL)。base で凍結されていない版は、変わってもよい。

#### Scenario: 凍結した版の正解を書き換える
- **WHEN** base で凍結されていた版の正解の 1 行を書き換える
- **THEN** 誤りと報告し、終了コード 1 で終える

#### Scenario: 凍結する前の版
- **WHEN** base で凍結されていない版に正解を足す
- **THEN** 誤りにしない
