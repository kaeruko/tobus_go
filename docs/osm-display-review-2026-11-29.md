# 221baec の表示専用OSM徒歩ジオメトリ再確認

main の `221baeca272a46199db1fc26628196e5710db955` を基準にローカルで修正・検証した。本番デプロイ、コミット、pushは行っていない。既存の探索処理、本番 `api/data/app_data.pkl`、固定manifest、OSMコンパイラ・探索関数、AWS設定は変更していない。既存ステージ18ファイルは開始前のbinary diffと一致する。

## 表示の修正

| 指摘 | 原因と修正 | 検証 |
| --- | --- | --- |
| 乗車区間の線 | `routeGeometry == null` の従来表示まで灰色点線・未取得表示になっていた。従来の青い実線に復元し、徒歩取得状態の表示は型付き徒歩区間だけに限定した | 実際の `SegmentStopsPage` をbus / railでmount。全停留所の点列、青色、実線、徒歩未取得表示なしを確認 |
| 連結徒歩の経由点 | 連結済みsegmentの先頭・末尾だけで照会していた。元の全隣接ペア A→B、B→C…を照会する `getThrough` に変更した | サービスと地図widgetで照会ペア・描画座標・入力不変性を確認。A→Cの短絡照会なし |
| 取得失敗・接続不一致 | 途中の1区間でも未取得なら連結徒歩線全体を表示しない。前区間末尾と次区間先頭のOSM投影点が一致しない場合も未取得にする | 中間区間失敗・投影不一致・HTTP 503で直線補完なし。乗車区間の実線は維持 |
| 広域データの初回応答 | ロード時に54,433タイルをすべて展開していた。ファイル全体のSHA-256・JSON/base64検証を維持し、歩行レコード展開を既存の192件上限タイルキャッシュに遅延した | 未照会タイルを展開しないテスト、破損した照会タイルで503を返すテスト、変更前後のHTTP計測 |

経由点は検索結果の座標に対して既存15 m以内の地上路投影を使う。駅出口や原座標から投影点への接続線は推測しない。投影点を経由することを保証するもので、駅構内からの歩行可能性を保証するものではない。既存の端点別キャッシュと同時照会の集約を再利用する。検索結果オブジェクト、候補・順位・乗換・距離・時間を変更せず、確定後の地図用取得だけを行う。

型なし地図の呼出元（SegmentStopsPage、leader画面等）には従来の線を戻した。型付きバス・地下鉄の点列・色・実線、車両表示、マーカー、拡大地図の受け渡しは変更していない。今回の修正に検索・乗車ページ自体の変更はない。

## サービス範囲と生成入力

「東京」は現在の都営バス・都営地下鉄・東京メトロのサービス端点を意味する。都県境外の接続駅も含み、東京都行政区域全体や島しょ部の保証ではない。

- 11月27日の都営バス原本3,690乗り場と、SHA検証済み11月25日公開グラフの都営・メトロ334駅代表点から生成した。グラフは参照のみで、徒歩ネットワークを埋め込まない。
- 各端点の外接矩形に2,200 m相当の余白を設けた。西139.158922、南35.559078、東139.983445、北35.859711。表示用の1区間上限1,500 mは変更していない。
- 固定済みGeofabrik関東PBF（2026-11-24）を使用。既存 `compile_network` の歩行可能タグ・地上判定・方向性をそのまま使用し、`station_nodes={}`。新しい出口を追加しない。
- 専用Python 3.12.10 / osmium 4.3.2環境で生成した。API実行時にはosmium不要。旧APIへの書換え・フォールバックなし。

| 入力・成果物 | bytes | SHA-256 |
| --- | ---: | --- |
| `input/kanto-261124.osm.pbf` | 525,521,011 | `951b10f04f0405e9d8aa3148902716b2c066523c718fce1f970ea996ec59c4e4` |
| 11月27日BusstopPole JSON | 保全済み | `ac2606700e38145eb2b4ac5163c3bfaa179e73835580f66c9ded112d0b3343a0` |
| 11月25日公開グラフ（参照） | 保全済み | `074952198fe859eb32e8c455a2eaf54ae687a291fea14f2d78a59d47a86c8f86` |
| `baseline-network.json.gz` | 44,651,691（42.58 MiB） | `747819f74d8742201fb3b3e34ed6f53b5deac547b98baaf618e47d647ba3780d` |

54,433タイル、タイル圧縮部分44,084,938 bytes。生成66.22秒、JSON/gzip出力込み68.64秒。ビルドプロセスのピークRSSは2,471,006,208 bytes（2.30 GiB）。ビルドはオフラインで行い、Lambda内では実施しない。出力後に全54,433タイルの展開検証も別途実施（最終試行7.72秒）。ランタイムは検証済み成果物のSHAを固定して読む。

| 端点 | 範囲内 | 既存15 m条件で地上路に投影可能 | 未接続 |
| --- | ---: | ---: | ---: |
| 都営バス | 3,690 | 3,602 | 88 |
| 都営・メトロ駅代表点 | 334 | 308 | 26 |
| 合計 | 4,024 | 3,910（97.17%） | 114 |

範囲カバーと経路取得可能性は別である。投影可能でも目的地までの方向・地上路の連結を保証しない。未接続114端点のIDは `baseline-coverage.json` に保存した。駅代表点を最寄り出口へ置換したり、snap距離を拡大したりしていない。

## ローカルHTTP計測

Windows 11 / Python 3.12.10、loopback FastAPI。同じ成果物で、他のビルドやテストと並行しない別プロセス試行を変更前後各1回実行した。以下はLambdaの性能値ではない。OSファイルキャッシュの冷却はしていない。

新橋と新宿・渋谷・青梅・西端バス・足立・練馬・西船橋・和光市付近の実端点から選んだ16照会。初回1、残り15、全16再照会＋新橋30再照会＝キャッシュ46試行。初回以外にも同一ペアを含むため、15件は厳密なユニーク件数ではなく初回以降の選定ケース数。16ケースの応答はavailable 11件、no_ground_match 5件であり、未取得の高速応答も集計に含む。生の全サンプルを保存した。

| 指標 | 表示API単独 | 公開グラフを同一プロセスに読込 |
| --- | ---: | ---: |
| 修正前 初回1件 | 8,589.71 ms | 13,617.91 ms |
| 修正後 初回1件（ファイル検証・読込含む） | 454.73 ms | 517.11 ms |
| 修正後 残り15件 p50 / p95 | 21.47 / 47.31 ms | 26.60 / 143.52 ms |
| 修正後 キャッシュ46件 p50 / p95 | 0.76 / 15.83 ms | 0.71 / 15.73 ms |
| 修正後 RSS開始→照会後 | 61,837,312 → 157,970,432 bytes | 745,426,944 → 842,567,680 bytes |
| 修正後 ピークRSS | 271,228,928 bytes（258.66 MiB） | 954,392,576 bytes（910.18 MiB） |

同居試行はSHA検証済みグラフを保持したメモリ比較であり、本番起動や経路探索の負荷試験ではない。API起動・グラフ読込は初回HTTP値の計測前。JSONロードの一時メモリがあるので、圧縮ファイルサイズだけでLambdaメモリを決められない。既存4秒タイムアウトは変更しない。同時コールド照会、長時間高負荷、S3取得、LinuxでのCPU・メモリ・cold startは未検証。

最初の計測はFlutterテストと並行していたため、採用値は `*-isolated-before.runtime.json` と `*-isolated-after.runtime.json` のみ。初期計測も削除していない。計測コードのWindows HANDLE型指定エラーは修正後に再実行し、失敗ログも保存した。範囲算出スクリプトの初回余白差異も修正し、再生成した入力が元の範囲・全端点と完全一致することを確認した。

## 新橋・回帰検証

広域PBF版でも、以前の新橋XML版と4例の状態・座標列が完全一致した。入力OSMの版ハッシュは異なるため、応答JSONのversion文字列は異なる。

| 固定端点 | API・Flutter描画 |
| --- | --- |
| 新橋駅前737.1 → 737.5 | 16点の徒歩点線 |
| 新橋駅北口2034.1 → 新橋駅前737.5 | 39点の徒歩点線 |
| JR駅代表点 → 新橋駅前737.5 | no_walkable_connection、線なし・未取得表示 |
| OSM銀座口 → 新橋駅前737.1 | 3点の徒歩点線 |

- API回帰62件通過。東京の全選好・既存golden探索結果の全フィールド、表示APIが遅い間の検索応答、失敗時、ハッシュ不一致、遅延展開・破損タイルを検証。
- 実HTTP→本番Flutterサービス→GoogleMapポリラインの結合52件通過。連結経由点、HTTP失敗でも乗車線維持、選択変更後の古い応答排除、入力不変性・帰属表示を確認。
- 乗車ページ等の対象34件通過（上記と重複あり）。最終スタイル修正後にサービス・実SegmentStopsPageの8件を再実行して通過。
- 結合描画はプラットフォーム地図を決定的なPainterに置換している。画像4枚を保存し、線・日本語説明・OSM帰属表示を目視確認した。実機Google Mapsの外部タイル表示の確認ではない。
- ローカライズ再生成成功。生成された4言語の空行だけの差を保存して除き、生成コードはHEADと同一に維持。
- 変更対象6 Dartファイルの静的解析はerror 0 / warning 0 / info 5。Cupertino非推奨importがwidget・live test・旧preview test・新SegmentStops testに各1件、旧preview testのMaterial非推奨importが1件。SDK 3.50.1に起因するAPI移行は今回の対象外。
- 全体解析はerror 0 / warning 21 / info 185。対象外の未使用コード、null/dead code、過去benchmarkのテスト専用API参照等を含むため、全体が警告ゼロとは扱わない。全ログ保存。

## Lambdaへの独立配置案（未実施）

現在の `api/Dockerfile` はPython 3.11イメージ、`.dockerignore` は `data/` とbenchmarkを除外している。既存の本番グラフ配置とは別に表示成果物の配布を設計する必要がある。ビルド用Python 3.12/osmiumと実行環境を区別する。現在の環境・Dockerfile・固定値は変更しない。

| 方法 | 設計・判断 |
| --- | --- |
| 独立Lambda + イメージ内ファイル | 第一候補。`/opt/osm-display/<artifact-sha>/network.json.gz` 等の読取専用領域に検証済み44.7 MBファイルを同梱。既存のpath/SHA設定で参照できる。探索用グラフ・メモリ・CPU・cold startから分離し、表示エンドポイントだけを転送する。別途ルーティング・CORS・認証・監視の設計が必要 |
| 既存Lambdaのイメージ内ファイル | 配置自体は簡単だが、メモリが加算されCPU/GILも共有する。今回約910 MiBという同居ピークから、現設定の余裕を推測しない。Linux・実際の起動手順で計測してから判断 |
| 独立S3キー → `/tmp` | `osm-display/<artifact-sha>/network.json.gz` 等の固定キーから、実行環境ごとに一度取得しSHAを検証、一時名からatomic rename。途中失敗時は未取得。現在の表示ローダーにS3機能はなく、取得・排他・容量・ロール権限・失敗キャッシュの実装が別途必要。既存app_data用キーを流用しない |
| EFS | 共有できるがネットワーク/VPC等の運用が増える。今回のサイズでは最初に選ばない |

Lambdaイメージは読取専用ファイルシステムで動作できる必要があり、書込領域は `/tmp`。イメージ上限は全レイヤー合計の非圧縮10 GB、Linuxの単一アーキテクチャを対象とする。[AWS公式イメージ要件](https://docs.aws.amazon.com/lambda/latest/dg/images-create.html)。`/tmp` は実行環境ごとに独立し512〜10,240 MBで、S3案では既存ダウンロードと一時ファイルも含めた容量評価が必要。[AWS公式一時ストレージ仕様](https://docs.aws.amazon.com/lambda/latest/dg/configuration-ephemeral-storage.html)。

採用前に対象Linuxランタイム/アーキテクチャでSHA・schema互換性、cold/warm、同時照会、検索への影響、タイムアウト、メモリ余裕、配布失敗とロールバックを測る。データの版・SHA・ODbL/OSM帰属・生成手順を独立manifestに持たせ、検索用manifestや本番pklに混ぜない。OSM成果物を公開する場合は[OSM著作権・ライセンス案内](https://www.openstreetmap.org/copyright)に沿って帰属・データ提供方法を確認する。

## 再現・保全

原本・入力ハッシュ・計測・画像・失敗ログ・開始時ステージ差分・再開差分は `.automation/osm-display-review-2026-11-29/` に保全。大容量PBF/グラフ/仮想環境はGit対象にしない。報告・スクリプトに資格情報の値を転載していない。

再利用スクリプトは `api/benchmarks/osm_display_review_2026_11_29/`。以下はリポジトリ直下からの例。既存の証跡を上書きせず新しいdirectory/label/trialを使う。

```powershell
python -X utf8 api/benchmarks/osm_display_review_2026_11_29/prepare_coverage.py --directory .automation/osm-display-review-rerun
# 上記directory/input/へ表のPBFをコピーし、SHAを照合する
& .automation/osm-display-implementation-2026-11-29/osm-build-venv/Scripts/python.exe -X utf8 api/benchmarks/osm_display_review_2026_11_29/profile_network.py build --directory .automation/osm-display-review-rerun --label baseline
python -X utf8 api/benchmarks/osm_display_review_2026_11_29/profile_network.py coverage --directory .automation/osm-display-review-rerun --label baseline
python -X utf8 api/benchmarks/osm_display_review_2026_11_29/measure_runtime.py --directory .automation/osm-display-review-rerun --label baseline --trial fresh
python -X utf8 api/benchmarks/osm_display_review_2026_11_29/measure_runtime.py --directory .automation/osm-display-review-rerun --label baseline --trial fresh --with-transit
# 以下2本は今回保全したデータを使う（出力先が既存なら停止）
python -X utf8 api/benchmarks/osm_display_review_2026_11_29/prepare_integration.py --output-name fresh-integration
python -X utf8 api/benchmarks/osm_display_2026_11_29/run_flutter_integration.py --evidence .automation/osm-display-review-2026-11-29/fresh-integration
python -X utf8 api/benchmarks/osm_display_review_2026_11_29/summarize.py
```

`final-checks.json` にmain、既存ステージ18件の一致、保護ファイルSHA一致、入力再現一致、集計・成果物ハッシュを記録した。GitHub変数 `TOKYO_API_AUTO_DEPLOY` は読取再確認してfalse。AWSへのアクセス・本番データ/設定更新・デプロイは行っていない。
