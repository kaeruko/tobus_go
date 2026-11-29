# 既存LambdaへのOSM徒歩表示データ配置準備

## 状態

**既存Lambdaへの手動反映と本番確認が成功した。** Lambdaのcode imageだけを更新し、新規AWSリソース作成、Lambda設定更新、交通データ更新はしていない。TOKYO_API_AUTO_DEPLOY=falseを反映後にも再確認した。

検証・成功CIのrevisionは `4a3fa860c6c570f4a6e4d8c6741da1ab0d28f954`、CI runは46278218158（全8ジョブ成功）。一度main更新を検知して停止した後、利用者から差分確認とfetch/fast-forward・再開の許可を受けた。リモートmain `a082658ca25d3172f718a85aef5cd6a95dbc5ade` の変更がpubspec.yamlの1.0.46+56→1.0.47+56の1行だけであることを再検証し、fast-forwardした。

CIのSHAを新mainへ置き換えて成功扱いすることはしていない。祖先関係・1コミット・変更ファイル1個・期待するversion行・APIツリー全体のGit object hash一致を、手動処理の各source_gateで確認した。検証済みローカルimage ID、CI全8ジョブ成功、main/remote一致、既存18ステージ・Android8差分も毎回照合した。

反映先は従来と同じ関数で、image digestは `sha256:b06cbb0ac58618fbd664147abc995d8eddbbad775d026a9ec84cf6d841279a46`。LambdaはActive / LastUpdateStatus Successful。設定は3,008 MB、timeout 900秒、x86_64、一時領域512 MBと既存S3交通参照を維持した。元の停止記録も削除せず保全した。

## 同居方式と変更範囲

現行の本番コンテナそのものをdigestで取得し、その上にmainのAPIソースと独立OSMファイルを載せた。pip installやランタイム更新はしない。既存本番ソースrevision `8dd9733cafd648f6dad7dde783fae9845e96fef8` と検証mainを比較し、APIの製品コード差分が表示ルートの登録と表示専用OSMコードだけであることを確認した。検索・グラフ構築関連の差分はない。

- Lambdaは現行と同じx86_64、Python 3.11の現行イメージ、メモリ3,008 MB、timeout 900秒、一時領域512 MBを維持する設計。
- データ配置はimage内 `/opt/osm-display/network.json.gz`。44,651,691 bytes、SHA-256 `747819f74d8742201fb3b3e34ed6f53b5deac547b98baaf618e47d647ba3780d`。
- OSMのpath/SHAは候補imageのENVに固定し、既存Lambdaの環境変数・role・Function URLを更新しない。新しいS3配布処理や別Lambdaは作らない。
- 交通グラフの固定SHAは `ca84a9727f181c9cf0df481515d3bf533ff9126a04329584d0d4d918774132e2`。本番が参照するS3から読み取り取得し一致した。
- compiled GTFSも現在のstate.jsonの指定ファイルを読み取り取得し、SHA `bcfc2b446ab2ad2a8bfafa153cd7a68cc555c6b08cfac83b1a59dfc438e32100` と一致した。ファイルやmanifestをS3へ書き戻していない。

元の交通グラフは176,423,210 bytes、compiled GTFSは8,936,169 bytes。ローカル原本は `.automation/osm-existing-lambda-deploy-2026-11-30/traffic-inputs/` に保全し、Gitや公開Releaseには含めない。

## 同じ実行環境での検証

現行本番イメージと候補imageを、Docker Linuxで3,008 MiB・1.7 CPU・swapなし・read-only filesystem・/tmp 512 MiBで比較した。現行イメージの全依存を維持し、同じ交通グラフ・compiled GTFSをread-only mountした。S3取得だけをローカルの検証済みファイルへ置換し、両方で外部Realtime保守を停止した。実際のapp factory、startup、/route、表示APIを使い、検索関数を差し替えていない。AWSのCPU性能・ネットワークそのものを再現するものではない。

3組の比較と、ライセンスnotice入り最終候補の1組を実行し、全4組通過した。新橋→東京、浅草→押上、新橋→豊洲（bus only）の3例を固定日時で照会し、表示データのロード前後および現行/candidate間のJSONが一致した。比較から除いたのは毎回生成されるstep UUIDとelapsed_secondsのみで、候補・順序・乗換・運行・距離・時間・運賃・乗降点は維持した。

最初の組の数値例：

| 指標 | 現行image | OSM同居候補 |
| --- | ---: | ---: |
| ローカル起動→ready | 6.35秒 | 6.15秒 |
| 最大プロセスRSS | 1,511,116,800 bytes | 1,681,711,104 bytes |
| 検索3例（初回） | 771 / 1,041 / 842 ms | 756 / 1,018 / 800 ms |
| 検索3例（表示取得後） | 606 / 870 / 843 ms | 600 / 868 / 643 ms |
| OSM初回 | 対象外 | 760 ms |
| warm OSM 32照会＋検索の同時実行 | 対象外 | 全200、検索771 ms、OSM最大38 ms |

メモリ上限3,154,116,608 bytesに対し同居候補ピークは約53%。OSM取得による候補の変化や、この固定ケースでの検索遅延悪化は認めなかった。ただし3例×少数試行で全端点のp99や高負荷時を保証しない。通常Event Lambdaは1環境1invokeなので、同一プロセスへの同時HTTP検証は補助的なもの。

新橋4例も毎回、16点・39点・no_walkable_connection（線なし）・3点という既存JSONに完全一致した。APIの版・帰属・license_urlも一致する。初回の交通グラフ初期化を含むcold startは約6秒であり、端末の表示用4秒timeoutを超える可能性がある。別のcold環境に表示要求が着地した場合は既存の未取得表示を維持し、直線を返さない。今回はこの制約を含めて計測しており、4秒以内のAWS cold応答を保証していない。

## ODbLの配布

検証済みのOSM派生DBだけを[公開データRelease](https://github.com/kaeruko/tobus_go/releases/tag/osm-walk-display-data-2026-11-30)で提供した。添付はnetwork.json.gz、artifact-manifest.json、OSM-DATA-NOTICE.txt、SHA256SUMS.txt。交通グラフ・時刻表・資格情報・利用者ログは含めていない。

noticeにはOSM帰属、ODbL 1.0のURI、原本のURL/日付/SHA、加工内容、ビルドコードとrevisionを記録した。匿名HTTPダウンロードを実行し、公開データのSHAが上記44.7 MB成果物と一致することを確認した。候補imageにもnoticeとmanifestを同梱した。API・Flutterの既存OSM帰属表示は変更していない。APIのversionは原本PBF SHAであり、配布manifestの成果物SHAとは区別する。

## 本番反映後の確認

既存healthは200/ready。既存検索3例を過去日付2026-11-27に固定して反映前後で照合し、候補・順位・乗換・距離・時間・運賃・運行データは一致した。比較で除外したのは前述のstep UUIDとelapsed_secondsのみ。検索応答は反映後2.09〜2.58秒（この3例のみでp95保証ではない）。

新橋の表示API4例も全200で、16点、39点、no_walkable_connection（pointsなし）、3点の期待JSONに完全一致した。初回は4,530 ms、以降は590 / 490 / 542 ms。HTTP検証は120秒timeoutであり、アプリの4秒timeoutの成功を意味しない。**最初の照会は4秒を超えており、cold時はアプリで未取得表示になる可能性がある。** 暖機後の3例は4秒以内だった。これは事前に記録した同居方式のcold制約であり、クライアントtimeoutや失敗時の直線非表示は変更していない。

更新時刻以降のCloudWatch REPORT行8件を読み取り、Max Memory Used最大1,938 MBを確認した。関数全体の値でOSMだけの使用量ではないが、3,008 MB設定内に収まった。REPORT行だけを取得し、利用者の座標・本文ログは取得していない。

旧imageへの自動復旧条件に該当するHTTP/結果/設定不一致はなかったため、ロールバックは実行していない。coldでも常に線を出すことや高負荷時のp99は未保証で、追加最適化をする場合も検索結果と距離・時間は変更しない。

## 反映・ロールバックの準備

`api/benchmarks/osm_existing_lambda_2026_11_30/manual_deploy.py` は特定のsource revision、成功CI、現行Lambda、現行image、データSHAを固定する。既存18ステージ・Android由来8差分のbinary patchも照合する。許可されたversion-only fast-forwardには完全なAPI同等性確認を追加し、既存チェックを回避せずに再開した。

準備した順序は次のとおり。

1. mainと最新CIの一致、CI成功、自動デプロイfalse、ODbL公開とSHA、交通参照の不変を確認。
2. 本番healthと過去日付の既存検索3例を更新前に保存。
3. 同居検証済みimageだけを既存ECRへpush。単一manifest形式とdigestを確認し、元のimageと新imageの復旧情報を保存。
4. mainとLambdaのRevisionIdを再照合し、既存関数に対してupdate-function-codeだけを実行。設定・S3・aliasは変更しない。
5. health、新橋4例、既存検索3例のJSON一致、設定・交通参照・自動デプロイfalseを再確認。
6. 更新後検証に失敗したら、他者の更新がないことをimageとRevisionIdで確認して元のimageへ戻し、後続処理を停止する。別の更新を検出したら上書きしない。

元のimage digestは `sha256:ad4b8353231439eaaee7cdb2eb3f87eb97ad0825f153511b3eb898a0cfc1bb29`。復旧も同じ既存関数へのcode更新だけで、app_data.pklやLambda設定を復元名目で変更しない。旧imageと新imageの組合せは `rollback-plan.json` に保存した。復旧時は現在のRevisionIdとimageを読み取り、別の反映がないことを確認してから旧digestへのupdate-function-codeを行う。

## 証跡と残る事項

version-only更新の対応確認と本番反映は完了した。別のリリースではこの固定値を流用して無条件に実行せず、新しいmain/CI/API同等性・データ・現行image・復旧対象を検証する。初回OSM照会の4秒超過と実機でのcold挙動、任意端点・高負荷のp99は残る確認・最適化項目。

証跡は `.automation/osm-existing-lambda-deploy-2026-11-30/`。traffic入力とSHA、本番構成、4組のAPIレスポンスと計測、candidate image、公開配布確認、元の停止ログ、リモート差分、CI結果を保持した。成功結果は `manual-deploy-result.json`、前後の本番JSONは `production-smoke-before.json` / `production-smoke-after.json`。再開時のAPI同等性、各source_gate、本番REPORTと集計、保全結果は `resume-a082658/`。

元のステージ18件とAndroid由来8件、探索・OSM基盤コード・本番ローカルpkl・固定manifest・デプロイworkflowのSHAを照合して不変を確認した。本番反映手順内のmain変更は許可されたfast-forwardのみで、反映時点ではこの報告書・ベンチマークはローカル保存だった。その後のリポジトリ整理では、別途指示に従い両者だけを独立コミットする。反映手順自体がGitへコードをpushしたわけではない。

別件のAndroid SDK整合性検証は完了し、詳細は [Android確認報告](android-flutter-ci-alignment-2026-11-30.md)。今回の本番デプロイ停止とは切り分ける。
