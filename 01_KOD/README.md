# Thread Studio 0.5.2-dev-katalog1
Skopiuj katalog ThreadStudio z archiwum instalacyjnego do folderu Mod użytkownika FreeCAD. Uruchom ponownie FreeCAD i wybierz Thread Studio. Pracuj na kopiach dokumentów.

Dostępne są 43 rozmiary M/MF, 10 G, 10 PG i 73 Tr. Tryb uproszczony tworzy gładką bryłę z metadanymi. Fizyczne zarysy są próbne. Przy zerowej kompensacji pary G i Tr wykazują kolizje w przekroju. Żadna rodzina nie ma potwierdzonego pasowania ani pełnej zgodności normowej.

## Zmiana gwintu w tej samej operacji
Po pierwszym utworzeniu przycisk zmienia się na „Zmień gwint”. Zmieniaj rozmiar, rodzinę i wymiary w tym samym formularzu. Kolejne zatwierdzenia aktualizują tę samą cechę. „Nowa bryła” rozpoczyna niezależny element. Po ponownym otwarciu panelu zaznacz wcześniejszy gwint w drzewie i użyj „Edytuj”.

Dla niezależnej bryły kliknij „Przesuń / obróć myszą”. Przeciągnij strzałkę lub łuk w widoku 3D i zatwierdź w zadaniach FreeCAD. Przy gwintowaniu wybranej ściany użyj zamiast tego odsunięcia osiowego. Kliknij zdjęcie obok przekroju, aby je powiększyć. Przykłady zastosowań nie potwierdzają konkretnego rozmiaru. Atrybucje w grafiki/przyklady i grafiki/zdjecia.

## Położenie i dalsza edycja
Dla nowej bryły rozwiń „Położenie Body”. X, Y, Z dotyczą całego Body względem jego rodzica. Obrót używa kątów FreeCAD yaw, pitch, roll (Z, Y, X) w stopniach. „Wyzeruj położenie” działa po zapisaniu. Możesz również użyć natywnego Placement na Body. Nie przesuwaj pojedynczej cechy gwintu.

Dla istniejącego walca wybierz pełną cylindryczną ścianę ostatniej cechy i „Z zaznaczenia”. Domyślnie zakres biegnie od końca lokalnej osi walca. Drugi koniec lub odsunięcie zmienia położenie gwintu na ścianie. Nie przesuwa Body. Współrzędne w podpowiedziach odnoszą się do Body.

Aby kontynuować modelowanie, przejdź do Part Design, zaznacz czoło aktualnej bryły i użyj polecenia nowego szkicu z Part Design. Przy kilku Body sprawdź aktywną bryłę w drzewie. „Edytuj” zmienia wskazaną cechę i zachowuje późniejsze operacje, o ile po zmianie pozostają poprawne. Zmiana topologii może wymagać ponownego wskazania ściany.

## Rodziny gwintów (od 0.5)
Dane rodzin są w `katalog_rodzin.json`, osobno od kodu. Każda pozycja ma status pewności, opisany w samym pliku. Zarys liczy jeden wspólny silnik (`threadstudio_profile.zarys_formy`): boki zakotwiczone na średnicy podziałowej, łuki styczne w dnie i na wierzchołku, boki niesymetryczne. Z tych samych danych powstaje bryła, przekrój w panelu i karta SVG w `grafiki/profile/auto/`.

| Rodzina | Norma | Zarys | Rozmiary | Status |
|---|---|---|---|---|
| UNC — calowy zwykły | ASME B1.1 | 60°, zarys podstawowy ISO 68-1 / ASME B1.1 | 25 | potwierdzone |
| UNF — calowy drobnozwojny | ASME B1.1 | 60°, zarys podstawowy ISO 68-1 / ASME B1.1 | 24 | potwierdzone |
| UNEF — calowy bardzo drobny | ASME B1.1 | 60°, zarys podstawowy ISO 68-1 / ASME B1.1 | 11 | potwierdzone |
| UN — stały skok i złącza | ASME B1.1 / SAE J514 / J1453 | 60°, zarys podstawowy ISO 68-1 / ASME B1.1 | 22 | zrodlo wtorne |
| BSW — Whitworth zwykły | BS 84 | 55° Whitworth, BS 84 | 23 | potwierdzone |
| BSF — Whitworth drobnozwojny | BS 84 | 55° Whitworth, BS 84 | 22 | potwierdzone |
| BA — British Association | BS 93 | 47,5° British Association, BS 93 | 11 | potwierdzone |
| ACME — trapezowy calowy | ASME B1.5 | 29° ACME ogólnego przeznaczenia, ASME B1.5 | 17 | wyprowadzone |
| Stub ACME — obniżony | ASME B1.8 | 29° Stub ACME, ASME B1.8 | 17 | przyblizone |
| S — piłowy | DIN 513 | Piłowy 3°/30°, DIN 513 | 62 | wyprowadzone |
| Rd — okrągły | DIN 405 | Okrągły 30°, DIN 405 | 63 | przyblizone |
| Prostokątny | Brak normy | Prostokątny (kwadratowy) 0° | 83 | eksperymentalne |

M, G, PG i Tr zachowują dotychczasowe zarysy, więc zapisane dokumenty przeliczają się identycznie.

Uwagi do danych:
- **ACME, Stub ACME:** zarys podstawowy bez luzów klas 2G–5G; luz ustawisz luzem promieniowym. Płaskie 0,3707P (ACME) i 0,4224P (Stub) wynikają z samych wzorów i są sprawdzane testem.
- **S (DIN 513):** H1 = 0,75P, h3 = 0,86777P, R = 0,12427P (za IS 4696-1). Bok nośny 3° leży po stronie +Z modelu.
- **Rd (DIN 405):** źródła rozbieżne o 0,1P. Tabela HUG podaje Ø zewnętrzną śruby d + 0,1P, tu przyjęto d. Panel pokazuje tę uwagę w pasku stanu.
- **Prostokątny:** nie ma normy. Głębokość i szerokość rowka to 0,5P.
- **JIC (SAE J514):** sprawdzone w kilku tabelach producentów. ORFS -4…-10 czeka na odbiór.

Tylko w katalogu, bez generatora:
- **NPT/NPTF:** Gwint stożkowy 1:16. Prototyp OCCT (helisa stożkowa jak FreeCAD 1.0.2, heightstyle): zewnętrzny poprawny, ubytek w granicach 3,5 %; wewnętrzny daje dwie bryły — w przygotowaniu.
- **R/Rc (BSPT, ISO 7-1):** Jak NPT: zarys Whitwortha na stożku 1:16; R zewnętrzny działa w prototypie, Rc wewnętrzny jeszcze nie.
- **NPS/NPSM:** Średnice podziałowe zależne od NPT; brak zweryfikowanej tabeli.
- **MJ / UNJ:** Zwiększony promień dna i rdzeń nakrętki; wymaga tabel ISO 5855 / SAE AS8879.
- **PCO 1881 / 1810, Bericap:** Żeberka na 650–810°, najazd i pierścienie; osobny generator szyjek (dane BOSL2, BSD-2).
- **Bagnety foto:** Zaczepy segmentowe, nie gwint; brak geometrii zaczepów w źródłach.
- **Śruby kulowe:** Posuw bez średnicy kulki i promieni bieżni nie określa geometrii.

## Menu
Pasek ma trzy przyciski: „Gwint wewnętrzny”, „Gwint zewnętrzny” i „Edytuj”. Te same polecenia są w menu i na pasku narzędzi Thread Studio.

- **Gwint wewnętrzny** jest domyślny i otwiera się po wybraniu środowiska. Działa metodą punktów opisaną niżej. Gdy zaznaczysz ścianę istniejącego otworu, gwint powstaje na niej.
- **Gwint zewnętrzny** nacina gwint na zaznaczonym wałku. Bez zaznaczenia tworzy nową bryłę: wałek albo rurę.
- **Tuleja lub nakrętka jako nowa bryła** to osobne polecenie w menu oraz przycisk w sekcji „Ustawienia” panelu otworu.

## Modele otworu
- **Ze zwojami:** zwoje w modelu, bez luzu, do druku żywicą lub obróbki.
- **Ze zwojami FDM:** zwoje z luzem min(0,15 mm; 0,2 P) na stronę. Większy luz z „Ustawień” wygrywa.
- **Pod gwintownik:** gładki otwór d−P (rdzeń dla G, PG, Tr).
- **Pod wkręt w tworzywo:** otwór ≈ 0,85 d do wkręcania śruby M wprost w wydruk. Wartość orientacyjna, zrób próbkę.
- **Wkładka termiczna:** otwory pod wkładki ruthex M2–M6 (M2 Ø3,2 × 4; M2,5 i M3 Ø4,0 × 5,7; M4 Ø5,6 × 8,1; M5 Ø6,4 × 9,5; M6 Ø8,0 × 12,7). Domyślna głębokość to długość wkładki + 1 mm. Wkładki innych producentów sprawdź w ich karcie.
- **Gniazdo nakrętki:** sześciokąt ISO 4032 od czoła z luzem 0,15 mm i otwór przejściowy ISO 273, szereg średni. Płaska ścianka biegnie wzdłuż osi U ściany.

## Otwór gwintowany
Przycisk „Otwór” włącza wskazywanie: pod kursorem świeci pomarańczowy znacznik, a kliknięcie lewym przyciskiem myszy na ścianie zostawia czerwony punkt. Każdy punkt to jeden otwór prostopadły do swojej ściany, także na bokach i promieniowo w walcu. Czerwony punkt chwytasz lewym przyciskiem myszy i przeciągasz po płaszczyźnie jego ściany, co 0,1 mm, a z Shift co 1 mm. Złapać możesz sam znacznik albo fazę i ścianę gotowego otworu. Po puszczeniu istniejący otwór od razu się przelicza. Jeśli FreeCAD nie przekaże puszczenia przycisku, dodatek i tak wykryje je w Qt: co 40 ms sprawdza stan lewego przycisku. „Zmień otwór” naciśnięty w trakcie przeciągania zapisuje położenie czerwonego punktu. Kliknięcie punktu bez ruchu w trybie dodawania albo „Cofnij punkt” go usuwa, a krawędź okręgu daje jego środek. Obrót i przesuwanie widoku działają normalnie. „Utwórz otwór” wycina wszystkie punkty jedną cechą. Ciemnoczerwone kółka pokazują otwory już istniejące w dokumencie.

Zamiast punktów możesz zaznaczyć w drzewie szkic z okręgami lub punktami. Każdy okrąg to otwór, a przesunięcie okręgu w szkicu przesuwa otwór. Działa też „Z zaznaczenia” na zaznaczonej ścianie, krawędzi okręgu lub szkicu. Narysowany okrąg dobiera rozmiar: Ø równe średnicy nominalnej daje ten gwint (Ø5 → M5), inne Ø traktujemy jak wiertło pod gwintownik (Ø6,8 → M8). Kierunek w głąb materiału wyznacza próbkowanie bryły; szkic może leżeć nad ścianą.

Opcje: przelotowy z gwintem na całej grubości lub krótszym, nieprzelotowy z dnem stożkowym 118° lub płaskim, faza 45° do ok. 1,05 d, podcięcie za gwintem. Model „Pod gwintownik” wierci gładki otwór d−P dla M (rdzeń dla G, PG, Tr). Położenie poprawisz przyciskiem „Zmień punkty” (dodaj, usuń) lub w „Korekta położenia”, czyli przesunięciem wszystkich punktów w płaszczyźnie ściany, w osiach Body. „Edytuj” na cesze Otwór wczytuje ją z powrotem do panelu.

Zwoje nacinamy w pełnym materiale, a dopiero potem wiercimy: odwrotna kolejność w OCCT 7.8 potrafi zwrócić otwór bez zwojów i bez błędu. Kontrola objętości odrzuca taki wynik.

## Szyki i odbicia (od 0.5.2)
Otwór gwintowany i gwint na powierzchni są cechami odejmowanymi Part Design (`FeatureSubtractivePython`). Ich narzędzie (`AddSubShape`) to wiercenie razem ze zwojami, więc Szyk kołowy, Szyk liniowy, Odbicie lustrzane i Transformacja wielokrotna powielają cały otwór, ze zwojami. W szyku zostaw tryb „Przekształć kształty narzędzi”.

Otwory z wersji 0.5.1 i starszych były ogólną cechą Pythona bez narzędzia, dlatego szyk nic nie powielał. Gdy taki otwór jest ostatnią cechą Body, wystarczy „Edytuj” → „Zmień otwór”: dodatek zamieni go na nowy typ z tymi samymi ustawieniami. Jeśli po nim są już inne cechy, utwórz otwór ponownie.

Test na prawdziwym jądrze: `testy/test_otwor_freecad.py`, instrukcja w nagłówku pliku.

## Źródła
ISO 724:2023 (wymiary podstawowe M), tablica https://www.tissenbach.com/en/tools/threads ; G: https://www.gewindebohrer.de/en/service/technische-daten/thread-type-whitworth-pipe-thread ; PG: https://www.ring-plug-thread-gages.com/PDChart/Pg-thread-data.html ; API: https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/Scripted_objects.md . Nie deklarujemy zgodności wykonawczej z normą na podstawie samych wymiarów.

## Dobór i wykończenie
Dla rury z gwintem zewnętrznym automat oblicza otwór jako 55% średnicy rdzenia po korekcie luzu. Możesz zmienić procent, podać średnicę lub wybrać ściankę mierzoną od dna zwoju. Przy gwincie wewnętrznym regulujesz średnicę zewnętrzną. Automat dodaje po każdej stronie większą z wartości 2 mm i skoku. „Zapisz dobór jako domyślny” zapamiętuje ustawienia osobno dla rury i tulei.

Dla niezależnych brył dostępna jest faza wejściowa 45°. W otworze ślepym pozostaw miejsce na rowek za gwintem. Dodatkowa głębokość rowka zmniejsza miejscową grubość ścianki.

## Katalog zastosowań
Przykłady dotyczą samego gwintu. Nie oznaczają zgodności z osprzętem ani dopuszczenia do instalacji ciśnieniowych. Źródła wymiarów i przykładów
- Osie rowerowe https://robertaxleproject.com/what-axle-do-i-need/
- Sondy Bosch https://www.bosch-motorsport.com/products/sensors/lambda/lambda-sensor-mini-lsu-4-9/ oraz https://www.bosch-motorsport.com/products/sensors/lambda/lambda-sensor-lsu-4-9/
- RF 4.3-10 https://fairviewmicrowave.com/content/dam/infinite-electronics/product-assets/fairview-microwave/olcc-datasheets/FMC03547.pdf
- Manometr https://wika.com/media/Data-sheets/Pressure/Pressure-gauges/ds_pm0101_en_co.pdf

## Nakładka katalogowa — 0.5.2-dev-katalog1
W panelu gwintu zewnętrznego, zakładka Katalog, włącz „Także pozycje informacyjne (bez modelowania)”. Są dostępne bagnety fotograficzne, butelki i zamknięcia oraz pozostałe wpisy bez generatora. Informacje pochodzą z wcześniejszych badań i są niepełne; odnośniki do źródeł wyświetla podpowiedź opisu. Wykorzystano istniejące fotografie i dwa własne schematy. Nie pobrano nowych modeli ani zdjęć. Wpis INFO nie może uruchomić operacji. Nie zmieniono silnika, właściwości obiektów ani interfejsu otworów. Próby offline są w testy/test_katalog_offline.py. Odbiór Qt/FreeCAD pozostaje otwarty.
