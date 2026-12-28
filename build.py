"""data/*.json から静的サイトを _site/ に作る。"""
import json
import os
import re
import shutil
from datetime import datetime, timedelta, timezone
from html import escape as h
from pathlib import Path

from collect import TAGS, icon_name

ROOT = Path(__file__).parent
OUT = ROOT / "_site"
NAME = os.getenv("SITE_NAME") or "最新AIニュース"
URL = (os.getenv("SITE_URL") or "http://localhost:8840").rstrip("/")
# Google アナリティクス(タグマネージャー経由)。手元の確認は数えないよう、公開用のビルドだけに入れる
ANALYTICS = """<script async src="https://www.googletagmanager.com/gtm.js?id=GTM-WMWNCBBJ"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
</script>
""" if URL.startswith("https://") else ""
JST = timezone(timedelta(hours=9))
DAYS_PER_PAGE = 3
X_LINK = ('<a class="x" href="https://x.com/ainews_summary" target="_blank" rel="noopener" aria-label="X(@ainews_summary)" title="X(@ainews_summary)">'
          '<svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor" aria-hidden="true"><path d="M18.901 1.153h3.68l-8.04 9.19L24 22.846h-7.406l-5.8-7.584-6.638 7.584H.474l8.6-9.83L0 1.154h7.594l5.243 6.932ZM17.61 20.644h2.039L6.486 3.24H4.298Z"/></svg></a>')
WEEK = "月火水木金土日"

CSS = """
:root{color-scheme:light;--ink:#292a2e;--sub:#5b6570;--line:#dde2e7;--link:#0b57d0}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:#fff;color:var(--ink);font:16px/1.7 "Noto Sans JP","Hiragino Sans","Yu Gothic UI",Meiryo,sans-serif;letter-spacing:-.01em}
h1,h2,h3{font-family:"Zen Kaku Gothic New","Noto Sans JP","Hiragino Sans","Yu Gothic UI",sans-serif;font-weight:700;letter-spacing:-.02em}
header,main,footer{padding-inline:max(16px,calc((100vw - 1200px)/2))}
header{text-align:center;padding-block:22px 18px;border-bottom:1px solid var(--line)}
h1{margin:0;font-weight:900;font-size:min(36px,8.2vw);line-height:1.2}
h1 a{color:inherit;text-decoration:none}
header p{margin:4px 0 0;font-size:14px;color:var(--sub)}
header p a,footer a{color:var(--link)}
.x{display:inline-flex;align-items:center;justify-content:center;width:44px;height:44px}footer .x{color:var(--ink)}footer .x:hover{color:var(--link)}
footer{display:flex;align-items:center;gap:8px}footer .x{flex:none;margin:-10px -12px -10px auto}
#tags{display:flex;flex-wrap:wrap;justify-content:center;gap:8px;margin-top:16px}
button{font:inherit;cursor:pointer;color:var(--ink);background:#fff;border:1px solid var(--line);border-radius:99px}
#tags button{font-size:14px;min-height:38px;padding:0 14px;border-color:#9aa4ae}
#tags button[aria-pressed=true]{background:var(--ink);border-color:var(--ink);color:#fff}
button:hover{border-color:var(--link)}
form{display:flex;flex-wrap:wrap;justify-content:center;gap:10px;margin-top:16px}
label{display:flex;align-items:center;gap:8px;font-size:15px;font-weight:600}
input{font:inherit;font-size:16px;font-weight:400;height:44px;padding:0 12px;border:1px solid #9aa4ae;border-radius:6px;background:#fff;color:var(--ink)}
#day{cursor:pointer}
#q{flex:0 1 360px}
#msg{color:#b3261e}#msg:empty{display:none}
:focus-visible{outline:3px solid var(--link);outline-offset:2px}
/* 数字は漢字より低く見えるので少し大きくしてそろえる */
h2{margin:28px 0 14px;font-family:inherit;font-weight:500;font-size:22px}h2 b{font-size:1.15em;font-weight:inherit}
h2 small{font-weight:400;font-size:15px;color:var(--sub);margin-left:8px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,280px),1fr));gap:16px}
article{position:relative;display:flex;flex-direction:column;height:266px;padding:14px 16px 12px;background:#fff;border:1px solid var(--line);border-radius:10px;box-shadow:0 1px 3px #14191f14}
article:hover{border-color:var(--link)}
/* カードの大きさをそろえる: 見出し2行、要約は3項目×2行ぶんの枠を必ず取り、あふれたら…にする */
h3{margin:0;height:2.8em;font-size:16px;line-height:1.4;overflow-wrap:anywhere}
h3 a,li span{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden}
li span{overflow-wrap:anywhere}
h3 a{color:var(--ink);text-decoration:none}h3 a::after{content:'';position:absolute;inset:0;border-radius:10px}article:hover h3 a{color:var(--link)}
article ul{margin:8px 0 0;padding-left:1.1em;font-size:14px;line-height:1.55}article li+li{margin-top:4px}
.meta{display:flex;align-items:center;margin:auto 0 0;padding-top:8px;border-top:1px solid var(--line);font-size:13px;color:var(--sub)}.meta b{color:var(--ink);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.meta time{margin-left:auto;padding-left:8px;white-space:nowrap}
h3+.meta{margin-top:12px}
.meta img{width:16px;height:16px;margin-right:6px;flex:none;object-fit:contain}
.pager{display:flex;flex-wrap:wrap;justify-content:center;align-items:center;gap:8px;margin-top:36px}
.pager a,.pager b{display:flex;align-items:center;justify-content:center;min-width:44px;height:44px;padding:0 10px;border:1px solid #9aa4ae;border-radius:8px;color:var(--ink);font-weight:700;text-decoration:none}
.pager a:hover{border-color:var(--link);color:var(--link)}.pager b{background:var(--ink);border-color:var(--ink);color:#fff}
footer{margin-top:40px;padding-block:20px 40px;border-top:1px solid var(--line);font-size:14px;color:var(--sub)}
[hidden]{display:none!important}
"""

JS = """
{const q=document.getElementById('q'),day=document.getElementById('day'),msg=document.getElementById('msg'),n=document.getElementById('none');
let tag='';try{tag=decodeURIComponent(location.hash.slice(1))}catch{}
const f=()=>{const w=q.value.toLowerCase().split(/\\s+/).filter(Boolean);let any=false;
for(const s of document.querySelectorAll('section')){let k=0;for(const a of s.querySelectorAll('article')){
const t=a.textContent.toLowerCase(),ok=w.every(x=>t.includes(x))&&(!tag||a.dataset.tags.split('|').includes(tag));a.hidden=!ok;k+=ok}
s.hidden=!k;s.querySelector('small').textContent=k+'件';any=any||k>0}n.hidden=any;
for(const b of document.querySelectorAll('#tags button'))b.setAttribute('aria-pressed',b.dataset.tag===tag);
n.textContent=tag?'「'+tag+'」に該当する記事はありません。':'該当する記事はありません。'};
const pick=t=>{tag=t;history.replaceState(null,'',t?'#'+encodeURIComponent(t):location.pathname+location.search);f()};
document.addEventListener('click',e=>{const b=e.target.closest('button[data-tag]');if(b)pick(b.dataset.tag===tag?'':b.dataset.tag)});
const jst=t=>new Date(+t+324e5).toISOString().slice(0,10),ago=()=>{const now=Date.now();
for(const e of document.querySelectorAll('time[datetime]')){e.dataset.abs??=e.textContent;const t=Date.parse(e.dateTime),m=Math.max(1,Math.floor((now-t)/6e4));
e.textContent=jst(t)===jst(now)?(m<60?m+'分前':Math.floor(m/60)+'時間前'):e.dataset.abs}};ago();setInterval(ago,6e4);
q.addEventListener('input',f);f();
q.form.addEventListener('submit',e=>e.preventDefault());
for(const a of document.querySelectorAll('.pager a'))a.addEventListener('click',()=>{a.hash=location.hash});
day.addEventListener('click',()=>{try{day.showPicker()}catch{}});
day.addEventListener('change',()=>{const v=day.value;msg.textContent='';if(!v)return;
if(DAYS.includes(v))location.href=ROOT+'d/'+v+'.html'+location.hash;else msg.textContent=v.replaceAll('-','/')+' の記事はありません。'})}
"""


def icon(source, root):
    f = next(iter(sorted((ROOT / "icons").glob(icon_name(source) + ".*"))), None)
    return f'<img src="{root}icons/{f.name}" alt="" width="16" height="16" loading="lazy">' if f else ""


def local(it):
    return datetime.fromisoformat(it["published"]).astimezone(JST)


def day_label(day):
    d = datetime.fromisoformat(day)
    return f"{d.year}年{d.month}月{d.day}日({WEEK[d.weekday()]})"


def big_digits(s):
    return re.sub(r"\d+", r"<b>\g<0></b>", s)


def card(it, root):
    # 日付しか出さないソースは 0:00 UTC になるので時刻を表示しない
    # 当日の記事は、開いた時刻に合わせて JS が「～時間前」に書き換える
    dated = it["published"][11:19] == "00:00:00"
    clock = f'<time>{local(it):%Y/%m/%d}</time>' if dated else f'<time datetime="{local(it).isoformat()}">{local(it):%Y/%m/%d %H:%M}</time>'
    points = "".join(f"<li><span>{h(p)}</span></li>" for p in it.get("points", []))
    return (f'<article data-tags="{h("|".join(it.get("tags", [])))}">'
            f'<h3><a href="{h(it["url"])}" rel="noopener" target="_blank" title="{h(it.get("title") or it["original_title"])}">{h(it.get("title") or it["original_title"])}</a></h3>'
            f'{"<ul>" + points + "</ul>" if points else ""}'
            f'<p class="meta">{icon(it["source"], root)}<b>{h(it["source"])}</b>{clock}</p></article>')


def split_pages(days):
    """新しい日から DAYS_PER_PAGE 日ずつに区切る(記事のない日も1日と数える)。"""
    newest, out = datetime.fromisoformat(days[0]), {}
    for d in days:
        out.setdefault((newest - datetime.fromisoformat(d)).days // DAYS_PER_PAGE, []).append(d)
    return list(out.values())


def pager(pages, now, root):
    if len(pages) < 2:
        return ""
    out, last = [], -1
    for n in range(len(pages)):
        if n not in (0, len(pages) - 1) and abs(n - now) > 1:
            continue
        if n - last > 1:
            out.append("<span>…</span>")
        last = n
        out.append(f'<b aria-current="page">{n + 1}</b>' if n == now else f'<a href="{root}{page_path(n)}">{n + 1}</a>')
    return f'<nav class="pager" aria-label="ページ">{"".join(out)}</nav>'


def page_path(n):
    return f"p/{n + 1}.html" if n else "index.html"


def page(title, days, by_day, root, picked="", nav=""):
    shown = [i for d in days for i in by_day[d]]
    every = sorted(by_day)
    used = {t for i in shown for t in i.get("tags", [])}
    chips = "".join(f'<button type="button" data-tag="{h(t)}" aria-pressed="false">{h(t)}</button>' for t in TAGS if t in used)
    chips = f'<nav id="tags" aria-label="タグで絞り込む"><button type="button" data-tag="" aria-pressed="true">すべて</button>{chips}</nav>' if chips else ""
    back = f'<p><a href="{root}index.html">最新の記事に戻る</a></p>' if picked else ""
    body = "".join(f"<section><h2>{big_digits(day_label(d))}<small>{len(by_day[d])}件</small></h2><div class='grid'>{''.join(card(i, root) for i in by_day[d])}</div></section>" for d in days)
    return f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8">{ANALYTICS}<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{h(title)}</title><meta name="description" content="厳選ソースのAIニュースを3行で要約。毎時更新。">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;500;600;700&family=Zen+Kaku+Gothic+New:wght@700;900&display=swap">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text x='50' y='.9em' font-size='90' text-anchor='middle'>📰</text></svg>">
<link rel="alternate" type="application/atom+xml" title="{h(NAME)}" href="{root}feed.xml"><style>{CSS}</style></head><body>
<header><h1><a href="{root}index.html">{h(NAME)}🤖📰</a></h1><p>厳選ソースのAIニュースを3行で要約<span style="display:inline-block">（※最終更新 {datetime.now(JST):%m/%d %H:%M}）</span></p>
{chips}<form><label for="day">日付から探す <input id="day" type="date" min="{every[0]}" max="{every[-1]}" value="{picked}"></label>
<input id="q" type="search" placeholder="キーワードで絞り込む" aria-label="キーワード"></form>
<p id="msg" role="status"></p>{back}</header>
<main>{body}<p id="none" hidden>該当する記事はありません。</p>{nav}</main>
<footer><span>※要約はAIで生成しています。誤りがあり得るため、正確な内容はリンク先の記事で確認してください。 <a href="{root}feed.xml">Atomフィード</a></span>{X_LINK}</footer><script>const ROOT={json.dumps(root)},DAYS={json.dumps(every)};{JS}</script></body></html>"""


def feed(items):
    entries = "".join(
        f'<entry><title>{h(i["title"])}</title><link href="{h(i["url"])}"/><id>{h(i["url"])}</id><updated>{i["published"]}</updated>'
        f'<author><name>{h(i["source"])}</name></author><summary>{h(chr(10).join("・" + p for p in i["points"]))}</summary></entry>'
        for i in items)
    return (f'<?xml version="1.0" encoding="utf-8"?><feed xmlns="http://www.w3.org/2005/Atom"><title>{h(NAME)}</title><link href="{h(URL)}/"/>'
            f'<link rel="self" href="{h(URL)}/feed.xml"/><id>{h(URL)}/</id><updated>{datetime.now(timezone.utc).isoformat()}</updated>{entries}</feed>')


def main():
    items = [i for f in Path(os.getenv("DATA_DIR") or ROOT / "data").glob("*.json") for i in json.loads(f.read_text("utf-8")) if i.get("is_ai", True)]
    items.sort(key=lambda i: i["published"], reverse=True)
    by_day = {}
    for i in items:
        by_day.setdefault(f"{local(i):%Y-%m-%d}", []).append(i)
    days = sorted(by_day, reverse=True)
    for sub in ("d", "p"):
        (OUT / sub).mkdir(parents=True, exist_ok=True)
    if (ROOT / "icons").exists():
        shutil.copytree(ROOT / "icons", OUT / "icons", dirs_exist_ok=True)
    write = lambda p, s: (OUT / p).write_text(s, "utf-8")
    pages = split_pages(days)
    for n, ds in enumerate(pages):
        root = "../" if n else ""
        write(page_path(n), page(f"{NAME} - {n + 1}ページ目" if n else NAME, ds, by_day, root, nav=pager(pages, n, root)))
    for d in days:
        write(f"d/{d}.html", page(f"{day_label(d)}のAIニュース - {NAME}", [d], by_day, "../", d))
    write("feed.xml", feed([i for i in items if i.get("points")][:50]))
    print(f"{len(items)}件 / {len(days)}日分 -> {OUT}")


if __name__ == "__main__":
    main()
