# AndroidビルドのFlutter SDK整合性確認

後続作業で通常のPowerShell向け永続設定とビルド前検査を実装した。現在の設定・再検証結果は [PowerShell向けSDK設定の報告](android-powershell-toolchain-2026-11-30.md) を参照。以下は隔離環境での初回検証と当時の提案を記録したものである。

main `4a3fa860c6c570f4a6e4d8c6741da1ab0d28f954` を隔離コピーし、既存 `scripts/build_aab.ps1 -City tokyo` でrelease AAB生成に成功した。元の作業フォルダではclean/pub get/buildを実行しておらず、Android由来8ファイルの差分、既存18ファイルのステージ、OSM成果物を維持した。

| 項目 | 既存環境 | 再検証環境 |
| --- | --- | --- |
| Flutter | 3.50.1、C:/flutter/flutter/bin/flutter.bat | 3.47.9、C:/flutter/ci-3.47.9/bin/flutter.bat |
| Framework revision | ae9b586f34a8443573f82ef57c3bf914a908cbf7 | c197ca5199e9ee5661e865596c9c07294dfab51c |
| Dart | 3.14.0 | 3.13.7 |
| Java | Android Studio同梱21.0.10 | 別導入Temurin 17.0.21.1+2 |
| Gradle / AGP / Kotlin | 8.14 / 8.11.1 / 2.2.20 | 同じ、設定変更なし |

既存SDK内DependencyVersionCheckerの最低値はGradle 9.3.1 / AGP 9.1.1 / Kotlin 2.4.10で、リポジトリ設定を満たさない。3.47.9の最低値は8.14 / 8.11.1 / 2.2.20で、現在設定と一致する。失敗した実行そのものの完全ログは取得していないが、SDKとプロジェクト設定の不整合を確認できた。バリデーションを回避する必要はなく、今回もdependency-validationのスキップは使用していない。

Flutter公式Windowsアーカイブ/一覧URLが404だったため、[公式3.47.9タグ](https://github.com/flutter/flutter/releases/tag/3.47.9)を別ディレクトリへcloneし、タグのcommitと取得後のframeworkVersionを照合した。既存SDKをcheckout・upgrade・downgradeしていない。Javaは公式Adoptium GitHubリリースを別途取得し、配布元SHA-256と照合してから展開した。SDK・Javaの入力情報とハッシュは `.automation/android-flutter-ci-2026-11-30/`。

FlutterはJAVA_HOMEよりAndroid StudioのJavaを優先するため、JAVA_HOMEだけでは17を選べない場合がある。今回は専用APPDATAの `.flutter_settings` にjdk-dirを指定し、既存のユーザー設定を変更せず、doctorでJava17の実行パスを確認した。Gradle・AGP・Kotlin設定ファイルとbuild_aab.ps1は元ファイルとbyte単位で一致する。

## AAB結果と既存差分

成功したAABは1.0.46+57、71,114,492 bytes、SHA-256 `62f9e9f2f75e827beec87168a35ea6988337123872c2f29dd3bb78af4baae4fc`。生成後に `.automation/android-flutter-ci-2026-11-30/app-tokyo-1.0.46+57-release.aab` へ保全した。署名には既存のローカル署名設定を使用した。公開・ストア送信・Git追加はしていない。元のpubspec.yamlのbuild番号は変えていない。

作業コピーは `.automation/aab-ci-20261130/source/`。Git管理されている未使用の外部zipシンボリックリンクはコピー時の安全チェックで検出し、Flutter assetsに参照がないことを確認してexportから除外した。リンク先を書換えたり削除したりしていない。

既存の8ファイルは、4言語の生成コードの空行削除、Firebaseプラグイン登録順変更3件、SDK3.50.1に対応するtest_api/listenのlock更新1件であり、そのまま保全した。今回3.47.9でpub getした結果は隔離コピー内だけに存在する。元の差分を復元・削除・コミットしていない。

## ビルド前のSDK確認案（本体スクリプトは未変更）

`Set-StrictMode` / `$ErrorActionPreference = 'Stop'` の直後、clean/pub getやpubspec更新より前に次の確認を置く。以後の全Flutter呼出も同じ実行パスを使い、PATH変更で別SDKが混入しないようにする。

```powershell
$expectedFlutterVersion = '3.47.9'
$flutterCommand = (Get-Command flutter -CommandType Application -ErrorAction Stop).Source
$versionOutput = & $flutterCommand --version --machine
if ($LASTEXITCODE -ne 0) {
    throw "Flutter SDK inspection failed: $flutterCommand"
}
try {
    $sdk = ($versionOutput -join "`n") | ConvertFrom-Json -ErrorAction Stop
}
catch {
    throw "Flutter SDK version response was not valid JSON: $flutterCommand"
}
if ($sdk.frameworkVersion -ne $expectedFlutterVersion) {
    throw "Flutter $expectedFlutterVersion is required; found $($sdk.frameworkVersion) at $flutterCommand. No clean/pub get/build was run."
}
Write-Host "Flutter SDK: $($sdk.frameworkVersion) ($flutterCommand)"
```

指定版はCIと二重管理するより、将来 `.flutter-version` 等の共通ファイルをCIとスクリプトが読む形がよい。SDKの自動更新や別バージョンへのフォールバックは行わず、不一致で停止する。任意の `-FlutterSdkPath` を追加する場合も、バージョン検査は省略しない。今回の依頼は提案なので、既存buildスクリプトへの適用はしていない。

再利用するときは新しいPowerShellプロセス内で3.47.9のbinをPATH先頭にし、専用Java17と専用Flutter設定を選ぶ。現在の差分を保持する場合は今回と同じ隔離コピーを使う。環境値・実行パスは `build-environment.json`、doctorログ、成功ログ、SHA・保全確認は `build-result.json` に記録した。既存SDKのPATHやユーザー設定を恒久変更していない。
