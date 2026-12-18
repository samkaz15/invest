# 財務省メール処理：2026年12月19日02時台 JST

財務省の実メール本文を確認。受信は2026年12月19日02:04:13 JST、原文公表時刻は不明。OFACがイラン関連一般許可II、ロシア関連一般許可131M、FAQ 1224・1225の更新、SDNリスト更新を発行した旨のメールだった。ルクオイル国際事業の売却交渉に関わるため原油に間接関連するが、実際の売却や供給量の変化は確認できない。

メール対象部分の原文と全訳を data/knowledge/us/ofac-mail-20261218-sdn-iran-ii-russia-131m.json と docs/translations/us/ofac-mail-20261218-sdn-iran-ii-russia-131m.ja.md に保存。40文字要約をプログラムで検証した。メールアドレス、配送情報、個人化URLは保存していない。公式詳細 https://ofac.treasury.gov/recent-actions/20261218 、イラン許可 https://ofac.treasury.gov/media/937431/download 、ロシア許可 https://ofac.treasury.gov/media/937436/download 、FAQ https://ofac.treasury.gov/faqs/updated/2026-12-18 は閲覧サービスで取得失敗。PDFの原文・ページ数・視覚確認・個人情報チェックは未完了で、PDF原本は保存していない。詳細条件や発効日時は未確認。次回各URLを再取得する。検索上の一致なしは重複の完全な不存在を保証しない。

GitHub保存後、対象コミットの US knowledge database sync は失敗（run 545、import_us_knowledge.py の実行段階）。PostgreSQL反映成功は確認できない。 https://github.com/samkaz15/invest/actions/runs/50346712866 。DB同期を再試行対象として朝のまとめに明記。Mac実機通知は未確認。既存Webhookは変更していない。
