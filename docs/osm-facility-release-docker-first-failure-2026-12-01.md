# Docker候補初回検証の停止記録

2026-12-01 JST。利用者提供 candidate.json / http-expectations.json /
candidate.container.log を全件比較。66 HTTP応答は全て200。
64件は全JSON一致。2件（0-based index 7, 15、osm-relation-9437782、
往復）は endpoint_offsets_m の施設側のみが異なる。
Windows期待 170.1486111809285 m、Linux実測 170.14861118092853 m。
差は約2.842170943040401e-14 m（binary64の1 ULP）。
全66件の座標列、status、入口ID、その他の項目は完全一致。
距離関数 haversine_m の math 三角関数等の環境差と整合するが、
個々の演算差の直接再現までは未実施。
全件一致ゲートは失敗のまま維持し、比較条件は未変更。
候補起動5739.2382ms、初回geometry770.7221ms、交通検索3件200。
catalog・並列・検索前後照合・最終メモリ集計は未到達。
本番公開・AWS変更なし。

CI 46445740877 はFlutter関連3 job失敗。Dartの正規表現変更時に
JavaScript文字列置換の特殊展開で後続ソースが重複していた。
5b4e340の正常版に意図した2変更（新partition ID正規表現・100文字上限）
のみをリテラル置換で適用し、現行ファイルの正常prefixと完全一致を確認、
重複suffixだけを除去した。新CIとFlutter実行は未確認。

## 2026-12-01 再検証

利用者の明示承認によりendpoint_offsets_mの隣接floatだけを許容し、固定66件・並列・最終メモリ・旧image比較を完了。[仕様と結果](osm-http-endpoint-offset-ulp-validation-2026-12-01.md)を参照。本文の停止記録は当時の原本として維持する。本番は未反映。
