# 公開対象と原本の扱い

このディレクトリだけを明示的にGitへ追加する。親ディレクトリの原本・ログはローカルに保全する。

- 公開対象: SHA-256照合結果、原本のハッシュ一覧、公開グラフとの差分・集計、固定manifestとの照合、既存入力の不変確認、公開Web証拠のURL・日時・ハッシュ。
- 非公開のまま保全: ODPT/GTFSのJSON・ZIP、グラフpickle、OSM XML、公式HTML・JavaScript・地図JSON、図、ログ、worktree一覧、再開用patch。容量と重複を抑え、第三者の著作物・公開HTML内のAPIキーを再配布しないため。
- 提供ZIPとSHA256SUMSはローカル原本で検証した。入力4ファイルの期待値・実測値は `input-verification.json`、他の原本のサイズ・SHAは `evidence-sha256.json` を参照。
- 個人の作業ディレクトリを示す絶対パスをリポジトリ相対表記に変換した。内容の変換前後のSHAは `publication-manifest.json` に記録。公開対象はJSONとこの説明のみで、バイナリ・認証付き入力・資格情報を含めない。
- ODPT入力は東京都交通局・公共交通オープンデータ協議会のCC BY 4.0。OSM原本は © OpenStreetMap contributors、ODbL。公式案内の全文は複製せず、報告書に出典URLと調査判断を記す。ライセンスの異なる原本を一括で公開しない。

再現スクリプトは `api/benchmarks/toei_bus_review_2026_11_29/`、乗り場別判断表と未解決項目は `docs/toei-bus-data-and-platform-review-2026-11-29.md`。完全な再計算には、SHAで特定した提供入力・公開済みグラフと、ローカルに保全したinventoryが必要。Git上の小さい検証結果だけで原本を復元することはできない。

公開用JSONはリポジトリルートで次を実行して作る。

```powershell
python -X utf8 api/benchmarks/toei_bus_review_2026_11_29/publish_evidence.py
```
