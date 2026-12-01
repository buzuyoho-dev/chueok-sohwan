#!/usr/bin/env python3
"""Korea Decoded 자동 게시: 오늘(KST) 날짜 폴더의 글을 품질 검사 후 Blogger에 올린다.

폴더 구조: korea-decoded/queue/YYYY-MM-DD/post.json
  {"term": "jeonse", "title": "...", "labels": [...], "html": "..."}
품질 검사를 통과하지 못하면 게시하지 않고 실패로 끝난다(Actions 실패 알림).
"""
import datetime, html, json, os, re, shutil, sys, urllib.parse, urllib.request

ROOT = os.path.join(os.path.dirname(__file__), "..", "korea-decoded")
QUEUE, DONE = os.path.join(ROOT, "queue"), os.path.join(ROOT, "published")
TERMS = os.path.join(ROOT, "terms.json")
BLOG_ID = os.environ.get("KD_BLOG_ID", "6591486499474318581")
REQUIRED = ["In one line", "Where the word comes from", "In the news", "Don't confuse it with", "Sources"]
MIN_CHARS = 1500


def check(post, used):
    errs = []
    body = post["html"]
    heads = [html.unescape(h).strip() for h in re.findall(r"<h2[^>]*>(.*?)</h2>", body, re.S)]
    for r in REQUIRED:
        if r not in heads:
            errs.append(f"missing section: {r}")
    src = body.split(">Sources</h2>", 1)[-1] if ">Sources</h2>" in body else ""
    links = set(re.findall(r'href="(https?://[^"]+)"', src))
    domains = {urllib.parse.urlparse(u).netloc.replace("www.", "") for u in links}
    if len(domains) < 2:
        errs.append(f"need sources from 2+ sites, got {len(domains)}")
    text = re.sub(r"<[^>]+>", " ", body)
    if len(re.sub(r"\s+", " ", text)) < MIN_CHARS:
        errs.append("too short")
    figs = re.findall(r"<figure[^>]*>(.*?)</figure>", body, re.S)
    if not 1 <= len(figs) <= 2:
        errs.append(f"need 1-2 images, got {len(figs)}")
    for f in figs:
        if not re.search(r'<img [^>]*src="https://upload\.wikimedia\.org/', f) or ' alt="' not in f:
            errs.append("image must be a Wikimedia Commons file with alt text")
        if not re.search(r"<figcaption>.*Wikimedia Commons.*</figcaption>", f, re.S):
            errs.append("image needs a credit caption (author, license, Wikimedia Commons)")
    if len(re.findall(r"<img ", body)) != len(figs):
        errs.append("every image must sit in a <figure> with credit")
    if post["term"].lower() in used:
        errs.append(f"duplicate term: {post['term']}")
    return errs


def token():
    data = urllib.parse.urlencode({
        "client_id": os.environ["GOOGLE_CLIENT_ID"],
        "client_secret": os.environ["GOOGLE_CLIENT_SECRET"],
        "refresh_token": os.environ["GOOGLE_REFRESH_TOKEN"],
        "grant_type": "refresh_token"}).encode()
    with urllib.request.urlopen("https://oauth2.googleapis.com/token", data) as r:
        return json.load(r)["access_token"]


def api(method, path, tok, body=None):
    req = urllib.request.Request(
        f"https://www.googleapis.com/blogger/v3/blogs/{BLOG_ID}{path}", method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def ensure_pages(tok):
    """korea-decoded/pages/*.json 중 블로그에 없는 페이지를 만든다."""
    existing = {p["title"] for p in api("GET", "/pages", tok).get("items", [])}
    for f in sorted(os.listdir(os.path.join(ROOT, "pages"))):
        p = json.load(open(os.path.join(ROOT, "pages", f), encoding="utf-8"))
        if p["title"] not in existing:
            r = api("POST", "/pages", tok, {"title": p["title"], "content": p["html"]})
            print("page created:", r.get("url"))


def stats(tok):
    """블로그 전체 조회수(Blogger 통계)를 korea-decoded/stats.json에 기록한다. 읽기 전용."""
    try:
        r = api("GET", "/pageviews?range=7DAYS&range=30DAYS&range=all", tok)
    except Exception as e:
        print("stats failed:", e); return
    counts = {c["timeRange"]: int(c.get("count", 0)) for c in r.get("counts", [])}
    print("pageviews:", counts)
    path = os.path.join(ROOT, "stats.json")
    log = json.load(open(path)) if os.path.exists(path) else {}
    log[datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")] = counts
    json.dump(log, open(path, "w"), indent=1, sort_keys=True)


def pub_day(now_kst):
    """게시 '하루' 기준: KST 06:00에 하루가 바뀐다(새벽 실행도 전날 저녁 몫으로 친다)."""
    return (now_kst - datetime.timedelta(hours=6)).strftime("%Y-%m-%d")


def main():
    dry = "--dry-run" in sys.argv
    now = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=9)
    today = pub_day(now)
    if "stats" in sys.argv[1:]:
        stats(token()); return
    manual = next((a for a in sys.argv[1:] if re.match(r"\d{4}-\d{2}-\d{2}$", a)), None)
    used = set(json.load(open(TERMS))) if os.path.exists(TERMS) else set()
    queued = sorted(d for d in os.listdir(QUEUE) if os.path.exists(os.path.join(QUEUE, d, "post.json")))
    # 수동 지정이 없으면: 오늘(게시 하루) 이전 날짜 중 가장 오래된 글 1편 (예약이 밀려 놓친 날도 따라잡음)
    day = manual or next((d for d in queued if d <= today), None)
    bad = False
    for d in queued:
        errs = check(json.load(open(os.path.join(QUEUE, d, "post.json"), encoding="utf-8")), used)
        print(d, "OK" if not errs else errs)
        bad |= bool(errs) and d == day
    if dry:
        print("would publish:", day); return
    tok = token()
    ensure_pages(tok)
    stats(tok)
    if not manual:
        # GitHub 예약 실행은 반나절 넘게 밀리기도 한다: 하루 여러 번 시도하고, 평일 게시 하루당 1편만
        if datetime.date.fromisoformat(today).weekday() >= 5:
            print("weekend, skip"); return
        for d in os.listdir(DONE):
            pj = os.path.join(DONE, d, "post.json")
            if os.path.exists(pj) and json.load(open(pj, encoding="utf-8")).get("pub_day") == today:
                print("already published for", today); return
    if not day:
        print("no post for", today); return
    if bad:
        sys.exit("quality check failed; not publishing")
    pj = os.path.join(QUEUE, day, "post.json")
    post = json.load(open(pj, encoding="utf-8"))
    r = api("POST", "/posts/", tok, {"title": post["title"], "content": post["html"], "labels": post.get("labels", [])})
    print("published:", r.get("url"))
    used.add(post["term"].lower())
    json.dump(sorted(used), open(TERMS, "w"), indent=1)
    pub = manual or today  # 수동 게시는 지정한 날짜 몫으로 기록
    post["url"], post["pub_day"] = r.get("url"), pub
    json.dump(post, open(pj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    dest, n = os.path.join(DONE, pub), 2
    while os.path.exists(dest):
        dest, n = os.path.join(DONE, f"{pub}-{n}"), n + 1
    shutil.move(os.path.join(QUEUE, day), dest)


if __name__ == "__main__":
    main()
