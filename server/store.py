#!/usr/bin/env python3
import sys, os, json, time, hashlib, email
from email import policy
from email.parser import BytesParser
BASE="/var/lib/sutemp"
def main():
    rcpt=(sys.argv[1] if len(sys.argv)>1 else os.environ.get("RECIPIENT","")).lower()
    raw=sys.stdin.buffer.read(2_000_000)
    try: msg=BytesParser(policy=policy.default).parsebytes(raw)
    except Exception: return
    if "@tmp.world-su.com" not in rcpt:
        for hdr in ("X-Original-To","Delivered-To","To"):
            v=str(msg.get(hdr,"")).lower()
            import re; m=re.search(r'([a-z0-9._-]+)@tmp\.world-su\.com',v)
            if m: rcpt=m.group(0); break
    local=rcpt.split("@")[0]
    if not local or len(local)>64: return
    # anti-abuse: only store mail for a currently registered (unexpired) address
    try:
        with open(os.path.join(BASE,"reg",local+".json")) as f: reg=json.load(f)
        if reg["exp"]<time.time(): return
    except Exception: return
    text=""; html=""; atts=[]
    if msg.is_multipart():
        for part in msg.walk():
            ct=part.get_content_type(); disp=str(part.get("Content-Disposition") or "")
            if "attachment" in disp:
                fn=part.get_filename() or "file"
                try: data=part.get_payload(decode=True) or b""
                except Exception: data=b""
                if len(data)<=2_000_000: atts.append({"name":fn,"size":len(data),"data":data.hex()})
            elif ct=="text/plain" and not text:
                try: text=part.get_content()
                except Exception: pass
            elif ct=="text/html" and not html:
                try: html=part.get_content()
                except Exception: pass
    else:
        try:
            c=msg.get_content()
            if msg.get_content_type()=="text/html": html=c
            else: text=c
        except Exception: text=raw.decode("utf-8","ignore")[:50000]
    mid=hashlib.sha256(raw+str(time.time()).encode()).hexdigest()[:16]
    rec={"id":mid,"to":rcpt,"from":str(msg.get("From","")),"subject":str(msg.get("Subject","(无主题)")),"date":int(time.time()),"text":text[:100000],"html":html[:300000],"attachments":atts}
    d=os.path.join(BASE,"mail",local); os.makedirs(d,exist_ok=True)
    # per-mailbox cap: keep at most 100 messages, drop oldest first
    try:
        files=sorted((os.path.getmtime(os.path.join(d,fn)),fn) for fn in os.listdir(d))
        for _,fn in files[:max(0,len(files)-99)]:
            try: os.remove(os.path.join(d,fn))
            except Exception: pass
    except Exception: pass
    with open(os.path.join(d,mid+".json"),"w") as f: json.dump(rec,f,ensure_ascii=False)
if __name__=="__main__": main()
