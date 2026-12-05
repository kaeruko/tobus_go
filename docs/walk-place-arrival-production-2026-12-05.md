# Google WALK到達点機能の本番反映（2026-12-05）

利用者の別途承認（「sure」）を受け、検証済みの到達点機能を本番Lambdaへ反映した。本番APIと、本番へ直接接続する修正済みAndroidアプリの両方で、警視庁前→東京地方裁判所付近の徒歩表示を確認した。入口・建物内への未確認経路は描いていない。ストア配布は行っていない。

## 反映したものと保全

- 製品コード：`d4592e005ff4242637fb7783eee76b171dfe14f2`。事前CI [47480044570](https://github.com/kaeruko/tobus_go/actions/runs/47480044570) の8ジョブ成功、API958・Flutter842成功/1skip、analyzeは既存102件。
- 承認対象の検証済みローカルイメージ：`sha256:608fdd94331dc668c5a71b7c9d66f26c37d0fd4a431f42b76e84eeea53d26344`。
- 本番の実行可能manifest：`sha256:cc42d4a237c29fcd96139445f429813b1f914fda0a3916f94995d3e246865b76`。Dockerのindex・実行manifest・configの対応を検証し、再ビルドせずに反映した。
- 直前のロールバック先：`sha256:bd390cebdb16e3a409f878bbfe953c726d15e86e5b63ce77ec8c23e79beca719`。更新前のRevisionIdを条件にコードだけを更新した。
- Memory 3008MiB、Lambda timeout 900秒、環境変数・Role・VPC・image設定等はハッシュ照合で不変。Flutterの徒歩HTTP期限10秒も不変。診断用HTTP期限30秒とは分離した。
- mainで作業し、既存の差分はなかった。前回の封印済み394ファイルを反映前に照合。既存の検証結果は上書きしていない。ECR認証は一時領域だけで使用し、環境変数値・認証値は保存しなかった。

## 同じ3区間の結果

元の座標・駅IDを維持し、裁判所区間にだけ選択済みPlace IDを追加。反映直後の最初の呼出しは3件並列とし、事前のウォームアップは行っていない。各条件の1試行であり、分位値の測定ではない。

| 区間 | 反映直後・cold並列 | warm単独 | warm逐次 | warm並列 | 反映後の結果 |
|---|---:|---:|---:|---:|---|
| 出発地点→本所吾妻橋 | 4.738秒 | 0.679秒 | 0.487秒 | 0.464秒 | available・7点 |
| 東銀座→銀座四丁目 | 4.761秒 | 0.497秒 | 0.496秒 | 0.492秒 | available・34点 |
| 警視庁前→東京地裁 | 4.401秒 | 0.746秒 | 0.615秒 | 0.721秒 | available・20点 |

反映前の裁判所区間はPlace IDを付けても `no_ground_match`・0点だった。反映後のPlace対応12応答はすべてHTTP 200・availableで製品期限10秒以内。到達点の出典・ID・未確認接続・15m以内の地上投影offsetを検証し、目的地代表座標への補完線がないことも検査した。

座標だけを送る旧方式は反映前後9応答が完全一致。既存の前2区間はPlace対応の6応答でも同一。新・旧capabilityの検索結果はランダムなstep_id以外、全候補・順序・運賃・距離・所要時間・geometryが完全一致し、駅カタログも一致した。Place IDのない旧クライアントの裁判所区間は引き続き `no_ground_match` となるため、新機能の利用には対応アプリと候補からの地点選択が必要。

## CloudWatchでの切り分け

反映前後39件を正確なRequest IDでREPORTへ結合。更新直後の3件はすべてInit Durationを持ち、別々の3ログストリームで処理され、START→REPORT区間の最大重複は3だった。反映後の徒歩呼出しに交通データ起動・例外はなかった。

| 区間 | Init Duration | Duration | Max Memory Used | OSMサービス取得 | 到達点解決 | 経路計算 |
|---|---:|---:|---:|---:|---:|---:|
| 出発→本所吾妻橋 | 2020.96ms | 1967.21ms | 361MiB | 1687.186ms | 0.006ms | 251.264ms |
| 東銀座→銀座四丁目 | 1893.65ms | 2107.54ms | 361MiB | 1662.313ms | 0.007ms | 415.192ms |
| 警視庁前→東京地裁 | 1718.11ms | 1920.86ms | 361MiB | 1585.705ms | 164.904ms | 140.839ms |

HTTP全体とInit+Durationとの差はそれぞれ約750／760／762ms。この差はクライアント・通信・Function URL入口等の残差であり、純粋な回線時間とは断定しない。裁判所のcold処理では主にOSM初回ロードが占め、Google取得を含む到達点解決は約165msだった。

## 本番APIへ直接接続したアプリ

既存の5554端末を維持し、隔離した5556端末でprofile APKをデータ保持更新した。`APP_CITY=tokyo`、`OSM_AUTO_STATION_ENTRANCES=true`、`API_BASE`を本番URLへ明示した検証ビルドを使用し、localhostやプロキシは介在させていない。

2026-12-04 11:53、fewTransfers、都営バス＋都営地下鉄、本所吾妻橋駅と霞が関の東京地方裁判所を選択。第1候補は到着12:32・徒歩445mのまま。コンパクト・拡大地図に屋外到達点と説明が表示され、裁判所付近の青い点線が屋外到達点で止まり、建物内の赤い目的地へ線が伸びないことを確認した。

実画面は `.automation/walk-arrival-production-2026-12-05/ui/28-production-court-visible/screen.png`。同じ操作時間帯のCloudWatchにもavailable・34/7/20点の3件が記録された。裁判所はwarmの到達点解決114.720ms・経路計算0.049msで、最後の応答まで確認した。検索中のUIアニメーションで階層取得に失敗した1回は、失敗ログ・画面を残し、再取得結果と区別した。

インストール済みAPKのSHA-256は `2eba88428b63f2f167c6e47d1c4dd0df4e8c7b35a3b0a3efbb73daa276bed125` で保全したAPKと一致。検証端末は終了済み。iOS実機の新機能表示とストア配布は未実施。

## 原本・再現

原本は `.automation/walk-arrival-production-2026-12-05/`。更新前状態・設定ハッシュ・manifest証明・RevisionId・更新結果・全HTTP応答・新旧検索/駅カタログは `deployment/`、39件の結合と例外・同時実行判定は `cloudwatch/`、アプリ呼出しは `native-cloudwatch.json` と `native-walking-phase-logs.json` に保存。APK・実画面・端末ログも同ディレクトリへ保全した。最終状態は `final-state.json`、要約は `final-summary.json`、検証原本の封印は `sha256-manifest.json`。

再実行用の `api/benchmarks/deploy_walk_arrival_2026_12_05.py` はprepare/deploy/validateを分離し、元のイメージ・RevisionId・設定・製品CI・ソース・封印済み証拠を検証する。既存試行への再突入は拒否し、失敗時にタイムアウト延長・経路の再試行・自動補完はしない。追加したガード4テストと従来のガード5テストが成功。読取のログ結合は `collect_walk_arrival_release_2026_12_05.py` を使用した。

建物入口・屋内への接続は未確認のままであり、この反映は屋外到達点付近までの表示を提供する。対応アプリで地点を候補から選び直して利用する。ストアへ配布する作業は今回の承認対象に含めていない。
