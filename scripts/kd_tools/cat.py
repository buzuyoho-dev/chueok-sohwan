import json,sys,time,urllib.request,urllib.parse
UA={"User-Agent":"KoreaDecodedBot/1.0 (https://koreadecoded-blog.blogspot.com/; image licensing check)"}
for c in sys.argv[1:]:
    url="https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode({"action":"query","format":"json","generator":"categorymembers","gcmtitle":"Category:"+c,"gcmtype":"file","gcmlimit":40,"prop":"imageinfo","iiprop":"url|extmetadata|size","iiurlwidth":1280})
    for a in range(8):
        try:
            d=json.load(urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=60)); break
        except Exception as e:
            print("ERR",c,e,flush=True); time.sleep(90)
    else: continue
    print("=== ",c,flush=True)
    for p in d.get("query",{}).get("pages",{}).values():
        ii=p["imageinfo"][0]; m=ii.get("extmetadata",{})
        import re
        g=lambda k:re.sub("<[^>]+>","",m.get(k,{}).get("value","") or "")[:70].replace("\n"," ")
        print(p["title"],"|",ii["width"],"x",ii["height"],"|",g("LicenseShortName"),"|",g("Artist"),"|",g("ImageDescription"),flush=True)
    time.sleep(60)
