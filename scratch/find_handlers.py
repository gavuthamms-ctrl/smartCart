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

# Search for Qi: and Jb: or .Qi = or .Jb = or Qi=function or Jb=function
# Let's search around "d.on("getImage""
idx = content.find('d.on("getImage"')
if idx != -1:
    print("Found d.on('getImage') at:", idx)
    print(content[idx-200:idx+300])

# Let's search for the function definitions
# We can search for "Qi=function" or similar in the code
for term in ['Qi=function', 'Jb=function', '.Qi=function', '.Jb=function', '.Qi=async', '.Jb=async']:
    f_idx = 0
    while True:
        f_idx = content.find(term, f_idx)
        if f_idx == -1:
            break
        print(f"Found {term} at {f_idx}: {content[f_idx:f_idx+500]}")
        f_idx += len(term)
