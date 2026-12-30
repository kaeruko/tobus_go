# 都営GTFS移行：入力契約v3の隔離実装（2026-12-28）

設計調査 `docs/toei-gtfs-design-2026-12-28.md` の実装順1のうち、入力検証・compiled v3の生成と読み戻しを実装・検証した。対象GitHub mainは `5301227424df0fb0d4026e696c63f5b9b89d7140`。GitHubから取得した既存ファイルをGit blob SHAで照合した隔離作業コピーで試験した。未公開差分であり、週次Lambda、API環境変数、AWSおよびGitHubのブランチには変更を加えていない。

## 契約

- `GtfsRepository("toei_bus", schema_version=3)` および `build_compiled_state_from_zip(..., schema_version=3)` は明示的な都営専用の入力契約。新しい `toei_gtfs_input.py` でv3のみを処理する。旧v2から欠落属性を補わない。既存のv2と他事業者の既定動作は維持する。`GTFS_STATE_SCHEMA_VERSION` とLambda manifestの既定値は引き続き2であり、v3を本番に渡す段階ではない。
- 標柱はlocation_type 0、親は1、出入口は2。種別と親ID、公式英訳の出典（record_id / field_value / 両方）、日付・例外、乗降条件を保持する。乗降に使われる標柱には英訳を要求する。末尾番号解析やODPTは入力の採否に使わない。
- CSVの主キー、列構造、有限座標、親と子の型、route/trip/stop/service参照、運行日、時刻と停車順、乗降条件を検証する。停車順の飛び番号、ループ、24時台以降、同名異IDを許容する。時刻逆転はソースの秒精度で判定してから従来の分丸めを行う。compiledは従来同様分精度であり、秒単位の検証は原本ZIPからの生成時に限る。
- v3の時刻索引は `(route_id, stop_id)` のタプル。略称が同じ複数路線を一意と見なして上書きしない。hydrateで索引の全要素を元のtrip・sequence・stop・departureと照合し、個数も一致させる。任意の内部IDの文字列連結に頼らない。
- 独立検証スクリプトは元のZIPを再度走査し、保存・復元したすべての日英名、座標、親、種別、路線・便、停車時刻、乗降条件、運行カレンダーと例外を照合する。入力SHAが異なる場合は生成前に停止する。

## 実データ試験

利用者から提供された2つのZIPが、障害ログの現行SHAと候補SHAに一致した。

| 項目 | current | candidate |
|---|---:|---:|
| 使用標柱 | 3,690 | 3,692 |
| 親 | 1,673 | 1,673 |
| 出入口 | 2 | 2 |
| routes | 150 | 150 |
| trips | 61,975 | 63,295 |
| 元CSVと独立照合した停車時刻 | 1,192,352 | 1,218,835 |
| compiled v3 | 合格 | 合格 |
| サイズ（B） | 8,681,849 | 8,692,515 |

currentのsource SHA-256: `bdc914a81b97230a4b1141f74653976f6e814d58165b5408fcf662129e917dd3`。compiled SHA-256: `9b119275d2bedb019d240b62586f931914be02892b37e1762ff2728cdc2e89e6`。

candidateのsource SHA-256: `8495f6e357e573cd401f35b8d2808ed5e028773ff1bf44a42154e62ccc746e06`。compiled SHA-256: `82ac343b91ea602220a874908073efe417960806f59482b031cf7c71093b59e6`。

candidateの `2598-04` 水産仲卸棟・`2589-03` 新豊洲駅前、route 191の運行日ごとの停車出現数は両方とも12/28:0、12/29:6、12/30:0。これは静的GTFSの照合であり、API応答や運行実績ではない。

新規unittest 45件、既存のmultifeed・state・service calendar・constructor・refresh 31件、合計76件＝成功。networkx・boto3を必要とするグラフ/更新Lambda統合試験はこの隔離環境では未実施。

## 性能観察

Linux Python 3.12.16。合成データは63,295便、1,218,835停車、1サービス、使用標柱3,000であり、実データの路線構造・サービス日は再現していない。生成スクリプトで入力SHAを再現した。同じ入力の前後1回ずつで、compile 47.87→37.76秒、読み戻し18.62→9.65秒、独立照合13.66→9.77秒、全体81.22→57.79秒、ピーク773,572→773,528 KiB。参照IDの再検証を、検証済み辞書の完全一致参照へ変更した。2回のcompiledハッシュは一致。実データ2件は一部並行実行したため性能比較の根拠にしない。current compile 57.51秒、hydrate 5.08秒、比較7.63秒、ピーク828,248 KiB、candidate compile 35.10秒、hydrate 14.35秒、比較23.75秒、ピーク841,580 KiB。いずれもグラフ、S3、APIを含まない。実際のLambdaの180秒・2,048 MBおよびcold起動への影響は未確定。同一条件のv2/v3反復測定とグラフ統合測定が必要。

## 再現

リポジトリmainの元SHAを確認し、未公開の差分を適用した後、以下を実行する。出力ディレクトリは既存と別の名前にし、既存ファイルを上書きしない。

```powershell
cd C:\Users\mail\work\tobus_go\api
python -m unittest discover -s tests -p test_toei_gtfs_input_v3.py
cd ..
$input = "C:\Users\mail\work\gtfs-investigation-20261228"
python api/benchmarks/verify_toei_gtfs_input_v3.py --zip "$input\current.zip" --sha256 bdc914a81b97230a4b1141f74653976f6e814d58165b5408fcf662129e917dd3 --output-dir .automation/gtfs-v3-current-2026-12-28
python api/benchmarks/verify_toei_gtfs_input_v3.py --zip "$input\candidate.zip" --sha256 8495f6e357e573cd401f35b8d2808ed5e028773ff1bf44a42154e62ccc746e06 --output-dir .automation/gtfs-v3-candidate-2026-12-28
```

合成入力の再生成は `python api/benchmarks/generate_toei_gtfs_v3_scale.py SCALE.zip`。実測時のsource SHA-256は `0b7605165dde7b6c83a3f4b3aec6c9323d2a3a3b58fba4036b1140dc40c23132`。原本JSON、テストログ、入出力ハッシュ、プロセス計測は `.automation/toei-gtfs-input-v3-2026-12-28/` に保全（配布用差分と同梱した検証ログ）。GTFS ZIPとcompiled pickle本体は配布用差分に含めない。

## 次段階

v3の索引キーはリポジトリ自身のlookupでは使用できるが、外部の東京グラフ・APIの既存参照元は未移行。次は純粋な鉄道基礎の固定とGTFS物理層・路線層の生成、各索引参照元の同時置換、バスに関わる徒歩と検索索引の再生成を行う。次に旧IDのAPI・Explore・RT互換性、同一ZIP/schema変更の更新Lambda公開契約、非本番AWS計測と復旧試験。旧v2から自動フォールバックは行わない。現時点では本番の週次拒否は解消していない。
