"""Test otworu gwintowanego w prawdziwym FreeCAD.

Uruchom w konsoli Pythona FreeCAD:
    exec(open(r"<ścieżka do Mod>/ThreadStudio/testy/test_otwor_freecad.py", encoding="utf-8").read())
Tworzy osobny dokument „TestOtworu”; nie dotyka Twoich plików.
"""
import FreeCAD as App
import Part
from threadstudio_otwor_wymiary import ParametryOtworu as P, DNA
from threadstudio_wskazanie import Wskazanie, ze_szkicu, uklad, stanowiska
from threadstudio_otwor import utworz_otwor, zapisz_otwor, parametry

V = App.Vector
wyniki = []


def sprawdz(nazwa, warunek, szczegoly=""):
    wyniki.append((nazwa, bool(warunek)))
    print(("OK    " if warunek else "BŁĄD  ") + nazwa + (f" · {szczegoly}" if szczegoly else ""))


def plytka(doc, nazwa, grubosc=10.0):
    body = doc.addObject("PartDesign::Body", nazwa)
    pudlo = body.newObject("PartDesign::AdditiveBox", "Plytka")
    pudlo.Length, pudlo.Width, pudlo.Height = 40, 40, grubosc
    doc.recompute()
    return body, pudlo


def szkic_z_okregami(doc, body, srodki, srednica, z=10.0):
    szkic = body.newObject("Sketcher::SketchObject", "Okregi")
    szkic.MapMode = "Deactivated"
    szkic.Placement = App.Placement(V(0, 0, z), App.Rotation())
    for x, y in srodki:
        szkic.addGeometry(Part.Circle(V(x, y, 0), V(0, 0, 1), srednica / 2), False)
    doc.recompute()
    return szkic


def otwor_ze_szkicu(doc):
    body, pudlo = plytka(doc, "Szkic")
    szkic = szkic_z_okregami(doc, body, [(10, 10), (30, 10)], 5.0)
    wsk = ze_szkicu(szkic, [])
    sprawdz("szkic: dwa okręgi Ø5", len(stanowiska(pudlo.Shape, wsk)) == 2 and wsk.srednica_mm == 5.0)
    przed = pudlo.Shape.Volume
    obj = utworz_otwor(wsk, P(rozmiar="M5", dlugosc_mm=6, glebokosc_mm=8))
    sprawdz("M5 nieprzelotowy ze szkicu", obj.Shape.isValid() and obj.Shape.Volume < przed,
            f"ubytek {przed - obj.Shape.Volume:.2f} mm³")
    sprawdz("Tip na otworze", body.Tip == obj)
    szkic.movePoint(0, 3, V(15, 20, 0))
    doc.recompute()
    srodki = sorted(round(s.punkt.x, 3) for s in stanowiska(pudlo.Shape, ze_szkicu(szkic, [])))
    sprawdz("otwór podąża za okręgiem", "Invalid" not in obj.State and srodki == [15.0, 30.0], str(srodki))


def otwor_z_punktu(doc):
    body, pudlo = plytka(doc, "Punkt")
    wsk = Wskazanie(body, pudlo, polozenia=(uklad(V(20, 20, 10), V(0, 0, -1)),))
    obj = utworz_otwor(wsk, P(rozmiar="M6", typ="Przelotowy"))
    sprawdz("M6 przelotowy z punktu", obj.Shape.isValid() and obj.Shape.Volume < pudlo.Shape.Volume)
    zapisz_otwor(obj, parametry(obj), 5.0, -3.0)
    st = stanowiska(pudlo.Shape, Wskazanie(body, pudlo, polozenia=tuple(obj.Polozenia)), 5.0, -3.0)[0]
    sprawdz("korekta U/V", (st.punkt - V(25, 17, 10)).Length < 1e-6, str(st.punkt))
    zapisz_otwor(obj, P(rozmiar="M8", typ="Nieprzelotowy", dlugosc_mm=6, glebokosc_mm=8,
                        podciecie=True, szerokosc_podciecia_mm=1), 5.0, -3.0)
    sprawdz("zmiana na M8 z podcięciem", obj.Shape.isValid() and obj.Rozmiar == "M8")


def otwory_z_wielu_punktow(doc):
    body, pudlo = plytka(doc, "Punkty")
    punkty = (uklad(V(8, 8, 10), V(0, 0, -1)), uklad(V(32, 8, 10), V(0, 0, -1)),
              uklad(V(20, 0, 5), V(0, 1, 0)))
    obj = utworz_otwor(Wskazanie(body, pudlo, polozenia=punkty), P(rozmiar="M4", dlugosc_mm=5, glebokosc_mm=7))
    sprawdz("trzy otwory M4, w tym z boku", obj.Shape.isValid() and len(obj.Polozenia) == 3)


def otwor_pod_gwintownik(doc):
    body, pudlo = plytka(doc, "Gwintownik")
    wsk = Wskazanie(body, pudlo, polozenia=(uklad(V(20, 20, 10), V(0, 0, -1)),))
    obj = utworz_otwor(wsk, P(rozmiar="M6", model="Pod gwintownik", dno=DNA[1], glebokosc_mm=8, dlugosc_mm=6))
    oczekiwany = 3.14159265 * 2.5 ** 2 * 8
    ubytek = pudlo.Shape.Volume - obj.Shape.Volume
    # Faza 6,3 mm dokłada niewiele ponad walec Ø5 × 8.
    sprawdz("pod gwintownik Ø5 × 8", oczekiwany < ubytek < oczekiwany + 10, f"{ubytek:.2f} mm³")


def nowe_modele(doc):
    for nazwa, p in (("FDM", P(rozmiar="M5", model="Ze zwojami FDM", typ="Przelotowy")),
                     ("Wkładka", P(rozmiar="M3", model="Wkładka termiczna", glebokosc_mm=6.7)),
                     ("Nakrętka", P(rozmiar="M4", model="Gniazdo nakrętki", typ="Przelotowy")),
                     ("Wkręt", P(rozmiar="M3", model="Pod wkręt w tworzywo", glebokosc_mm=8))):
        body, pudlo = plytka(doc, nazwa)
        wsk = Wskazanie(body, pudlo, polozenia=(uklad(V(20, 20, 10), V(0, 0, -1)),))
        obj = utworz_otwor(wsk, p)
        sprawdz(f"model {p.model} {p.rozmiar}", obj.Shape.isValid() and obj.Shape.Volume < pudlo.Shape.Volume)


def nowe_rodziny(doc):
    """Otwór przelotowy z każdej rodziny uogólnionej w płytce 10 mm."""
    for rodzina, rozmiar in (("UNC", "1/4″-20 UNC"), ("UNF", "3/8″-24 UNF"), ("UN", "JIC -4 7/16″-20 UNF"),
                             ("BSW", "1/4″ BSW"), ("BSF", "3/8″ BSF"), ("BA", "2BA"),
                             ("S", "S10x2"), ("Rd", "Rd10x1/10"), ("Kw", "Kw10x2")):
        body, pudlo = plytka(doc, "R_" + rodzina)
        wsk = Wskazanie(body, pudlo, polozenia=(uklad(V(20, 20, 10), V(0, 0, -1)),))
        obj = utworz_otwor(wsk, P(rodzina=rodzina, rozmiar=rozmiar, typ="Przelotowy", faza=False))
        sprawdz(f"rodzina {rodzina} {rozmiar}", obj.Shape.isValid() and obj.Shape.Volume < pudlo.Shape.Volume)


def szyk_kolowy(doc):
    """Otwór powielony Szykiem kołowym Part Design w kołnierzu Ø80."""
    body = doc.addObject("PartDesign::Body", "Kolnierz")
    walec = body.newObject("PartDesign::AdditiveCylinder", "Kolnierz")
    walec.Radius, walec.Height = 40, 10
    doc.recompute()
    wsk = Wskazanie(body, walec, polozenia=(uklad(V(25, 3, 10), V(0, 0, -1)),))
    obj = utworz_otwor(wsk, P(rozmiar="M6", typ="Przelotowy"))
    sprawdz("otwór jest cechą odejmowaną z narzędziem",
            obj.TypeId == "PartDesign::FeatureSubtractivePython" and not obj.AddSubShape.isNull())
    jeden = walec.Shape.Volume - obj.Shape.Volume
    szyk = body.newObject("PartDesign::PolarPattern", "SzykOtworow")
    szyk.Originals = [obj]
    os_z = next(f for f in body.Origin.OriginFeatures if getattr(f, "Role", "") == "Z_Axis")
    szyk.Axis = (os_z, [""])
    szyk.Occurrences = 4
    doc.recompute()
    ubytek = walec.Shape.Volume - szyk.Shape.Volume
    sprawdz("szyk kołowy ×4", "Invalid" not in szyk.State and abs(ubytek - 4 * jeden) < 0.01 * jeden,
            f"ubytek {ubytek:.1f} / oczekiwany {4 * jeden:.1f} mm³")


def uruchom():
    doc = App.newDocument("TestOtworu")
    for test in (otwor_ze_szkicu, otwor_z_punktu, otwory_z_wielu_punktow, otwor_pod_gwintownik, nowe_modele, nowe_rodziny, szyk_kolowy):
        try:
            test(doc)
        except Exception as blad:
            sprawdz(test.__name__, False, repr(blad))
    bledy = [n for n, ok in wyniki if not ok]
    print(f"\nThread Studio · otwór: {len(wyniki) - len(bledy)}/{len(wyniki)} OK")
    return not bledy


uruchom()
