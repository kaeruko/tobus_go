# 都営GTFS Phase 4c 引き継ぎ検証と非本番AWS実施案

2026-12-30 JST。main の基準は `5301227424df0fb0d4026e696c63f5b9b89d7140`。新設標柱を含む12月27日版から、ローカルで週次生成とAPI起動に成功した。非本番AWSでの計測を提案する。本番は旧世代で稼働中。非本番の作成・撤去は承認待ち、本番移行は別承認とする。

## 受入と回帰

原本の基点は `.automation/toei-gtfs-handoff-2026-12-29/`。指定ZIPのSHA-256は `9daa941d017e1a455602248cbaf6c33b82522e970978dad0f50522c718743580`。全41項目のCRC、[設計書](toei-gtfs-design-2026-12-28.md)の一致、[週次・API契約](toei-gtfs-native-stage-2026-12-29.md)、[高速起動](toei-gtfs-native-startup-2026-12-29.md)、検証ログと差分を確認した。元ZIPと鉄道参照を含む7成果物のサイズとSHAを照合。未追跡の toei-rt.pb は実行前後のSHAが一致。既存変更との衝突なし。git apply --check 成功後に適用し、全49パスの適用直後のGitオブジェクトIDを照合した。preflight.json、applied.json、evidence/、stage-artifacts/ に保全。

| 回帰範囲 | 結果 | 原本 |
|---|---|---|
| Python 3.12.10 東京・共通128モジュール | 1,080成功。部分取得で欠けていた production_health_probe、transit_adapters、徒歩乗車試験を含む | python5.log |
| Flutter 3.47.9 東京・共通115ファイル | 854成功。ループバックHTTPの新橋4ケースを有効化。形状3件と非表示1件 | flutter-full/flutter.log、flutter-full/flutter-live-results.json |
| iOS版管理 | Ruby 17件とシェルの隔離Git永続化試験成功 | ruby.log、shell3.log |
| 保留中の仙台 | Flutter 31成功。Python 25モジュール193件中191成功、2エラー | flutter-supplement.log、python-pending-all.log、baseline-sendai2.log |

通常スイートは scripts/run_active_tests.py の選択と fail-fast を使用。WindowsのFlutterは --list の全対象を flutter.bat に渡した。追加の仙台試験は初回停止後、失敗範囲を特定するため別実行で全件集計した。Flutterは隔離コピーのみでタグ除外を解除。Pythonの test_sendai_app_factory の2件は基準コミットのソースだけでも APP_CITY=sendai の意図的な起動拒否で再現した。[保留方針](sendai-pending.md)に従い起動制限を維持した。退避済みChrome E2Eは専用SDK依存と仙台起動の復元が必要で未実施。配布済みアプリの実機検証は別途必要。

適用後の修正は以下の通り。

- 検証器2本のピーク計測をWindowsでは psutil の peak_wset で取得。Linuxの resource と同じKiBに換算。旧時刻表の試験用リポジトリに実際のv2キー生成を継承させた。
- 経路探索の降車制御変更で既存の静的時刻下限監査が停止した。旧経路では降車時間は常に数値、後続停留所列と索引キーも従来通り。v3では降車禁止時にその降車遷移を除き、降車条件の異なる便を同一視しない。レビューした探索本体、東京統合、時刻表の3つのASTハッシュを更新し、旧証明がv3フラグまたは別schemaを拒否する検査とテストを追加した。v3への証明の拡張は未実施。
- 徒歩表示の実HTTPテストで、通知後の再描画を待ち、テストの接続プールのアイドルタイマーを無効化。描画前の空表示、座標列、帰属表示の検査を維持し、応答エラーと状態も検査した。

## 実データでの確認

v3/report.json と graph/report.json で生CSVに対し1,218,835停車、63,295便、6,383路線別有向区間、20,804徒歩辺が一致した。3,692標柱、150路線、739パターン。鉄道668ノード、1,614辺、検証済み徒歩8辺と鉄道時刻表を確認。compiledのSHAは提供版と一致。完成グラフとmanifestはビルダーのソースを含むため、各実行で生成した世代に固定した。

fast-local/report.json、standard-local/report.json と提供された記録を比較。2598-04 と 2589-03 の12月28・29・30日は各0・6・0便。固定時計で路線191、便74502-2-81-301-0717、乗車1回、HTTP 200。Exploreは旧IDとGTFSで各27件。記録RTは318/360件、位置APIは200。残りは提供調査で便ID不一致40件と追加便2件。車両位置をバス遅延に換算しない。実運行での精度は未確定。

| ローカル疑似S3 | 週次1回 | 起動時取得 | 別プロセス3回の読込・索引中央値 | 最大ピークKiB |
|---|---:|---:|---:|---:|
| native-v3-staging | 21.96秒 | 244,663,079 B | 4.259秒 | 830,880 |
| native-v3-staging-fast | 22.30秒 | 59,692,614 B | 4.110秒 | 830,348 |

原本は verified.json、standard-profile-*.json、fast-profile-*.json、e2e-args.json。Windowsで他試験と並行実行。取得量は75.6%減、中央値の差は約3.5%。提供値18.51秒と16.32秒は別環境の参考値。AWSでの性能採否は保留する。fastはmanifestと実行用5ファイルを全件検証後に復元する。格納後の元ZIP・鉄道参照の消失を起動時には検出できないため、独立監査を必須とする。

## AWS読み取り結果

12月29日JST、us-west-2。aws-0.json〜aws-3.json、aws-sanitized.json、aws-weekly.json を参照。週次は月曜04時JST有効、配信再試行上限2、予約同時実行1。Python 3.14 x86_64、2,048 MB、180秒、一時512 MB、gtfs_refresh_compiled.lambda_handler。直近の拒否ログは3件、2598-04とODPTが記録された。REPORTは34.63〜36.99秒、最大1,626 MB。APIはx86_64イメージ、3,008 MB、900秒、一時512 MB。両関数ともnativeモード未設定。APIのデータSHAはcurrent.zipと一致し、stateの更新時刻は12月21日04:00:46 JST。S3のバージョニング照会はStatus未設定。旧版復元は固定キーと原本保全を前提にする。

週次ロールにはGTFS配下の読書き、prebuilt読取、API設定変更がある。完成グラフ書込、prebuiltの対象キーを指定したList権限が新処理に必要。既存ロールは流用しない。API側の実効権限は隔離先でオブジェクト単位に確認する。

## 承認対象の構成・費用・権限

検証期間は最大7日を想定。us-west-2に非公開の専用S3バケット1個、専用ECRリポジトリ1個、週次とAPIのLambda各1、実行ロール各1、専用ロググループ各1を作る。手動同期Invokeのみで公開URL、定期実行、常時起動は設けない。計測原本を回収後、今回新設したリソースとその中の検証用データだけを撤去する。

- 週次は toei_gtfs_stage_refresh.lambda_handler、x86_64、3,072 MB・300秒・一時1,024 MBから開始。余裕を測って2,048 MB・180秒・512 MBも評価。APIは3,008 MB・900秒・512 MB。専用イメージで依存版を固定し、Python 3.14生成物をAPI側のPython 3.11で読めるかを先に検査する。配備物の実コードSHAと固定参照3件を計算して設定する。
- 週次の実行ロールは専用バケットの gtfs/toei/ と deployments/prebuilt/ に限定した s3:ListBucket、s3:GetObject。出力先の versions、compiled/v3、native/explore_snapshot、staging/manifests、完成グラフのみに条件付き s3:PutObject。鉄道基礎キーの書込と実行ロールの削除を拒否。APIは検証対象の s3:GetObject のみ。両者に各自の logs:CreateLogStream、logs:PutLogEvents。両者から本番へのアクセスとLambda構成変更を禁止。ODPT認証値は承認済みの保管先から注入し、ログ出力を禁止する。
- 構築担当は専用範囲でS3の作成・公開遮断・暗号化・版管理・ポリシー・検証物の投入と撤去、ECR認証・作成・push・取得・削除、IAMロール作成・インラインポリシー・LambdaへのPassRole・撤去、Lambdaの作成・取得・コードと設定更新・バージョン発行・呼出・削除、ロググループ作成・保持設定・取得・削除、CloudWatch指標参照を要する。本番変更権限を付けない。

AWS Price Listのオレゴン単価を aws-prices-services.json に保存。無料枠を除外し、週次20回×120秒×3 GB、APIは2モード合計cold 60回×30秒、warm 200回×2秒、障害試験40回×30秒を3,008 MBで試算。計算約0.29 USD、S3 5 GBとECR 2 GBを7日で約0.07 USD、ログ1 GB約0.50 USD、PUT/LIST 2千件・GET 1万件とInvoke約0.014 USD。合計約0.88 USDに一時領域、ログ保管、再測定分を見込み、**1〜3 USD、5 USDに達する見込みで中断して再承認**。消費税・外部通信等で変動する。上限は運用上の停止基準。料金表は [Lambda](https://aws.amazon.com/lambda/pricing/)、[S3](https://aws.amazon.com/s3/pricing/)、[ECR](https://aws.amazon.com/ecr/pricing/)、[CloudWatch](https://aws.amazon.com/cloudwatch/pricing/)。

## 非本番での判定手順

1. 固定参照と各SHA、専用バケット名、本番識別名の相違、IAMの拒否を確認。12月27日版は隔離した入力で再生し、公式の最新ZIP取得も別に実施。全7件を再読込し、最後にmanifestが書かれること、結果が staged_only であることを確認する。週次ごとに実行時間・最大メモリ・一時領域ピーク・S3読み書き量を記録。最大使用率は時間、メモリ、ディスクとも80%以内を目安とする。
2. APIはモードと S3_GTFS_STATE_KEY、S3_PREBUILT_KEY、GTFS_DATA_VERSION をRevisionId付きで一括指定する。各モードでcold 30回以上、warm 100回以上。初期化ログと実行環境IDで区別し、REPORTのInit・Duration・最大メモリ、初回readyまで、代表検索p50/p95、取得件数とバイト数、/tmpのピークを記録。fast採用目標はcold p95が20%以上短縮、warm p95の悪化5%以内。未達時は性能採用を保留する。
3. 故障用コピーで各ピン混在、別schema、欠損、改変、CRC、展開上限、同一キー競合、途中停止と再試行を検証。破損時はready前に停止し旧経路への自動切替ゼロ。元ZIP・鉄道参照は切替前と検証終了時にも独立照合し、欠損時は公開を停止。旧3ピンと対応イメージへの手動復元を実演する。
4. 新設2件と廃止・移設・改名・親変更・終点・ID再利用の合成ケースを検証。生CSV照合、旧索引の消失、駅間・バス徒歩、鉄道時刻表、曜日境界、通常運賃・パス、探索3目的を比較する。市場の未解決OSM表示10方向は別途現地根拠と照合する。
5. 記録RTと実配信を区別し、日付境界・観測窓・別世代・障害後のキャッシュ消去を確認。Explore旧新ID、編集保留、画像方向、欠損時の停止を検証。配布済みAndroid・iOSの版ごとに保存履歴、お気に入り、日英名、旧ODPT時刻表、未対応終点の400、地図、位置、運賃を隔離接続または記録再生で確認。接続できない版は未検証として残す。
6. 合格後に実測と復元結果から本番手順を確定する。既存CIの固定グラフ照合、週次公開処理、stateの条件付き更新、監視、世代切替中断時の復旧が本番移行前の課題。現行の非本番ハンドラは本番公開処理を持たない。
