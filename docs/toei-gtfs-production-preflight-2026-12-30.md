# 都営GTFS 本番移行前の確認

2026-12-30 JST。対象はmain 5301227424df0fb0d4026e696c63f5b9b89d7140 と手元の累積差分。v3本番移行の承認を受けて調査。本番への書き込み、Invoke、デプロイは行っていない。

## 現行世代と退避

本番は12月20日版（bdc914a81b97230a4b1141f74653976f6e814d58165b5408fcf662129e917dd3）、固定鉄道・バス参照と topology/v1 を用いた compiled v2。APIにLambdaエイリアスはない。APIの環境設定を更新すると利用者に直接影響する。

計測原本は .automation/toei-gtfs-prod-preflight-2026-12-30/。verify_toei_production_baseline.py の初回はストリームの型の違いで停止し、readでの分割取得に修正後、run2で完了した。週次Lambdaの配備ZIPをCodeSha256と照合。APIのイメージdigestのECR存在、stateと固定manifestのバイト一致、元ZIP・compiled・グラフのSHA、処理前後のRevisionIdとstate ETagの不変を確認。退避はデータ原本と配備情報のみ。Lambda秘密値は保存していない。切替直前に再照合し、差異があれば停止する。

## 判定

[非本番検証](toei-gtfs-aws-stage-2026-12-30.md)の実行用コードは非本番専用。toei_gtfs_release_manifest は明示的に公開不可の isolated_draft のみを受理し、toei_gtfs_stage_refresh は staged_only で終了する。APIの staging_bucket は本番バケットと一致すると停止する。保護条件を無効にしたり本番名を偽装したりしない。現行の gtfs_refresh_compiled はv2用なので、v3公開の代用にならない。通常モードの全7件検証を維持した本番用の生成・読込契約、RevisionIdとETagで保護する公開処理、CIと監視の対応、切替中断と復元の検証が必要。画像・OSM・配布済み端末の確認は未完了。

## 現行データだけを先に更新する場合

配備済み週次ZIPのコンパイル・再読込・トポロジー再生成・照合をネットワーク無効のPython 3.14コンテナで再現した。12月30日版 cd856ea5dc6f4cef2bbd96a14e0d785ff4fcce093ae3969e291f192cdbbf3a1a は150路線、728パターン、60,435便で合格。check_v2.py と v2.log に記録。S3公開、API反映、公開後監視は未試行。

この操作はv3切替と別の本番更新。現行ハンドラはイベント引数を破棄し、その時点の公式配信を再取得して直接公開するため入力のSHAを呼出引数で固定できない。更新実施時は配信版と本番ピンを直前に再照合し、更新後にstate、APIピン、公開ヘルスと代表検索を照合する。障害時には更新した世代を特定し、他の変更がなければ退避した旧ピンと対応するstateをRevisionId・ETag条件付きで手動復元する。新規標柱が再び登場した際のv2の問題は残る。
