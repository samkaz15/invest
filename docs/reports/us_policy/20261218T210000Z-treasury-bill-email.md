# 米財務省短期証券金利メール処理

2026年12月19日05:56:51 JST受信の更新通知を読み、本文と日本語訳を保存した。発表時刻は不明。メールには金利の数値や対象日がない。

[メールの記録](../../data/knowledge/us/treasury-bill-rates-update-20261218-email.json)・[日本語訳](../../translations/us/treasury-bill-rates-update-20261218-email.ja.md)・[公式表](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_bill_rates&field_tdr_date_value=2026)。

公式ページの金利表は動的読み込みで行を確認できず、数値、対象日、別文書としての保存と翻訳は再試行対象。検索で該当する既存記録は返らなかったが、全レコードの重複確認は未完了。その他の未処理メールの網羅確認も未完了。

JSONと翻訳はGitHubに保存。対象JSONコミットのワークフロー一覧では確認時点でUS knowledge database syncが表示されず、PostgreSQL反映は未確認。Mac通知も未確認。Webhookの設定は変更していない。
