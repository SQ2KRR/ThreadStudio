"""Buduje katalog_rodzin.json. Uruchamiany raz przy przygotowaniu danych, nie przez dodatek."""
import json, sys
from fractions import Fraction
from pathlib import Path

CEL = Path(sys.argv[1])
NAP = json.loads((CEL.parent / "katalog_napedowy.json").read_text(encoding="utf-8"))

def cal(tekst):
    """'1-1/8' → 1.125; '#10' → 0.19."""
    if tekst.startswith("#"):
        return 0.060 + 0.013 * int(tekst[1:])
    calk, _, ulamek = tekst.partition("-") if "/" in tekst.partition("-")[2] else ("", "", tekst)
    return float(Fraction(calk or 0) + Fraction(ulamek))

def un(lista, seria):
    wynik = []
    for rozmiar, tpi in lista:
        znak = rozmiar if rozmiar.startswith("#") else rozmiar + "″"
        wynik.append({"id": f"{znak}-{tpi:g} {seria}", "d_cal": round(cal(rozmiar), 6), "tpi": tpi})
    return wynik

UNC = [("#1",64),("#2",56),("#3",48),("#4",40),("#5",40),("#6",32),("#8",32),("#10",24),("#12",24),
       ("1/4",20),("5/16",18),("3/8",16),("7/16",14),("1/2",13),("9/16",12),("5/8",11),("3/4",10),
       ("7/8",9),("1",8),("1-1/8",7),("1-1/4",7),("1-3/8",6),("1-1/2",6),("1-3/4",5),("2",4.5)]
UNF = [("#0",80),("#1",72),("#2",64),("#3",56),("#4",48),("#5",44),("#6",40),("#8",36),("#10",32),
       ("#12",28),("1/4",28),("5/16",24),("3/8",24),("7/16",20),("1/2",20),("9/16",18),("5/8",18),
       ("3/4",16),("7/8",14),("1",12),("1-1/8",12),("1-1/4",12),("1-3/8",12),("1-1/2",12)]
UNEF = [("#12",32),("1/4",32),("5/16",32),("3/8",32),("7/16",28),("1/2",28),("9/16",24),("5/8",24),
        ("3/4",20),("7/8",20),("1",20)]
JIC = [("-2","5/16",24),("-3","3/8",24),("-4","7/16",20),("-5","1/2",20),("-6","9/16",18),
       ("-8","3/4",16),("-10","7/8",14),("-12","1-1/16",12),("-14","1-3/16",12),("-16","1-5/16",12),
       ("-20","1-5/8",12),("-24","1-7/8",12),("-32","2-1/2",12)]
ORFS = [("-4","9/16",18,"do_odbioru"),("-6","11/16",16,"do_odbioru"),("-8","13/16",16,"do_odbioru"),
        ("-10","1",14,"do_odbioru"),("-12","1-3/16",12,"zrodlo_wtorne"),("-16","1-7/16",12,"zrodlo_wtorne"),
        ("-20","1-11/16",12,"zrodlo_wtorne"),("-24","2",12,"zrodlo_wtorne")]
BSW = [("1/8",40),("3/16",24),("1/4",20),("5/16",18),("3/8",16),("7/16",14),("1/2",12),("9/16",12),
       ("5/8",11),("11/16",11),("3/4",10),("13/16",10),("7/8",9),("15/16",9),("1",8),("1-1/8",7),
       ("1-1/4",7),("1-3/8",6),("1-1/2",6),("1-5/8",5),("1-3/4",5),("1-7/8",4.5),("2",4.5)]
BSF = [("3/16",32),("7/32",28),("1/4",26),("9/32",26),("5/16",22),("3/8",20),("7/16",18),("1/2",16),
       ("9/16",16),("5/8",14),("11/16",14),("3/4",12),("13/16",12),("7/8",11),("1",10),("1-1/8",9),
       ("1-1/4",9),("1-3/8",8),("1-1/2",8),("1-5/8",8),("1-3/4",7),("2",7)]
BA = [(0,1.00,6.00),(1,0.90,5.30),(2,0.81,4.70),(3,0.73,4.10),(4,0.66,3.60),(5,0.59,3.20),
      (6,0.53,2.80),(7,0.48,2.50),(8,0.43,2.20),(9,0.39,1.90),(10,0.35,1.70)]

def whit(lista, seria):
    return [{"id": f"{r}″ {seria}", "d_cal": round(cal(r), 6), "tpi": t} for r, t in lista]

def z_katalogu(rodzina, etykieta=None):
    wynik = []
    for w in NAP["rozmiary"]:
        if w.get("rodzina") != rodzina:
            continue
        d = w.get("d_mm", w.get("d_nominalne_mm"))
        poz = {"id": etykieta(w) if etykieta else w["id"], "d_mm": d}
        poz.update({"tpi": w["tpi"]} if "tpi" in w else {"p_mm": w["p_mm"]})
        wynik.append(poz)
    return wynik

FORMY = {
  "UN":   {"opis": "60°, zarys podstawowy ISO 68-1 / ASME B1.1", "kat_lewy_deg": 30, "kat_prawy_deg": 30,
           "h_zew": 0.324760, "h3": 0.613435, "H1": 0.541266, "ac": 0,
           "r_dna_zew": 0.144338, "status": "potwierdzone",
           "uwaga": "Zarys podstawowy bez klas 1A–3B. Dno śruby R = H/6 jak w ISO 68-1 (UNR)."},
  "W":    {"opis": "55° Whitworth, BS 84", "kat_lewy_deg": 27.5, "kat_prawy_deg": 27.5,
           "h_zew": 0.320164, "h3": 0.640327, "H1": 0.640327, "ac": 0,
           "r_dna_zew": 0.137329, "r_wierzcholka_zew": 0.137329,
           "r_dna_wew": 0.137329, "r_wierzcholka_wew": 0.137329, "status": "potwierdzone",
           "uwaga": "Wierzchołek zaokrąglony do 0,49 P szerokości rowka; pozostaje płaszczyzna ok. 0,02 P."},
  "BA":   {"opis": "47,5° British Association, BS 93", "kat_lewy_deg": 23.75, "kat_prawy_deg": 23.75,
           "h_zew": 0.3, "h3": 0.6, "H1": 0.6, "ac": 0,
           "r_dna_zew": 0.18083, "r_wierzcholka_zew": 0.18083,
           "r_dna_wew": 0.18083, "r_wierzcholka_wew": 0.18083, "status": "potwierdzone"},
  "ACME": {"opis": "29° ACME ogólnego przeznaczenia, ASME B1.5", "kat_lewy_deg": 14.5, "kat_prawy_deg": 14.5,
           "h_zew": 0.25, "h3": 0.5, "H1": 0.5, "ac": 0, "status": "wyprowadzone",
           "uwaga": "Zarys podstawowy, płaskie 0,3707 P; luzy klas 2G–5G ustaw luzem promieniowym."},
  "STUB": {"opis": "29° Stub ACME, ASME B1.8", "kat_lewy_deg": 14.5, "kat_prawy_deg": 14.5,
           "h_zew": 0.15, "h3": 0.3, "H1": 0.3, "ac": 0, "status": "wyprowadzone",
           "uwaga": "Zarys podstawowy, płaskie 0,4224 P; bez luzów klasy."},
  "S":    {"opis": "Piłowy 3°/30°, DIN 513", "kat_lewy_deg": 3, "kat_prawy_deg": 30,
           "h_zew": 0.375, "h3": 0.86777, "H1": 0.75, "ac": 0,
           "r_dna_zew": 0.12427, "status": "wyprowadzone",
           "uwaga": "Wzory DIN 513-1 za IS 4696-1: H1 = 0,75P, h3 = 0,86777P, R = 0,12427P. Bok nośny 3° po stronie +Z modelu."},
  "RD":   {"opis": "Okrągły 30°, DIN 405", "kat_lewy_deg": 15, "kat_prawy_deg": 15,
           "h_zew": 0.25, "h3": 0.55, "H1": 0.45, "ac": 0.05,
           "r_dna_zew": 0.23851, "r_wierzcholka_zew": 0.25597,
           "r_dna_wew": 0.23851, "r_wierzcholka_wew": 0.22105, "status": "przyblizone",
           "uwaga": "Źródła rozbieżne: tabela HUG podaje Ø zewn. śruby d + 0,1P, rdzeń d − P; tu d nominalne = Ø zewn. śruby, rdzeń d − 1,1P."},
  "KW":   {"opis": "Prostokątny (kwadratowy) 0°", "kat_lewy_deg": 0, "kat_prawy_deg": 0,
           "h_zew": 0.25, "h3": 0.5, "H1": 0.5, "ac": 0, "status": "eksperymentalne",
           "uwaga": "Brak normy: głębokość i szerokość rowka 0,5 P, zwyczajowo w napędach."}
}

ZRODLA = {
  "uts_wiki": "https://en.wikipedia.org/wiki/Unified_Thread_Standard",
  "bsw_wiki": "https://en.wikipedia.org/wiki/British_Standard_Whitworth",
  "bsf_torq": "https://torqbolt.com/bs-84-bsf-british-standard-fine-thread-dimensions-specifications",
  "bsf_tab": "https://www.scribd.com/document/320409661/10-1008-pdf",
  "ba_wiki": "https://en.wikipedia.org/wiki/British_Association_screw_threads",
  "jic_titan": "https://www.titanfittings.com/thread-charts/us-thread-chart",
  "jic_hd": "https://www.hydraulicsdirect.com/Fitting-Thread-Chart-s/1934.htm",
  "orfs_parker": "https://www.scribd.com/doc/218661945/Guida-Filettatute-Raccordi",
  "din513_is": "https://law.resource.org/pub/in/bis/S01/is.4696.1.2004.pdf",
  "din405_hug": "https://www.hug-technik.com/media/c8/b1/8f/1691997659/Rundgewinde DIN 405.pdf",
  "acme": "https://www.roton.com/products/acme-lead-screws-nuts/engineering-data/",
}

def rodzina(id_, pl, en, norma, forma, status, zrodla, rozmiary, zastosowania, domyslny):
    return {"id": id_, "nazwy": {"pl": pl, "en": en}, "norma": norma, "forma": forma,
            "status": status, "zrodla": zrodla, "zastosowania_pl": zastosowania,
            "domyslny": domyslny, "rozmiary": rozmiary}

kw = []
for w in NAP["rozmiary"]:
    if w.get("rodzina") == "tr":
        kw.append({"id": "Kw" + w["id"][2:], "d_mm": w["d_mm"], "p_mm": w["p_mm"]})

RODZINY = [
  rodzina("UNC", "UNC — calowy zwykły", "Unified coarse", "ASME B1.1", "UN", "potwierdzone", ["uts_wiki"],
          un(UNC, "UNC"), "Śruby calowe, statywy foto 1/4″-20 i 3/8″-16, maszyny z USA", "1/4″-20 UNC"),
  rodzina("UNF", "UNF — calowy drobnozwojny", "Unified fine", "ASME B1.1", "UN", "potwierdzone", ["uts_wiki"],
          un(UNF, "UNF"), "Lotnictwo, motoryzacja USA, złącza hydrauliczne", "1/4″-28 UNF"),
  rodzina("UNEF", "UNEF — calowy bardzo drobny", "Unified extra fine", "ASME B1.1", "UN", "potwierdzone",
          ["uts_wiki"], un(UNEF, "UNEF"), "Cienkościenne tuleje, optyka, przyrządy", "1/4″-32 UNEF"),
  rodzina("UN", "UN — stały skok i złącza", "Unified constant pitch", "ASME B1.1 / SAE J514 / J1453", "UN",
          "zrodlo_wtorne", ["uts_wiki", "jic_titan", "jic_hd", "orfs_parker"],
          [{"id": "C-mount 1″-32 UN", "d_cal": 1.0, "tpi": 32}]
          + [{"id": f"JIC {k} {r}″-{t} {'UNF' if (r, t) in UNF else 'UN'}", "d_cal": round(cal(r), 6), "tpi": t}
             for k, r, t in JIC]
          + [{"id": f"ORFS {k} {r}″-{t} {'UNF' if (r, t) in UNF else 'UN'}", "d_cal": round(cal(r), 6), "tpi": t,
              "status": s} for k, r, t, s in ORFS],
          "Hydraulika SAE: JIC 37°, ORFS; kamery przemysłowe C/CS-mount", "JIC -6 9/16″-18 UNF"),
  rodzina("BSW", "BSW — Whitworth zwykły", "British Standard Whitworth", "BS 84", "W", "potwierdzone",
          ["bsw_wiki"], whit(BSW, "BSW"), "Starsze maszyny brytyjskie i europejskie, statywy 3/8″", "1/4″ BSW"),
  rodzina("BSF", "BSF — Whitworth drobnozwojny", "British Standard Fine", "BS 84", "W", "potwierdzone",
          ["bsf_torq", "bsf_tab"], whit(BSF, "BSF"), "Motocykle i samochody brytyjskie sprzed 1970", "1/4″ BSF"),
  rodzina("BA", "BA — British Association", "British Association", "BS 93", "BA", "potwierdzone", ["ba_wiki"],
          [{"id": f"{n}BA", "d_mm": d, "p_mm": p} for n, p, d in BA], "Elektronika, zegarmistrzostwo, modelarstwo", "4BA"),
  rodzina("ACME", "ACME — trapezowy calowy", "Acme general purpose", "ASME B1.5", "ACME", "wyprowadzone",
          ["acme"], z_katalogu("acme"), "Śruby pociągowe i podnośniki (USA)", "ACME-1-5"),
  rodzina("STUB", "Stub ACME — obniżony", "Stub Acme", "ASME B1.8", "STUB", "przyblizone", ["acme"],
          z_katalogu("acme", lambda w: "Stub" + w["id"][4:]), "Śruby o płytkim zarysie, cienkie ścianki",
          "Stub-1-5"),
  rodzina("S", "S — piłowy", "Metric buttress", "DIN 513", "S", "wyprowadzone", ["din513_is"],
          z_katalogu("s"), "Prasy, imadła, siłowniki: duża siła w jedną stronę", "S20x4"),
  rodzina("Rd", "Rd — okrągły", "Knuckle", "DIN 405", "RD", "przyblizone", ["din405_hug"],
          z_katalogu("rd"), "Armatura pożarnicza, sprzęgi kolejowe, zanieczyszczone środowisko", "Rd20x1/8"),
  rodzina("Kw", "Prostokątny", "Square", "Brak normy", "KW", "eksperymentalne", [],
          kw, "Napędy i prasy ręczne, druk 3D dużych gwintów", "Kw20x4"),
]

wynik = {
  "wersja_schematu": 1,
  "wersja_danych": "0.5.0",
  "status_danych": {
    "potwierdzone": "Wzory i tabela rozmiarów zgodne z co najmniej jednym źródłem normowym lub encyklopedycznym.",
    "wyprowadzone": "Wzory zarysu z normy, tabela rozmiarów z katalogu; bez klas tolerancji.",
    "zrodlo_wtorne": "Rozmiary z tabel producentów złączy; zarys normowy.",
    "przyblizone": "Źródła niespójne albo zarys uproszczony; opis w polu uwaga.",
    "eksperymentalne": "Brak normy; wartości zwyczajowe.",
    "do_odbioru": "Wartość z pamięci autora, nie znaleziono jeszcze źródła."
  },
  "zasady": [
    "Wymiary w calach zapisano jako d_cal i tpi; przeliczenie 25,4 mm/cal wykonuje dodatek.",
    "Zarys zakotwiczony na średnicy podziałowej: rowek i ząb mają tam po P/2.",
    "Kąty kat_lewy_deg i kat_prawy_deg to połowy kąta zarysu, mierzone od płaszczyzny prostopadłej do osi.",
    "h_zew = (d − d2)/2, h3 = (d − d3)/2, H1 = (d − D1)/2, ac = (D4 − d)/2; wszystkie w ułamkach P.",
    "Brak wartości oznacza null lub brak pola, nie zero."
  ],
  "zrodla": ZRODLA,
  "formy": FORMY,
  "rodziny": RODZINY,
  "tylko_katalog": [
    {"id": "NPT/NPTF", "powod": "Gwint stożkowy 1:16. Prototyp OCCT (helisa stożkowa jak FreeCAD 1.0.2, heightstyle): zewnętrzny poprawny, ubytek w granicach 3,5 %; wewnętrzny daje dwie bryły — w przygotowaniu."},
    {"id": "R/Rc (BSPT, ISO 7-1)", "powod": "Jak NPT: zarys Whitwortha na stożku 1:16; R zewnętrzny działa w prototypie, Rc wewnętrzny jeszcze nie."},
    {"id": "NPS/NPSM", "powod": "Średnice podziałowe zależne od NPT; brak zweryfikowanej tabeli."},
    {"id": "MJ / UNJ", "powod": "Zwiększony promień dna i rdzeń nakrętki; wymaga tabel ISO 5855 / SAE AS8879."},
    {"id": "PCO 1881 / 1810, Bericap", "powod": "Żeberka na 650–810°, najazd i pierścienie; osobny generator szyjek (dane BOSL2, BSD-2)."},
    {"id": "Bagnety foto", "powod": "Zaczepy segmentowe, nie gwint; brak geometrii zaczepów w źródłach."},
    {"id": "Śruby kulowe", "powod": "Posuw bez średnicy kulki i promieni bieżni nie określa geometrii."}
  ]
}
CEL.write_text(json.dumps(wynik, ensure_ascii=False, indent=1), encoding="utf-8")
print({r["id"]: len(r["rozmiary"]) for r in RODZINY})
