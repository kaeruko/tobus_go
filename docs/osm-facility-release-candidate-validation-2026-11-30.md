# 424施設候補の製品コード検証結果

ユーザーのローカル prepare_release_candidate.py 完了ログ（2026-11-30）。
candidate SHA-256 916ec00092fb085a7ef0018c07d4b8503194899b390b17c6062960da698bcba9。
plan SHA-256 c02506a146b7c84ab93a4a3f83e975f4ba0185de973dbbdf5ac72cd692da3508。
source SHA-256 faed6039f01912e7a91be5f38f4c27b48abbc56886d139eb81a5696c1114e66e。
424施設、1486入口、全424サンプル、421施設で成功。
固定2744件: available 2348 / not_offered 358 / no_walkable_connection 36 /
same_ground_node 2。追加96件: available 90 / no_walkable_connection 6。
通常座標1820件完全一致、54433タイル不変。
全期待値一致でローカルartifact生成・再ロード完了。
artifact本体は未受領、上記はユーザー実行ログの記録。
対象内接続2440/2482、固定母集団で2350/2744。対象外を成功に含めない。

CI 46443225065 はPython API等5 job成功、Flutter analyze/Android、
iOS、Windows AABの3 job失敗。Dartの新ID正規表現の文字列終端欠落が
analyzeログで確認されたため、その1行を修正した。新CIは未確認。
道路・施設データの変更なし。旧クライアントとのcatalog互換性、
Docker性能、実機、公開順序、ODbLは未検証。
AWS反映とデータ公開は引き続き未承認。
