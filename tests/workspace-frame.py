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
s.close()
for key in headless:
    if key != 'generation':
        assert headless[key] == live[key], (key, headless[key], live[key])
print("Native and headless desktop agree on",len(live["nodes"]),"nodes and",len(live["ops"]),"operations")
