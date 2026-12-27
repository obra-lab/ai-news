# 最新AIニュースまとめ

厳選ソースのAIニュースを、日本語3行に要約して載せるサイトです。毎時更新。

**https://obra-lab.github.io/ai-news/** ([Atomフィード](https://obra-lab.github.io/ai-news/feed.xml))

## 動き方

1. 毎時、GitHub Actions が各ソースの新着の見出しとリンクを集める
2. 続けて Claude Code を呼び、記事ごとに3行の要約とタグを付ける(Claude には道具を渡さず、文章を返すだけにしている)
3. 結果を `data/` に保存し、サイトを作り直して GitHub Pages に公開する

要約には、Actions の Secret `CLAUDE_CODE_OAUTH_TOKEN`(`claude setup-token` で発行)が必要です。なければ見出しとリンクだけを載せ、設定された回から要約します。

要約はAIで生成しています。誤りがあり得るため、正確な内容はリンク先の記事で確認してください。記事の本文はこのリポジトリに保存しません(要約前の記事だけ、配信元フィードの抜粋を300字まで保存します)。

## ファイル

| ファイル | 役割 |
|---|---|
| `sources.json` | ソース一覧 |
| `collect.py` | 新着の収集と要約 |
| `build.py` | `data/` から静的サイトを `_site/` に作る |
| `data/` | 記事の見出し・リンク・要約・タグ(月ごと) |
| `icons/` | 各ソースのアイコン |
| `.github/workflows/hourly.yml` | 収集と公開の自動実行 |

## ソースを足す

`sources.json` に1行足します。

- `filter`: `true` にすると、AI関連の語を含む記事だけを拾う
- `type`: RSSのないサイトは `"html"`(一覧ページから日付と見出しを読む)
- `type`: `"papers"` は Hugging Face Daily Papers 用。`days` 日前までさかのぼり、`min_votes` 票以上の論文を拾う
- `site`: アイコンを取るページ。省略するとRSSと同じドメイン

`python collect.py --check` で、全ソースが読めるかを確認できます。

## 手元で動かす

```
pip install -r requirements.txt
python collect.py
python build.py
```

`_site/index.html` を開くと確認できます。
