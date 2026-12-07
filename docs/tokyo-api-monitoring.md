# 都営でGO 本番API監視と障害対応

## 2026年12月8日の現状調査

本番のus-west-2でCloudWatch Alarms、ログメトリクスフィルター、Synthetics、EventBridgeルール、SNSトピック・購読を読み取り確認した。いずれも0件だった。Schedulerで稼働していたのは月曜04:00 JSTのGTFS更新だけで、APIへの定期リクエストや公開後の正常性確認は無かった。Function URLには `Url5xxCount` のメトリクスが登録されていたが、12月7日の対象時間帯は両方のディメンションでデータ点を取得できなかった。5xxが0件だったという意味ではない。AWSの設定・ログ原本は `.automation/api-monitoring-2026-12-08/` に保全した。

GitHub Actionsのデプロイはコード反映直後だけ `/healthz` を取得していた。週次のデータ切り替えはGitHub Actionsを通らない。Flutterの `/warmup` も利用者がアプリを操作した時だけリクエストする。利用が無い時間帯に監視リクエストを発生させる仕組みと、異常を通知する仕組みの両方が無かった。 [障害報告](gtfs-incident-2026-12-07.md) [12月8日の前回反映](gtfs-deployment-2026-12-08.md)

## 採用構成

- `/healthz` は全初期化が完了している時だけHTTP 200、`ok=true`、`status=ready` を返す。本番ではグラフとの双方向整合性検証を終えたcompiled GTFSのSHA-256も返す。起動中・失敗はHTTP 503と安全な状態名を返す。`/warmup` の `status`・`city` は従来どおりで、正常時に同じSHA-256を追加する。両ルートとも依存サービスを毎回問い合わせない。Lambdaの元の例外はログに残し、経路検索等のリクエストでは従来どおり失敗を伝える。
- GitHub Actionsは `/healthz` と `/warmup` のHTTP 200・ready、稼働SHA-256とLambda設定の一致を必須にする。Flutterのwarmup判定は引き続き `status=ready` を使用する。
- `infra/tokyo-api-monitoring.yaml` のSchedulerと256 MB Lambdaが、5分ごとに公開HTTPS `/healthz` を確認する。HTTP、JSONの契約、`loading_status`、実測応答時間を記録し、25秒を超える応答とタイムアウトを失敗にする。再試行で同じ枠に結果を水増ししない。直近3枠中2枠で失敗すると可用性アラームが発報する。データ欠測では可用性を復旧扱いにせず、別の欠測アラームで監視停止を通知する。
- Function URLの5xxは5分で3件以上が3枠中2枠なら、外形監視と同じ可用性アラームへ集約する。公開URLから正常に見える一部機能の障害も拾い、該当しない単発の5xxは診断に用いる。APIのLambda Errorsと起動例外のログメトリクスは、同一障害で追加メールを出さない診断用とする。 [Function URLのメトリクス](https://docs.aws.amazon.com/lambda/latest/dg/urls-monitoring.html) [CloudWatchの欠測評価](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/alarms-and-missing-data.html)
- 毎日05:30 JSTに、APIが読み込んだ版と現行manifestのSHA-256が一致することを確認してから、対応する旧または新ZIPのハッシュを検証する。`trips.txt`、`calendar.txt`、`calendar_dates.txt` から当日〜7日先に運行する実便数を計算し、0便の日、照合エラー、日次監視の欠測を通知する。名目上のcalendar終了日や月間の便数だけでは判定しない。
- 公開直後に更新Lambdaが外部から `/healthz`、`/warmup`、浅草雷門→平井七丁目（上23）のバス経路、`/fare/apply` を検査する。経路を返した環境のヘッダーを含め、すべての検索に使ったGTFSのSHA-256を照合する。所要時間10〜90分、都営交通無料乗車券適用後0円、同じGTFSの標準運賃210円を確認する。通常運賃は経路応答に設定されていないため、GTFSの上23の運賃表を別に検証する。標準運賃改定時は承認後に設定値も更新する。
- 公開後検査の成功記録はmanifestのSHA-256単位で保存する。公開後に失敗した版は記録が残らず、同じZIPや304で再実行された場合にも再検査する。判定に失敗したときはLambdaを失敗させ、稼働版やグラフの切り替えには明示的な判断を要する。
- GTFSの構造不一致は発生した週の結果として記録し、同週の再試行を連続拒否に加算しない。連続2週で追加通知する。週次処理が異常終了しログを残せなかった場合はLambda Errorsが同じ週次失敗アラームを駆動する。その後の検査成功で通常の復旧通知を送る。既存GTFSスタックの任意の直接SNSアラームは、重複を避けるため設定しない。

## 通知と対応

SNSは標準トピックにメール購読を設定する。購読先は承認時に確認したアドレスをNoEchoパラメータで指定し、受信者が確認リンクを承認してから通知を有効化する。GTFSの週次失敗・復旧と連続拒否のメールにはJST、概要、現行・候補SHA-256、更新Lambdaログ、手順書を含める。タイムアウトなど週次結果が残っていない場合は、現行manifestのSHA-256とログの場所を通知する。API・欠測・日次カレンダーはAWSの標準アラーム通知を使う。標準通知の時刻はUTCで、通知に記載のロググループと手順書からJSTの構造化ログを確認できる。監視停止の通知は監視Lambdaに依存せずCloudWatchが直接SNSへ送る。

| 通知 | 確認と対応 |
| --- | --- |
| API可用性 | Function URLの `/healthz` と `/warmup`、`Url5xxCount`、API起動例外を確認する。HTTP 503、502、タイムアウト、SHA-256不一致を区別し、同じ実行環境の最初の例外を追う。 |
| 監視欠測 | Schedulerの有効状態、Lambdaの実行エラー、IAMによる `PutMetricData`、メトリクスの時刻と名前空間を確認する。APIの状態は直接リクエストして確認する。 |
| GTFS拒否・更新失敗 | 更新ログと `gtfs/toei/rejected/` の候補・診断を確認する。現行・候補・グラフを照合する。公開後確認だけの失敗は検証記録とAPIの稼働SHA-256を確認する。S3とAPIのピンが不一致なら承認済みの復旧手順へ進む。 |
| 運行期限・連続拒否 | 直近の無便日、calendarの例外、新候補およびグラフ差分を確認する。次の無便日までにグラフとGTFSの承認済み組み合わせを準備する。 |
| 復旧 | 通知と両ヘルスURLを照合し、必要な場合は代表経路の運賃・所要時間と稼働SHA-256を確認する。 |

[GTFSの復旧手順](gtfs-refresh.md)

## 月額と検知時間の概算

30日、us-west-2相当のAWS公開単価、米ドル、無料枠と税を除外した概算。5分のprobeは8,640回/月。日次は30回/月。通常のprobeはAPIの軽いreadinessのみを呼び、代表経路・運賃チェックは週次更新後と検証未完了時に限る。

| 構成 | 概算月額 | 想定検知時間と負荷 |
| --- | ---: | --- |
| 採用 Scheduler＋Lambda・5分 | 約 $3〜4、すべてcoldの上限シナリオ約 $9〜10 | 継続失敗は通常10〜15分、監視欠測はCloudWatchの過去枠補完を含め最大25分程度を運用目安とする。AWSサービスの遅延に対する保証値ではない。約8,670 APIリクエスト/月。稼働中の同じLambdaの再利用を増やし得るが、cold起動の発生は保証できない。 |
| 同構成・10分 | 約 $3〜4、cold負荷の上限はほぼ半分 | 同じ判定なら通常20〜30分。月約4,350 APIリクエスト。メトリクス・アラームの固定費は同程度。 |
| CloudWatch Synthetics・5分 | Canariesだけで約 $10.37、他にLambda・ログ・メトリクス・S3 | 外形監視は柔軟だが、週次の公開版照合と運賃検査は別途必要。5分と同じリクエスト回数のほか、ブラウザ実行の費用を伴う場合がある。 |
| Route 53 HTTPS文字列検査 | AWS向け基本＋HTTPS＋文字列で約 $2.50、無料枠の条件やアラーム代は別 | 30秒間隔で複数地点から呼ぶ。JSON契約やGTFSハッシュの比較は別途必要。リクエスト数とwarm化への影響は5分の単一probeより大きい。 |

採用案の固定費はカスタムメトリクス5系列約$1.50、標準アラーム約$1.00（週次の数式で監視対象3つを含む）、複合アラーム約$0.50。通常のComputeはwarm時の軽い処理を前提とし、上限シナリオは現行3,008 MB APIの実測cold起動約13秒と256 MB probeが全枠で起きる仮定。Schedulerは公開無料枠内の想定。S3は日次に1 ZIPおよそ8 MBを読み、CloudWatchへの少量ログ・指標とSNSの状態遷移分を加算する。週次確認の最大HTTP時間は全ステップ合計75秒を目標に管理し、既存180秒のLambdaタイムアウトを維持する。隔離AWS実行で実測後に必要があれば調整する。 [CloudWatch](https://aws.amazon.com/cloudwatch/pricing/) [Lambda](https://aws.amazon.com/lambda/pricing/) [EventBridge Scheduler](https://aws.amazon.com/eventbridge/pricing/) [SNS](https://aws.amazon.com/sns/pricing/) [Route 53](https://aws.amazon.com/route53/pricing/)

週次更新の失敗・連続拒否は、その実行終了後に評価される5分枠とAWSの配信遅延を含め、おおむね5〜10分を目安とする。運行カレンダーの無便は次の日次実行まで最大24時間と評価時間、日次監視の欠測はCloudWatchの過去枠補完の影響を含む。単発失敗の再通知や週次失敗を無記録の時間帯に復旧扱いすることを避ける。

IAMはSchedulerの専用グループから監視Lambdaへのinvoke、監視Lambdaから専用名前空間へのメトリクス送信、現行manifest・ZIP・観測結果へのS3読み取り、専用SNSへのpublishに限る。GTFSアラームの状態変化だけをEventBridgeで転送する。更新Lambdaは既存のGTFSプレフィックスへの読み書きと公開用権限を使う。隔離環境のアラーム名・メトリクス名前空間・データバケットは本番と分ける。

## 検証と承認後の手順

- 本番と同じAPIイメージ・交通グラフ・旧GTFSを使うネットワークなしのDockerで、12月14日を指定して旧版のcold/warm起動と上23の公開後検査を実行した。SHA-256が一致し、所要62分、乗車券適用後0円、GTFSの普通運賃210円。12月14日〜21日は毎日運行便があり、12月14日は15,068便だった。
- ローカルHTTPで500、502、失敗状態の503、タイムアウト、誤ったステータス、リダイレクトを検証した。既存のGTFS不整合テスト、公開後検査失敗と記録なしの再確認、週をまたぐ連続拒否、無便日も確認した。テンプレートから抽出した閾値のモデルでは単発失敗で通知せず、持続障害・停止・復旧を区別した。障害・復旧メッセージがSNS SDKからローカル受信口へ届くことを確認した。
- テンプレートの読み取り検証とローカルのスキーマ検査を行った。実際のCloudWatch評価とSNSメール受信は、課金を伴う隔離AWS作成と購読先の承認後に確認する。今回のAWS本番操作は読み取りだけ。実際の受信が完了条件に残る。

再現コマンドは `api/benchmarks/verify_gtfs_monitoring_release.py` と `api/benchmarks/simulate_monitor_alarm_windows.py`。入力・ログ・構成調査・パッケージのチェックサムは `.automation/api-monitoring-2026-12-08/`。

1. 隔離AWSで作成の承認とメールアドレスを確認する。テスト用のURL・バケット・AlarmPrefixを用意し、`scripts/build_tokyo_monitor_package.py --output <保存先>/tokyo-api-monitor.zip` で作ったZIPを隔離S3へ保存する。`infra/tokyo-api-monitoring.yaml` を通知無効でデプロイし、メール購読の確認後に通知を有効にする。
2. 監視対象の隔離Lambdaで起動失敗、HTTP 500/502、タイムアウトを順に発生させる。閾値に満たない単発の失敗ではメールがないことを確認する。継続失敗、probe停止、復旧、GTFS拒否・更新Lambda失敗・運行期限で受信したメールとAlarm Historyを記録する。試験の故障は隔離Lambdaに限る。
3. 本番承認後は新しいreadiness契約を持つAPIを先に反映し、起動と現在のSHA-256を確認する。次に本番監視スタックを作り、購読と正常なメトリクスを確認する。最後に更新Lambda ZIPを作り直し、`MonitoringApiBaseUrl` と検査運賃を指定して公開後検査を有効にする。既存の旧GTFS、グラフ、週次スケジュールは維持する。期限に間に合わない場合も、作成や本番反映は承認後に行う。
