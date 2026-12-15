import json,sys,time,urllib.request,urllib.parse
qs=sys.argv[1:]
UA={"User-Agent":"KoreaDecodedBot/1.0 (https://koreadecoded-blog.blogspot.com/; image licensing check)"}
for q in qs:
    url="https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode({"action":"query","format":"json","generator":"search","gsrnamespace":6,"gsrsearch":q,"gsrlimit":12,"prop":"imageinfo","iiprop":"url|extmetadata|size","iiurlwidth":1280})
    for a in range(6):
        try:
            d=json.load(urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=60)); break
        except Exception as e:
            print("ERR",q,e,flush=True); time.sleep(60)
    else: continue
    print("=== ",q,flush=True)
    for p in d.get("query",{}).get("pages",{}).values():
        ii=p["imageinfo"][0]; m=ii.get("extmetadata",{})
        g=lambda k:(m.get(k,{}).get("value","") or "")[:80].replace("\n"," ")
        print(p["title"],"|",ii["width"],"x",ii["height"],"|",g("LicenseShortName"),"|",g("Artist"),"|",g("ImageDescription")[:80],"|",ii.get("thumburl",""),flush=True)
    time.sleep(60)
