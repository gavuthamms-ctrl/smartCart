import urllib.request
import gzip

url = "https://app-companion-430619.appspot.com/assets/FileFetch-CfNWk0nz.js"
try:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept-Encoding": "gzip"})
    resp = urllib.request.urlopen(req)
    content = resp.read()
    if resp.info().get('Content-Encoding') == 'gzip' or content.startswith(b'\x1f\x8b'):
        content = gzip.decompress(content)
    text = content.decode('utf-8')
    print(text)
except Exception as e:
    print("ERROR:", e)
