# 都営GTFS v3 週次無人更新

追記　[実AWSでの週次検証と撤去結果](toei-gtfs-v3-aws-weekly-2026-12-30.md)を参照。以下はローカル検証時点の記録。

2026-12-30。main の作業ツリーで実装し、AWSから取得した実入力と保存済みGTFSでローカルの一貫試験を完了。AWSへの配備、設定変更、pushは行っていない。[移行判定](toei-gtfs-v3-prelaunch-2026-12-30.md)の週次未実装という判定を本記録で更新する。実AWSでの新経路と配布版の実機検証は未完了で、移行保留を継続する。

## 権限と判定

- 初回は従来の toei_gtfs_publication.lambda_handler へ人手で承認した approval_sha256 を指定する。初回の証跡は全項目必須。承認範囲に週次の変更許容条件を明記し、公開後に固定manifestのSHAを検証・公開双方の TOEI_WEEKLY_ANCHOR に設定する。原本ZIPのSHAや承認記録のSHAとは異なる。
- 月曜04時 Asia/Tokyo の入口は toei_gtfs_weekly.lambda_handler。現行と同じ {"source":"eventbridge-scheduler"} のみ受理し、更新前のstateを取得。v2のままなら停止する。生成、機械検証、週次公開の順に同期実行する。呼出先は TOEI_WEEKLY_BUILDER、TOEI_WEEKLY_REVIEWER、TOEI_WEEKLY_PUBLISHER で固定し、イベントからは指定できない。S3_BUCKET_NAME と TOEI_WEEKLY_ALERT_TOPIC（SNS ARN）を設定する。
- 生成は既存の toei_gtfs_stage_refresh.lambda_handler。公式配信から新規取得、別バケット、通常の native-v3-staging を使う。生成物は未公開のまま。生成コードSHAは配備パッケージから算出して固定する。
- 判定は toei_gtfs_weekly.review_handler。S3_BUCKET_NAME、S3_GTFS_NATIVE_STAGING_BUCKET、MONITORING_EXPECTED_BUS_FARE_YEN、TOEI_WEEKLY_ANCHOR が必要。直前stateと不変manifest、初回の全証跡を確認。生成リビジョン・コード、鉄道参照、旧ID対応表、編集情報、トポロジー契約の一致が必要。候補7資産のサイズ・SHAと世代、全便とグラフ、鉄道時刻表、再生成したExplore、8日間の運行と基準運賃を確認する。標柱一覧と旧世代の一致は求めない。旧IDの対応や編集情報を無条件で新しい位置に引き継がない。
- 判定成功時に限り gtfs/toei/production/weekly/ 以下へ weekly-v1 の記録を条件付きで保存。候補、直前state、初回承認世代、APIコードと関数、バケットを固定する。初回の承認・証跡を新規作成したり、週ごとに実機確認済みと扱ったりしない。基準外の変更には新しい手動承認と基準の切替が必要。
- 週次公開は toei_gtfs_publication.weekly_handler。従来の公開用設定に TOEI_WEEKLY_ANCHOR を追加し、weekly_sha256 のみ受理する。手動公開関数と別の関数名にする。公開時とAPI起動時の両方で週次記録と初回の承認証跡を照合。APIは native-v3-production を維持する。初回の固定manifest、承認、証跡は保存期限の対象から除外する。
- infra/toei_v3_iam.py の --publisher に週次専用関数を指定し、--builder、--reviewer、--coordinator、--alert-topic（トピック名）を追加すると5ロール分のポリシーを生成する。実行ロールに他の広い権限を併用しない。生成は隔離先のみ、週次記録の作成は判定のみ、stateとAPI変更は公開のみ。入口には3関数の呼び出し、state読取と通知のみ許可する。初回承認・証跡領域は全ロールで書込拒否。Scheduler用ロールは入口だけを呼べるよう別途制限する。ステージのpickle読込を伴うため、生成コード・配備権限・ステージ書込主体も信頼境界に含める。

## 停止と再実行

同じ候補manifestの再処理では現行資産と応答を検証し unchanged。同一ZIPでも成果物のSHAが異なる場合は新候補として検証する。直前stateのSHA、S3 ETag、API RevisionIdで競合を検出する。検証失敗時には公開せず、入口から処理段階・エラー種別・リクエストIDをSNSへ送信して異常終了する。詳細は各関数のログで照合する。

API設定変更とstate更新は非原子的。公開前の検証失敗では旧世代を維持する。実URLの確認中は候補が一時的に見える。週次の応答検査が失敗した場合、今回のRevisionと旧ETagの一致を再確認できたときのみ旧設定を復元し、異常終了と通知を維持する。競合、応答消失、state更新後の異常では自動上書きしない。[復旧判断表](toei-gtfs-v3-prelaunch-2026-12-30.md)に従う。

AWSでの受入前に入口の予約同時実行1、関数の非同期再試行0、配送失敗用DLQ、タイムアウト・未起動・SNS配信失敗の外部監視を設定する。入口と各処理の時間・メモリ・一時領域は実測して確定する。子関数1回の読取上限は600秒。入口の残り時間を超える構成で運用しない。旧v2との並行起動は禁止。異常時の自動再試行で不明な公開結果を上書きしない。

## 今回の検証結果

原本は .automation/toei-gtfs-weekly-2026-12-30/。scheduler.json は本番Schedulerの Target.Input の読み取り結果。exercise.py はS3、Lambda、SNS、公式ダウンロードの通信をローカルに差し替え、初回だけ模擬承認を投入。各週を別プロセスで実行し、週次入口、生成、判定、公開、実APIのMangumハンドラに接続。実AWS上の起動、公開URL、SNS到達は試験していない。

| 入力 | 標柱 | 結果 |
|---|---:|---|
| 12/30 初回基準 | 3,690 | 模擬手動承認で初期化 |
| 12/27 実GTFS | 3,692 | 2598-04、2589-03の追加を公開 |
| 12/30 実GTFS | 3,690 | 同2件の消失を公開 |
| 12/30加工版 | 3,690 | 0001-01の改名、緯度35.653697から35.654197への移設を公開 |

追加を再現するため日付順を入れ替えた。各週で /healthz、/warmup、/route、/fare/apply、/healthz が全て200。chain.log で初回から3回の直前世代リンク、APIの固定先、Exploreの標柱集合・名称・座標を照合した。trial-*.log と trial/*-published.json に応答を記録。

corruption.py は保存済み候補を再生し、compiledの検証用コピーを1ビット反転。初回は模擬バケット名の不一致で停止し、名前を修正した corruption2.log ではSHA不一致で停止、書込0、現行state不変、模擬通知1件を確認。unit1.log は関連41件成功。CIに週次テストを追加した。従来の回帰・負荷試験は再利用した。

次の受入は承認済みの隔離構成で実際のScheduler配送、IAM拒否、SNS到達、重複・タイムアウト・競合時の復旧と公開URLの確認。新規AWSリソースの作成前に構成・費用・権限について別途承認を得る。
