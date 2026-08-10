try:
    with open('scratch/util-DX9BLtgX.js', 'r', encoding='utf-8') as f:
        content = f.read()
    
    idx = content.rfind('export{')
    if idx != -1:
        print("EXPORTS:")
        print(content[idx:])
except Exception as e:
    print("ERROR:", e)
