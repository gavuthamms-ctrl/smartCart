import re

try:
    with open('rendered_page.html', 'r', encoding='utf-8') as f:
        html = f.read()
    
    scripts = re.findall(r'<script[^>]*>(.*?)</script>', html, re.DOTALL)
    print("Found", len(scripts), "script tags.")
    for i, code in enumerate(scripts):
        if 'AF_initDataCallback' in code or 'AF_initDataInitializeCallback' in code:
            print(f"\n--- Script {i} (contains AF_initData) ---")
            print(code[:2000])
        elif 'WIZ_global_data' in code:
            print(f"\n--- Script {i} (contains WIZ_global_data) ---")
            print(code[:500])
        elif len(code) > 0:
            if '86787d21e6a4414694d560f6eb10c01e' in code or 'Smart Cart' in code:
                print(f"\n--- Script {i} (contains search ID or project title) ---")
                print(code[:1000])
except Exception as e:
    print("ERROR:", e)
except Exception as e:
    print("ERROR:", e)
