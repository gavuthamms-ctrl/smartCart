try:
    with open('scratch/util-DX9BLtgX.js', 'r', encoding='utf-8') as f:
        content = f.read()
    
    idx = content.rfind('export{')
    if idx != -1:
        export_block = content[idx:]
        import re
        matches = re.findall(r'[a-zA-Z0-9_$]+\s+as\s+on', export_block)
        print("Matches for 'as on':", matches)
        matches_rev = re.findall(r'on\s+as\s+[a-zA-Z0-9_$]+', export_block)
        print("Matches for 'on as':", matches_rev)
except Exception as e:
    print("ERROR:", e)
