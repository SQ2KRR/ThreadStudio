"""Karty SVG profilu gwintu, liczone z tego samego zarysu co bryła. Bez FreeCAD i Qt.

Śruba (miedź) u dołu, nakrętka (grafit) u góry, w skali jednego skoku na ⅓ szerokości.
"""
from threadstudio_profile import zarys_narzedzia, kontur
from threadstudio_rodziny import RODZINY_UOGOLNIONE, status_pozycji
from threadstudio_wymiary import wymiary

ROZMIAR = 300
SKOKI = 3
MIEDZ, GRAFIT, TLO, TEKST = "#D69B6A", "#5B6B7B", "#202832", "#F2F6FB"
NAZWY_STATUSU = {"potwierdzone": "dane potwierdzone", "wyprowadzone": "wzory z normy",
                 "zrodlo_wtorne": "tabele producentów", "przyblizone": "przybliżony",
                 "eksperymentalne": "eksperymentalny", "do_odbioru": "do odbioru"}


def _linia(rodzina, rozmiar, wewnetrzny):
    """Obrys materiału przez SKOKI rowków: [(t, r)] w mm."""
    w = wymiary(rodzina, rozmiar)
    rdzen = w.rdzen_wew_mm if wewnetrzny else w.rdzen_zew_mm
    granica = (w.granica_wew_mm or w.srednica_mm) if wewnetrzny else w.srednica_mm
    z = zarys_narzedzia(w.podzialka_mm, w.kat_deg, rdzen, granica, wewnetrzny, rodzina)
    rowek = kontur(z.punkty, rdzen / 2, granica / 2)
    p = w.podzialka_mm
    return [(k * p + t, r) for k in range(-1, SKOKI + 1) for r, t in rowek], w


def _wielokat(linia, do_r, skala, r0):
    """Ścieżka SVG: obrys zamknięty do promienia do_r; oś X wzdłuż gwintu, Y w górę."""
    punkty = linia + [(linia[-1][0], do_r), (linia[0][0], do_r)]
    return " ".join(f"{30 + (t + 0.0) * skala:.2f},{170 - (r - r0) * skala:.2f}" for t, r in punkty)


def svg_profilu(rodzina, rozmiar):
    zew, w = _linia(rodzina, rozmiar, False)
    wew, _ = _linia(rodzina, rozmiar, True)
    p = w.podzialka_mm
    skala = 80 / p
    r0 = w.srednica_mm / 2 - 0.9 * p          # poziom odniesienia rysunku
    sruba = _wielokat(zew, r0 - 0.5 * p, skala, r0)
    nakretka = _wielokat(wew, r0 + 1.6 * p, skala, r0)
    r = RODZINY_UOGOLNIONE.get(rodzina)
    tytul = r.nazwa if r else rodzina
    status = NAZWY_STATUSU.get(status_pozycji(rodzina, rozmiar), "") if r else ""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ROZMIAR} {ROZMIAR}" width="{ROZMIAR}" height="{ROZMIAR}">
<rect width="{ROZMIAR}" height="{ROZMIAR}" rx="14" fill="{TLO}"/>
<clipPath id="k"><rect x="30" y="60" width="240" height="160"/></clipPath>
<g clip-path="url(#k)">
<polygon points="{nakretka}" fill="{GRAFIT}"/>
<polygon points="{sruba}" fill="{MIEDZ}"/>
</g>
<text x="20" y="34" fill="{MIEDZ}" font-family="sans-serif" font-size="17" font-weight="bold">{_xml(tytul)}</text>
<text x="20" y="248" fill="{TEKST}" font-family="sans-serif" font-size="14">{_xml(rozmiar)}</text>
<text x="20" y="268" fill="{TEKST}" font-family="sans-serif" font-size="13">P {p:.3f} mm · {w.kat_deg:g}°{' · ' + (r.norma if r else '')}</text>
<text x="20" y="287" fill="#9FB0C0" font-family="sans-serif" font-size="12">{_xml(status)}</text>
</svg>
"""


def _xml(tekst):
    return str(tekst).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
