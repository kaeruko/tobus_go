# 都営バス GTFS v3 Phase 4b: 週次生成・非本番API起動の統合

2026-12-29 JST / main 基準 `5301227424df0fb0d4026e696c63f5b9b89d7140`

## 結論

- 週次更新専用の staging Lambda ハンドラと API の明示的な staging 起動分岐を実装。公式GTFSから compiled state v3、物理標柱・停車順・徒歩辺・索引・Explore を生成し、同じ世代に固定する。鉄道と既存の検証済み鉄道徒歩辺は固定参照から維持する。
- production v2 のデフォルト動作、更新Lambdaハンドラ、state.json、AWS設定には手を加えていない。今回の成果物は本番公開を許可しない。専用ハンドラは現行ハンドラに置き換えない。
- RT は前工程で明示選択した `calendar-window-5-30-v1` のみ staging で利用する。従来と厳格日付指定の既定値は維持。RT失敗後はキャッシュを消去し、別方式・別世代のデータを自動で試さない。

## 契約と更新手順

1. `TOEI_GTFS_NATIVE_MODE=native-v3-staging` を必須とする。 `S3_GTFS_NATIVE_STAGING_BUCKET` と既存本番識別用の `S3_BUCKET_NAME` は両方必須で、異なる値でなければ停止する。IAMでは別途本番への書き込みとLambda設定変更を禁止する。環境変数の比較だけではIAM分離を保証しない。
2. 非本番の週次Lambdaに `toei_gtfs_stage_refresh.lambda_handler` を設定する（実際の設定は未実施）。`TOEI_STAGE_BUILDER_REVISION`、`TOEI_STAGE_BUILDER_CODE_SHA256` と3参照ハッシュを明示。ハッシュは**実際の配備パッケージ内**のPythonソース（tests, benchmarksを除く）を順序固定で計算する。依存パッケージを同階層に配備する場合はそれも計算対象。 `python -c "from toei_gtfs_stage_refresh import builder_code_sha256; print(builder_code_sha256())"` を同梱物に対して実行。
3. staging S3に固定レール参照 `deployments/prebuilt/<sha>/app_data.pkl`、固定alias・editorial JSONを既存の content-addressed key で保全。各ハッシュを検証し、公式ZIPを新規取得（条件付き304や別URLへのフォールバックはしない）。
4. コンパイル・完成グラフ/Explore作成、全trip/辺/鉄道時刻表・alias・Explore再計算比較、全7成果物のハッシュ照合後、staging S3へ格納。既存同一キーは実バイトが一致した場合のみ再利用。それ以外は失敗。新規書き込みは `IfNoneMatch="*"` と SHA-256 を指定し、格納後に読み戻し検証。競合・通信失敗は停止。
5. 最後に `gtfs/toei/staging/manifests/<sha>.json` を書く。schema `toei-gtfs-native-stage/v1` は引き続き blocked draft と RT policy を内包する。active pointer 更新なし、Lambda更新なし。週次処理成功時に3つの予定ピンを返すだけ。
6. 非本番API起動のみ、staging mode と3ピンを明示設定。すべてのファイルのハッシュ検証が終わってからコンパイル済みstateと完成グラフをデシリアライズし、埋め込み世代・alias・Exploreを検証。singletonのオブジェクト同一性を維持してv3へ明示移行する。時刻表索引を準備してから ready。healthz に source SHA と staging manifest SHA。別世代のRT行は503。未知モード、欠損・破損・異なるピンは起動失敗、旧方式に戻さない。

## 検証結果（ローカル隔離、実GTFSと実固定グラフ）

| 項目 | 結果 |
| --- | --- |
| 運行標柱 / 路線 / 便 | 3,692 / 150 / 63,295 |
| パターン / 区間 / バス徒歩辺 | 739 / 6,383 / 20,804 |
| 鉄道ノード / 辺 | 668 / 1,614、固定参照と一致 |
| 単体生成＋再読み込み検証 | 69.01 秒（初回の独立ビルド、AWS速度ではない） |
| 完成グラフ | 47,942,997 bytes |
| ローカル疑似S3のstage起動 | 20.50 秒（7ファイル転送/全SHA検査/compiled hydration/索引含む。以前の純pickle読込計測と直接比較不可） |
| `/bus/next` 水産仲卸棟・新豊洲駅前 | 各12/28=0、12/29=6、12/30=0 |
| `/explore/content` | 保存済みスナップショットから GTFS/ODPT 両方27件 |
| `/healthz` | HTTP 200、正しいsource SHA・stage manifest SHA |
| GTFS-RT記録再生 | 318/360件（88.3%）、`/bus/location` HTTP 200 |
| 回帰試験 | 278件成功（取得済みの25 test modules） |

全件discoverでは初回282テスト枠中7件が環境由来エラー。boto3未導入3件は指定版導入後成功。残り4モジュールは部分チェックアウトに `production_health_probe`、`transit_adapters`、`tests.test_tokyo_walk_boarding_access` がなく実行対象外。全リポジトリでのテスト完了を意味しない。単体試験でstage/旧draft/未知mode、SHA・ピン改変、欠損、既存キー破損、stage manifest最後、同一成果物再利用、旧起動経路不使用、RT stale無効化を検証した。

初回通し検証はテスト用ODPT token未設定で停止、次試行の週次生成/疑似S3格納・7ファイル読込・新設標柱HTTPは通過したが検証用TestClientでExploreルート登録を忘れ404。検証器のみ修正し、明示的な `--resume-weekly` + pinned manifest SHA でその**同じ成果物**に対し実際の `setup_on_startup(..., "lambda")` を再実行した。bi-modalの自動処理や別GTFSへのフォールバックではない。実際の週次処理時間は次試行で記録前にテストが停止したため不明、上表の69.01秒は独立初回計測。

## 保存済み世代と再現方法

- stage manifest: `bde033c7ce25b6c2c462f9effe87c3cd5dc8cde9146b52590ee7bdda056da6a3`
- source: `8495f6e357e573cd401f35b8d2808ed5e028773ff1bf44a42154e62ccc746e06`
- completed graph: `3d9f63a7c8e637d6eb94084bc209845545d81c842ede2ad3189120b2ab802d7a`
- exact stage artifact SHA/size and all object keys: `manifest.json`。元の candidate.zip, graph-before.pkl は既存提供物を使い、再配布しない。
- 証拠と原本: `.automation/toei-gtfs-native-stage-2026-12-29/` に build-report.json、regression-available.log、e2e-resume/report.json、初回失敗ログ、ステージmanifest、生成物を保存。ベンチマーク `api/benchmarks/verify_toei_gtfs_native_stage.py --help` で引数（対象5ファイルの各SHA、revision、output-dir）を確認。実RT pb はネット取得せず既存記録を指定。別実行でpickle SHAが変わることがあるため、既存manifestの再生は格納済み完成物の正確なバイトを使用する。
- 具体的な非本番設定の参照ハッシュ: `TOEI_STAGE_RAIL_REFERENCE_SHA256=ca84a9727f181c9cf0df481515d3bf533ff9126a04329584d0d4d918774132e2`、`TOEI_STAGE_LEGACY_ALIAS_SHA256=f36c59727a1f987740bf7e123bfd9c36efe2012f84f3234f8504a3fef3debddf`、`TOEI_STAGE_EDITORIAL_SHA256=4df16e6a36efb331443ab126d30b82f2901619d80d29807f836e4065495988ef`。

## 未実施・次工程

- 20.50秒の内訳計測とAWS実測（cold/warm、最大メモリ・一時ディスク容量・Lambda期間、S3アクセス/チェックサム、週次並行起動）。現行週次Lambda 2048MBの余裕は少ない。AWS非本番で十分な容量から測定し、適正化する。現状の起動は全7成果物をダウンロードするため、rail reference 176MBと元ZIP 8.5MBも含む。weekly buildでの全検証を証跡として、runtimeは必要な成果物だけ読込/検証する方式を比較する（検証を省くのではなく責務分離）。
- IAM・専用バケット・非本番Lambda・配備パッケージ・監視、状態更新中断時の手順、ステージ世代の3ピン切替と切戻しはAWS未試験。production state.jsonへのCASや設定一括変更の機構を今回は実装していない。
- OSM経路表示（候補新設標柱周辺10方向）、座標/改名確認、editorial画像の確認、配布済みFlutter実機・新設標柱終点の旧API互換、運行日付/時刻照合の長期間評価は未完。元draftを本番公開可へ変更していない。stageに限り明示的試行を許す。未知の新規標柱を理由にGTFS全体を拒否する旧問題は隔離検証で解消したが、運用上の解消は本番移行後に確認する。
- この作業はローカル差分・隔離検証のみ。コミット、push、本番/非本番AWS設定変更、デプロイはしていない。
