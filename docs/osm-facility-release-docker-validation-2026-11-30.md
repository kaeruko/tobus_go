# 424施設候補のローカル同居性能検証

固定候補SHA 916ec00092fb085a7ef0018c07d4b8503194899b390b17c6062960da698bcba9。
製品コードによる2840件照合・通常1820件一致は利用者の実行ログで成功済み。
今回追加した run_release_docker.py は旧本番同居方式の保存済みローカルimage
toeigo-osm-coexisting-release:20261130 と candidate-release-image.json の
image ID一致を要求する。存在しなければ停止。AWS認証・pull・pushは行わない。
固定交通2ファイルをSHA照合。旧本番の依存を維持し、表示専用3ファイルと
固定OSM成果物だけをローカル候補imageに載せる。変更範囲外のAPI差分で停止。
既存のserve.py/probe.pyと同じ3,008MiB/1.7CPU/swapなし/read-only・loopback。
S3取得は検証済みローカル交通資産、Realtime停止は両群同条件。
検索3例の候補・順序・時刻・運賃・距離・時間を照合（既存のstep UUIDと
elapsed_secondsのみ正規化）。候補は固定サンプルの実HTTP完全一致、
424施設catalog全体、未知ID422、8並列32件と検索を確認する。
前回の同居ベンチと同じ方式だが、旧側は検索比較のみで旧OSM性能は再測定しない。
候補のHTTP startup、最初のOSM応答、通常/明示の異なるOD、キャッシュ並列、
catalog応答、RSS/cgroupを保存。単一試行の結果はAWS cold p99ではない。
startupと初回OSMは別指標。端末4秒超過は集計し、隠さない。
このコードは未実行・CI未確認。AWS・公開データ・アプリ配布は未変更。

## 2026-12-01 再検証

利用者の明示承認によりendpoint_offsets_mの隣接floatだけを許容し、固定66件・並列・最終メモリ・旧image比較を完了。[仕様と結果](osm-http-endpoint-offset-ulp-validation-2026-12-01.md)を参照。本文の停止記録は当時の原本として維持する。本番は未反映。
