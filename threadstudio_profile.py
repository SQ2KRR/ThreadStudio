"""Zarysy narzędzi śrubowych w płaszczyźnie osiowej (mm).

M, G, PG, Tr: historyczne trapezy z płaskim dnem (nie zmieniamy, żeby zapisane
dokumenty przeliczały się identycznie). Pozostałe rodziny: zarys uogólniony
z threadstudio_rodziny — boki zakotwiczone na średnicy podziałowej, łuki styczne
w dnie i na wierzchołku, boki niesymetryczne.
Punkt zarysu to (promień, przesunięcie osiowe t).
"""
from dataclasses import dataclass
from math import atan2, cos, isfinite, pi, radians, sin, tan
from threadstudio_rodziny import forma_rodziny

# Rowek przy otwarciu nie szerszy niż 2 × 0,49 P: sąsiednie zwoje narzędzia się nie stykają.
LIMIT_BOKU = 0.49
SEGMENTY_LUKU = 5


@dataclass(frozen=True)
class Zarys:
    punkty: tuple[tuple[float, float], ...]
    promien_helisy_mm: float
    podzialka_mm: float


def zarys_narzedzia(podzialka, kat, rdzen, granica, wewnetrzny, rodzina):
    """Punkty (promień, przesunięcie osiowe), z zakładem w pustą przestrzeń."""
    if not all(isfinite(x) for x in (podzialka, kat, rdzen, granica)):
        raise ValueError("Nieskończony parametr zarysu.")
    forma = forma_rodziny(rodzina)
    if forma is not None:
        return zarys_formy(forma, podzialka, rdzen, granica, wewnetrzny)
    if not (podzialka > 0 and 0 < kat < 180 and 0 < rdzen < granica):
        raise ValueError("Nieprawidłowe wymiary zarysu.")
    eps = podzialka * .02
    r1 = rdzen / 2 - (eps if wewnetrzny else 0)
    r2 = granica / 2 + (0 if wewnetrzny else eps)
    if r1 <= 0:
        raise ValueError("Narzędzie przekracza oś gwintu.")
    # Płaskie dna: model przybliżony; docelowo łuki i tolerancje normowe.
    pol_dna = podzialka * (.125 if rodzina == "Tr" else (1/16 if wewnetrzny else 1/12))
    bok = (r2-r1)*tan(radians(kat/2))
    if rodzina == "PG":
        pol_dna = min(pol_dna, (podzialka*.49-bok)*.8)
    if pol_dna <= 0:
        raise ValueError("Brak miejsca na dno profilu.")
    pol_otwarcia = pol_dna + bok
    if 2*pol_otwarcia >= podzialka:
        raise ValueError("Zarys przecina sąsiedni zwój.")
    pol1, pol2 = (pol_otwarcia, pol_dna) if wewnetrzny else (pol_dna, pol_otwarcia)
    return Zarys(((r1,-pol1),(r2,-pol2),(r2,pol2),(r1,pol1)), (r1+r2)/2, podzialka)


def trapezowe_wymiary(d, p):
    """Wymiary podstawowe Tr; ograniczony zakres podziałek z tabeli luzu ac."""
    if not all(isfinite(x) for x in (d,p)) or not 0 < p < d:
        raise ValueError("Nieprawidłowy rozmiar Tr.")
    luzy = {1.5:.15, 2:.25, 3:.25, 4:.25, 5:.25, 6:.5, 7:.5, 8:.5, 9:.5, 10:.5, 12:.5}
    if p not in luzy:
        raise ValueError("Podziałka Tr poza zakresem zweryfikowanego modelu próbnego.")
    ac = luzy[p]
    if d <= p+2*ac:
        raise ValueError("Rdzeń Tr ma niedodatnią średnicę.")
    return d-p-2*ac, d-p, d+2*ac


# ── zarys uogólniony ─────────────────────────────────────────────

def _boki(forma, p, r_p, wewnetrzny):
    """Półszerokości rowka narzędzia (lewa, prawa) jako funkcje promienia; P/2 na podziałowej."""
    tl, tp = tan(radians(forma.kat_lewy_deg)), tan(radians(forma.kat_prawy_deg))
    if wewnetrzny:
        # Narzędzie wewnętrzne ma kształt zęba śruby: boki zamienione, zwęża się na zewnątrz.
        return (lambda r: p/4 - (r - r_p)*tp), (lambda r: p/4 - (r - r_p)*tl)
    return (lambda r: p/4 + (r - r_p)*tl), (lambda r: p/4 + (r - r_p)*tp)


def _uklad(forma, p, rdzen, granica, wewnetrzny):
    """Promień podziałowy, dno, wierzchołek, otwarcie i promienie łuków dla strony gwintu."""
    zaklad = p * .02
    if wewnetrzny:
        r_p = rdzen/2 + (forma.H1 - forma.h_zew)*p
        return r_p, granica/2, rdzen/2, rdzen/2 - zaklad, forma.r_dna_wew*p, forma.r_wierzcholka_wew*p
    r_p = granica/2 - forma.h_zew*p
    return r_p, rdzen/2, granica/2, granica/2 + zaklad, forma.r_dna_zew*p, forma.r_wierzcholka_zew*p


def zarys_formy(forma, podzialka, rdzen, granica, wewnetrzny):
    """Wielokąt narzędzia: otwarcie → wierzchołek → bok → dno → bok → wierzchołek → otwarcie."""
    p = podzialka
    if not (p > 0 and 0 < rdzen < granica):
        raise ValueError("Nieprawidłowe wymiary zarysu.")
    r_p, dno, wierzch, otwarcie, r_dna, r_wierz = _uklad(forma, p, rdzen, granica, wewnetrzny)
    lewa, prawa = _boki(forma, p, r_p, wewnetrzny)
    granica_boku = LIMIT_BOKU * p
    # Odcinek wierzchołka 0,01 P w pustej przestrzeni: na samym promieniu półfabrykatu
    # dałby powierzchnię pokrywającą się z walcem, a OCCT gubi wtedy część ubytku (próba Rd).
    naroznik = (wierzch + otwarcie) / 2 if r_wierz > 0 else wierzch
    if lewa(dno) + prawa(dno) <= 1e-6 * p:
        raise ValueError("Zarys za głęboki: boki przecinają się przed dnem.")
    if max(lewa(naroznik), prawa(naroznik)) >= granica_boku:
        raise ValueError("Zarys przecina sąsiedni zwój.")
    punkty, promienie = _wielokat(lewa, prawa, dno, naroznik, otwarcie, r_dna, r_wierz, granica_boku)
    # Łuki stykające się w dnie (Whitworth) zostawiają krawędź ~1e-6 P; OCCT nie przeciąga
    # takiego zarysu po helisie (MakeSolid: NotDone). Scalamy punkty bliższe niż 1e-4 P.
    wynik = _bez_powtorzen(_zaokraglij(punkty, promienie), p * 1e-4)
    promienie_r = [r for r, _ in wynik]
    return Zarys(tuple(wynik), (min(promienie_r) + max(promienie_r)) / 2, p)


def _strona(bok, znak, naroznik, otwarcie, r_wierz, granica_boku):
    """Jedna strona od otwarcia do narożnika wierzchołka: [(punkt, promień łuku)]."""
    if r_wierz <= 0:
        return [((otwarcie, znak * min(bok(otwarcie), granica_boku)), 0.0)]
    return [((otwarcie, znak * granica_boku), 0.0), ((naroznik, znak * granica_boku), 0.0),
            ((naroznik, znak * bok(naroznik)), r_wierz)]


def _wielokat(lewa, prawa, dno, naroznik, otwarcie, r_dna, r_wierz, granica_boku):
    """Wierzchołki przed zaokrągleniem i promienie łuków przypisane do ich indeksów."""
    kolejne = (_strona(lewa, -1, naroznik, otwarcie, r_wierz, granica_boku)
               + [((dno, -lewa(dno)), r_dna), ((dno, prawa(dno)), r_dna)]
               + _strona(prawa, 1, naroznik, otwarcie, r_wierz, granica_boku)[::-1])
    punkty = [punkt for punkt, _ in kolejne]
    promienie = {i: r for i, (_, r) in enumerate(kolejne) if r > 0}
    return punkty, promienie


def _jednostkowy(a, b):
    dr, dt = b[0] - a[0], b[1] - a[1]
    dlugosc = (dr*dr + dt*dt) ** .5
    return (dr/dlugosc, dt/dlugosc), dlugosc


def _luk(wierzcholek, poprzedni, nastepny, promien, max_przed, max_po):
    """Łuk styczny do obu krawędzi; promień zmniejszony, gdy krawędź jest za krótka."""
    (u1, d1), (u2, d2) = _jednostkowy(wierzcholek, poprzedni), _jednostkowy(wierzcholek, nastepny)
    kosinus = max(-1.0, min(1.0, u1[0]*u2[0] + u1[1]*u2[1]))
    kat = atan2((1 - kosinus*kosinus) ** .5, kosinus)
    if kat < 1e-6 or kat > pi - 1e-6:
        return [wierzcholek]
    styczna = min(promien / tan(kat/2), d1 * max_przed, d2 * max_po)
    promien = styczna * tan(kat/2)
    t1 = (wierzcholek[0] + u1[0]*styczna, wierzcholek[1] + u1[1]*styczna)
    t2 = (wierzcholek[0] + u2[0]*styczna, wierzcholek[1] + u2[1]*styczna)
    dwusieczna, _ = _jednostkowy((0, 0), (u1[0] + u2[0], u1[1] + u2[1]))
    odleglosc = promien / sin(kat/2)
    srodek = (wierzcholek[0] + dwusieczna[0]*odleglosc, wierzcholek[1] + dwusieczna[1]*odleglosc)
    a1 = atan2(t1[1] - srodek[1], t1[0] - srodek[0])
    a2 = atan2(t2[1] - srodek[1], t2[0] - srodek[0])
    roznica = (a2 - a1 + pi) % (2*pi) - pi
    return [(srodek[0] + promien*cos(a1 + roznica*k/SEGMENTY_LUKU),
             srodek[1] + promien*sin(a1 + roznica*k/SEGMENTY_LUKU)) for k in range(SEGMENTY_LUKU + 1)]


def _zaokraglij(punkty, promienie):
    """Krawędź dzielona przez dwa łuki oddaje każdemu najwyżej połowę długości."""
    n, wynik = len(punkty), []
    for i, punkt in enumerate(punkty):
        promien = promienie.get(i, 0.0)
        if promien <= 0:
            wynik.append(punkt)
            continue
        przed = .5 if (i - 1) % n in promienie else 1.0
        po = .5 if (i + 1) % n in promienie else 1.0
        wynik += _luk(punkt, punkty[i - 1], punkty[(i + 1) % n], promien, przed, po)
    return wynik


def _bez_powtorzen(punkty, tolerancja):
    wynik = []
    for punkt in punkty:
        if not wynik or abs(punkt[0] - wynik[-1][0]) + abs(punkt[1] - wynik[-1][1]) > tolerancja:
            wynik.append(punkt)
    if len(wynik) > 1 and abs(wynik[0][0] - wynik[-1][0]) + abs(wynik[0][1] - wynik[-1][1]) <= tolerancja:
        wynik.pop()
    return wynik


# ── objętość i obrys ─────────────────────────────────────────────

def _przytnij(punkty, granica, zachowaj_ponizej):
    """Sutherland–Hodgman względem prostej r = granica."""
    def wewnatrz(p):
        return p[0] <= granica if zachowaj_ponizej else p[0] >= granica

    def przeciecie(a, b):
        u = (granica - a[0]) / (b[0] - a[0])
        return (granica, a[1] + u*(b[1] - a[1]))

    wynik = []
    for i, b in enumerate(punkty):
        a = punkty[i - 1]
        if wewnatrz(b):
            if not wewnatrz(a):
                wynik.append(przeciecie(a, b))
            wynik.append(b)
        elif wewnatrz(a):
            wynik.append(przeciecie(a, b))
    return wynik


def ubytek_zwojow(punkty, rdzen_mm, granica_mm, podzialka_mm, dlugosc_mm):
    """Objętość w mm³ dla pełnego obwodu, bez zakładu poza materiałem.

    Ruch śrubowy zarysu leżącego w płaszczyźnie osiowej zakreśla na zwój 2π∬r dA,
    więc wynik jest dokładny dla dowolnego wielokąta (wcześniej: tylko trapez).
    """
    wielokat = _przytnij(_przytnij(list(punkty), rdzen_mm/2, False), granica_mm/2, True)
    moment = 0.0
    for i, (r2, t2) in enumerate(wielokat):
        r1, t1 = wielokat[i - 1]
        moment += (r1 + r2) * (r1*t2 - r2*t1)
    return abs(moment) / 6 * 2*pi * dlugosc_mm / podzialka_mm


def kontur(punkty, r_min, r_max):
    """Linia materiału jednego rowka: część obrysu narzędzia w paśmie promieni, od −t do +t."""
    tol = 1e-9 * max(1.0, r_max)

    def wewnatrz(p):
        return r_min - tol <= p[0] <= r_max + tol

    def na_brzegu(a, b):
        brzeg = r_max if max(a[0], b[0]) > r_max + tol else r_min
        u = (brzeg - a[0]) / (b[0] - a[0])
        return (brzeg, a[1] + u*(b[1] - a[1]))

    n = len(punkty)
    start = next(i for i in range(n) if not wewnatrz(punkty[i]) and wewnatrz(punkty[(i + 1) % n]))
    linia = []
    for k in range(n):
        a, b = punkty[(start + k) % n], punkty[(start + k + 1) % n]
        if wewnatrz(b):
            linia.append(na_brzegu(a, b) if not wewnatrz(a) else b)
            if not wewnatrz(a):
                linia.append(b)
        elif wewnatrz(a):
            linia.append(na_brzegu(a, b))
            break
    return linia if linia[0][1] <= linia[-1][1] else linia[::-1]
