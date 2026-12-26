"""Prüfstelle: stoppt die Folge bei fehlenden Belegen, Widersprüchen oder heiklen Aussagen."""
import sys,json,re,datetime as dt
SZENEN={"kauz","zahl","balken","linie","symbol","karte","kalender","frage"}
LANG={"rechnung","liste","tabelle","abspann"}
VERBOTEN=r"\b(kauft?|verkauft?|einsteigen|garantiert|risikolos|todsicher|steht fest|muss man haben|kaufempfehlung)\b"
def zahlen(s): return set(re.findall(r"\d+(?:\.\d{3})*(?:,\d+)?",s))
def zahl(s):
    z=re.search(r"[−-]?\d+(?:\.\d{3})*(?:,\d+)?",s); return float(z[0].replace("−","-").replace(".","").replace(",",".")) if z else float("nan")
def pruefe(F,heute=None):
    E=[]; heute=heute or dt.date.today(); fakt={x["id"]:x for x in F.get("fakten",[])}
    lang=F.get("format")=="lang"
    if lang:
        K=F.get("kapitel",[]); F=dict(F,saetze=[s for k in K for s in k["saetze"]]+([[dict(F["titelbild"],text="",szene="karte")]] if F.get("titelbild") else []))
        if sum(bool(k.get("titel")) for k in K)<3: E.append("Langes Video braucht mindestens drei Kapitel")
        if any(re.search(r"\d",k.get("titel") or "") for k in K): E.append("Kapiteltitel bitte ohne Zahlen (sie hätten keinen Beleg)")
        if not F.get("titelbild"): E.append("Titelbild fehlt")
        if not F["saetze"] or not any(b.get("szene")=="abspann" for b in K[-1]["saetze"][-1]): E.append("Langes Video muss mit der Szene abspann enden")
    for k in ("titel","beschreibung","tags","datum","saetze","fakten"):
        if not F.get(k): E.append(f"Feld fehlt: {k}")
    if len(F.get("titel",""))>100: E.append("Titel länger als 100 Zeichen")
    try:
        if abs((heute-dt.date.fromisoformat(F["datum"])).days)>2: E.append(f"Folge ist nicht aktuell: {F['datum']}")
    except Exception: E.append("datum muss JJJJ-MM-TT sein")
    for i,x in fakt.items():
        if not str(x.get("url","")).startswith("https://"): E.append(f"Fakt {i}: Quelle ohne https-Link")
        if len(x.get("quelle",""))>40: E.append(f"Fakt {i}: Quellenname länger als 40 Zeichen, überdeckt sonst den KI-Hinweis")
        if not x.get("stand"): E.append(f"Fakt {i}: Stand fehlt")
        if x.get("kernzahl") and not x.get("zweitquelle") and not x.get("amtlich"): E.append(f"Fakt {i}: Kernzahl braucht Zweitquelle oder amtliche Quelle")
    for n,satz in enumerate(F.get("saetze",[]),1):
        for b in satz:
            if b.get("szene") not in (SZENEN|LANG if lang else SZENEN): E.append(f"Satz {n}: unbekannte Szene {b.get('szene')}")
            t=re.sub(r"\|\S+","",b.get("text",""))
            balken=[w for w in (b.get("werte") or []) if isinstance(w,dict)]
            zeig=" ".join([t]+[json.dumps(b[k],ensure_ascii=False) for k in ("wert","label","titel","zeilen","tag","punkte") if k in b]+[w.get("label","")+" "+w.get("text","") for w in balken]+[q["text"]+" "+q["betrag"] for q in b.get("posten",[])])
            P=b.get("posten",[])
            for q in P:
                if abs(zahl(q["betrag"])-q["wert"])>1e-9: E.append(f"Satz {n}: Betrag und Wert verschieden: {q}")
            if P and (not P[-1].get("ergebnis") or abs(sum(q["wert"] for q in P[:-1])-P[-1]["wert"])>1e-9): E.append(f"Satz {n}: Rechnung geht nicht auf")
            for w in balken:
                if not abs(zahl(w.get("text",""))-w["wert"])<=1e-9: E.append(f"Satz {n}: Balkenhöhe passt nicht zur Beschriftung: {w}")
            if re.search(VERBOTEN,t,re.I): E.append(f"Satz {n}: klingt nach Empfehlung oder Garantie: {t}")
            if "szene" in b and b["szene"]=="linie" and not b.get("symbolisch") and not b.get("fakt"): E.append(f"Satz {n}: Kurve braucht Fakt oder symbolisch")
            z=zahlen(zeig)
            if z:
                ids=b.get("fakt",[]); ids=[ids] if isinstance(ids,str) else ids
                if not ids: E.append(f"Satz {n}: Zahl ohne Beleg: {sorted(z)}"); continue
                ok=set()
                for i in ids:
                    if i not in fakt: E.append(f"Satz {n}: Fakt {i} gibt es nicht"); continue
                    ok|=zahlen(json.dumps(fakt[i],ensure_ascii=False).replace("https",""))
                if z-ok: E.append(f"Satz {n}: Zahl steht in keinem Beleg: {sorted(z-ok)}")
    if "KI" not in F.get("beschreibung",""): E.append("Beschreibung ohne KI-Hinweis")
    if "keine Anlageberatung" not in F.get("beschreibung",""): E.append("Beschreibung ohne Hinweis 'keine Anlageberatung'")
    return E
if __name__=="__main__":
    E=pruefe(json.load(open(sys.argv[1])),dt.date.fromisoformat(sys.argv[2]) if len(sys.argv)>2 else None)
    print("\n".join("STOPP: "+e for e in E) or "Prüfung bestanden"); sys.exit(bool(E))
