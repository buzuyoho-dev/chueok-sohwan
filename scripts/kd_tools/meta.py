import json,sys,time,urllib.request,urllib.parse,re
UA={"User-Agent":"KoreaDecodedBot/1.0 (https://koreadecoded-blog.blogspot.com/; image licensing check)"}
t="|".join(sys.argv[1:])
url="https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode({"action":"query","format":"json","titles":t,"prop":"imageinfo","iiprop":"extmetadata|size"})
for a in range(8):
    try: d=json.load(urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=60)); break
    except Exception as e: print("ERR",e,flush=True); time.sleep(90)
for p in d["query"]["pages"].values():
    m=p["imageinfo"][0]["extmetadata"]
    g=lambda k:re.sub("<[^>]+>","",m.get(k,{}).get("value",""))[:400]
    print(p["title"],"\n LIC:",g("LicenseShortName"),g("LicenseUrl"),"\n ART:",g("Artist"),"\n CRED:",g("Credit")[:200],"\n DESC:",g("ImageDescription"),"\n DATE:",g("DateTimeOriginal"),"\n")
