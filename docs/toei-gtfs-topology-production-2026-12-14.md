# 2026年12月14日 都営バスGTFS方式の本番反映

14:15:25 JST、APIの固定manifestとS3の現行manifestが12月14日版の公式GTFS `20261214_030842` で一致した。都営バスの停車順と時刻表を同じcompiled GTFSから生成する方式に切り替えた。基礎グラフのSHA-256は承認済みの値を維持し、ODPTから取得済みの標柱・名称・座標・路線IDと、既存の鉄道・徒歩データを引き続き使う。 [移行方式と非本番検証](toei-gtfs-topology-migration-2026-12-14.md)

## 保全と切り替え

- 旧グラフ・GTFS ZIP・compiled GTFS・固定manifest・`state.json`・更新LambdaのZIPをSHA-256付きで保存した。旧APIイメージはECRのダイジェストを記録した。Lambda設定の全量はWindows DPAPIで暗号化して保全し、平文の検証記録から機密値を除いた。CloudFormationテンプレート、週次スケジュール、同時実行制限、発報時の結果・ログも記録した。
- 本番ECRのイメージ、S3のGTFS ZIP・compiled GTFS・manifestが非本番で使用したバイト列と一致した。更新Lambdaの本番用ZIPは、隔離AWSの試験用ハンドラーを除く全エントリが試験時と一致した。本番用ZIPそのものもネットワークなしのPython 3.14で実行し、更新・同一版再実行および非本番と同じcompiled SHA-256を確認した。
- 14:12:01に週次スケジュールを無効化し、更新Lambdaの予約同時実行を0にした。新APIイメージで旧GTFSの起動を確認し、CloudFormationで更新ZIPを切り替えた。更新Lambdaの最大実行時間180秒が経過してから、グラフキー・固定manifestキー・GTFSバージョンを1回のリビジョン付き設定更新で確定した。新GTFSのready確認後、`state.json` を旧ETagを条件として更新した。 [Lambdaの設定更新](https://docs.aws.amazon.com/lambda/latest/api/API_UpdateFunctionConfiguration.html) [S3の条件付き書き込み](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html)

| 反映対象 | SHA-256 |
| --- | --- |
| 基礎グラフ | `ca84a9727f181c9cf0df481515d3bf533ff9126a04329584d0d4d918774132e2` |
| 公式GTFS ZIP | `203439eaf60bc268c7c1329370cda08ab2b45c7772366a53822171f82f855144` |
| compiled GTFS | `498bef8dbe19120691d548dad3c3b0eba60781889936e5c5c38d8798e6ec0d1e` |
| 固定manifest | `4fd93e3876acde65fb8820951bb584e0722e3ea9e5e8e09f237bc753786fae27` |
| APIイメージ | `17122701e6574cb3011841e28fd1ad54ad7ed505bae3cb920d3324955d01aaba` |
| 更新LambdaのZIP | `543190f4d04db9569249646243fb381d1424334112f91ac304b7ddc708b84182` |

## 本番で確認したこと

| 確認 | 結果 |
| --- | --- |
| cold・warm起動 | どちらもHTTP 200・`ready`・新GTFSのSHA-256。coldはランタイム初期化を含め約13.30秒、Lambda内のwarm応答は3.29ミリ秒。coldで150路線・741停車パターンを生成し、方向付き6,367区間を照合した。 |
| 代表経路と運賃 | 浅草雷門→平井七丁目の上23は62分。都営交通無料乗車券適用後0円、同じGTFSの普通運賃210円。メトロ深夜検索も候補を返した。 |
| 年末年始の対象便 | 12月26日の反96、12月30日の市01・海01・反96、1月1日の陽20・亀21で、対象8区間すべての便ID・停車順を照合した。GTFS形式とODPT形式で要求した市01の時刻表は同じ出発時刻を返した。 |
| 認証付きリアルタイム | ODPTの認証付き車両位置取得がHTTP 200。稼働中APIの強制更新で、同じ便ID・車両ID・停車位置を照合した。応答時のフィード経過時間は10秒。 |
| 運行カレンダー | 本番監視Lambdaが、API・manifest・ZIPの新SHA-256と12月14日〜21日の運行を確認した。日別11,528〜15,054便、無便日0。 |

14:16に本番の週次Lambdaへスケジューラーと同じイベントを渡した。認証付き配信元で承認版と同じGTFSを取得し、`unchanged / same_sha256` で成功した。公開版の監視記録には経路・運賃と新しいmanifestハッシュが残り、S3現行manifestへの再書き込みはなかった。14:16:18に月曜04:00 JSTのスケジュール、再試行設定、予約同時実行1を復元した。

14:17:44 JSTに週次更新失敗アラームが `ALARM` から `OK` に復旧した。14:20:27の定期監視では公開 `/healthz` がHTTP 200・`ready` と新GTFSのSHA-256を返し、監視対象の5アラームがすべて `OK` であることを確認した。S3上の旧固定manifestはバイト列を比較し、旧グラフ・GTFS ZIP・compiled GTFS・更新Lambda ZIPはETagとサイズを照合した。

21:34 JSTに、公開 `/healthz` と `/warmup`、本番イメージとデータの固定参照、週次設定、5アラームの正常状態を再確認した。

## 残存課題と原本

次回の定期実行は12月21日04:00 JST。今日の実運用と同じ版の再取得は本番で確認済みで、変更のあるZIPを取り込んで再生成する経路は隔離AWSと本番用ZIPの隔離実行で確認済み。将来、基礎グラフにない標柱・路線IDが登場した場合は公開前に停止し、レビューしたODPTメタデータを基礎グラフに取り込んでから再実行する。 [週次更新と切り戻し手順](gtfs-refresh.md)

本番には非本番検証済みのイメージとZIPを使用し、移行コードと本報告はローカル `main` の作業ツリーにある。次回のGitHub Actions経由のAPIリリースに向けて、移行コードのコミットと、グラフ変更を検知する既存のデータ基準チェックへの対応が残る。 [東京APIのデプロイワークフロー](../.github/workflows/tokyo_api_deploy.yml)

AWS応答、旧成果物、公開APIと週次再実行のログは `.automation/toei-gtfs-production-2026-12-14/` に保存した。`SHA256SUMS.json` に証跡と非本番側の照合元のハッシュを記録した。
