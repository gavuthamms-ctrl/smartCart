import urllib.request
import urllib.error

headers_list = [
    {"Accept": "application/json"},
    {"Accept": "*/*"},
]

paths = [
    "",
    "/code",
    "/image",
    "/download/code",
    "/download/image",
    "/api",
    "/api/code",
    "/api/image",
]

for headers in headers_list:
    for path in paths:
        url = "https://app-companion-430619.appspot.com/shares/86787d21e6a4414694d560f6eb10c01e" + path
        try:
            req = urllib.request.Request(url, headers=headers, method='GET')
            resp = urllib.request.urlopen(req)
            body = resp.read()
            print(f"H:{headers} Path:{path} -> {resp.status} {resp.info().get_content_type()} length {len(body)}")
            if len(body) > 0 and "html" not in resp.info().get_content_type():
                print("FOUND DATA!:", body[:200])
        except urllib.error.HTTPError as e:
            print(f"ERR H:{headers} Path:{path} -> {e.code} {e.reason}")
        except Exception as e:
            print(f"ERR H:{headers} Path:{path} -> {str(e)}")
