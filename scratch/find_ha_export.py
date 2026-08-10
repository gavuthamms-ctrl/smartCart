try:
    with open('scratch/util-DX9BLtgX.js', 'r', encoding='utf-8') as f:
        content = f.read()
    
    idx = content.rfind('export{')
    if idx != -1:
        export_block = content[idx:]
        import re
        matches = re.findall(r'[a-zA-Z0-9_$]+\s+as\s+ha', export_block)
        print("Matches for 'as ha':", matches)
        matches_rev = re.findall(r'ha\s+as\s+[a-zA-Z0-9_$]+', export_block)
        print("Matches for 'ha as':", matches_rev)
except Exception as e:
    print("ERROR:", e)
