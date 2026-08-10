import re

for filename in ['test_code.html', 'test_homepage.html']:
    print(f"\n=== File: {filename} ===")
    with open(filename, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
    
    urls = re.findall(r'https?://[^\s"\'<>]+', content)
    for u in sorted(set(urls)):
        if 'google' not in u and 'gstatic' not in u:
            print("  ", u)
        elif 'app-companion' in u:
            print("  ", u)
