import json,copy,datetime as dt,unittest,pruefen,spannung
G=json.load(open("folgen/2026-12-26-tagesgeld.json")); H=dt.date(2026,12,26)
class T(unittest.TestCase):
    def fehler(self,aendern):
        F=copy.deepcopy(G); aendern(F); return pruefen.pruefe(F,H)
    def test_gut(self): self.assertEqual(pruefen.pruefe(G,H),[])
    def test_alt(self): self.assertTrue(pruefen.pruefe(G,dt.date(2027,1,5)))
    def test_falsche_zahl(self): self.assertTrue(self.fehler(lambda F:F["saetze"][1][1].update(wert="3,24 %")))
    def test_falsch_gesprochen(self): self.assertTrue(self.fehler(lambda F:F["saetze"][2][1].update(text="um 6,2 Prozent.")))
    def test_ohne_beleg(self): self.assertTrue(self.fehler(lambda F:F["saetze"][2][1].pop("fakt")))
    def test_ohne_zweitquelle(self): self.assertTrue(self.fehler(lambda F:F["fakten"][0].pop("zweitquelle")))
    def test_empfehlung(self): self.assertTrue(self.fehler(lambda F:F["saetze"][-1][0].update(text="Kauft jetzt Aktien!")))
    def test_balken(self): self.assertTrue(self.fehler(lambda F:next(b for x in F["saetze"] for b in x if b["szene"]=="balken")["werte"][0].update(wert=1.0)))
    def test_ki_hinweis(self): self.assertTrue(self.fehler(lambda F:F.update(beschreibung="x")))
Q=json.load(open("folgen/2026-12-26-lang-zinsen.json"))
class Lang(unittest.TestCase):
    def fehler(self,aendern):
        F=copy.deepcopy(Q); aendern(F); return pruefen.pruefe(F,H)
    def block(self,F,szene): return next(b for k in F["kapitel"] for s in k["saetze"] for b in s if b["szene"]==szene)
    def test_gut(self): self.assertEqual(pruefen.pruefe(Q,H),[])
    def test_rechnung_falsch(self): self.assertTrue(self.fehler(lambda F:self.block(F,"rechnung")["posten"][-1].update(betrag="224 €",wert=224)))
    def test_betrag_ungleich_wert(self): self.assertTrue(self.fehler(lambda F:self.block(F,"rechnung")["posten"][0].update(betrag="+260 €")))
    def test_falsche_zahl(self): self.assertTrue(self.fehler(lambda F:self.block(F,"zahl").update(wert="999 €")))
    def test_titelbild_zahl(self): self.assertTrue(self.fehler(lambda F:F["titelbild"].update(zeilen=["Was bleibt?","−77 €"])))
    def test_ohne_abspann(self): self.assertTrue(self.fehler(lambda F:F["kapitel"][-1]["saetze"].pop()))
    def test_zu_wenig_kapitel(self): self.assertTrue(self.fehler(lambda F:F.update(kapitel=F["kapitel"][-2:])))
    def test_lange_szene_im_short(self): self.assertTrue(any("unbekannte Szene" in e for e in pruefen.pruefe({**G,"saetze":[[self.block(Q,"rechnung")]]},H)))
class Spannung(unittest.TestCase):
    def plan(self,*S):
        t=0; L=[]
        for szene,d,extra in S: L.append(dict(szene=szene,start=t,**extra)); t+=d
        return spannung.messe(dict(scenes=L,duration=t))[1]
    def test_gut(self): self.assertEqual(self.plan(("kauz",2,{}),("zahl",3,{}),("symbol",3,{}),("kauz",2,{})),[])
    def test_fruehe_prozentzahl(self): self.assertTrue(any("Prozentzahl" in h for h in self.plan(("symbol",4,{}),("zahl",3,{"wert":"2,24 %"}))))
    def test_frueher_eurobetrag(self): self.assertEqual(self.plan(("symbol",3,{}),("zahl",3,{"wert":"≈ 8 €"})),[])
    def test_schluss_zu_lang(self): self.assertTrue(any("Schlussteil" in h for h in self.plan(("zahl",3,{}),("karte",2,{"titel":"Was heißt das für dein Geld?"}),*[("symbol",3,{})]*4)))
    def test_zu_viel_kauz(self): self.assertEqual(len(self.plan(("zahl",3,{}),*[("kauz",3,{})]*4)),2)
    def test_steht_zu_lange(self): self.assertTrue(any("steht" in h for h in self.plan(("zahl",6,{}),("symbol",2,{}))))
    def test_abspann_darf_stehen(self): self.assertEqual(self.plan(("zahl",3,{}),("kapitel",3,{}),("abspann",15,{})),[])
unittest.main()
