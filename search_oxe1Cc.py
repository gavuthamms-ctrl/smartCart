import urllib.request
import gzip

url = "https://www.gstatic.com/_/mss/boq-pitchfork/_/js/k=boq-pitchfork.Nemo.en_US.RL1Z4njh7ZA.2018.O/ck=boq-pitchfork.Nemo.V-qOjkpwPIU.L.W.O/d=1/exm=_b/excm=_b/ed=1/wt=2/ujg=1/rs=AFTLRidEO8ebuVLp7LKTgk4MRcl1gf68iQ/ee=Pjplud:PoEs9b;QGR0gd:Mlhmy;ScI3Yc:e7Hzgb;YIZmRd:A1yn5d;cEt90b:ws9Tlc;dowIGb:ebZ3mb/dti=1/m=oxe1Cc"
req = urllib.request.Request(url, headers={'Accept-Encoding': 'gzip'})
resp = urllib.request.urlopen(req)
data = resp.read()
if resp.info().get('Content-Encoding') == 'gzip':
    content = gzip.decompress(data).decode('utf-8')
else:
    content = data.decode('utf-8')

print("Length of oxe1Cc script:", len(content))
for term in ['shares', 'share', 'get_screen', 'getHtml', 'getImage', 'projects', 'screens']:
    idx = 0
    count = 0
    while True:
        idx = content.find(term, idx)
        if idx == -1:
            break
        count += 1
        if count <= 5:
            print(f"Found '{term}' at {idx}: {content[idx-50:idx+150]}")
        idx += len(term)
    print(f"Total '{term}': {count}")
