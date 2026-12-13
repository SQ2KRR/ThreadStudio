"""Gwintowanie istniejącego, pełnego walca lub otworu w Body.

Pierwszy odbiór: prosta powierzchnia cylindryczna, lokalne położenie
cechy względem Body. Nie dodajemy materiału. Zmiana topologii wymaga ponownego wskazania.
"""
import math
from dataclasses import dataclass
import FreeCAD as App
import Part
from threadstudio_body import sprawdz_body
from threadstudio_wymiary import wymiary, REPREZENTACJE
from threadstudio_profile import zarys_narzedzia, ubytek_zwojow

TOL_MM = 1e-5

@dataclass(frozen=True)
class Walec:
    poczatek: object
    os: object
    promien_mm: float
    dlugosc_mm: float
    wewnetrzny: bool

def rozpoznaj(obj, nazwa):
    if not nazwa.startswith("Face") or not nazwa[4:].isdigit():
        raise ValueError("Wskaż jedną pełną powierzchnię cylindryczną.")
    ksztalt = obj.Shape
    if ksztalt.isNull() or len(ksztalt.Solids) != 1 or not ksztalt.isValid():
        raise ValueError("Źródło musi być jedną poprawną bryłą.")
    i = int(nazwa[4:])-1
    if i < 0 or i >= len(ksztalt.Faces):
        raise ValueError("Nie odnaleziono powierzchni. Wskaż ją ponownie.")
    f = ksztalt.Faces[i]
    s = f.Surface
    if not isinstance(s, Part.Cylinder):
        raise ValueError("Wskaż powierzchnię cylindryczną, nie krawędź ani stożek.")
    u0,u1,v0,v1 = f.ParameterRange
    if abs((u1-u0)-2*math.pi) > 1e-5:
        raise ValueError("Na razie obsługujemy pełny obwód walca.")
    os = App.Vector(s.Axis)
    os.normalize()
    c = App.Vector(s.Center)
    p0 = f.valueAt((u0+u1)/2, v0)
    p1 = f.valueAt((u0+u1)/2, v1)
    a = c+os*((p0-c).dot(os))
    b = c+os*((p1-c).dot(os))
    if (b-a).dot(os) < 0:
        a,b = b,a
    h = (b-a).Length
    r = float(s.Radius)
    if min(h,r) <= TOL_MM or abs(f.Area-2*math.pi*r*h) > max(1e-4, f.Area*1e-5):
        raise ValueError("Powierzchnia jest przycięta lub nie ma pełnego obwodu.")
    p = f.valueAt((u0+u1)/2,(v0+v1)/2)
    rad = p-(a+os*((p-a).dot(os)))
    rad.normalize()
    # Nie opieramy rozpoznania na orientacji normalnej węzła topologicznego.
    e = max(TOL_MM*10, min(r,h)*1e-4)
    wew = ksztalt.isInside(p-rad*e,TOL_MM,False)
    zew = ksztalt.isInside(p+rad*e,TOL_MM,False)
    if wew == zew:
        raise ValueError("Nie można jednoznacznie określić strony materiału.")
    return Walec(a,os,r,h,zew)

def _sygnatura(w):
    return [w.poczatek.x,w.poczatek.y,w.poczatek.z,w.os.x,w.os.y,w.os.z,
            w.promien_mm,w.dlugosc_mm,float(w.wewnetrzny)]

def pobierz_zaznaczenie(Gui):
    sel = Gui.Selection.getSelectionEx()
    if len(sel) != 1 or len(sel[0].SubElementNames) != 1:
        raise ValueError("Zaznacz dokładnie jedną powierzchnię cylindryczną.")
    obj = sel[0].Object
    if not hasattr(obj,"getParentGeoFeatureGroup"):
        raise ValueError("Wybierz ostatnią cechę Part Design w Body.")
    body = obj.getParentGeoFeatureGroup()
    if body is None or body.TypeId != "PartDesign::Body" or body.Tip != obj:
        raise ValueError("Wybierz powierzchnię ostatniej cechy w Body.")
    # Object.Shape jest już w układzie Body. SubObjects zawierałoby transformację globalną.
    if body.Document != App.ActiveDocument or obj not in body.Group:
        raise ValueError("Zaznaczenie · wybierz ścianę w aktywnym dokumencie.")
    nazwa = sel[0].SubElementNames[0]
    return body,obj,nazwa,rozpoznaj(obj,nazwa)

def _narzedzie(w, r1, r2, kat, p, rodzina, lewy, dlugosc, polozenie):
    z = zarys_narzedzia(p,kat,r1,r2,w.wewnetrzny,rodzina)
    V = App.Vector
    from threadstudio_model import helisa
    sciezka = helisa(p,dlugosc+2*p,z.promien_helisy_mm,lewy,8 if dlugosc>16*p else 0)
    sciezka.translate(V(0,0,-p))
    punkty = [V(r,0,t-p) for r,t in z.punkty]
    profil = Part.makePolygon(punkty+punkty[:1])
    narz = Part.Wire(sciezka.Edges).makePipeShell([profil],True,True)
    if narz.isNull() or not narz.isValid() or len(narz.Solids)!=1:
        raise RuntimeError("Niepoprawne narzędzie śrubowe.")
    narz = narz.common(Part.makeCylinder(max(w.promien_mm,r2/2)+p,dlugosc))
    if narz.isNull() or not narz.isValid() or len(narz.Solids)!=1:
        raise RuntimeError("Nie udało się ograniczyć narzędzia.")
    narz.Placement = polozenie.multiply(narz.Placement)
    return narz

def sprawdz(w,rodzina,rozmiar,dlugosc,luz,modelowany,odsuniecie=0.0):
    v = wymiary(rodzina,rozmiar)
    p = v.podzialka_mm
    if not all(math.isfinite(x) for x in (dlugosc,luz)) or not 0<dlugosc<=w.dlugosc_mm+TOL_MM:
        raise ValueError(f"Powierzchnia ma {w.dlugosc_mm:.6g} mm. Wybierz dodatnią długość do tej wartości.")
    if not math.isfinite(odsuniecie) or odsuniecie < 0 or dlugosc+odsuniecie > w.dlugosc_mm+TOL_MM:
        raise ValueError(f"Odsunięcie poza walcem. Przy tej długości ustaw od 0 do {max(0,w.dlugosc_mm-dlugosc):.6g} mm.")
    if not 0<=luz<p/4:
        raise ValueError(f"Ustaw luz promieniowy od 0 do poniżej {p/4:.6g} mm.")
    if modelowany and not 1<=dlugosc/p<=30:
        raise ValueError(f"Potrzeba co najmniej {p:.6g} mm na zwój. Wybierz dłuższą powierzchnię lub mniejszy skok." if w.dlugosc_mm < p else f"Ustaw długość gwintu od {p:.6g} do {min(w.dlugosc_mm,30*p):.6g} mm (1–30 zwojów).")
    if w.wewnetrzny:
        rdzen = v.rdzen_wew_mm+2*luz
        granica = (v.granica_wew_mm or v.srednica_mm)+2*luz
        if w.promien_mm>rdzen/2+TOL_MM:
            raise ValueError(f"Otwór Ø {2*w.promien_mm:g} mm jest zbyt duży dla {rozmiar}. Wybierz otwór do Ø {rdzen:.6g} mm lub większy gwint.")
    else:
        rdzen = v.rdzen_zew_mm-2*luz
        granica = v.srednica_mm-2*luz
        if w.promien_mm<granica/2-TOL_MM:
            raise ValueError(f"Wałek Ø {2*w.promien_mm:g} mm jest za mały dla {rozmiar}. Wybierz wałek od Ø {granica:.6g} mm lub mniejszy gwint.")
    if modelowany:
        zarys_narzedzia(p,v.kat_deg,rdzen,granica,w.wewnetrzny,rodzina)
    return v,rdzen,granica

def gwintuj(w,ksztalt,rodzina,rozmiar,dlugosc,luz,lewy,modelowany,odsuniecie=0.0,od_poczatku=False):
    v,rdzen,granica = sprawdz(w,rodzina,rozmiar,dlugosc,luz,modelowany,odsuniecie)
    start = odsuniecie if od_poczatku else max(0, w.dlugosc_mm-dlugosc-odsuniecie)
    polozenie = App.Placement(w.poczatek+w.os*start,
                              App.Rotation(App.Vector(0,0,1),w.os))
    # Pełna warstwa materiału do dna zwoju i mały margines numeryczny.
    # Chroni też przed przecięciem poprzecznego otworu i cienkiej ścianki.
    margines = 10*TOL_MM
    r_min, r_max = ((w.promien_mm, granica/2+margines) if w.wewnetrzny
                    else (rdzen/2-margines, w.promien_mm))
    if r_min <= 0 or r_max <= r_min:
        raise ValueError("Nie można wyznaczyć bezpiecznej ścianki gwintu.")
    warstwa = Part.makeCylinder(r_max,dlugosc).cut(Part.makeCylinder(r_min,dlugosc))
    warstwa.Placement = polozenie.multiply(warstwa.Placement)
    if warstwa.cut(ksztalt).Volume > max(1e-7,warstwa.Volume*1e-8):
        raise ValueError("Brak pełnej ścianki pod gwintem. Skróć gwint lub zmień rozmiar.")
    # Dopasowanie ograniczone do długości i promienia zaznaczonej powierzchni.
    if w.wewnetrzny:
        narz = Part.makeCylinder(rdzen/2,dlugosc)
        # Nie usuwaj materiału wewnątrz otworu, np. współosiowego słupka.
        otwor = Part.makeCylinder(max(TOL_MM, w.promien_mm-margines),dlugosc)
        otwor.Placement = polozenie.multiply(otwor.Placement)
        if otwor.common(ksztalt).Volume > 1e-7:
            raise ValueError("Wewnątrz otworu jest inny materiał. Wybierz wolny odcinek.")
    else:
        narz = Part.makeCylinder(w.promien_mm+TOL_MM*10,dlugosc).cut(
            Part.makeCylinder(granica/2,dlugosc))
    narz.Placement = polozenie.multiply(narz.Placement)
    wynik = ksztalt.cut(narz)
    if modelowany:
        przed = wynik.Volume
        narz = _narzedzie(w,rdzen,granica,v.kat_deg,v.podzialka_mm,rodzina,lewy,dlugosc,polozenie)
        wynik = wynik.cut(narz)
        zarys=zarys_narzedzia(v.podzialka_mm,v.kat_deg,rdzen,granica,w.wewnetrzny,rodzina)
        ubytek=ubytek_zwojow(zarys.punkty,rdzen,granica,v.podzialka_mm,dlugosc)
        if wynik.isNull() or not 0<wynik.Volume<przed or abs(przed-wynik.Volume-ubytek)>max(1e-5,0.01*ubytek):
            raise RuntimeError("Brak prawidłowego ubytku materiału po gwintowaniu.")
    wynik = wynik.removeSplitter()
    if wynik.isNull() or not wynik.isValid() or len(wynik.Solids)!=1 or wynik.Volume<=0:
        raise RuntimeError("Gwintowanie uszkodziłoby bryłę.")
    if wynik.Volume>ksztalt.Volume+TOL_MM:
        raise RuntimeError("Nieoczekiwany wzrost objętości.")
    return wynik

def dodaj_zakres(obj):
    if "Odsuniecie" not in obj.PropertiesList:
        obj.addProperty("App::PropertyLength","Odsuniecie","Thread Studio","Odległość od wybranego końca walca")
    if "OdPoczatku" not in obj.PropertiesList:
        obj.addProperty("App::PropertyBool","OdPoczatku","Thread Studio","Od początku osi zamiast od końca")


class CechaNaWalcu:
    def __init__(self,obj,zrodlo,nazwa,w,rodzina,rozmiar,dlugosc,luz,lewy,modelowany):
        def dodaj(typ,n,v):
            obj.addProperty(typ,n,"Thread Studio")
            setattr(obj,n,v)
        dodaj("App::PropertyLink","Zrodlo",zrodlo)
        dodaj("App::PropertyString","Powierzchnia",nazwa)
        dodaj("App::PropertyFloatList","Sygnatura",_sygnatura(w))
        for n in ("Zrodlo","Powierzchnia","Sygnatura"):
            obj.setEditorMode(n,1)
        dodaj("App::PropertyString","Rodzina",rodzina)
        dodaj("App::PropertyString","Rozmiar",rozmiar)
        dodaj("App::PropertyLength","DlugoscGwintu",dlugosc)
        dodaj("App::PropertyLength","LuzPromieniowy",luz)
        dodaj("App::PropertyBool","Lewy",lewy)
        dodaj("App::PropertyBool","Modelowany",modelowany)
        dodaj_zakres(obj)
        obj.Proxy=self
    def execute(self,obj):
        w=rozpoznaj(obj.Zrodlo,obj.Powierzchnia)
        s=_sygnatura(w)
        if len(obj.Sygnatura)!=len(s) or any(abs(a-b)>TOL_MM for a,b in zip(s,obj.Sygnatura)):
            raise ValueError("Powierzchnia źródłowa zmieniła się. Wskaż ją ponownie.")
        wynik=gwintuj(w,obj.Zrodlo.Shape,obj.Rodzina,obj.Rozmiar,
                      obj.DlugoscGwintu.Value,obj.LuzPromieniowy.Value,obj.Lewy,obj.Modelowany,
                      obj.Odsuniecie.Value if hasattr(obj,"Odsuniecie") else 0.0,
                      getattr(obj,"OdPoczatku",False))
        if "AddSubShape" in obj.PropertiesList:
            # Narzędzie dla szyków Part Design: dokładnie usunięty materiał.
            obj.AddSubShape=obj.Zrodlo.Shape.cut(wynik)
        obj.Shape=wynik
    def dumps(self):
        return None
    def loads(self,stan):
        pass

def utworz_na_walcu(zaznaczenie,rodzina,rozmiar,dlugosc,luz,lewy,modelowany,odsuniecie=0.0,od_poczatku=False):
    body,zrodlo,nazwa,w=zaznaczenie
    if body.Document != App.ActiveDocument or body.Tip!=zrodlo or _sygnatura(rozpoznaj(zrodlo,nazwa))!=_sygnatura(w):
        raise ValueError("Zaznaczenie zmieniło się przed wykonaniem.")
    sprawdz(w,rodzina,rozmiar,dlugosc,luz,modelowany,odsuniecie)
    doc=body.Document
    doc.openTransaction("Thread Studio: "+rozmiar)
    try:
        obj=body.newObject("PartDesign::FeatureSubtractivePython","GwintPowierzchni")
        obj.Label="Gwint "+rozmiar
        CechaNaWalcu(obj,zrodlo,nazwa,w,rodzina,rozmiar,dlugosc,luz,lewy,modelowany)
        obj.Odsuniecie=odsuniecie
        obj.OdPoczatku=od_poczatku
        if App.GuiUp:
            obj.ViewObject.Proxy = 0
        doc.recompute()
        if "Invalid" in obj.State:
            raise RuntimeError(f"Przeliczenie cechy {obj.Rozmiar} nie powiodło się. {obj.getStatusString()}")
        if obj.Shape.isNull() or not obj.Shape.isValid() or len(obj.Shape.Solids)!=1:
            raise RuntimeError("FreeCAD nie utworzył poprawnej bryły.")
        body.Tip=obj
        sprawdz_body(obj,obj)
        if App.GuiUp:
            body.ViewObject.Visibility=True
            obj.ViewObject.Visibility=True
        if App.GuiUp:
            zrodlo.ViewObject.Visibility=False
        doc.commitTransaction()
        return obj
    except Exception:
        doc.abortTransaction()
        raise
