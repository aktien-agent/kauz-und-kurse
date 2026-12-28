"""Skript -> Sprachspur, Zeitplan, Verständlichkeitsprüfung. Aufruf: sprecher.py folge.json ausgabeordner"""
import sys,json,re,wave,multiprocessing as mp,zlib,difflib,pathlib,numpy as np,sherpa_onnx as so
from num2words import num2words
W=pathlib.Path(__file__).parent; SR=44100; SID=5; TEMPO=1.07   # SID 5 = M1, "Stimme 2"
def wort(tok):
    """'2,6' -> 'zwei Komma sechs'. Eigene Aussprache: 'DAX|Dax', Leerzeichen als _"""
    if "|" in tok: a,b=tok.split("|"); return a.replace("_","\u00a0"),b.replace("_"," ")
    m=re.fullmatch(r"([−-]?)(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?([.,?!:]?)",tok)
    if m and not(m[4]=="." and not m[3] and "." not in m[2] and len(m[2])<3):
        s=num2words(int(m[2].replace(".","")),lang="de")
        if m[3]: s+=" Komma "+" ".join(num2words(int(z),lang="de") for z in m[3])
        return tok,("minus " if m[1] else "")+s+m[4]
    return tok,{"DAX":"Dax","EZB":"E Zett Be","USA":"U S A","S&P":"Ess und Pi"}.get(tok,tok)
def tts(threads=1):
    d=str(next((W/"modelle").glob("sherpa-onnx-supertonic*")))+"/"
    return so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(supertonic=so.OfflineTtsSupertonicModelConfig(duration_predictor=d+"duration_predictor.int8.onnx",text_encoder=d+"text_encoder.int8.onnx",vector_estimator=d+"vector_estimator.int8.onnx",vocoder=d+"vocoder.int8.onnx",tts_json=d+"tts.json",unicode_indexer=d+"unicode_indexer.bin",voice_style=d+"voice.bin"),num_threads=threads,provider="cpu")))
def _start(was,tempo):
    global MOTOR,TP; TP=tempo
    if was=="tts": MOTOR=tts()
    else: p=str(W/"modelle/sherpa-onnx-whisper-small/small-"); MOTOR=so.OfflineRecognizer.from_whisper(encoder=p+"encoder.int8.onnx",decoder=p+"decoder.int8.onnx",tokens=p+"tokens.txt",language="de",num_threads=1)
def _sprich(t):
    g=so.GenerationConfig(); g.sid=SID; g.num_steps=16; g.speed=TP; g.extra["lang"]="de"
    a=np.array(MOTOR.generate(t,g).samples,np.float32); a/=np.abs(a).max()+1e-6; i=np.where(np.abs(a)>.02)[0]
    a=a[max(0,i[0]-600):i[-1]+2200]; a[-1500:]*=np.linspace(1,0,1500); return a*.16/np.sqrt(np.mean(a[np.abs(a)>.03]**2))
def _hoer(G):
    x=MOTOR.create_stream(); x.accept_waveform(SR,np.concatenate([np.concatenate([a,np.zeros(SR//5,np.float32)]) for _,a in G])); MOTOR.decode_stream(x); return x.result.text
def pool(was,tempo=1): return mp.get_context("spawn").Pool(min(4,mp.cpu_count()),_start,(was,tempo))
def main(f,out):
    F=json.load(open(f)); out=pathlib.Path(out); out.mkdir(parents=True,exist_ok=True)
    buf=[np.zeros(int(.06*SR),np.float32)]; n=len(buf[0]); shots=[]; stuecke=[]; laut=[]; lang=F.get("format")=="lang"
    # Kurzvideo: saetze. Langes Video: kapitel mit je saetze, dazwischen eine Kapiteltafel mit Musik
    teile=[(i,k.get("titel"),s) for i,k in enumerate(F["kapitel"]) for s in [None]*bool(k.get("titel"))+k["saetze"]] if lang else [(0,None,s) for s in F["saetze"]]
    zerlege=lambda satz:[(k,)+wort(p) for k,b in enumerate(satz) for p in b["text"].split()]
    texte=list(dict.fromkeys(" ".join(q[2] for q in zerlege(s)) for _,_,s in teile if s))
    with pool("tts",F.get("tempo",TEMPO)) as P: ton_je=dict(zip(texte,P.map(_sprich,texte,chunksize=1)))
    def pause(sek): nonlocal n; x=np.zeros(int(sek*SR),np.float32); laut.append((n/SR,n/SR+sek)); buf.append(x); n+=len(x)
    nr=0
    for ki,ktitel,satz in teile:
        if satz is None: nr+=1; shots.append(dict(szene="kapitel",titel=ktitel,nr=nr,start=max(0,n/SR-.02),words=[])); pause(1.9); continue
        seg=zerlege(satz); sp=" ".join(q[2] for q in seg); a=ton_je[sp]; stuecke.append((sp,a))
        w=np.array([len(q[2])+1.2+(3 if q[2][-1] in ",.?:!" else 0) for q in seg],float); w[-1]-=3; c=np.concatenate([[0],np.cumsum(w)])/w.sum()*len(a)/SR
        for i,q in enumerate(seg):
            if i==0 or q[0]!=seg[i-1][0]: shots.append(dict(satz[q[0]],start=max(0,n/SR+c[i]-.05) if shots else 0,words=[]))
            shots[-1]["words"].append(dict(t=q[1],s=n/SR+c[i],e=n/SR+c[i+1]))
        gap=np.zeros(int((.2 if lang else .09)*SR),np.float32); buf+=[a,gap]; n+=len(a)+len(gap)
    if lang and shots[-1]["szene"]=="abspann": pause(max(0,14-(n/SR-shots[-1]["start"])))   # Platz für die YouTube-Endkarte
    buf.append(np.zeros(int(.7*SR),np.float32)); v=np.concatenate(buf); N=len(v); D=N/SR
    for a,b in zip(shots,shots[1:]): a["end"]=b["start"]
    shots[-1]["end"]=D
    env=[float(np.sqrt(np.mean(v[int(k*SR/30):int((k+1)*SR/30)+1]**2)+1e-12)) for k in range(int(D*30)+1)]; mx=np.percentile(env,95)
    rng=np.random.default_rng(3); bed=np.zeros(N,np.float32); fx=np.zeros(N,np.float32)
    def add(b,at,x): i=int(at*SR); x=x[:max(0,len(b)-i)]; b[i:i+len(x)]+=x
    def pl(h,l=.45): t=np.arange(int(l*SR))/SR; return (np.sin(2*np.pi*h*t)+.35*np.sin(4*np.pi*h*t)+.12*np.sin(6*np.pi*h*t))*np.exp(-t*9)*np.minimum(1,t*300)
    # Eigene Begleitung je Folge: Tonart, Tempo, Akkordfolge und Muster hängen am Dateinamen
    z=np.random.default_rng(zlib.crc32(pathlib.Path(f).stem.encode())); beat=60/int(z.integers(92,113)); ton=2**(int(z.integers(-4,5))/12)
    folge=[[0,3,5,4],[5,3,0,4],[0,5,3,4],[5,4,3,4],[0,4,5,3],[3,0,4,5]][int(z.integers(6))]; stufe={0:(0,4,7),3:(5,9,12),4:(7,11,14),5:(9,12,16)}
    muster=[[1,2],[2,1,1,2],[1,2,2,1],[0,1,2,1]][int(z.integers(4))]; ho=lambda n:130.8*ton*2**(n/12)
    grenzen=[s["start"] for s in shots if s["szene"]=="kapitel"]; ki=0; alle=[[0,3,5,4],[5,3,0,4],[0,5,3,4],[5,4,3,4],[0,4,5,3],[3,0,4,5]]
    for b in range(int(D/beat)+1):
        while ki<len(grenzen) and b*beat>=grenzen[ki]: ki+=1; folge=alle[int(z.integers(6))]; muster=[[1,2],[2,1,1,2],[1,2,2,1],[0,1,2,1]][int(z.integers(4))]
        k=stufe[folge[(b//4)%4]]; add(bed,b*beat,.5*pl(ho(k[0]),.6)); add(bed,(b+.5)*beat,.3*pl(ho(k[muster[b%len(muster)]]+24)))
    def wisch(): l=int(.24*SR); return np.convolve(rng.standard_normal(l),np.ones(14)/14,"same")*np.sin(np.linspace(0,np.pi,l))**2
    for s in shots[1:]: add(fx,max(0,s["start"]-.1),.11*wisch())
    pegel=np.full(N,.04,np.float32)
    for a,b in laut: pegel[int(a*SR):int(b*SR)]=.13
    pegel=np.convolve(pegel[::441],np.ones(30)/30,"same").repeat(441)[:N]; bed=bed[:N]*np.pad(pegel,(0,N-len(pegel)),"edge")
    if lang: bed[-2*SR:]*=np.linspace(1,0,2*SR)
    mix=v+bed+.6*fx; mix/=np.abs(mix).max()/.9
    w=wave.open(str(out/"ton.wav"),"wb"); w.setparams((1,2,SR,0,"NONE","")); w.writeframes((mix*32767).astype(np.int16).tobytes()); w.close()
    json.dump(dict(duration=D,format=F.get("format","kurz"),farbstart=zlib.crc32(pathlib.Path(f).stem.encode())%5,scenes=shots,env=[round(min(1,e/mx),2) for e in env]),open(out/"zeitplan.json","w"),ensure_ascii=False)
    # Verständlichkeit: Spracherkennung hört jeden Satz gegen
    norm=lambda s:re.sub(r"[^a-zäöüß0-9]","",re.sub(r"\d+(?:\.\d{3})*(?:,\d+)?",lambda m:wort(m[0])[1],s.replace("%"," Prozent").replace("$"," Dollar").replace("€"," Euro")).lower())
    schwach=[]; alles=[]
    grp=[stuecke[i:i+4] for i in range(0,len(stuecke),4)]
    with pool("hoeren") as P: gehoert=P.map(_hoer,grp,chunksize=1)
    for G,ist in zip(grp,gehoert):
        soll=" ".join(s for s,_ in G); q=difflib.SequenceMatcher(None,norm(soll),norm(ist),autojunk=False).ratio(); alles.append(q)
        if q<.85: schwach.append(dict(soll=soll,gehoert=ist,wert=round(q,2)))
    b=dict(dauer=round(D,1),einstellungen=len(shots),schnitte_pro_min=round((len(shots)-1)/D*60,1),verstaendlichkeit=round(float(np.mean(alles)),2),schwach=schwach)
    json.dump(b,open(out/"ton-bericht.json","w"),ensure_ascii=False,indent=1); print(json.dumps(b,ensure_ascii=False))
if __name__=="__main__": main(*sys.argv[1:3])
