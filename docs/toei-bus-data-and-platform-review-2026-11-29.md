# 都営バス入力差分とOSM徒歩接続先の確認（2026-11-29）

main `8dd9733` で、提供ZIP、既存worktree、11月25日公開グラフ、および座標不一致の7標柱を調査した。本番データ確定・徒歩接続の実装・配信は行っていない。`api/data`、固定manifest、AWS、自動デプロイ設定は変更していない。

## 結論

- 提供ZIPのSHA256SUMS対象4ファイルはすべて一致した。
- 現在のmainのmanifestは11月27日版に更新済み。同じSHAの既存ファイルと提供入力は、`owl:sameAs` ごとの停車順・名称・座標の差分がすべて0。
- 10月26日の固定SHAに一致するODPT原本は、今回読めた既存作業フォルダから回収できなかった。**10月からの個別変更は未確定**。
- 公開SHAで確認した11月25日グラフと11月27日ODPTは、運行パターン757件のID・停車順、系統別の全停車順726通り、バス乗車エッジ14,224件が一致する。標柱IDの増減・日英名称変更は0。座標差分は品川駅高輪口の3標柱だけ。
- 提供CSVの7か所は上記3標柱とは別の集合であり、すべて11月25日グラフにも11月27日ODPTと同じ座標で入っていた。今回見つけた座標不整合を「11月27日に移設された7か所」と解釈しない。
- 徒歩接続は、小松川三丁目アパート前・西新井陸橋の2か所で方向に合うOSM歩道候補を確認。残る5か所は標柱の対応または歩道への接続が未確認。GTFS座標への一括置換は採用しない。

## 入力と保全

原本・調査記録は `.automation/toei-bus-review-2026-11-29/` に保全した。ZIPは `C:/Users/mail/Downloads/toei-bus-review-2026-11-27.zip` から同ディレクトリの `input/` に展開し、既存データへ上書きしていない。ZIP自身のSHAは `archive-sha256.txt`、展開入力の検証は `input-verification.json` に記録した。提供の `調査結果.txt`、`comparison.json`、`stop-coordinates.csv` もそのまま残した。

| 入力 | 検証済みSHA-256 |
| --- | --- |
| 11/27 ODPT BusroutePattern（757件） | `5d75ef81747cfcb13b2ae3e82201653d558d6757280b26ffca0916551ae5f4f0` |
| 11/27 ODPT BusstopPole（3,690件） | `ac2606700e38145eb2b4ac5163c3bfaa179e73835580f66c9ded112d0b3343a0` |
| 11/27 ToeiBus-GTFS.zip | `5928ac943679228c271458598a3b8644d15e5ac8cb3e3075310ffec88f26f4b8` |
| 11/22 ToeiBus-GTFS.zip | `5323838039242bcb660457bab9217fe4460b0a128584a1e0bfccf3112cf7bff5` |

提供済み調査では、11/22・11/27両GTFSと11/27 ODPTの系統・方向付き隣接6,359区間と全停車順726通りが双方向一致している。これは引継ぎ結果であり、今回再計測した14,224件は運行パターンIDを保持したグラフ乗車エッジ数である。集計単位が異なる。

## 既存フォルダと10月原本

`git worktree list` の10登録のうち実在したのは、このmain、`.codex/worktrees/0515/tobus_go`、一時フォルダの `tobus_go_pr253_baseline_66d6b54` の3件。10月の登録作業フォルダを含む7件は存在しなかった。後者2つの実在worktreeでは対象ODPTファイルを発見しなかった。

全worktreeの走査と発見したファイルのSHAは `all-worktree-odpt-inventory.json`、存在確認は `local-inventory.json` と `worktrees-before.txt` に記録した。一部の `build/.../python/` 依存パッケージの列挙は権限エラーになったため、走査範囲にこの制約がある。データ保管先で発見した対象ファイルは読み取り・ハッシュ計算できた。

| 発見場所（main内） | 照合結果 |
| --- | --- |
| `api/data/odpt_BusroutePattern.json` | `fdab5530589f99305d2085947cd3b8d4760c5328300b271ad2fba1249bec1313`。現行・10月固定の両方と不一致 |
| `api/data/odpt_BusstopPole.json` | `f398d8c12150905537eb9989819985f0a2c9ad9ec16865081c483c3b752c7408`。現行・10月固定の両方と不一致 |
| `.automation/tokyo-osm-stage-20261127/official/` の2ファイル | 現行manifest・提供11/27入力と一致 |
| `build/tokyo-osm-stage-20261127/official/`、同 `pinned-refetch/` の各2ファイル | 現行manifest・提供11/27入力と一致。今回の検証原本は `build/` に依存せず `input/` に保全 |

一致したファイルは `owl:sameAs` を一意キーとして、停車順（`odpt:index` 順）、名称（`dc:title`・多言語title・標柱kana）、緯度経度を比較した。追加・削除・変更はいずれも0。詳細は `matched-source-sameAs-diffs.json` と `manifest-comparison.json`。

Git履歴 `c1a083e:api/config/toei_bus_static_release.json` にある10月固定SHAは、運行パターン `a3809dcc76c600290fc1523f758f6bb91201f9d0ac01742c9689826d9641638e`、標柱 `afe8e0ad609f917afedc2b880f2cad95c8721a5d80d97aaaba9134cceed26771`。取得できた固定manifestを `october-manifest.json` に保全した。不一致のローカル旧ODPTから10月の変更履歴を推定していない。

## 11月25日公開グラフとの差分

[公開runbook](tokyo-metro-gtfs-release-runbook.md) に記録されたSHA
`074952198fe859eb32e8c455a2eaf54ae687a291fea14f2d78a59d47a86c8f86`
と `.cache/tokyo-v3-release-20261125/app_data.pkl` のバイト列が一致することを確認してからpickleを読み込んだ。同 `production-v3/live-app_data.pkl` も一致した。その他の候補グラフはSHAが異なるため、この比較の基準に採用していない。パス・サイズ・SHAは `extra-graph-inventory.json` に記録。

比較対象は `G` の都営バス物理標柱3,690件とバス乗車エッジ、`TM.pattern_stops_map` の757パターン、`TM.route_patterns_map` の726停車順。グラフが保持しない原本の名称・更新日時などの全フィールド一致までは意味しない。名称比較はグラフにある日本語名・英語名に限る。

| owl:sameAs（接頭辞 `odpt.BusstopPole:Toei.`） | 本番グラフの緯度, 経度 | 11/27 ODPTの緯度, 経度 | 距離 |
| --- | --- | --- | ---: |
| `ShinagawaStationTakanawaguchi.606.7` | 35.629893, 139.737243 | 35.630406, 139.737387 | 58.5 m |
| `ShinagawaStationTakanawaguchi.606.5` | 35.629624, 139.737187 | 35.629296, 139.737337 | 38.9 m |
| `ShinagawaStationTakanawaguchi.606.6` | 35.629472, 139.737148 | 35.629432, 139.737336 | 17.6 m |

この3標柱は今回指定の7か所には含まれない。徒歩端点に影響する追加の確認項目として残す。移設日・実位置はこの差分だけでは断定できない。物理標柱の名称変更・ID増減は0、運行パターンID・停車順の追加削除変更も0。全差分は `production-pole-diff.json`、`production-pattern-diff.json`、`production-topology-diff.json`、集計は `production-summary.json`。

## 7標柱の徒歩接続確認（座標差の大きい順）

公式運行情報・公式地図が読み込む公開JSONと、2026-11-29取得のOSM XMLを照合した。公式ページの `poleno` は現地の表示番号やGTFSの乗り場末尾と機械的には同一視できない。無効な組合せで別標柱へ切り替わるページもあったため、標柱マスターキーとJSONの `poleno`・名称を確認した。公式地図の座標自体も目安であり、OSMとの近接だけでは実際の標柱位置を確定しない。

「歩道候補確認」は方向・道路側とOSMの歩道形状を確認した意味で、端点を実装した結果ではない。未確認は本番採用保留とする。距離欄は提供CSVのODPT対GTFSの値。

| 標柱 / 差 | 方向・用途 | 公式案内とOSMの照合 | 接続判断 |
| --- | --- | --- | --- |
| 紅葉川高校前 `2331-01` / 71.8 m | 西葛27、臨海町二丁目団地前・中左近橋方面。次は臨海第一保育園前 | [公式地図](https://tobus.jp/sp/blsys/stop/map?ln=ja&routecode=85&stopid=2331&poleno=1) の標柱3781はODPT側座標。GTFSは [OSM node 4577293207](https://www.openstreetmap.org/node/4577293207) から3.1 m、ODPTは別の [4577293178](https://www.openstreetmap.org/node/4577293178) に近い。2候補は交差点の別の道路上にある。GTFS側には [歩行路172354485](https://www.openstreetmap.org/way/172354485) がある | **未確認**。停車順からGTFS側が候補になるが、公式座標との食違いが残る。標柱番号・行先を現地写真または詳細案内で確認してから接続する |
| 新木場駅前（構内） `0690-05` / 22.1 m | 錦18の終点、夢の島から到着。後続停留所なし | [公式錦18地図](https://tobus.jp/sp/blsys/stop/map?ln=ja&routecode=51&stopid=690&poleno=3) のJSONに標柱1576・poleno5を「降車専用」、座標35.6456401,139.8262575と明示。ODPT側に近い [OSM 1426117006](https://www.openstreetmap.org/node/1426117006) も降車専用。GTFSは別の降車専用 [9482722693](https://www.openstreetmap.org/node/9482722693) に4.7 mまで近づき、公式では別標柱1577・poleno6の座標にも近い。歩道 [638577588](https://www.openstreetmap.org/way/638577588) が周辺にある | **未確認**。乗車先にしない。降車後の歩道接続は標柱5と6、バスターミナル内車道・横断箇所を区別して確定する |
| 品川車庫前 `0608-04` / 20.3 m | 品93の終点、品川駅高輪口から到着。後続停留所なし | [公式品93地図](https://tobus.jp/sp/blsys/stop/map?ln=ja&routecode=161&stopid=608&poleno=1) のJSONはpoleno4を35.6232877,139.7408593、別のpoleno3を35.6232986,139.7410633とする。ODPTは前者・[OSM降車専用2641765740](https://www.openstreetmap.org/node/2641765740) に近い。GTFSは後者・[別標柱2641765743](https://www.openstreetmap.org/node/2641765743) に2.0 mまで近い。近隣歩道 [573347167](https://www.openstreetmap.org/way/573347167) までの単純投影では、車庫の出入口を扱いきれない | **未確認**。標柱4を標柱3へ寄せない。降車口・車庫出入口と歩道のつながりを確認する |
| 平松 `1355-02` / 18.8 m | 梅70青梅車庫方面、次は新町小学校入口。概ね西進 | [公式案内](https://tobus.jp/sp/blsys/stop/map?ln=ja&routecode=280&stopid=1355&poleno=2) はこの方向を表示するが、公式標柱2845の座標はODPT側。GTFSは青梅街道南側の [OSM 1824137815](https://www.openstreetmap.org/node/1824137815) に1.7 m、[歩道1126996387](https://www.openstreetmap.org/way/1126996387) に0.7 m。ODPTは北側の別標柱 [1824137816](https://www.openstreetmap.org/node/1824137816) に近い | **未確認**。西進方向から南側GTFS候補を優先して現地確認。公式1・2の座標がほぼ重なるため、公式座標のみで決定しない |
| 小松川三丁目アパート前 `2214-01` / 5.2 m | 平28東大島駅前方面。中川新橋から到着し小松川健康サポートセンター前へ | [公式案内](https://tobus.jp/sp/blsys/stop/map?ln=ja&routecode=86&stopid=2214&poleno=1) と停車順が一致。[OSM 9421853451](https://www.openstreetmap.org/node/9421853451) は両座標付近の同じ道路側。GTFSから [歩道1186117251](https://www.openstreetmap.org/way/1186117251) まで約2.3 m | **歩道候補確認**。南東へ進む側の北東側歩道に接続候補。道路反対側の歩道への最短距離接続は避ける |
| 東新小岩四丁目 `1291-01` / 4.5 m | 新小20・新小29の終点、東新小岩三丁目から到着。後続停留所なし | [公式地図](https://tobus.jp/sp/blsys/stop/map?ln=ja&routecode=55&stopid=1291&poleno=2) のJSONは標柱2746・poleno1を「降車専用」と明示。[OSM 9706273154](https://www.openstreetmap.org/node/9706273154) も降車専用でGTFSから2.1 m。乗車側poleno2・[9706273163](https://www.openstreetmap.org/node/9706273163) は約75 m離れる。最寄りの独立歩行路 [60957594](https://www.openstreetmap.org/way/60957594) は約14.3 m離れ、停留所前の接続線は確認できない | **未確認**。降車専用として扱う。離れた乗車標柱や歩行路へ直線でつながず、降車口からの実際の歩道・横断経路を確認する |
| 西新井陸橋 `1133-02` / 3.9 m | 王49千住車庫前・足立区役所方面、次は梅島三丁目。東進 | [公式案内](https://tobus.jp/sp/blsys/stop/map?ln=ja&routecode=116&stopid=1133&poleno=2) と停車順が一致。[OSM 8568442848](https://www.openstreetmap.org/node/8568442848) は両座標付近の環七北側。[歩道1091741016](https://www.openstreetmap.org/way/1091741016) までGTFSから約0.6 m。本線は `foot=no` で、側道・歩道と区別されている | **歩道候補確認**。東進側の北側歩道に接続候補。本線や反対側へスナップしない |

地図・幾何の原本は `osm-<乗り場ID>.osm`、公式案内のHTMLとJSONは `official-*`、URL・取得時刻・SHAは同名メタデータと `web-evidence-index.json` に保存。公式JSONは `X-Requested-With: XMLHttpRequest` を付けた通常の読み取りで取得した。ヘッダーなしの一部応答はHTTP 200でも404ページであり、証拠として採用しなかった。無効な0690-05の木11地図も別標柱へ切り替わるため、標柱5の根拠には採用しなかった。

GTFSの `stop_times.txt` では、上の終点標柱も `pickup_type` / `drop_off_type` が空欄だった。空欄だけを根拠に乗車可と判定しない。終点であることは今回の全パターン走査と、公式・OSMの降車専用表示で確認した。路線ごとの乗降可否を実装する場合は別途明示的な扱いが必要。

OSM由来の地図・データは © OpenStreetMap contributors、[ODbL](https://www.openstreetmap.org/copyright)。ODPT都営バス入力は東京都交通局・公共交通オープンデータ協議会、CC BY 4.0。幾何確認図は `seven-stop-osm.png`、近傍地物・タグは `osm-nearby.json`、運行方向は `seven-stop-services.json` に記録した。近傍距離は局所平面近似で、徒歩経路長や通行許可を意味しない。

## 本番用データ確定までに残る項目

1. 紅葉川高校前・平松の標柱と方向の食違い、新木場・品川車庫の隣接標柱への座標対応、東新小岩の降車口から歩道までを確認する。確定前に7件を一括補正しない。
2. 公開グラフから座標が変わった品川駅高輪口 `.606.5/.6/.7` の3標柱も、最新の公式乗り場図とOSMで追加確認する。
3. 乗車・降車の用途、道路側、歩道way、横断箇所、根拠の取得日を含む端点レビュー記録を作り、必要な補正をODPT原本とは別のレビュー済み設定として決める。
4. 10月原本が回収できれば固定SHAで検証してから個別変更を比較する。回収できない間は「10月からの個別変更は未確定」を維持する。今回検証した11月25日公開グラフとの差分は独立した証拠として使用できる。
5. 入力と端点方針を確定した後、正確なmainから別出力へ再生成し、ODPT/GTFS整合、徒歩の方向・横断・連結性、経路回帰、成果物SHAを検証する。OSM候補で地下鉄経路が返らなかった既知課題は今回の範囲外で、採用前に解消が必要。本番配信はこの調査で承認していない。

## 再実行と変更範囲

再利用するスクリプトは `api/benchmarks/toei_bus_review_2026_11_29/` に置いた。リポジトリルートから実行する。

```powershell
python -X utf8 api/benchmarks/toei_bus_review_2026_11_29/review.py --output .automation/toei-bus-review-2026-11-29
python -X utf8 api/benchmarks/toei_bus_review_2026_11_29/fetch_evidence.py --output .automation/toei-bus-review-2026-11-29
python -X utf8 api/benchmarks/toei_bus_review_2026_11_29/inspect_osm.py --output .automation/toei-bus-review-2026-11-29
```

`review.py` は保存済みinventory・ZIP内SHAを使い、公開グラフのSHA検証後に読み取る。`fetch_evidence.py` は既存応答を再利用し、最初に取得したHTMLから次の公開JSON参照を発見するため、新規取得時はもう一度実行する。別日の比較は既存成果物を保全し、新しい作業ディレクトリに入力・inventoryを用意して結果を分ける。`inspect_osm.py` は保存済みXMLのみを使用する。

今回の検証は上記スクリプトの実行、SHA検証、差分の確認と幾何図の目視確認。アプリコード・接続処理を変更していないため、API回帰テストや本番接続テストは実行していない。AWSへのアクセスも行っていない。報告へ転載した内容は公開情報とローカルの検証結果に限定し、資格情報・運用環境の秘密値を含めていない。

GitHubには `.automation/toei-bus-review-2026-11-29/published/` の小さい検証結果だけを公開する。原本のサイズ・SHA、公開前後のSHA、除外理由は同ディレクトリのREADMEとmanifestに記録した。原本・公式HTML・JavaScript・OSM XML・ログ・pickleはローカルに保全し、再配布しない。公開用JSONは `publish_evidence.py` で再生成できる。
