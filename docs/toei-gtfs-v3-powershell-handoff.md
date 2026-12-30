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

## 追補 2026-12-31　実行者用PowerShell

**切替前で停止中。** この文書の前半は12月30日の履歴。再開時には以下の手順を使う。12月31日07:12 JSTに旧API・週次のRevisionIdとコード、固定資産とECR、旧週次が一致。初回本番審査記録は0件。変更凍結、担当者、両OSの待機、復元権限、作業時刻、通知経路と独立審査が未確定なら読取まで。試験用Lambda名とバケットを本番作業票に転用しない。

### A. 共通の読取りと関数定義

Windows上のPowerShell 7.5以上で開く。作業票のAWSアカウントと担当ロールを照合する。Windows上のPowerShell 7.5以上、暗号化済みの端末、同一のWindowsユーザー、他の利用者が読めない作業ディレクトリを使う。環境変数の全表示と実行トランスクリプトを避ける。再開時はAだけを読み込み、Eの復旧判定へ進む。

~~~powershell
Set-Location C:\Users\mail\work\tobus_go
if ($PSVersionTable.PSVersion -lt [version]'7.5') {throw 'PowerShell 7.5+'}
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$OutputEncoding=[Text.UTF8Encoding]::new($false)
$env:AWS_REGION='us-west-2'
$env:AWS_DEFAULT_REGION=$env:AWS_REGION
$env:AWS_PAGER=''
$env:AWS_MAX_ATTEMPTS='1'
$env:AWS_PROFILE=Read-Host '承認済みの作業プロファイル'
$AccountId=Read-Host '作業票の本番AWSアカウントID'
$Who=aws sts get-caller-identity --output json | ConvertFrom-Json
if ($AccountId -cnotmatch '^[0-9]{12}$' -or $Who.Account -cne $AccountId -or $Who.Arn -match ':root$') {throw 'identity'}
$Who.Arn
$Api='toeigo-api'
$Refresh='toeigo-gtfs-refresh'
$OldTimer='toeigo-gtfs-refresh-weekly'
$NewTimer=Read-Host '承認済みの新Scheduler名（defaultグループ）'
$Entry=Read-Host '本番週次入口関数名'
$Manual=Read-Host '本番初回公開関数名'
$Url=(Read-Host '本番APIのHTTPSベースURL').TrimEnd('/')
if (!$Entry -or !$Manual -or !$NewTimer -or $NewTimer -eq $OldTimer -or $Url -cnotmatch '^https://') {throw 'target'}
function Get-ApiConfig {
    $c=aws lambda get-function-configuration --function-name $Api --output json | ConvertFrom-Json -AsHashtable -DateKind String
    if ($c.State -ne 'Active' -or $c.LastUpdateStatus -ne 'Successful' -or $c.Environment.Error -or !$c.Environment.Variables.S3_BUCKET_NAME) {throw 'API unstable'}
    return $c
}
function Get-TimerConfig([string]$Name) {
    $s=aws scheduler get-schedule --name $Name --group-name default --output json | ConvertFrom-Json -AsHashtable -DateKind String
    foreach ($k in 'Arn','CreationDate','LastModificationDate') {$s.Remove($k)}
    return $s
}
function Assert-Frozen {
    foreach ($n in $OldTimer,$NewTimer) {
        if ((Get-TimerConfig $n).State -ne 'DISABLED') {throw "freeze $n"}
    }
}
function Get-StateRecord {
    $file=Join-Path $Run ("state-"+[guid]::NewGuid().ToString('N')+".bin")
    $r=aws s3api get-object --expected-bucket-owner $AccountId --bucket $Bucket --key gtfs/toei/state.json --output json $file | ConvertFrom-Json
    return @{sha=(Get-FileHash $file -Algorithm SHA256).Hash.ToLowerInvariant();etag=$r.ETag;version=$r.VersionId;file=$file}
}
function Test-Generation([string]$SourceSha,[string]$ReleaseSha) {
    python -B -c "import sys;sys.path.insert(0,'api');from production_health_probe import verify_published_routes;verify_published_routes(sys.argv[1],sys.argv[2])" $Url $SourceSha
    if ($LASTEXITCODE) {throw 'route or readiness'}
    $h=Invoke-RestMethod "$Url/healthz" -MaximumRedirection 0 -TimeoutSec 25
    if ($h.ok -ne $true -or $h.status -ne 'ready' -or $h.gtfs_sha256 -cne $SourceSha) {throw 'version'}
    if ($ReleaseSha -and $h.gtfs_release_sha256 -cne $ReleaseSha) {throw 'release'}
}
function Set-ApiDigest([string]$Uri,[string]$Revision) {
    Assert-Frozen
    if (!$Revision -or $Uri -cnotmatch '@sha256:[a-f0-9]{64}$') {throw 'digest'}
    $r=aws lambda update-function-code --function-name $Api --image-uri $Uri --revision-id $Revision --query RevisionId --output text
    aws lambda wait function-updated-v2 --function-name $Api
    $c=Get-ApiConfig
    if ($c.RevisionId -cne $r -or (aws lambda get-function --function-name $Api --query Code.ResolvedImageUri --output text) -cne $Uri) {throw 'digest readback'}
    return $c
}
function Set-WeeklyTimer([string]$Name,[string]$From,[string]$To) {
    if ($Name -notin @($OldTimer,$NewTimer) -or "$From/$To" -notin @('ENABLED/DISABLED','DISABLED/ENABLED')) {throw 'timer arguments'}
    $s=Get-TimerConfig $Name
    if ($s.State -ne $From) {throw 'timer state'}
    $s.Remove('State')
    if (!$s.GroupName) {$s.GroupName='default'}
    $expected=Get-Content "$Run/$Name.dpapi" -Raw | ConvertTo-SecureString
    $saved=[Net.NetworkCredential]::new('', $expected).Password
    if (($s|ConvertTo-Json -Depth 70 -Compress) -cne $saved) {throw 'scheduler drift'}
    if ($To -eq 'ENABLED') {Assert-Frozen}
    if (($s.Keys | Where-Object {$_ -in 'StartDate','EndDate'})) {throw 'dated timer: review separately'}
    $s.State=$To
    $s | ConvertTo-Json -Depth 70 -Compress | python -B -c "import sys,json,boto3;from botocore.config import Config;print(boto3.client('scheduler',config=Config(retries={'total_max_attempts':1})).update_schedule(**json.load(sys.stdin))['ScheduleArn'])"
    if ($LASTEXITCODE) {throw 'timer uncertain'}
    $live=Get-TimerConfig $Name
    if ($live.State -ne $To) {throw 'timer state readback'}
    $live.Remove('State')
    if (!$live.GroupName) {$live.GroupName='default'}
    if (($live|ConvertTo-Json -Depth 70 -Compress) -cne $saved) {throw 'timer readback'}
}
~~~

Aで設定する名前は本番用台帳から得る。未配備なら次の読取だけを行い停止。API名称、リージョン、アカウント、最新mainとCI、Tokyo API deployのskipped、配備ジョブと手動更新の凍結を確認。署名URL・API環境の画面出力は禁止。

### B. 直前v2を保存、旧週次を停止、両対応イメージを旧ピンで起動

事前に独立したIAM・生成・審査・初回公開・週次公開・入口・新週次DISABLED・通知と監視を準備し、承認済みのAPIイメージと旧イメージ両方の復元可否を照合する。実リソース構築は作業票の配備工程で行う。移行前スナップショットのコマンドはv2限定。作業ごとに新しい保存先を作る。

~~~powershell
$Run=Join-Path $PWD ('.automation/toei-v3-switch-'+(Get-Date -Format yyyyMMdd-HHmmss))
New-Item -ItemType Directory $Run -ErrorAction Stop | Out-Null
$Run
$Base=Join-Path $Run 'before'
$Source=Read-Host '直前正常v2の原本SHA256'
if ($Source -cnotmatch '^[a-f0-9]{64}$') {throw 'SHA'}
python -B api/benchmarks/verify_toei_production_baseline.py --account $AccountId --expected-source $Source --output-dir $Base
if ($LASTEXITCODE) {throw 'snapshot'}
$B=Get-Content "$Base/baseline.json" -Raw | ConvertFrom-Json -AsHashtable
if (!$B.verified) {throw 'snapshot incomplete'}
$Old=Get-ApiConfig
$Bucket=$Old.Environment.Variables.S3_BUCKET_NAME
if ($Old.Environment.Error -or $Old.Environment.Variables.TOEI_GTFS_NATIVE_MODE -or $Old.Environment.Variables.S3_GTFS_NATIVE_STAGING_BUCKET) {throw 'old mode'}
if ($Old.RevisionId -ne $B[$Api].RevisionId -or $Old.CodeSha256 -cne $B[$Api].CodeSha256) {throw 'revision'}
$Old.Environment.Variables | ConvertTo-Json -Compress | ConvertTo-SecureString -AsPlainText -Force | ConvertFrom-SecureString | Set-Content "$Run/env.dpapi" -NoNewline
Test-Generation $Source ''
foreach ($n in $OldTimer,$NewTimer) {
    $s=Get-TimerConfig $n
    $target=if($n -eq $OldTimer){$Refresh}else{$Entry}
    $want=if($n -eq $OldTimer){'ENABLED'}else{'DISABLED'}
    if ($s.State -ne $want -or $s.Target.Arn -cne "arn:aws:lambda:$($env:AWS_REGION):$($AccountId):function:$target" -or $s.ScheduleExpression -cne 'cron(0 4 ? * MON *)' -or $s.ScheduleExpressionTimezone -ne 'Asia/Tokyo' -or $s.FlexibleTimeWindow.Mode -ne 'OFF') {throw 'timer mismatch'}
    if ($n -eq $NewTimer -and (($s.Target.Input | ConvertFrom-Json).source -cne 'eventbridge-scheduler')) {throw 'scheduler input'}
    $s.Remove('State')
    if (!$s.GroupName) {$s.GroupName='default'}
    $s | ConvertTo-Json -Depth 70 -Compress | ConvertTo-SecureString -AsPlainText -Force | ConvertFrom-SecureString | Set-Content "$Run/$n.dpapi" -NoNewline
}
~~~

期待値はverified、旧原本と応答一致、旧週次のみ有効。作業票にRunの絶対パス、旧state SHA・ETag・VersionId、RevisionId、旧digestを記録。担当端末のDPAPI復号と旧環境全体の一致、別経路の保全、旧Lambdaの設定・IAM・監視と復旧権限を確認する。

**本番変更はここから。** 月曜04:00 JSTと再試行帯を避け、承認済みの時間内だけ実行する。二重起動、スケジュール編集、GitHub配備、ダウンロード中の旧週次があれば停止する。

~~~powershell
Set-WeeklyTimer $OldTimer ENABLED DISABLED
Assert-Frozen
~~~

旧配送待ち、非同期再試行、実行中、DLQの未処理を調べ、全て排出後に次へ。タイマー変更だけでは実行中処理は止まらない。配備中は自動化を凍結する。

~~~powershell
$S=Get-StateRecord
if ((Get-ApiConfig).RevisionId -cne $Old.RevisionId -or (aws lambda get-function-configuration --function-name $Refresh --query RevisionId --output text) -cne $B[$Refresh].RevisionId) {throw 'revision after drain'}
if ($S.sha -cne $B['state.json'].sha256 -or $S.etag -cne $B['state.json'].etag -or $S.version -cne $B['state.json'].version) {throw 'old state changed'}
$Image=Read-Host '承認されたv2/v3両対応イメージのdigest付きURI'
$Dual=Set-ApiDigest $Image $Old.RevisionId
foreach ($k in $Old.Environment.Variables.Keys) {
    if ($Old.Environment.Variables[$k] -cne $Dual.Environment.Variables[$k]) {throw 'old settings drift'}
}
if ($Dual.Environment.Variables.Count -ne $Old.Environment.Variables.Count) {throw 'unexpected variables'}
$Dual | Select-Object RevisionId,CodeSha256 | ConvertTo-Json | Set-Content "$Run/dual.json"
Test-Generation $Source ''
~~~

旧世代のready、運賃、旧設定の一致を確認する。不一致・タイムアウトならEへ。旧APIが不安定な状態で公開を呼び出さない。

### C. 独立審査と初回公開

生成が必要なときだけ本番用の生成関数へ空JSONを一度同期送信する。確認済みの候補がある場合はそのSHAを使用する。元データが更新されていたら新たな運行日8日・公認運賃・コード・7資産・実機事前確認の審査へ戻す。担当者が独立した発行権限で5件のevidenceとapprovalを登録し、本番の承認原本のSHAを受け取る。過去のテスト用承認の代用を禁止する。

~~~powershell
function Invoke-ReleaseOnce([string]$Name,[hashtable]$Event,[string]$Step) {
    Assert-Frozen
    $req=Join-Path $Run "$Step-request.json"
    $res=Join-Path $Run "$Step-result.json"
    if ((Test-Path $req) -or (Test-Path $res)) {throw 'already attempted'}
    $Event | ConvertTo-Json -Compress | Set-Content $req -Encoding utf8NoBOM -NoNewline
    $meta=aws lambda invoke --function-name $Name --invocation-type RequestResponse --cli-read-timeout 930 --payload "fileb://$req" --output json $res | ConvertFrom-Json
    if ($LASTEXITCODE -or $meta.StatusCode -ne 200 -or $meta.FunctionError) {throw 'invoke uncertain: E'}
    return (Get-Content $res -Raw | ConvertFrom-Json -AsHashtable)
}
~~~

以下は未生成の場合だけ実行。期待値は staged_only、production_publication=false。審査結果が揃うまで公開を止める。

~~~powershell
$Builder=Read-Host '本番ステージ生成関数名'
$BuildCfg=aws lambda get-function-configuration --function-name $Builder --output json | ConvertFrom-Json -AsHashtable
if ($BuildCfg.Handler -cne 'toei_gtfs_stage_refresh.lambda_handler' -or $BuildCfg.Environment.Variables.S3_BUCKET_NAME -ne $Bucket -or $BuildCfg.Environment.Variables.S3_GTFS_NATIVE_STAGING_BUCKET -eq $Bucket -or !$BuildCfg.Environment.Variables.S3_GTFS_NATIVE_STAGING_BUCKET) {throw 'builder target'}
$Generated=Invoke-ReleaseOnce $Builder @{} 'stage'
if ($Generated.status -cne 'staged_only' -or $Generated.production_publication -ne $false) {throw 'stage'}
$Generated.manifest_sha256
~~~

次は承認・生成候補・直前v2・APIの照合。公開用アカウントで読み取る。合格時に新世代のmanifestをローカルで構成してSHAを先に算出する。公開担当の本番ロールと監査用権限を確認する。初回公開の正式な審査原本の発行は担当者の別工程。

~~~powershell
$Stage=Read-Host '承認対象stage SHA256'
$Approval=Read-Host '独立した審査担当から受領したapproval SHA256'
$ExpectedCode=Read-Host '作業票の両対応API CodeSha256（Base64）'
$PubConfig=aws lambda get-function-configuration --function-name $Manual --output json | ConvertFrom-Json -AsHashtable
if ($PubConfig.Handler -cne 'toei_gtfs_publication.lambda_handler' -or $PubConfig.State -ne 'Active' -or $PubConfig.LastUpdateStatus -ne 'Successful') {throw 'manual publisher'}
$pv=$PubConfig.Environment.Variables
$StageBucket=$pv.S3_GTFS_NATIVE_STAGING_BUCKET
if (!$StageBucket -or $Bucket -eq $StageBucket -or $pv.S3_BUCKET_NAME -ne $Bucket -or $pv.API_FUNCTION_NAME -notin @($Api,$Dual.FunctionArn) -or $pv.MONITORING_API_BASE_URL.TrimEnd('/') -cne $Url) {throw 'scope'}
if ($Stage -cnotmatch '^[a-f0-9]{64}$' -or $Approval -cnotmatch '^[a-f0-9]{64}$' -or $Dual.CodeSha256 -cne $ExpectedCode) {throw 'review pins'}
$CheckApproval=@"
from pathlib import Path
import sys,json,boto3,os
sys.path.insert(0,'api')
import toei_gtfs_publication as p
from toei_gtfs_native_stage import PREFIX
from toei_gtfs_release_manifest import canonical_bytes
bucket,staging,stage,approval,folder,account,arn,code=sys.argv[1:]
s=boto3.Session(region_name=os.environ['AWS_REGION'])
if s.client('sts').get_caller_identity()['Account']!=account:raise ValueError('identity')
store=s.client('s3')
root=Path(folder)
prev=(root/'before/state.json').read_bytes()
raw,etag=p._read(store,bucket,p.STATE)
if raw!=prev or etag!=json.loads((root/'before/baseline.json').read_bytes())['state.json']['etag']:raise ValueError('drift')
receipt,_=p._read(store,bucket,p.APPROVALS+approval+'.json')
a=json.loads(receipt)
if p.digest(receipt)!=approval or canonical_bytes(a)!=receipt:raise ValueError('approval')
if (a['decision'],a['previous_sha256'],a['stage_sha256'],a['function_arn'],a['api_code_sha256'])!=('approved',p.digest(prev),stage,arn,code):raise ValueError('wrong target')
candidate,_=p._read(store,staging,PREFIX+stage+'.json')
data=json.loads(candidate)
draft=data['draft']
if p.digest(candidate)!=stage:raise ValueError('stage')
release=canonical_bytes(dict(schema=p.SCHEMA,sha256=draft['sha256'],object_key=draft['object_key'],stage=data,approval=a))
sha=p.digest(release)
r=p._approved(store,bucket,release,sha,manual_only=True)
with (root/'expected.json').open('xb') as f:f.write(release)
print(json.dumps(dict(sha=sha,pins=r.pins())))
"@
$Expected=$CheckApproval | python -B - $Bucket $StageBucket $Stage $Approval $Run $AccountId $Dual.FunctionArn $ExpectedCode | ConvertFrom-Json -AsHashtable
if ($LASTEXITCODE -or $Expected.sha -cnotmatch '^[0-9a-f]{64}$') {throw 'review failed'}
$Expected | ConvertTo-Json -Depth 10 | Set-Content "$Run/expected-pins.json"
$Expected
~~~

作業票に旧・新release SHA、stage、承認、原本SHA、API RevisionId、旧ETagを記入する。**切替直前に実機担当と復元担当を招集する。** APIの環境変更時点から利用者に見える。要求時刻を保守的な開始とし10分で判定を打ち切る。

~~~powershell
Assert-Frozen
$PublishState=Get-StateRecord
if ((Get-ApiConfig).RevisionId -ne $Dual.RevisionId -or $PublishState.version -cne $S.version -or $PublishState.etag -cne $S.etag -or $PublishState.sha -cne $S.sha -or (aws lambda get-function-configuration --function-name $Manual --query RevisionId --output text) -ne $PubConfig.RevisionId) {throw 'drift'}
if ((Read-Host '独立審査・変更許可・両端末・復旧担当を確認し承認SHAを再入力') -cne $Approval) {throw 'stop'}
$Started=[DateTimeOffset]::Now
$Started.ToString('o') | Set-Content "$Run/start.txt"
$Started.AddMinutes(10)
$Result=Invoke-ReleaseOnce $Manual @{approval_sha256=$Approval} 'publish'
if ($Result.status -cne 'published' -or $Result.approval_sha256 -cne $Approval) {throw 'reconcile E'}
~~~

初回成功はpublished。FunctionError、無応答、タイムアウト、失敗、競合、想定外のunchangedは再送せずEへ。初回のプローブ失敗はAPIだけが先行し得る。週次の自動補償を初回に期待しない。

### D. 端末・公開URLの判定と週次開始

~~~powershell
$Active=Get-ApiConfig
$NowState=Get-StateRecord
if ($Active.CodeSha256 -cne $Dual.CodeSha256 -or $NowState.sha -cne $Expected.sha) {throw 'generation mismatch'}
foreach ($key in $Expected.pins.Keys) {
    if ($Active.Environment.Variables[$key] -cne $Expected.pins[$key]) {throw "pin $key"}
}
if ($Active.Environment.Variables.S3_BUCKET_NAME -ne $Bucket -or $Active.Environment.Variables.Contains('S3_GTFS_NATIVE_STAGING_BUCKET')) {throw 'bucket'}
@{revision=$Active.RevisionId;state=$NowState} | ConvertTo-Json -Depth 5 | Set-Content "$Run/active.json"
Test-Generation $Expected.pins.GTFS_DATA_VERSION $Expected.sha
~~~

期待値は /healthz と /warmup のready、原本SHA・公開SHAの一致、/routeの世代ヘッダーと代表経路、/fare/apply成功。両OSでストア配布版の完全終了後の起動と復帰、旧履歴・お気に入り、葛西駅前0307-04・秋26、鉄道乗換、徒歩、運賃、RT、Explore画像と詳細を並列確認する。担当者は端末の時刻・OS・アプリ版・対象画面を記録しサーバーログと照合する。維持する共通設定はGoogle Drive。故障、重大欠落、10分以内の判定不能はEへ。APIが正常でも片方のOSだけで週次開始を決めない。

週次入口のTOEI_WEEKLY_BUILDER・REVIEWER・PUBLISHER・ALERT_TOPIC、購読と異常通知、生成と公開の権限分離、同時実行制限を読み直す。判定・週次公開のTOEI_WEEKLY_ANCHORが初回releaseのSHAと一致することを確認する。

~~~powershell
$Coordinator=aws lambda get-function-configuration --function-name $Entry --output json | ConvertFrom-Json -AsHashtable
if ($Coordinator.Handler -ne 'toei_gtfs_weekly.lambda_handler' -or !$Coordinator.Environment.Variables.TOEI_WEEKLY_ALERT_TOPIC) {throw 'entry'}
foreach ($k in 'REVIEWER','PUBLISHER') {
    $name=$Coordinator.Environment.Variables["TOEI_WEEKLY_$k"]
    $w=aws lambda get-function-configuration --function-name $name --output json | ConvertFrom-Json -AsHashtable
    $handler=if($k -eq 'REVIEWER'){'toei_gtfs_weekly.review_handler'}else{'toei_gtfs_publication.weekly_handler'}
    if ($w.Handler -cne $handler -or $w.Environment.Variables.TOEI_WEEKLY_ANCHOR -cne $Expected.sha) {throw 'anchor'}
}
if ((Read-Host '両OS、経路、監視、復元担当の合格記録を確認後 PASS と入力') -cne 'PASS' -or [DateTimeOffset]::Now -ge $Started.AddMinutes(10)) {throw 'rollback'}
if ((Get-StateRecord).sha -cne $Expected.sha -or (Get-ApiConfig).RevisionId -ne $Active.RevisionId) {throw 'changed'}
Set-WeeklyTimer $NewTimer DISABLED ENABLED
aws scheduler get-schedule --name $NewTimer --group-name default --query '[State,ScheduleExpression,ScheduleExpressionTimezone,Target.Arn,Target.Input]'
~~~

旧DISABLED、新ENABLED、月曜04時JST。次回は1月4日。定例は人手不要。publishedまたはunchanged、両SHAと通知を観測する。世代が進んだ後は直前の正常v3が復元対象となる。

### E. 緊急復元　APIとstateを別々に確認する

この節は初回v2→v3だけを扱う。障害を検出したら新規公開と配備、週次を凍結し担当者に通報する。初回処理のRevisionId、実際の書込み元・時刻・呼出しID、S3変更履歴と作業票を照合する。新世代への正規の後続更新があればここで停止する。復元担当が同じ端末、同じWindowsユーザーでAを読み直してから以下を実行する。環境を保存するBの再実行は禁止。

~~~powershell
$Run=(Resolve-Path (Read-Host '作業票のRun絶対パス')).Path
if (!(Split-Path $Run -Leaf).StartsWith('toei-v3-switch-') -or (Split-Path $Run -Parent) -ne (Resolve-Path .automation).Path) {throw 'run directory'}
$Base=Join-Path $Run 'before'
$B=Get-Content "$Base/baseline.json" -Raw | ConvertFrom-Json -AsHashtable
if (!$B.verified) {throw 'old backup'}
foreach ($item in $B.Keys) {
    if ($B[$item] -is [Collections.IDictionary] -and $B[$item].sha256) {
        if ((Get-FileHash (Join-Path $Base $item)).Hash.ToLowerInvariant() -cne $B[$item].sha256) {throw "damaged $item"}
    }
}
$Source=$B.pins.GTFS_DATA_VERSION
$OldState=$B['state.json']
$OldFile=Join-Path $Base 'state.json'
if ((Get-FileHash $OldFile -Algorithm SHA256).Hash.ToLowerInvariant() -cne $OldState.sha256) {throw 'snapshot damaged'}
$secret=Get-Content "$Run/env.dpapi" -Raw | ConvertTo-SecureString
$OldVars=[Net.NetworkCredential]::new('',$secret).Password | ConvertFrom-Json -AsHashtable -DateKind String
$Bucket=$OldVars.S3_BUCKET_NAME
$StateKey='gtfs/toei/state.json'
if (!$Bucket -or $OldVars.Contains('TOEI_GTFS_NATIVE_MODE') -or $OldVars.Contains('S3_GTFS_NATIVE_STAGING_BUCKET')) {throw 'v2 environment'}
foreach ($k in $B.pins.Keys) {if ($OldVars[$k] -cne $B.pins[$k]) {throw "old $k"}}
if ((Get-TimerConfig $OldTimer).State -ne 'DISABLED') {throw 'old timer is live, investigate'}
if ((Get-TimerConfig $NewTimer).State -eq 'ENABLED') {Set-WeeklyTimer $NewTimer ENABLED DISABLED}
Assert-Frozen
~~~

停止直後はイベント残存・実行終了・配備競合を確認する。Lambda更新中は状態確定を待つ。下記の読取りはCloudTrail等の操作履歴と合わせて判断する。v2/v3双方が同じ原本ZIPを使うことがあるため、世代識別には固定manifestを使う。

~~~powershell
$Snapshot=Get-StateRecord
$Observed=Get-ApiConfig
$Observed | Select-Object RevisionId,CodeSha256,LastModified
$Observed.Environment.Variables | Select-Object -Property @{n='version';e={$_['GTFS_DATA_VERSION']}},@{n='manifest';e={$_['S3_GTFS_STATE_KEY']}},@{n='graph';e={$_['S3_PREBUILT_KEY']}},@{n='mode';e={$_['TOEI_GTFS_NATIVE_MODE']}}
$Snapshot
aws s3api list-object-versions --bucket $Bucket --expected-bucket-owner $AccountId --prefix $StateKey --query 'Versions[?IsLatest].[Key,VersionId,ETag,LastModified]'
$Expected=$null
if (Test-Path "$Run/expected-pins.json") {
    $Expected=Get-Content "$Run/expected-pins.json" -Raw | ConvertFrom-Json -AsHashtable
    if ((Get-FileHash "$Run/expected.json").Hash.ToLowerInvariant() -cne $Expected.sha) {throw 'candidate proof'}
}
$IsOld=$Snapshot.sha -ceq $OldState.sha256
if (!$IsOld -and (!$Expected -or $Snapshot.sha -cne $Expected.sha)) {throw 'foreign state'}
if ($IsOld -and ($Snapshot.etag -cne $OldState.etag -or $Snapshot.version -cne $OldState.version)) {throw 'unknown rewrite, inspect history'}
$OldImage=$B[$Api].image
$DualRecord=if(Test-Path "$Run/dual.json"){Get-Content "$Run/dual.json" -Raw | ConvertFrom-Json}
$IsNative=$Observed.Environment.Variables.Contains('TOEI_GTFS_NATIVE_MODE')
if ($IsNative -and !$Expected) {throw 'unknown API'}
if ($Observed.CodeSha256 -cne $B[$Api].CodeSha256 -and $Observed.CodeSha256 -cne $DualRecord.CodeSha256) {throw 'third image'}
$liveUri=aws lambda get-function --function-name $Api --query Code.ResolvedImageUri --output text
if ($liveUri -cne $OldImage -and $liveUri -cne (Read-Host '作業票に記録した両対応イメージdigest付きURI')) {throw 'unknown digest'}
if ($IsNative -and $Observed.CodeSha256 -cne $DualRecord.CodeSha256) {throw 'wrong image'}
$Wanted=@{}
foreach ($k in $OldVars.Keys) {$Wanted[$k]=$OldVars[$k]}
if ($IsNative) {
    $ExpectedRelease=Get-Content "$Run/expected.json" -Raw | ConvertFrom-Json -AsHashtable -Depth 70
    if ($Expected.pins.GTFS_DATA_VERSION -cne $ExpectedRelease.sha256 -or $Expected.pins.S3_GTFS_STATE_KEY -cne "gtfs/toei/production/manifests/$($Expected.sha).json" -or $Expected.pins.TOEI_GTFS_NATIVE_MODE -cne 'native-v3-production' -or $Expected.pins.S3_PREBUILT_KEY -cne $ExpectedRelease.stage.draft.artifacts.completed_graph.key -or $Expected.pins.Count -ne 4) {throw 'candidate pins'}
    foreach ($k in $Expected.pins.Keys) {$Wanted[$k]=$Expected.pins[$k]}
}
function Assert-Env($c,$want) {
    $e=$c.Environment.Variables
    if ($e.Count -ne $want.Count) {throw 'env size'}
    foreach ($k in $want.Keys) {if (!$e.Contains($k) -or $e[$k] -cne $want[$k]) {throw 'env drift'}}
}
Assert-Env $Observed $Wanted
~~~

比較結果が前半の表と一致する行だけ実行する。公開の途中で通信断が起きたらAPIとstateは各々旧・候補の組合せを取り得る。第三の値、ロール変更、未確定の実行、更新競合、既知のETagとVersionIdの食い違い、復号エラーなら書込み禁止。復元中に接続を失った場合も最新の観測と人による履歴照合を先に行う。

**APIが候補のときだけ** 次を実行する。ロールバック時点のRevisionIdを明示し旧環境全体をDPAPIから標準入力経由で復元する。旧環境の3ピンだけを上書きするとnative指定が残るため失敗する。

~~~powershell
Assert-Frozen
if (!$IsNative -or (Read-Host '変更履歴を復元担当が照合した今回のRevisionId') -cne $Observed.RevisionId) {throw 'revision'}
if ((Get-StateRecord).sha -cne $Snapshot.sha) {throw 'state drift'}
$OldVars | ConvertTo-Json -Depth 8 -Compress | python -B -c "import sys,boto3,json;from botocore.config import Config;c=boto3.client('lambda',config=Config(retries={'total_max_attempts':1}));print(c.update_function_configuration(FunctionName=sys.argv[1],RevisionId=sys.argv[2],Environment=dict(Variables=json.load(sys.stdin)))['RevisionId'])" $Api $Observed.RevisionId
if ($LASTEXITCODE) {throw 'API uncertain'}
aws lambda wait function-updated-v2 --function-name $Api
$Restored=Get-ApiConfig
Assert-Env $Restored $OldVars
if ($Restored.CodeSha256 -cne $DualRecord.CodeSha256) {throw 'API code'}
Test-Generation $Source ''
~~~

**stateが今回の候補の場合だけ** 次を実行する。旧/候補では自分の復元途中とCloudTrail等で立証できる場合に限定する。事故時に記録した候補のVersionIdとETagを使う。ETagはダブルクォート込み。APIが先に旧世代の応答を返すことが必須。S3のIfMatchで競合を検出する。原本をJSON再変換せず生バイトを送る。

~~~powershell
Assert-Frozen
$Restored=Get-ApiConfig
Assert-Env $Restored $OldVars
Test-Generation $Source ''
if ($IsOld -or !$Expected -or $Snapshot.sha -cne $Expected.sha) {throw 'not our release'}
$KnownEtag=Read-Host '今回の候補の記録済みETag（引用符込み）'
$KnownVersion=Read-Host '今回の候補の記録済みVersionId（未バージョン化時は空）'
if (!$KnownEtag -or $KnownEtag -cne $Snapshot.etag -or [string]$Snapshot.version -cne $KnownVersion) {throw 'version history'}
$RestoreState=@"
import sys,json,boto3,hashlib
from pathlib import Path
from botocore.config import Config
bucket,key,owner,src,old,new,etag,version=sys.argv[1:]
s=boto3.client('s3',config=Config(retries={'total_max_attempts':1}))
if 'IfMatch' not in s.meta.service_model.operation_model('PutObject').input_shape.members:raise RuntimeError('boto3 IfMatch required')
params=dict(Bucket=bucket,Key=key,ExpectedBucketOwner=owner)
def sha(x):return hashlib.sha256(x).hexdigest()
before=Path(src).read_bytes()
if sha(before)!=old or key!='gtfs/toei/state.json':raise ValueError('old bytes')
obj=s.get_object(**params,IfMatch=etag)
if obj.get('VersionId','')!=version or sha(obj['Body'].read())!=new:raise ValueError('conflict')
result=s.put_object(**params,Body=before,IfMatch=etag,ContentType='application/json',CacheControl='no-cache')
after=s.get_object(**params,IfMatch=result['ETag'])
if after['Body'].read()!=before or after.get('VersionId')!=result.get('VersionId'):raise ValueError('restore readback')
print('restored',old,result.get('VersionId'))
"@
if ((Get-ApiConfig).RevisionId -ne $Restored.RevisionId) {throw 'API drift'}
if ((Read-Host '今回の候補の64桁release SHAを作業票から再入力') -cne $Snapshot.sha) {throw 'stop'}
$RestoreState | python -B - $Bucket $StateKey $AccountId $OldFile $OldState.sha256 $Expected.sha $KnownEtag $KnownVersion
if ($LASTEXITCODE) {throw 'freeze and reconcile'}
~~~

**旧/旧になってから** 旧digestへ戻し、返却値とstateを再検査する。旧イメージ復元済みならそのまま確認する。旧v2が新設標柱で次の更新を完走できるか運用担当が判断する。

~~~powershell
Assert-Frozen
$Restored=Get-ApiConfig
Assert-Env $Restored $OldVars
if ((Get-StateRecord).sha -cne $OldState.sha256) {throw 'state'}
if ($Restored.CodeSha256 -cne $B[$Api].CodeSha256) {
    if ($Restored.CodeSha256 -cne $DualRecord.CodeSha256) {throw 'code drift'}
    $Restored=Set-ApiDigest $OldImage $Restored.RevisionId
}
Assert-Env $Restored $OldVars
if ($Restored.CodeSha256 -cne $B[$Api].CodeSha256 -or (Get-StateRecord).sha -cne $OldState.sha256) {throw 'restore check'}
Test-Generation $Source ''
if ((aws lambda get-function-configuration --function-name $Refresh --query RevisionId --output text) -ne $B[$Refresh].RevisionId) {throw 'weekly drift'}
if ((Read-Host '両端末・公開API・旧週次継続可・監視復帰の合格記録を確認後 RESUME-V2') -cne 'RESUME-V2') {throw 'keep frozen and alert'}
Set-WeeklyTimer $OldTimer DISABLED ENABLED
if ((Get-TimerConfig $NewTimer).State -ne 'DISABLED') {throw 'dual trigger'}
~~~

旧正常、旧タイマーのみ有効が完了条件。いずれの失敗時も無条件更新、同一操作の連打、候補削除を禁止する。切替前、初回公開時、復元後でRevisionId・ETag・VersionIdと時刻を別に記録する。新週次が世代を進めた場合は、ここでの初回復元を中止して直前の正常v3を審査する。
