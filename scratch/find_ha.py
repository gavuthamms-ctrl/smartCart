try:
    with open('scratch/util-DX9BLtgX.js', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # We want to find: export { ..., ha as ..., ... }
    # Or find where "var ha=" or "function ha" is defined.
    # In the exports list we saw:
    # lo as $i, lB as $n, $l as $r, BU as $t, hK as A, un as Aa, ls as Ai, LB as An, kb as Ar, bG as At, FG as B, Ht as Ba, Io as Bi, pB as Bn, ph as Br, jW as Bt, bK as C, Rn as Ca, vs as Ci, sV as Cn, $j as Cr, ZW as Ct, ...
    # Wait, let's search for "export" line to see what 'ha' is exported as, or look for 'ha=' in the JS file.
    import re
    
    # Search for "ha=" or "ha =" or "function ha" or "const ha"
    for term in ['ha=', 'ha =', 'function ha', 'const ha']:
        idx = 0
        while True:
            idx = content.find(term, idx)
            if idx == -1:
                break
            print(f"Found '{term}' at {idx}: {content[idx-100:idx+200]}")
            idx += len(term)
            
except Exception as e:
    print("ERROR:", e)
