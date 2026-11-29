# 表示専用OSM徒歩ジオメトリ：実装中断記録

更新: 読込権限による原因を特定し、専用仮想環境でビルドを再開した。現在はローカル実装・検証を完了している。最終結果は [実装・検証報告](osm-display-only-walking-geometry-implementation-2026-11-29.md) を参照。以下は最初の中断時点の履歴として残す。

main `4473c259d3e97262881878feb166f3633dc485ba` で開始。2026-11-29。

表示専用の独立API・ネットワーク成果物ビルダー・有向端点キャッシュ・Flutterの非同期取得と地図上の未取得表示を作業ツリーへ追加した。探索処理へ組み込まず、交通グラフを読み書きしない構成としている。**未完成・未検証であり、利用可能な実装として扱わない。**

最初の成果物ビルドで次の例外となり、fail-fastに従い停止した。

```text
api/build_display_walk_network.py -> tokyo_osm_build.compile_network
AttributeError: module 'osmium' has no attribute 'FileProcessor'
```

`osmium==4.3.2` は `.automation/osm-display-implementation-2026-11-29/python/` に導入した。既存コンパイラは `osmium.FileProcessor` を使用するが、今回の読み込み環境では利用できなかった。原因調査・修正はまだ行っていない。OSM原本は前回取得の新橋XMLであり、SHAで照合している。

停止時点の変更:

- `api/display_walk_geometry.py`: 独立ネットワークの読込、512件の有向端点キャッシュ、既存snap/routesの再利用。投影接続の直線は描画線から除外する方針。
- `api/build_display_walk_network.py`: 既存OSMコンパイラで独立JSON成果物を作るCLI。
- `api/app/display_walk_routes.py`、`api/app/app_factory.py`: 検索処理と別の `/display/walk-geometry` API登録。新規の表示専用設定がなければ503。
- `lib/services/display_walk_geometry_service.dart`: 非同期取得、同時要求の共有、成功5分・失敗15秒、最大256件のキャッシュ。
- `lib/widgets/route_map_preview.dart`: 描画用コピーへの合成、取得中・失敗時に未確認徒歩線を描かない処理。
- `lib/l10n/*.arb`: 新しい表示文言。**ローカライズコードの生成は未実施**であり、そのままではFlutterのビルド完了状態ではない。

未完了:

1. osmiumの読み込み環境と既存コンパイラのAPI互換性を確認し、表示用成果物を生成する。
2. ローカライズ生成、実装レビュー、API/Flutterのテストを追加・実行する。
3. 新橋4端点例をAPIとFlutterの結合状態で描画確認する。
4. 探索結果の不変性、失敗時の描画、非同期応答の取り違え、キャッシュ、地上端点の扱いを検証する。

既存のステージ済み18ファイルへは追加・変更を行っていない。今回の変更はすべて未ステージ。本番データ・探索コード・固定値・AWS・自動デプロイ設定は変更せず、コミット・pushも行っていない。

保全先は `.automation/osm-display-implementation-2026-11-29/`。開始時の差分・ステージ状態・保護対象SHAを保存した。終了時の作業差分、新規ファイル、ハッシュ照合は `resume.patch`、`untracked-source/`、`preservation-check.json` に保全する。
