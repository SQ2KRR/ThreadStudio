"""Gdzie wiercić: szkic z okręgami lub punktami, kliknięta ściana, krawędź okręgu.

Wszystkie punkty i osie są w układzie Body. Kierunek w głąb materiału
ustalamy próbkowaniem bryły, nie orientacją normalnej ściany.
"""
from dataclasses import dataclass
import FreeCAD as App
import Part

V = App.Vector
TOL_MM = 1e-5
PROBA_MM = 0.01


@dataclass(frozen=True)
class Wskazanie:
    body: object
    obiekt: object
    szkic: object = None
    indeksy: tuple = ()
    polozenia: tuple = ()
    srednica_mm: float = 0.0
    opis: str = ""


@dataclass(frozen=True)
class Stanowisko:
    punkt: object
    kierunek: object
    grubosc_mm: float


def uklad(punkt, kierunek):
    return App.Placement(punkt, App.Rotation(V(0, 0, 1), kierunek))


def osie_sciany(normalna):
    """Osie przesunięcia U, V: rzuty osi Body na płaszczyznę, X przed Y przed Z.

    Rzut nie zależy od zwrotu normalnej, więc etykiety są stałe dla szkicu.
    """
    osie = (V(1, 0, 0), V(0, 1, 0), V(0, 0, 1))
    rzuty = [a - normalna * a.dot(normalna) for a in osie]
    najdluzsze = sorted(range(3), key=lambda k: -rzuty[k].Length)[:2]
    i, j = sorted(najdluzsze)
    u = V(rzuty[i]).normalize()
    v = rzuty[j] - u * rzuty[j].dot(u)
    return u, v.normalize(), "XYZ"[i], "XYZ"[j]


def przeciecie(poczatek, kierunek, punkt_plaszczyzny, normalna):
    """Punkt przecięcia promienia z płaszczyzną; None, gdy promień jest do niej równoległy."""
    mianownik = kierunek.dot(normalna)
    if abs(mianownik) < 1e-9 * max(kierunek.Length, 1e-12):
        return None
    t = (punkt_plaszczyzny - poczatek).dot(normalna) / mianownik
    return poczatek + kierunek * t


def przyciagnij(punkt, normalna, krok):
    """Zaokrągla położenie w płaszczyźnie (osie U, V) do kroku; odległość od płaszczyzny bez zmian."""
    u, v, _, _ = osie_sciany(normalna)
    a, b = punkt.dot(u), punkt.dot(v)
    return punkt + u * (round(a / krok) * krok - a) + v * (round(b / krok) * krok - b)


# ── materiał na osi ─────────────────────────────────────────────

def odcinki(ksztalt, punkt, kierunek):
    """Zakresy materiału na osi (z_min, z_max), z liczone od punktu wzdłuż kierunku."""
    zasieg = ksztalt.BoundBox.DiagonalLength + (punkt - ksztalt.BoundBox.Center).Length + 1
    pl = uklad(punkt, kierunek)
    sonda = Part.makeCylinder(0.05, 2 * zasieg, V(0, 0, -zasieg))
    sonda.Placement = pl.multiply(sonda.Placement)
    odwrotne = pl.inverse()
    wynik = []
    for bryla in ksztalt.common(sonda).Solids:
        lokalna = bryla.copy()
        lokalna.Placement = odwrotne.multiply(lokalna.Placement)
        wynik.append((lokalna.BoundBox.ZMin, lokalna.BoundBox.ZMax))
    return sorted(wynik)


def pierwszy_odcinek(ksztalt, punkt, kierunek):
    # Materiał nad punktem (z_max ≤ 0) nie należy do tego otworu.
    for zakres in odcinki(ksztalt, punkt, kierunek):
        if zakres[1] > 10 * TOL_MM:
            return zakres
    return None


def w_glab(ksztalt, punkt, os):
    """Zwrot osi w stronę materiału; szkic może leżeć nad ścianą."""
    przod = ksztalt.isInside(punkt + os * PROBA_MM, TOL_MM, False)
    tyl = ksztalt.isInside(punkt - os * PROBA_MM, TOL_MM, False)
    if przod != tyl:
        return V(os) if przod else -os
    if przod:
        raise ValueError("Środek otworu leży wewnątrz materiału. Narysuj okrąg na ścianie bryły.")
    kandydaci = [(z[0], k) for k in (V(os), -os) if (z := pierwszy_odcinek(ksztalt, punkt, k))]
    if not kandydaci:
        raise ValueError("Na osi otworu nie ma materiału. Sprawdź położenie okręgu.")
    return min(kandydaci, key=lambda para: para[0])[1]


def stanowisko(ksztalt, punkt, kierunek):
    zakres = pierwszy_odcinek(ksztalt, punkt, kierunek)
    if zakres is None:
        raise ValueError("Na osi otworu nie ma materiału. Przesuń otwór na bryłę.")
    poczatek, koniec = zakres
    return Stanowisko(punkt + kierunek * poczatek, kierunek, koniec - poczatek)


# ── surowe położenia ze źródła ───────────────────────────────────

def okregi_szkicu(szkic):
    """{indeks geometrii: (środek w Body, średnica)}; geometria pomocnicza pominięta."""
    wynik = {}
    for i, geo in enumerate(szkic.Geometry):
        if szkic.getConstruction(i):
            continue
        if isinstance(geo, Part.Circle):
            wynik[i] = (szkic.Placement.multVec(geo.Center), 2 * geo.Radius)
        elif isinstance(geo, Part.Point):
            wynik[i] = (szkic.Placement.multVec(V(geo.X, geo.Y, geo.Z)), 0.0)
    return wynik


def os_szkicu(szkic):
    return szkic.Placement.Rotation.multVec(V(0, 0, 1))


def surowe_polozenia(wsk, du=0.0, dv=0.0):
    """[(punkt, oś, zwrot_pewny)] po przesunięciu U/V."""
    if wsk.szkic is not None:
        okregi = okregi_szkicu(wsk.szkic)
        wybrane = [okregi[i] for i in wsk.indeksy if i in okregi] if wsk.indeksy else okregi.values()
        if not wybrane:
            raise ValueError("W szkicu nie ma już wybranych okręgów. Wskaż je ponownie.")
        os = os_szkicu(wsk.szkic)
        u, v, _, _ = osie_sciany(os)
        return [(punkt + u * du + v * dv, os, False) for punkt, _ in wybrane]
    if not wsk.polozenia:
        raise ValueError("Brak punktów. Kliknij ścianę bryły lewym przyciskiem myszy.")
    wynik = []
    for pl in wsk.polozenia:
        os = pl.Rotation.multVec(V(0, 0, 1))
        u, v, _, _ = osie_sciany(os)
        wynik.append((pl.Base + u * du + v * dv, os, True))
    return wynik


def stanowiska(ksztalt, wsk, du=0.0, dv=0.0):
    wynik = []
    for punkt, os, pewny in surowe_polozenia(wsk, du, dv):
        kierunek = V(os) if pewny else w_glab(ksztalt, punkt, os)
        wynik.append(stanowisko(ksztalt, punkt, kierunek))
    return wynik


# ── odczyt zaznaczenia FreeCAD ───────────────────────────────────

def _body(obj):
    body = obj.getParentGeoFeatureGroup() if hasattr(obj, "getParentGeoFeatureGroup") else None
    if body is None or body.TypeId != "PartDesign::Body":
        raise ValueError("Wskaż element w Body Part Design.")
    if body.Document != App.ActiveDocument:
        raise ValueError("Wskaż element w aktywnym dokumencie.")
    return body


def _indeks_w_szkicu(szkic, nazwa, okregi):
    element = szkic.Shape.getElement(nazwa)
    if nazwa.startswith("Edge") and isinstance(element.Curve, Part.Circle):
        cel, srednica = element.Curve.Center, 2 * element.Curve.Radius
    elif nazwa.startswith("Vertex"):
        cel, srednica = element.Point, None
    else:
        raise ValueError("W szkicu wskaż okrąg lub punkt.")
    for i, (punkt, d) in okregi.items():
        if (punkt - cel).Length < 1e-6 and (srednica is None or abs(d - srednica) < 1e-6):
            return i
    raise ValueError("Ten wierzchołek nie jest środkiem okręgu ani punktem szkicu.")


def ze_szkicu(szkic, podelementy):
    okregi = okregi_szkicu(szkic)
    if not okregi:
        raise ValueError("Szkic nie ma okręgów ani punktów. Narysuj okrąg w miejscu otworu.")
    indeksy = tuple(sorted({_indeks_w_szkicu(szkic, n, okregi) for n in podelementy}))
    wybrane = [okregi[i] for i in indeksy] if indeksy else list(okregi.values())
    srednica = next((d for _, d in wybrane if d > 0), 0.0)
    ile = len(wybrane)
    opis = f"Szkic {szkic.Label} · {ile} {'otwór' if ile == 1 else 'otwory' if ile < 5 else 'otworów'}"
    if srednica:
        opis += f" · okrąg Ø {srednica:.3f}".replace(".", ",")
    return Wskazanie(_body(szkic), szkic, szkic, indeksy, None, srednica, opis)


def _ze_sciany(obj, nazwa, punkty):
    """Punkty w układzie globalnym, tak jak podaje je widok 3D."""
    if not punkty:
        raise ValueError("Kliknij ścianę w widoku 3D, aby wskazać punkt.")
    body = _body(obj)
    punkt = body.getGlobalPlacement().inverse().multVec(punkty[0])
    sciana = obj.Shape.getElement(nazwa)
    u, v = sciana.Surface.parameter(punkt)
    kierunek = w_glab(obj.Shape, punkt, sciana.normalAt(u, v))
    xyz = ", ".join(f"{x:.2f}" for x in punkt)
    return Wskazanie(body, obj, polozenia=(uklad(punkt, kierunek),), opis=f"{obj.Label} · {nazwa} · punkt {xyz}")


def _z_krawedzi(obj, nazwa):
    krzywa = obj.Shape.getElement(nazwa).Curve
    if not isinstance(krzywa, Part.Circle):
        raise ValueError("Wskaż krawędź okręgu, kliknij ścianę albo zaznacz szkic.")
    srodek = V(krzywa.Center)
    try:
        kierunek = w_glab(obj.Shape, srodek, V(krzywa.Axis))
    except ValueError:
        raise ValueError("Ta krawędź otacza pustkę. Istniejący otwór gwintujesz przez jego ścianę walcową i „Z zaznaczenia”.") from None
    opis = f"{obj.Label} · {nazwa} · okrąg Ø {2*krzywa.Radius:.3f}".replace(".", ",")
    return Wskazanie(_body(obj), obj, polozenia=(uklad(srodek, kierunek),),
                     srednica_mm=2 * krzywa.Radius, opis=opis)


def z_elementu(obj, nazwa, punkt_globalny):
    """Kliknięcie w widoku: ściana daje punkt, krawędź okręgu jego środek."""
    if nazwa.startswith("Face"):
        return _ze_sciany(obj, nazwa, [punkt_globalny])
    if nazwa.startswith("Edge"):
        return _z_krawedzi(obj, nazwa)
    raise ValueError("Kliknij ścianę bryły lub krawędź okręgu.")


def pobierz_wskazanie(Gui):
    sel = Gui.Selection.getSelectionEx()
    if len(sel) != 1:
        raise ValueError("Zaznacz szkic z okręgami albo kliknij jedną ścianę bryły.")
    obj, nazwy = sel[0].Object, list(sel[0].SubElementNames)
    if obj.isDerivedFrom("Sketcher::SketchObject"):
        return ze_szkicu(obj, nazwy)
    if len(nazwy) != 1:
        raise ValueError("Kliknij dokładnie jedną ścianę lub krawędź okręgu.")
    if nazwy[0].startswith("Face"):
        return _ze_sciany(obj, nazwy[0], list(sel[0].PickedPoints))
    if nazwy[0].startswith("Edge"):
        return _z_krawedzi(obj, nazwy[0])
    raise ValueError("Kliknij ścianę, krawędź okręgu albo zaznacz szkic.")
