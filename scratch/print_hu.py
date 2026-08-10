try:
    with open('scratch/util-DX9BLtgX.js', 'r', encoding='utf-8') as f:
        content = f.read()
    
    idx = content.find('function hU')
    if idx != -1:
        with open('scratch/hu_out.txt', 'w', encoding='utf-8') as out:
            out.write(content[idx-200:idx+800])
        print("Written to scratch/hu_out.txt")
except Exception as e:
    print("ERROR:", e)
