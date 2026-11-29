# OSM徒歩表示専用Lambdaの独立配置検証

2026-11-30、main `68c80b8b832569cc40b204b436e6868c074dc07b` を基準に調査した。AWSは構成・ポリシー・集計メトリクス・料金の読取のみ。リソース作成、設定更新、Lambda呼出による本番負荷試験、ECR push、デプロイは行っていない。既存コード・交通グラフ・固定値を変更していない。

結論は、**独立した通常のEvent Lambda、x86_64 / Python 3.12 / 初期候補1,024 MB、OSMファイル同梱**で次の検証に進める。Linuxで動作互換性を確認できたが、AWS上のcold startや日本からの通信を含む4秒以内の応答は未確定。現段階で本番投入可能とは判定しない。

## AWSの現状（読取確認）

| 項目 | 現在値 |
| --- | --- |
| 対象 | 既存東京API、us-west-2、コンテナ型Lambda |
| メモリ / timeout / 一時領域 | 3,008 MB / 900秒 / 512 MB |
| アーキテクチャ / VPC | x86_64 / VPC設定なし |
| Function URL | 存在。AuthType NONE、BUFFERED、alias指定なし |
| 公開権限 | InvokeFunctionUrlとInvokeFunctionの両ステートメントを確認 |
| reserved concurrency / alias | 設定なし / aliasなし |
| 表示用OSM設定 | 環境変数名にOSM_DISPLAY_NETWORK_PATH / SHA256なし |
| アプリ接続先 | 公開ランタイム設定のapi_baseと旧接続先ファイルが、ともに既存Function URLと一致 |
| 自動デプロイ | TOKYO_API_AUTO_DEPLOY=false |

環境変数の**値は取得していない**。他用途のHTTP API一覧は確認したが、それらの設定には踏み込んでいない。既存Function URL自体にパスごとのLambda振分機能はなく、現在のアプリも表示だけの別ベースURLを持っていない。CORSは既存FastAPI側のmiddlewareが担当する。公開用報告にはアカウントID、URLの識別部、ARN、環境変数の機密値を転載していない。

既存関数の直近7日集計は4,313 invocations、Errors/Throttlesとも0、日別最大同時実行の最大40。日別Duration p95は約10.8〜12.0秒。ただしこれは全APIの集計で、検索だけ・OSMだけの性能値でもcold率でもない。将来の徒歩照会数に直接換算しない。顧客のリクエスト本文や座標ログは取得していない。

終了時に再取得した関数構成、最終更新日時、イメージ参照、Function URL、同時実行設定が調査開始時と一致した。詳細識別情報を含む原本は非公開のローカル証跡として `.automation/osm-display-lambda-2026-11-30/` に保持する。

## Linux検証の条件

- Docker Desktop Linux engine、linux/amd64、WSL2 kernel 6.6.87.2、Amazon Linux 2023系の公式Lambda Python 3.12イメージ。実行Pythonは3.12.16。ベース解決digestは `sha256:ad2f55fe2cf91a997bc986410cab85a41b7c7bae65ba881e69173a76d022133e`。
- FastAPI 0.141.1 / uvicorn 0.52.4 / networkx 3.6.1 / Mangum 0.22.0。全依存の解決バージョンは `linux-environment.json`。コンパイル時の専用Python 3.12.10 / osmium 4.3.2と実行環境を分け、実行時にosmiumを導入しない。
- 既存の表示ルート、表示サービス、OSM歩行関数をコピーした最小コンテキストだけを使用。距離関数の依存で型定義のroute_engine.pyもコピーするが、検索エンジンの構築や交通データ読込は行わない。本番アプリfactory/serverを起動しない。
- 本番pkl、PBF、.env、AWS資格情報を渡さない。44,651,691 bytesの表示ファイル1個だけをread-only bind mount。コンテナroot filesystemもread-only、書込先は/tmpのみ。公開ポートはホスト127.0.0.1に限定し、capabilitiesを除去。
- 512 MiB / 0.29 CPU、1,024 MiB / 0.58 CPU、swapなしで比較。CPU制限はLambdaのメモリ比例配分を参考にしたローカル近似であり、Lambdaの実CPU性能・credit burstを再現しない。[AWSメモリとCPU仕様](https://docs.aws.amazon.com/lambda/latest/dg/configuration-memory.html)
- HTTP常駐モードと、公式Runtime Interface Emulator（RIE）→Mangum→同じ表示エンドポイントのFunction URL形式eventを別々に検証。RIEはAWSの実行環境配置・ネットワーク・認証を再現しない。[AWS RIEの説明](https://github.com/aws/aws-lambda-runtime-interface-emulator)

ローカル検証イメージは804,464,810 bytes（展開サイズ、データを除く）。イメージID・ビルドログを保全済み。将来の配布イメージではデータをCOPYし、ベースdigestと全依存を固定し、`--platform linux/amd64 --provenance=false`等でLambda対応の単一manifestを確認する。今回のDocker検証イメージには検証用profileルートと計測コードがあり、配布対象ではない。ECRの圧縮後保存量は未測定。

## 結果

13シナリオすべて成功。各メモリで独立3回の起動、1/8/16並列のwarm HTTP照会各64件、同一プロセスの同時cold 2件、RIE動作、SHA失敗、4独立RIE環境の同時起動を含む。各正常シナリオで新橋4例の応答JSONを既存基準と完全照合した。参照例には経路取得不可の駅代表点も含む。

| 計測項目 | 512 MiB（3試行） | 1,024 MiB（3試行） |
| --- | ---: | ---: |
| HTTP起動後・最初のOSM照会 | 1,802〜2,145 ms | 843〜916 ms |
| docker run開始→最初のOSM応答 | 2,800〜3,306 ms | 1,479〜1,718 ms |
| プロセス最大RSS | 269,205,504 bytes（256.73 MiB） | 269,271,040 bytes（256.80 MiB） |
| cgroup memory.peak最大 | 256,897,024 bytes（245.00 MiB） | 256,917,504 bytes（245.02 MiB） |
| warm 1並列 p50 / p95（192件） | 8.72 / 22.97 ms | 3.75 / 26.18 ms |
| warm 8並列 p50 / p95（192件） | 4.50 / 60.58 ms | 5.03 / 26.85 ms |
| warm 16並列 p50 / p95（192件） | 9.32 / 88.09 ms | 7.05 / 22.00 ms |

warmは選定16ケースを先に照会した後のキャッシュ再照会で、available / no_ground_matchの両方を含む。uncachedの任意端点・最悪経路や実Lambdaのスループット保証として使わない。初回以降の選定ケース48件のp95は512 MiBで164.18 ms、1,024 MiBで64.30 ms。プロセスRSSとcgroup値は集計対象・共有ページの数え方が異なるので別指標として記録した。

- **新橋4例**：16点、39点、no_walkable_connection（線なし）、3点の応答がLinuxでも完全一致。帰属・license_url・版も一致する。
- **失敗**：SHA不一致は503/unavailable。範囲外はoutside_coverage、非有限座標は422。線や駅出口を補完しない。
- **通常RIE**：1,024 MiBで最初の実invokeは約1.36秒、docker開始から約1.69秒。各環境のOSMロードは1回。
- **4環境同時cold**：512 MiB×4、すべて成功。各環境の最大RSS約256 MiB、起動から応答まで3.30〜3.32秒。環境ごとにデータを保持し、キャッシュは共有されない。
- **同一HTTPプロセスのcold 2件**：2ロードが重なり、最大RSS418,242,560 bytes（398.87 MiB）。現在のlru_cacheは初回ロードのsingle-flightではない。通常Event Lambdaでは同時invokeが別環境になるが、複数同時処理のWeb FunctionやHTTP常駐サーバーへ変える場合は起動時ロードまたは表示専用の初期化排他が必要。今回は製品コードを変更していない。[通常Lambdaの同時実行モデル](https://docs.aws.amazon.com/lambda/latest/dg/lambda-concurrency.html)

RIEのREPORT行に出るMemory Size/Max Memory Used（今回3,008 MBという値を出力）は実測値として使っていない。メモリは/procとcgroup、時間はクライアント計時を採用した。OSファイルキャッシュは冷却しておらず、イメージpull・AWS側配置・TLS・日本から米西海岸のRTTは含まない。試行3件からcold p99を推定しない。

## 費用試算

2026-11-30にAWS Price List APIでus-west-2のx86従量単価を確認・保全した。computeはTier 1で0.0000166667 USD/GB秒、requestは0.20 USD/100万件、HTTP APIは初期Tierで1.00 USD/100万件。[Lambda料金](https://aws.amazon.com/lambda/pricing/)、[HTTP API料金](https://aws.amazon.com/api-gateway/pricing/)

計画上の仮定としてwarm 100 ms、cold（Initを含む）2,000 msを用いた。これはAWS実測ではない。cold率1%なら平均119 ms、10%なら平均290 ms。無料枠・Savings Plans・Provisioned Concurrencyは適用せず、USD・税別。1区間の隣接ペアが1照会となるため、検索数より多くなり得る一方、端末キャッシュのhitでは照会されない。

| 月のOSM照会数 | 512 MB・cold 1% | 1,024 MB・cold 1% | 1,024 MB・cold 10% | HTTP APIを追加する場合 |
| --- | ---: | ---: | ---: | ---: |
| 1万 | $0.012 | $0.022 | $0.050 | +$0.01 |
| 10万 | $0.119 | $0.218 | $0.503 | +$0.10 |
| 100万 | $1.192 | $2.183 | $5.033 | +$1.00 |

上表はLambda compute+requestのみ。Function URLはAPI Gatewayを追加しない。既存3,008 MB APIを同じ119 msだけ待機させるproxy案では、100万件でさらに約$6.03（既存API側Init・通信・処理を除く下限例）が加わる。既存APIがcoldなら交通データ初期化費用も残る。

ECRは圧縮保存量、CloudWatchは出力量・保持量、データ転送は応答サイズと宛先で別途計上する。例えば合計0.5 GB保存を$0.10/GB月と仮定するとECR $0.05/月。100万件でログ0.2 GB、取込単価$0.50/GBという仮定なら取込約$0.10＋保持分になるが、実ログ量・リージョンTierを配布前に確定する。[ECR料金](https://aws.amazon.com/ecr/pricing/)、[CloudWatch料金](https://aws.amazon.com/cloudwatch/pricing/)。本文や座標を毎回ログ出力する設計にはしない。転送・WAF/CloudFront・監視の料金を含む総請求額は未確定。

既存7日4,313件からOSMの需要やcold率は分からない。月1万/10万/100万件は需要シナリオであり予測ではない。初期1,024 MBを候補にする理由は4秒のクライアント予算に対するcold余裕であり、AWS上で512/1,024/1,536 MBを比較して費用とp95/p99を最終決定する。

## 成果物のSHA・ライセンス管理

小さな管理ファイルを `api/benchmarks/osm_display_lambda_2026_11_30/artifact-manifest.json` に保存した。

- ファイルSHA：`747819f74d8742201fb3b3e34ed6f53b5deac547b98baaf618e47d647ba3780d`、サイズ44,651,691 bytes、schema display_walk_geometry/v1。
- 原本：2026-11-24 Geofabrik関東PBF、SHA `951b10f04f0405e9d8aa3148902716b2c066523c718fce1f970ea996ec59c4e4`。原本URL・範囲・ビルド環境・コンパイラSHA・コードrevisionもmanifestに記録した。
- 配布候補パスは `/opt/osm-display/<artifact-sha>/network.json.gz`。データ専用S3キー・交通manifest・app_data.pklを共有しない。S3取得は不要な同梱方式を第一候補とする。
- SHA一致を検証してからロードし、欠損・不一致は503。環境に渡す期待SHAは信頼したrelease manifestから固定し、同じ実行時ファイルから計算して承認値扱いしない。署名したrelease manifestとimage digestの組合せで更新・復旧を追跡する。
- OSM抽出・再配置した歩行DBはODbLの派生DBとして管理する。帰属「© OpenStreetMap contributors」とcopyright/ODbLへのリンクをAPI・アプリ・配布noticeに保持する。表示API応答のversionは現在**原本PBFのSHA**であり成果物SHAではない。将来は別のartifact digest header等を付け、混同しない。
- manifestのpublic_distribution_urlは未設定、public_distribution_ready=false。公開前に、生成物をODbLで入手できるURL、原本への参照、変換手順・noticeの提供を整える。今回原本や44.7 MBファイルをGitへ追加しない。交通データを含めずOSMデータを独立して提供する。

[OSM帰属ガイド](https://osmfoundation.org/wiki/Licence/Attribution_Guidelines)ではアプリと経路エンジン双方の帰属を求める。[ODbL本文](https://opendatacommons.org/licenses/odbl/1-0/)の派生DB・Produced Workの条件に沿って公開方法を整える。未設定の配布URLを残したまま公開可とは扱わない。

## 既存APIからの接続設計（未実装）

### 既存URLを維持する転送案

Flutter → 既存Function URLの `/display/walk-geometry` → 独立OSM Lambdaの固定aliasを同期Invoke、という接続。既存の検索結果確定後に別HTTPで表示だけを取る順序は維持する。検索エンジン・候補・順位・距離・時間・交通グラフには触れない。

1. 既存displayルートの処理だけにremoteモードを設ける。alias ARNは管理設定で固定し、座標以外の任意URL/ARNをリクエストから受け付けない。必要な将来の既存API変更はこのadapterと設定・IAM権限だけ。
2. 既存APIの実行roleには対象aliasへの `lambda:InvokeFunction` だけを追加する設計。OSM Lambdaは公開URL不要、交通S3やODPT/Google資格情報も不要、実行roleはログの最小権限。IAMの変更は今回はしない。
3. Function URL互換のv2イベントにGET path・検証済み座標queryを入れ、MangumのstatusCode/bodyを検証して戻す。今回RIEで同じイベント形式を照合したが、既存API側proxyと実IAM経由の結合は未実装・未検証。
4. 転送の接続・読取timeout、再試行回数を明示し、全体予算3秒程度・クライアント既存4秒を上限とする候補を検証する。自動retryによる重複照会を避ける。FunctionError・429・SHA失敗・タイムアウト・不正schemaは503/unavailableに統一し、検索や直線描画へフォールバックしない。
5. 独立OSM Lambdaは初期候補1,024 MB、timeout 3秒、予約同時実行10程度から実負荷で調整する設計。現在の900秒・3,008 MBを変更する案ではない。最大1,500 m・地上snap 15 m・キャッシュ仕様は維持する。

この案は既存アプリを変更せず段階導入できるが、既存APIのstartupが交通グラフを読み込むため、表示要求でもその初期化・待機課金が残る。メモリ分離はできても完全な可用性・遅延分離ではない。この制約を許容して採用するか判断が必要。

### 表示要求を直接分離する案

将来のアプリ/公開ランタイム設定に `walk_geometry_api_base` とenable flagを追加し、表示サービスだけが独立Function URLへ接続する。検索用api_baseは変更しない。既存の単一URLをOSM Lambdaへ置き換えると検索APIが失われるため行わない。

この案なら交通グラフ初期化・二重Lambda課金を避けられる。公開NONE URLを使う場合は両invoke権限、CORSのGET/OPTIONS・X-App-City対応、入力制限・同時実行上限・監視が必要。CORSを認証の代わりにしない。AWS_IAM URLを端末から呼ぶためのAWS秘密鍵を埋め込まない。[Function URL認証仕様](https://docs.aws.amazon.com/lambda/latest/dg/urls-auth.html)。既存URLを保持する別案としてHTTP APIで表示パスと既存APIを分ける方法もあるが、新規入口・接続先変更・全既存パスの回帰検証と追加料金が必要で、今回の最初の選択にはしない。

## ロールバック設計・次の判定条件

将来のリリースでは、独立OSM関数のpublish済みversionごとにimage digest・artifact SHA・manifest SHAを保存し、安定aliasを接続先とする。[Function URLはaliasにも結び付けられる](https://docs.aws.amazon.com/lambda/latest/dg/urls-configuration.html)。既存APIと交通グラフのバージョンは切り替えない。

1. 503/429、SHA不一致、p95/p99・coldが表示予算超過、意図しない点列変更、ライセンス配布不備を停止条件にする。
2. 表示だけのenable flag/remote modeを無効にし、未取得表示へ戻す。検索APIのURL・データ・固定値は維持する。現在の本番OSM設定は未導入なので、緊急復旧先を「既存グラフのOSM」にしてはいけない。
3. 直前のOSM versionへaliasを戻す。OSM成果物とコードを必ず同じrelease tupleで戻し、4例・SHA・帰属・失敗応答を再確認。問題版のwarm環境/aliasの状態も確認する。操作コマンドは将来の承認済み変更時だけ実行する。
4. 現クライアントは正結果を300秒キャッシュするため、alias切替だけでは各端末の線を即時撤回できない。将来のenable flag・cache epoch/artifact版を含むキーと画面再描画時の無効化を設計する必要がある。現段階で「即時ロールバック完了」と約束しない。

次のAWS検証には別途リソース作成の承認が必要。隔離した非本番関数で、実際のcold/Init・画像配布・日本からのRTT、1/8/16並列、512/1,024/1,536 MB、4秒timeout、最悪端点、上限超過429、IAMとCORS、alias切替・キャッシュ失効・配布URLを確認する。単一HTTPプロセスで複数同時照会する実装に変えるなら初期化排他も検証する。本番反映はその判定後。

## 再現と証跡

スクリプト・Dockerfile・管理manifestは `api/benchmarks/osm_display_lambda_2026_11_30/`。製品コードを編集せず、証跡は `.automation/osm-display-lambda-2026-11-30/` に保存する。RAW AWS JSON、料金原本、Linux全サンプル、build/containerログ、image情報、依存一覧、集計、費用仮定、開始時ステージ差分を保持した。

```powershell
# Docker Linux engine、Python 3.12、保存済みOSM表示ファイルが必要。
# buildはcontextが既存なら停止。testは未使用trial名を指定。
python -X utf8 api/benchmarks/osm_display_lambda_2026_11_30/run.py build
python -X utf8 api/benchmarks/osm_display_lambda_2026_11_30/run.py test --trial linux1
python -X utf8 api/benchmarks/osm_display_lambda_2026_11_30/summarize.py
# 今回のAndroid由来差分を保全した作業環境では、承認済みスナップショットを明示する。
python -X utf8 api/benchmarks/osm_display_lambda_2026_11_30/summarize.py --preserved-worktree .automation/osm-display-lambda-publish-2026-11-30/android-file-hashes.json
# AWSの再取得は新規出力先を指定。read操作だけを許すスクリプト。
python -X utf8 api/benchmarks/osm_display_lambda_2026_11_30/inventory.py --directory .automation/osm-display-lambda-readonly-new
```

既存18ファイルのbinary staged diffと保護ファイルSHAを再照合して不変を確認した。公開対象はこの報告書とベンチマークのみ。既存探索・描画コードの再編集、既存pklの上書き、AWS設定変更は行っていない。

### Androidビルドに伴う既存差分の分離確認

最初の終了時チェックは8ファイルの外部差分を検出して停止した。利用者から作業中のAndroidビルド実行が確認されたため、生成・依存更新との整合性を読み取りで調査し、次のように分類した。OSM検証のためにFlutterやpub getを再実行してはいない。

| 対象 | 差分と判断 |
| --- | --- |
| app_localizationsのen/ja/ko/zh | import間の空行を各1行削除しただけ。非空行は完全一致し、翻訳・動作の変更なし |
| macOS GeneratedPluginRegistrant | firebase_coreのimportと登録をcloud_firestoreより前へ移動。行の追加削除を相殺すると同一の行集合で、登録対象の増減なし |
| Windows generated_plugin_registrant / generated_plugins.cmake | 同じくfirebase_coreをcloud_firestoreより先へ移動。登録・リンク対象の増減なし |
| pubspec.lock | test_api 0.7.12→0.7.14と対応SHAの更新、推移依存listen 1.0.1の追加のみ。現在のFlutter SDKのflutter_testがtest_api 0.7.14を固定指定し、flutterがlisten ^1.0.1を要求していることと一致 |

生成されたプラグイン依存情報はFlutter 3.50.1、生成日時2026-11-30 00:17:29を記録し、macOS/Windowsともcloud_firestoreがfirebase_coreに依存すると明示する。以上からAndroidビルドに伴う依存解決・コード生成と**整合する**と判断する。どのコマンドが各ファイルを書いたかの直接証明や、Androidビルド成果物自体の検証とは区別する。

8ファイルは復元・削除・編集・ステージ・コミットしない。`.automation/osm-display-lambda-publish-2026-11-30/` にbinary patch、各ファイルSHA、依存マニフェストの抜粋元、プラグイン依存情報を保全した。集計スクリプトの `--preserved-worktree` は明示したファイル集合とSHAがともに一致する場合だけ既知の外部差分を許容し、別の差分や内容変更では停止する。元の停止ログは削除せず保存し、承認された状態での再実行結果を別ログに保存する。TOKYO_API_AUTO_DEPLOY=falseも公開前に再取得して確認する。
