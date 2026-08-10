import urllib.request
import gzip

url = "https://stitch.withgoogle.com/shares/86787d21e6a4414694d560f6eb10c01e/download/code"
try:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept-Encoding": "gzip"})
    resp = urllib.request.urlopen(req)
    content = resp.read()
    if resp.info().get('Content-Encoding') == 'gzip' or content.startswith(b'\x1f\x8b'):
        content = gzip.decompress(content)
    text = content.decode('utf-8', errors='ignore')
    print("Length:", len(text))
    # print first 1000 and check if there's any HTML/Tailwind code
    print("--- FIRST 1000 ---")
    print(text[:1000])
    
    # Check if there are other script tags or if this contains Tailwind/HTML code
    if "<!DOCTYPE" in text or "html" in text:
        print("Looks like WIZ page")
    else:
        print("Looks like code payload!")
except Exception as e:
    print("ERROR:", e)
