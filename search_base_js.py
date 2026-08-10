import urllib.request
import gzip

url = "https://www.gstatic.com/_/mss/boq-pitchfork/_/js/k=boq-pitchfork.Nemo.en_US.RL1Z4njh7ZA.2018.O/d=1/excm=_b/ed=1/dg=0/wt=2/ujg=1/rs=AFTLRifbv2S0h-aDz7dB70WAJQfKPILUSQ/ee=Pjplud:PoEs9b;QGR0gd:Mlhmy;ScI3Yc:e7Hzgb;YIZmRd:A1yn5d;cEt90b:ws9Tlc;dowIGb:ebZ3mb/dti=1/m=_b"
req = urllib.request.Request(url, headers={'Accept-Encoding': 'gzip'})
resp = urllib.request.urlopen(req)
data = resp.read()
if resp.info().get('Content-Encoding') == 'gzip':
    content = gzip.decompress(data).decode('utf-8')
else:
    content = data.decode('utf-8')

print("Length:", len(content))
# Find occurrences of 'shares' or 'share'
for term in ['shares', 'share', 'get_screen', 'getHtml', 'getImage']:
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
