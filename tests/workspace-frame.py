"""The installed worker must reproduce the live scene and every node."""
import json
import pathlib
import sys
from workspace import Session

folder = pathlib.Path(sys.argv[2])
live = json.loads((folder / 'frame.json').read_text(encoding='utf-8-sig'))
s = Session(sys.argv[1])
s.event(13,294,288,1,1,"hello 👩🏾‍💻")
s.event(1,1120,620)
headless = s.event(5,460,340,0,80)
s.event(5,460,340,1,80)
s.event(10,3,s.f['generation'],2,0,"Share this route with the field team.")
wide = s.event(1,1320,840)
s.close()
wide_live = json.loads((folder / 'wide.json').read_text(encoding='utf-8-sig'))
for key in wide:
    if key != 'generation':
        assert wide[key] == wide_live[key], key
assert wide['follow'] and any(node[0] == 4003 for node in wide['nodes'])
assert any(op[0]==4 and op[3]>500 for op in wide['ops'])
assert (folder/'wide.png').stat().st_size > 10000
for key in headless:
    if key != 'generation':
        assert headless[key] == live[key], (key, headless[key], live[key])
print("Native and headless desktop agree on",len(live["nodes"]),"nodes and",len(live["ops"]),"operations")

# Decode just the top 50 logical pixels of the native 8-bit RGBA PNG.
# Verify paint scale at known interior samples and bound the Resources
# glyph envelope independently of differences between SF and Segoe UI.
import struct
import zlib
assert struct.unpack_from(">II",(folder/"wide.png").read_bytes(),16)==(2640,1680)

def header(path, scale):
    png = path.read_bytes()
    w,h,bits,color = struct.unpack_from(">IIBB",png,16)
    assert (w,h,bits,color)==(1120*scale,620*scale,8,6)
    packed = bytearray()
    i = 8
    while i<len(png):
        n,kind = struct.unpack_from(">I4s",png,i)
        if kind==b'IDAT':
            packed.extend(png[i+8:i+8+n])
        i+=n+12
    raw = zlib.decompress(packed)
    stride = 4*w
    prev = bytearray(stride)
    ink = []
    for y in range(int(50*scale)):
        start = y*(stride+1)
        mode = raw[start]
        row = bytearray(raw[start+1:start+stride+1])
        if mode:
            for j,v in enumerate(row):
                a = row[j-4] if j>=4 else 0
                b = prev[j]
                c = prev[j-4] if j>=4 else 0
                if mode==1: delta = a
                elif mode==2: delta = b
                elif mode==3: delta = (a+b)//2
                else:
                    assert mode==4
                    pa,pb,pc=abs(b-c),abs(a-c),abs(a+b-c-c)
                    delta = a if pa<=pb and pa<=pc else b if pb<=pc else c
                row[j]=(v+delta)&255
        if y==int(27*scale):
            for x,expected in [(23,555375),(215,16119801),(302,16777215),(704,16119801),(846,16317179)]:
                j=4*int(x*scale)
                rgb=expected.to_bytes(3,'big')
                assert max(abs(a-b) for a,b in zip(row[j:j+3],rgb))<=4, (path,x,row[j:j+3],rgb)
        for x in range(int(845*scale),int(982*scale)):
            if row[4*x]<120:
                ink.append((x/scale,y/scale))
        prev=row
    xs,ys=zip(*ink)
    span=(min(xs),max(xs),min(ys),max(ys))
    assert 848<=min(xs)<=855 and 915<=max(xs)<=955 and 20<=min(ys)<=32 and 35<=max(ys)<=45, (path,span)
    print(path.name,"heading bounds",span)

scales = {"mac-1":1,"mac-2":2} if (folder/'mac-1.png').exists() else {
    "windows-96":1,"windows-120":1.25,"windows-144":1.5,"windows-192":2}
for stem,scale in scales.items():
    header(folder/(stem+'.png'),scale)
