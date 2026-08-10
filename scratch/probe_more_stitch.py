import urllib.request
import urllib.error

class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, hdrs, newurl):
        return None

opener = urllib.request.build_opener(NoRedirectHandler)

share_id = "86787d21e6a4414694d560f6eb10c01e"
candidates = [
    f"https://stitch.withgoogle.com/shares/{share_id}/download",
    f"https://stitch.withgoogle.com/shares/{share_id}/zip",
    f"https://stitch.withgoogle.com/shares/{share_id}/export",
    f"https://stitch.withgoogle.com/shares/{share_id}/figma",
    f"https://stitch.withgoogle.com/shares/{share_id}/raw",
]

for url in candidates:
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
