import urllib.request
import gzip
import re

url = "https://www.gstatic.com/_/mss/boq-pitchfork/_/js/k=boq-pitchfork.Nemo.en_US.RL1Z4njh7ZA.2018.O/ck=boq-pitchfork.Nemo.V-qOjkpwPIU.L.W.O/d=1/exm=_b/excm=_b/ed=1/wt=2/ujg=1/rs=AFTLRidEO8ebuVLp7LKTgk4MRcl1gf68iQ/ee=Pjplud:PoEs9b;QGR0gd:Mlhmy;ScI3Yc:e7Hzgb;YIZmRd:A1yn5d;cEt90b:ws9Tlc;dowIGb:ebZ3mb/dti=1/m=oxe1Cc"
req = urllib.request.Request(url, headers={'Accept-Encoding': 'gzip'})
resp = urllib.request.urlopen(req)
data = resp.read()
if resp.info().get('Content-Encoding') == 'gzip':
    content = gzip.decompress(data).decode('utf-8')
else:
    content = data.decode('utf-8')

# Search for patterns where .Cg = function or .Cg = async
patterns = [
    r'\.Cg\s*=\s*function',
    r'\.Cg\s*=\s*async',
    r'\bCg\s*:\s*function',
    r'\bCg\s*:\s*async',
]

for pat in patterns:
    matches = [m.start() for m in re.finditer(pat, content)]
    print(f"Pattern '{pat}': found {len(matches)} occurrences")
    for idx in matches:
        print(f"  At {idx}: {content[idx-100:idx+300]}")
