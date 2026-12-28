# Android エミュレーターの APK インストール復旧

2026年12月19日に `emulator-5554`（`Pixel_7_16GB`）で Tokyo デバッグ版 `jp.cloxs.toeigo` の起動と Flutter デバッガー接続を復旧した。

## 調査結果

- エミュレーターは起動済みで ADB シェルが応答し、`/data` の空き容量は約 10 GB あった。ゲスト RAM は 2 GB で、調査時に約 1.5 GB のスワップがほぼ埋まっていた。
- Google Play 開発者サービスの更新処理が続いていた。19時07分の再試行で約 88 MB の APK の転送は 0.6 秒で完了し、端末側のインストール完了までの総所要時間は 187.38 秒だった。Android のログでは Google Play 開発者サービスの更新が 19時10分39.724秒に完了し、Tokyo 版のインストールはその約 0.5 秒後に完了した。
- 最初に切断した Flutter プロセスについては、PID 8190 が後続の再試行時の明示的な停止で終了した記録が残っていた。最初の `Lost connection to device` と `Streamed Install` 失敗の直接原因は未特定。今回の復旧操作より前に旧版の削除が記録されており、以前のアプリデータが失われた可能性がある。

## 復旧と検証

ビルド済み APK を `adb install --no-streaming -r -t` で転送してインストールした。`-r` は既存のアプリデータを維持する上書きインストールを指定する。端末に入った APK の SHA-256 がビルド済み APK と一致し、`MainActivity` が起動して前面に表示された。`flutter attach -d emulator-5554 --app-id jp.cloxs.toeigo` 相当のデバッグ接続が成功し、接続解除後も同じアプリプロセスが前面で稼働していた。

検証の原本は `.automation/android-install-2026-12-19/` に保存した。`install-timeline.txt` にパッケージの処理時刻、`install-no-streaming-status.txt` に実行結果と所要時間、`apk-sha256.json` と `installed-apk-sha256.txt` にハッシュ、`flutter-attach.txt` と `app-top-activity-after-attach.txt` にデバッグ接続と前面表示の検証結果がある。
