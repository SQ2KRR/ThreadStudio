"""Otwór gwintowany jako cecha Part Design: wiercenie, faza, podcięcie, zwoje.

Narzędzia budujemy w układzie lokalnym otworu (początek na czole, +Z w głąb)
i ustawiamy w każdym stanowisku. Usuwamy wyłącznie materiał.

Cecha jest odejmowana (FeatureSubtractivePython): AddSubShape niesie narzędzie,
które Szyk kołowy, Szyk liniowy, Odbicie i Transformacja wielokrotna powielają.
"""
import math
import FreeCAD as App
import Part
from threadstudio_body import sprawdz_body
from threadstudio_model import helisa
from threadstudio_profile import zarys_narzedzia, ubytek_zwojow
from threadstudio_otwor_wymiary import (
    ParametryOtworu, TYPY, MODELE, DNA, rozwiaz_otwor
)
from threadstudio_wskazanie import Wskazanie, stanowiska, uklad, osie_sciany

V = App.Vector
GRUPA = "Thread Studio"
TYP = "PartDesign::FeatureSubtractivePython"
# Do 0.5.x: bez AddSubShape, więc szyki Part Design nie miały czego powielać.
TYP_DAWNY = "PartDesign::FeaturePython"

# Właściwość FreeCAD, typ, pole ParametryOtworu.
POLA = (
    ("Rodzina", "String", "rodzina"), ("Rozmiar", "String", "rozmiar"),
    ("Typ", "Enumeration", "typ"), ("Model", "Enumeration", "model"),
    ("DlugoscGwintu", "Length", "dlugosc_mm"), ("GlebokoscOtworu", "Length", "glebokosc_mm"),
    ("GwintNaWylot", "Bool", "gwint_na_wylot"), ("Dno", "Enumeration", "dno"),
    ("Faza", "Bool", "faza"), ("Podciecie", "Bool", "podciecie"),
    ("SzerokoscPodciecia", "Length", "szerokosc_podciecia_mm"),
    ("LuzPodciecia", "Length", "luz_podciecia_mm"),
    ("LuzPromieniowy", "Length", "luz_promieniowy_mm"), ("Lewy", "Bool", "lewy"),
)
WYLICZENIA = {"Typ": TYPY, "Model": MODELE, "Dno": DNA}


# ── narzędzia w układzie lokalnym ───────────────────────────────

def _zapas(g):
    return max(0.5, g.podzialka_mm)


def gniazdo_szesciokatne(s, h, zapas, kat_deg):
    """Graniastosłup od nad czołem do głębokości h; wierzchołek pod kątem kat_deg (płaska ścianka wzdłuż U)."""
    r = s / 2 / math.cos(math.radians(30))
    punkty = [V(r * math.cos(math.radians(kat_deg + 60 * k)), r * math.sin(math.radians(kat_deg + 60 * k)), -zapas)
              for k in range(6)]
    return Part.Face(Part.makePolygon(punkty + punkty[:1])).extrude(V(0, 0, h + zapas))


def bryla_wiercenia(g, kat_gniazda=0.0):
    """Wiercenie, dno, faza 90°, podcięcie i gniazdo nakrętki jako jedna bryła."""
    zapas, r = _zapas(g), g.otwor_mm / 2
    dol = g.glebokosc_mm + (zapas if g.przelotowy else 0)
    czesci = [Part.makeCylinder(r, dol + zapas, V(0, 0, -zapas))]
    if g.stozek_mm:
        czesci.append(Part.makeCone(r, 0, g.stozek_mm, V(0, 0, g.glebokosc_mm)))
    if g.faza_mm:
        rf = g.faza_mm / 2
        czesci.append(Part.makeCone(rf + zapas, r, rf - r + zapas, V(0, 0, -zapas)))
    if g.podciecie_mm:
        czesci.append(Part.makeCylinder(g.podciecie_mm / 2, g.szerokosc_podciecia_mm, V(0, 0, g.dlugosc_mm)))
    if g.gniazdo_s_mm:
        czesci.append(gniazdo_szesciokatne(g.gniazdo_s_mm, g.gniazdo_h_mm, zapas, kat_gniazda))
    wynik = czesci[0].multiFuse(czesci[1:]) if len(czesci) > 1 else czesci[0]
    return wynik.removeSplitter()


def bryla_zwojow(g, rodzina, lewy):
    """Narzędzie śrubowe od nad czołem do końca gwintu; przy wylocie wychodzi poza materiał."""
    p = g.podzialka_mm
    wylot = g.przelotowy and g.dlugosc_mm >= g.glebokosc_mm - 1e-6
    dlugosc = g.dlugosc_mm + (p if wylot else 0)
    zarys = zarys_narzedzia(p, g.kat_deg, g.otwor_mm, g.granica_mm, True, rodzina)
    sciezka = helisa(p, dlugosc + 2 * p, zarys.promien_helisy_mm, lewy, 8 if dlugosc > 16 * p else 0)
    sciezka.translate(V(0, 0, -p))
    punkty = [V(r, 0, t - p) for r, t in zarys.punkty]
    narzedzie = Part.Wire(sciezka.Edges).makePipeShell([Part.makePolygon(punkty + punkty[:1])], True, True)
    if narzedzie.isNull() or not narzedzie.isValid() or len(narzedzie.Solids) != 1:
        raise RuntimeError("Nie udało się utworzyć helisy zwojów.")
    # Przycięcie zakresu jak w gwincie na bryle: bez niego OCCT gubi ubytek.
    zakres = Part.makeCylinder(g.granica_mm / 2 + p, dlugosc + p, V(0, 0, -p))
    narzedzie = narzedzie.common(zakres)
    if narzedzie.isNull() or not narzedzie.isValid() or len(narzedzie.Solids) != 1:
        raise RuntimeError("Nie udało się ograniczyć zwojów do długości gwintu.")
    return narzedzie


# ── wycinanie ───────────────────────────────────────────────────

def _poprawna(ksztalt):
    return not ksztalt.isNull() and ksztalt.isValid() and len(ksztalt.Solids) == 1


def _ustaw(narzedzie, polozenie, kat=0):
    kopia = narzedzie.copy()
    if kat:
        kopia.rotate(V(), V(0, 0, 1), kat)
    kopia.Placement = polozenie.multiply(kopia.Placement)
    return kopia


def _oczekiwane_zwoje(g, rodzina):
    zarys = zarys_narzedzia(g.podzialka_mm, g.kat_deg, g.otwor_mm, g.granica_mm, True, rodzina)
    return ubytek_zwojow(zarys.punkty, g.otwor_mm, g.granica_mm, g.podzialka_mm, g.dlugosc_mm)


def _natnij_zwoje(ksztalt, zwoje, wiercenie, polozenie, minimum):
    """Najpierw zwoje w pełnym materiale, potem wiercenie.

    Próby na OCCT 7.8: helisa cięta w gotowy otwór często zwraca bryłę
    bez zmian (brak zwojów, brak błędu). Odwrotna kolejność działa stabilnie.
    """
    tylko_wiercenie = ksztalt.cut(wiercenie).Volume
    # Faza zwoju jest dowolna; obrót omija zbieżność szwu z końcem helisy.
    for kat in (0, 45, 90, 217):
        try:
            proba = ksztalt.cut(_ustaw(zwoje, polozenie, kat)).cut(wiercenie)
        except Part.OCCError:
            continue
        if _poprawna(proba) and tylko_wiercenie - proba.Volume >= minimum:
            return proba, kat
    raise RuntimeError("Nie udało się naciąć zwojów. Zmień długość gwintu lub rozmiar.")


def _kat_osi_u(polozenie, kierunek):
    """Kąt osi U ściany w układzie lokalnym otworu: ustawia płaską ściankę gniazda wzdłuż U."""
    u = polozenie.Rotation.inverted().multVec(osie_sciany(kierunek)[0])
    return math.degrees(math.atan2(u.y, u.x))


def _narzedzie_laczne(ksztalt, zwoje, wiercenie, polozenie, kat, wynik):
    """Wiercenie i zwoje jako jedna bryła do powielania w szykach.

    Połączenie helisy z walcem OCCT czasem zwraca błędną bryłę (zależnie od fazy
    zwoju), dlatego narzędzie przyjmujemy dopiero, gdy odtwarza nasz wynik.
    Gdy żadna faza nie przejdzie, narzędziem jest usunięty materiał.
    """
    for proba_kat in dict.fromkeys((kat, 0, 45, 90, 217)):
        try:
            narzedzie = _ustaw(zwoje, polozenie, proba_kat).fuse(wiercenie).removeSplitter()
            if _poprawna(narzedzie) and abs(ksztalt.cut(narzedzie).Volume - wynik.Volume) <= 1e-4 * ksztalt.Volume:
                return narzedzie
        except Part.OCCError:
            continue
    return ksztalt.cut(wynik)


def wytnij_jeden(ksztalt, st, p):
    """Bryła po otworze i narzędzie tego otworu w układzie Body."""
    g = rozwiaz_otwor(p, st.grubosc_mm)
    polozenie = uklad(st.punkt, st.kierunek)
    kat = _kat_osi_u(polozenie, st.kierunek) if g.gniazdo_s_mm else 0.0
    wiercenie = _ustaw(bryla_wiercenia(g, kat), polozenie)
    if g.zwoje:
        # Faza i krzywa ściana zjadają część zwojów; 30% odróżnia je od pustego cięcia.
        minimum = 0.3 * _oczekiwane_zwoje(g, p.rodzina)
        zwoje = bryla_zwojow(g, p.rodzina, p.lewy)
        wynik, kat_zwoju = _natnij_zwoje(ksztalt, zwoje, wiercenie, polozenie, minimum)
        narzedzie = _narzedzie_laczne(ksztalt, zwoje, wiercenie, polozenie, kat_zwoju, wynik)
    else:
        wynik, narzedzie = ksztalt.cut(wiercenie), wiercenie
    if not _poprawna(wynik) or wynik.Volume >= ksztalt.Volume - 1e-9:
        raise RuntimeError("Otwór nie trafia w materiał lub rozdziela bryłę.")
    return wynik, narzedzie


def wytnij_z_narzedziem(ksztalt, wsk, p, du=0.0, dv=0.0):
    wynik, narzedzia = ksztalt, []
    for st in stanowiska(ksztalt, wsk, du, dv):
        wynik, narzedzie = wytnij_jeden(wynik, st, p)
        narzedzia.append(narzedzie)
    wynik = wynik.removeSplitter()
    if not _poprawna(wynik):
        raise RuntimeError("Otwór uszkodziłby bryłę.")
    return wynik, Part.makeCompound(narzedzia)


def wytnij(ksztalt, wsk, p, du=0.0, dv=0.0):
    return wytnij_z_narzedziem(ksztalt, wsk, p, du, dv)[0]


# ── właściwości cechy ────────────────────────────────────────────

def parametry(obj) -> ParametryOtworu:
    dane = {}
    for nazwa, _, pole in POLA:
        wartosc = getattr(obj, nazwa)
        dane[pole] = str(wartosc) if nazwa in WYLICZENIA else getattr(wartosc, "Value", wartosc)
    return ParametryOtworu(**dane)


def zapisz_parametry(obj, p: ParametryOtworu):
    # Starsze cechy mają krótszą listę modeli; nowa lista przed ustawieniem wartości.
    for nazwa, lista in WYLICZENIA.items():
        if list(obj.getEnumerationsOfProperty(nazwa)) != list(lista):
            setattr(obj, nazwa, list(lista))
    for nazwa, _, pole in POLA:
        setattr(obj, nazwa, getattr(p, pole))


def _dodaj_polozenia(obj):
    if "Polozenia" not in obj.PropertiesList:
        obj.addProperty("App::PropertyPlacementList", "Polozenia", GRUPA,
                        "Środki na czole i osie w głąb materiału, układ Body")


def zapisz_wskazanie(obj, wsk: Wskazanie):
    _dodaj_polozenia(obj)
    obj.Szkic = wsk.szkic
    obj.Indeksy = list(wsk.indeksy)
    obj.Polozenia = list(wsk.polozenia)


def _polozenia(obj):
    # 0.3.0-dev zapisywał jeden punkt we właściwości Polozenie.
    if "Polozenia" in obj.PropertiesList:
        return tuple(obj.Polozenia)
    return (obj.Polozenie,) if "Polozenie" in obj.PropertiesList else ()


def wskazanie(obj) -> Wskazanie:
    szkic = obj.Szkic
    polozenia = () if szkic is not None else _polozenia(obj)
    return Wskazanie(obj.getParentGeoFeatureGroup(), obj.Zrodlo, szkic, tuple(obj.Indeksy), polozenia)


class CechaOtworu:
    def __init__(self, obj, zrodlo, wsk: Wskazanie, p: ParametryOtworu):
        def dodaj(typ, nazwa, opis=""):
            obj.addProperty("App::Property" + typ, nazwa, GRUPA, opis)
        dodaj("Link", "Zrodlo", "Bryła przed otworem")
        dodaj("Link", "Szkic", "Okręgi lub punkty wyznaczające środki otworów")
        dodaj("IntegerList", "Indeksy", "Wybrane elementy szkicu; puste = wszystkie")
        dodaj("Distance", "PrzesuniecieU", "Korekta w płaszczyźnie ściany")
        dodaj("Distance", "PrzesuniecieV", "Korekta w płaszczyźnie ściany")
        for nazwa, typ, _ in POLA:
            dodaj(typ, nazwa)
        for nazwa, lista in WYLICZENIA.items():
            setattr(obj, nazwa, list(lista))
        obj.Zrodlo = zrodlo
        obj.setEditorMode("Zrodlo", 1)
        zapisz_wskazanie(obj, wsk)
        zapisz_parametry(obj, p)
        obj.Proxy = self

    def execute(self, obj):
        wynik, narzedzie = wytnij_z_narzedziem(obj.Zrodlo.Shape, wskazanie(obj), parametry(obj),
                                               obj.PrzesuniecieU.Value, obj.PrzesuniecieV.Value)
        if "AddSubShape" in obj.PropertiesList:
            obj.AddSubShape = narzedzie
        obj.Shape = wynik

    def dumps(self):
        return None

    def loads(self, stan):
        pass


# ── tworzenie i edycja w transakcji ─────────────────────────────

def podstawa(body):
    """Ostatnia cecha bryłowa Body; szkic na końcu historii nie jest bryłą."""
    grupa = list(body.Group)
    koniec = grupa.index(body.Tip) if body.Tip in grupa else len(grupa) - 1
    for obj in reversed(grupa[:koniec + 1]):
        if obj.isDerivedFrom("PartDesign::Feature") and obj.Shape.Solids:
            return obj
    raise ValueError("Body nie ma jeszcze bryły. Najpierw wyciągnij kształt.")


def _sprawdz_wynik(obj):
    if "Invalid" in obj.State:
        raise RuntimeError(f"Przeliczenie otworu nie powiodło się. {obj.getStatusString()}")
    if not _poprawna(obj.Shape):
        raise RuntimeError("FreeCAD nie utworzył jednej poprawnej bryły.")


def _pokaz(obj, ukryj):
    if not App.GuiUp:
        return
    obj.ViewObject.Visibility = True
    for inny in ukryj:
        if inny is not None:
            inny.ViewObject.Visibility = False


def sprawdz_zrodlo(wsk: Wskazanie):
    """Nowy otwór wycinamy w ostatniej bryle Body; kliknięcie musi trafić w nią."""
    baza = podstawa(wsk.body)
    if wsk.szkic is None and wsk.obiekt is not baza:
        raise ValueError(f"Kliknij ścianę widocznej bryły {baza.Label}, ostatniej cechy Body.")
    return baza


def utworz_otwor(wsk: Wskazanie, p: ParametryOtworu, du=0.0, dv=0.0):
    body = wsk.body
    baza = sprawdz_zrodlo(wsk)
    doc = body.Document
    doc.openTransaction("Thread Studio: otwór " + p.rozmiar)
    try:
        obj = body.newObject(TYP, "OtworGwintowany")
        obj.Label = "Otwór " + p.rozmiar
        CechaOtworu(obj, baza, wsk, p)
        obj.PrzesuniecieU, obj.PrzesuniecieV = du, dv
        if App.GuiUp:
            obj.ViewObject.Proxy = 0
        doc.recompute()
        _sprawdz_wynik(obj)
        body.Tip = obj
        sprawdz_body(obj, obj)
        _pokaz(obj, (baza, wsk.szkic))
        doc.commitTransaction()
        return obj
    except Exception:
        doc.abortTransaction()
        raise


def zapisz_otwor(obj, p: ParametryOtworu, du, dv, nowe_wskazanie=None):
    """Zmiana tej samej cechy; późniejsze operacje muszą pozostać poprawne."""
    body = sprawdz_body(obj)
    if nowe_wskazanie is not None and nowe_wskazanie.body is not body:
        raise ValueError("Nowe położenie musi leżeć w tym samym Body.")
    poprawne = [o for o in obj.InListRecursive if "Invalid" not in o.State]
    doc = obj.Document
    doc.openTransaction("Zmiana otworu " + p.rozmiar)
    try:
        obj = _odnow(obj, body)
        if nowe_wskazanie is not None:
            zapisz_wskazanie(obj, nowe_wskazanie)
        zapisz_parametry(obj, p)
        obj.PrzesuniecieU, obj.PrzesuniecieV = du, dv
        if obj.Label.startswith("Otwór "):
            obj.Label = "Otwór " + p.rozmiar
        obj.touch()
        doc.recompute()
        _sprawdz_wynik(obj)
        if any("Invalid" in o.State for o in poprawne):
            raise ValueError("Zmiana uszkodziłaby późniejszą operację. Sprawdź jej wymiary.")
        doc.commitTransaction()
        return obj
    except Exception:
        doc.abortTransaction()
        doc.recompute()
        raise


def _odnow(obj, body):
    """Zamienia otwór z 0.5.x na cechę odejmowaną, jeśli nic jeszcze od niego nie zależy.

    Tylko ostatnia cecha: przepinanie linków późniejszych operacji to ryzyko,
    którego nie da się sprawdzić bez nich. Wtedy zostaje dawny typ i komunikat.
    """
    if obj.TypeId != TYP_DAWNY:
        return obj
    if body.Tip is not obj or any(o is not body for o in obj.InList):
        App.Console.PrintWarning(
            f"{obj.Label}: otwór z wersji 0.5 nie współpracuje z szykami. "
            "Utwórz go ponownie albo usuń późniejsze cechy i zapisz zmianę.\n")
        return obj
    nowy = body.newObject(TYP, "OtworGwintowany")
    CechaOtworu(nowy, obj.Zrodlo, wskazanie(obj), parametry(obj))
    nowy.PrzesuniecieU, nowy.PrzesuniecieV = obj.PrzesuniecieU, obj.PrzesuniecieV
    if App.GuiUp:
        nowy.ViewObject.Proxy = 0
    etykieta = obj.Label
    body.removeObject(obj)
    obj.Document.removeObject(obj.Name)
    nowy.Label = etykieta
    body.Tip = nowy
    return nowy


def czy_otwor(obj):
    return isinstance(getattr(obj, "Proxy", None), CechaOtworu)
