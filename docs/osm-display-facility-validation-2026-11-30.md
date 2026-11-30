# OSM徒歩表示の駅・ターミナル対応：実データ検証

後続の [駅全体の明示指定・地上限定経路](osm-display-station-group-access-2026-11-30.md) で地下混在を修正し、池袋を明示指定した30組の屋外表示を取得した。本書は前回候補の原記録として維持する。

2026-11-30。**実装・調査・ローカル候補の準備を進めたが、本番反映可能という判定には至っていない。** 池袋は未解決。新橋の駅代表点限定方式で表示取得が6組増えた一方、そのうち2組に地下区間が含まれた。全7駅のmanifest承認、全OD品質保証、実機確認は未完了。公開・ECR push・Lambda更新は実施していない。

## 入力・保全

mainを維持。開始時HEAD、origin/main、GitHub connectorで読み取ったリモートmainはすべて `5dbdf7a2b189e072ca7dfdae1843ed9a63505894`。SSH照会は環境の通信制限で失敗したため、GitHubのcommit読み取りで照合した。既存のl10n 4ファイル差分と未追跡ベンチマークを保全した。元の差分を破棄・コミットしていない。

原本と全試行は `.automation/osm-facility-access-2026-11-30/`。開始時patch/status、未追跡ファイルコピー、入力一覧・SHA、失敗・中断した試行も残した。既存検証成果物は削除・上書きしていない。

| 入力・候補 | SHA-256 |
| --- | --- |
| 11月24日PBF、525,521,011 bytes | `951b10f04f0405e9d8aa3148902716b2c066523c718fce1f970ea996ec59c4e4` |
| 本番と同じv1、44,651,691 bytes | `747819f74d8742201fb3b3e34ed6f53b5deac547b98baaf618e47d647ba3780d` |
| 最終施設manifest | `7d9283f1750cf0de3578943b525a9426c8bca677e49501f727353dd5fc7d9a1d` |
| 最終v2候補、44,652,205 bytes | `8fe36bd1474237a917c450e58c46f60a930226c21247614e88cd2c6b0b447add` |

PBFは `.automation/osm-display-review-2026-11-29/input/kanto-261124.osm.pbf`、v1は `.automation/osm-existing-lambda-deploy-2026-11-30/context/osm/network.json.gz` を使用。再ダウンロード・PBFからのネットワーク再生成はしていない。候補v2は既存タイルを変更せず施設メタデータを付加したもの。build配下を基準データにしていない。

4,024端点は保存済みの都営バス停3,690点と都営・東京メトロの物理駅334点。全事業者の全鉄道駅という意味ではない。入力coverage SHAは `514703a0e65bb709da85bb276be78d75bdf67a0396ba4f8f80c9aa0f997c02e1`。保存済み本番公開検索レスポンスSHAは `3fbe6b373672f60c2ca551dcdcc02246859e2530484a673d9195bcd1450db98c`。

## 池袋の再現と半径比較

ユーザー提示の公開Places点1組と、実際の都営バス停14点から駅への計15組を分けて照会。本番の全15組でHTTP 200 / `no_ground_match`。初回13.11秒、以後約489〜541ms。初回をAWS coldと断定できる計測ではないが、端末の4秒timeoutには収まらなかった。

GPSの現在地は入力がないため「現在地→浅草雷門」の実機全行程は再現していない。バス停14点のうち実機が選んだ草63の降車poleも特定済みとはしていない。Places点を実際の都営poleと同一視していない。Places座標を含む入力・描画はローカル検証専用であり、manifest・公開候補には含めていない。

| 半径 | Places出発側の候補数 / 最寄り | 駅側の候補数 / 最寄り | 一意な最近投影同士の接続 |
| --- | --- | --- | --- |
| 15m | 7 / 2.279m | 0 / なし | 不成立 |
| 30m | 13 / 2.279m | 0 / なし | 不成立 |
| 50m | 43 / 2.279m | 0 / なし | 不成立 |
| 100m | 118 / 2.279m | 13 / 61.624m | 不成立 |

実際の14バス停は全点15m以内で投影成立、最寄り約0.774〜7.121m。駅側は同じなので全組不成立。100m時も経路がなく、候補が増えるだけで所属・道路の側・正しい出入口は証明できない。全候補組合せでの接続探索ではなく、従来と同じ一意な最近投影の診断である。15m制限の緩和は不採用。

JR池袋stop_area `9240292` の明示所属入口6点は全て既存地上入口条件を満たさない。

| OSM入口node | 原本での理由 |
| --- | --- |
| 6225721271（東口中央37） | way 665091033はtunnel=yes、layer=-1、level=1。階層不整合のfixmeも存在 |
| 6225800918（14） | highway wayとの接続なし |
| 7093641010 | way 759423819はindoor=footway、level=2でコンパイラ対象外 |
| 7093646691 | way 759422942はlevel=1、tunnel=building_passageで非地上 |
| 7093652767 / 7093652768 | 地下のMain Footway、layer=-1 / level=-1 |

単純な同条件再生成では地上入口は増えない。外側の実在地上ノードへの対応と階層の確認を先に行う必要がある。OSM原本で必要な接続が欠ける場合は、出典付きのOSM整備または別の明示的レビュー方式が必要で、それにより採用対象・ノードが変わるときに表示成果物を再生成する。未確認通路の追加、levelの推測修正、西側地下鉄入口をJR東側入口として代用することはしていない。

## 施設整備と採否

OSMの[入口タグとstop_areaの説明](https://wiki.openstreetmap.org/wiki/Tag%3Arailway%3Dsubway_entrance)を確認し、所属は距離ではなくrelation membershipと建物外周ノード共有で抽出した。全対象範囲で施設way 717、関連relation 959、入口候補9,447、うち既存地上ノードとの完全一致4,196。入口候補には一般建物のentranceも含む。116件の駅建物manifest候補と109件の不採用理由を保存したが、116件を確認済み施設として配布していない。

次表は同名の各事業者・別駅を分離したstop_area所属の集計。近隣にあるだけの入口を数えていない。入口数は所属確認の基礎であり、全点の物理接続承認を意味しない。

| 名称 | OSM駅node数 | stop_area数 | 明示所属入口 | 地上node一致 |
| --- | ---: | ---: | ---: | ---: |
| 池袋 | 6 | 6 | 33 | 21 |
| 新橋 | 4 | 4 | 27 | 25 |
| 浅草 | 4 | 4 | 16 | 15 |
| 押上 | 2 | 2 | 7 | 6 |
| 東京 | 5 | 5 | 24 | 17 |
| 新宿 | 5 | 5 | 86 | 69 |
| 渋谷 | 5 | 5 | 29 | 23 |

確認済みmanifestはJR新橋の建物way `181032491` 1施設・地上5入口に限定。駅node `4011643453` と入口全5点が同じJR stop_area `9243781` に所属し、建物外周上で、元ネットワークnode ID・座標が完全一致する。[JR公式構内図](https://www.jreast.co.jp/estation/stations/877.html)も参照した。公式図から座標や構内線を採取していない。

池袋の粗い建物形状とJR所属外の西口地下鉄入口、浅草の商業施設・東武・地下鉄の混在、渋谷のJR・京王・地下鉄や旧駅施設の対応は保留。東京・新宿・押上もrelation別の入口基礎データと地図は保存したが、端点と施設範囲の対応承認は未完了。

広域化には、今回の全域抽出→明示所属・地上ノード照合→施設領域/事業者/入出方向レビュー→決定ファイル→manifest→同一入力比較を再利用する。交通端点の施設ID対応は、事業者・公開識別子等の根拠付きcrosswalkが必要。名称一致や近さだけで別事業者の入口へ結び付けない。

今回の範囲抽出はタグ付きstation/building wayとstop_area/siteの候補に限る。multipolygon外周・穴、複合用途建物の全形状を自動復元していない。東京などで単純な駅建物wayが採用されないことを、OSMに駅施設範囲が存在しない根拠にはしない。全域拡張時はこれらを追加調査し、現行の穴なし単純polygonスキーマで表現できない範囲を捏造・矩形化せず保留する。

## 15m優先設計の検証と変更

新橋のOSM JR駅代表点は15m投影に成功するが孤立断片につながり、施設判定が使われず表示未取得となった。施設全体を入口優先にした最初の候補では、建物内の銀座線入口node `6232992505` の正常な表示までJR銀座口に置き換わった。コンテナの固定ケース3で検出し、この案を不採用にした。

最終実装は `access_policy=reviewed_entrances` と `priority_points` の両方を明示した施設だけ、OSM駅代表点の完全一致座標で入口を優先する。今回はJR新橋1点のみ。近い座標へ拡張せず、他の入口・一般点は従来の15m投影を維持する。重複領域は未取得。無効なpolicy、優先点欠落、不正座標はfail-fast。manifest生成でもPBF・抽出物SHA、同じstop_areaへの所属、入出専用入口の除外を確認する。Google Places点の恒久登録はしない。

APIの候補・検索指標は変更しない。表示JSONのschemaはv1を維持し、入口使用時のendpoint_accessとoffsetにより未確認端点区間を区別する。駅代表点から入口までの線や構内経路は生成しない。旧v1および優先指定のない既存manifestの動作は維持する。新しい優先メタデータを含むv2は対応コードと同時配置が必要。

## 取得率・退行・品質

| 同一条件の比較 | 現行v1 | 最終候補 |
| --- | ---: | ---: |
| 都営バス停端点 | 3,602/3,690（97.62%） | 同じ |
| 都営・Metro駅端点 | 308/334（92.22%） | 同じ |
| 保存済み実検索徒歩区間（7組、8出現） | 6/7 | 6/7、JSON差分0 |
| 7駅のOSM駅点→近隣バス停3点・両方向の診断OD | 84/186 | 90/186 |
| 上記診断ODの既存available | 84組 | 84組全てJSON完全一致 |
| 新橋のOSM JR代表点の診断OD | 0/6 | 6/6 |
| 新橋固定HTTPケース | 3/4 | 4/4、元の正常3組はJSON完全一致 |
| 池袋の公開点・実バス停→駅 | 0/15 | 未解決 |

OSM代表点の診断ODは実際の検索で選ばれた徒歩区間とは分母が異なる。48.39%対45.16%（+3.23ポイント）は限定した診断集合であり、全地域のユーザー取得率を意味しない。今回採用した建物範囲内に既存4,024端点はなく、施設manifest追加だけではそれらの接続率は上がらなかった。座標による施設包含だけの方式には到達範囲の限界がある。

改善6組の線分を元ネットワークで監査すると4組は全線分に地上一致があるが、バス停737.5を使う両方向2組は地下way `665666756` / `665666758`（tunnel=yes、layer=-1）を通過する。**地上入口一致を地上経路品質の保証として扱わない。** 地下混在は未解決であり、反対側出口・屋内接続を含め全OD品質を合格としない。既存方式にも非地上edgeの通過があり、端点groundと経路全体groundの区別が必要。

Python 23件通過。入口優先、完全一致外の点、別入口維持、重複領域、未知policy、方向性、未確認構内移動、SHA、表示API異常、実検索結果不変を含む。Flutter表示サービス7件通過。複数徒歩区間の一致端点での結合と、中間欠落・不一致を直線で補わないことを確認。実機全行程での新しい表示確認は未実施。

## 応答・メモリと検索不変性

現行本番imageと候補をローカルDockerで3,008 MiB、1.7 CPU、swapなし、read-only、tmp 512MiBの同条件で比較。既存のSHA確認済み交通グラフとcompiled GTFSを読み取りで再利用し、同じS3取得置換とRealtime停止条件で実app factory / route endpointを使用した。探索関数の差し替えはしていない。候補imageの製品コード差分は表示専用2モジュールと表示データ・noticeのみ。

| ローカル同居計測・1試行 | 現行 | 最終候補 |
| --- | ---: | ---: |
| 起動→ready | 5.812秒 | 6.170秒 |
| ready後の初回表示HTTP | 616.8ms | 651.4ms |
| プロセス最大RSS | 1,682,825,216 bytes | 1,681,453,056 bytes |
| 検索3例、初回 | 767 / 883 / 798ms | 782 / 987 / 886ms |
| 検索3例、表示後 | 580 / 928 / 690ms | 643 / 982 / 672ms |
| 表示32要求+検索1要求の並行HTTP | 全200、表示最大30.46ms | 全200、表示最大20.98ms |

検索3例の候補・順序・乗換・運行・距離・時間・運賃を、image間と表示取得前後でJSON比較して一致。除外はelapsed_secondsと表示step UUIDのみ。交通エンジン、交通データ、設定の変更は行っていない。少数試行の実測であり性能同等・全検索不変を一般化するものではない。

Windowsの単体計測はv1ロード約389ms、7徒歩組の同一要求70回cache-hit p95約0.0100ms / p99約0.0107ms。これはネットワークやLambda応答時間ではない。2ネットワークを同時保持した比較プロセスのRSS約217MB、最大working set約350MBをLambdaの追加メモリとして解釈しない。AWSで候補cold/warm/p95/p99は未計測。4秒以内のcold表示を保証しない。

## 公開・反映・ロールバック準備

[OSMの帰属・ライセンス説明](https://www.openstreetmap.org/copyright)に基づく候補データ一式を `public-candidate-hold/` に保存。network、facilities、artifact-manifest、ODbL notice、SHA256SUMS、対応ビルドコード3ファイルをallowlistで収録。Google Places点、実バス交通データ、AWS構成、利用者情報は収録しない。`release_ready=false` と `public_distribution_ready=false` を明示。既存公開v1 Releaseは変更していない。

ローカルimage `toeigo-osm-facility-review:20261130-exact-notices` に同じコード・データと候補notice/manifestを同梱し、image内SHAを照合した。性能・検索検証済みimageとの製品コード/表示データは同一で、追加差分は配布メタデータのみ。ECRには送っていない。

反映前に次を満たすまでHOLDを解除しない。

1. 池袋の正しい施設・地上入口・階層対応、残り6施設の必要範囲、地下混在・反対側出口を解決し、実機と同一ODで再検証する。必要なら表示専用データだけを再生成する。
2. main/remote/対象API差分、成功CI、4,024端点、実検索区間・検索JSON、性能・メモリ、最終image内コードとデータSHAを再照合する。今回の固定main/過去CIを次回の合格として流用しない。
3. 新しいODbL配布先とnoticeを準備し、別成果物として匿名ダウンロードSHAを検証する。現在のHOLD候補を無検証で既存公開添付へ上書きしない。
4. `TOKYO_API_AUTO_DEPLOY=false`、現行Lambdaのimage digest / RevisionId / 設定・交通参照を読み取り保存する。本検証時はfalse、現行code digestは `b06cbb0ac58618fbd664147abc995d8eddbbad775d026a9ec84cf6d841279a46`。次回も現行状態を読み直す。
5. **本番反映の承認を得た後だけ**、検証済み候補を既存ECRへpushしdigestを確定。再確認したRevisionIdを条件に既存Lambdaのcode imageだけ更新する。設定・S3・新規リソースは変更しない。従来のmanual_deploy.pyは旧revisionに固定されているので無改変で流用しない。
6. health、既存検索JSON、固定表示と承認済み改善ケース、設定・交通参照・auto deploy falseを前後比較する。失敗時はその候補digestとRevisionIdが現在も一致することを確かめ、直前に保存した旧imageへcodeだけ戻す。他者更新があれば上書きせず停止する。

旧v1のimage・データを一組で復旧する。新しいv2だけを旧バリデータへ渡す切戻しはしない。手順は準備したが実際の反映・ロールバックはしていない。

## 証跡と再現コード

原本ディレクトリは `.automation/osm-facility-access-2026-11-30/`。

- `verified-inputs.json`、開始時patch/status、`initial-untracked/`：再開用保全。
- `inventory-filtered/inventory.json`、`incident.json`、`non-ground-source.json`：固定PBFの出典・所属・階層。
- `review-attributed/`：帰属付き7駅の地図と未承認候補。近隣入口を描いているが、所属は別途relationで判断する。
- `review-decisions-final.json`、`reviewed-facilities-final.json`、`reviewed-network-exact-v2.json.gz`：最終レビュー決定と候補。
- `production-public-diagnostic.json`、`bus-radius.json`、`baseline/`：池袋の再現。Placesを含むため公開候補から除外。
- `compared-exact/`、`policies-exact.json`、`final-audit.json`：全端点・7実徒歩組・186診断ODと品質判定。
- `comparison-maps-exact/shimbashi-before-after.png`、`ikebukuro-radius-local-only.png`：前後描画と半径比較。後者はローカル検証専用。
- `coexist-final/`：成功した同居検証・検索JSON・計測。`coexist/` は広域優先による退行の失敗原本、`coexist-exact/` は意図した未取得→取得の旧期待値不一致記録。成功扱いに書き換えていない。
- `public-candidate-hold/`、`packaged-image/`：未公開の配布候補と内容SHA確認。
- `final-python-tests-complete.log`、`flutter-display-tests-verified.log`：成功テスト。最初のfixture準備誤り・実行環境問題のログも別名で残した。

再現用スクリプトは `api/benchmarks/osm_display_facilities_2026_11_30/` の各docstringと `--help` に入力・出力条件を記載。出力は新規パス必須。extract/review/incident/trace_levelsはSHA固定入力を使用し、manifestは決定ファイルと原本SHA・所属を確認、enrichはv1とmanifestのSHAを確認する。coexistは既存ローカルimage・入力を再利用するだけで本番操作を含まない。

機密のAWS情報・本文ログは本書へ転載していない。技術的結論は、半径拡大と施設全体優先を不採用、明示的なOSM代表点限定方式は実験候補として保持、池袋と経路階層品質の解決まで本番保留、である。
