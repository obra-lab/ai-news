# 最新AIニュースまとめ

主要ソースのAIニュースを毎時集め、日本語3行に要約して載せる静的サイト。GitHub Actions + GitHub Pages で動く。

- `sources.json` ソース一覧。1行足せば増える。`"filter": true` はAI関連の語を含む記事だけ拾う。`"type": "html"` はRSSのないサイト用。`"site"` はアイコンを取るページ(省略時はRSSと同じドメイン)
- `collect.py` 収集と要約。`--check` で全ソースの読み取り確認
- `build.py` `data/` から `_site/` を作る
- `.github/workflows/hourly.yml` 毎時50分に収集、push されたら公開

## 動き方

1. GitHub Actions が毎時50分に見出しとリンクを集め、サイトを更新する
2. Claude Code のクラウド定期実行が毎時00分に `SUMMARIZE.md` の手順で要約を書き、push する。push されるとサイトも更新される

Secrets に `ANTHROPIC_API_KEY` を登録すると、2の代わりに Actions がAPIで要約する(モデルは Variables の `MODEL`、既定は `claude-opus-5-6`)。

## 手元で試す

    python -m venv .venv
    .venv/Scripts/python -m pip install -r requirements.txt
    SUMMARIZER=ollama .venv/Scripts/python collect.py
    .venv/Scripts/python build.py    # _site/index.html を開く
