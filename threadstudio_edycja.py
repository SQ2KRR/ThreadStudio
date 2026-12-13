"""Edycja istniejącej cechy bez zastępowania jej w historii Body."""
import FreeCAD as App
from threadstudio_body import sprawdz_body
from threadstudio_powierzchnia import dodaj_zakres
from threadstudio_model import CechaGwintu, OPCJE, dodaj_opcje, opcje
from threadstudio_powierzchnia import CechaNaWalcu, rozpoznaj, sprawdz
from threadstudio_wymiary import Parametry, REPREZENTACJE, rozwiaz


def zrodlo_edycji(obj):
    if obj is None or obj.Document != App.ActiveDocument:
        raise ValueError("Wybierz gwint w aktywnym dokumencie.")
    proxy = getattr(obj, "Proxy", None)
    if isinstance(proxy, CechaNaWalcu):
        return (obj.getParentGeoFeatureGroup(), obj.Zrodlo, obj.Powierzchnia,
                rozpoznaj(obj.Zrodlo, obj.Powierzchnia))
    if not isinstance(proxy, CechaGwintu):
        raise ValueError("Zaznacz cechę Gwint w drzewie modelu.")
    if obj.Reprezentacja == REPREZENTACJE[1]:
        raise ValueError("Starszy profil M. Edytuj go w zakładce Dane, aby zachować geometrię.")
    return None


def wartosci(obj) -> dict:
    pola = ["Rodzina", "Rozmiar", "DlugoscGwintu", "LuzPromieniowy", "Lewy"]
    if isinstance(obj.Proxy, CechaNaWalcu):
        pola.append("Modelowany")
    else:
        pola.extend(["Operacja", "Wysokosc", "SrednicaDodatkowa", "GlebokoscOtworu", "Reprezentacja"])
    wynik = {}
    for pole in pola:
        v = getattr(obj, pole)
        wynik[pole] = getattr(v, "Value", v)
    if isinstance(obj.Proxy, CechaNaWalcu):
        wynik["Odsuniecie"] = obj.Odsuniecie.Value if hasattr(obj,"Odsuniecie") else 0.0
        wynik["OdPoczatku"] = getattr(obj,"OdPoczatku",False)
    else:
        dodatkowe = opcje(obj)
        wynik.update({n:dodatkowe[k] for n,(_,k,_) in OPCJE.items()})
    return wynik


def zapisz(obj, stan: dict, p: Parametry, poczatkowe: Parametry, polozenie=None, odsuniecie=0.0, od_poczatku=False):
    wybor = zrodlo_edycji(obj)
    if wartosci(obj) != stan:
        raise ValueError("Parametry zmieniły się poza panelem. Ponownie wybierz Edytuj.")
    nowe = dict(Rodzina=p.rodzina, Rozmiar=p.rozmiar, DlugoscGwintu=p.dlugosc_mm,
                LuzPromieniowy=p.luz_promieniowy_mm, Lewy=p.lewy)
    if wybor:
        nowe.update(Odsuniecie=odsuniecie, OdPoczatku=od_poczatku)
        nowe["Modelowany"] = p.reprezentacja != REPREZENTACJE[0]
        sprawdz(wybor[3], p.rodzina, p.rozmiar, p.dlugosc_mm, p.luz_promieniowy_mm, nowe["Modelowany"], odsuniecie)
    else:
        rozwiaz(p)
        nowe.update({n:getattr(p,k) for n,(_,k,_) in OPCJE.items()})
        nowe.update(Operacja=p.operacja, Wysokosc=p.wysokosc_mm, Reprezentacja=p.reprezentacja)
        if p.operacja != "Walek":
            nowe["SrednicaDodatkowa"] = p.srednica_dodatkowa_mm
        if p.operacja == "Otwor slepy":
            nowe["GlebokoscOtworu"] = p.glebokosc_mm
    # Nie zaokrąglaj nieedytowanych wymiarów do precyzji kontrolek Qt.
    for pole, atrybut in (("Wysokosc", "wysokosc_mm"), ("DlugoscGwintu", "dlugosc_mm"),
                          ("GlebokoscOtworu", "glebokosc_mm"), ("LuzPromieniowy", "luz_promieniowy_mm"),
                          ("SrednicaDodatkowa", "srednica_dodatkowa_mm")):
        if pole in nowe and nowe[pole] == getattr(poczatkowe, atrybut):
            nowe[pole] = stan[pole]
    zmiany = {k:v for k,v in nowe.items() if stan[k] != v}
    body = sprawdz_body(obj)
    if polozenie is not None and (wybor or any(k.startswith("Placement") for k,_ in body.ExpressionEngine)):
        raise ValueError("Położeniem Body steruje wyrażenie lub zaznaczona powierzchnia.")
    przelicz = not zmiany and polozenie is None
    if any(k in zmiany for k, _ in obj.ExpressionEngine):
        raise ValueError("Zmienione pole ma wyrażenie. Edytuj je w zakładce Dane.")
    doc = obj.Document
    koniec = body.Tip
    poprawne = [o for o in obj.InListRecursive if "Invalid" not in o.State]
    doc.openTransaction("Edycja gwintu " + p.rozmiar)
    try:
        if wybor:
            dodaj_zakres(obj)
        else:
            dodaj_opcje(obj,p)
        if polozenie is not None:
            body.Placement = polozenie
        for k, v in zmiany.items():
            setattr(obj, k, v)
        if obj.Label == "Gwint " + stan["Rozmiar"]:
            obj.Label = "Gwint " + p.rozmiar
        if not wybor and body.Label == "Thread Studio — " + stan["Rozmiar"]:
            body.Label = "Thread Studio — " + p.rozmiar
        if przelicz:
            obj.touch()
        doc.recompute()
        if "Invalid" in obj.State:
            raise RuntimeError(f"Przeliczenie cechy {obj.Rozmiar} nie powiodło się. {obj.getStatusString()}")
        sprawdz_body(obj, koniec)
        if body.Tip != koniec or any("Invalid" in o.State for o in poprawne):
            raise ValueError("Zmiana uszkodziłaby późniejszą operację. Sprawdź jej wymiary.")
        for o in (obj, koniec):
            if "Invalid" in o.State or o.Shape.isNull() or not o.Shape.isValid() or len(o.Shape.Solids) != 1:
                raise ValueError("Nie uzyskano jednej poprawnej bryły. Sprawdź wymiary.")
        doc.commitTransaction()
        return obj
    except Exception:
        doc.abortTransaction()
        doc.recompute()
        raise
