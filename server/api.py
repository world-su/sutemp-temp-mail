#!/usr/bin/env python3
import os, json, time, hashlib, re, shutil, mimetypes, threading
from collections import defaultdict, deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
BASE="/var/lib/sutemp"
# --- anti-abuse limits (per client IP, in-memory; reset on restart) ---
LIMITS={"/api/register":(30,3600),"/api/inbox":(60,60)}  # (max, window sec)
DEFAULT_LIMIT=(120,60)
MAX_ACTIVE_PER_IP=20      # simultaneously active addresses per IP
MAX_ACTIVE_GLOBAL=5000    # simultaneously active addresses overall
_lock=threading.Lock(); _hits=defaultdict(deque); _owners={}  # local -> (ip_hash, exp)
def rate_ok(ip,path):
    limit,window=LIMITS.get(path,DEFAULT_LIMIT); now=time.time(); key=(ip,path)
    with _lock:
        dq=_hits[key]
        while dq and dq[0]<now-window: dq.popleft()
        if len(dq)>=limit: return False
        dq.append(now); return True
def active_counts(ip):
    now=time.time()
    with _lock:
        for k in [k for k,v in _owners.items() if v[1]<now]: del _owners[k]
        return sum(1 for v in _owners.values() if v[0]==ip), len(_owners)
def h(s): return hashlib.sha256(s.encode()).hexdigest()
def reg_path(local): return os.path.join(BASE,"reg",local+".json")
def load_reg(local):
    try:
        with open(reg_path(local)) as f: return json.load(f)
    except Exception: return None
def check(local,token):
    r=load_reg(local)
    if not r: return False
    if r["exp"]<time.time(): return False
    return h(token)==r["th"]
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def client_ip(self):
        ip=self.headers.get("CF-Connecting-IP") or (self.headers.get("X-Forwarded-For") or "").split(",")[0].strip() or self.client_address[0]
        return h("sutemp-ip:"+ip)[:16]
    def limited(self,path):
        if rate_ok(self.client_ip(),path): return False
        self.sendj({"error":"rate_limited","msg":"请求太频繁，请稍后再试"},429); return True
    def sendj(self,obj,code=200):
        b=json.dumps(obj,ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type","application/json"); self.send_header("Access-Control-Allow-Origin","*"); self.send_header("Access-Control-Allow-Headers","Content-Type"); self.end_headers(); self.wfile.write(b)
    def do_OPTIONS(self): self.sendj({})
    def do_POST(self):
        u=urlparse(self.path); q=parse_qs(u.query)
        if self.limited(u.path): return
        body={}
        try: body=json.loads(self.rfile.read(int(self.headers.get("Content-Length",0))) or b"{}")
        except Exception: pass
        local=re.sub(r'[^a-z0-9._-]','',(body.get("local") or "").lower())[:64]
        token=body.get("token") or ""
        if u.path=="/api/register":
            if not local or len(token)<16: return self.sendj({"error":"bad"},400)
            mins=min(max(int(body.get("mins",60)),10),1440)
            r=load_reg(local)
            if r and r["exp"]>time.time() and h(token)!=r["th"]: return self.sendj({"error":"taken"},409)
            is_new=not (r and r["exp"]>time.time())
            if is_new:
                mine,total=active_counts(self.client_ip())
                if mine>=MAX_ACTIVE_PER_IP: return self.sendj({"error":"too_many","msg":"同一网络同时有效的地址已达上限，请等旧地址过期或先销毁"},429)
                if total>=MAX_ACTIVE_GLOBAL: return self.sendj({"error":"busy","msg":"服务繁忙，请稍后再试"},503)
            os.makedirs(os.path.join(BASE,"reg"),exist_ok=True)
            exp=int(time.time()+mins*60)
            with open(reg_path(local),"w") as f: json.dump({"th":h(token),"exp":exp},f)
            with _lock: _owners[local]=(self.client_ip(),exp)
            return self.sendj({"ok":True,"exp":exp})
        if u.path=="/api/destroy":
            if not check(local,token): return self.sendj({"error":"auth"},403)
            shutil.rmtree(os.path.join(BASE,"mail",local),ignore_errors=True)
            try: os.remove(reg_path(local))
            except Exception: pass
            with _lock: _owners.pop(local,None)
            return self.sendj({"ok":True})
        if u.path=="/api/delete-batch":
            if not check(local,token): return self.sendj({"error":"auth"},403)
            n=0
            for raw in (body.get("ids") or [])[:100]:
                mid=re.sub(r'[^a-f0-9]','',str(raw))
                try: os.remove(os.path.join(BASE,"mail",local,mid+".json")); n+=1
                except Exception: pass
            return self.sendj({"ok":True,"deleted":n})
        if u.path=="/api/delete":
            if not check(local,token): return self.sendj({"error":"auth"},403)
            mid=re.sub(r'[^a-f0-9]','',body.get("id",""))
            try: os.remove(os.path.join(BASE,"mail",local,mid+".json"))
            except Exception: pass
            return self.sendj({"ok":True})
        self.sendj({"error":"nf"},404)
    def do_GET(self):
        u=urlparse(self.path); q=parse_qs(u.query)
        if self.limited(u.path): return
        local=re.sub(r'[^a-z0-9._-]','',(q.get("local",[""])[0]).lower())[:64]
        token=q.get("token",[""])[0]
        if u.path=="/api/inbox":
            if not check(local,token): return self.sendj({"error":"auth"},403)
            d=os.path.join(BASE,"mail",local); out=[]
            if os.path.isdir(d):
                for fn in sorted(os.listdir(d),reverse=True)[:100]:
                    try:
                        with open(os.path.join(d,fn)) as f: r=json.load(f)
                        out.append({"id":r["id"],"from":r["from"],"subject":r["subject"],"date":r["date"],"preview":(r["text"] or "")[:120],"atts":len(r.get("attachments",[]))})
                    except Exception: pass
            out.sort(key=lambda x:-x["date"])
            return self.sendj({"mail":out,"exp":load_reg(local)["exp"]})
        if u.path=="/api/mail":
            if not check(local,token): return self.sendj({"error":"auth"},403)
            mid=re.sub(r'[^a-f0-9]','',q.get("id",[""])[0])
            try:
                with open(os.path.join(BASE,"mail",local,mid+".json")) as f: r=json.load(f)
            except Exception: return self.sendj({"error":"nf"},404)
            r["attachments"]=[{"name":a["name"],"size":a["size"]} for a in r.get("attachments",[])]
            return self.sendj(r)
        if u.path=="/api/att":
            if not check(local,token): return self.sendj({"error":"auth"},403)
            mid=re.sub(r'[^a-f0-9]','',q.get("id",[""])[0]); idx=int(q.get("i",["0"])[0])
            try:
                with open(os.path.join(BASE,"mail",local,mid+".json")) as f: r=json.load(f)
                a=r["attachments"][idx]; data=bytes.fromhex(a["data"])
            except Exception: return self.sendj({"error":"nf"},404)
            inline=q.get("inline",["0"])[0]=="1"
            ctype=mimetypes.guess_type(a["name"])[0] or "application/octet-stream"
            if ctype.startswith("text/html"): ctype="text/plain"
            self.send_response(200); self.send_header("Content-Type",ctype if inline else "application/octet-stream")
            self.send_header("Content-Disposition",("inline" if inline else "attachment")+f'; filename="{a["name"]}"')
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Access-Control-Allow-Origin","*"); self.end_headers(); self.wfile.write(data); return
        self.sendj({"error":"nf"},404)
ThreadingHTTPServer(("127.0.0.1",8791),H).serve_forever()
