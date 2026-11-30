# 地図状態共有と狭幅レイアウトの修正

## 結果

[レビューの2件](osm-display-station-group-review-2026-11-30.md)を修正した。通常地図と拡大地図は同じ `RouteWalkDisplayController` と `RouteMapPreview` を使う。徒歩線・駅選択・要求世代を共有し、経路変更時は直ちに旧世代を無効にする。通知と外部ValueNotifierへの反映はフレーム終了後にまとめ、build中の別routeへのsetStateを防ぐ。旧経路・旧選択の遅延応答とdispose後の応答は採用しない。拡大表示から古いgeometryを共有状態へ書き戻さない。

操作ボタンはLayoutBuilder配下の一つのRowに収めた。駅選択に残り幅を割り当て、狭幅の外部地図ボタンはアクセシビリティ名を持つアイコンに切り替える。個別ボタンの固定left/right位置を廃止した。状態文は残り高さ内でスクロール可能にし、文字拡大や横画面で操作部を覆わない。

駅固有の分岐や交通処理の変更は追加していない。前段の[駅群アクセス実装](osm-display-station-group-access-2026-11-30.md)も今回のコミットに含める。経路検索エンジン・候補順位・運賃・時間・交通データ・ワークフローは差分対象外。通常の15m投影制限と明示的な施設選択を維持する。

## 検証

| 対象 | 結果 |
| --- | --- |
| 追加の再現2件 | 成功。active testから呼び出し、CIでも継続実行 |
| 遅延応答・dispose | 2件成功 |
| 画面条件 | 320×640、390×844、768×1024、844×390、1024×768。日本語/英語、文字倍率1/1.5の20件成功。各条件で通常/拡大を検証 |
| 操作ボタン | 非重複、地図内、44px以上の操作領域を検証 |
| Flutter全回帰 | 818件成功、既存1件skip |
| Python全回帰 | 912件成功 |
| Flutter analyze | 終了0。既存102指摘あり。今回変更した表示・再現コードの指摘なし |
| 明示的な駅群アクセス徒歩 | 30/30 available、非地上線分0 |
| 既存比較 | 4,024端点と7実徒歩の変化0。186保存ODは90 availableを維持、失敗化0。2件の線形変更は前段の地上限定処理による既知の変更 |

画面はfake map/HTTPによるwidget検証。日本語実フォントの通常/拡大画像を全5サイズ、計10枚保存し、320px・タブレット・横画面の配置を目視確認した。地図のネイティブ描画・実機操作は未検証。矩形と例外の判定を自動検証の主な根拠とする。

## 原本・入力・再現

原本は `.automation/osm-map-review-fix-2026-11-30/`。開始時の作業差分・index・status・対象ソースを先に保全した。既存の検証原本を上書きせず、PBFやnetworkを再取得・再生成していない。無関係の生成翻訳差分と東京検索調査ディレクトリはコミット対象から除く。

- `targeted-tests.log`：再現2件を含む表示関連31件。
- `layout-matrix.log`、`layout-screens/`：画面条件と実フォント画像。
- `active-python.log`、`active-flutter.log`、`analyze-full.log`：全回帰と静的解析。
- `walk-validation/`：30組と既存比較、入力SHA、地上線分監査。
- `commit-audit.json`、`staged.patch`、`source-sha256.json`：資格情報・差分・ソース確認。
- `ci/`：今回コミットのGitHub Actions結果。過去コミットのCI成功とは区別する。

固定PBFのSHA-256は `951b10f04f0405e9d8aa3148902716b2c066523c718fce1f970ea996ec59c4e4`、徒歩表示v3 networkは `d2bf34c956bc5a55c1fe715e3a3a7f9a80b4022d0e4d697d86bec0e7453109c3`、施設manifestは `d938a19fc65ace5f5a6b04c43e42f4578b7bb8c42ea9775de03a442c71328bb3`。入力の保存先と前段の比較条件は駅群アクセス報告を参照。

再現コードは `api/benchmarks/osm_display_review_2026_11_30/replan_repro_test.dart`。全回帰は `scripts/run_active_tests.py` のactive集合を使用した。WindowsではFlutterの引数伝達に合わせ、`flutter --list`で得た一覧を `flutter test --no-pub --fail-fast --reporter expanded` に配列で渡した。Pythonは `python -X utf8 scripts/run_active_tests.py python`。画面画像は `test/route_map_responsive_test.dart` に `MAP_REVIEW_FONT` と `MAP_REVIEW_SCREENS` を指定して再生成できる。

## 本番反映

mainへのコミット・pushとそのコミットのCI確認までを今回の範囲とする。`TOKYO_API_AUTO_DEPLOY=false` を維持し、AWS・公開データ・アプリ配布は変更しない。前段の配布候補は引き続き未公開・HOLD。残りの優先駅の所属確認、実機、AWSでのcold/p99等の未解決条件と、既存Lambdaへの反映・ロールバック手順は前段報告の通り。今回のUI修正だけでそれらの条件が解消したとは扱わない。
