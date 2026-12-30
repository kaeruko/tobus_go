# 都営GTFS v3 最終確認票とコミット範囲

追記　[最新mainのCI・実URL・Android検証結果](toei-gtfs-v3-https-2026-12-30.md)と[配布版の切替直後の確認手順](toei-gtfs-v3-prelaunch-2026-12-30.md)を優先する。以下は旧HEADでの確認票。配布版で接続先を端末限定にできない場合、共有設定を維持し、初回本番切替直後の両OS確認と失敗時の復元を移行承認に含める。

2026-12-30。**本番移行は保留**。この文書は手順と静的レビューの記録。端末操作、実URLへの通信、再配備、テスト実行、ステージング、コミット、pushは行っていない。[実AWSの週次検証](toei-gtfs-v3-aws-weekly-2026-12-30.md)と[既存の回帰記録](toei-gtfs-phase4c-review-2026-12-30.md)を再利用する。移行・復旧の操作は[別紙](toei-gtfs-v3-prelaunch-2026-12-30.md)に従い、ここでは未確認の境界だけを扱う。

## 1　検証前に揃えるもの

1. 週次試験環境は撤去済み。現在の本番はv2。承認済みの隔離HTTPS接続先に、移行予定イメージと通常の native-v3-production、対象の固定manifest、画像、徒歩表示ネットワークを揃える。新規AWS作成は今回の範囲外。公開URLを用意できなければ実URLの項目は未確認とする。
2. 配備記録から期待する原本ZIP SHA、固定manifestのバイト列のSHA、APIイメージdigest、徒歩表示ネットワークSHA、画像一覧を控える。API応答自体を期待値の出所にしない。試験用の模擬承認や前回の一時バケットのSHAは流用しない。
3. Lambda環境変数の読取では OSM_DISPLAY_NETWORK_SHA256 と OSM_DISPLAY_LEGACY_NETWORK_SHA256 は未指定。イメージ内のENVや同梱資産はこの読取では判別できない。実際の候補イメージで PATH と SHA256 の対、ファイルの実在、旧版用設定の有無を確認する。標準 api/Dockerfile だけでは外部の表示ネットワークの同梱は保証されない。経路探索の300m徒歩辺とは独立した確認である。
4. 週次試験の infra/toei_v3_iam.py のAPIロール単独では content/explore/tokyo/images/* を読めない。候補の実効ロールとバケットで必要な画像の GetObject が可能か確認する。権限や資産の不足は公開前に解消が必要。ここではIAMを変更しない。
5. 原本保存先は .automation/toei-gtfs-device-YYYYMMDD/ の android、ios、https、osm、explore。各行に端末・OS、配布元、バージョンとビルド、JST、GTFSとmanifest両SHA、操作、期待値、結果、証跡ファイル名を記入する。認証情報、端末固有ID、実際の自宅位置は保存しない。

## 2　実URLの確認

通信は承認された隔離先だけに限定する。TLS検証有効、リダイレクト追従なし。X-App-City は tokyo、Cache-Control は no-cache。次の例は実行手順で、今回未実行。PowerShellで環境変数 QA_BASE、QA_SOURCE_SHA、QA_RELEASE_SHA に事前確認した値を指定し、リポジトリの api ディレクトリで実施する。

```powershell
$ErrorActionPreference = 'Stop'
$base = $env:QA_BASE.TrimEnd('/')
if ($base -notmatch '^https://' -or $env:QA_SOURCE_SHA -cnotmatch '^[a-f0-9]{64}$' -or $env:QA_RELEASE_SHA -cnotmatch '^[a-f0-9]{64}$') { throw '確認済みの隔離URLと両SHAが必要' }
$h = @{'X-App-City'='tokyo'; 'Cache-Control'='no-cache'}
$ready = Invoke-RestMethod "$base/healthz" -Headers $h -MaximumRedirection 0 -TimeoutSec 25
if ($ready.ok -ne $true -or $ready.status -ne 'ready' -or $ready.gtfs_sha256 -cne $env:QA_SOURCE_SHA -or $ready.gtfs_release_sha256 -cne $env:QA_RELEASE_SHA) { throw '世代不一致' }
python -B -c "import os,production_health_probe as p; print(p.verify_published_routes(os.environ['QA_BASE'],os.environ['QA_SOURCE_SHA']))"
if ($LASTEXITCODE -ne 0) { throw '実URL応答不合格' }
```

- 上記の既存プローブは /healthz、/warmup、POST /route、POST /fare/apply を通す。実URLの経路でヘッダーが消えないこと、HTTP 200、東京、ready、X-ToeiGo-GTFS-SHA256、路線070直通、乗車証適用後0円を確認する。API直呼びでの既存試験を繰り返さない。対象日はJST当日なのでGTFSの有効期間に注意。最後に /healthz の両SHAを再照合する。
- 端末の同一操作に対応するログで /bus/next と /bus/location を追う。前者は葛西駅前0307-04・秋26（081）の方向と発時刻、後者は当日運行便の route_id、trip_id、乗車標柱と出発日時を使う。位置情報は取得時刻・便・地図位置を照合し、実配信がない時間帯は未確認とする。旧版からのリクエストを勝手にGTFS指定に変えない。
- 503、HTML応答、別ホストへの転送、誤った都市、世代混在、想定外の4xx、通信失敗は記録し、その時点で依存する確認を止める。失敗を隠す再試行や本番URLへの切替は行わない。

## 3　配布済みAndroid・iOS

| 端末 | 開始時の記録 | 復帰と再起動 |
|---|---|---|
| Android | Google Playから配布された東京版。設定のアプリ情報とアプリ内の版、配布履歴のversionCode、OSを照合 | ホームへ移動して復帰し、その後「強制停止」から通常起動。ストレージは消去しない |
| iOS | App Store配布版。端末設定のiPhoneストレージ、アプリ内の版、配布履歴のビルド番号、iOSを照合 | ホームへ移動して復帰し、その後Appスイッチャーで終了して再起動。アプリを取り除かない |

1. 現行配布版と手元に残るサポート対象旧版を各OSで扱う。1.0.52+59、1.0.53+59、1.0.54+61は過去のモデル確認版で、ストア実配布の証明にはならない。確認できないビルドは未確認とする。
2. 既存v2の履歴とお気に入りを保存する。葛西駅前・秋26、浅草雷門から平井七丁目、鉄道を含む新宿線の経路を用意し、乗車方向、時刻、運賃、地図を撮影する。既存の証跡があれば利用する。
3. lib/root_gate.dart は共有ランタイム設定やDriveのURLを読む。端末だけを隔離先へ向けられる既存の正規手段がある場合に限り接続し、サーバー側の時刻・要求で確認する。共有設定の書換え、証明書検証の解除、再ビルド、TestFlight・デバッグ版への置換はしない。接続先が固定なら配布済み端末のv3確認は保留し、接続先を隔離できる方法を別途決定する。
4. v3で同じ履歴・お気に入りから再検索。新規検索との方向、運行日、乗降箇所、普通運賃と乗車証の表示を比較。未算出を0円としない。日本語・英語、位置情報の許可と拒否、バックグラウンド復帰、完全終了後を確認する。誤った標柱への誘導、クラッシュ、旧世代と新世代の混在は不合格。
5. 12/27版の保存候補で確認できる場合のみ、路線191・12/29 07:20の水産仲卸棟→新豊洲駅前を参照する。12/30版では2598-04と2589-03が消える。保存済み項目は別標柱へ無断で読み替えず、利用不可の表示や再検索が可能なこと。過去日を選べない版では対象を現行の差分に置き換えるか、未確認と記録する。終了時は端末限定の接続変更を戻す。

## 4　OSM徒歩表示

保存済み .automation/gtfs-design-2026-12-28/osm.json と complete.pkl より、未解決は12/27版の水産仲卸棟2598-04（35.645069, 139.782138）を起点・終点にした以下の5組。新豊洲駅前の既確認6方向は再試験しない。

| 相手標柱 | 緯度 | 経度 | 必要な方向 |
|---|---:|---:|---|
| 豊洲市場 2597-01 | 35.643522 | 139.784051 | 往・復 |
| 豊洲市場 2597-02 | 35.643421 | 139.784154 | 往・復 |
| 水産仲卸棟 2598-01 | 35.645227 | 139.781963 | 往・復 |
| 水産仲卸棟 2598-02 | 35.645137 | 139.781857 | 往・復 |
| 水産仲卸棟 2598-03 | 35.644958 | 139.782029 | 往・復 |

1. 地図の徒歩区間を開き、配布版が送るGET /display/walk-geometry の start_lat、start_lon、end_lat、end_lon を記録。逆方向は始終点を交換する。端末で選べない方向は同じ実URLの座標指定で確認し、端末表示は別欄に残す。旧版のヘッダーなしと対応版の X-ToeiGo-Walk-Display 値 nonblocking-v1 を取り違えない。
2. 過去の10方向は全て no_ground_match。実際に歩けるかを市場の案内図・歩行者出入口・現地の通行制限と照合する。available は点列の向き、歩道、横断箇所、階層、敷地境界、地図への描画を照合。車道横断や立入禁止区域を通る誤案内は不合格。
3. 非対応時は架空の直線を出さず、バス・鉄道・残りの地図が使えること。no_ground_match は描画成功に含めない。HTTP 503 unavailable は配備設定の問題として分離する。12/30版で標柱自体が消えた場合は現行の非掲載と過去の未解決を区別し、再登場時の扱いを決めるまで未解決のまま残す。

## 5　Explore

1. 配布版と同じくID指定を省略し、GET /explore/content と GET /explore/reachable?lat=35.645069&lon=139.782138 を確認する。既定はODPT。新豊洲駅前（35.648836, 139.790092）と上野駅前も地図から選び、日英名称、ピン、路線略称、行先、詳細への遷移を確認する。
2. 不一致の場合のみ id_namespace=gtfs の応答と比較する。12/27版の市場は旧ID側の最寄り2598.3と22候補、GTFS側は2598-04と23候補。旧版に存在しないIDを作らない。候補数は当日の便数と異なる。
3. 12/30版の保存済み旧IDビューは27標柱・画像ファイル30種類。実候補の編集原本と照合し、各 images[].file をURLエンコードして GET /explore/content/image?file=... を確認。画像のHTTP 200、Content-Type、実際の復号、画像と乗車方向・コメントの対応、サムネイルと詳細の一致を記録する。例として上野駅前131.2の英語キャプションは保存データで Ueno Stret。編集原本の誤記と表示不具合を区別する。画像404ではS3キーと権限の両方を確認する。
4. バックグラウンド復帰と再起動後に、消失した標柱の写真、旧位置のピン、別方向のコメントが残らないことを確認。通信成功だけで表示合格としない。

## 6　87ファイルの静的レビュー

基準mainとGitHub mainは 5301227424df0fb0d4026e696c63f5b9b89d7140。保存済み main-weekly.patch のSHA-256は 7424bdafc1596852acaff608697ce0c122b30495444337aaa7fb2322df400e24。変更20、新規67。パッチの各GitオブジェクトID接頭辞と現物が全て一致。ステージ済み0。今回の確認票は87件の集計外。

| 分類 | 件数 | コミット判断 |
|---|---:|---|
| 01-core | 42 | 本体・IAM生成・関連試験。試験が直接importする verify_toei_gtfs_native_stage.py と audit_toei_gtfs_realtime.py を含める |
| 02-workflows | 2 | CIと旧配備の安全条件を独立レビュー。本体と同じ公開単位に含め、保護条件がない中間状態をpushしない |
| 03-tools | 25 | 再利用用検証ツールとして別コミット。試験専用のAWS作成・撤去、模擬承認、直接invokeを本番実行経路に入れない。api/.dockerignore の benchmarks/ 除外を維持 |
| 04-reports | 17 | 技術記録として別コミット。入力v3とトポロジーv2の2報告に個人PCの絶対パスがあるため共有前に相対表記に整理する |
| 05-standalone | 1 | test/display_walk_geometry_live_test.dart は通信のアイドルタイマー停止、フレーム待機、描画検査強化。週次の実装には不要。既存変更を削除せず別コミットへ分離 |

集計原本と各グループの全パスは .automation/toei-gtfs-final-scope-2026-12-30/ の inventory.json、01-core.txt〜05-standalone.txt に保存。実行用44件、独立管理42件、別件1件。toei-rt.pb は元から未追跡で87件の外。原本・ローカル証跡・ZIP・認証情報とともに対象外とする。追加行の典型的なAWSキー、GitHubトークン、秘密鍵形式には一致なし。検証ツールの固定AWSアカウント番号は誤操作防止の照合値で、認証情報ではない。公開先の範囲を確認する。今回の操作ではファイル移動や修正、git addをしていない。

### 配備条件

- 読取時点で TOKYO_API_AUTO_DEPLOY は false。通常のPRとmainへのpushでCIから本番へ自動配備されない。CI自身はcontents読取のみ。iOS・Android配布は手動起動。
- 同一リポジトリのmain pushに対するCI成功と変数trueが揃うと自動配備が候補になる。mainでの手動実行は変数と独立し、dry_run=false で書込み経路に進む。既定はtrue。Environmentの保護はブランチ制限のみで、必須レビューはない。条件式は文字列true以外を許すため、入力欠落時の保護を当てにしない。
- 現在のデータ基準 74b4eae473adf6455354caf06b3a96aeccc31361 に対し、差分には監視対象の api/toei_engine.py、api/gtfs_loader.py、api/gtfs_state.py がある。旧配備はグラフ差分で停止する想定。基準変数を変えて通さない。v3稼働中の旧コード単独更新を拒否する検査はローカルだけで、既存のGitHub mainにはまだない。
- push承認時は対象ファイルの明示リストとステージ差分、リモートHEAD、変数false、待機中の配備や旧ジョブ再実行がないことを確認。別承認後に限りpushし、対象SHAのCIと東京API配備skipを記録する。旧配備workflowを移行手段にしない。
