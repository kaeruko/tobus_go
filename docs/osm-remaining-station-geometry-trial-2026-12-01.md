# 新宿・東日本橋のローカル徒歩描画試験（2026-12-01）

STEP 54のユーザー提示ログで、新宿のE27 stop_area relation 7929876（駅ノード2389826024、7入口）、東日本橋のA15 stop_area relation 9268551（駅ノード7791591074、6入口）を確認。STEP 55のユーザー提示ログで13入口すべての固定地上ネットワークへの正確なノード接続を確認。東日本橋は既存424施設のどの入口グループにも未採用。旧新宿グループを参照する既存IDは丸ノ内線新宿のみ。

試験では新宿出口6/7のみ（京王公式2026年3月案内 https://www.keio.co.jp/news/update/announce/announce2025/pdf/20260305_Nsinjuku_esc.pdf 、都営公式 https://www.kotsu.metro.tokyo.jp/subway/stations/shinjuku.html 、E01/E27区別 https://www.kotsu.metro.tokyo.jp/subway/map/shinjyuku.html ）、東日本橋B1〜B4のみ（固定OSMの単独駅名、都営公式 https://www.kotsu.metro.tokyo.jp/subway/stations/higashi-nihombashi.html ）を対象とする。未確認の入口は追加しない。新宿は既存グループの入口と意図的に重複する試験用の明示的ビューであり、公開カタログへの採用ではない。東日本橋の300mは明示ID選択後の誤指定防止用の試験半径で、駅同定・徒歩接続のための距離推定ではない。

固定424施設版をメモリ上でのみ拡張し、既存施設・242駅ID・道路グラフを保持。過去10ケースから新規IDが関わる徒歩区間を再生し、ID照合率と実際の描画ステータスを別々に報告する。描画不能を別方式で再試行しない。ファイル生成、runtime loader変更、AWS操作、公開デプロイなし。実行未確認。
