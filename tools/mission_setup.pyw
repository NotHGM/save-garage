"""Import local mission data. Reads JSON or saved HTML as text and never runs downloaded code."""
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'engine'))
DATA = ROOT/'data'/'mission-planner'

def graph(path):
    if path.stat().st_size > 32*1024*1024:
        raise ValueError('The selected file is too large.')
    s = path.read_text('utf-8-sig')
    if not s.lstrip().startswith('{'):
        match = re.search(r'(?m)^\s*const STORYFLOW\s*=\s*', s)
        if not match:
            raise ValueError('No story data found in this page.')
        s = s[match.end():]
    data, _ = json.JSONDecoder().raw_decode(s.lstrip())
    targets = json.loads((ROOT/'engine/storygraph/targets.json').read_text('utf8'))
    nodes = {m['node'] for m in data['missions']}
    if data['v']!=1 or not data.get('start') or not all(n in nodes for values in targets.values() for n in values):
        raise ValueError('The story graph does not match the supported build.')
    DATA.mkdir(parents=True,exist_ok=True)
    tmp = DATA/'storyflow.tmp'
    tmp.write_text(json.dumps(data,separators=(',',':')),encoding='utf8')
    tmp.replace(DATA/'storyflow.json')

def checkpoints(paths, ask_keys):
    import platforms, xboxsave, missions, money, featurelib as fl, storytransfer
    presets={}
    keys=None
    for path in paths:
        if path.stat().st_size>platforms.MAX_UPLOAD:
            raise ValueError('Backup is too large.')
        raw=path.read_bytes()
        if raw.startswith(b'PK'):
            z,members=platforms.zip_members(raw)
            with z:
                saves=[x['asav'] for x in platforms.profile_saves(platforms.read_profile(z,members)) if x['asav']]
        else:
            saves=[raw]
        for save in saves:
            if save.startswith(b'JSAV'):
                data=save
                xboxsave.check_jsav(data)
                menu=dict(title='Local checkpoint',percent=0,list=0)
            else:
                if keys is None:
                    keys=xboxsave.parse_keys(Path(ask_keys()).read_bytes())
                data,h=xboxsave.decode(save,keys)
                menu=dict(title=h.title,percent=h.percent,list=h.list_param)
            info=missions.read(data)
            mid=info.get('upNext')
            if not mid or mid in presets:
                continue
            obj=fl.Save(data)
            if mid=='ft_amuco':
                import missiongraph
                if any(t!=1 for _,t in storytransfer.tasks.records(obj)) or missiongraph.prison_source(data):
                    continue
                active=storytransfer.flow._lists(obj.text(storytransfer.flow.SEC))[2]
                if not any((row[0]&0xffffffff) in (0x941ff956,0x9d6e8379) for row in active):
                    continue
                if menu['title']=='Local checkpoint':
                    menu.update(title='Gone Fishing',list=2<<8)
            for section in (fl.INVENTORY, money.SEC_LEDGER):
                obj.set_text(section,b'{}')
            stripped=money.repad(obj.build())
            presets[mid]=(stripped,dict(id=mid,menu=menu,sha=hashlib.sha256(stripped).hexdigest()))
    if 'ft_amuco' not in presets:
        raise ValueError('Include a clean Gone Fishing save with Gear Up available and no side progress. Existing recovery data was left unchanged.')
    DATA.mkdir(parents=True,exist_ok=True)
    tmp=DATA/'presets.tmp'
    with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
        for mid,(payload,row) in presets.items():
            z.writestr(mid+'.bin',payload)
        z.writestr('index.json',json.dumps([r for _,r in presets.values()]))
    tmp.replace(DATA/'storypresets.zip')
    return len(presets)

if __name__=='__main__':
    import tkinter as tk
    from tkinter import filedialog as fd, messagebox as mb
    root=tk.Tk()
    root.title('Story Pilot | Local data setup')
    root.geometry('470x260')
    def load_graph():
        try:
            path=fd.askopenfilename(title='Choose storyflow.json or a saved copy of editor.html')
            if not path:return
            graph(Path(path))
            mb.showinfo('Ready','Mission data installed. Restart the editor.')
        except Exception as exc:mb.showerror('Could not import',str(exc))
    def load_saves():
        try:
            paths=fd.askopenfilenames(title='Choose Gone Fishing and any additional local saves')
            if not paths:return
            n=checkpoints(map(Path,paths),lambda:fd.askopenfilename(title='Choose your existing keys.json'))
            mb.showinfo('Ready',str(n)+' checkpoints installed. Restart the editor.')
        except Exception as exc:mb.showerror('Could not import',str(exc))
    tk.Label(root,text='Story Pilot',font=('Segoe UI',18,'bold')).pack(pady=12)
    tk.Label(root,text='Select files you are authorized to use. Data stays in the local data folder.\nImporting checkpoints replaces your local preset list.').pack()
    tk.Button(root,text='Import story graph',command=load_graph,width=40).pack(pady=10)
    tk.Button(root,text='Import recovery checkpoints',command=load_saves,width=40).pack()
    tk.Label(root,text='Unofficial modification of Save Garage by NotHGM').pack(pady=14)
    root.mainloop()

