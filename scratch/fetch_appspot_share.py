import urllib.request

url = "https://app-companion-430619.appspot.com/shares/86787d21e6a4414694d560f6eb10c01e"
try:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    resp = urllib.request.urlopen(req)
    content = resp.read()
    print("STATUS:", resp.status)
    print("CONTENT TYPE:", resp.info().get_content_type())
    print("LENGTH:", len(content))
    print("PREVIEW:")
    print(content[:1000].decode('utf-8', errors='ignore'))
except Exception as e:
    print("ERROR:", e)
