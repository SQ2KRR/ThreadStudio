"""Rodziny gwintów z zarysem uogólnionym. Dane w katalog_rodzin.json; bez FreeCAD.

M, G, PG i Tr mają zarysy historyczne w threadstudio_profile i tu nie występują,
żeby zapisane dokumenty przeliczały się identycznie.
"""
from dataclasses import dataclass
from pathlib import Path
import json

CAL_MM = 25.4


@dataclass(frozen=True)
class Forma:
    """Zarys podstawowy w ułamkach podziałki P; kąty to połowy kąta zarysu."""
    kat_lewy_deg: float
    kat_prawy_deg: float
    h_zew: float            # (d − d2) / 2
    h3: float               # (d − d3) / 2, gwint zewnętrzny
    H1: float               # (d − D1) / 2, gwint wewnętrzny
    ac: float = 0.0         # (D4 − d) / 2
    r_dna_zew: float = 0.0
    r_wierzcholka_zew: float = 0.0
    r_dna_wew: float = 0.0
    r_wierzcholka_wew: float = 0.0

    @property
    def kat_deg(self):
        return self.kat_lewy_deg + self.kat_prawy_deg


@dataclass(frozen=True)
class Rodzina:
    id: str
    nazwa: str
    norma: str
    forma: str
    status: str
    uwaga: str
    zastosowania: str
    domyslny: str
    rozmiary: dict          # oznaczenie → (d mm, P mm)
    statusy: dict           # oznaczenie → status, gdy inny niż rodziny
    zrodla: tuple


def _rozmiary(lista):
    rozmiary, statusy = {}, {}
    for w in lista:
        d = w["d_cal"] * CAL_MM if "d_cal" in w else w["d_mm"]
        p = CAL_MM / w["tpi"] if "tpi" in w else w["p_mm"]
        rozmiary[w["id"]] = (round(d, 6), round(p, 6))
        if "status" in w:
            statusy[w["id"]] = w["status"]
    return rozmiary, statusy


def _wczytaj():
    dane = json.loads(Path(__file__).with_name("katalog_rodzin.json").read_text(encoding="utf-8"))
    pola = Forma.__dataclass_fields__
    formy = {k: Forma(**{p: v for p, v in f.items() if p in pola}) for k, f in dane["formy"].items()}
    rodziny = {}
    for r in dane["rodziny"]:
        rozmiary, statusy = _rozmiary(r["rozmiary"])
        uwaga = dane["formy"][r["forma"]].get("uwaga", "")
        rodziny[r["id"]] = Rodzina(r["id"], r["nazwy"]["pl"], r["norma"], r["forma"], r["status"], uwaga,
                                   r["zastosowania_pl"], r["domyslny"], rozmiary, statusy, tuple(r["zrodla"]))
    return dane, formy, rodziny


DANE, FORMY, RODZINY_UOGOLNIONE = _wczytaj()


def forma_rodziny(rodzina):
    r = RODZINY_UOGOLNIONE.get(rodzina)
    return FORMY[r.forma] if r else None


def status_pozycji(rodzina, rozmiar):
    r = RODZINY_UOGOLNIONE[rodzina]
    return r.statusy.get(rozmiar, r.status)


def ostrzezenie(rodzina, rozmiar):
    """Krótka informacja o pewności danych do paska stanu; pusty tekst dla danych potwierdzonych."""
    r = RODZINY_UOGOLNIONE.get(rodzina)
    if r is None:
        return ""
    status = status_pozycji(rodzina, rozmiar)
    opis = DANE["status_danych"].get(status, status)
    if status == "potwierdzone":
        return ""
    return f"{r.norma} · dane: {status.replace('_', ' ')}. {opis} {r.uwaga}".strip()
