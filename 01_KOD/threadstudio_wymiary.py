"""Wymiary podstawowe, milimetry. Bez zależności od FreeCAD."""
from dataclasses import dataclass
from math import isfinite
from pathlib import Path
import json
from threadstudio_profile import trapezowe_wymiary
from threadstudio_rodziny import FORMY, RODZINY_UOGOLNIONE

METRYCZNE = {
    "M2": (2, .4), "M2.5": (2.5, .45), "M3": (3, .5),
    "M4": (4, .7), "M5": (5, .8), "M6": (6, 1),
    "M8": (8, 1.25), "M10": (10, 1.5), "M12": (12, 1.75),
    "M14": (14, 2), "M16": (16, 2), "M18": (18, 2.5),
    "M20": (20, 2.5), "M22": (22, 2.5), "M24": (24, 3),
    "M27": (27, 3), "M30": (30, 3.5),
    "M20x1": (20,1), "M12x1": (12,1), "M15x1": (15,1), "M15x1.5": (15,1.5),
    "M8x1": (8, 1), "M10x1": (10, 1), "M10x1.25": (10, 1.25),
    "M12x1.25": (12, 1.25), "M12x1.5": (12, 1.5),
    "M14x1.5": (14, 1.5), "M16x1.5": (16, 1.5),
    "M18x1.5": (18, 1.5), "M20x1.5": (20, 1.5),
    "M22x1.5": (22, 1.5), "M24x2": (24, 2),
}
# Średnica podstawowa i liczba zwojów na cal, ISO 228-1.
BSP = {
    "G 1/16": (7.723, 28), "G 1/8": (9.728, 28),
    "G 1/4": (13.157, 19), "G 3/8": (16.662, 19),
    "G 1/2": (20.955, 14), "G 3/4": (26.441, 14),
    "G 1": (33.249, 11), "G 1 1/4": (41.910, 11),
    "G 1 1/2": (47.803, 11), "G 2": (59.614, 11),
}
# Średnica zewnętrzna, TPI, podstawowa średnica rdzenia, DIN 40430.
PG = {
    "PG 7": (12.5, 20, 11.28), "PG 9": (15.2, 18, 13.86),
    "PG 11": (18.6, 18, 17.26), "PG 13.5": (20.4, 18, 19.06),
    "PG 16": (22.5, 18, 21.16), "PG 21": (28.3, 16, 26.78),
    "PG 29": (37, 16, 35.48), "PG 36": (47, 16, 45.48),
    "PG 42": (54, 16, 52.48), "PG 48": (59.3, 16, 57.78),
}
# Wczytujemy wyłącznie pozycje Tr o obsługiwanej podziałce.
def _trapezowe():
    wynik = {}
    dane = json.loads(Path(__file__).with_name("katalog_napedowy.json").read_text(encoding="utf-8"))
    for w in dane["rozmiary"]:
        if w.get("rodzina") != "tr":
            continue
        d, p = w["d_mm"], w["p_mm"]
        try:
            trapezowe_wymiary(d, p)
        except ValueError:
            continue
        wynik[w["id"]] = (d, p)
    return wynik

METRYCZNE.update({f"M{d}x1.5": (d,1.5) for d in (12,16,20,25,32,40,50,63)})
METRYCZNE.update({"M42x1": (42,1), "M42x0.75": (42,.75), "M12x0.5": (12,.5),
                  "M25x0.75": (25,.75), "M35x0.75": (35,.75), "M48x0.75": (48,.75)})
TRAPEZOWE = _trapezowe()
RODZINY = {"M": METRYCZNE, "G": BSP, "PG": PG, "Tr": TRAPEZOWE}
NAZWY_RODZIN = (("Metryczny M / MF", "M"), ("Rurowy BSPP / G", "G"),
                ("Pancerny PG", "PG"), ("Trapezowy Tr", "Tr"))
DOMYSLNE_ROZMIARY = {"M": "M12", "G": "G 1/2", "PG": "PG 16", "Tr": "Tr16x4"}


def _dolacz_rodziny_uogolnione():
    """Rodziny z katalog_rodzin.json po historycznych; kolejność menu jak w pliku."""
    for r in RODZINY_UOGOLNIONE.values():
        RODZINY[r.id] = r.rozmiary
        DOMYSLNE_ROZMIARY[r.id] = r.domyslny
    return tuple((r.nazwa, r.id) for r in RODZINY_UOGOLNIONE.values())


NAZWY_RODZIN += _dolacz_rodziny_uogolnione()
OPERACJE = ("Walek", "Rurka", "Tuleja", "Otwor slepy")
REPREZENTACJE = ("Uproszczona", "Modelowana M (eksperymentalna)", "Modelowana (eksperymentalna)")


@dataclass(frozen=True)
class Wymiary:
    srednica_mm: float
    podzialka_mm: float
    rdzen_zew_mm: float
    rdzen_wew_mm: float
    kat_deg: float
    granica_wew_mm: float = 0.0


def wymiary(rodzina: str, rozmiar: str) -> Wymiary:
    try:
        dane = RODZINY[rodzina][rozmiar]
    except KeyError as blad:
        raise ValueError("Nieznany rozmiar gwintu w wybranej rodzinie.") from blad
    if rodzina in RODZINY_UOGOLNIONE:
        return _wymiary_formy(FORMY[RODZINY_UOGOLNIONE[rodzina].forma], *dane)
    if rodzina == "M":
        d, p = dane
        return Wymiary(d, p, d - 1.226869*p, d - 1.082532*p, 60)
    if rodzina == "Tr":
        d, p = dane
        rz, rw, gw = trapezowe_wymiary(d,p)
        return Wymiary(d,p,rz,rw,30,gw)
    if rodzina == "G":
        d, tpi = dane
        p = 25.4/tpi
        rdzen = d - 2*0.640327*p
        return Wymiary(d, p, rdzen, rdzen, 55)
    d, tpi, rdzen = dane
    return Wymiary(d, 25.4/tpi, rdzen, rdzen, 80)


def _wymiary_formy(f, d, p):
    """Średnice z zarysu podstawowego; granica_wew tylko gdy D4 > d (luz ac)."""
    granica = d + 2*f.ac*p if f.ac else 0.0
    return Wymiary(d, p, d - 2*f.h3*p, d - 2*f.H1*p, f.kat_deg, granica)


@dataclass(frozen=True)
class Parametry:
    rodzina: str = "M"
    rozmiar: str = "M12"
    operacja: str = "Rurka"
    wysokosc_mm: float = 20.0
    dlugosc_mm: float = 20.0
    srednica_dodatkowa_mm: float = 6.0
    glebokosc_mm: float = 15.0
    luz_promieniowy_mm: float = 0.0
    lewy: bool = False
    reprezentacja: str = "Uproszczona"
    dobor: str = "reczny"
    scianka_mm: float = 2.0
    procent: float = 55.0
    faza: bool = False
    rowek: bool = False
    szerokosc_rowka_mm: float = 1.0
    luz_rowka_mm: float = 0.1


@dataclass(frozen=True)
class Geometria:
    zew_mm: float
    otwor_mm: float
    rdzen_mm: float
    granica_gwintu_mm: float
    scianka_mm: float
    faza_mm: float = 0
    srednica_rowka_mm: float = 0


def dobierz(p: Parametry, w: Wymiary) -> float:
    """Ścianka promieniowa od dna zwoju, bez osłabienia przez rowek."""
    if p.operacja == "Walek" or p.dobor == "reczny":
        return p.srednica_dodatkowa_mm
    rdzen = w.rdzen_zew_mm - 2*p.luz_promieniowy_mm
    granica = (w.granica_wew_mm or w.srednica_mm) + 2*p.luz_promieniowy_mm
    if p.dobor == "scianka":
        if not isfinite(p.scianka_mm) or p.scianka_mm <= 0:
            raise ValueError("Grubość ścianki musi być dodatnia.")
        if p.operacja == "Rurka":
            if rdzen-2*p.scianka_mm < 0.01:
                raise ValueError(f"Brak otworu. Zmniejsz ściankę do maks. {(rdzen-0.01)/2:.5f} mm lub wybierz większy gwint.")
            return rdzen - 2*p.scianka_mm
        return granica + 2*p.scianka_mm
    if p.dobor == "auto":
        if p.operacja == "Rurka":
            if not 0 < p.procent < 100:
                raise ValueError("Ustaw procent średnicy rdzenia między 0 a 100.")
            return round(rdzen*p.procent/100,3)
        return round(granica+2*max(2,w.podzialka_mm),3)
    raise ValueError("Wybierz sposób doboru średnicy.")


def rozwiaz(p: Parametry) -> Geometria:
    w = wymiary(p.rodzina, p.rozmiar)
    if p.operacja not in OPERACJE or p.reprezentacja not in REPREZENTACJE:
        raise ValueError("Nieobsługiwana operacja lub reprezentacja.")
    liczby = (p.wysokosc_mm, p.dlugosc_mm, p.srednica_dodatkowa_mm,
              p.glebokosc_mm, p.luz_promieniowy_mm)
    if not all(isfinite(x) for x in liczby):
        raise ValueError("Wprowadź skończone wartości liczbowe.")
    if not 0 < p.dlugosc_mm <= p.wysokosc_mm:
        raise ValueError(f"Gwint ma {p.dlugosc_mm:g} mm. Ustaw długość od 0,001 do {p.wysokosc_mm:g} mm lub zwiększ wysokość bryły.")
    if not 0 <= p.luz_promieniowy_mm < w.podzialka_mm/4:
        raise ValueError(f"{p.rozmiar} wymaga luzu od 0 do poniżej {w.podzialka_mm/4:.5g} mm. Zmień luz w ustawieniach.")
    if p.reprezentacja != "Uproszczona":
        if p.reprezentacja == REPREZENTACJE[1] and p.rodzina != "M":
            raise ValueError("Modelowanie G i PG nie jest jeszcze dostępne.")
        pole = "wysokość bryły" if p.operacja in ("Walek", "Rurka") else "długość gwintu"
        if p.dlugosc_mm / w.podzialka_mm > 30:
            raise ValueError(f"{p.rozmiar} · przekroczono 30 zwojów. Skróć {pole} do {30*w.podzialka_mm:.6g} mm lub wybierz model bez zwojów.")
        if p.dlugosc_mm < w.podzialka_mm:
            raise ValueError(f"{p.rozmiar} · za mało miejsca na zwój. Zwiększ {pole} do co najmniej {w.podzialka_mm:.6g} mm.")
        if p.operacja in ("Walek", "Rurka") and p.dlugosc_mm != p.wysokosc_mm:
            raise ValueError("Próba gwintu zewnętrznego wymaga pełnej długości.")
    dodatkowa = dobierz(p,w)
    luz = 2*p.luz_promieniowy_mm
    if p.operacja in ("Walek", "Rurka"):
        zew = w.srednica_mm - luz
        rdzen = w.rdzen_zew_mm - luz
        otwor = dodatkowa if p.operacja == "Rurka" else 0
        if rdzen <= 0 or otwor < 0 or (p.operacja == "Rurka" and otwor <= 0):
            raise ValueError("Nieprawidłowa średnica rdzenia lub otworu.")
        scianka = (rdzen - otwor)/2
        granica = zew
    else:
        zew = dodatkowa
        rdzen = w.rdzen_wew_mm + luz
        otwor = rdzen
        granica = (w.granica_wew_mm or w.srednica_mm) + luz
        scianka = (zew - granica)/2
        if p.operacja == "Otwor slepy" and not (
            0 < p.dlugosc_mm < p.glebokosc_mm < p.wysokosc_mm
        ):
            raise ValueError(f"Otwór ma {p.glebokosc_mm:g} mm. Ustaw głębokość większą niż długość gwintu ({p.dlugosc_mm:g} mm) i mniejszą niż wysokość ({p.wysokosc_mm:g} mm).")
    if scianka <= 0:
        if p.operacja == "Rurka":
            raise ValueError(f"Otwór Ø {otwor:g} mm przebiłby gwint. Ustaw średnicę poniżej {rdzen:.6g} mm lub włącz dobór automatyczny.")
        raise ValueError(f"Gwint przebiłby ściankę. Ustaw średnicę zewnętrzną powyżej {granica:.6g} mm lub włącz dobór automatyczny.")
    faza = 0.0
    rowek = 0.0
    if p.faza:
        # Faza wejściowa 45° przekracza dno o maks. 5% skoku i 10% ścianki.
        faza = (granica-rdzen)/2 + min(0.05*w.podzialka_mm, scianka*0.1)
        if faza >= p.dlugosc_mm or faza >= p.wysokosc_mm:
            raise ValueError("Zbyt krótki gwint na fazę wejściową. Zwiększ długość.")
    if p.rowek:
        if p.operacja != "Otwor slepy":
            raise ValueError("Rowek końcowy wymaga otworu ślepego.")
        wolne = p.glebokosc_mm - p.dlugosc_mm
        if not 0 < p.szerokosc_rowka_mm < wolne:
            raise ValueError(f"Za mało miejsca pod gwintem. Ustaw szerokość rowka poniżej {wolne:g} mm lub pogłęb otwór.")
        if not 0 < p.luz_rowka_mm < scianka:
            raise ValueError(f"Ustaw głębokość rowka od dna zwoju powyżej 0 i poniżej {scianka:.5g} mm.")
        rowek = granica + 2*p.luz_rowka_mm
    return Geometria(zew, otwor, rdzen, granica, scianka, faza, rowek)
