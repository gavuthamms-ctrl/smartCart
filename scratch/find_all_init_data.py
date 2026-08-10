import re

try:
    with open('rendered_page.html', 'r', encoding='utf-8') as f:
        html = f.read()
    
    # Let's search for "AF_initDataCallback(" 
    matches = []
    idx = 0
    while True:
        idx = html.find('AF_initDataCallback(', idx)
        if idx == -1:
            break
        matches.append(idx)
        print(f"Found 'AF_initDataCallback(' at {idx}: {html[idx:idx+500]}")
        idx += len('AF_initDataCallback(')
            
except Exception as e:
    print("ERROR:", e)
