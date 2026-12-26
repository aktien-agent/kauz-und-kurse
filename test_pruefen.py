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
unittest.main()
