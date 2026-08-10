import urllib.request
import gzip

url = "https://stitch.withgoogle.com/shares/86787d21e6a4414694d560f6eb10c01e/code"
try:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept-Encoding": "gzip"})
    resp = urllib.request.urlopen(req)
    content = resp.read()
    if resp.info().get('Content-Encoding') == 'gzip' or content.startswith(b'\x1f\x8b'):
        content = gzip.decompress(content)
    text = content.decode('utf-8', errors='ignore')
    print("Length:", len(text))
    # print first 500 chars and last 500 chars
    print("--- FIRST 500 ---")
    print(text[:500])
    print("--- LAST 500 ---")
    print(text[-500:])
except Exception as e:
    print("ERROR:", e)
