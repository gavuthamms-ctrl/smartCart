import re
import json

try:
    with open('rendered_page.html', 'r', encoding='utf-8') as f:
        html = f.read()
    
    match = re.search(r'window\.WIZ_global_data\s*=\s*(\{.*?\});</script>', html)
    if match:
        data_str = match.group(1)
        # Parse it as JSON or inspect it
        try:
            data = json.loads(data_str)
            print(json.dumps(data, indent=2))
        except Exception as je:
            print("Failed to parse JSON, raw string:")
            print(data_str[:2000])
    else:
        print("WIZ_global_data not found")
except Exception as e:
    print("ERROR:", e)
