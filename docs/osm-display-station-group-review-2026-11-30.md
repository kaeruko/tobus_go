# 駅群アクセス実装のレビュー

対象は `osm-display-station-group-access-2026-11-30.md` と対応する未コミット実装。製品コードは修正していない。報告書・表示API3モジュール・Flutter表示サービス/地図のSHAは前回のsealed snapshotと一致し、manifest/v3 network/抽出物のSHAも報告値と一致した。

## 修正が必要な指摘

### P2：拡大中の経路変更でbuild中のsetStateが発生する

`lib/widgets/route_map_preview.dart:322` でgeometry変更時に共有ValueNotifierの値を同期で空にする。この通知が拡大地図の `_facilitySelectionChanged`（同:70）を呼び、親のbuild中に別routeのStateへsetStateする。

駅群の選択がある状態で拡大地図を開き、元画面のValueListenableBuilderから新しいgeometryを渡すと、`setState() or markNeedsBuild() called during build` を再現した。例外対象は `RouteMapPreview-[<'expanded-route-map'>]`。通常の選択・解除・拡大共有だけの既存テストでは、この経路変更時の組合せを確認できていなかった。

共有状態の変更通知を安全なフレーム段階に延期するなど、build中に別routeへ同期setStateしない実装が必要。選択を破棄して旧非同期結果を遮断する条件は維持すること。

### P2：狭い画面で駅選択が外部地図ボタンに覆われる

`lib/widgets/route_map_preview.dart:686` で駅選択を固定leftに置き、同:705の外部地図ボタンは同じtopでrightに置いている。両者の横幅を調整する親layoutがない。

320px幅、日本語、実フォントYuGothM、既定のshowOpenButton=trueで検証した。駅選択の矩形はx=76.0〜173.1、外部地図はx=99.8〜296.0、yは双方228.0〜272.0。約73pxが重なり、駅選択ボタンの中央も後から描画される外部地図ボタンの範囲に入る。

幅や文字サイズに応じて行を分ける・配置を切り替える等の対応が必要。前回保存された390px幅の選択画面はshowOpenButton=falseのfixtureで、この組合せを検出できない。

## 検証と原本

レビュー用再現コードは `api/benchmarks/osm_display_review_2026_11_30/replan_repro_test.dart`。製品コードと有効テスト集合は変更せず、レビュー用の追加2件は両方失敗した。

```powershell
flutter test --no-pub api/benchmarks/osm_display_review_2026_11_30/replan_repro_test.dart --dart-define=REVIEW_FONT=C:/Windows/Fonts/YuGothM.ttc --reporter expanded
```

再現はfake map/HTTPを使用。実際の外部サービスへの書き込みや本番更新はしていない。

原本は `.automation/osm-station-review-2026-11-30/`。

- `input-checks.json`：レビュー対象ソースと前回sealed snapshotの一致、成果物SHA。
- `replan-repro.log`：共有選択・拡大・経路変更による例外。
- `review-repros.log`：実フォントでの矩形計測と2件の失敗結果。

前回の912/794件成功の記録や本番保留の記述とは矛盾しない。今回追加した境界条件が、その既存テスト集合では覆われていない。上記2件を修正し、再現テストを回帰検証へ組み込むまで本番反映保留を維持するのが妥当。

## レビュー指摘の修正

2件の不具合を修正し、再現テストをactive集合へ追加した。[修正・全回帰の報告](osm-map-shared-display-fix-2026-11-30.md)を参照。本書の旧計測と指摘は当時の記録として維持する。本番反映は引き続き保留。
