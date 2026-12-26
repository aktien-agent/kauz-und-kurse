"""Prüfstelle: stoppt die Folge bei fehlenden Belegen, Widersprüchen oder heiklen Aussagen."""
import sys,json,re,datetime as dt
SZENEN={"kauz","zahl","balken","linie","symbol","karte","kalender","frage"}
VERBOTEN=r"\b(kauft?|verkauft?|einsteigen|garantiert|risikolos|todsicher|steht fest|muss man haben|kaufempfehlung)\b"
def zahlen(s): return set(re.findall(r"\d+(?:\.\d{3})*(?:,\d+)?",s))
def pruefe(F,heute=None):
    E=[]; heute=heute or dt.date.today(); fakt={x["id"]:x for x in F.get("fakten",[])}
    for k in ("titel","beschreibung","tags","datum","saetze","fakten"):
        if not F.get(k): E.append(f"Feld fehlt: {k}")
    if len(F.get("titel",""))>100: E.append("Titel länger als 100 Zeichen")
    try:
        if abs((heute-dt.date.fromisoformat(F["datum"])).days)>2: E.append(f"Folge ist nicht aktuell: {F['datum']}")
    except Exception: E.append("datum muss JJJJ-MM-TT sein")
    for i,x in fakt.items():
        if not str(x.get("url","")).startswith("https://"): E.append(f"Fakt {i}: Quelle ohne https-Link")
        if not x.get("stand"): E.append(f"Fakt {i}: Stand fehlt")
        if x.get("kernzahl") and not x.get("zweitquelle") and not x.get("amtlich"): E.append(f"Fakt {i}: Kernzahl braucht Zweitquelle oder amtliche Quelle")
    for n,satz in enumerate(F.get("saetze",[]),1):
        for b in satz:
            if b.get("szene") not in SZENEN: E.append(f"Satz {n}: unbekannte Szene {b.get('szene')}")
            t=re.sub(r"\|\S+","",b.get("text",""))
            balken=[w for w in (b.get("werte") or []) if isinstance(w,dict)]
            zeig=" ".join([t]+[json.dumps(b[k],ensure_ascii=False) for k in ("wert","label","titel","zeilen","tag") if k in b]+[w.get("label","")+" "+w.get("text","") for w in balken])
            for w in balken:
                z=re.search(r"[−-]?\d+(?:\.\d{3})*(?:,\d+)?",w.get("text",""))
                if not z or abs(float(z[0].replace("−","-").replace(".","").replace(",","."))-w["wert"])>1e-9: E.append(f"Satz {n}: Balkenhöhe passt nicht zur Beschriftung: {w}")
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
