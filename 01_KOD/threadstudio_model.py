"""Parametryczna cecha Part Design. Wymaga FreeCAD i Part."""
import FreeCAD as App
import Part
from threadstudio_body import sprawdz_body
from math import sqrt
from threadstudio_profile import zarys_narzedzia, ubytek_zwojow
from threadstudio_wymiary import (
    Parametry, wymiary, rozwiaz, RODZINY, OPERACJE, REPREZENTACJE
)

OPCJE = {
    "DoborSrednicy": ("String","dobor","Reguła doboru średnicy w panelu"),
    "GruboscScianki": ("Length","scianka_mm","Od dna zwoju, przed rowkiem"),
    "ProcentRdzenia": ("Float","procent","Udział średnicy rdzenia w procentach"),
    "AutoFaza": ("Bool","faza","Faza 45° na wejściu od górnego czoła"),
    "Rowek": ("Bool","rowek","Podcięcie końcowe otworu ślepego"),
    "SzerokoscRowka": ("Length","szerokosc_rowka_mm","Szerokość osiowa podcięcia"),
    "LuzRowka": ("Length","luz_rowka_mm","Głębokość promieniowa poniżej dna zwoju"),
}


def dodaj_opcje(obj, p):
    for nazwa,(typ,klucz,opis) in OPCJE.items():
        if nazwa not in obj.PropertiesList:
            obj.addProperty("App::Property"+typ,nazwa,"Thread Studio",opis)
            setattr(obj,nazwa,getattr(p,klucz))


def opcje(obj):
    domyslne=Parametry()
    wynik={}
    for nazwa,(_,klucz,_) in OPCJE.items():
        wartosc=getattr(obj,nazwa,getattr(domyslne,klucz))
        wynik[klucz]=getattr(wartosc,"Value",wartosc)
    return wynik


def wykonczenie(wynik,p,g):
    h=p.wysokosc_mm
    v=App.Vector
    if g.srednica_rowka_mm:
        przed=wynik.Volume
        start=h-p.dlugosc_mm-p.szerokosc_rowka_mm
        narzedzie=Part.makeCylinder(g.srednica_rowka_mm/2,p.szerokosc_rowka_mm,v(0,0,start))
        wynik=wynik.cut(narzedzie)
        if wynik.isNull() or not 0 < wynik.Volume < przed or not wynik.isValid():
            raise RuntimeError("Nie udało się wyciąć rowka. Zmień jego szerokość.")
    if g.faza_mm:
        przed=wynik.Volume
        f=g.faza_mm
        # Narzędzie przecina obie płaszczyzny z zapasem. Unikamy styku
        # szwów stożka z końcem helisy oraz zbieżności powierzchni czołowych.
        eps=f*0.04
        start=v(0,0,h-f-eps)
        if p.operacja in ("Walek","Rurka"):
            r=g.zew_mm/2
            narzedzie=Part.makeCylinder(r+1,f+2*eps,start).cut(
                Part.makeCone(r+eps,r-f-eps,f+2*eps,start))
        else:
            r=g.otwor_mm/2
            narzedzie=Part.makeCone(r-eps,r+f+eps,f+2*eps,start)
        for kat in (47,120,0):
            noz=narzedzie.copy()
            noz.rotate(v(),v(0,0,1),kat)
            proba=wynik.cut(noz,1e-5)
            if not proba.isNull() and not proba.isValid():
                proba.fix(1e-7,1e-7,1e-5)
            if (not proba.isNull() and proba.isValid() and len(proba.Solids)==1
                    and 0 < przed-proba.Volume < 3.142*(r+f)*f*f*1.1):
                wynik=proba
                break
        else:
            raise RuntimeError("Nie udało się wykonać fazy 45°. Zmień długość gwintu.")
    if len(wynik.Solids)!=1:
        raise RuntimeError("Wykończenie rozdzieliłoby bryłę. Sprawdź ściankę.")
    return wynik


def helisa(skok, dlugosc, promien, lewy, podzial):
    if not podzial:
        return Part.makeHelix(skok, dlugosc, promien, 0, lewy)
    # Na pełnych obrotach końce i styczne kolejnych segmentów pokrywają się.
    # Jeden sweep, bez łączenia osobnych brył gwintu.
    krawedzie=[]
    z=0.0
    while dlugosc-z > 1e-7:
        h=min(podzial*skok,dlugosc-z)
        if dlugosc-z-h < 1e-5:
            h=dlugosc-z
        fragment=Part.makeHelix(skok,h,promien,0,lewy)
        fragment.translate(App.Vector(0,0,z))
        krawedzie.extend(fragment.Edges)
        z+=h
    return Part.Wire(krawedzie)


def bryla(p):
    w=wymiary(p.rodzina,p.rozmiar)
    if p.reprezentacja=="Uproszczona" or p.dlugosc_mm<=16*w.podzialka_mm:
        return _bryla(p,0)
    # Najpierw zachowaj dotychczasową topologię poprawnych dokumentów.
    for podzial in (0,8,5):
        try:
            return _bryla(p,podzial)
        except (Part.OCCError,RuntimeError) as blad:
            ostatni=blad
    raise ostatni


def _bryla(p,podzial):
    g = rozwiaz(p)
    w = wymiary(p.rodzina, p.rozmiar)
    h = p.wysokosc_mm
    v = App.Vector
    wynik = Part.makeCylinder(g.zew_mm/2, h)
    if g.otwor_mm:
        slepy = p.operacja == "Otwor slepy"
        start = h - p.glebokosc_mm if slepy else 0
        wynik = wynik.cut(Part.makeCylinder(g.otwor_mm/2, h-start, v(0,0,start)))
    if p.reprezentacja != "Uproszczona":
        # Eksperymentalny zarys trapezowy M; nie reprezentuje klasy tolerancji.
        # Narzędzie przecina obwiednię, a nie styka się z nią na powierzchni.
        skok = w.podzialka_mm
        eps = skok * 0.02
        z0 = h - p.dlugosc_mm
        poczatek = z0 - skok
        wew = p.operacja in ("Tuleja", "Otwor slepy")
        if wew:
            r1 = g.rdzen_mm/2 - eps
            r2 = g.granica_gwintu_mm/2
            pol2 = skok/16
            pol1 = pol2 + (r2-r1)/sqrt(3)
        else:
            r1 = g.rdzen_mm/2
            r2 = g.zew_mm/2 + eps
            pol1 = skok/12
            pol2 = pol1 + (r2-r1)/sqrt(3)
        # Zachowujemy historyczny model M dla zapisanych dokumentów.
        if p.reprezentacja == REPREZENTACJE[1]:
            zarys = ((r1,-pol1),(r2,-pol2),(r2,pol2),(r1,pol1))
            promien = (r1+r2)/2
        else:
            z = zarys_narzedzia(skok, w.kat_deg, g.rdzen_mm,
                                  g.granica_gwintu_mm, wew, p.rodzina)
            zarys, promien = z.punkty, z.promien_helisy_mm
        sciezka = helisa(skok,p.dlugosc_mm+2*skok,promien,p.lewy,podzial)
        sciezka.translate(v(0,0,poczatek))
        punkty = [v(r,0,poczatek+t) for r,t in zarys]
        profil = Part.makePolygon(punkty + punkty[:1])
        narzedzie = Part.Wire(sciezka.Edges).makePipeShell([profil], True, True)
        if narzedzie.isNull() or not narzedzie.isValid() or len(narzedzie.Solids) != 1:
            raise RuntimeError("Nie udało się utworzyć prawidłowej helisy.")
        # Przycinamy również przy pełnej długości: próby OCCT wykazały
        # pusty wynik albo brak ubytku materiału bez tego kroku.
        zakres = Part.makeCylinder(g.zew_mm/2 + skok, p.dlugosc_mm, v(0,0,z0))
        narzedzie = narzedzie.common(zakres)
        if narzedzie.isNull() or not narzedzie.isValid() or len(narzedzie.Solids) != 1:
            raise RuntimeError("Nie udało się ograniczyć narzędzia do zakresu gwintu.")
        objetosc_przed = wynik.Volume
        ubytek = ubytek_zwojow(zarys,g.rdzen_mm,g.granica_gwintu_mm,skok,p.dlugosc_mm)
        oczekiwana = objetosc_przed-ubytek
        tolerancja = max(1e-5,min(ubytek,oczekiwana)*0.01)
        # Szew walca może pokrywać się z końcem zwoju. Przesuwamy tylko
        # szew osiowosymetrycznej bazy, zachowując położenie helisy.
        blad_wykonczenia=None
        szwy=(90,45,0) if podzial else (0,90,45,217)
        for kat_szwu in szwy:
            baza = wynik.copy()
            if kat_szwu:
                baza.rotate(v(), v(0,0,1), kat_szwu)
            try:
                proba = baza.cut(narzedzie).removeSplitter()
                if (not podzial and p.dlugosc_mm>16*skok and not proba.isNull()
                        and abs(proba.Volume-oczekiwana)>tolerancja):
                    break
                if (not proba.isNull() and proba.isValid() and len(proba.Solids) == 1
                        and 0 < proba.Volume < objetosc_przed
                        and abs(proba.Volume-oczekiwana) < tolerancja):
                    try:
                        return wykonczenie(proba,p,g)
                    except RuntimeError as blad:
                        blad_wykonczenia=blad
            except Part.OCCError:
                continue
        if blad_wykonczenia:
            raise blad_wykonczenia
        raise RuntimeError("Kontrola geometrii gwintu nie powiodła się. Sprawdź długość i średnicę. Wynik odrzucono.")
    wynik = wynik.removeSplitter()
    if wynik.isNull() or not wynik.isValid() or len(wynik.Solids) != 1 or wynik.Volume <= 0:
        raise RuntimeError("Operacja nie dała jednej prawidłowej bryły.")
    return wykonczenie(wynik,p,g)


class CechaGwintu:
    def __init__(self, obj, p):
        grupa = "Thread Studio"
        def dodaj(typ, nazwa, wartosc, opis=""):
            obj.addProperty(typ, nazwa, grupa, opis)
            setattr(obj, nazwa, wartosc)
        dodaj("App::PropertyString", "Rodzina", p.rodzina)
        dodaj("App::PropertyString", "Rozmiar", p.rozmiar)
        dodaj("App::PropertyEnumeration", "Operacja", list(OPERACJE))
        obj.Operacja = p.operacja
        dodaj("App::PropertyLength", "Wysokosc", p.wysokosc_mm)
        dodaj("App::PropertyLength", "DlugoscGwintu", p.dlugosc_mm)
        dodaj("App::PropertyLength", "SrednicaDodatkowa", p.srednica_dodatkowa_mm,
              "Średnica otworu rurki albo średnica zewnętrzna tulei.")
        dodaj("App::PropertyLength", "GlebokoscOtworu", p.glebokosc_mm)
        dodaj("App::PropertyLength", "LuzPromieniowy", p.luz_promieniowy_mm,
              "Kompensacja jednej powierzchni promieniowej, nie klasa tolerancji.")
        dodaj("App::PropertyBool", "Lewy", p.lewy)
        dodaj("App::PropertyEnumeration", "Reprezentacja", list(REPREZENTACJE))
        obj.Reprezentacja = p.reprezentacja
        dodaj("App::PropertyInteger", "WersjaDanych", 1)
        obj.setEditorMode("WersjaDanych", 1)
        dodaj_opcje(obj,p)
        obj.Proxy = self

    def execute(self, obj):
        p = Parametry(str(obj.Rodzina), str(obj.Rozmiar), str(obj.Operacja),
                      obj.Wysokosc.Value, obj.DlugoscGwintu.Value,
                      obj.SrednicaDodatkowa.Value, obj.GlebokoscOtworu.Value,
                      obj.LuzPromieniowy.Value, bool(obj.Lewy), str(obj.Reprezentacja), **opcje(obj))
        obj.Shape = bryla(p)

    def dumps(self):
        return None

    def loads(self, stan):
        pass


def utworz(p, dokument=None, polozenie=None):
    rozwiaz(p)
    doc = dokument or App.ActiveDocument or App.newDocument("ThreadStudio")
    doc.openTransaction("Thread Studio: " + p.rozmiar)
    try:
        body = doc.addObject("PartDesign::Body", "BrylaGwintowana")
        if polozenie is not None:
            body.Placement = polozenie
        body.Label = "Thread Studio — " + p.rozmiar
        obj = body.newObject("PartDesign::FeaturePython", "Gwint")
        obj.Label = "Gwint " + p.rozmiar
        CechaGwintu(obj, p)
        if App.GuiUp:
            obj.ViewObject.Proxy = 0
        doc.recompute()
        if "Invalid" in obj.State:
            raise RuntimeError(f"Przeliczenie cechy {obj.Rozmiar} nie powiodło się. {obj.getStatusString()}")
        if obj.Shape.isNull() or not obj.Shape.isValid() or len(obj.Shape.Solids) != 1:
            raise RuntimeError("FreeCAD nie utworzył poprawnej bryły.")
        body.Tip = obj
        sprawdz_body(obj, obj)
        if App.GuiUp:
            body.ViewObject.Visibility = True
            obj.ViewObject.Visibility = True
        doc.commitTransaction()
        return obj
    except Exception:
        doc.abortTransaction()
        raise
