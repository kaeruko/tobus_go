# GTFS-native第3段階C／第4段階A：実RT原本と完成グラフ公開前契約（2026-12-29）

対象main `5301227424df0fb0d4026e696c63f5b9b89d7140`。第1・2・3A・3Bを含む累積差分の隔離検証。実配信原本をユーザーから受領。AWS、GitHub、配布アプリの変更なし。

## 実配信の重要な発見

原本 `toei-rt.pb`、2026-12-29 19:17:47 JST、SHA-256
`d0a2b840b021a7fba18fbc5c22da0893c4a8e14c4db4bd26ad0479dc7a85bf28`。
VehiclePosition 360件、FULL_DATASET（protobuf既定値）、2.0。ID重複0、路線・停車ID・sequence・timestamp各360、direction_id 336、SCHEDULED 358、ADDED 2（trip_idなし）。start_date、start_time、current_statusは全360件で省略。header timestampとの差は13〜392秒。今回の実配信の1時点のサンプルであって全時間帯の保証ではない。

| 条件 | 現行GTFS | 候補GTFS |
|---|---:|---:|
| GTFSへのtrip_id完全一致 | 279 | 318 |
| 旧試作の明示日付必須契約 | 0 | 0 |
| 新試験契約で日付・標柱・時刻・路線完全照合 | 254 (70.6%) | 318 (88.3%) |
| 不一致のSCHEDULED trip_id | 79 | 40 |
| 完全一致するが営業日/観測時刻窓が不一致 | 25 | 0 |
| ADDED（対象外） | 2 | 2 |

候補の318件全ての生CSV秒単位停車時刻・calendar・calendar_dates・direction_id（記載時）と新試験parserの車両進捗を独立照合し、差分0。日付は全て12/29。不足項目を推測で別便に結び付けていない。現行でも254件同様に独立検証成功。

候補/現行の完全一致IDは279件共通、39件候補のみ、42件双方なし。候補の未知SCHEDULED40件では、5区切りのIDの第4トークンが300（14件）または301（26件）。同一路線で第4トークン以外が一致する静的候補は1件×11、2件×19、3件×8、4件×2だが、12/29に有効な対応候補は全40件で0。文字列構造は名称変換の仕様として承認されていない。原因は少なくともこの2つの静的スナップショットとRTの不整合であり、実配信時の別版GTFSが存在したかどうかは未確認。自動変換・別便への振替は禁止。

## 試験契約と公開判断

[公式GTFS-RT仕様](https://gtfs.org/documentation/realtime/reference/)では、current_status省略時はIN_TRANSIT_TO、start_dateは通常便では条件付き必須（24hを超える便・翌日との衝突・頻度運行等の場合は必要）。現行試作は省略を拒否しており本原本では0件となった。

新しい `calendar-window-5-30-v1` は明示的に選択する試験契約。既定の `explicit-date-v1` を一切変更しない。失敗時に他の契約を再試行しない。全件に正しいtrip_id、route_id、sequence、stop_id、direction_id（存在時）、vehicle id、座標・timestampが必要。SCHEDULEDのみ、FULL_DATASET 2.0・重複entity/vehicle IDのないsnapshotのみ。公式仕様が定めるstatus省略は出所付きIN_TRANSIT_TO。明示start_dateは妥当かつcalendarで有効でなければ停止/拒否し、推測に差し替えない。明示start_timeは初発予定時刻の既存の分単位精度で一致しなければ拒否。

start_date省略時の候補は、前標柱の予定出発（初標柱では予定到着）-5分から現在標柱の予定到着+30分の範囲（STOPPED_ATでは現在標柱の到着-5分〜出発+30分）に車両観測timestampが入るサービス日を全て列挙し、calendarと例外で有効なものが一意の時のみ受理。JST日付・24xx時刻、欠番、循環出現、時刻範囲の両境界を検証。24時間以上の便・時刻窓の重複・対象外関係・不明IDは拒否。GTFS v3生入力・ZIPコンパイルはfrequencies.txtを明示的に拒否するよう強化。既にコンパイル済み今回のZIPにfrequencyデータはないことを生原本でも確認。

本サンプルの318件に対し-3/+15分で303、-5/+20分で306、-5/+30分で318。-5/+60分でも318であったため、試験では最小の候補として-5/+30分を採択。30分超の遅延または5分超の早着は日付省略時には表示しない運用上の取引条件。時刻表を変えるわけではない。これらの閾値は事業者保証ではなく実測からの候補であり、正式採用の承認が必要。日付推定の出所・停車状態の出所を返す。鮮度閾値は今回変更していない。実配信時刻が古い場合のFlutterの表示は別検証。

現在のruntimeは試験policyを呼び出さない（本番の挙動・既定値未変更）。このまま新nativeを有効にするとRT全拒否になるため、公開条件として正式な契約選択、manifest世代に紐付けたキャッシュ、複数時間帯・日跨ぎ実配信/実機の検証を残す。

## 第4段階A：完成グラフ試験manifest

`toei_gtfs_release_manifest.py` は孤立試験専用の明示schema `toei-gtfs-native-release-draft/v1`、mode=materialized、publication=isolated_draft。GTFS ZIP、compiled state v3、鉄道抽出元固定graph、完成graph、固定legacy alias、編集binding、Explore snapshotの7ファイルの内容SHA-256・サイズ・content-addressedキーを束ね、3つの予定API設定値を同一manifestから導出する。manifest本文のSHA、重複JSONキー、schema/mode・未知/欠落フィールド、各成果物内容とキー、base graph SHA、3設定値のいずれも不一致で停止する。ここでのrail referenceは旧グラフそのものを固定した入力であり、専用鉄道基礎の本番生成は未統合。builder基準のmain commitと実際のAPI差分のSHAを記録。出力graphの自己SHAはmanifest外側に付与する。

候補GTFS実物を使いgraphとExploreを保存し、7成果物のSHA・3設定を検証後にgraphをdeserialize。停車順・グラフノード・歩行辺・鉄道時刻表・legacy aliasおよび再計算したExplore JSONの一致を確認した。鉄道668ノード/1,614辺、バス3,692標柱・150路線・63,295便・6,383区間・20,804徒歩有向辺。完成graph約48MB（旧176MB）。この比率は旧バス時刻表除去を含む。読込単発0.45秒／再生成版1.21秒はローカルpickleだけの値、Lambda cold起動時間ではない。実際の数値とハッシュは各release report参照。

`verify_toei_gtfs_release_draft.py` は元GTFS ZIP・compiled・graph・alias JSON・編集JSON・builder API差分のSHAを入力として必須化。未承認の編集画像・実機・OSM・AWS・runtime統合・RT policyをblockerに記録。現在の本番manifest契約・IAM・AWS公開APIは変更しない。このdraftの予定設定値をLambdaに設定してはならない。

## 検証原本・再現

- `.automation/toei-gtfs-rt-2026-12-29/actual-rt-{candidate,current}.json`: 厳密parserの報告（0件）。
- `calendar-window-candidate-final.json`・`calendar-window-current.json`: 実配信の新契約replay。raw protobufはユーザー提供ファイル（上のSHA）を使用、個別車両ID・座標は報告に記載しない。
- `release-real/` はRT実配信取込前の初回draft、`release-real-calendar-window/` は新試験契約を含むAPI差分の新draft。7成果物SHAはmanifest、起動比較値はreport。
- `api/benchmarks/audit_toei_gtfs_realtime.py --help`、`verify_toei_gtfs_rt_calendar_window.py --help`、`verify_toei_gtfs_release_draft.py --help` で明示SHAを指定する。実入力候補ZIPとcompiled・旧graph SHAは前段階報告を参照。
- 既存回帰・新規単体試験計230件成功。日跨ぎ、時刻境界、欠番、0 sequence、異常な日付を代替しない、unknown/ADDED、長時間・競合時間窓、重複RT ID、differential、未来timestamp・frequency入力を検査。初回監査テストの異常protobuf fixtureのシリアライズエラーは故障注入の方法を修正（原ログ保存）。
- 未解決：上記の40件の原本GTFS/配信元照会、30分窓の承認と実配信追加検証、Flutter実機/料金・徒歩、週次Lambdaと完成graphのmanifest/runtime組込、非本番AWS負荷と切戻し。週次更新障害はまだ本番で修復していない。
