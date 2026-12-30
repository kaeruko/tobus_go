# 都営GTFS v3 移行引き継ぎ（2026-12-30 JST）

**本番切替前で停止中。端末待機は解除。** 22:17の読取確認で本番は12月30日版v2、旧Schedulerは月曜04:00 JST有効。本番への書込みなし。現時点で復元操作は不要。

## 確認済み

- main 20a2a20 に鉄道属性の順序固定、回帰試験、[再現性報告](toei-gtfs-v3-repro-2026-12-30.md)をpush済み。SHA指定のCI全10件成功。Tokyo API deployはskipped。自動配備false。修正版の非本番AWS重複生成はunchanged、環境撤去済み。
- mainの候補をシード1と42で生成。週次検証・ポリシー照合に合格しmanifestはバイト一致。stageは9a83d58a…、旧HTTPS候補から完成グラフだけ変更。旧Windows候補はLinuxの徒歩辺検証で失敗したため不採用。
- 原本は .automation/toei-gtfs-main-20a2a20-2026-12-30/。ci-commit.json が対象SHA指定。ci.json は別SHAの一覧取得結果なので採用禁止。候補は candidate/manifest.json、repeat/manifest.json、生成イメージはiid、直前の読み取り結果はreadiness.json。本番承認原本は未発行。

## 次のコマンド（PowerShell 7、読取専用）

~~~powershell
Set-Location C:\Users\mail\work\tobus_go
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$d = '.automation/toei-gtfs-main-20a2a20-2026-12-30'
git status -sb
$head = git rev-parse HEAD
if ($head -ne (gh api 'repos/{owner}/{repo}/commits/main' --jq .sha) -or !$head.StartsWith('20a2a20')) {throw 'main drift'}
gh run list --workflow ci.yml --branch main --commit $head --limit 1 --json headSha,conclusion,url
gh run list --workflow tokyo_api_deploy.yml --commit $head --limit 1 --json headSha,conclusion
Get-FileHash "$d/candidate/manifest.json","$d/repeat/manifest.json" -Algorithm SHA256
Get-Content "$d/readiness.json"
~~~

期待値はmain一致、CI success、配備skipped、両候補のSHA一致。head変更、異常、世代不一致は停止。次は新候補の隔離HTTPS経路・徒歩・Explore・端末表示の差分確認。既存の合格済み性能試験と全回帰は省略。実行時に原本と対象運行期間を再照合する。

## 本番移行の未完了項目

- 本番用の生成・独立審査・公開・週次入口、分離IAM、SNS監視、新Schedulerを停止状態で準備する。両対応イメージ、担当者、作業時間、旧API環境全体と旧Scheduler構成を暗号化保全。独立審査者が実候補・APIコードSHA・ARN・直前stateに紐付けた5証跡と承認を発行する。非本番の模擬審査記録は転用禁止。
- 切替直前に次の読取専用コマンドで直前正常v2を新規保存する。AWSプロファイル・本番ID・us-west-2を確認する。

~~~powershell
$account = Read-Host '本番AWSアカウントID'
$source = Read-Host '直前正常v2の原本ZIPのSHA256'
$before = ".automation/toei-v2-before-$(Get-Date -Format yyyyMMdd-HHmmss)"
python -B api/benchmarks/verify_toei_production_baseline.py --account $account --expected-source $source --output-dir $before
if (!(Get-Content "$before/baseline.json" -Raw | ConvertFrom-Json).verified) {throw 'backup incomplete'}
~~~

- [移行・復元手順](toei-gtfs-v3-prelaunch-2026-12-30.md)と[審査条件](toei-gtfs-v3-cutover-check-2026-12-30.md)を参照。旧週次停止・処理排出後、両対応APIでv2正常を確認。初回は api/toei_gtfs_publication.py の lambda_handler に approval_sha256 を一度だけ渡す。正式な関数名未確定。api/benchmarks/toei_publication_invoke.py は隔離専用。過去の release.py、verify.py の再実行は禁止。
- 公開後10分以内に原本・release両SHA、公開経路、運賃、RT、時刻表、鉄道、徒歩、Explore、配布版Android・iOSの履歴やお気に入りを判定。共有Drive維持。両OSとAPIの合格後にだけ新週次を単独有効化。初回releaseを週次の基準にする。

## v2切り戻し

重大異常・期限超過・片方でも判定不能なら両週次、配備、公開を凍結して実行終了を待つ。応答消失時は再送を止める。APIの設定・RevisionId、S3のstate生バイト・ETag・VersionIdと変更履歴を読み直す。旧と候補のどちらかを確認して以下を選ぶ。

| API / state | 操作 |
|---|---|
| 旧 / 旧 | state維持。両対応イメージに変更済みなら旧digestへ戻す |
| 候補 / 旧 | 両対応イメージで現RevisionId条件付きで旧環境全体を復元し、v2のreadyを確認 |
| 候補 / 候補 | APIを先に上記の順で復元し、今回の候補ETagをIfMatchに指定して直前state.jsonの生バイトを復元 |
| 旧 / 候補 | 自分の復旧途中と立証できる場合のみstate復元を完了 |
| 第三世代、競合、409/412、更新中、変更者不明 | 上書きせず停止。記録を保存し調査 |

native指定消失と旧ピン確認後、最新RevisionId条件で旧イメージdigestを復元する。旧state SHAと公開応答、経路、運賃、時刻、RT、両実機を確認し旧週次だけ再開する。v2で新設標柱を処理できない見込みなら停止を維持し通知。候補と証跡は保全する。本書は引き継ぎ要約で、本番書込み・復元コマンドの実地確認は未完了。
