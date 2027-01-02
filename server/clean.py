#!/usr/bin/env python3
import os,json,time,shutil
BASE="/var/lib/sutemp"; now=time.time()
reg=os.path.join(BASE,"reg")
if os.path.isdir(reg):
    for fn in os.listdir(reg):
        try:
            with open(os.path.join(reg,fn)) as f: r=json.load(f)
            if r["exp"]<now:
                local=fn[:-5]; shutil.rmtree(os.path.join(BASE,"mail",local),ignore_errors=True); os.remove(os.path.join(reg,fn))
        except Exception: pass
# unregistered mail older than 1 hour (legacy catch-all leftovers)
mail=os.path.join(BASE,"mail")
if os.path.isdir(mail):
    for d in os.listdir(mail):
        p=os.path.join(mail,d)
        if not os.path.exists(os.path.join(reg,d+".json")) and now-os.path.getmtime(p)>3600: shutil.rmtree(p,ignore_errors=True)
