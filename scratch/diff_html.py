import difflib

try:
    with open('test_homepage.html', 'r', encoding='utf-8') as f1:
        h1 = f1.readlines()
    with open('test_code.html', 'r', encoding='utf-8') as f2:
        h2 = f2.readlines()
    
    diff = list(difflib.unified_diff(h1, h2, fromfile='homepage', tofile='code'))
    print("Diff lines count:", len(diff))
    # Print the first 10 diff lines
    for line in diff[:20]:
        print(line, end='')
except Exception as e:
    print("ERROR:", e)
