"""Run the same desktop contracts against the app worker or a headless build."""
import hashlib
import json
import platform
import statistics
import subprocess
import sys
import time

class Session:
    def __init__(self, binary):
        self.proc = subprocess.Popen(binary if isinstance(binary,list) else [binary], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.digest = hashlib.sha256()

    def event(self, kind, a=0, b=0, c=0, d=0, text=""):
        payload = text.encode()
        self.proc.stdin.write(f"{kind} {a} {b} {c} {d} {len(payload)}\n".encode() + payload)
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        assert line, (kind, a, b, c, d, self.proc.poll())
        self.digest.update(line)
        response = json.loads(line)
        if response.get("reuse"):
            assert kind==17 and d==1
            return response
        self.f = response
        self.nodes = {n[0]: n for n in self.f['nodes']}
        assert len(self.nodes) == len(self.f['nodes'])
        for _, _, x, y, w, h, *_ in self.nodes.values():
            assert 0 <= x < x+w <= self.f['width'] and 0 <= y < y+h <= self.f['height']
        return self.f

    def close(self):
        self.proc.stdin.close()
        assert self.proc.wait(timeout=5) == 0
        return self.digest.hexdigest()

    def key(self, key, mods=0):
        return self.event(6, ord(key) if isinstance(key,str) else key, mods)

    def action(self, ident):
        assert ident in self.nodes, (ident,list(self.nodes))
        return self.event(10, ident, self.f["generation"])

    def command(self, text):
        self.key('K',2)
        self.event(7,text=text)
        return self.key(13)

def replay(path):
    session = Session(path)
    e, key, act = session.event, session.key, session.action
    f = e(1,1240,800)
    assert f['sessions']==1010 and f['messages']==10000 and len(f['nodes'])<70
    assert f['focus']==3 and 14 in session.nodes and 15 in session.nodes
    assert e(17,254,100)["cursor"]==3 and session.f["focus"]==3
    assert e(17,254,200,0,1)=={"version":1,"reuse":1}
    assert e(17,35,75)["cursor"]==2 and session.f["hover"]==2
    assert e(17,40,165)["cursor"]==1 and session.f["hover"]==10001
    assert e(17,0,0,1)["hover"]==0 and session.f["focus"]==3
    assert e(10,10002,0)['accepted']==0
    e(2,254,360)
    assert e(3,310,360)['state'][0]==310
    assert key(27)['state'][0]==254
    e(2,254,360)
    assert e(4,294,360)['state'][0]==294
    e(2,952,360)
    assert e(4,920,360)['state'][1]==320
    e(1,620,510)
    assert 14 not in session.nodes and 15 not in session.nodes
    assert act(16)['modal']==4 and act(10002)['state'][3]==2
    assert act(5)['modal']==5
    assert act(13)['state'][4]==1
    e(1,1240,800)
    assert key("K",2)["modal"]==1 and key(27)["focus"]==3
    assert key(9)['focus']!=3 and key(9,1)['focus']==3
    assert e(8,text="東京")["state"][5]==""
    word="e\u0301👩🏾‍💻"
    assert e(7,text=word)["preedit"]==""
    assert key(8)["state"][5]=="e\u0301"
    assert key("Z",2)["state"][5]==word
    assert key("Z",3)["state"][5]=="e\u0301"
    key("A",2)
    assert key("X",2)["copy"]=="e\u0301"
    e(7,text="alpha beta")
    assert key(37,3)['selection']==[10,6]
    assert key("C",2)["copy"]=="beta"
    assert key(8,2)["state"][5]=="alpha "
    key(13,1)
    draft="alpha \n"+word
    assert e(7,text=word)["state"][5]==draft
    key("A",2)
    assert not e(7,text='a'*2049)['accepted']
    assert e(7,text="one\ntwo\nthree\nfour\nfive")["scroll"][3]==2
    before=session.f["scroll"][1]
    assert e(5,500,690,0,22)['scroll'][1:]==[before,0,0]
    assert key("Z",2)["state"][5]==draft
    act(10003)
    assert session.f["state"][5]==""
    assert act(10002)["state"][5]==draft
    assert e(11,1,2,5,2)["accepted"]==1 and session.nodes[10002][8]=="Review"
    assert e(11,1,2,4,1)["accepted"]==0 and e(11,2,2,9,1)["accepted"]==0
    assert session.f["focus"]==10002 and session.f["state"][3]==2
    e(2,80,190); e(4,80,230)
    assert list(session.nodes).index(10002)>list(session.nodes).index(10003)
    act(2)
    assert e(7,text="sensor")["sessions"]==177
    key(27)
    assert session.f["sessions"]==1010 and session.f["state"][3]==2
    act(5000)
    assert 10002 not in session.nodes
    act(5000)
    act(1)
    assert session.f["state"][2:4]==[2,1] and session.f["state"][5]==""
    act(1)
    assert session.f["state"][5]==draft
    act(3007)
    assert session.nodes[13][6]==1 and not act(13)["accepted"]
    act(12)
    act(11); e(7,text="notes")
    assert all(not 3000<n<3100 for n in session.nodes)
    key(27); act(12)
    act(3002); assert act(13)["state"][4]==2
    assert act(18)["state"][4]==0
    assert e(9,540,456)["modal"]==2 and act(7)["modal"]==3
    assert act(30)["state"][5]==draft
    act(3)
    assert key(13)["messages"]==10001 and not session.f["state"][5]
    assert session.nodes[70000][8]==draft
    e(5,490,340,0,300)
    anchor=session.f["anchor"]
    assert not session.f["follow"]
    assert session.command("earlier")["anchor"]==anchor and session.f['messages']==10101
    assert session.command("stream")["anchor"]==anchor
    job=session.f["service"]
    rev=job[0]
    assert e(12,1,2,rev,1,"wrong")["accepted"]==0
    assert e(12,1,2,rev,0,"first")["accepted"]==1
    assert e(12,1,2,rev,0,"dup")["accepted"]==0
    assert e(12,1,2,rev,1," next")["anchor"]==anchor
    key(27)
    assert not e(12,1,2,rev,2,"late")["accepted"]
    assert act(8)['follow']==1 and session.nodes[70001][8]=="first next"
    e(5,490,340,0,220)
    assert act(60998)["messages"]==10102
    assert session.nodes[60998][8]
    act(60998)
    act(8)
    act(61000); key("A",2)
    assert key("C",2)["copy"].startswith("The coastal")
    assert key("2",2)["tab"]==1 and key("3",2)["tab"]==2
    key("1",2); act(3)
    stored=e(7,text=draft)["state"]
    digest=session.close()
    session=Session(path)
    assert session.event(13,*stored[:4],text=stored[5])['state']==stored
    assert session.nodes[3001][7]=="Soundings.csv"
    assert session.nodes[3007][8]=="Read only"
    session.action(12)
    assert 3003 not in session.nodes
    session.action(4003)
    assert session.nodes[3003][6]==2 and session.nodes[3003][7]=="North Sound.geojson"
    assert session.action(13)["state"][4]==3
    session.action(3)
    session.key('A',2)
    session.event(7,text="MiiQ")
    session.event(2,332,676)
    session.event(4,352,676)
    assert session.key("C",2)["copy"]=="Mii"
    session.key('F',2)
    session.event(7,text="#1000")
    assert session.key(40)['focus']==11000
    assert session.key(13)['state'][3]==1000
    session.close()
    return digest

def viewports(path):
    s = Session(path)
    for w in (420,580,709,710,960,993,994,1024,1120,1320,1550,3840):
        for h in (440,512,620,840,2160):
            f = s.event(1,w,h)
            assert f['follow'] and f['messages']==10000 and 4003 in s.nodes
            assert s.key('K',2)['modal']==1
            s.event(7,text="nonsense")
            assert list(s.nodes)==[32]
            assert s.key(27)['modal']==0
            assert s.event(9,w-1,h-1)['modal']==2
            assert s.key(27)['modal']==0
            if w<710:
                assert s.action(16)['modal']==4
                s.key(27)
            if w<994:
                assert s.action(4003)['modal']==5
                s.key(27)
            s.action(3)
    print("Checked overlays and route access at 60 viewport sizes",s.close())

def benchmark(path):
    s=Session(path)
    s.event(1,1240,800)
    samples=[]
    for i in range(305):
        start=time.perf_counter_ns()
        s.event(5,524,304,(i//100)%2,48)
        if i>=5: samples.append((time.perf_counter_ns()-start)/1e6)
    if sys.platform.startswith("linux"):
        with open(f"/proc/{s.proc.pid}/status") as status:
            print("Worker", *(line.strip() for line in status if line.startswith(("VmRSS:", "VmHWM:"))))
    s.close()
    print(platform.platform(), "300 scroll events, worker round trip incl. JSON + assertions, ms",
          "median %.3f p95 %.3f max %.3f"%(statistics.median(samples),sorted(samples)[284],max(samples)))

if __name__ == "__main__":
    digest=replay(sys.argv[1])
    assert digest==replay(sys.argv[1])
    print("Verified repeatable desktop frames",digest)
    viewports(sys.argv[1])
    benchmark(sys.argv[1])
