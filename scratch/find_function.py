import re

try:
    with open('scratch/util-DX9BLtgX.js', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Let's find export of $a. 
    # Usually in modern bundlers: export { ... as $a } or similar, or a function/variable definition.
    # Let's search for "as $a" or "$a=" or "$a =" or "function $a".
    matches = []
    for term in ['as $a', '$a=', '$a =', 'function $a', 'export const $a']:
        idx = 0
        while True:
            idx = content.find(term, idx)
            if idx == -1:
                break
            matches.append((term, idx))
            print(f"Found '{term}' at {idx}: {content[idx-100:idx+200]}")
            idx += len(term)
            
except Exception as e:
    print("ERROR:", e)
