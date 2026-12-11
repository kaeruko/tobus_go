# 東京の経路検索の日またぎ修正

2026-12-11。mainの `5c1cd52fcfcc3774b6c38f593596088b591b37bc` を基準に、東京の経路検索で出発徒歩が深夜をまたぐとHTTP 500になる処理を修正した。今回の作業範囲は日またぎ。先行作業の徒歩距離制約、結果理由、部分経路の変更は取り除き、差分と検証結果を `.automation/tokyo-route-walk-service-day-2026-12-11/walk-scope-before-removal/` に保全した。

## 実装

非OSMの出発徒歩を足した時刻を、サービス日開始からの経過分として探索に渡す。サービス日Dの23:59に徒歩1分を足すと、乗車可能時刻はDの1440分。暦日時が翌日に進んでも、カレンダーと便IDの照合にはDを使う。候補の `departure_date` は利用者が出発徒歩を始めたDの23:59を保持し、既存クライアントが `24:xx` を暦日時へ変換する際の基準日を維持する。 [日時変換](../../api/toei_engine.py#L1678) · [東京の呼び出し箇所](../../api/tokyo_route_engine.py#L464)

## 回帰テスト

- 元のmainに日またぎテストだけを追加して実行した。23:59からの徒歩で日付をまたぐ2ケースはHTTP 500で失敗し、明示的に翌日00:00を指定する対照ケースは通過した。
- 修正後は、元のサービス日の24時台の便に乗れる場合、最終便に間に合わない場合、翌日00:00を明示指定してカレンダー例外が適用される場合を含めて、Pythonテスト134件が通過した。 [日またぎのHTTPテスト](../../api/tests/test_tokyo_route_service_day.py)

## 同一実データでの比較

東京のグラフとGTFSを固定した41条件で、元のmainと日またぎ修正のみの結果を比較した。2026-12-02の23:59に新橋付近を出発する条件は、HTTP 500から200へ変わった。サービス日2026-12-02の銀座線 `tokyo_metro:10B2311000` を24:05に利用し、24:25に到着する26分の候補を返した。残る40条件では候補と順位、時刻、運賃応答が前後で一致し、先行作業で削除対象だった徒歩圏外出発6条件の候補と、最寄り停留所までの部分経路も維持した。

## 検証原本

実装とローカル検証の原本は `.automation/tokyo-route-walk-service-day-2026-12-11/`。修正前後のテストログは `regression-only-overnight-before.log` と `regression-only-overnight.log`。実データの比較原本は `before-final.json` と `after-only-overnight.json`。入力SHA-256と差分は比較原本に収録した。製品コードに残した差分は `day-final.patch`。

## 東京AWS本番への反映

2026-12-11。mainの `665d4c00a585965d358c9c961d9775f2d20bb5cc` をGitHubへ反映した。東京の自動デプロイは無効で、グラフ再構築の判定対象ファイルに修正が含まれていた。稼働中のイメージには経路順位に関わるmainとの差分もあったため、稼働中のイメージを基に日またぎ処理の差分を適用した。変更範囲は `toei_engine.py` の対象メソッドと `tokyo_route_engine.py`。置換前にmainの修正前ソースとの一致を確認し、GTFSとグラフは本番と同じデータを使用した。 [GitHub CI](https://github.com/kaeruko/tobus_go/actions/runs/48718206235)

東京Lambda `toeigo-api` のコードイメージを更新し、`Active` と `Successful` を確認した。反映したダイジェストは `sha256:eb8fe3ddd569bf04d69e1025d780bec16d2b0fc9f6a1abc19e5124e0227bb619`。更新後のリビジョンは `cb1e87df-8ca7-4472-8fe0-0624281f4659`。Lambda設定とGTFSのリビジョンを照合した。

| 公開APIの比較条件 | 反映前 | 反映後 |
| --- | --- | --- |
| 新橋付近から浅草方面へ2026-12-02の23:59に出発 | HTTP 500 | HTTP 200。元のサービス日の銀座線に24:05に乗車し、24:25に到着。所要26分 |
| 昼間の地下鉄 | HTTP 200 | 候補・順位・運賃・時刻が一致 |
| 昼間のバス | HTTP 200 | 候補・順位・運賃・時刻が一致 |
| 昼間の最寄り停留所までの部分経路 | HTTP 200 | 候補・順位・運賃・時刻が一致 |

本番比較の原本は `.automation/tokyo-overnight-release-2026-12-11/`。APIの応答は `public-before.json` と `public-after.json`、比較結果は `public-comparison.log`、稼働状態は `aws-after.json`。応答原本のSHA-256は反映前が `750b926587a67122a580f8bf9c66d05c307e0291152cc61e06c0e949db86ded7`、反映後が `944405eabd526ef9b78838e74e7ede1e5d4679a835dcb362156e66f6fbc4ab49`。
