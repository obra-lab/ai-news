"""サイトの記事を1時間に1件、Buffer 経由で投稿する。

  python post.py --setup   最初の1回だけ手元で実行。APIキーと投稿先を GitHub の Secrets に登録する
  python post.py --pick    投稿する1件を選び、posted.json に記録して _work/post.json に書き出す
  python post.py --send    _work/post.json を投稿する
  python post.py --show    次に選ばれる記事と投稿文を表示するだけ(記録も投稿もしない)

二重投稿を避けるため、--pick の記録を push してから --send する(.github/workflows/post.yml)。
Actions のログは誰でも読めるので、キー・投稿先・Buffer の応答は表示しない。
"""
import getpass
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

from collect import ROOT, UA, load_items

API = "https://api.buffer.com"
REPO, GH_USER = "obra-lab/ai-news", "obra-dot"
POSTED, NEXT = ROOT / "posted.json", ROOT / "_work" / "post.json"
JST = timezone(timedelta(hours=9))
HOURS = range(9, 22)  # 投稿する時間帯(日本時間)。9:00〜21:59
LIMITS = {"twitter": 280, "bluesky": 300, "threads": 500, "mastodon": 500}


def when(s):
    return datetime.fromisoformat(s)


def length(text, service):
    """X は日本語を2文字、URL を23文字と数える。ほかは見た目の文字数。"""
    if service != "twitter":
        return len(text)
    body, _, url = text.rpartition("\n")
    one = lambda c: ord(c) <= 4351 or 8192 <= ord(c) <= 8205 or 8208 <= ord(c) <= 8223 or 8242 <= ord(c) <= 8247
    return sum(1 if one(c) else 2 for c in body + "\n") + 23


def compose(it, service):
    """見出し・要約・元記事のリンク。入りきらなければ要約を下から減らす。"""
    for n in range(3, -1, -1):
        points = "\n".join("・" + p for p in it["points"][:n])
        text = "\n\n".join(filter(None, [it["title"], points, it["url"]]))
        if length(text, service) <= LIMITS.get(service, 500):
            return text
    raise ValueError("見出しとリンクだけでも長すぎる")


def choose(items, posted, now):
    """今日の記事(前日の投稿終了後の分も含む)のうち未投稿の1件。直近1時間あまりに追加された記事を優先し、その中では score の高い順。"""
    midnight = now.astimezone(JST).replace(hour=0, minute=0, second=0, microsecond=0)
    start = midnight - timedelta(hours=24 - HOURS.stop)
    def ok(i):
        pub, added = when(i["published"]), when(i["added"])
        # 海外の記事は日本時間で前日付になりやすいので、今日追加された2日以内の記事も含める
        is_today = pub >= start or (added >= start and now - pub < timedelta(days=2))
        return is_today and i.get("points") and i.get("is_ai", True) and i["url"] not in posted
    def rank(i):
        return now - when(i["added"]) < timedelta(minutes=75), i.get("score", 3), i["group"] == "公式", i["published"]
    return max(filter(ok, items), key=rank, default=None)


def load_posted():
    return json.loads(POSTED.read_text("utf-8")) if POSTED.exists() else {}


def pick(now):
    if now.astimezone(JST).hour not in HOURS:
        return print("投稿する時間帯ではない")
    posted = load_posted()
    if posted and now - max(map(when, posted.values())) < timedelta(minutes=40):
        return print("前回の投稿から40分たっていないので見送り")
    it = choose(load_items().values(), posted, now)
    if not it:
        return print("投稿できる今日の記事がない")
    posted[it["url"]] = now.isoformat(timespec="seconds")
    keep = {u: t for u, t in posted.items() if now - when(t) < timedelta(days=30)}
    POSTED.write_text(json.dumps(keep, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
    NEXT.parent.mkdir(exist_ok=True)
    NEXT.write_text(json.dumps(it, ensure_ascii=False), "utf-8")
    print("選んだ記事:", it["title"])


def buffer(key, query, variables=None):
    req = urllib.request.Request(API, json.dumps({"query": query, "variables": variables or {}}).encode(),
                                 {"Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            out = json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"Buffer に断られた: HTTP {e.code}" + (" (キーが違うか無効)" if e.code == 401 else " (回数の上限)" if e.code == 429 else ""))
    if out.get("errors"):
        sys.exit("Buffer のエラー: " + str(out["errors"][0].get("extensions", {}).get("code", "不明")))
    return out["data"]


CREATE = """mutation Create($input: CreatePostInput!) { createPost(input: $input) {
  __typename ... on PostActionSuccess { post { id } } ... on MutationError { message } } }"""


def send():
    if not NEXT.exists():
        return print("投稿するものはない")
    it = json.loads(NEXT.read_text("utf-8"))
    r = buffer(os.environ["BUFFER_API_KEY"], CREATE, {"input": {
        "text": compose(it, os.environ["BUFFER_SERVICE"]), "channelId": os.environ["BUFFER_CHANNEL_ID"],
        "schedulingType": "automatic", "mode": "shareNow"}})["createPost"]
    if r["__typename"] != "PostActionSuccess":
        sys.exit(f"投稿できなかった: {r['__typename']}")
    NEXT.unlink()
    print("投稿した:", it["title"])


def setup():
    key = getpass.getpass("Buffer の APIキーを貼り付けて Enter(画面には出ません): ").strip()
    orgs = buffer(key, "{ account { organizations { id name } } }")["account"]["organizations"]
    q = "query C($o: OrganizationId!) { channels(input: {organizationId: $o}) { id name service isDisconnected } }"
    chans = [c for o in orgs for c in buffer(key, q, {"o": o["id"]})["channels"] if not c["isDisconnected"]]
    if not chans:
        sys.exit("Buffer に投稿先がつながっていない")
    for n, c in enumerate(chans, 1):
        print(f"  {n}. {c['service']}: {c['name']}")
    a = input("投稿先の番号: ").strip()
    if not a.isdigit() or not 1 <= int(a) <= len(chans):
        sys.exit("番号が違う。何も登録していない")
    c = chans[int(a) - 1]
    token = subprocess.run(["gh", "auth", "token", "--user", GH_USER], capture_output=True, text=True, check=True).stdout.strip()
    for name, value in (("BUFFER_API_KEY", key), ("BUFFER_CHANNEL_ID", c["id"]), ("BUFFER_SERVICE", c["service"])):
        subprocess.run(["gh", "secret", "set", name, "-R", REPO], input=value, text=True, check=True,
                       env={**os.environ, "GH_TOKEN": token}, stdout=subprocess.DEVNULL)
    print(f"登録した。投稿先は {c['service']}: {c['name']}(まだ何も投稿していない)")


if __name__ == "__main__":
    now = datetime.now(timezone.utc)
    if "--setup" in sys.argv:
        setup()
    elif "--pick" in sys.argv:
        pick(now)
    elif "--send" in sys.argv:
        send()
    elif "--show" in sys.argv:
        it = choose(load_items().values(), load_posted(), now)
        print(compose(it, "twitter") if it else "投稿できる今日の記事がない")
    else:
        print(__doc__)
