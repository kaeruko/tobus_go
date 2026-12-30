# GTFS-native 移行 第3段階A：時刻表・検索・車両位置のAPI境界（2026-12-29）

対象main `5301227424df0fb0d4026e696c63f5b9b89d7140`。前段階の入力v3・物理/路線グラフv2・実鉄道検証を含む累積差分。未公開・隔離試験。現行v2の既定値、Lambdaのmanifest・環境設定、AWS、GitHub mainは変更していない。

## 実装

- `toei_gtfs_legacy_aliases.py`: 移行時に固定した旧グラフと現行GTFS v3の対で一度だけODPT対応表を採取する。標柱は旧IDの末尾番号、路線は旧表示略称の一意対応という既存の照合規則を移行境界に閉じ込め、双方向に一意な対応だけを採用する。週次GTFSは明示的な固定表のIDを照合し、新設標柱への名前による新aliasを作らない。廃止・親変更・路線コード変更は失効を列挙する。親やコードも保ったID再利用の識別には別途事業者情報が必要。新しいグラフ生成の採否には使わない。試験で生成した固定表の原本と基礎/参照GTFS SHAを保存した。runtimeでの固定表保有・manifestハッシュ契約は次段階。
- `/bus/next`: 明示的なv3分岐ではタプル索引とparent_to_poles、location_type=0を使用。出入口・親、混在したID、選択便の曖昧さを400で拒否。時刻表のサービス日、乗車禁止、終点での乗車、targetの降車制約（循環時の後続出現も含む）を検査し、条件付き乗降の未対応値は例外とする。日英名の補完にODPTを使わない。旧ODPT要求は固定aliasを逆引きし、終点IDが変換できなければ全応答前に `bus_timetable_odpt_destination_unmapped` 400。従来の旧要求の source_pole_ids は生GTFS IDであるため維持。GTFS形式の直接要求は欠落aliasに依存しない。静的バスダイヤに旧ODPT路線平均遅延を適用しない。
- 経路検索・シリアライズ：native v3はグラフの公式ID属性から生GTFS route/stop IDを出力し、検索の選んだ便・停車出現を保持する。裸ノード列からの別便再選択は禁止。降車禁止では探索が降車せず、その便での継続は可能。時間優先のrun間優越判定は後続の降車フラグも比較する。駅側は既存時計のまま。near-now検索でもバスは明示的に静的時刻表、鉄道RTは独立した既存機能として扱い、API metaでbus_realtime_applied=falseを明示。旧route-average遅延が残っていれば拒否。
- `toei_gtfs_realtime.py`、既存RT parser/provider・`/bus/location`: v3ではGTFS VehiclePositionを静的route/trip/sequence/stopと明示start_date・有効serviceへ厳密照合する。欠落・不一致の観測は理由付きで非採用とし、別便・別停留所には置換しない。メッセージ破損は例外。sequenceは実際の順序付きキーを使い、0や欠番を処理する。前停留所なしをNoneとし、従来のODPT風フィールドも生GTFS IDを維持。24時台の乗車予定日時と営業日を照合する。旧ODPTの手動遅延更新はnativeで409。VehiclePositionは遅延予測TripUpdatesとは別契約。
- Exploreは旧コンテンツ・クライアントにnative内部キーを出さないようv3で明示的に503。編集DBの移行が完了するまでは本番新契約を有効にしてはならない。旧v2での同API動作は維持。

## 実入力による検証

入力は前回の全SHAを確認したcompile/ZIP/旧pickle。実旧グラフのSHAはアップロード時の実測値であり、AWSの再照合は未実施。FastAPI TestClientで実登録のHTTP endpointを使用。ネットワーク/AWSなし。基礎とreference compiledから旧aliasを一度採取、candidate compiledから生成したグラフに有効対応を取り付けた。

| 項目 | 結果 |
|---|---|
| 有効ODPT標柱対応 | 3,690件、失効0、新設2標柱への捏造0 |
| 有効ODPT路線対応 | 150件、失効0 |
| `/bus/next` route191 水産仲卸棟/新豊洲駅前 | 12/28: 0/0、12/29: 6/6、12/30: 0/0 |
| 上23・平井七丁目→社会福祉会館前 | 旧ID/GTFS IDの終点・時刻表41便が一致、旧source_pole_ids維持 |
| `POST /route` 12/29 07:20検索 | HTTP 200、陽12-2 07:21→07:26、74502-2-81-301-0717、生GTFS ID 2598-04→2589-03 |
| バス静的検索・near-now policy | bus_realtime_applied=false、version headerがcandidate SHA |
| 原本route191の成人運賃 | fare_id 210_210_110_105、210 JPY（GTFS原本の照合。サーバー応答の運賃ではない） |
| RT合成メッセージと実静的便 | sequence 9の到着方向の前標柱sequence=7、欠番8を捏造しない |

現行のTokyoRouteEngineは通常APIの金額フィールドを返さず、`tokyo_toei_transport_pass` を明示送信すると現行のfor_fare_policy未実装契約によりHTTP 422 invalid_route_inputとなる。別方式の自動運賃算出は行っていない。配布Flutterの普通運賃・無料パス表示の実機互換は未検証。最初の実HTTP検証はベンチマーク自身が存在しないfareフィールドを仮定してKeyError、次にHTTP 400を想定して失敗した。元ソースに従って検証の期待値を修正し、最終の実HTTP試験は成功。APIのエラーや金額契約を改変してテストを通したのではない。

単体・回帰テスト190件成功（今回11件の新規API/RT/Exploreガード、既存の入力・グラフ・旧API関連を含む）。RT試験ではfirst、欠番、STOPPED_AT、sequence 0と、静的route/stop/sequence/date/trip不一致または営業日未記載を合成データで確認した。実運行RTのstart_date等必須フィールドが配信されることは未確認。初期の単体失敗はグラフのみの合成鉄道fixtureで徒歩分が距離からの最低分に矛盾していたため、探索のfixtureを規則に適合する時間に修正した。次にbus_locationの旧debug用ローカルimportのシャドーイングを修正。いずれも原ログ保全。

## 再現

`api/benchmarks/verify_toei_gtfs_native_api.py --help` の明示的な参照・候補・旧グラフ・原本ZIP・4種のSHA引数を使う（下記）。出力先は新規ディレクトリ。前回の入力v3/実鉄道検証報告書にSHAと入力パスを記録。単体試験は `python -m unittest discover -s api/tests -p test_toei_gtfs_native_api.py`。今回の記録は `.automation/toei-gtfs-api-2026-12-29/` に保全。Linux Python 3.12.16、NetworkX 3.4.2。FastAPI、httpx、jpholiday、requests等の実環境はenvironment.txt参照。HTTPはTestClient内で実行し、実際の配信版FlutterやAWSには接続していない。

## 次工程と公開条件

- 実配信のGTFS-RT原本を取得/検証（仕様上optionalのstart_date等を実フィードが収録することを確かめ、不足時は明示契約を再設計）。車両キャッシュをmanifest世代と結合、鉄道RTも含むnear-now実機試験。
- Exploreの旧編集データとGTFS親・標柱・路線、画像、公開版との対応移行、旧/新版Flutter互換。OSMの連続徒歩・新設標柱実地接続。全交通スコープと検索モード、実機の普通運賃と交通パス金額表示を検証。
- 週次Lambda/runtimeの明示的なmanifest新契約、固定対応表のチェックサムとキー、完成グラフ・GTFSを一体で公開。入力v2/v3を混在させず、中断・切り戻し・非本番AWS負荷を試験。本番の公開条件としてExploreやRTを残したまま有効化しない。
