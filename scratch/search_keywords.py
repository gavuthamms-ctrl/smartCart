import re

import glob

for filename in glob.glob("*.html"):
    print(f"\n=== File: {filename} ===")
    with open(filename, 'r', encoding='utf-8', errors='ignore') as f:
        html = f.read()
    
    for kw in ['theme', 'screens', 'htmlCode', 'downloadUrl', 'deviceType', 'figmaExport', 'screenshot']:
        matches = [m.start() for m in re.finditer(kw, html)]
        print(f"Keyword '{kw}': found {len(matches)} occurrences")
        for idx in matches[:3]:
            print(f"  At {idx}: {html[idx-50:idx+150]}")
