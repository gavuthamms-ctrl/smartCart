try:
    with open('scratch/util-DX9BLtgX.js', 'r', encoding='utf-8') as f:
        content = f.read()
    
    idx = content.find('function Ji')
    if idx != -1:
        print(content[idx-1500:idx+500])
except Exception as e:
    print("ERROR:", e)
