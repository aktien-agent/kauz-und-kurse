import json,copy,datetime as dt,unittest,pruefen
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
unittest.main()
