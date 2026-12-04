# Google PlacesとOSM建物入口の対応付け調査（2026-12-04）

裁判所側の欠落について、近接する道路へ代表点を広く投影する修正ではなく、選択した施設の同一性と実在入口・通行可能な地上網を別々に検証する。今回行ったのは読取調査と候補の経路試験であり、新しい入口選択を本番へ反映していない。

## 実データで分かったこと

固定PBF（SHA `951b10f04f0405e9d8aa3148902716b2c066523c718fce1f970ea996ec59c4e4`）と本番同一の426施設ネットワーク（SHA `8cdeb7c65e88879b5e635167b67d710f94b2438fc5b7df199227d65f37dbea99`）を照合。周辺の5,715ノード・884 wayを抽出し、代表点を含む建物はOSM **way 140109068（東京高等地方簡易裁判所合同庁舎、version 7）** と確認した。

この建物の外周に入口タグ付きノードはなく、外周ノードに接続するhighwayも0件。現在の公式OSM APIで取得した同wayもversion 7で、外周12ノードに入口タグはなかった。250m以内で抽出した別の入口1件は、この建物に属さず、privateのservice way上にあり、固定地上網にもない。入口として採用しない。

既存アプリのautocompleteで「東京地方裁判所」と「刑事第14部受付」のPlace IDを別々に特定し、Google公式Place Details APIで入口・到達点を各1回取得した。建物全体の代表座標は利用者提示の元座標と一致。部署POIの代表座標は異なるが、両方とも同じOSM建物内にあり、同じPREFERRED入口候補を返した。一方、WALK到達点はPOIごとに異なった。名前や近さだけでPOIを置き換えてはいけない。

| 判定対象 | 建物全体POIの照合 | 固定OSMでの警視庁前からの経路 |
|---|---|---|
| 建物代表座標 | 建物内、最寄り地上線まで既知の約38.18m | no_ground_match |
| Google PREFERRED入口 | 建物外周まで約0.280m、ただしOSMの入口ノードではない | 15m地上投影は不成立、no_ground_match |
| Google WALK到達点 | 桜田通り側、地上投影のoffset約4.186m | available、20点 |

部署POIのWALK到達点もoffset約4.011m、20点でavailable。Google入口の最寄りOSMノードは約15.07m離れた植え込み境界で、入口ではない。建物外周が近いことと、通行可能なドアがOSMノードとして存在することは別条件である。

建物全体POIのWALK到達点を、本番の既存徒歩APIでも調査用に1回照会した。HTTP 200、available、20点、約0.898秒。これは **屋外到達点まで** の検証であり、到達点→建物入口→受付の未確認部分を取得したわけではない。アプリの目的地や本番の選択処理は変更していない。

原本：`.automation/walk-production-2026-12-04/building-audit/`、`court-osm-live-way.xml`、`court-osm-live-summary.json`、`court-building-place-access.json`、`court-place-access.json`、`place-osm-comparison.json`、`candidate-arrival-production-http.json`。Google応答の座標・トークンはOSM配布artifactやGitの固定入口データへ取り込まない。

## 現行実装で欠けている情報

`PlaceField._pick` は選択時に `place_id` を使うが、`onResolved` には座標文字列と表示名だけを渡す。`_ResolvedPlaceDetail` にもIDがなく、選択後に施設の同一性を追えない。APIのPlaces field maskはEssentials/既存表示項目だけで、entrances/navigationPointsは取得していない。

表示側には既に `ReviewedFacilityAccess` がある。確認済み施設ポリゴン内の未投影点に対し、レビュー済み入口を使える。ただし入口は元OSMの実在ノードと座標が完全一致し、地上網に存在する必要がある。駅の明示ID指定も既にあるが、駅マーカー・文言・対応表の契約を一般建物にそのまま流用してはいけない。

今回の裁判所は、ID保持だけ直しても、固定データ中の入口・通路の欠落までは解決しない。

## 採用すべき設計

1. **選択したPlace IDを保持する。** `ResolvedPlace` にprovider、place_id、代表座標、表示名を持たせ、表示専用の端点解決まで引き継ぐ。検索のalat/alon/blat/blon、候補順位、運賃、距離、所要時間は維持する。手入力・地図ピン等、IDのない地点はそれと区別する。
2. **施設の対応付けと通路の証明を分離する。** OSMの建物/site ID、外周・穴、名称/住所、明示的な所属関係と根拠を保持する。単なる近傍点や同一ポリゴン内の複数テナントを同一施設と扱わない。曖昧なら未解決にする。
3. **端点の種類を明示する。** 確認済みOSM入口、providerのWALK到達点、未解決を別の状態として返す。ID、出典、データ版、選択理由、投影offset、未確認の残区間を診断に残す。別状態への無言の再試行は行わない。
4. **描画できる範囲だけ表示する。** 確認済み入口はその入口まで。WALK到達点は「建物付近の屋外到達点まで」と示し、代表点の目的地マーカーと区別する。取得した地上線だけを描き、入口・屋内への直線は追加しない。未取得区間はnullのまま。
5. **データ不足は別工程で解消する。** 裁判所の入口・公開範囲・時間帯・バリア等を公式案内とOSMの実在要素で確認する。新たな通路・入口を採用する場合は、固定入力・生成・回帰・公開物・本番反映を改めて検証する。共有歩行コンパイラのprivate/条件付き経路の除外を一括緩和しない。

最初の実装はIDを失わない型付き受け渡しと、表示専用resolverの状態・出典の追加が適切。その次に、確認済みOSM入口方式と、屋外到達点までの部分表示方式を明示的な仕様として検証する。裁判所について今すぐ「OSM入口まで取得済み」と返す案は不採用。

```text
選択したPlace ID・代表座標（検索条件は維持）
    → 施設の同一性・出典を解決
    → 端点の状態を確定
        ・確認済みOSM入口 → 同じ有向地上網の経路
        ・WALK到達点     → 屋外到達点までの部分経路
        ・不明/矛盾      → 未取得
```

## 外部仕様と未検証事項

Googleの `entrances` と `navigationPoints` は別の項目。後者にはtravelModesがあり、WALK対象を判別できる。PREFERREDは対象施設へ入れる可能性を示すが、アクセスを保証する属性ではない。今回の座標・経路取得結果は観測値であり、一般の入口が常時開いていることの証明には使わない。[Place Details仕様](https://developers.google.com/maps/documentation/places/web-service/place-details)、[Entrance / NavigationPoint定義](https://developers.google.com/maps/documentation/places/web-service/reference/rest/v1/places#Entrance)

OSMのentranceは物理的な入口を表すが、access・level等は別に確認する必要がある。routing:entranceやsite relationの明示所属も、施設同定の根拠候補になる。[OSM entrance](https://wiki.openstreetmap.org/wiki/Key:entrance)、[OSM routing:entrance](https://wiki.openstreetmap.org/wiki/Key:routing:entrance)

[裁判所の公式庁舎案内](https://www.courts.go.jp/tokyo/saiban/l3/Vcms3_00000561.html) は部署・出入口の確認元とし、図から未確認の座標や通路を自動生成しない。現地通行確認、複数施設での誤接続率、取得項目追加に伴う課金・キャッシュ設計、一般建物向けUI、屋内案内は未検証。今回の調査をもって一般建物の自動入口選択を完成扱いにしない。
