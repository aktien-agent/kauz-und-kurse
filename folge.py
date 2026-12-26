"""Ein Befehl für eine Folge: folge.py folgen/DATEI.json  -> ausgabe/NAME/{video.mp4,titelbild.jpg,beitrag.json}
Bricht mit Fehlercode ab, sobald eine Prüfung scheitert. Dann darf nichts veröffentlicht werden."""
import sys,json,subprocess as sp,pathlib,shutil,datetime as dt
import pruefen
W=pathlib.Path(__file__).parent; f=pathlib.Path(sys.argv[1]).resolve(); heute=dt.date.fromisoformat(sys.argv[2]) if len(sys.argv)>2 else None
def stopp(x): print("STOPP:",x); sys.exit(1)
F=json.load(open(f)); E=pruefen.pruefe(F,heute)
if E: stopp("\n  ".join(E))
B=W/"bau"/f.stem; shutil.rmtree(B,ignore_errors=True); B.mkdir(parents=True); shutil.copy(f,B/"folge.json")
if sp.run([sys.executable,W/"sprecher.py",f,B],stderr=open(B/"sprecher.log","w")).returncode: stopp("Sprachausgabe fehlgeschlagen, siehe sprecher.log")
R=json.load(open(B/"ton-bericht.json"))
if not 61.5<=R["dauer"]<=95: stopp(f"Länge {R['dauer']} s liegt nicht zwischen 61,5 und 95 s (TikTok vergütet erst ab 1 Minute)")
if R["schwach"]: stopp("undeutlich gesprochen: "+json.dumps(R["schwach"],ensure_ascii=False))
if sp.run(["node",W/"bild.js",B]).returncode: stopp("Bildausgabe fehlgeschlagen")
A=W/"ausgabe"/f.stem; A.mkdir(parents=True,exist_ok=True); V=A/"video.mp4"
sp.run(["ffmpeg","-y","-loglevel","error","-f","concat","-i",B/"teile.txt","-i",B/"ton.wav","-c:v","copy","-af","loudnorm=I=-14:TP=-1.5:LRA=11","-ar","48000","-c:a","aac","-b:a","192k","-movflags","+faststart","-shortest",V],check=True)
P=json.loads(sp.run(["ffprobe","-v","error","-show_entries","stream=codec_type,width,height,duration","-of","json",V],capture_output=True,text=True,check=True).stdout)["streams"]
v=next(x for x in P if x["codec_type"]=="video"); a=next((x for x in P if x["codec_type"]=="audio"),None)
if (v["width"],v["height"])!=(1080,1920) or not a or abs(float(v["duration"])-float(a["duration"]))>.3 or abs(float(v["duration"])-R["dauer"])>.5: stopp("Videodatei unvollständig")
if sp.run(["ffmpeg","-v","error","-xerror","-i",V,"-f","null","-"]).returncode: stopp("Videodatei defekt")
sp.run(["ffmpeg","-y","-loglevel","error","-ss","0.7","-i",V,"-frames:v","1","-q:v","2",A/"titelbild.jpg"],check=True)
json.dump(dict(titel=F["titel"],text=F["beschreibung"],tags=F["tags"],youtube=dict(type="short",category="NEWS_POLITICS",madeForKids=False,isAiGeneratedContent=True),tiktok=dict(isAigc=True),ton=R),open(A/"beitrag.json","w"),ensure_ascii=False,indent=1)
print("FERTIG",V,json.dumps(R,ensure_ascii=False))
