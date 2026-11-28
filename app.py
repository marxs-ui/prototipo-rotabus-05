import os,json,time,math
from flask import Flask,request,jsonify,send_from_directory
app=Flask(__name__,static_folder="static",static_url_path="")
DB="data.json"
# Protótipo SEM senhas: qualquer pessoa pode entrar em qualquer perfil.
D=json.load(open(DB)) if os.path.exists(DB) else {
    "schools":[{"id":1,"name":"Escola Exemplo"}],
    "buses":[{"id":2,"name":"Ônibus 1","school_id":1}],
    "stops":{"2":[{"name":"Parada 1","lat":-5.0892,"lng":-42.8019},{"name":"Parada 2","lat":-5.0830,"lng":-42.7960}]},
    "alerts":[],"support":[],"n":2}
POS={}
def sv():
    try:json.dump(D,open(DB,"w"))
    except OSError:pass
def nid():D["n"]+=1;return D["n"]
def me():
    t=request.headers.get("X-Token","").split("|")
    if len(t)==3 and t[0] in("admin","secretaria","motorista"):
        try:return {"role":t[0],"school_id":int(t[1]) or None,"bus_id":int(t[2]) or None}
        except ValueError:pass
def need(*r):
    u=me();return u if u and u["role"] in r else None
def err(m,c=400):return jsonify(error=m),c
def sch(i):return next((s for s in D["schools"] if s["id"]==i),None)
def km(a,b,c,d):
    p=math.pi/180;x=math.sin((c-a)*p/2)**2+math.cos(a*p)*math.cos(c*p)*math.sin((d-b)*p/2)**2
    return 12742*math.asin(math.sqrt(x))
@app.route("/")
def home():return send_from_directory("static","index.html")
@app.post("/api/login")
def login():
    j=request.json or {};r=j.get("role");u=None
    if r=="admin":u={"role":r,"school_id":None,"bus_id":None}
    elif r=="secretaria":
        x=sch(int(j.get("school_id") or 0))
        if x:u={"role":r,"school_id":x["id"],"bus_id":None}
    elif r=="motorista":
        b=next((b for b in D["buses"] if b["id"]==int(j.get("bus_id") or 0)),None)
        if b:u={"role":r,"school_id":b["school_id"],"bus_id":b["id"]}
    if not u:return err("Escolha uma opção válida",401)
    return jsonify(token="%s|%s|%s"%(u["role"],u["school_id"] or 0,u["bus_id"] or 0),school_id=u["school_id"],bus_id=u["bus_id"])
@app.get("/api/schools")
def schools():return jsonify([{"id":s["id"],"name":s["name"]} for s in D["schools"]])
@app.get("/api/buses")
def buses():
    la=request.args.get("lat",type=float);ln=request.args.get("lng",type=float);out=[]
    for b in D["buses"]:
        p=POS.get(b["id"]);live=p and time.time()-p["ts"]<300
        o={"id":b["id"],"name":b["name"],"school_id":b["school_id"],"school":sch(b["school_id"])["name"],"lat":None,"lng":None,"speed":0,"avg":0,"status":"Sem sinal","online":False,"eta":None,"dist":None}
        if live:
            h=p["h"][-10:];avg=round(sum(h)/len(h));o.update(lat=p["lat"],lng=p["lng"],speed=round(p["v"]),avg=avg,online=time.time()-p["ts"]<30,status="Em movimento" if p["v"]>2 else "Parado")
            if la is not None and ln is not None:
                d=km(p["lat"],p["lng"],la,ln);o["dist"]=round(d,1);o["eta"]=max(1,round(d/max(avg,15)*60))
        out.append(o)
    return jsonify(out)
@app.get("/api/stops")
def stops():return jsonify(D["stops"].get(str(request.args.get("bus_id")),[]))
@app.post("/api/driver/position")
def pos():
    u=need("motorista")
    if not u:return err("Não autorizado",401)
    j=request.json;v=(j.get("speed") or 0)*3.6;p=POS.setdefault(u["bus_id"],{"h":[]})
    p.update(lat=j["lat"],lng=j["lng"],v=v,ts=time.time());p["h"]=p["h"][-30:]+[v];return jsonify(ok=1)
@app.route("/api/alerts",methods=["GET","POST"])
def alerts():
    if request.method=="GET":
        ids=[int(x) for x in request.args.get("school_ids","").split(",") if x.isdigit()];now=time.time()
        a=[x for x in D["alerts"] if now-x["ts"]<86400 and (not ids or not x["sid"] or x["sid"] in ids)]
        return jsonify([{"id":x["id"],"text":x["text"],"author":x["author"],"school":x["school"],"bus":x["bus"],"ts":x["ts"]} for x in reversed(a)])
    u=need("admin","secretaria")
    if not u:return err("Não autorizado",401)
    j=request.json;t=(j.get("text") or "").strip()
    if not t:return err("Digite o aviso")
    sid=u["school_id"] or int(j.get("school_id") or 0) or None;bid=int(j.get("bus_id") or 0) or None
    b=next((b for b in D["buses"] if b["id"]==bid),None)
    D["alerts"].append({"id":nid(),"text":t,"sid":sid,"school":sch(sid)["name"] if sid else "","bus":b["name"] if b else "","author":"Admin" if u["role"]=="admin" else "Secretaria","ts":time.time()});sv();return jsonify(ok=1)
@app.post("/api/manage/schools")
def add_school():
    if not need("admin"):return err("Só o administrador",403)
    j=request.json
    if not (j.get("name") or "").strip():return err("Preencha o nome da escola")
    D["schools"].append({"id":nid(),"name":j["name"].strip()});sv();return jsonify(ok=1)
@app.post("/api/manage/buses")
def add_bus():
    u=need("admin","secretaria")
    if not u:return err("Não autorizado",401)
    j=request.json;sid=u["school_id"] or int(j.get("school_id") or 0)
    if not sch(sid) or not (j.get("name") or "").strip():return err("Informe escola e nome")
    D["buses"].append({"id":nid(),"name":j["name"].strip(),"school_id":sid});sv();return jsonify(ok=1)
@app.post("/api/manage/stops")
def save_stops():
    u=need("admin","secretaria")
    if not u:return err("Não autorizado",401)
    j=request.json;b=next((b for b in D["buses"] if b["id"]==int(j.get("bus_id") or 0)),None)
    if not b or (u["school_id"] and b["school_id"]!=u["school_id"]):return err("Ônibus inválido")
    D["stops"][str(b["id"])]=[{"name":s["name"],"lat":s["lat"],"lng":s["lng"]} for s in j.get("stops",[])];sv();return jsonify(ok=1)
@app.post("/api/support")
def support():
    m=(request.json.get("message") or "").strip()
    if not m:return err("Escreva a mensagem")
    D["support"].append({"name":request.json.get("name","?"),"message":m});sv();return jsonify(ok=1)
@app.get("/api/manage/support")
def sup_inbox():
    if not need("admin"):return err("Só o administrador",403)
    return jsonify(list(reversed(D["support"])))
if __name__=="__main__":app.run(host="0.0.0.0",port=int(os.getenv("PORT",5000)))
