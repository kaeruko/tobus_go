# 都営GTFS v3 本番リソースの準備記録

2026年12月31日 JST。初回切替前。現行の月曜日04時はv2だけが担当する。API・旧更新関数のRevisionId、コードSHA、環境ハッシュ、S3 stateの生バイトSHA・ETag・VersionId、既存Scheduler全設定が準備前後で一致。Scheduler比較から通信固有のResponseMetadataだけを除き、更新日時も準備開始前であることを確認した。

## 新規専用リソース

| Lambda名 | 実行コマンド | 予約同時実行 | メモリMB | 上限秒 |
|---|---|---:|---:|---:|
| toeigo-gtfs-v3-builder | toei_gtfs_stage_refresh.lambda_handler | 0 | 4096 | 300 |
| toeigo-gtfs-v3-reviewer | toei_gtfs_weekly.review_handler | 0 | 4096 | 240 |
| toeigo-gtfs-v3-manual | toei_gtfs_publication.lambda_handler | 0 | 3072 | 300 |
| toeigo-gtfs-v3-publisher | toei_gtfs_publication.weekly_handler | 0 | 3072 | 300 |
| toeigo-gtfs-v3-coordinator | toei_gtfs_weekly.lambda_handler | 1 | 512 | 880 |

各関数に専用実行ロールと /aws/lambda/関数名 のロググループを用意した。ログ保存30日、一時領域は各1536MB。生成・審査・手動公開・週次公開は0で凍結中。週次入口は1。実行ロールは次の6件。

- toeigo-gtfs-v3-exec-builder
- toeigo-gtfs-v3-exec-reviewer
- toeigo-gtfs-v3-exec-publisher
- toeigo-gtfs-v3-exec-manual
- toeigo-gtfs-v3-exec-coordinator
- toeigo-gtfs-v3-exec-scheduler

実行ロールには infra/toei_v3_iam.py の役割別定義を適用し、S3の対象アカウントを制限した。初回承認と証跡の書き込みは分離した。Scheduler専用ロールの操作対象は週次入口とDLQ。入口の非同期失敗転送にはDLQへのSendMessageを専用に付与。初回はIAM反映中にLambdaの設定が拒否された。対象のRevisionIdと未反映を照合し、権限シミュレーションで当該キューへの送信許可を確認してから設定した。

- EventBridge Schedulerはdefaultグループの **toeigo-gtfs-v3-weekly**。DISABLEDで作成・読戻し。月曜04:00 Asia/Tokyo、時間枠OFF、旧入力と同じsourceを使用。配送再試行0、上限3600秒。入口Lambdaの非同期再試行0、上限300秒。
- SQS **toeigo-gtfs-v3-dlq** はマネージド暗号化、保持14日。Scheduler配送失敗と入口の非同期失敗を収容する。
- 専用ECR **toeigo-gtfs-v3** のタグは不変。全Lambdaを同一digestに固定。Linux x86_64、配備対象Python 119件の内容を一致確認。検証専用呼び出しファイルを実行領域から外したため、候補のコードSHAを再計算した。
- イメージdigestは sha256:a3bcfd7be17dc0abf5d6a2cce7ebfff6e80b3b6b5a023e230bbc29b7ea1e13ae 。生成コードSHAは 6f327af9793bdc8adef92e14684e9dc2cd93ff61fcb63867d9873eebb0c0ddf2 。生成revisionは edc7ba34a9a9691bb533ec634792b7947576a5d2 。非本番のコードSHAと異なるため、初回本番生成にはこのbuilderを使う。

## 既存の通知先と新規CloudWatchアラーム

既存の本番監視用SNSトピックを再利用した。メール購読1件が確認済みで、CloudWatchの新規アラーム名が既存の配信条件に一致。下記はAWSから読み戻した通知アクション。新規の通知送信や関数起動は今回の対象外。起動前のメトリクスはINSUFFICIENT_DATAになり得る。

- toeigo-prod-gtfs-v3-asynceventsdropped　有効
- toeigo-prod-gtfs-v3-builder-duration　有効
- toeigo-prod-gtfs-v3-builder-errors　有効
- toeigo-prod-gtfs-v3-builder-throttles　有効
- toeigo-prod-gtfs-v3-coordinator-duration　有効
- toeigo-prod-gtfs-v3-coordinator-errors　有効
- toeigo-prod-gtfs-v3-coordinator-throttles　有効
- toeigo-prod-gtfs-v3-deadlettererrors　有効
- toeigo-prod-gtfs-v3-dlq-visible　有効
- toeigo-prod-gtfs-v3-manual-duration　有効
- toeigo-prod-gtfs-v3-manual-errors　有効
- toeigo-prod-gtfs-v3-manual-throttles　有効
- toeigo-prod-gtfs-v3-missed-start　週次切替時に有効化
- toeigo-prod-gtfs-v3-publisher-duration　有効
- toeigo-prod-gtfs-v3-publisher-errors　有効
- toeigo-prod-gtfs-v3-publisher-throttles　有効
- toeigo-prod-gtfs-v3-reviewer-duration　有効
- toeigo-prod-gtfs-v3-reviewer-errors　有効
- toeigo-prod-gtfs-v3-reviewer-throttles　有効
- toeigo-prod-gtfs-v3-sns-failed　有効

未起動の判定は日曜19:00 UTCから15分間の入口Invocationsを参照する。無効な予定での誤通知を防ぐためmissed-startだけ通知を保留。通常のエラー、スロットリング、実行時間80%到達、DLQ滞留、SNS配信失敗、非同期破棄、DLQ転送失敗の通知は有効。

## 次の移行工程に残る条件

- 独立した本番ステージ用S3と参照3資産は今回の範囲外。配備済みの生成関数に指定した専用バケット名と作成時の所有者を照合する。現行APIのロールへのv3追加権限も切替時の別操作。
- 生成の凍結解除、実候補の作成、独立権限による初回審査、復元記録の保存、承認後の初回公開が必要。今回のIAMはLambdaとSchedulerの実行用。初回証跡の登録は独立した審査担当が行う。
- 初回公開manifestのSHAが確定したら週次審査・週次公開のTOEI_WEEKLY_ANCHORへ設定し、予約同時実行数を各作業時に適正値に戻す。両OS実機と公開URLの合格後に未起動の通知を有効化し、新旧の同時起動を排除して切り替える。初回の配布版判定期限は10分。
- 本番の関数実行、通知到達、初回移行、定時運転の成否は未判定。確認済み非本番試験の再実行は省略。原本は .automation/toei-gtfs-prod-prep-2026-12-31/ の checked.json、production-image.json、pushed.json、actions.jsonl、prepared-policies.json、deferred-api-role.json、alarms-plan.json、schedule-plan.json、confirmed-*.json。作成時の認証値と環境設定の全値は報告へ含めていない。
