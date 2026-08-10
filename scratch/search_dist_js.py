import re

# We need to download dist-DZR5cT7Z.js first or read it if it's already on the user's workspace?
# Let's download it.
import urllib.request
import gzip

url = "https://app-companion-430619.appspot.com/assets/dist-DZR5cT7Z.js"
try:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept-Encoding": "gzip"})
    resp = urllib.request.urlopen(req)
    content = resp.read()
    if resp.info().get('Content-Encoding') == 'gzip' or content.startswith(b'\x1f\x8b'):
        content = gzip.decompress(content)
    text = content.decode('utf-8')
    print("Downloaded dist successfully. Length:", len(text))
    
    # Search for candidate strings
    for kw in ['/shares/', '/share/', '/publish/', '/download/', 'appspot', 'stitch']:
        matches = [m.start() for m in re.finditer(kw, text)]
        print(f"Keyword '{kw}': found {len(matches)} occurrences")
        for idx in matches[:5]:
            print(f"  At {idx}: {text[idx-50:idx+150]}")
            
except Exception as e:
    print("ERROR:", e)
