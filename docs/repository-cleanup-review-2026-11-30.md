# ローカル未コミット差分の整理確認

main `a082658ca25d3172f718a85aef5cd6a95dbc5ade` を基準に調査した。AWS・本番データ・自動デプロイ設定を変更せず、TOKYO_API_AUTO_DEPLOY=falseを読み取り確認した。削除・復元は行わず、次の候補を利用者の承認待ちとする。原本・開始時patch・各ファイルSHA・検査結果は `.automation/repository-cleanup-2026-11-30/`。

## 独立コミットする成果

- 都営バス調査18ファイル：当初ステージ内容だけ。公開用JSON11件はmanifestのサイズ・SHAとGit indexの内容が一致し、非公開原本のSHA・相対パス変換との対応も一致。入力4件と11月25日グラフのSHAを再確認した。757パターン・726停車順・14,224乗車エッジの一致と座標差分3標柱が報告と整合する。提供CSVの7標柱や未確認判断との区別も維持する。これは11月25日公開グラフを対象とした歴史的調査で、現在本番の新しいグラフと混同しない。
- OSM本番反映：報告書1件、再現・検証・手動反映用コード4件だけ。44.7 MB成果物、交通pickle、原本、AWSスナップショット、資格情報、一時Docker設定、ログはGitに含めない。手動反映コードは当時のrevision/CI/現行imageを固定しており、現在のリリースへ無条件に再実行するスクリプトではない。
- Android環境報告：報告書1件だけ。SDK/Java ZIP、SDK本体、AAB、署名設定、キーは含めない。build_aab.ps1へのSDK確認は提案であり、スクリプト本体は変更していない。
- 本整理報告は上記3テーマと混在させない独立した記録とする。

確認対象の48ファイル（コミット対象成果24件＋未コミットの11月28日24件）を、AWS/GitHub/Google/OpenAI/Slackトークン、秘密鍵、認証付きURL、資格情報の文字列代入、URLのtoken/keyパラメータで検査し、検出0件。JSON parse、Python AST構文確認も実施した。ハッシュ・AWSアカウント識別子・既に公開されているresource名は資格情報と区別した。今回スクリプトや本番HTTPを実行して再デプロイすることはしていない。

## Flutter由来8件の復元候補（未実施）

実際にFlutter 3.47.9 / Java17で成功した隔離コピーと、HEAD・現在の作業ファイルを改行差を除いて比較した。ビルドの詳細は [SDK整合性報告](android-flutter-ci-alignment-2026-11-30.md)。

| 優先候補：HEADへ復元する4件 | 判断 |
| --- | --- |
| `pubspec.lock` | HEADと成功した3.47.9環境が一致。現在差分はtest_api 0.7.14とlisten追加で、3.50.1依存指定に対応。3.47.9の固定test_apiは0.7.12 |
| `macos/Flutter/GeneratedPluginRegistrant.swift` | HEADと3.47.9生成物が一致。現在差分はFirebase登録順のみ |
| `windows/flutter/generated_plugin_registrant.cc` | 同上。登録対象の増減なし |
| `windows/flutter/generated_plugins.cmake` | 同上。リンク対象の増減なし |

| 任意候補：整形差分としてHEADへ復元する4件 | 判断 |
| --- | --- |
| `lib/l10n/app_localizations_en.dart` | import間の空行削除だけ。現在ファイルは3.47.9生成物とも一致 |
| `lib/l10n/app_localizations_ja.dart` | 同上 |
| `lib/l10n/app_localizations_ko.dart` | 同上 |
| `lib/l10n/app_localizations_zh.dart` | 同上 |

前者4件はCI指定環境と整合させる復元を推奨する。後者4件は機能差がなく、3.47.9でも再生成されるので復元しても将来また現れ得る。いずれも利用者の承認を得るまでは現状を維持する。既存の翻訳・プラグインを削除する提案ではない。

## 11月28日ベンチマーク8フォルダ

全8フォルダに24ファイル、合計199,999 bytes、最大17,456 bytes。Python19件・README5件のみ。バイナリ、大容量データ、秘密ファイル、シンボリックリンクは見つからなかった。Gitで到達可能な全refsのobjectと比較して完全一致ファイルは0件。現在の製品APIの非自明な関数ASTとの完全一致は `bounds.py:weight` と `api/tokyo_cost_bounds.py:weight` の1関数だけだった。部分的なロジック継承は全ファイル重複とは区別する。

| フォルダ（`api/benchmarks/` 配下） | 件数 / bytes | 内容・再現条件と判断 |
| --- | ---: | --- |
| `tokyo_candidate_contract_2026_11_28/` | 3 / 26,581 | 合成GTFSの全列挙・複数候補契約・1 ULPの保存証拠。隣接するcost検証モジュールと保存入力に依存。歴史的証拠として保持 |
| `tokyo_cost_bound_validation_2026_11_28/` | 5 / 54,490 | 逆向き下界とh=0、185条件・合成対照の比較。weight関数は製品側と一致するが、検算・比較・候補証拠は固有。保持 |
| `tokyo_cost_history_2026_11_28/` | 5 / 47,981 | A/B/C/Dの経路履歴・状態削減試作と独立対照。現在の実装へ取り込まれた概念もあるが、試作比較と再生記録の用途が残る。保持 |
| `tokyo_cost_production_2026_11_28/` | 1 / 3,247 | 保存B応答と製品統合の照合。READMEなし、保存済みmatrix等が必要。保持、手順補足後にGit化を検討 |
| `tokyo_cost_space_2026_11_28/` | 3 / 31,512 | 打切りfrontier、支配・実コスト・逆向き下界診断。現在のsource SHAでは一部guardが通らない。歴史的sourceを隔離して使う。保持 |
| `tokyo_future_profile_2026_11_28/` | 3 / 21,492 | 時刻表choicesのbefore/退役after、ASGI・profile・RSS比較。保存済みbefore/after sourceが必要。保持 |
| `tokyo_preproduction_2026_11_28/` | 2 / 10,052 | 当日GTFS同一性と公開HTTP smoke。READMEなし、日付・feed・接続先で結果が変わる。今回は本番を呼ばない。保持 |
| `tokyo_release_check_2026_11_28/` | 2 / 4,644 | 列車具体便IDの照合とCMSのHEAD/worktree比較。READMEなし、入力SHAとfail-fastに補足が必要。保持 |

主要な保存グラフ2件、compiled GTFS、バス/メトロZIP、退役before/after sourceの7ファイルを実際にSHA検証して一致した。入力matrix、候補差分、合成入力、Windows用venvも存在する。一方、固定された古い `tokyo_search_labels.py` のSHAと現在mainは一致しない。到達可能な `60b2f2b741d04e1f604d551e81e2d97ec02f0973` の当該sourceをCRLFで保存した場合に旧SHAと一致することを確認した。現行コードのSHAへ書換えてguardを通すのではなく、再現するなら当時source・改行・依存を隔離して固定する必要がある。

したがって、入力の存在と一部SHAの再現条件は確認できたが、現在mainで全8フォルダをそのまま実行できるとは扱わない。古いDocker imageタグの再取得・全matrix再実行・性能再計測は実施していない。保存記録の再現と現在の製品回帰テストは区別する。

追加で見つかった改善点：

- `verify_gtfs.py` はpickleを読む前の固定SHA照合がない。ローカルで検証済みの入力を前提にしているが、再利用時は明示的なSHA確認を追加すべき。
- `compare_cms.py` は子テストのreturncodeを表示するだけで非0を伝播しない。検証ゲートとして再利用するならfail-fastの修正が必要。
- `production_smoke.py` は公開HTTPへアクセスする。今回の「AWS・本番を変更しない」整理では実行せず、静的に確認した。
- READMEのない3フォルダと、横断import/固定入力/旧source/ローカルDocker imageの準備手順を補う余地がある。

このため8フォルダは今回コミットも削除もしない。単純な重複や大容量不要物と判断できるものはなく、全24ファイルをSHA付きで保全した。将来の別作業で手順とguardを整えて歴史的検証スクリプトとしてGit管理するか判断する。

## 保全

削除・復元・AWS操作は行っていない。比較や資格情報検査は読み取りのみで、ベンチマークはAST解析・入力ハッシュ確認まで。成果物の原本やスナップショットを上書きしない。公開対象だけをパス指定でステージし、都営バス・OSM・Android・整理報告を別コミットにする。pushは今回の依頼に含めず実施しない。
