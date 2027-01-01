"""Spannungsprüfung: misst am Zeitplan, wo Zuschauer vermutlich wegklicken. Hinweise, kein STOPP.
Aufruf: spannung.py bau/NAME   Richtwerte sind eigene Startwerte und werden mit echten Zuschauerzahlen nachgestellt (README, „Spannung“)."""
import sys,json,re
FAKTEN={"zahl","balken","linie","rechnung","tabelle"}
def messe(Z):
    S=Z["scenes"]; T=[s["start"] for s in S]+[Z["duration"]]; d=[b-a for a,b in zip(T,T[1:])]
    lang="kapitel" in {s["szene"] for s in S}
    def konkret(s): return s["szene"] in FAKTEN or bool(re.search(r"\d",str(s.get("titel") or "")+json.dumps(s.get("zeilen") or "")))
    i=next((k for k,s in enumerate(S) if konkret(s)),None)
    folge=m=0
    for s in S:
        folge=folge+1 if s["szene"]=="kauz" else 0; m=max(m,folge)
    L=max(x for x,s in zip(d,S) if s["szene"]!="abspann")   # der Abspann steht absichtlich lange (YouTube-Endcard)
    M=dict(erste_zahl=round(T[i],1) if i is not None else None,kauz_anteil=round(sum(x for x,s in zip(d,S) if s["szene"]=="kauz")/T[-1],2),
        laengste=round(L,1),laengste_bei=round(T[d.index(L)],1),kauz_am_stueck=m,dauer=round(T[-1],1))
    H=[]
    pz=[round(t,1) for t,s in zip(T,S) if t<10 and "%" in str(s.get("wert") or "")+json.dumps(s.get("werte") or "")]
    if pz and not lang: H.append(f"Prozentzahl schon bei {pz} s, Ziel: in den ersten 10 s lieber Euro und Alltag")
    w=next((t for t,s in zip(T,S) if str(s.get("titel") or "").startswith("Was heißt das für dein Geld")),None)
    M["schluss"]=round(T[-1]-w,1) if w is not None and not lang else None
    if M["schluss"] and M["schluss"]>12: H.append(f"Schlussteil ab „Was heißt das für dein Geld?“ dauert {M['schluss']} s, Ziel: höchstens 12 s")
    if M["kauz_anteil"]>.4: H.append(f"Kauz allein im Bild: {M['kauz_anteil']:.0%} der Zeit, Ziel: höchstens 40 %")
    if M["laengste"]>(5 if lang else 4): H.append(f"Ein Bild steht {M['laengste']} s (bei {M['laengste_bei']} s), Ziel: höchstens {5 if lang else 4} s")
    if M["kauz_am_stueck"]>3: H.append(f"{M['kauz_am_stueck']} Kauz-Bilder nacheinander, Ziel: höchstens 3")
    return M,H
if __name__=="__main__":
    M,H=messe(json.load(open(sys.argv[1].rstrip("/")+"/zeitplan.json")))
    print(json.dumps(M,ensure_ascii=False)); print("\n".join("SPANNUNG: "+h for h in H) or "Spannung in Ordnung")
