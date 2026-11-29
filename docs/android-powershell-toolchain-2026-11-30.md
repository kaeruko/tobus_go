# 通常のPowerShell向けAndroid SDK設定とビルド前検査

2026-11-30、既設のFlutter 3.47.9とTemurin Java 17をユーザー設定へ反映し、新しく起動した通常のPowerShell 7から `scripts/build_aab.ps1 -City tokyo` によるrelease AAB生成を確認した。Gradle 8.14 / AGP 8.11.1 / Kotlin 2.2.20は変更していない。dependency validationも有効のままである。

## 永続設定

| 対象 | 設定内容 |
| --- | --- |
| ユーザーPATH先頭 | `C:\flutter\ci-3.47.9\bin`、`C:\flutter\jdk-17.0.21.1+2\bin` |
| ユーザーJAVA_HOME | `C:\flutter\jdk-17.0.21.1+2` |
| Flutterのjdk-dir | `C:\flutter\jdk-17.0.21.1+2` |
| AndroidのローカルSDK参照 | Git管理外の `android/local.properties` のflutter.sdkを3.47.9へ設定 |
| PowerShell 7起動設定 | CurrentUserAllHostsの `profile.ps1` で上記PATHを優先し、JAVA_HOMEを設定 |

旧FlutterのPATH項目だけを除き、他のユーザーPATH項目を保持した。マシンPATH、既存SDK本体、Android Studio同梱Javaは変更していない。FlutterはAndroid StudioのJDKを優先する場合があるため、JAVA_HOMEに加えて `flutter config --jdk-dir` も設定した。他のFlutterユーザー設定は保持した。

PowerShell 7プロファイルの実体は、このPCでは `C:\Users\mail\OneDrive\Documents\PowerShell\profile.ps1`。既存プロファイルがないことを確認して作成した。古い環境を引き継いだ親プロセスから新しいPowerShell 7を起動しても正しいSDKが選ばれることを検証した。実行ポリシーは変更していない。

設定反映後はPowerShellを起動し直す。Windows TerminalやVS Codeの既存ターミナルを使っている場合は、アプリ全体の再起動で親プロセスの環境も更新できる。確認方法は次のとおり。

```powershell
Get-Command flutter, java | Select-Object Name, Source
flutter --version
java -version
.\scripts\build_aab.ps1 -City tokyo
```

通常のPowerShell 7.6.10でビルドを検証した。Windows PowerShell 5.1でもレジストリの最新環境を取り込んだ際のコマンド選択を確認したが、既存のRestricted実行ポリシーは保持している。ビルドにはPowerShell 7を使用する。

## ビルド前検査

`scripts/build_aab.ps1` のStrictMode設定直後に `scripts/android_build_toolchain.ps1` を読み込み、次を検査する。いずれもclean、pub get、pubspec更新より前に実行する。

- PATHで解決されるFlutterのframeworkVersionが厳密に3.47.9であること。
- PATHのJavaとJAVA_HOMEのJavaがともに17であること。
- 同じFlutterの `config --machine` が報告する実際のJDKも17であること。
- バージョン照会が成功し、有効な応答を返すこと。Java照会は15秒でタイムアウトする。

後続のclean、pub get、analyze、buildは、検査で確定したFlutter実行パスを使用する。バージョン不一致を自動修復したり、dependency-validationを回避したりする処理は追加していない。

## 検証結果

再現用スクリプトは `api/benchmarks/android_toolchain_2026_11_30/check_guards.py`。実行ごとに未使用のtrial名を指定する。

```powershell
python -X utf8 api/benchmarks/android_toolchain_2026_11_30/check_guards.py --trial guard-tests-next
```

ローカルのJava 17とAndroid StudioのJava 21を検証入力に使う。各ケースは隔離したプロジェクトと模擬Flutterメタデータで実行する。今回の10件はすべて成功した。

| ケース | 結果 |
| --- | --- |
| Flutter 3.50.1 / Flutterなし / 不正なJSON | clean・pub get・build前に停止 |
| PATHのJavaなし / Java 21 | 同上 |
| JAVA_HOMEなし / Java 21 | 同上 |
| PATHとJAVA_HOMEは17、Flutterが選ぶJDKは21 | 同上 |
| 正しいSDKの模擬応答 | SDK検査を通過し、後段のMapsキー未設定検査で停止 |
| 実際に導入したSDK | 通常のPowerShell起動環境で検査成功 |

停止ケースではbuildディレクトリの番兵とpubspecが変化せず、Flutterのclean/pub get/build呼び出しも発生しないことを確認した。

さらにmain `39be88043813a7039f6e90282bf513f81f4a0852` の隔離コピーへ今回のスクリプトを重ね、新しく起動したPowerShellからAABを生成した。一時的なSDK用環境変数や専用APPDATAは使用していない。既存の署名設定とMapsキーを使用し、公開・アップロードは行っていない。

| 項目 | 結果 |
| --- | --- |
| Flutter / Java | 3.47.9 / Temurin 17.0.21.1+2 |
| ビルド | Tokyo release、1.0.47+57、成功 |
| AAB | 71,115,232 bytes |
| SHA-256 | `7e91ecaa39676c8d3a36efa1167261aa43530986d5723d65e12e6c97ca53135c` |
| Gradleタスク時間 | 約90秒 |

Gradle・AGP・Kotlin設定、元リポジトリのpubspec、本番データ、OSMコードは変更していない。元リポジトリの生成コード・lock等8ファイルは作業開始時の差分と照合して保持した。既存のインデックスと11月28日のベンチマーク8フォルダも保持した。

## 原本と保全

検証結果は `.automation/powershell-android-sdk-2026-11-30/`。`build-result.json`、`guard-tests-verified/results.json`、`normal-shell-aab-build.log`、`new-shell-from-stale-parent.json` に結果を保存した。AABは同ディレクトリの `app-tokyo-1.0.47+57-release.aab`。隔離ビルドコピーは `.automation/aab-sdk-env-20261130/source/`。

最初の検査ハーネスはWindowsの環境変数名の大文字化により起動前に停止した。ハーネスを修正して10件を完了し、最初のログも残した。これは製品ビルドの失敗ではない。

変更前のユーザー環境、プロファイル情報、Flutter設定、local.propertiesは同ディレクトリに保全した。これらの非公開バックアップや署名設定を含む隔離コピー、AABはGit追加しない。AWS設定・本番環境には操作していない。
