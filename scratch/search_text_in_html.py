with open('rendered_page.html', 'r', encoding='utf-8') as f:
    content = f.read()

import re
matches = [m.start() for m in re.finditer('Smart Cart', content, re.IGNORECASE)]
print(f"Found {len(matches)} occurrences:")
for idx in matches:
    print(f"At {idx}: {content[idx-100:idx+200]}")
