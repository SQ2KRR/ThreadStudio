"""Natywny formularz Qt, bez globalnego stylowania FreeCAD."""
import os
import FreeCADGui as Gui
import FreeCAD as App
from threadstudio_diagnostyka import raport
from threadstudio_przekroj import Przekroj
import threadstudio_styl as styl
from threadstudio_rodziny import ostrzezenie
try:
    from PySide import QtWidgets, QtCore
except ImportError:
    from PySide6 import QtWidgets, QtCore
from threadstudio_wymiary import (
    RODZINY, OPERACJE, REPREZENTACJE, Parametry, wymiary, rozwiaz,
    NAZWY_RODZIN, DOMYSLNE_ROZMIARY
)
from threadstudio_model import utworz
from threadstudio_body import zakoncz, sprawdz_body
from threadstudio_edycja import zrodlo_edycji, wartosci, zapisz
from threadstudio_powierzchnia import pobierz_zaznaczenie, sprawdz, utworz_na_walcu
from threadstudio_katalog import menu_generatora, menu_informacyjne, opis_informacyjny, ilustracje, filtruj
from pathlib import Path
try:
    from PySide import QtGui
except ImportError:
    from PySide6 import QtGui

class Panel(QtWidgets.QWidget):
    def __init__(self, zaznaczenie=None, wewnetrzny=False):
        super().__init__(Gui.getMainWindow())
        self.zaznaczenie = zaznaczenie
        self.setWindowTitle("Thread Studio — Precision 01")
        self.setMinimumWidth(330)
        self.ostatni_wynik = None
        self.edytowany = None
        self.biezaca_operacja = False
        self.reczny_otwor = False
        self.wykonuje = False
        self.setObjectName("ThreadStudioPanel")
        self.setStyleSheet(styl.STYL)
        uklad = QtWidgets.QVBoxLayout(self)
        uklad.setContentsMargins(12,8,12,10)
        uklad.setSpacing(7)
        self.opis = opis = QtWidgets.QLabel("Gwintowanie powierzchni" if zaznaczenie else "")
        # Rodzaj wybiera pasek nawigacji, panel pokazuje tylko jego warianty.
        opis.setObjectName("naglowek")
        opis.setWordWrap(True)
        uklad.addWidget(opis)
        przewijanie = QtWidgets.QScrollArea()
        przewijanie.setFrameShape(QtWidgets.QFrame.NoFrame)
        przewijanie.setWidgetResizable(True)
        przewijanie.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        przewijanie.setMinimumHeight(300)
        tresc = QtWidgets.QWidget()
        przewijanie.setWidget(tresc)
        uklad.addWidget(przewijanie, 1)
        glowny = uklad
        uklad = QtWidgets.QVBoxLayout(tresc)
        uklad.setContentsMargins(2, 2, 2, 2)
        formularz = QtWidgets.QFormLayout()
        formularz.setRowWrapPolicy(QtWidgets.QFormLayout.WrapLongRows)
        formularz.setFieldGrowthPolicy(QtWidgets.QFormLayout.AllNonFixedFieldsGrow)
        formularz.setVerticalSpacing(6)
        uklad.addLayout(formularz)
        lista, liczba = styl.lista, styl.liczba
        self.operacja = lista(zip(
            ("Wałek — zewnętrzny", "Rurka — zewnętrzny",
             "Tuleja — wewnętrzny", "Walec — otwór ślepy"), OPERACJE))
        self.operacja.setCurrentIndex(1)
        self.rodzina = lista(NAZWY_RODZIN)
        self.rozmiar = QtWidgets.QComboBox()
        self.wysokosc = liczba(12)
        self.dlugosc = liczba(12)
        self.dlugosc.setDecimals(5)
        self.dodatkowa = liczba(6)
        self.glebokosc = liczba(15)
        sekcja = styl.sekcja
        self.dobor = lista((("Automatycznie","auto"),("Ścianka 1 mm","1"),
                            ("Ścianka 1,5 mm","1.5"),("Ścianka 2 mm","2"),
                            ("Ścianka 3 mm","3"),("Własna ścianka","scianka"),
                            ("Własna średnica","reczny")))
        self.dobor.setToolTip("Ścianka jest mierzona promieniowo od dna zwoju. To wymiar geometryczny, bez oceny wytrzymałości.")
        self.scianka = liczba(2)
        self.scianka.setSingleStep(.25)
        self.procent = liczba(55,1,99.9)
        self.procent.setDecimals(1)
        self.procent.setSuffix(" %")
        self.procent.setSingleStep(5)
        self.etykieta_doboru = QtWidgets.QLabel("Dobór")
        self.etykieta_scianki = QtWidgets.QLabel("Ścianka")
        self.etykieta_procentu = QtWidgets.QLabel("Ø otworu / rdzeń")
        self.zapamietaj = QtWidgets.QPushButton("Zapisz dobór jako domyślny")
        self.zapamietaj.clicked.connect(self.zapisz_dobor)
        self.preferencje = App.ParamGet("User parameter:BaseApp/Preferences/Mod/ThreadStudio")
        self.ostatnia_grupa = None
        self.reguly = {}
        self.faza = QtWidgets.QCheckBox("Faza wejściowa 45°")
        self.faza.setToolTip("Górne czoło bryły. Wielkość zależy od głębokości zwoju i dostępnej ścianki.")
        self.rowek = QtWidgets.QCheckBox("Rowek za gwintem")
        self.rowek.setToolTip("Pierścieniowe podcięcie pomiędzy końcem gwintu i dnem otworu ślepego.")
        self.szerokosc = liczba(1)
        self.luz_rowka = liczba(.1)
        self.luz_rowka.setSingleStep(.05)
        self.szerokosc.setSingleStep(.25)
        self.etykieta_szerokosci = QtWidgets.QLabel("Szerokość rowka")
        self.etykieta_luzu = QtWidgets.QLabel("Pod dnem zwoju")
        self.etykieta_dodatkowa = QtWidgets.QLabel("Średnica otworu")
        self.operacja.setParent(self)
        self.operacja.hide()
        self.wybory = []
        for nazwy in (("Zewnętrzny", "Wewnętrzny"), ("Walec", "Rura")):
            pasek = QtWidgets.QWidget(self)
            rzad = QtWidgets.QHBoxLayout(pasek)
            rzad.setContentsMargins(0,0,0,0)
            rzad.setSpacing(4)
            para = []
            for nazwa in nazwy:
                przycisk = QtWidgets.QPushButton(nazwa)
                przycisk.setObjectName("wybor")
                przycisk.setCheckable(True)
                przycisk.setAutoExclusive(True)
                przycisk.clicked.connect(self.wybierz_operacje)
                para.append(przycisk)
                rzad.addWidget(przycisk)
            self.wybory.append(para)
            if zaznaczenie or nazwy[0] == "Zewnętrzny":
                pasek.hide()
            else:
                formularz.addRow(pasek)
        self.przekroj = Przekroj()
        formularz.addRow(self.przekroj)
        self.zakladki = QtWidgets.QTabWidget()
        self.zakladki.setSizePolicy(QtWidgets.QSizePolicy.Expanding,QtWidgets.QSizePolicy.Fixed)
        standard = QtWidgets.QWidget()
        standard_form = QtWidgets.QFormLayout(standard)
        standard_form.addRow("Rodzina", self.rodzina)
        standard_form.addRow("Rozmiar", self.rozmiar)
        self.zakladki.addTab(standard, "Standardowe")
        specjalne = QtWidgets.QWidget()
        specjalne_uklad = QtWidgets.QVBoxLayout(specjalne)
        self.grupy, self.wpisy = menu_generatora()
        self.grupy_info, self.wpisy_info = menu_informacyjne()
        self.pokaz_informacje = QtWidgets.QCheckBox("Także pozycje informacyjne (bez modelowania)")
        self.pokaz_informacje.setToolTip("Bagnety, butelki i inne połączenia bez gotowego generatora. Nie zmienia parametrów modelu.")
        self.grupa = QtWidgets.QComboBox()
        self.grupa.addItem("Wszystkie zastosowania", "")
        for klucz, nazwy in self.grupy.items():
            self.grupa.addItem(nazwy["pl"], klucz)
        self.szukaj = QtWidgets.QLineEdit()
        self.szukaj.setPlaceholderText("Szukaj: PG16, M42, Tr16x4…")
        self.lista_specjalna = QtWidgets.QListWidget()
        self.lista_specjalna.setFixedHeight(74)
        self.opis_specjalny = QtWidgets.QLabel()
        self.opis_specjalny.setWordWrap(True)
        self.miniatura = QtWidgets.QLabel()
        self.miniatura.setAlignment(QtCore.Qt.AlignCenter)
        self.miniatura.setMaximumHeight(100)
        self.miniatura.setToolTip('Zdjęcie poglądowe; nie potwierdza konkretnego rozmiaru ani normy.')
        self.wybierz_specjalny = QtWidgets.QPushButton("Użyj wybranej pozycji")
        for pole in (self.pokaz_informacje, self.grupa, self.szukaj, self.lista_specjalna, self.miniatura,
                     self.opis_specjalny, self.wybierz_specjalny):
            specjalne_uklad.addWidget(pole)
        self.zakladki.addTab(specjalne, "Katalog")
        formularz.addRow(self.zakladki)
        self.pokaz_informacje.toggled.connect(self.zmien_zakres_katalogu)
        self.grupa.currentIndexChanged.connect(self.odswiez_katalog)
        self.szukaj.textChanged.connect(self.odswiez_katalog)
        self.lista_specjalna.itemDoubleClicked.connect(lambda *_: self.uzyj_katalogu())
        self.lista_specjalna.currentRowChanged.connect(self.opis_katalogu)
        self.wybierz_specjalny.clicked.connect(self.uzyj_katalogu)
        formularz.addRow("Wysokość bryły", self.wysokosc)
        self.etykieta_dlugosci = QtWidgets.QLabel("Długość gwintu")
        formularz.addRow(self.etykieta_dlugosci, self.dlugosc)
        formularz.addRow(self.etykieta_doboru,self.dobor)
        formularz.addRow(self.etykieta_scianki,self.scianka)
        formularz.addRow(self.etykieta_procentu,self.procent)
        formularz.addRow(self.etykieta_dodatkowa, self.dodatkowa)
        self.etykieta_glebokosci = QtWidgets.QLabel("Głębokość otworu")
        formularz.addRow(self.etykieta_glebokosci, self.glebokosc)
        formularz.addRow(self.faza)
        formularz.addRow(self.rowek)
        formularz.addRow(self.etykieta_szerokosci,self.szerokosc)
        formularz.addRow(self.etykieta_luzu,self.luz_rowka)
        self.odsuniecie = liczba(0,0,100000)
        self.odsuniecie.setDecimals(5)
        self.odsuniecie.setMaximum(1000000)
        self.strona = lista((("Od końca osi", False), ("Od początku osi", True)))
        self.osie = []
        self.baza_polozenia = App.Placement()
        if zaznaczenie:
            formularz.addRow("Początek", self.strona)
            formularz.addRow("Odsunięcie", self.odsuniecie)
            self.odsuniecie.valueChanged.connect(self.odswiez)
            self.strona.currentIndexChanged.connect(self.odswiez)
            w = zaznaczenie[3]
            koniec = w.poczatek + w.os*w.dlugosc_mm
            for i, punkt in enumerate((koniec,w.poczatek)):
                xyz = ", ".join(f"{x:.3f}" for x in punkt)
                self.strona.setItemData(i, f"XYZ w Body [mm] · {xyz}", QtCore.Qt.ToolTipRole)
            self.strona.setToolTip("Współrzędne końców w układzie Body są dostępne po rozwinięciu listy.")
        else:
            pokaz = sekcja("Położenie Body")
            pokaz.setCheckable(True)
            grupa = QtWidgets.QWidget()
            pola = QtWidgets.QFormLayout(grupa)
            for i,nazwa in enumerate(("X","Y","Z","Obrót Z","Obrót Y","Obrót X")):
                limit = 1000000 if i<3 else 360
                pole = liczba(0,-limit,limit)
                pole.setDecimals(5)
                if i>=3:
                    pole.setSuffix("°")
                self.osie.append(pole)
                pola.addRow(nazwa,pole)
            reset = QtWidgets.QPushButton("Wyzeruj położenie")
            reset.clicked.connect(self.wyzeruj)
            pola.addRow(reset)
            opis_osi = QtWidgets.QLabel("Względem rodzica Body. Obrót Z–Y–X według konwencji FreeCAD (yaw, pitch, roll).")
            opis_osi.setWordWrap(True)
            pola.addRow(opis_osi)
            pokaz.toggled.connect(grupa.setVisible)
            formularz.addRow(pokaz)
            formularz.addRow(grupa)
            grupa.hide()
        self.rozszerzone = QtWidgets.QWidget()
        self.przelacz_rozszerzone = sekcja("Ustawienia i diagnostyka")
        self.przelacz_rozszerzone.setCheckable(True)
        self.przelacz_rozszerzone.setChecked(False)
        self.przelacz_rozszerzone.toggled.connect(self.rozszerzone.setVisible)
        rozszerzone = QtWidgets.QFormLayout(self.rozszerzone)
        self.luz = liczba(0,0,10)
        self.luz.setToolTip("Luz promieniowy jednej strony. Nie zastępuje tolerancji normowej.")
        self.cala = QtWidgets.QCheckBox("Gwint na całej długości rury")
        self.cala.setChecked(True)
        self.cala.toggled.connect(self.odswiez)
        rozszerzone.addRow(self.zapamietaj)
        rozszerzone.addRow(self.cala)
        self.lewy = QtWidgets.QCheckBox("Lewy")
        self.reprezentacja = lista((
            ("Bez zwojów", REPREZENTACJE[0]),
            ("Ze zwojami", REPREZENTACJE[2])))
        self.reprezentacja.setCurrentIndex(1)
        rozszerzone.addRow("Luz promieniowy", self.luz)
        rozszerzone.addRow("Kierunek", self.lewy)
        formularz.addRow("Model", self.reprezentacja)
        uklad.addWidget(self.przelacz_rozszerzone)
        uklad.addWidget(self.rozszerzone)
        self.rozszerzone.hide()
        self.podglad = QtWidgets.QLabel()
        self.podglad.setObjectName("wymiary")
        self.podglad.setWordWrap(True)
        uklad.insertWidget(1,self.podglad)
        uklad.addStretch()
        self.status = QtWidgets.QLabel()
        self.status.setTextFormat(QtCore.Qt.PlainText)
        self.status.setWordWrap(True)
        self.status.setMinimumHeight(34)
        self.przesun = QtWidgets.QPushButton("Przesuń / obróć myszą")
        self.przesun.setToolTip("Uruchom uchwyty FreeCAD dla całego Body. Zatwierdź lub anuluj w panelu zadań.")
        self.przesun.clicked.connect(self.przesun_mysza)
        self.przesun.hide()
        self.kontrola_ruchu = QtCore.QTimer(self)
        self.kontrola_ruchu.setInterval(200)
        self.kontrola_ruchu.timeout.connect(self.koniec_ruchu)
        glowny.addWidget(self.przesun)
        glowny.addWidget(self.status)
        self.postep = QtWidgets.QProgressBar()
        self.postep.setRange(0,0)
        self.postep.setTextVisible(False)
        self.postep.hide()
        glowny.addWidget(self.postep)
        self.raport = QtWidgets.QPushButton("Sprawdź bieżące ustawienia")
        rozszerzone.addRow(self.raport)
        self.raport.clicked.connect(self.pokaz_diagnostyke)
        przyciski = QtWidgets.QHBoxLayout()
        anuluj = QtWidgets.QPushButton("Zamknij panel")
        self.przycisk = QtWidgets.QPushButton("Utwórz gwint")
        self.przycisk.setObjectName("utworz")
        przyciski.addWidget(anuluj)
        przyciski.addWidget(self.przycisk)
        glowny.addLayout(przyciski)
        anuluj.clicked.connect(self.zamknij_panel)
        self.przycisk.clicked.connect(self.utworz_bryle)
        self.zakladki.currentChanged.connect(self.dopasuj_zakladke)
        self.zakladki.currentChanged.connect(self.odswiez)
        self.odswiez_katalog()
        self.dopasuj_zakladke()
        self.rodzina.currentIndexChanged.connect(self.zmien_rodzine)
        self.rozmiar.currentIndexChanged.connect(self.dopasuj_otwor)
        self.rozmiar.currentIndexChanged.connect(self.odswiez)
        self.operacja.currentIndexChanged.connect(self.zmien_operacje)
        self.wysokosc.valueChanged.connect(self.dopasuj_otwor)
        self.dlugosc.editingFinished.connect(self.zachowaj_otwor)
        self.glebokosc.editingFinished.connect(self.zachowaj_otwor)
        for pole in (self.wysokosc, self.dlugosc, self.dodatkowa, self.glebokosc, self.luz):
            pole.valueChanged.connect(self.odswiez)
        for pole in (self.scianka,self.procent,self.szerokosc,self.luz_rowka):
            pole.valueChanged.connect(self.odswiez)
        self.dobor.currentIndexChanged.connect(self.odswiez)
        self.faza.toggled.connect(self.odswiez)
        self.rowek.toggled.connect(self.odswiez)
        self.lewy.toggled.connect(self.odswiez)
        self.reprezentacja.currentIndexChanged.connect(self.odswiez)
        self.zmien_rodzine()
        self.rozmiar.setCurrentText("M12")
        if wewnetrzny:
            self.operacja.setCurrentIndex(2)
        self.zmien_operacje()
        if self.zaznaczenie:
            w = self.zaznaczenie[3]
            self.operacja.setCurrentIndex(2 if w.wewnetrzny else 0)
            self.operacja.setEnabled(False)
            self.wysokosc.setValue(w.dlugosc_mm)
            self.wysokosc.setEnabled(False)
            self.dlugosc.setMaximum(w.dlugosc_mm)
            self.dlugosc.setValue(w.dlugosc_mm)
            # Najbliższy rozmiar, który można dopasować ubytkiem materiału.
            mozliwe = []
            for rodzina,katalog in RODZINY.items():
                for nazwa in katalog:
                    try:
                        v,_,_ = sprawdz(w,rodzina,nazwa,w.dlugosc_mm,0,False)
                        d = v.rdzen_wew_mm if w.wewnetrzny else v.srednica_mm
                        mozliwe.append((abs(d-2*w.promien_mm),rodzina,nazwa))
                    except ValueError:
                        continue
            if mozliwe:
                _,rodzina,nazwa = min(mozliwe)
                self.rodzina.setCurrentIndex(self.rodzina.findData(rodzina))
                self.rozmiar.setCurrentText(nazwa)
            self.przycisk.setText("Gwintuj powierzchnię")
            self.odswiez()

    def wyzeruj(self):
        for pole in self.osie:
            pole.setValue(0)

    def wstaw_polozenie(self, body):
        self.baza_polozenia = body.Placement
        wart = list(body.Placement.Base) + list(body.Placement.Rotation.toEuler())
        for pole, v in zip(self.osie, wart):
            pole.setRange(min(v,pole.minimum()), max(v,pole.maximum()))
            pole.setValue(v)
        self.wczytane_osie = [pole.value() for pole in self.osie]

    def polozenie(self):
        if self.zaznaczenie:
            return None
        wart = [pole.value() for pole in self.osie]
        stare = getattr(self, "wczytane_osie", [0.0]*6)
        if wart == stare:
            return None
        baza = self.baza_polozenia
        if self.edytowany is not None:
            obecne = sprawdz_body(self.edytowany).Placement
            if (obecne.Base-baza.Base).Length > 1e-8 or not obecne.Rotation.isSame(baza.Rotation,1e-9):
                raise ValueError("Body przesunięto poza panelem. Ponownie wybierz Edytuj.")
        xyz = [wart[i] if wart[i]!=stare[i] else v for i,v in enumerate(baza.Base)]
        obrot = baza.Rotation if wart[3:]==stare[3:] else App.Rotation(*wart[3:])
        return App.Placement(App.Vector(*xyz), obrot)

    def wczytaj(self, obj):
        stan = wartosci(obj)
        self.edytowany = obj
        self.przesun.setVisible(not self.zaznaczenie)
        self.stan = stan
        self.opis.show()
        self.opis.setTextFormat(QtCore.Qt.PlainText)
        self.opis.setText("Edycja · " + obj.Label)
        self.przycisk.setText("Zapisz zmiany")
        self.rodzina.setCurrentIndex(self.rodzina.findData(obj.Rodzina))
        self.rozmiar.setCurrentText(obj.Rozmiar)
        if self.rozmiar.currentText() != obj.Rozmiar:
            raise ValueError("Nieobsługiwany rozmiar. Użyj zakładki Dane.")
        if not self.zaznaczenie:
            self.wstaw_polozenie(sprawdz_body(obj))
            self.cala.setChecked(stan["DlugoscGwintu"] == stan["Wysokosc"])
            self.operacja.setCurrentIndex(self.operacja.findData(obj.Operacja))
            self.dobor.setCurrentIndex(self.dobor.findData(stan["DoborSrednicy"]))
            self.scianka.setValue(stan["GruboscScianki"])
            self.procent.setValue(stan["ProcentRdzenia"])
            self.faza.setChecked(stan["AutoFaza"])
            self.rowek.setChecked(stan["Rowek"])
            self.szerokosc.setValue(stan["SzerokoscRowka"])
            self.luz_rowka.setValue(stan["LuzRowka"])
            self.operacja.setEnabled(False)
            for para in self.wybory:
                for guzik in para:
                    guzik.setEnabled(False)
            self.reprezentacja.setCurrentIndex(self.reprezentacja.findData(obj.Reprezentacja))
        else:
            self.strona.setCurrentIndex(int(stan["OdPoczatku"]))
            self.odsuniecie.setValue(stan["Odsuniecie"])
            self.reprezentacja.setCurrentIndex(int(obj.Modelowany))
        self.lewy.setChecked(obj.Lewy)
        for pole, klucz in ((self.wysokosc,"Wysokosc"), (self.dodatkowa,"SrednicaDodatkowa"),
                            (self.glebokosc,"GlebokoscOtworu"), (self.luz,"LuzPromieniowy"),
                            (self.dlugosc,"DlugoscGwintu")):
            if klucz in stan:
                pole.setDecimals(5)
                pole.setRange(min(pole.minimum(), stan[klucz]), max(pole.maximum(), stan[klucz]))
                pole.setValue(stan[klucz])
        self.odswiez()
        self.poczatkowe = self.parametry()

    def dopasuj_zakladke(self, *_):
        strona=self.zakladki.currentWidget()
        if strona is not None:
            h=strona.sizeHint().height()+self.zakladki.tabBar().sizeHint().height()+12
            self.zakladki.setFixedHeight(max(92,h))

    def zmien_zakres_katalogu(self, *_):
        poprzednia = self.grupa.currentData()
        grupy = dict(self.grupy)
        if self.pokaz_informacje.isChecked():
            grupy.update(self.grupy_info)
        self.grupa.blockSignals(True)
        try:
            self.grupa.clear()
            self.grupa.addItem("Wszystkie zastosowania", "")
            for klucz, nazwy in grupy.items():
                self.grupa.addItem(nazwy["pl"], klucz)
            self.grupa.setCurrentIndex(max(0, self.grupa.findData(poprzednia)))
        finally:
            self.grupa.blockSignals(False)
        self.odswiez_katalog()
        self.dopasuj_zakladke()

    def odswiez_katalog(self, *_):
        wpisy = self.wpisy + self.wpisy_info if self.pokaz_informacje.isChecked() else self.wpisy
        self.widoczne = filtruj(wpisy, self.grupa.currentData(), self.szukaj.text())
        self.lista_specjalna.clear()
        for w in self.widoczne:
            self.lista_specjalna.addItem(w["nazwa"] + ("" if w["cel"] else " · INFO"))
        if self.widoczne:
            self.lista_specjalna.setCurrentRow(0)
        else:
            self.opis_katalogu(-1)

    def opis_katalogu(self, indeks):
        self.miniatura.clear()
        self.opis_specjalny.setToolTip("")
        w = self.widoczne[indeks] if 0 <= indeks < len(self.widoczne) else None
        self.wybierz_specjalny.setEnabled(bool(w and w["cel"]))
        if hasattr(self, 'przycisk') and self.zakladki.currentIndex()==1:
            self.przycisk.setEnabled(False)
            self.status.setText('Najpierw użyj wybranej pozycji katalogowej.')
        if w is None:
            self.opis_specjalny.setText("Brak wyników.")
            return
        uwaga = {"gazy":"Tylko model odniesienia. Bez uszczelnienia i dopuszczenia ciśnieniowego.",
                 "radio":"Tylko gwint sprzęgający, bez styków RF.",
                 "auto":"Tylko gwint, bez gniazda sondy.",
                 "rowery":"Tylko gwint osi. Zweryfikuj skok przed doborem."}
        if w["cel"]:
            self.opis_specjalny.setText(uwaga.get(w["grupa"], f'{w["cel"][1]} · Profil próbny'))
        else:
            self.opis_specjalny.setText(opis_informacyjny(w))
            zrodla = w.get("dane", {}).get("zrodla", [])
            self.opis_specjalny.setToolTip("\n".join(str(z) for z in zrodla))
            self.status.setText("Pozycja informacyjna. Modelowanie niedostępne.")
        for katalog in (Path(__file__).parent / "grafiki", Path(__file__).parent.parent / "grafiki"):
            for sciezka in ilustracje(w):
                plik = katalog / sciezka
                if plik.is_file():
                    pix = QtGui.QPixmap(str(plik))
                    if not pix.isNull():
                        self.miniatura.setPixmap(pix.scaled(100,100,QtCore.Qt.KeepAspectRatio,QtCore.Qt.SmoothTransformation))
                        self.dopasuj_zakladke()
                        return
        self.dopasuj_zakladke()

    def uzyj_katalogu(self):
        i = self.lista_specjalna.currentRow()
        if not 0 <= i < len(self.widoczne):
            return
        cel = self.widoczne[i]["cel"]
        if not cel:
            return
        rodzina, rozmiar = cel
        self.rodzina.setCurrentIndex(self.rodzina.findData(rodzina))
        self.rozmiar.setCurrentText(rozmiar)
        self.zakladki.setCurrentIndex(0)
        self.odswiez()

    def zmien_rodzine(self, *_):
        self.rozmiar.blockSignals(True)
        self.rozmiar.clear()
        self.rozmiar.addItems(list(RODZINY[self.rodzina.currentData()]))
        self.rozmiar.setCurrentText(DOMYSLNE_ROZMIARY[self.rodzina.currentData()])
        self.rozmiar.blockSignals(False)
        self.reprezentacja.setEnabled(True)
        self.dopasuj_otwor()
        self.odswiez()

    def wybierz_operacje(self, *_):
        wew, rura = (para[1].isChecked() for para in self.wybory)
        self.operacja.setCurrentIndex((2 if rura else 3) if wew else int(rura))

    def zachowaj_otwor(self):
        if self.operacja.currentData() == "Otwor slepy":
            self.reczny_otwor = True

    def dopasuj_otwor(self, *_):
        if (self.operacja.currentData() != "Otwor slepy" or (self.edytowany is not None and not self.biezaca_operacja)
                or self.reczny_otwor or self.zaznaczenie):
            return
        h = self.wysokosc.value()
        w = wymiary(self.rodzina.currentData(), self.rozmiar.currentText())
        dl = max(h*0.5, w.podzialka_mm) if w.podzialka_mm < h-0.002 else h*0.5
        self.dlugosc.setValue(dl)
        self.glebokosc.setValue((h+dl)/2)

    def _opisz_rodzaj(self, wewnetrzny):
        walec, rura = self.wybory[1]
        if wewnetrzny:
            walec.setText("Otwór ślepy")
            rura.setText("Tuleja")
            walec.setToolTip("Walec z gwintowanym otworem ślepym")
            rura.setToolTip("Tuleja lub nakrętka: gwint na wylot")
        else:
            walec.setText("Wałek")
            rura.setText("Rura")
            walec.setToolTip("Pełny wałek z gwintem zewnętrznym")
            rura.setToolTip("Rura z gwintem zewnętrznym i otworem na wylot")
        if self.zaznaczenie is None and self.edytowany is None:
            self.opis.setText("Tuleja z gwintem wewnętrznym" if wewnetrzny else "Gwint zewnętrzny · nowa bryła")

    def zmien_operacje(self, *_):
        op = self.operacja.currentData()
        wewnetrzny = op in ("Tuleja", "Otwor slepy")
        self.wybory[0][int(wewnetrzny)].setChecked(True)
        self.wybory[1][int(op in ("Tuleja", "Rurka"))].setChecked(True)
        self._opisz_rodzaj(wewnetrzny)
        if op == "Tuleja" and not self.zaznaczenie and self.cala.isChecked():
            self.dlugosc.setValue(self.wysokosc.value())
        self.reczny_otwor = False
        self.dopasuj_otwor()
        self.odswiez()

    def ustaw_dobor(self, op):
        grupa = "Rura" if op=="Rurka" else "Tuleja"
        if self.ostatnia_grupa==grupa:
            return
        if self.ostatnia_grupa:
            self.reguly[self.ostatnia_grupa] = self.wartosci_doboru()
        self.ostatnia_grupa=grupa
        pref=self.preferencje
        tryb, grubosc, procent, srednica = self.reguly.get(grupa, (
            pref.GetString(grupa+"Tryb","auto"), pref.GetFloat(grupa+"Scianka",2.0),
            pref.GetFloat(grupa+"Procent",55.0), pref.GetFloat(grupa+"Srednica",6.0)))
        for pole, wartosc in ((self.dobor,tryb),(self.scianka,grubosc),
                              (self.procent,procent),(self.dodatkowa,srednica)):
            pole.blockSignals(True)
            if pole is self.dobor:
                pole.setCurrentIndex(max(0,pole.findData(wartosc)))
            else:
                pole.setValue(wartosc)
            pole.blockSignals(False)

    def wartosci_doboru(self):
        return self.dobor.currentData(),self.scianka.value(),self.procent.value(),self.dodatkowa.value()

    def zapisz_dobor(self):
        try:
            rozwiaz(self.parametry())
        except ValueError as blad:
            self.status.setText(str(blad))
            return
        grupa=self.ostatnia_grupa
        tryb,grubosc,procent,srednica=self.wartosci_doboru()
        self.preferencje.SetString(grupa+"Tryb",tryb)
        self.preferencje.SetFloat(grupa+"Scianka",grubosc)
        self.preferencje.SetFloat(grupa+"Procent",procent)
        self.preferencje.SetFloat(grupa+"Srednica",srednica)
        self.status.setText("Zapisano dobór dla nowych rur zewnętrznych." if grupa=="Rura" else "Zapisano dobór dla nowych gwintów wewnętrznych.")

    def parametry(self):
        op=self.operacja.currentData()
        tryb=self.dobor.currentData() if op!="Walek" and not self.zaznaczenie else "reczny"
        grubosc=self.scianka.value()
        if tryb in ("1","1.5","2","3"):
            grubosc,tryb=float(tryb),"scianka"
        return Parametry(self.rodzina.currentData(), self.rozmiar.currentText(),
                         self.operacja.currentData(), self.wysokosc.value(),
                         self.dlugosc.value(), self.dodatkowa.value(),
                         self.glebokosc.value(), self.luz.value(),
                         self.lewy.isChecked(), self.reprezentacja.currentData(),
                         tryb,grubosc,self.procent.value(),self.faza.isChecked() and not self.zaznaczenie,
                         self.rowek.isChecked() and op=="Otwor slepy",
                         self.szerokosc.value(),self.luz_rowka.value())

    def odswiez(self, *_):
        if self.wykonuje:
            return
        if self.zakladki.currentIndex()==1:
            self.przycisk.setEnabled(False)
            i = self.lista_specjalna.currentRow()
            w = self.widoczne[i] if 0 <= i < len(self.widoczne) else None
            self.status.setText("Pozycja informacyjna. Modelowanie niedostępne." if w and not w["cel"]
                                else "Wybierz pozycję i naciśnij „Użyj wybranej pozycji”.")
            return
        op = self.operacja.currentData()
        self.przekroj.ustaw(self.parametry(), bool(self.zaznaczenie))
        pelny = not self.zaznaczenie and op in ("Walek", "Rurka") and self.reprezentacja.currentIndex() != 0
        tuleja = op == "Tuleja" and not self.zaznaczenie
        self.cala.setVisible(tuleja)
        pelny = pelny or (tuleja and self.cala.isChecked())
        self.etykieta_dlugosci.setVisible(not pelny)
        self.dlugosc.setVisible(not pelny)
        self.wysokosc.setToolTip("Gwint na całej wysokości. W ustawieniach możesz skrócić gwint." if tuleja else "Gwint na całej wysokości bryły." if pelny else "")
        self.dlugosc.setToolTip("Gwint obejmuje całą wysokość bryły." if pelny else "")
        if pelny:
            self.dlugosc.blockSignals(True)
            self.dlugosc.setValue(self.wysokosc.value())
            self.dlugosc.blockSignals(False)
        ma_dodatkowa = op != "Walek" and self.zaznaczenie is None
        if ma_dodatkowa:
            self.ustaw_dobor(op)
        tryb=self.dobor.currentData()
        for widoczne,pola in (
                (ma_dodatkowa,(self.dobor,self.etykieta_doboru,self.zapamietaj)),
                (ma_dodatkowa and tryb=="scianka",(self.scianka,self.etykieta_scianki)),
                (ma_dodatkowa and tryb=="auto" and op=="Rurka",(self.procent,self.etykieta_procentu)),
                (ma_dodatkowa and tryb=="reczny",(self.dodatkowa,self.etykieta_dodatkowa)),
                (not self.zaznaczenie,(self.faza,)),
                (op=="Otwor slepy",(self.rowek,)),
                (op=="Otwor slepy" and self.rowek.isChecked(),(self.szerokosc,self.luz_rowka,self.etykieta_szerokosci,self.etykieta_luzu))):
            for pole in pola:
                pole.setVisible(widoczne)
        self.etykieta_doboru.setText("Otwór" if op=="Rurka" else "Średnica bryły")
        self.glebokosc.setVisible(op == "Otwor slepy")
        self.etykieta_glebokosci.setVisible(op == "Otwor slepy")
        self.etykieta_dodatkowa.setText(
            "Średnica otworu" if op == "Rurka" else "Średnica zewnętrzna")
        try:
            if self.zaznaczenie:
                w = self.zaznaczenie[3]
                v,rdzen,granica = sprawdz(w,self.rodzina.currentData(),self.rozmiar.currentText(),
                    self.dlugosc.value(),self.luz.value(),self.reprezentacja.currentIndex()!=0,self.odsuniecie.value())
                cel = rdzen if w.wewnetrzny else granica
                start = self.odsuniecie.value() if self.strona.currentData() else w.dlugosc_mm-self.dlugosc.value()-self.odsuniecie.value()
                self.podglad.setText(
                    f"Powierzchnia Ø {2*w.promien_mm:.3f} → Ø {cel:.3f} mm\n"
                    f"Zakres osi {max(0,start):.3f} – {start+self.dlugosc.value():.3f} mm\n"
                    f"Dostępna długość: {w.dlugosc_mm:.3f} mm · Podziałka: {v.podzialka_mm:.3f} mm")
                self.status.setText("Dopasowanie tylko przez usunięcie materiału. "
                    + ("Model bez zwojów." if self.reprezentacja.currentIndex()==0 else
                       "Zarys próbny. Możliwa kolizja pary gwintów."))
                self.przycisk.setEnabled(True)
                return
            w = wymiary(self.rodzina.currentData(), self.rozmiar.currentText())
            g = rozwiaz(self.parametry())
            if ma_dodatkowa and tryb!="reczny":
                self.dodatkowa.blockSignals(True)
                self.dodatkowa.setValue(g.otwor_mm if op=="Rurka" else g.zew_mm)
                self.dodatkowa.blockSignals(False)
            fmt=lambda v: f"{v:.3f}".replace(".",",")
            opis=[f"Bryła Ø {fmt(g.zew_mm)} mm"]
            if g.otwor_mm:
                opis[0]+=f"   ·   Otwór Ø {fmt(g.otwor_mm)} mm"
                opis.append(f"Ścianka pod gwintem   {fmt(g.scianka_mm)} mm")
            if g.faza_mm:
                opis.append(f"Faza wejściowa   {fmt(g.faza_mm)} × 45°")
            if g.srednica_rowka_mm:
                opis.append(f"Rowek Ø {fmt(g.srednica_rowka_mm)} mm   ·   ścianka {fmt((g.zew_mm-g.srednica_rowka_mm)/2)} mm")
            self.podglad.setText("\n".join(opis))
            stan = ("Uproszczony model bez zwojów."
                if self.reprezentacja.currentIndex() == 0 else
                "Zarys próbny. Możliwa kolizja pary G lub Tr." if self.rodzina.currentData() in ("G", "Tr") else
                "Zarys próbny. Sprawdź pasowanie pary.")
            uwaga = ostrzezenie(self.rodzina.currentData(), self.rozmiar.currentText())
            self.status.setText(stan + ("\n" + uwaga if uwaga else ""))
            self.przycisk.setEnabled(True)
        except ValueError as blad:
            self.podglad.clear()
            self.status.setText(str(blad))
            self.przycisk.setEnabled(False)

    def zamknij_panel(self):
        rodzic=self.parentWidget()
        while rodzic is not None:
            if isinstance(rodzic, QtWidgets.QDockWidget):
                rodzic.hide()
                return
            rodzic=rodzic.parentWidget()
        self.close()

    def raport_biezacy(self):
        opis = raport(self.parametry(), self.status.text(), ".".join(App.Version()[:3]), bool(self.zaznaczenie))

        if self.zaznaczenie:
            return opis + f"\n{self.strona.currentText()} · odsunięcie {self.odsuniecie.value():g} mm"
        return opis + "\nXYZ [mm], ZYX [°] · " + ", ".join(f"{p.value():g}" for p in self.osie)

    def pokaz_diagnostyke(self):
        dialog=QtWidgets.QDialog(self)
        dialog.setWindowTitle("Thread Studio — diagnostyka")
        dialog.resize(720,460)
        layout=QtWidgets.QVBoxLayout(dialog)
        opis=QtWidgets.QLabel("Tylko bieżące ustawienia. Dodatek nie zapisuje historii ani nie wysyła raportu.")
        opis.setWordWrap(True)
        layout.addWidget(opis)
        log=QtWidgets.QPlainTextEdit(self.raport_biezacy())
        log.setReadOnly(True)
        layout.addWidget(log)
        kopiuj=QtWidgets.QPushButton("Kopiuj raport")
        kopiuj.clicked.connect(lambda: QtWidgets.QApplication.clipboard().setText(log.toPlainText()))
        layout.addWidget(kopiuj)
        dialog.exec() if hasattr(dialog,"exec") else dialog.exec_()

    def przesun_mysza(self):
        try:
            body = sprawdz_body(self.edytowany)
            if body.Document != App.ActiveDocument:
                raise ValueError("Wróć do dokumentu z gwintem.")
            gui = Gui.getDocument(body.Document.Name)
            if gui.getInEdit() or Gui.Control.activeDialog():
                raise ValueError("Najpierw zakończ otwartą operację FreeCAD.")
            if self.polozenie() is not None:
                raise ValueError("Najpierw zapisz zmiany położenia wpisane w panelu.")
            if any(k.startswith("Placement") for k,_ in body.ExpressionEngine):
                raise ValueError("Położenie Body jest sterowane wyrażeniem.")
            Gui.Selection.clearSelection()
            gui.setEdit(body.Name, 1)
            aktywny = gui.getInEdit()
            if not aktywny or aktywny.Object != body:
                raise RuntimeError("FreeCAD nie uruchomił uchwytów Body.")
            self.kontrola_ruchu.start()
            self.setEnabled(False)
            self.status.setText("Przeciągnij strzałkę lub łuk. Zatwierdź w zadaniach FreeCAD.")
        except Exception as blad:
            self.status.setText(f"Przesuwanie · {blad}")

    def koniec_ruchu(self):
        try:
            body = sprawdz_body(self.edytowany)
            gui = Gui.getDocument(body.Document.Name)
            if gui.getInEdit():
                return
            self.wstaw_polozenie(body)
            self.status.setText("Położenie Body odczytane. Możesz dalej zmieniać gwint.")
        except Exception:
            self.status.setText("Nie odnaleziono Body. Wybierz bryłę ponownie.")
        self.kontrola_ruchu.stop()
        self.setEnabled(True)

    def utworz_bryle(self):
        if self.wykonuje or not self.przycisk.isEnabled():
            return
        self.wykonuje=True
        self.ostatni_wynik=None
        self.przycisk.setEnabled(False)
        self.status.setText("Trwa tworzenie geometrii…")
        self.postep.show()
        self.repaint()
        try:
            if App.ActiveDocument and Gui.activeDocument().getInEdit():
                raise ValueError("Najpierw zakończ edycję w zadaniach FreeCAD.")
            if self.edytowany is not None:
                obj = zapisz(self.edytowany, self.stan, self.parametry(), self.poczatkowe,
                             self.polozenie(), self.odsuniecie.value(), self.strona.currentData())
                if not self.zaznaczenie:
                    self.wstaw_polozenie(sprawdz_body(obj))
                self.poczatkowe = self.parametry()
                self.stan = wartosci(obj)
            elif self.zaznaczenie:
                obj=utworz_na_walcu(self.zaznaczenie,self.rodzina.currentData(),self.rozmiar.currentText(),
                    self.dlugosc.value(),self.luz.value(),self.lewy.isChecked(),self.reprezentacja.currentIndex()!=0,
                    self.odsuniecie.value(),self.strona.currentData())
            else:
                obj=utworz(self.parametry(), polozenie=self.polozenie())
        except Exception as blad:
            self.status.setText(f"{self.rozmiar.currentText()} · {blad}")
        else:
            self.ostatni_wynik=obj
            nowy = self.edytowany is None
            if nowy:
                # Następne zatwierdzenie w tym formularzu zmienia tę samą cechę.
                self.edytowany = obj
                self.biezaca_operacja = True
                self.stan = wartosci(obj)
                self.poczatkowe = self.parametry()
                if not self.zaznaczenie:
                    self.wstaw_polozenie(sprawdz_body(obj))
                    self.przesun.show()
                self.przycisk.setText("Zmień gwint")
            komunikat = ("Utworzono: " if nowy else "Zapisano zmiany · ") + obj.Label
            ostrzezenia = zakoncz(Gui, obj, nowy)
            if not nowy and self.biezaca_operacja and not self.zaznaczenie:
                try:
                    Gui.getDocument(obj.Document.Name).activeView().fitAll()
                except Exception as blad:
                    ostrzezenia.append(f"Widok · {blad}")
            self.status.setText("\n".join([komunikat] + ostrzezenia))
        finally:
            self.wykonuje=False
            self.postep.hide()
            self.przycisk.setEnabled(True)
        return self.ostatni_wynik


# Jeden wspólny dok. Polecenia pozostają dostępne z menu dla zgodności.
_DOK = None


def _dok():
    global _DOK
    okno = Gui.getMainWindow()
    if _DOK is None:
        _DOK = QtWidgets.QDockWidget("Thread Studio · Precision 01", okno)
        _DOK.setObjectName("ThreadStudioDock")
        # Prawy inspektor STUDIO; drzewo modelu pozostaje po lewej.
        _DOK.setAllowedAreas(QtCore.Qt.RightDockWidgetArea)
        okno.addDockWidget(QtCore.Qt.RightDockWidgetArea, _DOK)
    if _DOK.isFloating() or okno.dockWidgetArea(_DOK) != QtCore.Qt.RightDockWidgetArea:
        _DOK.setFloating(False)
        okno.addDockWidget(QtCore.Qt.RightDockWidgetArea, _DOK)
    return _DOK


def _edytuj(panel):
    from threadstudio_otwor import czy_otwor
    from threadstudio_panel_otworu import pokaz_panel_otworu
    wybor = Gui.Selection.getSelection()
    if len(wybor) > 1:
        raise ValueError("Wybierz tylko jeden gwint.")
    obj = wybor[0] if wybor else getattr(panel, "ostatni_wynik", None)
    if obj is None:
        raise ValueError("Zaznacz cechę Gwint lub Otwór w drzewie modelu.")
    if obj.TypeId == "PartDesign::Body":
        gwinty = [o for o in obj.Group if hasattr(o, "DlugoscGwintu") and hasattr(o, "Rodzina")]
        if len(gwinty) != 1:
            raise ValueError("Zaznacz konkretną cechę gwintu w drzewie Body.")
        obj = gwinty[0]
    if czy_otwor(obj):
        pokaz_panel_otworu(edytowany=obj)
    else:
        pokaz_panel(zrodlo_edycji(obj), obj)


def _zaznaczony_walec():
    """Zaznaczona pełna ściana walcowa ostatniej cechy albo None."""
    try:
        return pobierz_zaznaczenie(Gui)
    except ValueError:
        return None


def gwint_wewnetrzny():
    """Domyślna droga: punkty lub szkic. Zaznaczona ściana istniejącego otworu → gwint na niej."""
    from threadstudio_panel_otworu import pokaz_panel_otworu
    walec = _zaznaczony_walec()
    if walec is not None and walec[3].wewnetrzny:
        return pokaz_panel(walec)
    return pokaz_panel_otworu(None, None, True)


def gwint_zewnetrzny():
    """Zaznaczony wałek → gwint na nim; bez zaznaczenia → nowa bryła z gwintem."""
    walec = _zaznaczony_walec()
    if walec is not None and not walec[3].wewnetrzny:
        return pokaz_panel(walec)
    return pokaz_panel()


def _wykonaj(panel, dzialanie):
    try:
        dzialanie()
    except Exception as blad:
        panel.status.setText(str(blad))


def _rodzaj_panelu(panel):
    """Który przycisk paska podświetlić."""
    if not isinstance(panel, Panel):
        return "wew"
    if panel.zaznaczenie is not None:
        return "wew" if panel.zaznaczenie[3].wewnetrzny else "zew"
    return "wew" if panel.operacja.currentData() in ("Tuleja", "Otwor slepy") else "zew"


def _nawigacja(panel):
    pasek = QtWidgets.QHBoxLayout()
    pasek.setSpacing(4)
    rodzaj = _rodzaj_panelu(panel)
    przyciski = (
        ("Gwint wewnętrzny", "wew", "Otwory gwintowane: kliknij punkty na ścianach lub zaznacz szkic z okręgami. "
                                    "Zaznaczona ściana istniejącego otworu: gwint na niej.", gwint_wewnetrzny),
        ("Gwint zewnętrzny", "zew", "Zaznaczony wałek: gwint na nim. Bez zaznaczenia: nowa bryła z gwintem.",
         gwint_zewnetrzny),
        ("Edytuj", "", "Zaznacz cechę Gwint lub Otwór w drzewie albo edytuj ostatni wynik.", lambda: _edytuj(panel)),
    )
    for nazwa, klucz, podpowiedz, dzialanie in przyciski:
        guzik = QtWidgets.QPushButton(nazwa)
        guzik.setObjectName("wybor")
        guzik.setCheckable(bool(klucz))
        guzik.setChecked(klucz == rodzaj)
        guzik.setToolTip(podpowiedz)
        guzik.clicked.connect(lambda _=False, d=dzialanie: _wykonaj(panel, d))
        pasek.addWidget(guzik, 2 if klucz else 1)
    return pasek


def osadz(panel):
    """Umieść panel z paskiem nawigacji w prawym doku STUDIO."""
    from threadstudio_panel_otworu import sprzatnij
    sprzatnij()
    dok = _dok()
    kontener = QtWidgets.QWidget()
    kontener.setObjectName(styl.NAZWA_PANELU)
    kontener.setStyleSheet(styl.STYL)
    uklad = QtWidgets.QVBoxLayout(kontener)
    uklad.setContentsMargins(0, 0, 0, 0)
    uklad.addLayout(_nawigacja(panel))
    uklad.addWidget(panel, 1)
    poprzedni = dok.widget()
    dok.setWidget(kontener)
    if poprzedni is not None and poprzedni is not kontener:
        poprzedni.deleteLater()
    dok.show()
    dok.raise_()
    Gui.getMainWindow().resizeDocks([dok], [365], QtCore.Qt.Horizontal)
    return panel


def pokaz_panel(zaznaczenie=None, edytowany=None, wewnetrzny=False):
    panel = Panel(zaznaczenie, wewnetrzny)
    if edytowany is not None:
        panel.wczytaj(edytowany)
    return osadz(panel)

def ukryj_panel():
    from threadstudio_panel_otworu import sprzatnij
    sprzatnij()
    if _DOK is not None:
        _DOK.hide()

IKONY = os.path.join(os.path.dirname(__file__), "ikony")


class _Polecenie:
    nazwa, opis, ikona = "", "", "thread.svg"

    def GetResources(self):
        sciezka = os.path.join(IKONY, self.ikona)
        if not os.path.isfile(sciezka):
            sciezka = os.path.join(os.path.dirname(__file__), "thread.svg")
        return {"Pixmap": sciezka, "MenuText": self.nazwa, "ToolTip": self.opis}

    def IsActive(self):
        return True


class PolecenieWewnetrzny(_Polecenie):
    nazwa, ikona = "Gwint wewnętrzny", "gwint_wewnetrzny.svg"
    opis = "Otwory gwintowane w punktach klikniętych na ścianach lub w okręgach szkicu"

    def Activated(self):
        gwint_wewnetrzny()


class PolecenieZewnetrzny(_Polecenie):
    nazwa, ikona = "Gwint zewnętrzny", "gwint_zewnetrzny.svg"
    opis = "Gwint na zaznaczonym wałku albo nowa bryła z gwintem"

    def Activated(self):
        gwint_zewnetrzny()


class PolecenieTulei(_Polecenie):
    nazwa, ikona = "Tuleja z gwintem wewnętrznym", "tuleja.svg"
    opis = "Nowa bryła: tuleja, nakrętka lub walec z gwintowanym otworem ślepym"

    def Activated(self):
        pokaz_panel(wewnetrzny=True)


class PolecenieEdycji(_Polecenie):
    nazwa, opis = "Edytuj gwint", "Wczytaj zaznaczoną cechę Gwint lub Otwór do panelu"

    def Activated(self):
        try:
            _edytuj(None)
        except Exception as blad:
            gwint_wewnetrzny().status.setText(str(blad))


class PolecenieZaznaczenia(_Polecenie):
    """Zgodność z 0.2: dawne „Gwintuj powierzchnię”, poza menu."""
    nazwa, opis = "Gwintuj zaznaczoną ścianę", "Gwint na zaznaczonej ścianie walcowej"

    def Activated(self):
        walec = _zaznaczony_walec()
        if walec is not None:
            pokaz_panel(walec)
        else:
            gwint_wewnetrzny()
