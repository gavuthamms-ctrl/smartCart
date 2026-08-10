with open('rendered_page.html', 'r', encoding='utf-8') as f:
    html = f.read()

import re
matches = [m.start() for m in re.finditer('86787d21e6a4414694d560f6eb10c01e', html)]
print(f"Found {len(matches)} occurrences:")
for idx in matches:
    print(f"At {idx}: {html[idx-100:idx+200]}")
