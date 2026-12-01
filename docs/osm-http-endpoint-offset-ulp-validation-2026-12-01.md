# 徒歩HTTP検証のendpoint_offsets_m限定1 ULP仕様と再検証

2026-12-01 JST。利用者が明示承認した検証仕様だけを変更した。mainで実施。製品の計算・API・交通データ・候補network・既存期待値は変更していない。

## 比較仕様

`api/benchmarks/osm_facility_batch_2026_11_30/http_compare.py` がJSONを型込みで再帰比較する。許容箇所はレスポンス直下の `endpoint_offsets_m[i]` のみ。両方が同じ型の有限floatで、完全一致するか、実測値が `math.nextafter(期待値, -inf)` / `math.nextafter(期待値, +inf)` のどちらかと一致する場合だけ成功する。上下の間隔が異なる2の累乗境界でも「隣接値」で判定する。絶対epsilon、相対誤差、丸めを使わない。

2 ULP以上、NaN/Inf、型・キー・配列長の不一致は即失敗。offsetは平坦な数値配列が必要。数値型の暗黙変換もしない。経路座標、施設ID、入口ID、status、ネスト内に偶然同名のoffset配列がある場合を含め、他の値は厳密比較。catalog全424件も型込みで完全一致させる。元から存在する検索比較のelapsed_secondsと表示step UUIDの正規化は変更していない。

検証関数は許容した差を期待値・実測値・絶対/符号付きULP差・float.hex・対象pathとして返す。HTTP側は段階・case indexも付けて保存する。完全一致なら差分記録なし。逐次HTTPは1件ずつ即比較し、並列は到着順に即比較して失敗時に未開始要求をcancelする。異なる画像・データへの再試行や期待値の置換はしない。既存probeの既定値は完全一致のまま、今回runnerだけが承認済み比較関数を明示指定する。

## 固定入力と不変確認

- 候補network SHA-256：`916ec00092fb085a7ef0018c07d4b8503194899b390b17c6062960da698bcba9`。
- 66件＋catalogの既存期待値SHA-256：`28b5549987ff781582b54a8e8cfed17b7032b0b00a84f66baf83b621e3c327a3`。新しい保存ファイルもバイト完全一致。
- 候補表示API3ファイルは既存検証revision `5f29ac88f859883dbe379249986d66c417dab07e` のGit blobをそのまま使用。開始時の製品3ファイルとデータのSHAも照合。
- 旧側は保存済みimageのIDを既存記録と照合。固定交通2ファイルをSHA照合。pull・ECR push・AWS書き込みなし。
- mainを先行していた `0c43d00` へfast-forwardし、既存Dart重複除去を取り込んだ。無関係の翻訳生成4ファイルと東京検索調査ディレクトリは保全し、コミットから除外。

## HTTP・品質結果

保存済み初回応答と新しいライブ応答をそれぞれ66/66件照合できた。内訳は64件が全項目完全一致、2件のみ+1 ULP。両方とも0-based index 7/15、同じ施設の往復である。

| 箇所 | 期待値 m | 実測値 m | ULP差 |
| --- | --- | --- | --- |
| index 7 / endpoint_offsets_m[1] | 170.1486111809285 | 170.14861118092853 | +1 |
| index 15 / endpoint_offsets_m[0] | 170.1486111809285 | 170.14861118092853 | +1 |

float.hexは期待 `0x1.544c16c3c3d0dp+7`、実測 `0x1.544c16c3c3d0ep+7`。候補の許容記録は逐次2＋並列2の計4個。旧側は0個。他項目を無視した一致ではなく、同じ比較関数が全項目を通過した。66応答は全200で、available 50 / no_walkable_connection 10 / same_ground_node 2 / no_ground_match 4。失敗statusも固定期待どおりであり、成功経路に数え替えていない。

8 workerで徒歩32件＋検索1件を並行送信し、すべて200・期待一致。catalog全424件一致、未知施設IDは余分なJSON項目もない422。旧/候補の検索3例と表示取得前後の候補・順位・乗換・距離・時間・運賃は既存条件で一致。冷間1件、追加のwarm通常12件も照合した。

## 性能・メモリ

ローカルDocker、Linux/amd64、read-only、swapなし、1.7CPU・3,008MiB。旧/候補とも実app factoryと固定交通データを使用。外部Realtimeを両側同条件で停止。旧イメージは施設指定をサポートしないため、性能の直接比較には同じ通常座標12組を使う。旧側の期待応答は旧image自身の固定データから別ファイルに生成し、候補66件の期待値には転用していない。初回cold済みの共通1組を両側から除き、未キャッシュ11組を比較した。

| 指標 | 旧 | 候補 |
| --- | ---: | ---: |
| app startup ms | 5968.51 | 5988.69 |
| 同一11組 未キャッシュ p50 ms | 47.94 | 48.43 |
| 同一11組 未キャッシュ p95 ms | 257.13 | 226.10 |
| 同一12組 warm p50 ms | 1.96 | 1.72 |
| 同一12組 warm p95 ms | 26.68 | 25.16 |
| 最終RSS MiB | 1536.96 | 1532.86 |
| プロセスHWM MiB | 1603.52 | 1605.12 |
| 最終cgroup MiB | 1526.64 | 1523.09 |
| cgroup peak MiB | 1592.52 | 1593.51 |

候補の初回OSM応答は 723.26ms。旧の初回通常座標応答 618.50msとは要求方式が違うため直接の速さ比較には使わない。候補の65件集計はp50 54.43ms / p95 272.14ms / 最大 493.98ms。キャッシュ済み並列32件はp50 5.21ms / p95 29.93ms / 最大 38.78ms。4秒超過0、catalog 12.25ms、並列検索 787.76ms。app startupは約6秒であり、OSM初回応答時間と混ぜない。

復旧後の先行成功試行も保存した。少数のローカル計測なので、AWS cold/p99・実機4秒以内・全ODを保証しない。最終RSSが小さくてもcgroup peakを無視せず記録する。OOMKilledは両側false。

## テスト・CI・再現

ULP仕様の5テスト（完全一致、±1/±2 ULP、0/subnormal/2の累乗、異常値、型・長さ、対象外項目）成功。全Python938件、全Flutter821件成功、既存Flutter1件skip。Flutter analyze終了0、既存102指摘。

原本は `.automation/osm-http-ulp-2026-12-01/`。`docker-final/` が最終ソースの成功試行、`docker-validation-2/` は先行成功、`docker-validation/` と `docker.log` はDocker停止中にbuild前で失敗した記録。Docker/WSLが停止済みだったためDesktopを復旧し、新しい出力先で明示的に再実行した。比較エラー時の自動フォールバックとは別の環境復旧である。

`archived-66-compare.json`、`live-66-compare.json`、`final-66-compare.json`、`docker-final/candidate.json` に期待値・実測値・ULP差を保存。`input-sha256.json`、`immutable-input-checks.json`、差分・資格情報監査と全テストログも同ディレクトリ。CIは本変更のコミットを対象とし、結果・全ジョブログを `ci/` に保存する。過去コミットの成功結果は流用しない。

```powershell
python -X utf8 -m unittest discover -s api/tests -t api -p test_display_walk_http_compare.py -f -v
python -X utf8 api/benchmarks/osm_facility_batch_2026_11_30/run_release_docker.py --network .automation/osm-facility-batch-2026-11-30/network-release-candidate.json.gz --review .automation/osm-facility-batch-2026-11-30/review --plan .automation/station-release-plan-2026-11-30.json --output .automation/<new-trial>
python -X utf8 api/benchmarks/osm_facility_batch_2026_11_30/http_compare.py --expected <http-expectations.json> --actual <candidate.json> --count 66 --output <new-comparison.json>
```

## 本番保留

`TOKYO_API_AUTO_DEPLOY=false` を維持。候補データ・ODbL公開配布先・Lambda・アプリ配布は更新していない。本番反映の可否は今回の検証結果と残存課題を基に別途判断する。従来の全域所属・地上接続・駅partition・保留施設・実機/AWSの未確認項目は、1 ULP仕様承認だけでは解消しない。

## 本日の終了・明日の再開

2026-12-01 JST、利用者の指示によりここで終了。CIの完了を待たず、追加のコード変更・コミット・push・本番デプロイは行わない。この追記は未コミットのまま保存する。

### 保存済みの結果

- mainのpush済みコミット：`1f984e3eccc2d21739b5f20c0e3edf436813b96a`。
- 固定66件は64件完全一致＋2件の承認済み+1 ULPで成功。経路座標・施設ID・入口ID・statusは一致。固定期待値のバイト列と候補データSHAは不変。
- 最終ソースで、8 workerの徒歩32件＋検索1件、424施設catalog、未知ID422、検索3例の旧/候補・表示前後一致を確認。
- 全Python938件成功、全Flutter821件成功・既存1件skip。Flutter analyze終了0（既存102指摘）。ULP境界・異常値等の追加5テスト成功。
- 最終性能：同一11組の未キャッシュp50は旧47.94ms／候補48.43ms、p95は旧257.13ms／候補226.10ms。同一12組のwarm p50は旧1.96ms／候補1.72ms。
- 候補の最終RSSは1532.86MiB、cgroup peakは1593.51MiB（上限3008MiB、OOMなし）。候補初回OSM723.26ms、app startup5988.69ms。詳細な性能・旧側メモリは上表と `docker-final/summary.json` に保存済み。
- 原本：`.automation/osm-http-ulp-2026-12-01/`。最終ライブ試行は `docker-final/`、66件の比較は `final-66-compare.json`。先行成功・Docker停止中の失敗ログも保全した。

### 未完了事項

- [CI run 46452101053](https://github.com/kaeruko/tobus_go/actions/runs/46452101053) の全8ジョブ成功は未確認。最後の取得時点では5ジョブ成功、Flutter/Android・iOS・Windows release AABの3ジョブはビルド中だった。終了指示後の状態を取得していないため、現在も実行中とは断定しない。
- CI最終結果・全ジョブログの保存、CI完了後のTokyo API deploy workflowのskip確認は未実施。途中記録は `ci/current.json` と `ci/runs-start.json` にある。
- `TOKYO_API_AUTO_DEPLOY=false` はpush後に確認済み（`auto-deploy-post-push.txt`）。終了時点での再照会・本番Lambdaの開始時状態との最終再照合は未実施。今回AWSへの書き込みは行っていない。
- AWS cold/p99、実機、残存する施設・地上接続品質、ODbL公開配布と本番反映の判断は引き続き別途。今回のローカル成功で承認済みとはしない。

### 明日の再開手順

1. **run ID 46452101053の結果確認から開始する。** `gh run view 46452101053 --json headSha,status,conclusion,url,jobs` を読み、headShaが上記1f984e3と一致することと、全8ジョブの結論を確認する。失敗・未完了を成功扱いしない。
2. 再開時の未コミット差分を先に保全する。この報告書の追記、既存の翻訳生成4ファイル、無関係の東京検索調査ディレクトリを上書きしない。main/HEADとリモートmainの先行・差分も確認する。
3. 完了結果と全ジョブログを新しい原本ファイルとして `ci/` 配下へ保存する。過去コミットのCI結果を流用しない。失敗があればまずログと原因を報告し、検証条件や製品期待値を変えない。
4. 読み取り専用で `TOKYO_API_AUTO_DEPLOY=false` と、当該コミットのTokyo API deploy workflowがskipされたことを確認する。本番Lambdaのimage/RevisionId等を `production-start.json` と再照合し、結果を保存する。AWS更新やworkflow_dispatchは実行しない。
5. CI結果・停止設定・不変確認を本報告へ追記し、利用者へ最終結果を報告する。データ公開・本番反映の判断は別途受ける。今回の終了指示を根拠に追加のコード変更・コミット・push・デプロイを実施しない。

## 2026-12-01 最終確認

- main: 1f984e3eccc2d21739b5f20c0e3edf436813b96a
- CI run 46452101053: 全8ジョブ成功。
- Tokyo API deploy run 46454560410: skipped。
- TOKYO_API_AUTO_DEPLOY=false を再確認。
- 本番Lambdaのimage、revision、state、memoryは開始時点と全4項目一致。
- CI最終結果、全ジョブログ、自動デプロイ設定、Lambda比較原本を保存済み。
- ULP検証およびローカルDocker性能検証を完了とする。
- AWS実環境での性能、旧アプリとの互換性、実機検証、ODbL公開、本番反映は引き続き保留。
