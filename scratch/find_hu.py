try:
    with open('scratch/util-DX9BLtgX.js', 'r', encoding='utf-8') as f:
        content = f.read()
    
    import re
    # Search for "hU=" or "hU =" or "function hU" or "const hU"
    for term in ['hU=', 'hU =', 'function hU', 'const hU', 'var hU']:
        idx = 0
        while True:
            idx = content.find(term, idx)
            if idx == -1:
                break
            print(f"Found '{term}' at {idx}: {content[idx-100:idx+200]}")
            idx += len(term)
            
except Exception as e:
    print("ERROR:", e)
