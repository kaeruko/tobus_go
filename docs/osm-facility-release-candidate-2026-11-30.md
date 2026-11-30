# 424施設リリース候補のオフライン生成・検証

2026-11-30。固定v4 network SHA faed6039f01912e7a91be5f38f4c27b48abbc56886d139eb81a5696c1114e66e。
独立レビューの424候補から station-release-plan-2026-11-30.json を生成。
計画SHA c02506a146b7c84ab93a4a3f83e975f4ba0185de973dbbdf5ac72cd692da3508。
ファイルはチャットでユーザーに渡す（GitHub公開データとしては未登録）。
424施設、1486入口（重複なし）、553代表点。全入口の元ground tileの
node ID・E7座標一致を独立照合済み。旧自動ポリゴン1件と54433タイル維持。

376候補は元IDを維持、48は混合親relationの旧IDを廃止し
osm-station-partition-<parent>-<sorted-stop-area-ids> とする。
子IDの順序、重複、親との共存を厳密検証。最大72文字（API上限100）。
名称変更のみ・根拠ある同一駅への入口追加は元ID維持。
旧IDからの暗黙移行なし。manifest v4 / artifact v5 を追加、v1-v4
旧artifact読み込みを保持。Flutterに新IDの受理を追加。
旧クライアントは新ID入りcatalogを拒否するので公開順序は別途決定。
旧アプリの互換性が確認できるまで新artifactを本番に載せない。

期待値は独立レビューから固定:
- 2744件: available 2348、same_ground_node 2、no_walkable_connection 36、
  not_offered 358。五反田2件の修正のみ予定差分。
- 追加96件: available 90、未接続6。
- 424施設を全てサンプル、421施設に成功あり。
- 通常座標1820件は保存済み応答に完全一致を要求。
- 対象外358件を成功に含めない。
これらは製品コード実行前の期待値であり実測ではない。

prepare_release_candidate.py は固定計画・network・reviewのSHAを確認し、
本物のDisplayWalkGeometryで全2840件、通常1820件、入口所属を再照合。
全一致時のみcandidate artifactを出力し、再ロードしてtile・manifest等一致を確認。
診断専用の過去のクラスではなく現行製品クラスを使用。
実データ実行およびCI未確認。実機・Docker・ODbL・AWS公開も未完。
広場輪郭や歩行制限の変更なし。交通検索も変更なし。
