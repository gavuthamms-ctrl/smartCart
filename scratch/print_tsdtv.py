import re
import json

try:
    with open('rendered_page.html', 'r', encoding='utf-8') as f:
        html = f.read()
    
    match = re.search(r'window\.WIZ_global_data\s*=\s*(\{.*?\});</script>', html)
    if match:
        data_str = match.group(1)
        data = json.loads(data_str)
        tsdtv = data.get("TSDtV", "")
        print("TSDtV Length:", len(tsdtv))
        print("TSDtV Preview:")
        print(tsdtv[:1000])
        print("---")
        print(tsdtv[-1000:])
        
        # Let's search if any of our screen IDs or product listing/detail titles are in TSDtV
        for s in ["86787d21e6a4414694d560f6eb10c01e", "c6199a29792440e883c5010c06c7a4f0", "Smart Cart", "Glassmorphism"]:
            if s in tsdtv:
                print(f"FOUND: '{s}' is in TSDtV!")
            else:
                print(f"NOT FOUND: '{s}' is NOT in TSDtV.")
    else:
        print("WIZ_global_data not found")
except Exception as e:
    print("ERROR:", e)
