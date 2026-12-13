"""Lokalny indeks biblioteki; pozycja referencyjna nie jest generatorem."""
import json
import re
import unicodedata
from pathlib import Path
from threadstudio_wymiary import RODZINY
from threadstudio_rodziny import RODZINY_UOGOLNIONE

KATALOG = Path(__file__).parent
MAPA = {
    "foto.m42": ("M", "M42x1"),
    "foto.t2": ("M", "M42x0.75"),
    "foto.tfl": ("M", "M35x0.75"),
    "foto.tfl2": ("M", "M48x0.75"),
    "mikro.m25": ("M", "M25x0.75"),
    "statyw.1_4": ("UNC", "1/4″-20 UNC"),
    "statyw.3_8": ("UNC", "3/8″-16 UNC"),
    "foto.c": ("UN", "C-mount 1″-32 UN"),
    "foto.cs": ("UN", "C-mount 1″-32 UN"),
}
# Rodzina w katalogu napędowym → rodzina generatora.
NAPEDOWE = {"tr": "Tr", "acme": "ACME", "rd": "Rd", "s": "S"}
# Grupa katalogu dla rodzin uogólnionych; złącza UN trafiają do hydrauliki.
GRUPY_RODZIN = {"ACME": "napedy", "STUB": "napedy", "S": "napedy", "Rd": "napedy", "Kw": "napedy",
                "UN": "hydraulika"}

def normalizuj(tekst):
    s = unicodedata.normalize("NFKD", str(tekst).casefold())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", "", s.replace("×", "x").replace(",", "."))

def _czytaj(nazwa):
    return json.loads((KATALOG / nazwa).read_text(encoding="utf-8"))

def pozycje():
    s = _czytaj("katalog_specjalny.json")
    n = _czytaj("katalog_napedowy.json")
    wynik = []
    grupy = {g["id"]:g["nazwy"] for g in s["grupy"]}
    for w in s["wpisy"]:
        cel = MAPA.get(w["id"])
        wynik.append({"id":w["id"], "nazwa":w["nazwa"], "grupa":w["grupa"],
                      "szukaj": " ".join(w.get("aliasy", [])),
                      "cel":cel, "status":w["status"],
                      "grafika":"kategorie/"+w["grupa"]+".svg"})
    for w in n["rozmiary"]:
        rodzina = NAPEDOWE.get(w.get("rodzina"))
        cel = (rodzina, w["id"]) if rodzina and w["id"] in RODZINY[rodzina] else None
        r = RODZINY_UOGOLNIONE.get(rodzina)
        wynik.append({"id":w["id"],"nazwa":w["id"],"grupa":"napedy",
                      "szukaj":f"{r.nazwa} {r.norma}" if r else w.get("rodzina",w.get("typ","")),
                      "cel":cel,"status":w["status"],
                      "grafika":f"profile/auto/{rodzina}.svg" if r else "kategorie/napedy.svg"})
    wynik += _wpisy_rodzin(n)
    for r in RODZINY["PG"]:
        wynik.append({"id":"elektro."+r,"nazwa":r,"grupa":"elektro","szukaj":"pancerny DIN 40430",
                      "cel":("PG",r),"status":"profil_przyblizony","grafika":"kategorie/elektro.svg"})
    for r in (12,16,20,25,32,40,50,63):
        nazwa=f"M{r}x1.5"
        wynik.append({"id":"elektro."+nazwa,"nazwa":nazwa,"grupa":"elektro","szukaj":"dlawnica",
                      "cel":("M",nazwa),"status":"profil_przyblizony","grafika":"kategorie/elektro.svg"})
    for r in RODZINY["G"]:
        for grupa in ("hydraulika","pneumatyka","rury"):
            wynik.append({"id":grupa+"."+r,"nazwa":r,"grupa":grupa,"szukaj":"BSPP ISO 228",
                          "cel":("G",r),"status":"profil_przyblizony","grafika":"kategorie/"+grupa+".svg"})
    return grupy, wynik

def _wpisy_rodzin(napedowy):
    """Rozmiary rodzin uogólnionych, których nie ma w katalogu napędowym."""
    juz = {w["id"] for w in napedowy["rozmiary"]}
    wynik = []
    for r in RODZINY_UOGOLNIONE.values():
        grupa = GRUPY_RODZIN.get(r.id, "inne")
        for nazwa in r.rozmiary:
            if nazwa in juz:
                continue
            wynik.append({"id": f"{grupa}.{r.id}.{nazwa}", "nazwa": nazwa, "grupa": grupa,
                          "szukaj": f"{r.nazwa} {r.norma}", "cel": (r.id, nazwa),
                          "status": r.statusy.get(nazwa, r.status), "grafika": f"profile/auto/{r.id}.svg"})
    return wynik


def filtruj(wpisy, grupa="", tekst=""):
    q = normalizuj(tekst)
    return [w for w in wpisy if (not grupa or w["grupa"]==grupa)
            and q in normalizuj(w["nazwa"]+" "+w["szukaj"]+" "+w["grupa"])]


def menu_generatora() -> tuple[dict, list]:
    """Zachowaj pełny indeks w pozycje(), a w panelu tylko obsługiwane cele."""
    grupy, wpisy = pozycje()
    menu = []
    for wpis in wpisy:
        if not wpis["cel"]:
            continue
        rodzina, rozmiar = wpis["cel"]
        if rozmiar in RODZINY.get(rodzina, {}):
            menu.append(wpis)
    # Przykłady z udokumentowanym rozmiarem. Generują wyłącznie sam gwint.
    grupy["radio"]={"pl":"Radio i RF","en":"Radio and RF"}
    zastosowania = [
        ("rowery","Oś przelotowa","M",n,"rower thru axle Robert Axle")
        for n in ("M12x1","M12x1.5","M12","M14x1.5","M15x1","M15x1.5")]
    zastosowania.extend([
        ("auto","Sonda lambda LSU 4.9","M","M18x1.5","motoryzacja Bosch wydech"),
        ("auto","Sonda Mini-LSU 4.9","M","M16x1.5","lambda motoryzacja Bosch"),
        ("radio","Złącze 4.3-10","M","M20x1","radiowe RF FMCN1921 antena"),
        ("gazy","Manometr 111.10 / 111.12","G","G 1/4","gazy WIKA manometr G ¼ B"),
        ("foto","S-mount","M","M12x0.5","kamera fotografia obiektyw S mount")])
    for grupa,opis,rodzina,n,aliasy in zastosowania:
        oznaczenie = "M12×1,75" if n=="M12" else n.replace("x","×").replace(".",",")
        menu.append(dict(id=grupa+"."+n,nazwa=opis+" · "+oznaczenie,grupa=grupa,
                         szukaj=aliasy,cel=(rodzina,n),status="profil_przyblizony",
                         grafika="kategorie/"+("elektro" if grupa=="radio" else grupa)+".svg"))
    aktywne = {w["grupa"] for w in menu}
    return {k: v for k, v in grupy.items() if k in aktywne}, menu


def ilustracje(wpis: dict) -> list[str]:
    """Zdjęcie tylko dla właściwego zastosowania, potem schemat grupy."""
    if not wpis["cel"]:
        foto = wpis.get("dane", {}).get("zdjecie")
        return ([f"zdjecia/{foto}.jpg"] if foto else []) + [wpis["grafika"]]
    zdjecie = {"foto.m42": "foto_m42", "elektro.M16x1.5": "elektro_m16"}.get(wpis["id"])
    if wpis["grupa"] == "auto":
        zdjecie="motor_sonda_lambda"
    if wpis["cel"][0] == "PG":
        return ["przyklady/dlawik.jpg",wpis["grafika"]]
    if wpis["cel"][0] == "Tr":
        zdjecie = "tr"
    if wpis["cel"][0] in RODZINY_UOGOLNIONE:
        zdjecie = {"ACME": "acme", "STUB": "acme"}.get(wpis["cel"][0], zdjecie)
        if wpis["cel"][0] == "UN":
            zdjecie = "foto_c_cs" if "C-mount" in wpis["nazwa"] else "jic"
        return ([f"zdjecia/{zdjecie}.jpg"] if zdjecie else []) + [f"profile/auto/{wpis['cel'][0]}.svg"]
    return ([f"zdjecia/{zdjecie}.jpg"] if zdjecie else []) + [wpis["grafika"]]


def menu_informacyjne():
    """Uzupełnienia badawcze: nigdy nie zwracają celu modelowania."""
    grupy, wpisy = pozycje()
    dane = _czytaj("katalog_polaczen.json")
    specjalny = _czytaj("katalog_specjalny.json")
    surowe = {w["id"]: w for w in specjalny["wpisy"]}
    zrodla = specjalny.get("zrodla", {})
    grupy.update({"bagnety": {"pl": "Bagnety fotograficzne", "en": "Lens bayonets"},
                  "opakowania": {"pl": "Butelki i zamknięcia", "en": "Bottles and closures"}})
    menu = []
    for wpis in wpisy:
        if wpis["cel"]:
            continue
        w = dict(wpis)
        z = surowe.get(w["id"], {})
        if z.get("typ") == "bagnet":
            w.update(grupa="bagnety", grafika="kategorie/bagnety.svg")
            w["szukaj"] += " bagnet obiektyw aparat adapter"
            w["dane"] = {**z, **dane["uzupelnienia_bagnetow"].get(w["id"], {})}
        else:
            w["dane"] = z
        w["dane"] = dict(w["dane"])
        w["dane"]["zrodla"] = [zrodla.get(z, z) for z in w["dane"].get("zrodla", [])]
        menu.append(w)
    for w in dane["nowe"]:
        menu.append(dict(id=w["id"], nazwa=w["nazwa"], grupa=w["grupa"],
                         szukaj=" ".join(w.get("aliasy", [])), cel=None,
                         status="informacyjny", grafika="kategorie/"+w["grupa"]+".svg", dane=w))
    aktywne = {w["grupa"] for w in menu}
    return {k:v for k,v in grupy.items() if k in aktywne}, menu


def opis_informacyjny(wpis):
    dane = wpis.get("dane", {})
    pola = (("odleglosc_rejestrowa_mm", "Odległość rejestrowa", "mm"),
            ("srednica_przeswitu_mm", "Prześwit", "mm"),
            ("rozmiar_nominalny_mm", "Rozmiar nominalny", "mm"),
            ("podzialka_mm", "Podziałka", "mm"),
            ("wysokosc_szyjki_mm", "Wysokość szyjki", "mm"),
            ("liczba_zaczepow", "Zaczepy", ""),
            ("kat_montazu_deg", "Obrót montażowy", "°"),
            ("zakres_deg", "Zakres kątowy", "°"))
    linie = ["Informacje — bez generatora."]
    for klucz, etykieta, jednostka in pola:
        wartosc = dane.get(klucz)
        if wartosc is not None:
            linie.append(f"{etykieta}: {wartosc:g} {jednostka}".strip())
    linie.append(dane.get("pewnosc", "Brak potwierdzonego kompletnego profilu."))
    return "\n".join(linie)
