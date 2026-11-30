# 駅・ターミナルの徒歩表示改善（レビュー済み入口方式）

## 状態
2026-11-30。池袋駅東口〜池袋駅の公開地点間の本番APIは
`no_ground_match`。タイムアウトではなく、少なくとも一方の端点の
厳密な地上投影が成立していない。Google Placesの検索点と実際の都営
バス停の座標は同一とみなさない。現行OSM成果物は道路網のみで駅・入口
対応を保持していない。既存の交通検索・時間・距離・運賃・データは変更しない。

## 実装
- v1成果物と既存の15m投影結果を維持する。表示専用v2成果物では、
  厳密投影が成立しない点が一つのレビュー済み施設領域内にある場合だけ、
  その施設の確認済み地上入口を候補にする。重複領域は採用しない。
- 入口は元OSMネットワークの実在ノードIDと座標が完全一致する必要がある。
  新しい道・直線・建物内通路・道路横断を生成しない。
- 全候補の有向ネットワーク経路から最短の地上表示候補を選ぶ。
  入口までの未確認区間は線にしない。offsetは診断であり検索距離ではない。
  同一施設内の未確認移動は屋外で代用しない。
- APIのレスポンスschemaはv1のまま、施設入口を使用した場合だけ
  endpoint_accessを追加する。既存端末は追加フィールドを無視できる。
  既存UIは地上参考表示で端点・駅構内未確認と明示する。
- 施設内の既存15m投影に成功した点は維持するため、既存のバス停表示
  を変えない。一方、厳密投影の誤接続自体はこの段階では解決しない。

## 入力と再現
レビュー済みの領域・入口の原本を `.automation/` に保全する。
ODbL等のライセンスと出典を確認し、Google Places座標を再配布用の
恒久データにしない。施設ID、単純な閉じた緯度経度ポリゴン（穴なし）、
施設のHTTPS根拠URL、入口リスト（OSM node、point、HTTPS根拠URL）、
元PBF SHA-256を含む明示的なmanifestを作る。形状や入口の対応関係は
人が確認する。例は架空であり実データではない。

```json
{
  "schema": "display_walk_facilities/v1",
  "osm_source_sha256": "<pinned original PBF SHA-256>",
  "facilities": [
    {
      "id": "reviewed-station",
      "polygon": [[35,139],[35,139.001],[35.001,139.001],[35,139]],
      "evidence_url": "https://example.org/facility",
      "entrances": [
        {"node": 123, "point": [35,139], "evidence_url": "https://example.org/entrance"}
      ]
    }
  ]
}
```

```powershell
python api/enrich_display_walk_network.py --network <v1.json.gz> --network-sha256 <sha> --facilities <reviewed.json> --facilities-sha256 <sha> --output <new-v2.json.gz>
```

15/30/50/100m比較スクリプトは近接点数、最短投影距離、一意性、接続、
処理時間を記録する。広い半径の結果は正しい出入口を意味しない。
```powershell
python api/benchmarks/osm_display_facilities_2026_11_30/compare_radius.py --network <v1.json.gz> --network-sha256 <sha> --cases <cases.json> --cases-sha256 <sha> --output <new-result.json>
```

## リリース前の残作業
- 池袋、浅草、新橋、東京、新宿、渋谷などの実在地上入口と正しい施設領域を
  元PBFと公開根拠で確認。実際のバス停・駅代表点・公開施設点で取得率と
  誤接続、複数入口、地下・高架、反対側の道路、近傍のバス停を比較。
- 施設内の未投影バス停や一般施設点が誤分類されないよう領域をレビュー。
  入力データには未確認の対応関係を入れない。
- 全候補数、応答p95/p99、メモリ、既存検索の同一性、実機の線と警告を確認。
  成果物のSHA、ODbL配布、ロールバックを検証してから手動反映。
- 既存の警告は一部未取得でも全体未取得に見える。別途UI改善が必要。

今回はリモートのソースを確認し実装・合成fixtureテストを追加した。
実際のOSM成果物をこの実行環境から取得できなかったため、
実データ比較、施設manifest作成、本番反映、実機検証は未実施。
`TOKYO_API_AUTO_DEPLOY=false` を変更しない。
