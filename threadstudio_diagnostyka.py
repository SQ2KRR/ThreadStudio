"""Diagnostyka na żądanie. Nie zapisuje historii ani danych dokumentu."""


def raport(p, status: str, wersja: str, powierzchnia: bool) -> str:
    zrodlo = "Powierzchnia" if powierzchnia else {
        "Walek": "Walec zewnętrzny", "Rurka": "Rura zewnętrzna",
        "Tuleja": "Rura wewnętrzna", "Otwor slepy": "Walec z otworem ślepym"
    }[p.operacja]
    wiersze = [f"Thread Studio 0.5.2-dev-katalog1 · FreeCAD {wersja}", status,
               f"{zrodlo} · {p.rozmiar} · {p.reprezentacja}",
               f"Długość gwintu {p.dlugosc_mm:g} mm · luz {p.luz_promieniowy_mm:g} mm",
               "Kierunek lewy" if p.lewy else "Kierunek prawy"]
    if not powierzchnia:
        wiersze.append(f"Wysokość {p.wysokosc_mm:g} mm")
        if p.operacja != "Walek":
            wiersze.append(f"Średnica dodatkowa {p.srednica_dodatkowa_mm:g} mm")
        if p.operacja == "Otwor slepy":
            wiersze.append(f"Głębokość {p.glebokosc_mm:g} mm")
    return "\n".join(wiersze)
