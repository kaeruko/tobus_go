# 徒歩表示のタイムアウト調査・修正（2026-12-04）

main の開始点は `88a92772d3c3c65b0a8ea73570ed2acca813521e`。開始時の未コミット差分はなし。既存成果物を削除・移動せず、開始時差分・HEAD・全実測原本を `.automation/walk-timeout-2026-12-04/` に保全した。過去記録 `osm-remaining-station-geometry-trial-2026-12-01.md` STEP 67 とAWS読取結果から、12月2日に固定426施設版の反映が成功していることを確認した。本調査ではAWS変更・データ公開・ストア配布を行わない。

## 結論と採用した修正

タイムアウトの原因は、徒歩GETも `server.handler = Mangum(app)` の共通lifespanに入り、徒歩表示には不要なS3取得・交通グラフ・compiled GTFS初期化を待つこと。検索後のウォーム環境を並列徒歩3件が共有する保証はなく、追加2環境がコールド起動すると製品の10秒期限を超える。OSM計算だけ、通信だけが原因ではない。

`server.handler` は徒歩geometry/catalogの正確なGETパスだけを別のMangumアプリへ、lifespan開始前に振り分ける。このアプリには同じ都市分離、CORS、同じ徒歩エンドポイントを登録し、交通startupを登録しない。旧・新クライアントのネットワーク選択、固定SHA照合、503/422、不正都市拒否を維持する。その他のリクエストは従来の交通ハンドラーへそのまま渡す。`server.app` は従来のアプリとして維持するため、修正効果はLambdaの入口に対するもの。通常の `uvicorn server:app` だけではこの分離を検証できない。

Flutterは `unavailable` に変換する際に元の例外オブジェクトとStackTraceを `DisplayWalkLine` に保持し、developer.logにも渡す。getThrough、負のキャッシュ、controllerを通過しても診断を失わない。未取得区間のpointsはnullのまま。サーバーにはOSMサービス取得・geometry処理の個別時間とstatus・点数のログを追加した。

製品タイムアウト、15m snap、1,500m探索上限、経路計算・入口選択・検索・順位・運賃・距離・所要時間は変更しない。探索の早期終了などの別の最適化は採用しなかった。主要因は交通startupであり、共有ルーターを変更する必要がないため。

## 本番読取と時刻の注意

提示された11:53をJSTと解釈した02:48〜03:03 UTCのログは0件。一方、11:53 **UTC**（20:53 JST）のログに、同じ `start_time=11:53`・同じ目的地の検索、列車ID解決、その後の3並列に整合する記録がある。検索条件の時刻と実際の送信時刻を同一視しない。利用者ログのRequestIdが未提示のため、以下の2コールドRequestIdと個別区間の厳密な対応は断定しない。

- ウォーム側：Duration 1,661.77ms、Max Memory Used 2,093MiB。
- コールド側2件：Init Duration 1,254.45 / 1,341.55ms、Duration 11,205.91 / 12,341.35ms、合計12.460 / 13.683秒、Max Memory Used 1,996 / 2,003MiB。設定は3,008MiB。
- それぞれのログにS3取得、pickle/compiled GTFSロード、`Tokyo static data ready in 9.71s / 9.93s` がある。
- CloudWatchのConcurrentExecutions Maximumは20:53 JSTに3。該当コールド2件は別ログストリームで実行期間が重なる。読取対象の当日ログ3,286件にERROR/Traceback/Exceptionの記録はない。例外やメモリ不足による終了は観測していない。

原本：`cloudwatch-incident.json`、`cloudwatch-day.json`（AWS CLIのCP932原本）、`cloudwatch-selected.json`、`cloudwatch-concurrency.json`、`lambda-configuration.json`。運用ログ全体や識別子・資格情報をこの報告へ転載しない。

## 指定3区間の本番HTTP計測（修正前）

診断用HTTP期限は独立した60秒。製品の10秒は変更しない。能力ヘッダーは `nonblocking-v1`。応答body、HTTPヘッダー、RequestId、UTC開始終了、SHA-256を各試行で保存した。全9件HTTP 200。単独は他のリクエストがない状態で1件ずつ、逐次は3件を順に、並列は3件同時に発行。これらは本番ウォーム時の観測であり、コールド状態を強制していない。

| 区間 | 単独 秒 | 逐次 秒 | 3並列 秒 | JSON status / 点数 |
|---|---:|---:|---:|---|
| 出発地点→本所吾妻橋 | 0.585 | 0.511 | 0.508 | available / 7 |
| 東銀座→銀座四丁目 | 0.500 | 0.501 | 0.470 | available / 34 |
| 警視庁前→東京地方裁判所 | 0.495 | 0.497 | 0.525 | no_ground_match / 0 |

最初の追加計測では、HTTP 0.788 / 0.541 / 0.508秒に対し、RequestIdで照合したLambda Durationは0.262 / 0.006 / 0.008秒。差分約0.5秒はクライアント〜AWSの接続・TLS・通信・周辺処理を含み、純粋なネットワーク伝搬時間とは区別する。コールド時の約10秒の交通初期化とは規模が異なる。

原本：`production-baseline-all/`、初回の `production-before-network/`。初回はno_ground_matchを想定外として停止し原本を保全後、正当なnegative routing statusを計測値として受理する診断スクリプトに修正し、新ディレクトリへ全9件を再実行した。接続権限制約で停止した試行も `production-before/` に保存した。

## Dockerの修正前後比較

本番と同一の保存済みイメージを基礎に、変更した `server.py`、`app_factory.py`、`display_walk_routes.py` だけを上書きしたローカルイメージで比較。両者とも1.7 CPU、3,008MiB、network none、固定交通入力をreadonly mount。SHA検証済み入力でS3取得だけを置換し、外部Realtimeループを双方同様に無効化した。OSM artifactはイメージ内の同一バイトを使う。入力一覧・SHAは各 `conditions.json`、イメージ生成定義は `candidate-context/` にある。

実際の `server.handler` とMangumをHTTP API v2形式の同じ固定端点で呼ぶ。新プロセスによる単独コールド→同一端点ウォーム、同一環境で3区間逐次→再度3区間、3つの新コンテナを同時起動して各区間コールド→ウォームを実施した。これはHTTP接続時間を含まないLambdaハンドラー測定。S3通信を除外しているため本番の全遅延の再現やp95/p99の証明ではない。

| 区間 | 単独コールド 前→後 秒 | 3環境並列コールド 前→後 秒 | status / 点数 |
|---|---:|---:|---|
| 出発地点→本所吾妻橋 | 5.262 → 0.501 | 6.120 → 0.563 | available / 7 |
| 東銀座→銀座四丁目 | 4.899 → 0.507 | 6.224 → 0.663 | available / 34 |
| 警視庁前→東京地方裁判所 | 4.860 → 0.423 | 5.893 → 0.406 | no_ground_match / 0 |

上表はimportを除くhandler時間。最終候補のimportは単独0.937〜1.081秒、並列1.178〜1.193秒。修正前は交通初期化だけで単独4.018〜4.428秒、並列5.095〜5.133秒。修正後は交通startup呼出し0件。OSMサービスの初回ロードは約0.4秒、経路計算は約0.1〜0.2秒、negative snapは約0.0006秒。最終候補の逐次3件は0.468 / 0.090 / 0.002秒、再取得は約0.001秒、単独/並列ウォーム再取得は約0.002秒。OSMはローカルartifactであり外部OSMへの通信はない。最大RSSは約1,625,000KiBから約276,000KiBに低下した。

全18応答のJSON（経路点・順序・source version・offset・入口メタデータを含む）が修正前後で完全一致。検索は指定条件の5候補全体を比較し、生成step_idのみ除いて完全一致した。表示取得後の初回検索でも従来の交通startupが走り正常に応答する。

原本：`docker-before/`、初回修正検証 `docker-after/`、診断ログ有効化後の最終 `docker-after-final/`、`final-comparison.json`、`search-comparison/`。再利用スクリプトは `api/benchmarks/walk_timeout_2026_12_04/`。Docker起動時にエントリーポイント/交通入力不足で停止した2つの独立コンテナは削除せず、正常計測には使っていない。

## 残る表示欠落

3区間目の始点は地上線まで2.71mでsnap成功。終点は周辺100mの地上線走査でも最短38.178971751mで、既存15m規則を満たさない。`no_ground_match` はコールドタイムアウトとは別問題。本修正後も線は取得できない。端点変更・許容半径拡張・直線補間・未確認の施設入口割当ては行わない。固定OSM入力で正しい敷地内歩行路/入口が表現されているかの別途データレビューが必要。

## 検証と承認境界

- 関連Python回帰22件成功。HTTP API v1/v2で徒歩GETが交通lifespanを呼ばないこと、旧新版の選択、都市分離、422、検索等の既存ハンドラー委譲を検証。
- Python active全953件成功。最初のsandbox実行は既存CMS子プロセス終了権限テストで停止。元ログを残し、通常権限で同一suiteを実行して成功。
- Flutter関連59件成功、live test 1件は既定でskip。Flutter active全837件成功、同じlive test 1件skip。例外・元stack・API詳細・キャッシュ・getThrough・controller、経路非捏造を検証。
- CI相当の `flutter analyze --no-fatal-infos --no-fatal-warnings` はexit 0、既存info/warning計102件。変更した徒歩ファイルには指摘なし。既存flutter runが保持するWindowsバッチロックを避け、同じ3.47.9のflutter_tools.snapshotをDartで直接実行した。既存アプリを停止しなかった。
- Tokyo debug APKを `APP_CITY=tokyo`、`OSM_AUTO_STATION_ENTRANCES=true` でビルド成功。インストールや配布は行っていない。ビルドログとAPKの保存場所・SHA-256を原本ディレクトリへ保全する。
- GitHub CI起動のためのmainへのコミット・pushは、初回には自動承認審査で明示承認不足として拒否され未実行だった。その後、利用者がmainへのコミット・pushとGitHub CI実行を承認した。再開時に既存差分を保全し、前回検証済みソースとの一致を確認した。自動デプロイ変数falseを直前に再確認し、修正コミット `381ebad411505d2efae06f47fb99d3fb17e1f1fa` をmainへpushした。AWS変更・ストア配布は今回の承認に含まない。

## GitHub CI結果

[CI run 47334029375](https://github.com/kaeruko/tobus_go/actions/runs/47334029375) は上記修正コミットで全8ジョブ成功。

- Repository safety checks
- Python API tests（953件成功）
- Shared SearchCore v2（Python 3.11 / 3.12の2ジョブ）
- Windows shared-network probe
- Flutter analyze and Tokyo Android（analyze、全体テスト、debug APKビルド）
- Tokyo Windows release AAB（ビルド、広告ID権限・AdMob設定、pending plugin除外）
- Tokyo iOS build and isolation（simulatorビルド、識別子・プライバシー・ATS・Firebase設定）

WindowsビルドにはKotlin daemon/incremental cacheの例外出力が残るが、ビルドステップはexit 0、AAB生成と後続の検証も成功した。この調査ではビルド設定の変更やジョブ再実行を行っていない。ログを捨てず別件の調査材料として保全した。

[Tokyo API deploy run 47336666200](https://github.com/kaeruko/tobus_go/actions/runs/47336666200) およびdeployジョブはともに **skipped**。本番Lambdaのイメージ・更新日時・メモリ・タイムアウトを開始時記録と読取照合し、変更がないことを確認した。

原本は `.automation/walk-timeout-2026-12-04/ci-resume-20261204/`。再開時差分、ソース一致検証、コミット、自動デプロイ無効確認、CI全ジョブ結果、Python/Flutter/Android/iOS/Windows AABログ、deployスキップ記録、Lambda設定照合を保存した。以前の216成果物もSHA-256で不変を確認した。CI結果の後続コミットはこの報告の追記のみで、コードに変更がないため `[skip ci]` を指定する。

AWSへの反映後の実測、iOS/Androidで修正済みアプリとAPIを組み合わせた実機確認、ストア配布は未実施。実機での解消や本番性能を完了扱いにしない。本番環境の変更・ストア配布はこの結果の報告後、別途承認を受けて行う。
