# 都営でGO iOSの10月7日レビューと経路検索の調査

調査日 2026-12-11。対象は日本のApp Storeにある東京版 `jp.cloxs.go.tokyo`。現行コードの `5c1cd52fcfcc3774b6c38f593596088b591b37bc` はローカルとGitHubの `main` で一致した。アプリ・APIの製品コード、AWS設定、デプロイ、ストア配布物に変更は加えていない。

## 確認結果

- 該当レビューのApple公開RSSはバージョン **1.0.17**、更新時刻 `2026-10-07T15:25:33+09:00` を記録している。対応するCIの成功ビルドは **1.0.17 (161)、`90c2b8aced1be0146addee5416393fca3349f168`**。同日には **1.0.21** が公開されており、GitHub上の成功ビルドは **1.0.21 (169)、`c884b86e64db4d82a8f8dcc72dfaacf227117371`**。Appleの公開履歴には公開時刻と内部ビルド番号がない。App Store Connectの採用ビルドと配布IPAは未照合。 [App Storeのバージョン履歴](https://apps.apple.com/jp/app/%E9%83%BD%E5%96%B6%E3%81%A7go/id6804165349?platform=watch) · [Appleの公開レビューRSS](https://itunes.apple.com/jp/rss/customerreviews/id=6804165349/sortBy=mostRecent/json) · [1.0.17のiOSビルド](https://github.com/kaeruko/tobus_go/actions/runs/37296684159/job/111724130437) · [1.0.21のiOSビルド](https://github.com/kaeruko/tobus_go/actions/runs/37556697102/job/112584492821)
- **現行で再現した無反応**。地名を入力しただけで候補を確定せず、「検索」を押すと `/route` が送信されず、ボタンを押したことに対する新しい案内も出ない。すでに画面下には「出発と到着を選択」がある。候補0件でも同じ状態になる。1.0.17と1.0.21のコードにも未確定地点を理由に終了する分岐がある。レビュー投稿者の操作は不明。
- **既に修正された関連不具合**。1.0.17には初期検索で画面と異なる優先度を送り、探索上限に達しやすい条件があった。一時的なwarmup失敗をプロセス内で保持し、以降のAutocompleteを妨げる問題もあった。どちらもソース上で修正済み。1.0.17のPlaces Details二重照合と、カーソル操作時に座標がクリアされる経路も現行で解消済み。
- **当時の本番**。10月7日JSTの東京APIは686件のFunction URLリクエストを受け、HTTP 4xxが95件、5xxが6件。東京経路エンジンに入った呼び出しは128件で、うち1件に `/route` 内のASGI例外が残る。検索のアクセスログと個別HTTPステータスは保存されたログから集計できず、レビューとの対応も確認できない。

## 配布版とソースの照合

| App Store日本の公開日 | バージョン | CIで確認できたビルドとソース |
| --- | --- | --- |
| 2026-10-05 | 1.0.17。レビューRSSに記録 | 161、`90c2b8a`。10月5日20:07:55 JSTにアップロード成功 |
| 2026-10-07 | 1.0.21。10月7日公開 | 169、`c884b86`。10月7日10:40:43 JSTにアップロード成功 |
| 2026-10-09 | 1.0.22、1.0.23 | 公開日の確認のみ |

`b84b953`（`1.0.17+36`）と `ba3d057`（`1.0.21+36`）はCIがバージョンを記録したコミット。ソースは各ビルドのcheckoutログで照合した。両runにダウンロード可能なartifactは見つからなかった。同日の `1.0.21` 公開とレビューRSS更新の時刻順、投稿者のアップデート状況は公開履歴からは分からない。 [1.0.17のビルド元](https://github.com/kaeruko/tobus_go/commit/90c2b8aced1be0146addee5416393fca3349f168) · [1.0.21のビルド元](https://github.com/kaeruko/tobus_go/commit/c884b86e64db4d82a8f8dcc72dfaacf227117371)

## 入力から結果まで

1. `PlaceField` は入力を表示値として保持し、`onChanged('', text)` で経路用座標をクリアする。空文字とIME変換中はAutocompleteを呼ばない。確定後500ms経過すると、`/warmup` を待って `/autocomplete` を呼ぶ。空リストでは候補欄が閉じ、専用の「候補なし」案内は出ない。HTTPエラーや不正レスポンスは入力欄に表示する。 [place_field.dart](../../lib/widgets/place_field.dart#L263) · [api_client.dart](../../lib/core/api_client.dart#L121)
2. 候補を選ぶと `/details` の有限かつ範囲内の緯度経度を読み、座標・表示名・Place IDをProviderへ渡す。片方だけ確定した段階では検索を待ち、両端が確定すると自動検索する。再編集で以前の座標をクリアし、世代番号で古い応答の反映を防ぐ。 [place_field.dart](../../lib/widgets/place_field.dart#L129) · [候補確定処理](../../lib/widgets/place_field.dart#L349) · [home_page.dart](../../lib/pages/home_page.dart#L405) · [route_search_provider.dart](../../lib/providers/route_search_provider.dart#L218)
3. 手動の「検索」は地点未確定でも押せる。Providerは出発地・到着地が空、または交通機関が空なら、通信前に結果・エラーをクリアして終了する。現行の東京UIでは交通機関を全解除した場合、ボタンを無効にして選択を促す。1.0.17/1.0.21の交通機関は `busOnly` の二択で、未選択という状態がない。 [home_page.dart](../../lib/pages/home_page.dart#L523) · [検索ボタン](../../lib/pages/home_page.dart#L581) · [triggerSearch](../../lib/providers/route_search_provider.dart#L343) · [1.0.17のProvider](https://github.com/kaeruko/tobus_go/blob/90c2b8aced1be0146addee5416393fca3349f168/lib/providers/route_search_provider.dart#L218)
4. 検索できる場合は座標をパースして `POST /route` を送信する。東京の鉄道候補には `POST /train/resolve-route-identities` が続く。各POSTのクライアント期限は60秒。取得成功時は候補カードか0件の案内を表示する。非200・パース失敗・タイムアウトではエラーを表示し、ユーザー操作で再試行する。計算中やエラー等の表示はフォームの下にある。 [route_search_service.dart](../../lib/services/route_search_service.dart#L118) · [api_client.dart](../../lib/core/api_client.dart#L181) · [結果表示](../../lib/pages/home_page.dart#L634) · [RouteSearchErrorNotice](../../lib/widgets/route_search_error_notice.dart)
5. 現在地はボタンからのみ明示取得する。位置サービス無効、権限拒否・恒久拒否、取得時の例外はダイアログへ進む。GPSが待ち続けた場合は、現行ヘルパーに明示期限がなく、ボタン操作側にも取得中の表示がない。地点の候補確定による検索にGPS権限は必要ない。 [現在地の画面処理](../../lib/pages/home_page.dart#L95) · [effective_location_provider.dart](../../lib/providers/effective_location_provider.dart) · [location_helper.dart](../../lib/utils/location_helper.dart)

## 現行の再現検証

Windows上のFlutter 3.47.9で `APP_CITY=tokyo` を指定。検索画面を実際に描画し、HTTPはfixtureを返す `MockClient` に差し替えた。GPSの例外はProviderに注入し、テスト対象外のグループおでかけ機能を無効にした。キーボードは画面下のinsetとIME入力値で模擬した。既存テスト104件と調査用ウィジェット検証14件が通過した。本調査でiOS実機は操作しておらず、現行の正常系については開発者の実機確認も別途ある。

| 条件と操作 | 結果 |
| --- | --- |
| 出発地に「押上」と入力し、候補をタップせずに「検索」 | 文字列は欄に残る。座標は空。検索ボタンは押せるが新しい案内と進捗表示はなく、`/details` と `/route` は0件 |
| 一方だけ地点を確定して検索 | 既存Providerテストで、サービス呼び出し0、`hasSearched=false`、`isLoading=false`、`errorMessage=null` |
| Autocompleteが0件、503、未応答 | 0件は専用表示なし、503は入力欄にエラー。未応答は仮想61秒経過後もインジケーターが残り、検索できない。〈warmup・Autocomplete・Details〉のGETはいずれも明示期限なし |
| 日本語IME相当の変換途中と確定後 | 変換中は0件、確定後500msでAutocompleteが1件 |
| 候補をタップし、Detailsの座標を欠損させる | 入力欄に座標取得エラー、座標は未確定、`/route` は0件 |
| 押上・浅草の2候補を順に選ぶ | 期待する座標を保持。片方では検索せず、両端確定後に自動で `/route` を1件送信しカードを表示。既存テストはカーソル移動のみで座標を失わないことも検証 |
| GPSサービス無効、または権限拒否に相当する例外 | 「現在地を取得できませんでした」のダイアログ。出発地は未確定、`/route` は0件 |
| 東京の交通機関をすべて解除 | 検索ボタンは無効。「利用する交通機関を1つ以上選択してください。」を表示 |
| `/route` が200で0件、503、未応答 | 0件は「経路が見つかりませんでした」。503とクライアントの60秒タイムアウトは「経路を検索できませんでした」。390×844論理pxのテストでは描画例外なし |
| 375×667論理px、キーボードinset 270、候補リストあり | 最初にボタンは画面外。スクロール後はタップできる。手動検索ではキーボードが開いたまま。800×600の既定テスト画面では503時にエラー領域が下へ23pxオーバーフローした。実機への影響は未検証 |
| 現行API、出発地点から最寄りまで80mで日付境界をまたぐ | OSM探索ネットワークを載せない合成グラフのローカルHTTP検証。23:58出発は200、23:59出発は歩行1分で内部時刻が24:00となり500。例外は `ValueError: hour must be in 0..23`。経路候補の生成だけを空結果に差し替えた |

`test/route_search_incomplete_input_test.dart` は片側未確定でエラーを出さない契約を1.0.17から固定している。現行の5ケースは、片側のみ、地点名の引き渡し、地点入れ替え、編集時のエラー消去、古い応答の破棄を確認する。手動ボタンと自動検索の区別はテスト対象外なので、今回の画面検証で補った。 [既存テスト](../../test/route_search_incomplete_input_test.dart) · [1.0.17の既存テスト](https://github.com/kaeruko/tobus_go/blob/90c2b8aced1be0146addee5416393fca3349f168/test/route_search_incomplete_input_test.dart#L35)

iOSの1.0.17と現行に `NSLocationWhenInUseUsageDescription`、ローカル向けのATS例外、iOS 15.0のターゲットを確認した。1.0.17のCIは本番向けHTTPSと東京schemeを確認している。検索優先度のセグメントが幅0で描画される既知不具合の対策 `2a1fe6e` は1.0.17までに入っていた。当時の端末モデル、OS、Appleのキーボード、文字拡大、接続経路、権限、当時のランタイム設定ファイルの内容は未確認。 [1.0.17のInfo.plist](https://github.com/kaeruko/tobus_go/blob/90c2b8aced1be0146addee5416393fca3349f168/ios/Runner/Info.plist#L38) · [現行のInfo.plist](../../ios/Runner/Info.plist#L257) · [幅0対策](https://github.com/kaeruko/tobus_go/commit/2a1fe6e01414a8ec879ed0dbfbd28503d48a1cb8)

## 既に修正された事象とレビューへの関係

| 事象 | 修正と確認範囲 |
| --- | --- |
| 初期表示は「乗換少ない優先」だが優先度未操作で `pref=cost` を送信 | **1.0.17に存在、1.0.21に修正済み。** `2e611af` で表示と同じ `fewTransfers` を送る。10月6日の別件記録では候補0の探索上限503が画面に出た。ローカル比較と回帰テストで送信の不一致を確認済み。 [10月6日の調査](../../api/benchmarks/few_transfers_pruning_2026_10_04/search_mode_mismatch_2026_10_06/report.md) · [修正](https://github.com/kaeruko/tobus_go/commit/2e611afba8e295409959552c3fcf039b90671e98) |
| 起動時のwarmupが一度失敗すると、以降の候補表示も失敗 | **1.0.17と1.0.21に存在。** `57842dc`（main統合 `be9c9d3`）が失敗したFutureを破棄し、次回の入力で再試行できるようにした。旧版では候補欄にエラーが出る。レビュー当時にwarmupが失敗したかは未確認。 [修正](https://github.com/kaeruko/tobus_go/commit/57842dc8e8e3593fb58fe4546e0da0f2fefcc473) · [現行回帰テスト](../../test/api_client_test.dart#L65) |
| 候補確定が日本語・英語2件のDetails成功と座標一致に依存 | **1.0.17と1.0.21に存在。** `f578da7` が現在の言語での1回のDetailsと座標検証に変更し、片側通信失敗や言語間差異の失敗経路を解消。旧版で失敗すると入力欄に座標取得エラーを表示。 [旧コード](https://github.com/kaeruko/tobus_go/blob/90c2b8aced1be0146addee5416393fca3349f168/lib/widgets/place_field.dart#L326) · [修正](https://github.com/kaeruko/tobus_go/commit/f578da7) |
| カーソル移動など座標に関係のない変更でも選択地点をクリアしうる | **1.0.17と1.0.21に存在。** `73fd9c5` が入力文字列・IME変換状態の変化を区別し、座標を保持。現行のカーソル移動テストは通過。 [修正](https://github.com/kaeruko/tobus_go/commit/73fd9c526f8765684e8c98bee614e8e091e8910e) · [現行回帰テスト](../../test/place_field_test.dart#L380) |
| 経路エラーが生の例外表示で、回復操作が分かりにくい | **現行で改善済み。** `8222237` がローカライズと明示的な再試行を追加。旧版にもエラー表示自体はある。 [修正](https://github.com/kaeruko/tobus_go/commit/822223773bae90bc01cd32b11387df1cda224383) |

当時のコードから説明できる経路は複数ある。入力未確定はボタンを押しても新しい反応が出ない症状と直接整合する。warmup・Details・探索上限の失敗は、それぞれエラー表示を見落とした場合に操作上似て見える。レビューに入力、端末、レスポンスの記録がないため、いずれも投稿時の原因とは特定できない。

## 本番CloudWatchとGTFS

`us-west-2` の `/aws/lambda/toeigo-api` と `/aws/lambda/toeigo-gtfs-refresh` を読み取り、2026-10-05 00:00から10-10 00:00 JST未満を集計した。東京APIは保存期限の設定なし。GTFS更新ログは14日で、対象期間の取得結果は0行。東京APIの保存済みイベントは60,242件。集計はLambdaの `START` とストリーム単位で対応づけた `enter TokyoRouteEngine.search` を使用した。エンジン到達前の入力・準備エラー等は後者に含まれない。

| JST | Function URL件数 | HTTP 4xx | HTTP 5xx | 東京経路エンジン到達 | ASGIアプリ例外 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10/05 | 585 | データ点なし | 28 | 90 | 9 |
| 10/06 | 263 | データ点なし | 3 | 24 | 0 |
| 10/07 | 686 | 95 | 6 | 128 | 1 |
| 10/08 | 125 | データ点なし | 1 | 10 | 0 |
| 10/09 | 423 | データ点なし | 17 | 59 | 17 |

- `UrlRequestCount`、`Url4xxCount`、`Url5xxCount` はFunction URL全体の1時間粒度の合計。10月7日の4xxは09・10・12・13時台、5xxは14時台1件、15時台3件、21時台2件。Lambdaの `Errors`、`Throttles` は記録された65時間枠の合計が各0。APIログにLambdaタイムアウトの明示記録はなかった。ASGI側で扱うアプリ例外はLambdaの関数レベルの `Errors` と別に数えた。 [Lambda Function URLのメトリクス](https://docs.aws.amazon.com/lambda/latest/dg/urls-monitoring.html)
- 10月7日14:07:54 JSTに、`/route` の `route_start → TokyoRouteEngine.search_legacy → search_best_routes_once → datetime.replace(hour=…)` の例外が1件。出発予定は13:07で `fewTransfers`、都バスのみ。保存されたトレースには末尾の例外型と内部計算後の時刻がなく、原因は未確定。現行コードの非OSM探索分岐では初回徒歩を足した時刻が24時間以上になると同じ行で例外が発生し、合成入力でHTTP 500を再現した。ログのリクエストで同じ境界を越えたか、現行本番で同条件の再現があるかは未確認。 [現行の徒歩加算](../../api/tokyo_route_engine.py#L411) · [現行の日時変換](../../api/toei_engine.py#L1678)
- 当時のAPIログに `/autocomplete`、`/details`、`/route` を列挙できるアクセス記録がなく、Places件数、`/route` の正確な受付総数、個別のHTTPステータスは確認できない。Google PlacesのAPIキー欠落・拒否や認証障害と識別できるログも対象期間に見つからなかった。HTTP 4xx/5xxの内訳や障害の有無は未確定。現行のPlaces構造化ログは11月25日の `db2b45c` で追加された。 [Placesアクセス計測の追加](https://github.com/kaeruko/tobus_go/commit/db2b45c)
- 10月7日のAPI初期化ログ73件が示す都営バスGTFSソースSHA-256は `c1e06451d0e69c927206bfa17b20bf7a7b39ccfb221b446cbbff7f43317745fa`。S3の原ZIPのハッシュが一致した。版 `20261004_030845`、有効期間 **2026-10-04〜2029-10-03**。10月7日の曜日と `calendar_dates.txt` の例外を適用すると20 service ID・15,057 tripsが稼働対象。リポジトリ同梱の別版から本番期間を推定する必要はなかった。鉄道各社の当時のデータ全体は照合していない。

## 追調査で確認した検索の境界条件

当時と現行のPlaces Autocompleteは国を日本に絞っている。候補確定は地名から座標への変換までで、選択した交通機関でその座標から乗車地点へ到達できるかは判断しない。現在地と地図選択も広い範囲の座標を受け取る。一方、非OSMの東京探索では空間インデックスに近傍候補がない場合、全グラフから最寄りの物理ノードを返す。その距離に出発側の徒歩上限を適用せず、徒歩時間を出発時刻に加える。対象範囲から遠い地点でも、有効な座標であればこの処理に入る。 [旧Places実装](https://github.com/kaeruko/tobus_go/blob/90c2b8aced1be0146addee5416393fca3349f168/api/app/services/google_places.py#L57) · [旧検索実装](https://github.com/kaeruko/tobus_go/blob/90c2b8aced1be0146addee5416393fca3349f168/api/tokyo_route_engine.py#L203) · [現行の最寄り地点処理](../../api/toei_engine.py#L1496) · [現行の出発徒歩処理](../../api/tokyo_route_engine.py#L383)

10月5〜9日のASGIアプリ例外27件を、ログ内のLambda呼び出しごとに再集計した。**12件が `datetime.replace(hour=…)` の同じ箇所**で停止していた。内訳は10月5日9件、7日1件、9日2件。10月7日の出発予定13:07に対し、当時の計算 `ceil(距離m / 80)` で時が24以上になるには、初回徒歩653分以上、最寄りまでの距離が52.16kmを超える必要がある。実際の出発座標と距離はログに残っておらず、この値は境界条件からの逆算。残る15件は10月9日の別の例外箇所だった。 [旧版の時刻変換](https://github.com/kaeruko/tobus_go/blob/90c2b8aced1be0146addee5416393fca3349f168/api/toei_engine.py#L1546)

現行 `/route` に対し、都バスのみの合成グラフで距離を変えて検証した。候補の生成だけを空結果に差し替え、最寄り地点の取得、距離計算、日時変換、HTTP処理は現行コードを通した。

| 出発予定 | 最寄りまでの距離 | 徒歩加算後 | 結果 |
| --- | ---: | --- | --- |
| 13:07 | 55.6m | 13:08 | HTTP 200、候補生成まで到達 |
| 13:07 | 667.2m | 13:16 | HTTP 200、候補生成まで到達 |
| 13:07 | 55.6km | 24:42 | HTTP 500、候補生成前に停止 |
| 23:59 | 55.6m | 24:00 | HTTP 500、候補生成前に停止 |

昼間にも500になる入力を現行コードで特定した。通常の徒歩距離でも深夜は同じ行で失敗するため、出発地のカバー範囲とサービス日の時計にはそれぞれ検証が必要。10月7日の例外はこの経路と整合するが、レビューと同じ操作だったかは未確認。

## 修正の判断

1. **優先するのは、座標を受け取った後の `/route` の境界。** 選択された交通機関で利用できる乗車地点までの出発徒歩を、時刻加算・経路探索より前に検証する。徒歩圏に利用できる乗車地点がなければ、その理由を識別できる結果で終了する。600mは現行の連続徒歩上限で、非OSMの出発側への適用は従来候補への影響を確認する。既存の徒歩上限と照合し、圏内、境界、圏外、交通機関の切替を回帰検証する。 [徒歩距離の既存仕様](../tokyo-osm-walking.md#L9)
2. **圏内で出発徒歩が深夜をまたぐ場合の時計も修正候補。** 経路探索で使うサービス日と、表示・レスポンスに使う暦日時をそれぞれ確認し、24時台の便を維持して探索する。翌日の別便に暗黙で置き換えず、最終便の前後と翌日便の時刻表で確認する。圏外の検証だけでは、55.6m先の乗車地点で23:59出発の500は解消しない。
3. **レビューの入力経路については結論を保留する。** 未確定入力への案内追加は操作上の改善。地点選択済みで止まったのか、候補が取得できず確定前に止まったのかで対応が変わる。次に同様の申告があれば、候補取得、Details確定、経路API送信、結果表示のどこで止まったかを、地名や座標を記録せずに確認できるようにする。現行で再現したPlaces GET未応答はこのうち通信の問題として、明示期限と入力欄での失敗状態を検討する。

## 原本と再実行

原本は `.automation/tokyo-ios-app-store-search-2026-12-11/` に保全した。公開レビューRSS原本と抽出結果は `apple-review-rss.json` と `release-evidence.json`。ビルド元の比較は `search-90c2b8a-to-c884b86.diff` と `search-90c2b8a-to-main.diff`。本番のAPI・GTFS更新ログは `toeigo-api-20261005-09-raw.json`、`toeigo-gtfs-refresh-20261005-09-raw.json`。集計は `metric-*.json` と `cloudwatch-and-gtfs-summary.json`、GTFS原本は `production-gtfs-20261007.zip`。ログ原本には個別リクエストの情報があるため、ここには集計と診断に必要な情報だけを記載した。SHA-256一覧は `sha256.csv`。

`flutter-tests.log` と `flutter-probe-attempt3.log` は成功したFlutter検証。 `flutter test --no-pub --dart-define=APP_CITY=tokyo --reporter expanded <対象ファイル>`。既存の対象は `test/route_search_{incomplete_input,error_notice,inflight,transport_mode,condition_generation,preference_request}_test.dart`、`test/{api_client,place_field,route_preference_control}_test.dart`。追加の調査は同ディレクトリの `search_page_probe_test.dart` を指定する。日付境界検証はルートから `python -B .automation/tokyo-ios-app-store-search-2026-12-11/route_midnight_probe.py` を実行し、`route-midnight.log` を保存した。

追調査の呼び出し単位の分類は `route-exceptions-summary.json`、都バスのみの合成グラフ検証は `route-coverage.log`。ルートから同ディレクトリの `analyze_route_exceptions.py`、`route_coverage_probe.py` をそれぞれ `python -B` で実行できる。
