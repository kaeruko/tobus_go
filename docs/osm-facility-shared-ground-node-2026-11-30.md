# 五反田の同一地上ノード接続と残施設のレビュー

2026-11-30。固定v4 network、review 2744件のうち五反田の往復2件は、
通常座標の15m投影と確認済み駅入口が同一OSM node 6672836449。
バス停座標は投影から約6.66m離れている。距離0の確認済み線分は
存在しないため、未接続扱いと区別する。通常座標・同一施設内・
両端施設指定・単なる同座標（別node ID）に拡張しない。

製品候補は明示指定1端点、もう1端点の地上投影、同一OSM IDかつ
同一foot、既存の非ゼロ線分が取得されていない場合に限り
same_ground_node / 1座標 / endpoint_access / endpoint_offsets_m を返す。
新規探索、直線、駅構内、検索所要時間の変更なし。Flutterはこの状態を
resolvedだがavailableな線ではないと区別し、入口markerのみ表示する。
旧クライアントは未知statusとして利用不能扱いになる。
歴史的比較のクラスは旧動作を保存。製品照合は以前の2744件のうち
指定2件だけの変化を要求し、通常座標は従来値と比較する。
追加した実データ照合は未実行。API/Dartテスト追加、CI未確認。

## 残り59施設

戸越銀座の東急公式駅ページと構内図では両ホームの改札が確認可能。
- https://www.tokyu.co.jp/area/togoshi-ginza/station/
- https://www.tokyu.co.jp/railway/station_map/pdf/ik03-togoshi-ginza.pdf

小田急のはるひ野駅ページに南口、また西武の武蔵関駅・椎名町駅の
駅情報・駅図に出入口の根拠がある。
- https://www.odakyu.jp/station/haruhino/
- https://www.seiburailway.jp/railway/station/musashi-seki/
- https://www.seiburailway.jp/railway/station/shiinamachi/

いずれもOSM node座標との対応までは確定していない。
PDFスクリーンショット取得が失敗したため、視覚上の対応は未検証。
駅の存在や出口名一致のみで候補復旧を決定しない。424候補を維持。
残る59施設の採用、正式ID、候補artifact、孤立経路の原PBF調査は未完。
AWS、公開データ、交通検索は変更しない。
