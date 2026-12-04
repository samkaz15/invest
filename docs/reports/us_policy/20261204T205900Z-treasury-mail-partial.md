# 米財務省メール確認記録（部分取得）

確認時刻：2026-12-05 05:59 JST。12月5日05:56 JSTに受信した日次金利更新通知5件の本文を確認し、原文、日本語訳、40文字要約をそれぞれGitHub mainに保存した。元の発表時刻はメール内に明示されていない。メール本文の全文訳とリンク先資料の翻訳は別々に扱う。

対象は長期国債金利、実質長期国債金利、実質利回り曲線、短期国債金利、名目利回り曲線。財務省の各ページは開けたが数値表を取得できず、更新対象の数値、公表時刻、表本文と翻訳は未取得。数値や市場への方向性を推定しない。リンク先を再試行する。既存ファイル名を照合したが既存全文書の内容ハッシュ照合は未完。

[長期金利のメール記録](https://github.com/samkaz15/invest/blob/main/data/knowledge/us/treasury-mail-20261204-long-term-rates.json)、[実質長期金利](https://github.com/samkaz15/invest/blob/main/data/knowledge/us/treasury-mail-20261204-real-long-term.json)、[実質利回り曲線](https://github.com/samkaz15/invest/blob/main/data/knowledge/us/treasury-mail-20261204-real-yield-curve.json)、[短期国債金利](https://github.com/samkaz15/invest/blob/main/data/knowledge/us/treasury-mail-20261204-bill-rates.json)、[名目利回り曲線](https://github.com/samkaz15/invest/blob/main/data/knowledge/us/treasury-mail-20261204-yield-curve.json)。

GitHub保存は確認済み。長期金利メールのコミットに対応する[US knowledge database sync](https://github.com/samkaz15/invest/actions/runs/47423964742)は失敗、PostgreSQL反映を確認できない。同じコミットの[日本語成果物ワークフロー](https://github.com/samkaz15/invest/actions/runs/47423964711)も失敗したが、日本語Markdown自体はJSONと同時にGitHubへ保存した。残る4件の同期結果は本記録作成時に未確認。Mac実機通知は未確認。失敗の解消とDB反映、表の取得は再試行対象。
