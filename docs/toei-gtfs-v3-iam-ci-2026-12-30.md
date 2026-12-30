# GTFS v3 公開処理の非本番AWS試験とIAM・CI

2026-12-30 JST。main 5301227424df0fb0d4026e696c63f5b9b89d7140 上の作業ツリー。[公開処理の隔離検証](toei-gtfs-v3-publication-2026-12-30.md)の続き。12月30日版v2の本番更新は完了済み。今回の対象にはv3本番移行、既存週次設定の変更、GitHubへのpush、GitHub環境変数変更を含めない。

## AWS実施結果

2026-12-30 JSTに承認と再認証を確認し、非本番で実施した。**修正後の4試行は全て期待どおり。専用リソースは撤去・再照会済み**。既存の本番API、週次関数、バケット、スケジュール、GitHub設定は変更していない。

| 模擬公開試験 | 結果 | 公開Lambda Duration | 最大メモリ |
|---|---|---:|---:|
| 否認を含む記録 | 設定変更前に停止、stateとRevisionIdは不変 | 3.21秒 | 128 MB |
| 12月27日版への切替 | published。2標柱の12月29日時刻表が各6件 | 44.81秒 | 1,280 MB |
| 12月30日版への更新 | published。消えた2標柱は各400 | 43.28秒 | 1,280 MB |
| 同じ承認記録の再実行 | unchanged。stateとRevisionIdは不変 | 12.35秒 | 1,280 MB |

候補13オブジェクト計311,684,692バイトをS3から再読込してSHAを照合。模擬v2の初期状態には12月30日本番更新時のstateと固定manifest、3ピンを使用した。障害再現のため、隔離した試験内で日付を戻してから再び進めた。旧v2 APIの稼働を丸ごと再現する試験ではない。承認記録・証跡は専用関数ARNとバケットに結び付けた模擬データである。

成功した3試行では /healthz、/warmup、/route（代表路線070）、/fare/apply（乗車証0円）、最終 /healthz を同期Invokeで照合。外部から別途APIを同期呼出しし、元ZIPと公開manifestの世代、時刻表、ExploreのGTFS・ODPT各27件、APIの3ピンと全7成果物のSHAも確認した。削除後の400は bus_timetable_identity_mismatch。削除専用のエラー表示までは確認していない。

### 初回停止と修正

初回は否認時の停止を確認後、許可試験でAPIのみ更新され、stateは旧世代のまま停止した。取得ログは再照合を要求する例外で、元のAWSエラーコードは記録されなかった。SDKの function_updated_v2 は許可していない GetFunction を使うことをモデルとIAMシミュレーターで確認した。コード、環境変数、更新時刻、対象世代、stateの一致を調べ、安定後のRevisionIdを指定して旧設定を手動復元。旧stateは書き換えずに再照合した。

復元時もUpdateFunctionConfiguration応答のInProgressとSuccessfulでRevisionIdが変化し、LastModifiedは同じだった。公開役に追加権限を与えず、GetFunctionConfigurationを使う function_updated に変更。受付時と完了時の関数ARN、コードSHA、更新時刻と環境変数を照合し、完了時のRevisionIdを以後の競合判定に使う。待機中の別更新を拒否する回帰テストを追加。公開役のイメージのみ修正し、検証APIと候補データを維持して再試験した。

IAMシミュレーターで最終148判定が一致。条件付き書き込みと対象APIへの設定更新・Invokeは実試験でも成功した。CloudWatch REPORTは公開役6件とAPI30件。最大メモリは初回停止分を含め公開役1,288 MB、API 1,261 MB。無料枠適用前のLambda計算料概算は0.0086 USD未満。S3転送やログ等を含む実請求は未確定。専用Lambda・ロール・ロググループ各2、全版を含むS3バケット2、ECRリポジトリとイメージ3件を削除し、不在を確認した。

## AWS構成と承認範囲

前回の専用環境は撤去済み。新規構成は us-west-2 に候補用・模擬公開用の非公開S3を各1個（AES256、版管理、公開遮断）、専用ECR 1個、x86_64の公開Lambda（3,072 MB・300秒・一時1,024 MB・Python 3.14）とAPI Lambda（3,008 MB・180秒・一時512 MB・3.11）、専用実行ロール・ロググループ各2個を作る。ログ保持7日。URL・定期実行なし。APIには本番の秘密値を渡さない。専用アダプター api/benchmarks/toei_publication_invoke.py でHTTPS部分だけを同期Invokeへ差し替え、公開ハンドラとAPIのserver.handlerを実行する。公開URL、認証、実配信RTは本試験の対象外。

[前回の単価根拠](toei-gtfs-phase4c-review-2026-12-30.md)で公開10回×300秒×3 GBとAPI50回×30秒×約3 GBでも計算料は約0.23 USD。前回と同じS3 5 GB、ECR 2 GB、ログ1 GB程度を想定し1〜3 USD。5 USDに達する見込みで停止。計測回収後、最長7日以内に今回作成した専用リソースのみ撤去する。

構築側は専用S3の作成・設定・試験データと模擬承認の投入・全版撤去、ECR作成・認証・push・撤去、実行ロールの作成とインラインポリシー設定・照合・PassRole・撤去、専用Lambdaとロググループの作成・取得・手動Invoke・撤去を行う。実環境での承認権限は公開役から分離する。模擬承認記録を本番に転用しない。

## IAM実装

infra/toei_v3_iam.py は権限JSONの生成専用。--account、--source、--destination、--api、--publisher、--output で対象を明示する。--direct-probe は全名称が専用接頭辞の場合に限り検証APIのInvokeを追加する。生成済み権限を本番ロールに適用していない。

| 権限 | 公開Lambda | API Lambda |
|---|---|---|
| 候補S3 | staging manifestと7成果物を読む | なし |
| 公開先S3 | 指定キーの読込、出力先だけListBucket、成果物・manifestの新規PUT、既存stateのETag条件付きPUT | 7成果物、公開manifest、承認・検証記録の読込 |
| 承認・証跡 | PUTと削除を明示拒否 | 同左 |
| Lambda | 指定APIの設定取得・設定更新のみ。非本番直接試験時はInvokeを追加 | なし |
| ログ | 自関数のストリーム作成と記録 | 同左 |

[S3の条件付き書き込み](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes-enforce.html)に従い、成果物にはIf-None-Match、stateにはIf-Matchを使う。実行ロールにIAM操作、コード更新、削除の許可はない。UpdateFunctionConfiguration は環境変数以外も変更可能なため、対象ARNを固定し、公開処理でRevisionId・イメージSHA・環境変数の再照合も行う。

## CIと実行状況

- ci.yml にPython 3.11 / 3.14の公開・IAM検査を追加。読取専用、OIDC・クラウド認証なし。APIの依存に週次制約を適用。既存グラフのベースライン照合を維持し、tokyo_api_deploy.yml はv2の固定manifestかつnativeモード未指定時だけ通す。v3の稼働中に旧コード単独の更新は許可しない。v3の自動配備は有効化していない。
- 修正後のCI相当58件をネットワークなしのPython 3.11、3.14の両コンテナで実行し各58件成功。workflowのYAML読込と変更対象ジョブのBash構文検査成功。GitHub Actions上の実行は未実施。
- ローカルでは12月30日版で模擬IAM・S3・Lambdaを使用し公開ハンドラからMangumまでを確認。初回起動で端末側のAPP_CITYが仙台だったため停止し、検証プロセスだけtokyoを指定。publishedとunchangedの両試行で /healthz、/warmup、/route、/fare/apply、最終 /healthz が成功。実AWSのIAM評価や設定反映遅延の検証とは区別する。
- 東京・共通Python回帰は修正後の1,098件が全て成功した。原本は .automation/toei-gtfs-v3-aws-publication-2026-12-30/。regression-fixed.log、fixed-ci-*.log、workflow-check.log、local2/ がローカル記録。AWSは iam-*.json、invoke-*.json、interrupted-*.json、reconciled-*.json、release-*.json、external-*.json、reports-*.json、objects-*.json、cleanup.json に保全。

## 本番への残課題

本番v3切替は別承認。今回の試験は手動公開のみ。実際の承認者の分離、週次候補からの承認手順、実際のURL越しの起動・経路・運賃と実配信RT、配布済みアプリ、OSM表示と画像確認は残る。APIとstateは独立した更新なので、異常時は他の更新を止め、候補と旧世代を照合してから手動で復元する。本番の自動配備とv3への移行は有効にしていない。
