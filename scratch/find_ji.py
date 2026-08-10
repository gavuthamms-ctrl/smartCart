try:
    with open('scratch/util-DX9BLtgX.js', 'r', encoding='utf-8') as f:
        content = f.read()
    
    import re
    # We want to find the definition of Ji
    # Let's search for "Ji=" or "Ji =" or "function Ji" or "const Ji"
    for term in ['Ji=', 'Ji =', 'function Ji', 'const Ji', 'var Ji']:
        idx = 0
        while True:
            idx = content.find(term, idx)
            if idx == -1:
                break
            print(f"Found '{term}' at {idx}: {content[idx-100:idx+200]}")
            idx += len(term)
            
except Exception as e:
    print("ERROR:", e)
