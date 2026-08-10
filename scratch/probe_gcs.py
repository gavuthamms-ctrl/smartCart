import urllib.request
import urllib.error

screen_id = "86787d21e6a4414694d560f6eb10c01e"
buckets = [
    "pitchfork-nemo-ui",
    "app-companion-430619",
    "app-companion-430619.appspot.com",
    "stitch-nemo"
]

candidates = []
for b in buckets:
    candidates.extend([
        f"https://storage.googleapis.com/{b}/shares/{screen_id}",
        f"https://storage.googleapis.com/{b}/shares/{screen_id}/code",
        f"https://storage.googleapis.com/{b}/shares/{screen_id}/code.html",
        f"https://storage.googleapis.com/{b}/shares/{screen_id}/html",
        f"https://storage.googleapis.com/{b}/shares/{screen_id}/screenshot.png",
        f"https://storage.googleapis.com/{b}/{screen_id}",
        f"https://storage.googleapis.com/{b}/{screen_id}/code",
        f"https://storage.googleapis.com/{b}/{screen_id}/html",
    ])

for url in candidates:
    try:
        req = urllib.request.Request(url, method='GET')
        resp = urllib.request.urlopen(req)
        body = resp.read()
        print(f"URL: {url} -> {resp.status} {resp.info().get_content_type()} length {len(body)}")
        if len(body) > 0:
            print("PREVIEW:", body[:300])
    except urllib.error.HTTPError as e:
        # Ignore 403/404 prints unless we find something
        if e.code != 404:
            print(f"URL: {url} -> HTTPError {e.code} {e.reason}")
    except Exception as e:
        pass
print("Done probing GCS.")
