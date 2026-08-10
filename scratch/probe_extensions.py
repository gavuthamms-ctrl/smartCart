import urllib.request
import urllib.error

share_id = "86787d21e6a4414694d560f6eb10c01e"
candidates = [
    f"https://app-companion-430619.appspot.com/shares/{share_id}.html",
    f"https://app-companion-430619.appspot.com/shares/{share_id}.png",
    f"https://app-companion-430619.appspot.com/shares/{share_id}.json",
    f"https://app-companion-430619.appspot.com/publish/shares/{share_id}.html",
    f"https://app-companion-430619.appspot.com/publish/shares/{share_id}.png",
    f"https://app-companion-430619.appspot.com/publish/shares/{share_id}.json",
]

for url in candidates:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        resp = urllib.request.urlopen(req)
        body = resp.read()
        print(f"URL: {url} -> {resp.status} {resp.info().get_content_type()} length {len(body)}")
        if len(body) > 0 and "html" not in resp.info().get_content_type():
            print("PREVIEW:", body[:300])
    except urllib.error.HTTPError as e:
        print(f"URL: {url} -> ERR {e.code} {e.reason}")
    except Exception as e:
        print(f"URL: {url} -> ERR {str(e)}")
