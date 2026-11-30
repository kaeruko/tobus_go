# 孤立歩行網のPBF照合結果（2026-11-30）

ユーザー実行の component-source-audit.json SHA-256:
407f40fc6321e67e6e332944b67ec465001b51e3ae44a2a6263904526e52077e。
固定network/PBFのSHAが一致。20有向閉集合（10組の往復）、277ノード、
53 way、299 source link。276 included、23 excluded、eligible missing 0。
対象の監査範囲に限る。全域コンパイラの完全性保証ではない。

除外23区間:
- area=yes/highway=pedestrian 14（4 way: 184295768,304664890,485785279,1057128737）。
- foot=no 3（601267951,958539577）。
- indoor corridor 2（508395258,1431502261）。
- trunkで明示歩行許可なし 2（146051821,1204961441）。
- barrier=turnstile 2（1089025003,1408941838の各端点）。

| 閉集合 | 往復ケース | node数 | 境界 |
| --- | ---: | ---: | --- |
| 野方 | 2 | 4 | highway共有境界なし |
| 大崎広小路 | 4 | 2 | indoor corridor |
| 西新宿 | 2 | 2 | pedestrian area |
| 東京 | 12 | 45 | foot=no |
| 川口 | 4 | 2 | highway共有境界なし |
| 戸田 | 2 | 102 | pedestrian area |
| 西武園 | 2 | 11 | turnstile |
| 武蔵五日市 | 4 | 4 | pedestrian area/corridor |
| way 1057128734 | 4 | 2 | pedestrian area |
| way 1275028872 | 4 | 103 | trunk |

東京の12件について歩行禁止道路の許可条件は変更しない。
武蔵五日市等の計12件は面状歩行空間による接続の調査対象であり、
回復件数ではない。うち4件は名称未確定施設。
野方・川口の境界なしは元監査のhighway way・共有ノード範囲に限る。
地理的交差、multipolygon、障害物、現地通行可否を証明しない。

audit_pedestrian_areas.py は4面の完全なway参照、共有nodeを持つhighway、
nodeタグと座標、対象wayを含むrelationを抽出する診断専用処理。
面内の障害物、穴、別relationの全メンバーはまだ未調査。面の周縁を
自動的に歩道化する、面内を直線で結ぶ、近傍にスナップし直す、
foot=noを無視するなどは行わない。
ローカルPBFでの新スクリプト実行は未確認。
製品コード・交通グラフ・公開データ・AWSは変更なし。
