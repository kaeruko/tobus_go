# 都営バス GTFS v3 Phase 4c: 起動負荷計測と検証を維持した転送削減

2026-12-29 JST / main 基準 `5301227424df0fb0d4026e696c63f5b9b89d7140` / 非本番候補

## 判断

新しい明示モード `TOEI_GTFS_NATIVE_MODE=native-v3-staging-fast` を採用候補とする。S3からの起動時転送量を75.6%削減。ローカルの3回比較では起動解析中央値も短縮したが、ばらつきがありAWSでの起動SLAを保証できない。現時点で本番への切替は許可しない。

### 計測（実GTFS、疑似S3、各回新規プロセス）

| 項目 | Phase 4b旧コード | Phase 4c v1モード（共通検証最適化のみ） | Phase 4c fastモード |
|---|---:|---:|---:|
| ローカル起動プロファイル | 25.31秒（1回） | 17.74 / 18.51 / 18.54秒 | 16.32 / 19.87 / 12.69秒 |
| 中央値 | — | 18.51秒 | 16.32秒 |
| 取得バイト（manifest含む） | 約245MB | 244,663,079 | 59,692,614 |
| 取得ファイル数（manifest含む） | 8 | 8 | 6 |
| ピークRSS | 869.1MiB（1回） | 869.1–869.3MiB | 876.4–876.5MiB |

プロファイルは `load_native_stage` と `prepare_static_time_index` の合計であり、実際のLambdaの初期化時間ではない。旧コードの単発内訳ではcompiledの読込・hydration 17.11秒（うち意味検証6.12秒、重複フラグ検証+コピー1.51秒）、転送+ハッシュ3.99秒、再ハッシュ0.79秒、graph pickle 0.93秒、索引1.65秒。別々のfresh processでgzipストリーム直接pickle.load 9.446秒、gzipを先に展開しpickle.loads 3.213秒（展開込み）を観測した。測定条件で速度は変動するので6.23秒が必ず削減されるとは解釈しない。

Phase 4c fast modeで週次生成から疑似S3全成果物格納まで80.14秒。APIの実際の `setup_on_startup` は続けて16.03秒、同じプロセス（週次生成から通算）のピークRSS 1,421,556KiB。同じstageの別プロセスで実際のAPI起動を再実行したところ20.42秒、ピークRSS 906,032KiB。Phase 4bのAPI起動20.50秒とは少数比較なので採用判断は上記反復値と取得サイズに基づく。AWS上のメモリ、S3転送、cold/warm時間は未測定。

## 変更の設計

1. 旧本番デフォルト、既存 v1 staging manifest と `native-v3-staging` モードは維持。fast modeは `toei-gtfs-native-stage/v2` schema、明示したruntime contract、同じGTFS-RT試行照合方針を内包する。どちらのモードも別schemaを拒否し、失敗時の自動フォールバックを持たない。3設定は同一manifest世代で一括指定。
2. 週次の独立検証とarchive保全はPhase 4bと同じ。元ZIP、鉄道固定参照、compiled state、完成グラフ、alias、editorial、Exploreの全7ファイルをハッシュ検査。完全なトポロジ、鉄道と時刻表、alias、Explore再計算を比較。格納時はそれぞれ読み戻し検証、最後にstage manifestを書く。元ZIPと鉄道参照は格納済みであることを条件とする。
3. fast modeのAPI起動は実際に利用する5成果物（compiled state、completed graph、legacy alias、editorial bindings、Explore）だけを取得する。全5ファイルのサイズ・SHAを確認してからpickleを開く。private tempの同じファイルに重ねて同じハッシュ計算をする処理を削除。元ZIPと固定鉄道参照のSHAは引き続きmanifest/完成グラフで世代固定するが、**API起動時にその2ファイルを再取得して存在確認・ハッシュ照合はしない**。そのため格納後のarchive削除は起動では検出できない。IAMの削除禁止、ライフサイクル保持、別途archive監査を非本番AWSの条件にする。新規manifestは認証署名ではなく、信頼済み生成者と設定ピンへの依存。pickleは信頼された配備物のみを扱う。
4. `load_native_compiled_state_buffered` はgzipのCRCを含め展開完了を確認後、同じpickleをバッファから読込。展開上限は明示的に256MiB（今回実測の展開サイズ52,151,523 bytes、約49.7MiB）。上限超過や異常は元例外の情報を保持して停止し、ストリーム方式に切り替えない。週次生成側も同じbuffered readerで全件意味検証できることが刊行条件。既存本番v2とstage v1のstreaming readerは変えない。
5. 1,218,835 stop_time各行の診断文字列は異常時だけ構築、tuple flagsは厳密な同一判定を直接比較。v3全意味検証済みflagsのコピーで二重検証だけ廃止（v2は従来の独立検証維持）。stop_times・route・trip・service・timetable_index・boarding・入力メタデータ・件数の照合自体はすべて実施。既存fixture/AWS旧modeの戻り値や型・分単位・service date契約は変えない。索引は引き続き起動時に実際のrepositoryに対して構築。

## 実GTFSの機能検証

- 3,692標柱、150路線、63,295便、739パターン、6,383区間、20,804バス徒歩辺。鉄道668ノード、1,614辺、固定時刻表と一致。compiled state SHAもPhase 4bと完全一致。
- 12/28, 12/29, 12/30 の `2598-04`, `2589-03` の `/bus/next` はそれぞれ0, 6, 0便。 `/explore/content` GTFS/ODPT各27件、`/healthz` source SHA及びstage manifest SHA一致。
- stage再読込後に固定JST時計で `/route` を実行。HTTP 200、route 191、2598-04→2589-03、1乗車、trip `74502-2-81-301-0717` とPhase 3aの実データ経路と一致。
- 実記録GTFS-RT 360車両中318件受理、`/bus/location` 200。実際の現在時刻の運行や外部APIを確認したものではない。
- 286件の単体・回帰テスト成功。fast専用の8件で旧schema拒否、契約の書換え拒否、週次全7ファイル必須、runtime5ファイルのみ・全ハッシュ検査後に読込、全runtimeファイル改変と欠損、CRC破損、展開上限、完全意味検証と厳密source/counts、同一state/service dateを確認。前工程と同じ部分checkoutで実行できない4モジュール（production_health_probe、transit_adapters、tests.test_tokyo_walk_boarding_access依存）は対象外。全リポジトリでの最終回帰は未実施。

## 成果物と再現

stage manifest SHA: `1e38115e5273d3b34c20073cc1a8b8499cf5ef44a72fa9807203fa70d5e12dab`
- source: `8495f6e357e573cd401f35b8d2808ed5e028773ff1bf44a42154e62ccc746e06`
- completed graph: `d7e8343cfd27880bd901141c155bc91f99357ac5b29492a9979503bcd6e8de5e`
- compiled state: `82ac343b91ea602220a874908073efe417960806f59482b031cf7c71093b59e6`
- builder code SHA: `17b2a2c6f4a3afc09ef72ce2aeb86b894343b3c12a40499423d5b93e8bd6a737`

全参照およびobject keyは保存したmanifest内に記録。元ZIP/rail referenceはユーザー提供のPhase 4bと同じ正確なバイトを使い、ZIPには重複収録しない。作業原本 `.automation/toei-gtfs-native-startup-2026-12-29/`:
- `baseline-profile.json`、`pickle-experiment.log`、v1/fast profile各3回。
- `fast-e2e/weekly-report.json`、`fast-e2e/report.json`、`fast-e2e/weekly/release/manifest.json`、`fast-e2e.log`。
- `fast-route-replay/report.json`、`fast-route-replay/route-normal.json`、`fast-route-replay.log`。
- `regression.log`、`patch-validation.txt`。
- 再現器 `api/benchmarks/verify_toei_gtfs_native_stage.py --stage-mode native-v3-staging-fast`（--help参照）。同一格納世代を再生する際は `--resume-weekly` と `--resume-manifest-sha256` を指定。 `api/benchmarks/profile_toei_gtfs_native_startup.py --help` で個別のstageとmodeを指定しfresh processで起動負荷を測る。

## 次の判断

ローカル検証の延長より、非本番AWSで週次LambdaとAPI Lambdaを隔離して実際のS3転送・cold/warm起動・最大メモリ・一時ディスクを比較することを優先する。IAM、別bucket、ロール、3ピンと中断復旧、カレンダー、Flutter全版、OSM表示、Explore画像は未完。さらに短縮が必要な場合は完成グラフ圧縮や時刻下界索引の安全なmaterializationを比較するが、今回の目的（週次更新時のGTFS/ODPT不整合解消）と独立の最適化であり、数値が安定しなければ本番移行の妨げとしない。コミット・push・AWS操作・デプロイは未実施。
