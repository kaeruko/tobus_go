# 2026年12月8日 都営GTFS障害対策の本番反映

12月7日の障害調査報告後に承認を受け、APIと週次更新Lambdaに恒久対策を反映した。本番の旧GTFSは引き続き `cd037209d4914a4be92de454a070d9070b0982ba4bb5421941db8e1cf1ebf661`。APIは旧 `state.json` と同じバイト列の不変manifestを参照する。現行の `state.json` は反映前後でSHA-256・ETagともに一致した。 [障害調査・恒久対策](gtfs-incident-2026-12-07.md)

## 反映と復旧用の保全

- 反映コードは `e4f53f1` のCI全8ジョブ成功版。本番稼働イメージに修正対象のAPI 5ファイルを重ねた。その候補を隔離AWSで検証し、同じイメージダイジェストを本番へ反映した。 [CI結果](https://github.com/kaeruko/tobus_go/actions/runs/47847320678)
- APIイメージの新ダイジェストは `sha256:e47efb46fe0e243f52943c466719025967ef9e71a20f7d4df4e1d628b2f4194d`、反映前は `sha256:cc42d4a237c29fcd96139445f429813b1f914fda0a3916f94995d3e246865b76`。リビジョンを条件に、旧GTFSの不変manifestへ切り替えた後でイメージを更新した。ピン用環境変数以外の設定はハッシュ照合で一致した。
- 旧manifestは `gtfs/toei/manifests/491478f2ffe4f5169c341cc7962e09520cdf52decfbe3f1859917d6cba90ae48.json` に保全した。更新Lambdaの旧ZIP、CloudFormationの反映前テンプレートと参照先、新ZIPのチェックサムも保全した。CloudShellの障害復旧資料は既存の保存先にある。
- 更新LambdaのZIP SHA-256は `e502d95172d10adc03fa5b77039a03c2dd77ff59981b3a2ceb168377fcea32e8`。グラフへのS3読み取りをIAMに追加し、反映後のロールで許可判定を確認した。同時実行数は1。メモリ2,048 MB、タイムアウト180秒、一時領域512 MBを維持した。
- CloudFormation変更セットでSchedulerに表示された依存項目は同じARNへの参照。反映後にスケジュール式、タイムゾーン、有効状態、ターゲットARNおよび再試行設定が反映前と一致した。次回は **12月14日04:00 JST**。

## 隔離AWS検証

本番グラフと新旧GTFSを隔離した非公開S3へ複製し、専用ロールで実Lambdaと設定変更を検証した。

| ケース | 結果 |
| --- | --- |
| 旧GTFSでのAPI起動 | cold 13.53秒、warm 0.20秒、両方HTTP 200 |
| 12月7日の新GTFS | 6区間の不整合で拒否。候補・全差分を保全し、APIピンと現行manifestは旧版のまま。29.80秒、Lambda最大1,570 MB |
| 旧ZIPの到着時刻1件を1秒だけ変更 | S3とLambda設定を新しい不変manifestへ切り替え、旧版を保全。34.59秒、Lambda最大1,583 MB |
| 時刻表候補公開後のAPI | 11.22秒でHTTP 200・ready |

隔離用Lambda・専用ロール・S3と一時オブジェクト14件は検証後に削除した。CloudWatch原本と検証結果は保全した。

## 本番確認

| 確認項目 | 反映後の実測 |
| --- | --- |
| `/warmup` | イメージ切り替え後13.42秒、最終確認0.50秒。HTTP 200・ready |
| `/healthz` | HTTP 200・ready |
| `/autocomplete` | 東京駅でHTTP 200・`OK`・候補5件。反映前と同一 |
| 経路・運賃 | 新宿→浅草の所要時間56分・47分。step IDを除き、候補順・運賃・所要時間を含む応答が一致。運賃ポリシーも一致 |
| 徒歩表示 | 本所吾妻橋の徒歩ジオメトリ7点。反映前と同一 |

新GTFSは隔離AWSでのみ使用した。本番の更新Lambdaは手動実行せず、次回の定期実行で最初の本番更新判定を行う。既存の通知先SNSトピックが無かったためSNS通知は未接続。更新失敗時のCloudWatchログとLambda Errorsは確認できる。

反映ログ、照合結果、チェックサム、変更セット、CloudWatch原本、復旧用ZIPは `.automation/gtfs-deployment-2026-12-08/` に保存した。旧版に戻す際は、[GTFS更新の復旧手順](gtfs-refresh.md)に沿ってAPI・現行manifest・グラフの一致を確認する。
