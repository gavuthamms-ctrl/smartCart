import re

with open('rendered_page.html', 'r', encoding='utf-8') as f:
    content = f.read()

# Search for any URL containing storage.googleapis.com or googleusercontent.com
urls = re.findall(r'https?://[^\s"\'<>]+', content)
print("Found URLs in rendered_page.html:")
count = 0
for u in sorted(set(urls)):
    if 'storage.googleapis.com' in u or 'googleusercontent' in u or 'photos' in u:
        print("  ", u)
        count += 1

print(f"\nTotal match count: {count}")
