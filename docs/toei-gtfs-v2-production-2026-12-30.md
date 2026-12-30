# 都営GTFS 12月30日版 本番データ更新

2026-12-30 JST。承認対象のv2のみを配備済み toeigo-gtfs-refresh で同期実行1回。更新前の週次ZIP、state、固定manifest、公式ZIP、compiled、グラフは .automation/toei-gtfs-prod-preflight-2026-12-30/run2/ に保全。APIイメージはECRのdigestを確認。直前にローカルSHA、S3 ETag、両関数RevisionIdとコードSHA、APIピン、公式ZIPのSHAを再照合した。

12月20日版 bdc914a81b97230a4b1141f74653976f6e814d58165b5408fcf662129e917dd3 から12月30日版 cd856ea5dc6f4cef2bbd96a14e0d785ff4fcce093ae3969e291f192cdbbf3a1a へ更新。関数はupdatedを返し、56.24秒、最大1,594 MB。更新後もAPIイメージと週次コード、固定グラフは変更なし。v3の配備、設定変更なし。

- S3のstateと固定manifestの一致、原本とcompiledおよびグラフのSHA、Lambdaピン、/healthz と /warmup のready、/route のヘッダーを照合。路線070の直通55分。公式GTFSの通常大人運賃210円、/fare/apply の都営乗車証適用後0円。通常額は公式のfare_rulesとfare_attributesで確認した。
- calendarとcalendar_datesから生CSVを独立集計。葛西駅前0307-04・秋26（081）の /bus/next 全発時刻が以下の6日計208件で一致。

| 運行日 | GTFS全体の有効便数 | 代表標柱の発時刻数 | 始発 |
|---|---:|---:|---|
| 12/30 | 11,668 | 33 | 06:25 |
| 12/31 | 11,568 | 33 | 06:25 |
| 1/1〜1/3 各日 | 11,431 | 33 | 06:25 |
| 1/4 | 14,801 | 43 | 06:20 |

- 早朝の公式GTFS-RT 7件全てのtrip_idが静的データに存在。路線281の1台を /bus/location で再取得し、車両ID、座標、配信鮮度約31秒を確認。
- Schedulerは毎週月曜04時JST、有効、最大再試行2回、最大イベント経過3600秒、予約同時実行1、2,048 MB、180秒。対象ARN、設定と更新日時は前後一致。次回は2027-01-04。新規標柱を伴う次回以降の失敗リスクはv2に残る。

原本は .automation/toei-gtfs-20261230-v2-production/ の before.json、official.zip、invoke.json、after/、schedule-after.json、probe.json、各日付JSON、rt-*.json。再実行防止用に初回記録を維持する。切り戻しが必要なら、現行の更新が他者に変更されていないことを確認し、旧固定manifest・旧世代のピンをRevisionId付きで復元し、今回のstateのETagを条件に旧stateを復元。変更競合なら停止する。
