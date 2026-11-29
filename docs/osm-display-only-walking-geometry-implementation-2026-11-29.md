# 表示専用OSM徒歩ジオメトリのローカル実装・検証

main `4473c259d3e97262881878feb166f3633dc485ba` の作業ツリーで実装した。検証完了時点ではコミット・push・本番反映を行わず、今回の変更を未ステージで保全した。既存のステージ済み18ファイルの差分は開始時と完全一致した。本報告はそのローカル検証結果を記録するもので、本番配信の承認記録ではない。

## 動作

既存検索が返した候補の徒歩線分に対して、地図の初回表示後に `/display/walk-geometry` を非同期要求する。端点は確定済みの徒歩区間から読み、駅・停留所・出口の再選択は行わない。折れ線は地図内の一時的な表示モデルに合成し、元のCandidate、steps、候補順、乗換判定、運行データ、徒歩距離、所要時間へは書き戻さない。

取得中・503・タイムアウト・未接続の場合、その徒歩線は描かず、「取得中」または「徒歩経路未取得：線は表示していません」を示す。バス・鉄道の線は維持する。区間種別がない旧形式の地図は灰色の概略線として明示し、実際の徒歩経路として扱わない。

成功時は青い徒歩点線と `© OpenStreetMap contributors` のリンクを表示する。OSM投影点と元の端点を結ぶ短い直線は歩行路として描かない。「地上徒歩線の参考表示。駅構内・端点との接続は未確認。距離・時間は検索結果のままです」と併記する。

## 既存実装の再利用と変更範囲

- `api/build_display_walk_network.py`: 既存の `load_config()` と `compile_network()` を使って、交通グラフとは独立したgzip JSON成果物を作る。SHA照合に失敗した入力や既存出力への上書きは拒否する。
- `api/display_walk_geometry.py`: 既存 `snap()` / `routes()` を使い、固定端点の折れ線を取得する。共有交通グラフを読まず、`bind_network()` / `walk_edge()` / `endpoint_graph()` を呼ばない。
- `api/app/display_walk_routes.py`、`app_factory.py`: 独立した読取APIだけを追加。成果物はこのAPIの初回要求で読み込み、既存検索のstartup・route lockには追加しない。
- `lib/services/display_walk_geometry_service.dart`: 別HTTP要求、4秒の待ち上限、同一要求の共有、成功5分・失敗15秒・最大256件のクライアントキャッシュ。キーはAPI接続先・都市・有向端点。サーバー側は成果物ごとの最大512件のLRU。
- `lib/widgets/route_map_preview.dart`: 元データを変えずに描画線だけを合成。候補切替後に古い非同期応答が届いても反映しない。5言語の文言を追加しローカライズコードを生成した。
- API/Flutterテストおよび `api/benchmarks/osm_display_2026_11_29/` に再現用スクリプトを追加した。

成果物が未設定の環境では表示APIは503を返し、検索APIは従来どおり動く。本番データへのOSM埋め込みや既存のOSM探索フラグの有効化は行っていない。

## FileProcessor問題の原因と解消

ベースPythonは **3.12.10**、実行パスは `C:/Users/mail/AppData/Local/Programs/Python/Python312/python.exe`。ベース環境にはosmiumを追加していない。

旧 `--target` 先は `.automation/osm-display-implementation-2026-11-29/python/`。サンドボックス内では `osmium/__init__.py` の読取りが `PermissionError` となった。ディレクトリだけが見えてnamespace packageとして解決され、`osmium.__file__` はNone、`FileProcessor` はFalseだった。

権限を持つ実行で同じディレクトリを確認すると、`osmium.__file__` はその `osmium/__init__.py`、バージョンは **4.3.2**、`FileProcessor` はTrueだった。したがって旧APIやosmiumの版違いが原因ではなく、実行サンドボックスからのファイル読取制限だった。

許可された専用環境 `.automation/osm-display-implementation-2026-11-29/osm-build-venv/` をPython 3.12で作成し、osmium 4.3.2を導入した。実行ファイルは同 `Scripts/python.exe`、読込元は同 `Lib/site-packages/osmium/__init__.py`。`osmium.FileProcessor` がクラスとして利用できることを検証して、同じ権限でビルドを実行した。旧APIへの書換え、自動フォールバック、既存環境やACLの変更は行っていない。

環境比較は `environment-sandbox.json` / `environment-elevated.json` / `build-environment.json`、導入パッケージ一覧は `build-requirements.txt` に保存した。

## 新橋4例と結合描画

原本は調査時の新橋XML（SHA-256 `ca50db07da1a1f420542d4a10632b5ea04d545b479ede0d3a6399411bda4ec8c`）。既存コンパイラで生成した表示用成果物は52,534 bytes、SHA-256 `13131a28b220a1271691b7e650bd36e9d7be8bc7dbe444e5115ce46cf1002330`。

| 固定端点 | API → Flutterの結果 |
| --- | --- |
| 新橋駅前 `.737.1` → `.737.5` | 16点の徒歩点線を描画 |
| 新橋駅北口 `.2034.1` → 新橋駅前 `.737.5` | 39点の徒歩点線を描画 |
| JR駅代表点 → 新橋駅前 `.737.5` | `no_walkable_connection`。徒歩線なし・未取得表示 |
| OSM銀座口 → 新橋駅前 `.737.1` | 3点の徒歩点線を描画 |

調査時の18/41/4点から減っているのは、OSM歩行路ではない両端の投影接続線を除去したため。駅代表点から別出口への補完は行っていない。

ループバックHTTPで実際のFastAPIを起動し、本番用Flutterサービスがその応答を読み、`RouteMapPreview` から `GoogleMap.polylines` へ渡す座標・点線指定・帰属・失敗表示を確認した。Google Mapsのネイティブ/ウェブのプラットフォームビューだけは検査用の決定的なPainterへ差し替え、OSM点線と状態表示をFlutterで画像保存して目視した。**実機Google Maps背景タイル上の確認や、認証・検索画面全体を操作するE2E試験ではない。**

画像は `flutter-case-0.png` ～ `flutter-case-3.png`、結果は `flutter-live-results.json`。図に使うOSMデータは © OpenStreetMap contributors、[ODbL](https://www.openstreetmap.org/copyright)。駅構内・改札・現地通行可否までを承認した図ではない。

## 検証結果

- **API 57テスト成功**。新規8テストに加え、既存OSM・geometry・route endpoint・golden・経路回帰・初期徒歩を検証。
- **Flutter 49テスト成功**。実HTTP新橋4例、失敗時にバス線を維持して徒歩線を隠すこと、タイムアウト、不正応答、同一端点の要求共有とキャッシュ、古い非同期応答の排除、既存地図・保存geometry・検索要求の共有を確認。
- 東京 `time` / `cost` / `fewTransfers` の完全な候補payloadを、表示取得の成功・失敗の前後で比較して一致。毎回新規生成されるstep UUIDだけをテストで決定的にした。別の実探索coreでも候補・順位・全行程値を比較し、診断用の実行計測秒だけを除いて一致した。
- ブロック中のジオメトリ要求と同時に `/route` を要求し、ジオメトリ完了を待たず同じpayloadが返ることを確認。
- 5言語の `flutter gen-l10n` 完了。静的解析はerror 0・warning 0。Flutter 3.50.1 / Dart 3.14.0で既存のCupertino/Material importに非推奨infoが4件。CI同様にinfoを非致命扱いで記録し、無関係なUIライブラリ移行は行っていない。
- SDKが自動生成した `pubspec.lock` とmacOS/Windowsプラグイン登録の差分は保全後に元へ戻し、今回の変更対象から除外した。

テストの最初の不一致（診断用実行秒、非同期クライアント起動前の呼出数、ランダムUUID）と画像保存待ちはログを残した。探索の期待距離・時刻・候補を変更して通したものではない。画像保存はテスト仮想時計の外へ移し、最終テストを再実行した。

## ローカルでの再実行

ビルドは専用環境で実行し、サンドボックスが依存ファイルの読取を遮断する場合は権限を持つ同じ実行経路を使う。既存成果物を上書きせず、新しい出力先を指定する。

```powershell
& .automation/osm-display-implementation-2026-11-29/osm-build-venv/Scripts/python.exe -X utf8 api/build_display_walk_network.py --config .automation/osm-display-implementation-2026-11-29/display-config.json --output .automation/osm-display-implementation-2026-11-29/display-network-rebuilt.json.gz
python -X utf8 api/benchmarks/osm_display_2026_11_29/prepare_cases.py --evidence .automation/osm-display-implementation-2026-11-29
python -X utf8 api/benchmarks/osm_display_2026_11_29/run_flutter_integration.py
```

結合テストのサーバーは `127.0.0.1:8768` だけにbindし、`.env` や本番グラフを読まない。表示用設定 `OSM_DISPLAY_NETWORK_PATH` / `OSM_DISPLAY_NETWORK_SHA256` は子プロセス内だけで指定する。テスト終了時にサーバーを終了する。

## 保全と限界

原本・環境記録・成果物・テストログ・結合画像・再開差分は `.automation/osm-display-implementation-2026-11-29/`。最終の不変確認は `final-verification.json`、保存ファイルのサイズ・SHAは `artifact-manifest.json` を参照。既存ステージ18ファイル、経路探索コード、既存OSMコンパイラ、本番 `app_data.pkl`・ODPT入力・固定manifest・デプロイworkflowは変更していない。AWSアクセスや自動デプロイ設定の変更も行っていない。

今回の表示用ネットワークは新橋の検証範囲だけ。範囲外、地下・駅構内や端点対応が不明な区間は未取得扱いを維持する。全国・東京全域の成果物配布や本番性能検証、実機でのGoogle Maps描画、本番反映はこのローカル検証に含まない。
