# Thread Studio — Precision 01

**A FreeCAD workbench for parametric threads and mechanical connections.**  
**Dodatek FreeCAD do parametrycznego modelowania gwintów i połączeń mechanicznych.**

**0.5.2-dev-katalog1 · Development preview / Wersja rozwojowa**

[Download ZIP / Pobierz ZIP](https://github.com/SQ2KRR/ThreadStudio/archive/refs/heads/main.zip) · [Instrukcja PL](INSTRUKCJA.md) · [Report an issue / Zgłoś błąd](https://github.com/SQ2KRR/ThreadStudio/issues)

| Thread families / Rodziny | Sizes / Rozmiary | Catalogue / Katalog |
|:---:|:---:|:---:|
| 16 | 516 | 633 entries / pozycje |

## Thread profiles / Zarysy gwintów

| Metric / Unified (UNC) | Trapezoidal / Tr | ACME | Round / Rd |
|:---:|:---:|:---:|:---:|
| <img src="grafiki/profile/auto/UNC.svg" width="180" alt="UNC profile"> | <img src="grafiki/profile/tr.svg" width="180" alt="Tr profile"> | <img src="grafiki/profile/auto/ACME.svg" width="180" alt="ACME profile"> | <img src="grafiki/profile/auto/Rd.svg" width="180" alt="Rd profile"> |

| Whitworth / BSW | Buttress / S | Square / Kw | Stub ACME |
|:---:|:---:|:---:|:---:|
| <img src="grafiki/profile/auto/BSW.svg" width="180" alt="BSW profile"> | <img src="grafiki/profile/auto/S.svg" width="180" alt="S profile"> | <img src="grafiki/profile/auto/Kw.svg" width="180" alt="Square profile"> | <img src="grafiki/profile/auto/STUB.svg" width="180" alt="Stub ACME profile"> |

## English

Thread Studio is an independent hobby project in the STUDIO — Precision 01 family. Its purpose is to make thread modelling in FreeCAD easier, including practical features for 3D printing. It works locally, without an online service.

### Features

- Internal and external threads, new bodies and threading selected cylindrical faces.
- 16 thread families: M/MF, G, PG, Tr, UNC, UNF, UNEF, UN, BSW, BSF, BA, ACME, Stub ACME, S, Rd and square.
- Simplified and physical thread representations, adjustable radial clearance and FDM hole options.
- Threaded holes from selected points or sketches, heat-set insert seats and hex nut pockets.
- Editing and positioning existing features; Part Design patterns and mirrors for supported subtractive features.
- Illustrated catalogue of threads and special applications, including camera mounts and bottle closures. Informational entries are not geometry generators.

### Installation

1. Download the [repository ZIP](https://github.com/SQ2KRR/ThreadStudio/archive/refs/heads/main.zip) and extract it.
2. Rename the extracted folder `ThreadStudio-main` to `ThreadStudio`.
3. Place that folder in the FreeCAD user `Mod` directory. Use FreeCAD's Python console command `App.getUserAppDataDir()` to find the user data directory if necessary.
4. Restart FreeCAD and select the Thread Studio workbench.

The folder must contain `InitGui.py` and `grafiki/` directly, not another nested copy of the repository.

### Development status

This is an experimental preview, not a certified thread-design tool. Nominal catalogue data and physical profiles do not establish standard compliance or fit. Some G and Tr pairs interfere at zero compensation; verify dimensions, clearance and physical samples before use. Camera bayonets, PET closures and ball-screw raceways are reference entries, not completed generators. Use copies of your models. No suitability for pressure-bearing, safety-critical or food-contact applications is claimed.

The Polish [technical documentation](INSTRUKCJA.md) includes detailed operation instructions, limitations and source references.

## Polski

Thread Studio to niezależny projekt hobbystyczny z rodziny STUDIO — Precision 01. Ułatwia tworzenie i edycję gwintów w FreeCAD, również z myślą o druku 3D. Działa lokalnie, bez usługi internetowej.

### Najważniejsze możliwości

- Gwinty wewnętrzne i zewnętrzne, nowe bryły oraz gwintowanie wybranych powierzchni walcowych.
- 16 rodzin gwintów i 516 rozmiarów.
- Reprezentacja uproszczona i fizyczna, regulowany luz, warianty otworów do druku FDM.
- Otwory ze wskazanych punktów lub szkicu, gniazda nakrętek i wkładek termicznych.
- Edycja, przesuwanie i obracanie brył oraz obsługa szyków i odbić dla odpowiednich cech Part Design.
- Ilustrowany katalog zastosowań, w tym bagnety fotograficzne i zamknięcia opakowań jako pozycje informacyjne.

### Instalacja

1. Pobierz [ZIP](https://github.com/SQ2KRR/ThreadStudio/archive/refs/heads/main.zip) i rozpakuj.
2. Zmień nazwę folderu `ThreadStudio-main` na `ThreadStudio`.
3. Skopiuj folder do katalogu użytkownika FreeCAD `Mod`. Jego lokalizację można ustalić poleceniem `App.getUserAppDataDir()` w konsoli Pythona FreeCAD.
4. Uruchom ponownie FreeCAD i wybierz Thread Studio.

### Stan projektu

Wersja rozwojowa do testowania. Dane nominalne nie są gwarancją zgodności normowej ani pasowania. W przypadku G i Tr występują kolizje przy zerowej kompensacji. Bagnety, szyjki PET i bieżnie kulowe pozostają pozycjami referencyjnymi. Pracuj na kopiach modeli i wykonuj próbki przed zastosowaniem praktycznym.

**[Pełna instrukcja i ograniczenia techniczne](INSTRUKCJA.md)**

## Catalogue / Katalog zastosowań

| Power transmission / Napędy | Photography / Fotografia | Electrical / Elektrotechnika | Hydraulics / Hydraulika |
|:---:|:---:|:---:|:---:|
| <img src="grafiki/zdjecia/tr.jpg" width="150" alt="Lead screw"> | <img src="grafiki/zdjecia/canon_ef.jpg" width="150" alt="Camera mount"> | <img src="grafiki/zdjecia/elektro_m16.jpg" width="150" alt="Cable gland"> | <img src="grafiki/zdjecia/hydraulika.jpg" width="150" alt="Hydraulic fittings"> |

Photographs are illustrative, not dimensional references. Authors and individual image licences: [photo credits](grafiki/zdjecia/ATRYBUCJA.txt), [additional examples](grafiki/przyklady/ATRYBUCJA.txt). The photographs retain their individual licences.

Fotografie mają charakter poglądowy. Autorzy i licencje: [atrybucja fotografii](grafiki/zdjecia/ATRYBUCJA.txt), [pozostałe przykłady](grafiki/przyklady/ATRYBUCJA.txt).

## STUDIO — Precision 01

[Surface Studio](https://github.com/SQ2KRR/SurfaceStudio) · [TechDraw Studio](https://github.com/SQ2KRR/TechDrawStudio)

*Free is a fair price. / Za darmo to uczciwa cena.*
