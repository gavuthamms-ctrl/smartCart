import re

with open('rendered_page.html', 'r', encoding='utf-8') as f:
    content = f.read()

# Let's search for "div" or "class" or "style" in string forms or arrays
# Let's count how many times common words occur
for word in ['flex', 'grid', 'transition', 'opacity', 'absolute', 'relative', 'rounded', 'glass']:
    count = len(re.findall(r'\b' + word + r'\b', content))
    print(f"Word '{word}': {count} occurrences")
