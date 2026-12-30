# 週次再生成で完成グラフのSHAが変わる原因

2026-12-30 JST。main 535e963bc8aa0d1524310704cc461779fc0a4a7e で調査。8aba1ab からAPIソースの変更なし。[切替停止時の記録](toei-gtfs-v3-cutover-check-2026-12-30.md)にあるLinux間の差を特定した。本番・リポジトリの実装には変更なし。

## 原因と影響

api/toei_gtfs_topology_v2.py の _rail_manager が _RAIL_MANAGER_FIELDS を frozenset の反復順で setattr する。新規属性の挿入順がPythonのプロセスごとに変わり得る。api/toei_gtfs_native_stage.py の pickle.dump（protocol 5）がこの順序を保存する。完成グラフのSHA、格納キー、stage SHAが変わるため、同じ入力を再生成しても公開処理の same_stage で同一と認識できない場合がある。重複配信で実際に再公開されたという観測はない。

## 切り分け

1. 12月30日版の保存済みLinux生成物2件のmanifestとグラフのSHA・長さを照合。最初の違いはpickleフレーム長、続く差は東京メトロの属性名。TMの38属性のうち位置が違った8件はすべて鉄道属性だった。
2. 読込後にそのまま再保存しても元のファイルを再現できず、読込済みオブジェクトの並べ替えだけでは証明できなかった。そこで replay.py で生成時の書き出し直後に同一メモリ上のデータを用い、TMの鉄道属性の順序だけを保存済み2通りに変えて別途シリアライズした。属性値は変更せず元の順序を復元。元の生成処理と検証はそのまま実行した。
3. 各47,767,922バイトがそれぞれ元ファイルに完全一致。88e76ba6…と7fc3e616…の差を順序だけで再現した。先のWindowsとLinux間の徒歩距離差は別件であり、旧Windows候補は引き続き使用不可。

## 隔離試験と提案

実URL検証用Linuxイメージ e0b677a9… をネットワークなしで使用。trial.py で各コンテナの一時領域へPythonソースをコピーし、_rail_manager の1行を次のように変更した。

```python
for name in sorted(_RAIL_MANAGER_FIELDS):
```

同一の原本ZIP・参照資産で PYTHONHASHSEED=1 と 42 の独立した2プロセスを実行。両方で build_native_stage と validate_candidate（12月30日起点、210円）が合格。check.py で両ログの結果全体が一致。3,690標柱、150路線、60,435便、徒歩20,788辺。試験用の基準revisionは8aba1abのまま、コードSHAは一時コピーから実測。試験結果は本番の候補・承認記録に使用しない。

| 対象 | 両方に共通するSHA-256 |
|---|---|
| 完成グラフ | 1b19b86d517538611c846f6ca9098b6ceee2b1e87e7a79fe30fae7ee78de4f6b |
| stage | d1cdf6dee5bd19aac65467f33206202d48bc34a0c7a876d6f9fe4b16f32fbb75 |

修正は上記1行と異なるシードでの再現性回帰試験を推奨。原本SHAだけでの公開省略、検証の緩和、運用環境のシード固定は不要。正式版では生成と検証のLinux環境を揃え、実際のrevision・コードSHAで生成した候補を審査する。独立再生成後の再配送が unchanged となり、APIのRevisionId・stateのETagが不変であることは未確認。公開URL・実機の判定条件も引き続き適用する。

## 原本

.automation/toei-gtfs-repro-2026-12-30/ 以下の inputs.py、offset.log、inspect_graph-1.log、permutation-1.log（入力違いで停止）、cross-1.log、replay-1.log、trial-1.log、trial-42.log、check.py と各スクリプト。入力は .automation/toei-gtfs-cutover-2026-12-30/linux/ の release、second と .automation/toei-gtfs-publication-2026-12-30/verified/s3/source。コンテナでは順に linux を /in、source を /refs、調査ディレクトリを /diag に読み取り専用マウントし、/tmp は一時領域、/diag をPythonの検索パスに追加した。

## 正式修正と再生成後の重複公開確認

main 535e963bc8aa0d1524310704cc461779fc0a4a7e の作業ツリーに上記の sorted を適用した。テストは異なるハッシュシードで別プロセスを起動し、鉄道属性を持つ時刻表のpickleのSHAを比較する。変更前のLinuxイメージで失敗を再現。修正後はローカルの test_toei_gtfs_topology_v2 全件と test_scheduler_and_duplicate の計14件が合格した。

同じLinuxイメージに変更したソースをコピーし、原本と参照資産を読み取り専用でマウントした。シード1・42の別プロセスで生成し、それぞれ不変資産の保存・再読込を通過した。完成グラフは上記と同じ1b19b86d…、manifestは両方 4f509b0abd5455b179805afb7faefc5925b08ee3f6bb7b64825f6fd019a89f1e でバイト一致。試験上のrevisionは535e963…、生成コードSHAは実測値。正式配備時は配備元のrevisionを用いる。

ローカルの模擬S3・Lambdaと模擬初回審査・正常応答を使った。初回publishの結果は published。再生成した候補で review_handler と publish を実行し、候補検証、公開資産読込、運行日・運賃確認を通過した。結果は unchanged。API RevisionIdは before-updating-complete のまま、stateの全バイトが一致し、stateへの書込みは0件。週次判定記録1件のみ作成。今回の対象は同一入力の逐次再生成で、実AWSのRevisionId・ETagは未計測。

原本は .automation/toei-gtfs-determinism-2026-12-30/ の red.log、local.log、duplicate2.log、check.py とソース写し。duplicate.log は初回の起動方法で __file__ が未定義のため停止し、runpy.run_path で実行した。greenAttempt.log は修正前の失敗を再現したログ。自動審査が条件分岐を含む試験スクリプトの実行を拒否したため、修正後は作業ツリーで unittest を直接実行した。

## 実AWSでの独立再生成と週次公開判定

2026年12月30日、米国西部オレゴンの一時環境で合格。12月30日版の保存ZIPと固定参照資産を使用した。生成Lambdaのソースは作業ツリーの修正済みファイルとSHA一致。検証専用アダプターを含むコードSHAは929731e6…、生成revisionは既存検証手順の固定値53012274…。本番候補には正式配備元のrevision・イメージを使う。

初回は専用バケット内の模擬承認で世代を登録した。続いてSchedulerと同じ入力で週次入口Lambdaを同期で1回呼び出した。原本を再度読み込んで生成し、判定・公開Lambdaを経由した。API確認には非本番関数の直接呼び出しを使った。入口実行時間は95.81秒。起動確認、ウォームアップ、経路、運賃、最終起動確認に合格した。

- 初回manifestと再生成後の週次判定記録が指すstageはともに 0114514047dc0a41d942c1b819a587ce5b73abf6908ac88fa5fe73ca7fdd0e89。判定記録のSHAと直前世代の参照先を照合した。
- 公開結果は unchanged。API RevisionId、S3 stateのVersionId・ETag・サイズ・SHAが実行前後で一致。stateのバージョン数は1件を維持した。逐次再生成に伴う再公開防止を実AWSで確認した。
- ECR転送開始時の接続エラー後、専用リソースの設定と空のリポジトリを確認して転送を再開した。イメージdigest一致を確認。撤去後、作成記録22件すべてに撤去記録があり、専用環境の消滅確認も完了した。

原本は .automation/toei-gtfs-aws-repro-20261230-2145/ の build.json、initial-build.json、before.json、regenerated.json、after.json、duplicate-proof.json、cleanup.json。再実行には api/benchmarks/toei_weekly_lab の手順で新規の専用環境を構築し、provision後に同ディレクトリの seed.py、duplicate.py を検証原本から使用し、teardown.py で撤去する。試験条件は同じZIPの逐次2回生成。初回本番審査には修正後の正式な候補を使う。
