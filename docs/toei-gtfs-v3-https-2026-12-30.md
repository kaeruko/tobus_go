# 都営GTFS v3 実URL・Android確認結果

2026年12月30日 JST。GitHub main と作業開始時HEADは 8aba1abc65f1332f71d5d3b2547d817cf02f74ee。[pushのCI](https://github.com/kaeruko/tobus_go/actions/runs/52701126338) が completed / success であることを確認後に着手。本番変更・push・共有Drive変更なし。既存の回帰試験、週次試験、性能試験は再実施していない。

## 実URL

米国西部オレゴンの専用Regional API Gatewayから候補Lambdaを呼び出した。接続元を検証用IPv4のみに制限し、GETとPOSTを使用。既存の隔離用Python 3.11イメージにmainのAPIソースと既存の新旧OSM表示資産を重ねた。候補イメージdigestは sha256:e0b677a9311a0d0c5333e4fb51e9f16ce13b6885616024795fdbb08f7a426d38。12月30日版の検証済み7資産を再利用し、専用バケット内で模擬承認を使用した。この記録を本番の承認原本に転用しない。

| 対象 | 結果 |
|---|---|
| 起動・世代 | /healthz と /warmup はready。開始・終了時のhealth、S3のstateと固定manifest、Lambda設定、経路応答の原本ヘッダーが整合 |
| 原本ZIP SHA-256 | cd856ea5dc6f4cef2bbd96a14e0d785ff4fcce093ae3969e291f192cdbbf3a1a |
| 隔離公開manifest SHA-256 | 6318a77b3bd764a1f579240ee9e43ec4edf84339753dc1199bd5283fd7b47995 |
| 代表API | 東京、12/30 10時、乗換少なめ、路線070直通55分。/fare/apply の都営乗車証適用後0円。葛西駅前0307-04・秋26の /bus/next は33件 |
| Explore | 旧ODPT既定とGTFS指定の編集内容はそれぞれ固定スナップショットと一致。27標柱。上野付近（35.7121, 139.7774）は両方78候補 |
| 画像 | 実URLで30種類、合計45,355,204バイト。全てHTTP 200、画像形式、復号、元ファイルのSHA一致 |
| 権限 | 専用ロールに専用バケットの content/explore/tokyo/images/* の GetObject を追加。実画像取得成功。実ロールのIAMシミュレーターは対象30件読取許可、画像書込・削除と対象外2キーの操作は暗黙拒否、計96判定一致 |

## 徒歩表示

新橋0737-01→0737-05は旧クライアントと nonblocking-v1 の両方で available、各16点。Androidの経路表示では後者のヘッダー付き応答を使い、徒歩2区間の要求がHTTP 200。CloudWatchで7点と14点の available を確認した。

水産仲卸棟2598-04と豊洲市場2597-01・02、水産仲卸棟2598-01・02・03の往復計10方向は全て no_ground_match。12月30日版に2598-04は存在しないため、保存済み座標で表示APIを調べた。通行可否や現地での経路は未確認。最初の方向で検証用スクリプトが非表示応答にも points を要求して停止した。既存の応答仕様を確認し、保存済み応答と残り9方向について点列が存在しないことを確認。表示可能扱いにはしない。再登場時に市場内の出入口と通行制限を照合する必要がある。

## Androidと配布物

Android 16、Pixel_7_16GB エミュレーター。既存の東京版がないことを確認し、東京debugの API_BASE を一時HTTPSに指定。端末位置情報を許可せず、デバッグ版のローカル設定に上野付近の座標を投入。warmup、Exploreの一覧と到達候補の実通信をログで確認。上野駅前から約29m、78候補、押上の詳細で写真2枚と英語キャプションを確認した。

地図の確認用に、実URLから取得した徒歩付き候補1件を今回のデバッグ版のお気に入りに投入した。お気に入りから上23の経路詳細と拡大地図を開き、バス線、徒歩の点線、地図タイルとOSM帰属表示を確認。端末での住所入力からの一連の検索、ストア実機、実配信RTは今回の確認範囲外。

配布版は lib/root_gate.dart の起動処理で共有設定が優先され、デバッグ用上書きを使えない。[移行・切り戻し手順](toei-gtfs-v3-prelaunch-2026-12-30.md)に、初回本番切替直後の両OS確認、週次再開前の判定、期限超過・不合格時の復元を追記した。実機試験の延期を承認記録の偽装で代替しない。本番ロールの画像読取権限と表示ネットワークの配置は今回の一時環境と別に確認する。

## 撤去・費用・記録

自動承認の利用上限による中断後に最終照合と撤去を再開。21:00 JSTに専用API Gateway、Lambda、IAM、S3、ECR、CloudWatchロググループの不在を確認した。停止していた同じAVDを一時起動し、APKのSHA一致を確認した上で一時デバッグ版を撤去して再停止した。

ログ上はLambda 102回、171.9348125 GB秒。小規模な一時ストレージと転送量から、追加費用は概算0.10米ドル未満を見込む。請求確定額は未確認。

原本は .automation/toei-gtfs-https-2026-12-30/。ci.json、served-manifest.json、env.json、first/、rest/、android-route/、image-iam.json、endpoint.log、nearby.png、detail2.png、expanded.png、zoom.png、map.log、cloud-*.json、cleanup.json、android-cleanup.log を参照。端末ログは端末時刻、AWSログはUTC。検証用スクリプトや実データはコミット対象外。
