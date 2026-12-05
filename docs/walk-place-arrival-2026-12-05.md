# 建物付近のWALK到達点による徒歩表示（2026-12-05）

追記：この報告後に別途承認を受け、本番反映と本番API接続アプリの表示確認を完了した。[本番反映記録](walk-place-arrival-production-2026-12-05.md)を参照。以下は本番反映前の実装・検証記録。

東京地方裁判所への最後の徒歩区間を、選択したGoogle PlaceのWALK到達点付近のOSM地上網まで表示する処理を実装した。入口や建物内までの経路が確認できたという扱いにはしない。実装コミットは `d4592e005ff4242637fb7783eee76b171dfe14f2`。本番Lambda・ストアへの新機能反映は未実施。

## 原因と採用した修正

昨日の性能改善はLambdaの交通データ初期化を徒歩表示から分離するものだった。裁判所代表点は地上網から約38.18m離れており、既存の15m接続条件では `no_ground_match` のまま。加えて、地点入力が選択したPlace IDを座標解決後に捨てていた。今回、この二つ目の表示上の問題を扱う。

- `PlaceField` の新しい選択コールバックからPlace IDを検索状態・検索リクエストのローカル情報・Candidateへ保持する。座標編集でIDを解除し、端点交換でIDも交換する。保存・再読込・保存経路の再検索でも保持する。旧コールバックは互換維持。
- `/route` の送信本文にはIDを追加せず、代表座標・検索条件を維持する。順位・運賃・距離・時間の算出は変更しない。
- 地図専用の `/display/walk-geometry` に任意の `start_place_id` / `end_place_id` を追加。既存の接続規則で解決できる地点・明示した確認済み駅はそのまま利用し、解決できないPlace端点だけをGoogle Place Detailsで取得する。
- field maskは `id,location,navigationPoints`。応答ID一致・代表点差5m以内・有限座標・WALKモードを検証する。異なるWALK候補が複数ある場合や候補欠落は `no_walk_arrival` として線を返さない。別POIやDRIVE点への置換はしない。
- 採用したWALK点は地上投影専用モードで経路を取得し、既存の15m条件を維持。施設ポリゴンから別入口へ接続する処理をこの点に流用しない。Google到達点からOSM投影点への線、建物代表点への線、入口・屋内の未確認線は追加しない。
- 応答の `place_arrivals` に出典・選択ID・代表点・WALK点・地上投影offset・未確認接続を明記する。Google到達点はOSM入口データへ取り込まない。アプリの経路キャッシュは既存の5分、未取得15秒を維持し、IDをキーへ含める。Google応答をサーバーへ永続保存しない。
- 地図の青い到達点マーカーは取得したOSM線の終端に置く。元の赤い目的地マーカーを維持し、「建物付近の屋外到達点まで／入口への接続は未確認／到達点：Google Maps」を説明する。コンパクト・拡大地図で同じ表示状態を共有する。
- Flutterの製品HTTP期限は10秒のまま。Google取得には別の3秒のhttpxネットワーク操作期限を設定し、自動リトライは行わない。例外・スタック保持を維持し、徒歩応答のstatus・点数・経過時間を診断ログへ追加した。

GoogleのWALKモード付きnavigationPointと建物入口は異なる。[公式仕様](https://developers.google.com/maps/documentation/places/web-service/reference/rest/v1/places#NavigationPoint) に沿って前者だけを使用した。複数候補の選択・公開入口の所属判定・屋内経路は引き続き対象外。

## 固定3区間の計測

元の3区間の代表座標と駅IDは変更していない。比較の「前」は同じ表示コードでPlace IDを送らない条件、「後」は裁判所区間へ選択済みPlace IDを追加する条件。ネットワークSHAは昨日と同じ `8cdeb7c65e88879b5e635167b67d710f94b2438fc5b7df199227d65f37dbea99`。

実Google APIを利用したローカルFastAPI試験の最終計測。coldはOSMサービスキャッシュを明示破棄した初回ロードであり、AWS LambdaのInit Durationを意味しない。秒数はTestClientを通した全処理時間。各条件の1試行であり、分位値や恒常的な応答時間を保証する統計ではない。

| 条件 | 出発→本所吾妻橋（前→後） | 東銀座→銀座四丁目（前→後） | 警視庁前→東京地裁（前→後） |
|---|---:|---:|---:|
| cold・単独 | 0.580 → 0.617秒 | 0.666 → 0.587秒 | 0.510 → 0.873秒 |
| warm・逐次 | 0.160 → 0.085秒 | 0.153 → 0.144秒 | 0.002 → 0.365秒 |
| cold・3件並列 | 1.257 → 1.251秒 | 1.170 → 1.188秒 | 1.171 → 1.505秒 |
| warm・3件並列 | 0.016 → 0.098秒 | 0.196 → 0.229秒 | 0.021 → 0.463秒 |
| status / 点数 | available / 7 → 同じ | available / 34 → 同じ | no_ground_match / 0 → available / 20 |

全24応答がHTTP 200。前2区間は4条件×2区間で応答JSON完全一致。裁判所のGoogle WALK点は地上網から約4.186mで、38.18mから投影許容範囲を広げた結果ではない。

Dockerでも検証済みLambdaイメージへ修正ソースを読取専用で重ね、1.7 CPU・3008MiB、単独cold/warm・逐次・3個の独立コンテナ並列を実施。全18応答がavailable、7/34/20点、交通データ起動0回。裁判所はcold handler 0.434秒、並列cold handler 0.481秒。ここでは外部ネットワークを無効にし、昨日のGoogle応答だけをHTTP fixtureとして使用しているため、Google実通信の性能値としては扱わない。各コンテナのimport時間・ロード時間・経路時間・最大RSSは原本へ保存した。

## Androidアプリでの確認

既存の `emulator-5554` は容量不足で更新できなかった。既存アプリを削除せず、ワークスペース内に独立した `emulator-5556` を作成。検証用profile APKでローカル徒歩APIに接続し、検索・autocomplete・details・駅ID解決のみ本番の読取APIへそのまま転送した。本番ソースや設定は変更していない。

2026-12-04 11:53、fewTransfers、都営バス＋都営地下鉄、本所吾妻橋駅候補と霞が関の東京地方裁判所候補を選択。検索本文は利用者提示の元JSONと一致した。最後の徒歩APIまで含め、以下の最終応答を保存した。

| 区間 | HTTP | status | 点数 | 検証サーバー処理時間 |
|---|---:|---|---:|---:|
| 出発→本所吾妻橋 | 200 | available | 7 | 1.525秒 |
| 東銀座→銀座四丁目 | 200 | available | 34 | 1.468秒 |
| 警視庁前→東京地方裁判所 | 200 | available | 20 | 1.821秒 |

青い点線が裁判所沿いの地上歩行網を通り、青い屋外到達点で止まること、建物内の赤い目的地への線がないことを実画面で確認。原寸スクリーンショットは `ui/51-court-visible/screen.png`。今回の成功試行では最後の徒歩応答も取得しており、徒歩タイムアウトは発生しなかった。iOS実機の新機能表示は今回未確認。

現在の本番にも元の3区間を単独・逐次・並列で計9回読取照会した。すべてHTTP 200、最長3.487秒。裁判所は0.475／0.514／0.481秒で `no_ground_match`、0点だった。この再照会では新しいタイムアウトは観測せず、本番で残る欠落が端点未解決であることを確認した。新しい到達点機能は本番未反映なので、ローカル成功と混同しない。原本は `production-current/`。

9件のRequest IDをCloudWatch REPORTへ照合。最初の1件はInit Duration 1236.00ms、Duration 1561.91msの実コールドスタート、最大メモリ361MiB。以後は同じ実行環境のwarm応答で、裁判所のDurationは5.52／3.73／3.71ms。9件とも交通データ起動は観測しなかった。原本は `production-current-cloudwatch.json`、`production-current-report.json`。並列HTTP発行が3つの独立したLambdaコールド環境で処理されたという主張はしない。

初期の失敗試行も保全した。端末のGoogle Playサービス更新によるアプリ終了はActivityManagerに記録されている。adb reverse解除による接続拒否、初期ローカルプロキシのPOST切断、UIアニメーション中の階層取得失敗も成功結果へ混ぜていない。検証サーバーは最終試行でh11・1リクエスト1接続とした。製品のHTTP設定や期限を変更した対処ではない。

## 検証と再現・原本

検索実応答を昨日の `deployment/after-search-new.json` と照合し、ランダム生成のstep_id以外は全候補・順序・運賃・距離・所要時間・geometryを含め完全一致。FlutterにもIDの保持・交換・解除、API本文不変、候補保存、最後の徒歩応答、出典不一致・未取得時の線の抑止、コンパクト／拡大地図のマーカーと点線のテストを追加した。

ローカルのAPI全958テスト成功。Flutter全841テスト成功・既定のlive試験1件skip、その後追加した地図テストを含む関連36テストも成功。Flutter analyzeは終了0、既存102件のinfo/warningを維持し、新規診断なし。最終コミットのGitHub CIは [run 47480044570](https://github.com/kaeruko/tobus_go/actions/runs/47480044570) で8ジョブすべて成功。API958、Flutter842成功・1skip、analyze102件、Android debugビルド、iOSビルドと分離確認、Windows release AABを含む。CIのAABは検証用署名であり、ストア配布はしていない。

原本は `.automation/walk-arrival-2026-12-05/`。`local-final/`、`docker-final/`、`native-close/`、`ui/`、各テストログ、`invariants.json`、APKとSHA-256を保存。昨日の封印済み成果物は更新していない。Googleキーは検証プロセスのメモリ内だけで扱い、原本・Gitへ出力していない。原本中の位置情報・Google応答はGitの固定OSM artifactへ転載しない。

最終一覧は `final-summary.json`、検証原本のSHA一覧は `sha256-manifest.json` に保存する。隔離AVDの再生成可能な実行時ファイルは同じ作業ディレクトリに保全するが、原本の封印一覧には含めない。検証端末とローカルサーバーは終了済み。昨日の封印済み242ファイルも再照合し、変更0件だった。`TOKYO_API_AUTO_DEPLOY=false` を確認してpushし、本番デプロイ [run 47481369566](https://github.com/kaeruko/tobus_go/actions/runs/47481369566) はskippedだった。

再計測は `api/benchmarks/walk_arrival_2026_12_05.py local --output NEW_DIR`、Dockerは `api/benchmarks/walk_arrival_docker_2026_12_05.py --image IMAGE --output NEW_DIR`。既存出力への上書きは拒否する。検証用APIサーバーは前者の `serve` モードを使用する。

承認対象のローカルLambdaイメージ `toeigo-walk-place-arrival-local:20261205` を準備済み。image IDは `sha256:608fdd94331dc668c5a71b7c9d66f26c37d0fd4a431f42b76e84eeea53d26344`。検証済みベースへ変更3ファイルだけをCOPYし、格納ソースと固定OSMネットワークのSHAを照合した。ソースマウントで上書きしない完成イメージでも、3区間×2回の実Lambda handler応答が7/34/20点でavailableだった。原本は `lambda-build/`、`lambda-image-source.json`、`baked-smoke/`。

本番反映時はこの修正を別途レビュー・承認後に反映し、同じ3区間でcold/warm/並列・最後の徒歩応答を再確認する。建物入口までの表示完成や全施設への一般化を今回の結果から主張しない。
