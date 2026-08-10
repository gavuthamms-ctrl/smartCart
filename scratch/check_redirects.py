import urllib.request
import urllib.error

class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, hdrs, newurl):
        # Prevent redirecting, just return the response
        return None

opener = urllib.request.build_opener(NoRedirectHandler)

paths = [
    "/code",
    "/image",
    "/download/code",
    "/download/image"
]

for path in paths:
    url = "https://stitch.withgoogle.com/shares/86787d21e6a4414694d560f6eb10c01e" + path
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        resp = opener.open(req)
        print(f"URL: {url} -> {resp.status}")
        if 'Location' in resp.headers:
            print("  Redirects to:", resp.headers['Location'])
    except urllib.error.HTTPError as e:
        print(f"URL: {url} -> HTTPError {e.code}")
        if 'Location' in e.headers:
            print("  Redirects to:", e.headers['Location'])
    except Exception as e:
        print(f"URL: {url} -> ERR {str(e)}")
