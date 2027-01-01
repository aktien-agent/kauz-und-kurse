"""Ein Befehl für eine Folge: folge.py folgen/DATEI.json  -> ausgabe/NAME/{video.mp4,titelbild.jpg,beitrag.json}
Bricht mit Fehlercode ab, sobald eine Prüfung scheitert. Dann darf nichts veröffentlicht werden."""
import sys,json,subprocess as sp,pathlib,shutil,datetime as dt
import pruefen,spannung
W=pathlib.Path(__file__).parent; f=pathlib.Path(sys.argv[1]).resolve(); heute=dt.date.fromisoformat(sys.argv[2]) if len(sys.argv)>2 else None
def stopp(x): print("STOPP:",x); sys.exit(1)
F=json.load(open(f)); E=pruefen.pruefe(F,heute)
if E: stopp("\n  ".join(E))
B=W/"bau"/f.stem; shutil.rmtree(B,ignore_errors=True); B.mkdir(parents=True); shutil.copy(f,B/"folge.json")
if sp.run([sys.executable,W/"sprecher.py",f,B],stderr=open(B/"sprecher.log","w")).returncode: stopp("Sprachausgabe fehlgeschlagen, siehe sprecher.log")
R=json.load(open(B/"ton-bericht.json"))
lang=F.get("format")=="lang"; lo,hi=(180,900) if lang else (40,95)
if not lo<=R["dauer"]<=hi: stopp(f"Länge {R['dauer']} s liegt nicht zwischen {lo} und {hi} s")
Z=json.load(open(B/"zeitplan.json"))
if lang:   # YouTube-Kapitel: beginnen bei 0:00, mindestens drei, jedes mindestens 10 Sekunden
    M=[(0,"Worum es geht")]+[(s["start"],s["titel"]) for s in Z["scenes"] if s["szene"]=="kapitel"]
    if any(b[0]-a[0]<10 for a,b in zip(M,M[1:]+[(Z["duration"],"")])): stopp("Ein Kapitel ist kürzer als 10 Sekunden")
    KAP="\n".join(f"{int(t)//60}:{int(t)%60:02d} {n}" for t,n in M)
    if "{KAPITEL}" not in F["beschreibung"]: stopp("Beschreibung ohne Platzhalter {KAPITEL}")
    F["beschreibung"]=F["beschreibung"].replace("{KAPITEL}",KAP)
if R["schwach"]: stopp("undeutlich gesprochen: "+json.dumps(R["schwach"],ensure_ascii=False))
if sp.run(["node",W/"bild.js",B]).returncode: stopp("Bildausgabe fehlgeschlagen")
A=W/"ausgabe"/f.stem; A.mkdir(parents=True,exist_ok=True); V=A/"video.mp4"
sp.run(["ffmpeg","-y","-loglevel","error","-f","concat","-i",B/"teile.txt","-i",B/"ton.wav","-c:v","copy","-af","loudnorm=I=-14:TP=-1.5:LRA=11","-ar","48000","-c:a","aac","-b:a","192k","-movflags","+faststart","-shortest",V],check=True)
P=json.loads(sp.run(["ffprobe","-v","error","-show_entries","stream=codec_type,width,height,duration","-of","json",V],capture_output=True,text=True,check=True).stdout)["streams"]
v=next(x for x in P if x["codec_type"]=="video"); a=next((x for x in P if x["codec_type"]=="audio"),None)
if (v["width"],v["height"])!=((1920,1080) if lang else (1080,1920)) or not a or abs(float(v["duration"])-float(a["duration"]))>.3 or abs(float(v["duration"])-R["dauer"])>.5: stopp("Videodatei unvollständig")
if sp.run(["ffmpeg","-v","error","-xerror","-i",V,"-f","null","-"]).returncode: stopp("Videodatei defekt")
if lang:
    sp.run(["node",W/"bild.js",B,"--titelbild"],check=True); shutil.copy(B/"titelbild.jpg",A/"titelbild.jpg")
else: sp.run(["ffmpeg","-y","-loglevel","error","-ss","0.7","-i",V,"-frames:v","1","-q:v","2",A/"titelbild.jpg"],check=True)
json.dump(dict(titel=F["titel"],text=F["beschreibung"],tags=F["tags"],youtube=dict(type="video" if lang else "short",category="NEWS_POLITICS",madeForKids=False,isAiGeneratedContent=True),ton=R),open(A/"beitrag.json","w"),ensure_ascii=False,indent=1)
SM,SH=spannung.messe(Z); print("\n".join("SPANNUNG: "+h for h in SH) or "Spannung in Ordnung")
print("FERTIG",V,json.dumps(R,ensure_ascii=False))
