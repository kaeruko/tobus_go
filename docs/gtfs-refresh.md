# 都営バスGTFSの週次更新

更新Lambdaは公式ODPTのZIPを条件付きGETし、ZIPとcompiled state v2を検証する。本番と同じハッシュの `app_data.pkl` に対し、路線ID・停留所ID・方向付き隣接区間を双方向に照合する。停車順を変える更新では、[都営バス静的トポロジー更新](toei-bus-static-release.md)の手順でグラフ側も更新する。

GTFS由来の停車順へ移行する構成、固定manifestの切り替え、検証結果は [都営バス探索グラフのGTFS移行検証](toei-gtfs-topology-migration-2026-12-14.md) を参照。

## 保存先と公開順序

- raw ZIPは `gtfs/toei/versions/<source-sha256>.zip`、新規のcompiled stateは `gtfs/toei/compiled/v2/<source-sha256>/<compiled-sha256>.pkl.gz` に条件付きで保存する。既存オブジェクトを再利用する前に実データのSHA-256を照合する。旧形式のcompiledキーは既存manifestから引き続き読み込める。
- 不整合候補はrawとcompiledを保全し、`gtfs/toei/rejected/<source-sha256>/` に全差分と検証対象のグラフSHA-256を記録してLambdaを失敗させる。
- APIの `S3_GTFS_STATE_KEY` は `gtfs/toei/manifests/<manifest-sha256>.json` を指す。manifestのバイト列はハッシュで固定し、公開後も旧manifestを復旧用に保全する。
- グラフのSHA-256とS3 ETag、APIの設定リビジョン、`state.json` のETagを照合する。APIのmanifestキーと `GTFS_DATA_VERSION` をリビジョン付きの単一リクエストで更新し、更新完了を確認してから、`state.json` を条件付きで更新する。`state.json` は次回更新の比較元として使用する。
- 週次起動時にAPIのピンと `state.json` が食い違う場合は処理を停止する。更新Lambdaは同時実行数を1に制限する。手動のグラフ切り替え、デプロイ、復旧処理は週次更新と重ねない。

S3の条件付き書き込みとLambdaの設定リビジョンの仕様。 [S3 conditional writes](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html) [Lambda UpdateFunctionConfiguration](https://docs.aws.amazon.com/lambda/latest/api/API_UpdateFunctionConfiguration.html)

## パッケージのビルド

リポジトリのルートで実行する。既存のPython 3.14・x86_64・2048 MB・180秒・一時領域512 MBを使用する。デプロイする成果物のSHA-256を保全する。

```powershell
$repo = (Get-Location).Path
$out = "$repo/.automation/gtfs-refresh-package"
New-Item -ItemType Directory -Force $out | Out-Null
docker run --rm --platform linux/amd64 `
  --mount "type=bind,source=$repo,target=/src,readonly" `
  --mount "type=bind,source=$out,target=/out" `
  --entrypoint /var/lang/bin/python3.14 public.ecr.aws/lambda/python:3.14 `
  /src/scripts/build_gtfs_refresh_package.py --api /src/api --output /out/gtfs-refresh.zip
if ($LASTEXITCODE) { throw "Refresh package build failed" }
Get-FileHash "$out/gtfs-refresh.zip" -Algorithm SHA256
```

更新ロールには交通グラフへの `s3:GetObject` と、GTFSプレフィックスへの既存の読み書き権限が必要。API実行ロールで新しいmanifestプレフィックスを読めることも確認する。CloudFormationの `AlertTopicArn` に既存のSNSトピックを設定すると、更新失敗が通知される。ODPTトークン更新は既存の `scripts/rotate_odpt_token.ps1` を使う。

## 移行と復旧

1. 非本番でAPIのcold/warm起動、更新の拒否と成功、承認対象のパッケージと権限を確認する。
2. 承認後、稼働中の `state.json` のバイト列、ZIP、compiled state v2、グラフを照合する。manifestのSHA-256をキーに `If-None-Match: *` で保存する。APIを同じ旧GTFSのmanifestキーとハッシュでピン留めし、cold/warm起動を確認する。初期構築でも、週次更新を有効にする前に稼働版のピンを作る。
3. 更新Lambdaと必要な通知設定を反映する。週次更新の実行前に、同じ旧GTFSを参照していることを確認する。
4. APIの設定更新と `state.json` 更新の間に失敗したら、ログに残った旧・候補キーと現状を照合する。APIが旧ピンなら `state.json` の旧版を検証する。APIが検証済み候補を正常に参照している場合は承認のうえで `state.json` を条件付きで追従させる。旧版へ戻す場合は、グラフとの整合性を再検証し、旧manifestキーと旧GTFSハッシュを同じAPI設定更新で指定する。APIと `state.json` の一致とcold/warm起動を確認してから再実行する。

詳細な障害記録と12月14日までの反映計画。 [2026年12月7日の障害報告](gtfs-incident-2026-12-07.md)
