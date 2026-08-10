import re

try:
    with open('rendered_page.html', 'r', encoding='utf-8') as f:
        html = f.read()
    
    scripts = re.findall(r'<script[^>]*>(.*?)</script>', html, re.DOTALL)
    print("Found", len(scripts), "script tags.")
    for i, code in enumerate(scripts):
        print(f"\n--- Script {i} (length: {len(code)}) ---")
        print(code[:200])
except Exception as e:
    print("ERROR:", e)
