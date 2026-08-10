import re

with open('rendered_page.html', 'r', encoding='utf-8') as f:
    content = f.read()

# Let's find any text blocks containing [ [ [ or large JSON-like arrays
# Look at script tags and find long sequences of numbers/brackets
scripts = re.findall(r'<script[^>]*>(.*?)</script>', content, re.DOTALL)
for i, code in enumerate(scripts):
    if len(code) > 1000:
        print(f"Script {i} length: {len(code)}")
        # Print some interesting parts, like start and look for arrays
        print(code[:500])
        # Find occurrences of '86787d21e6a4414694d560f6eb10c01e' in this script
        if '86787d21e6a4414694d560f6eb10c01e' in code:
            print(f"--> Contains screen ID in Script {i}!")
            # print where it is
            for m in re.finditer('86787d21e6a4414694d560f6eb10c01e', code):
                start = max(0, m.start() - 100)
                end = min(len(code), m.end() + 200)
                print(f"Snippet: {code[start:end]}")
