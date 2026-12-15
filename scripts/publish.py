"""오늘(한국 시간) 날짜 폴더의 승인된 게시물을 인스타에 올린다.
폴더 구조: queue/YYYY-MM-DD/ 안에 1.jpg 2.jpg ... caption.txt, 그리고 승인 표시 APPROVED 파일.
환경변수: IG_TOKEN, IG_USER_ID, GITHUB_REPOSITORY, (선택) BRANCH=main, POST_DATE, DRY_RUN=1
DRY_RUN=1: 실제 게시 없이 ① 토큰·계정 확인 ② 이미지 주소 접속 확인 ③ 본문 출력만 한다.
토큰 종류 자동 판별: IG로 시작 = Instagram 로그인 토큰(graph.instagram.com),
그 외(EAA… 페이스북/시스템 사용자 토큰) = graph.facebook.com.
"""
import os, json, time, glob, shutil, urllib.request, urllib.parse, urllib.error, datetime

KST = datetime.timezone(datetime.timedelta(hours=9))
TOKEN = os.environ.get("IG_TOKEN", "").strip()
UID = os.environ.get("IG_USER_ID", "").strip()
API = "https://graph.instagram.com/v21.0" if TOKEN.startswith("IG") else "https://graph.facebook.com/v21.0"


def call(method, path, **params):
    params["access_token"] = TOKEN
    url = f"{API}/{path}"
    data = urllib.parse.urlencode(params)
    req = urllib.request.Request(url + "?" + data) if method == "GET" else \
        urllib.request.Request(url, data=data.encode(), method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace").replace(TOKEN, "***")
        raise SystemExit(f"API 오류 {e.code} {path}: {body}")


def wait_ready(cid, tries=36):
    for _ in range(tries):
        st = call("GET", cid, fields="status_code").get("status_code")
        if st == "FINISHED":
            return
        if st in ("ERROR", "EXPIRED"):
            raise SystemExit(f"컨테이너 {cid} 상태 {st}")
        time.sleep(5)
    raise SystemExit(f"컨테이너 {cid} 준비 시간 초과")


def check_account():
    if not TOKEN or not UID:
        raise SystemExit("저장소 시크릿 IG_TOKEN 또는 IG_USER_ID가 비어 있음")
    print("토큰 종류:", "Instagram 로그인" if TOKEN.startswith("IG") else "페이스북/시스템 사용자", "→", API)
    me = call("GET", UID, fields="username")
    print("계정 확인 OK:", "@" + me.get("username", "?"), "(ID", UID + ")")
    try:
        lim = call("GET", f"{UID}/content_publishing_limit", fields="quota_usage,config")
        print("게시 한도 확인 OK:", json.dumps(lim.get("data", lim), ensure_ascii=False))
    except SystemExit as e:
        print("게시 한도 조회 실패(참고용):", e)


def check_urls(urls):
    bad = []
    for u in urls:
        try:
            with urllib.request.urlopen(urllib.request.Request(u, method="HEAD"), timeout=30) as r:
                if r.status != 200 or "image" not in r.headers.get("Content-Type", ""):
                    bad.append(u)
        except Exception:
            bad.append(u)
    if bad:
        raise SystemExit("이미지 주소 접속 실패: " + ", ".join(bad))
    print(f"이미지 {len(urls)}장 주소 접속 OK")


def main():
    dry = bool(os.environ.get("DRY_RUN"))
    now = datetime.datetime.now(KST)
    if os.environ.get("GITHUB_EVENT_NAME") == "schedule" and not (20 <= now.hour <= 23):
        # GitHub 예약 실행이 몇 시간씩 늦어지면 엉뚱한 시간(새벽 등)에 올라가므로, 저녁 20~24시 밖이면 건너뛴다.
        print(f"예약 실행이 게시 시간대(20~24시 KST) 밖({now:%H:%M})이라 건너뜀"); return
    day = os.environ.get("POST_DATE") or now.strftime("%Y-%m-%d")
    folder = f"queue/{day}"
    if dry:
        check_account()
    if not os.path.isdir(folder):
        print(f"{day}: 올릴 게시물 없음"); return
    if not os.path.exists(f"{folder}/APPROVED"):
        print(f"{day}: 승인 안 됨, 건너뜀"); return
    imgs = sorted(glob.glob(f"{folder}/*.jpg"), key=lambda p: int(os.path.basename(p).split(".")[0]))
    caption = open(f"{folder}/caption.txt", encoding="utf-8").read().strip()
    if not 1 <= len(imgs) <= 10:
        raise SystemExit(f"이미지 수 {len(imgs)}개: 1~10개여야 함")
    import photo_check  # 대표 규칙(2026-12-16): 글만 있는 카드가 섞인 게시물은 올리지 않는다
    bad = photo_check.text_only_cards(imgs)
    if bad:
        raise SystemExit(f"{day}: 사진 없는 글 카드 {bad}번 장이 있어 게시하지 않음(대표 규칙). 사진을 넣어 다시 만들 것.")
    repo = os.environ["GITHUB_REPOSITORY"]; branch = os.environ.get("BRANCH", "main")
    urls = [f"https://raw.githubusercontent.com/{repo}/{branch}/{urllib.parse.quote(p)}" for p in imgs]
    check_urls(urls)
    reel = f"{folder}/reel.mp4"
    reel_url = f"https://raw.githubusercontent.com/{repo}/{branch}/{urllib.parse.quote(reel)}" if os.path.exists(reel) else None
    if reel_url:
        # 2026-12-03 릴스 시험: reel.mp4가 있으면 같은 카드로 만든 세로 영상을 릴스로 올리고, 안 되면 카드 게시로 돌아간다.
        with urllib.request.urlopen(urllib.request.Request(reel_url, method="HEAD"), timeout=30) as r:
            print("릴스 영상 주소 접속:", r.status, r.headers.get("Content-Type"), r.headers.get("Content-Length"))
    if dry:
        print(json.dumps({"day": day, "images": urls, "reel": reel_url, "caption": caption}, ensure_ascii=False, indent=1))
        print("시험 실행 성공: 실제 게시는 하지 않았습니다."); return
    cid = None
    if reel_url:
        try:
            cid = call("POST", f"{UID}/media", media_type="REELS", video_url=reel_url, caption=caption, share_to_feed="true")["id"]
            wait_ready(cid, tries=60)
            print("릴스 컨테이너 준비 완료")
        except SystemExit as e:
            print("릴스 실패, 카드 게시로 전환:", e); cid = None
    if cid:
        pass
    elif len(urls) == 1:
        cid = call("POST", f"{UID}/media", image_url=urls[0], caption=caption)["id"]
        wait_ready(cid)
    else:
        kids = []
        for u in urls:
            k = call("POST", f"{UID}/media", image_url=u, is_carousel_item="true")["id"]
            wait_ready(k); kids.append(k)
        cid = call("POST", f"{UID}/media", media_type="CAROUSEL", children=",".join(kids), caption=caption)["id"]
        wait_ready(cid)
    try:
        mid = call("POST", f"{UID}/media_publish", creation_id=cid)["id"]
    except SystemExit as e:
        # 2026-12-04: 403(2207051)을 받았는데 실제로는 게시된 일이 있어, 최근 게시물에서 같은 캡션을 찾아 확인
        time.sleep(30)
        recent = call("GET", f"{UID}/media", fields="id,caption,timestamp", limit="3").get("data", [])
        hit = [m for m in recent if (m.get("caption") or "")[:40] == caption[:40]]
        if not hit:
            raise
        mid = hit[0]["id"]
        print(f"media_publish 오류였지만 실제 게시 확인됨: {e}")
    print(f"{day}: 게시 완료 media_id={mid}")
    os.makedirs("published", exist_ok=True)
    shutil.move(folder, f"published/{day}")
    open(f"published/{day}/MEDIA_ID", "w").write(mid)


if __name__ == "__main__":
    main()
