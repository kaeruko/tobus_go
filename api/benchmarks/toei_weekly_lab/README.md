# 週次更新の一時AWS環境

リポジトリ直下から実行する。実行ごとに新しい作業ディレクトリを使う。米国西部（オレゴン）専用。事前にアカウント、予算、非本番作成・検証・撤去の承認範囲を確認する。本番のScheduler、バケット、Lambda、GitHubは操作しない。

## 前提

Python 3.12、boto3 1.43.73、AWS認証、Docker DesktopのLinuxコンテナ、隔離用ベースイメージ toeigo-pubcheck-dec30:3.11 が必要。ベースはプロジェクトのAPI依存を含むLambda Python 3.11イメージ。今回のベースdigestは sha256:e685d8d489afa1b1813e37775ecd86d26da997ab08db2f1f446e713dda10e92a。build.py が切替対象のGTFSコード、検証アダプター、2つのZIPだけを上に追加する。

.automation/toei-gtfs-publication-2026-12-30/verified/ の current と incident の source.zip、各JSON、s3/source の固定参照資産およびmanifestを使う。GTFSの有効期間と実行日から8日間の運行、代表経路、運賃を確認する。期間外の再演では有効な世代を用意する。実時計の検証は省略しない。初回世代は専用バケット内の模擬承認で用意する。外部ODPTトークンや本番URLは不要。

## PowerShell

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$b = 'api/benchmarks/toei_weekly_lab'
$d = '.automation/toei-gtfs-aws-weekly-' + (Get-Date -Format 'yyyyMMdd-HHmmss')
python -B -X utf8 "$b/build.py" $d
python -B -X utf8 "$b/lab.py" $d plan
$scope = (Get-Content "$d/scope.json" -Raw | ConvertFrom-Json).prefix
Get-Content "$d/policies.json"
```

scope.json のアカウントとランダムな接頭辞を確認し、以下を一度だけ実行する。途中失敗時はログ、実リソースと作成記録を照合し、完了済みの構築や公開を再送しない。

```powershell
python -B -X utf8 -u "$b/lab.py" $d $scope
python -B -X utf8 -u "$b/iam_check.py" $d $scope
python -B -X utf8 -u "$b/provision.py" $d $scope
python -B -X utf8 -u "$b/anchor.py" $d $scope
python -B -X utf8 -u "$b/timer.py" $d $scope
python -B -X utf8 -u "$b/cases.py" $d $scope
python -B -X utf8 -u "$b/collect.py" $d $scope
```

timer.py はAWS時刻から75秒後の at 式を一度だけ登録する。時刻に最大1分程度のずれを見込む。通常更新はScheduler起点であり、後続試験は同じ入力で入口Lambdaを同期呼出しする。異常通知は一時SNSと暗号化SQSで受け取る。運賃不一致とAPI更新後の障害は検証用関数の環境で注入する。

## 撤去

成功・中断とも、実行中の関数終了を確認して次を実行する。端末を再起動した場合も同じ作業ディレクトリから scope.json を読み直す。

```powershell
python -B -X utf8 -u "$b/teardown.py" $d $scope
Get-Content "$d/cleanup.json"
```

作成記録がある専用リソースだけを対象にする。単発予定、グループ、購読、トピック、キュー、関数・ロール・ログ、S3の全バージョンおよび未完了転送、ECRイメージとリポジトリの順に撤去し、不在を確認する。中断時は removed 記録と実際の状態を照合する。ログと試験証跡はローカルに残す。
