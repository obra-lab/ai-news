# 最新AIニュース

厳選ソースのAIニュースを、日本語3行に要約して載せるサイトです。毎時更新。

**https://obra-lab.github.io/ai-news/** ([Atomフィード](https://obra-lab.github.io/ai-news/feed.xml))

## 動き方

1. 毎時00分すぎ、Claude Code のクラウド定期実行が [SUMMARIZE.md](SUMMARIZE.md) の手順で各ソースの新着を集める
2. 続けて記事を読み、要約とタグを付けて push する
3. push されると、GitHub Actions がサイトを作り直して GitHub Pages に公開する

SNSへの投稿は [post.py](post.py) が別に行います。9〜22時(日本時間)に毎時1件、新しい記事(なければその日の未投稿の記事)を Buffer 経由で投稿し、投稿したURLを `posted.json` に記録します。

要約はAIで生成しています。誤りがあり得るため、正確な内容はリンク先の記事で確認してください。記事の本文はこのリポジトリに保存しません(要約前の記事だけ、配信元フィードの抜粋を300字まで保存します)。

## ファイル

| ファイル | 役割 |
|---|---|
| `sources.json` | ソース一覧 |
| `collect.py` | 新着の収集と、要約の取り込み |
| `SUMMARIZE.md` | 要約とタグ付けの手順と基準 |
| `build.py` | `data/` から静的サイトを `_site/` に作る |
| `data/` | 記事の見出し・リンク・要約・タグ(月ごと) |
| `post.py` | SNSへの投稿(Buffer) |
| `icons/` | 各ソースのアイコン |
| `.github/workflows/hourly.yml` | 公開の自動実行 |

## ソースを足す

`sources.json` に1行足します。

- `filter`: `true` にすると、AI関連の語を含む記事だけを拾う
- `type`: RSSのないサイトは `"html"`(一覧ページから日付と見出しを読む)
- `type`: `"papers"` は Hugging Face Daily Papers 用。`days` 日前までさかのぼり、`min_votes` 票以上の論文を拾う
- `anchor`: 1ページに全版が並ぶ更新履歴用。`skip`: 本文がこの正規表現に合う記事を載せない
- `site`: アイコンを取るページ。省略するとRSSと同じドメイン

`python collect.py --check` で、全ソースが読めるかを確認できます。

## 手元で動かす

```
pip install -r requirements.txt
python collect.py
python build.py
```

`_site/index.html` を開くと確認できます。
