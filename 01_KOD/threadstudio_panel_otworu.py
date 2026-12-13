"""Panel otworu gwintowanego. Ten sam dok, styl i kolejność co panel gwintu."""
import FreeCAD as App
import FreeCADGui as Gui
try:
    from PySide import QtWidgets, QtCore
except ImportError:
    from PySide6 import QtWidgets, QtCore
import threadstudio_styl as styl
from threadstudio_body import zakoncz
from threadstudio_wymiary import RODZINY, NAZWY_RODZIN, DOMYSLNE_ROZMIARY, wymiary
from threadstudio_otwor_wymiary import (
    ParametryOtworu, TYPY, MODELE, ZWOJE, DNA, rozwiaz_otwor, dobierz_rozmiar, opis, wkladka
)
from threadstudio_wskazanie import (
    Wskazanie, pobierz_wskazanie, stanowiska, surowe_polozenia, osie_sciany, os_szkicu,
    uklad, z_elementu, przeciecie, przyciagnij
)
from threadstudio_rodziny import ostrzezenie
from threadstudio_znaczniki import Znaczniki, Wskaznik, blisko, promien_myszy
from threadstudio_otwor import (
    utworz_otwor, zapisz_otwor, parametry, wskazanie, podstawa, sprawdz_zrodlo, czy_otwor
)

CZEKAM = "Kliknij LPM na ścianie bryły w widoku 3D albo zaznacz w drzewie szkic z okręgami."
NAZWY_MODELI = {
    "Ze zwojami": "Ze zwojami",
    "Ze zwojami FDM": "Ze zwojami · luz pod druk FDM",
    "Pod gwintownik": "Pod gwintownik (Ø d−P)",
    "Pod wkręt w tworzywo": "Pod wkręt w tworzywo (≈ 0,85 d)",
    "Wkładka termiczna": "Wkładka termiczna (ruthex)",
    "Gniazdo nakrętki": "Gniazdo nakrętki ISO 4032",
}
PODPOWIEDZI_MODELI = {
    "Ze zwojami": "Zwoje w modelu, bez luzu. Do druku żywicą lub obróbki.",
    "Ze zwojami FDM": "Zwoje z luzem 0,1–0,15 mm na stronę; druk FDM zwęża otwory.",
    "Pod gwintownik": "Gładki otwór d−P; gwint nacinasz po wydruku lub wierceniu.",
    "Pod wkręt w tworzywo": "Śruba metryczna wkręcana prosto w wydruk. Wartość orientacyjna, zrób próbkę.",
    "Wkładka termiczna": "Otwór pod wkładkę wtapianą lutownicą. Wymiary ruthex M2–M6.",
    "Gniazdo nakrętki": "Sześciokąt od czoła z luzem 0,15 mm i otwór przejściowy ISO 273.",
}
STATUS_MODELI = {
    "Ze zwojami": "Zarys próbny. Sprawdź pasowanie ze śrubą.",
    "Ze zwojami FDM": "Zarys próbny z luzem FDM. Wydrukuj próbkę przed serią.",
    "Pod gwintownik": "Gładki otwór pod gwintownik.",
    "Pod wkręt w tworzywo": "Średnica orientacyjna; zależy od tworzywa i ścianek.",
    "Wkładka termiczna": "Wymiary wkładek ruthex. Inny producent: sprawdź kartę.",
    "Gniazdo nakrętki": "Nakrętkę wsuwasz od czoła; płaska ścianka wzdłuż osi U.",
}


def _nowa_tuleja():
    from threadstudio_panel import pokaz_panel
    pokaz_panel(wewnetrzny=True)


PODPOWIEDZ = ("LPM: dodaj punkt · przeciągnij czerwony punkt, aby go przesunąć · "
              "klik w punkt bez ruchu: usuń · krawędź okręgu: jego środek")


def _obiekt_z_info(info):
    """Obiekt i element pod kursorem; kliknięcie w Body oznacza jego ostatnią bryłę."""
    obj = App.getDocument(info["Document"]).getObject(info["Object"])
    if obj is not None and obj.TypeId == "PartDesign::Body":
        obj = podstawa(obj)
    if obj is None or not info.get("Component"):
        raise ValueError("Kliknij ścianę bryły w Body Part Design.")
    return obj, info["Component"]


def _punkt_pod_kursorem(info):
    """Podgląd bez obliczeń bryłowych: punkt trafienia albo środek okręgu."""
    if not info:
        return None
    punkt = App.Vector(info["x"], info["y"], info["z"])
    try:
        obj, nazwa = _obiekt_z_info(info)
        if nazwa.startswith("Edge"):
            krzywa = obj.Shape.getElement(nazwa).Curve
            if hasattr(krzywa, "Center") and hasattr(krzywa, "Radius"):
                body = obj.getParentGeoFeatureGroup()
                return body.getGlobalPlacement().multVec(krzywa.Center)
    except Exception:
        pass
    return punkt


def _inne_otwory(pominiety):
    dokument = App.ActiveDocument
    if dokument is None:
        return []
    wynik = []
    for obj in dokument.Objects:
        if obj is pominiety or not czy_otwor(obj) or "Invalid" in obj.State:
            continue
        try:
            wsk = wskazanie(obj)
            surowe = surowe_polozenia(wsk, obj.PrzesuniecieU.Value, obj.PrzesuniecieV.Value)
            wynik += _do_globalnych(wsk.body, [punkt for punkt, _, _ in surowe])
        except Exception:
            continue
    return wynik


# ── nasłuch kliknięcia w widoku 3D ───────────────────────────────

class _Obserwator:
    """Szkic zaznaczony w drzewie podczas wskazywania zastępuje punkty."""

    def __init__(self, panel):
        self.panel = panel

    def addSelection(self, dokument, obiekt, element, punkt):
        # Poza wywołaniem zwrotnym FreeCAD: zaznaczenie jest już kompletne.
        QtCore.QTimer.singleShot(0, self._obsluz)

    def _obsluz(self):
        try:
            self.panel.po_zaznaczeniu()
        except RuntimeError:
            # Qt usunął panel (np. zamknięty dok); nie nasłuchujemy dalej.
            sprzatnij()


_STAN = {"obserwator": None, "wskaznik": None, "znaczniki": None}


def zatrzymaj_wskazywanie():
    """Koniec dodawania punktów; przeciąganie istniejących działa dalej."""
    if _STAN["obserwator"] is not None:
        Gui.Selection.removeObserver(_STAN["obserwator"])
    _STAN["obserwator"] = None
    if _STAN["znaczniki"] is not None:
        _STAN["znaczniki"].pokaz_kursor(None)


def sprzatnij():
    """Wywoływane przy każdej zmianie panelu w doku i przy zamknięciu."""
    zatrzymaj_wskazywanie()
    if _STAN["wskaznik"] is not None:
        _STAN["wskaznik"].usun()
        _STAN["wskaznik"] = None
    if _STAN["znaczniki"] is not None:
        _STAN["znaczniki"].usun()
        _STAN["znaczniki"] = None


def _widok_3d():
    dokument = Gui.activeDocument()
    widok = dokument.activeView() if dokument else None
    if widok is None or not hasattr(widok, "addEventCallbackPivy"):
        raise ValueError("Przejdź do widoku 3D dokumentu z bryłą.")
    return widok


def _do_globalnych(body, punkty):
    gp = body.getGlobalPlacement()
    return [gp.multVec(p) for p in punkty]


def _pokaz(widzety, stan):
    for widzet in widzety:
        widzet.setVisible(stan)


def _opis_wskazania(wsk):
    if wsk.opis:
        return wsk.opis
    if wsk.szkic is not None:
        ile = len(surowe_polozenia(wsk))
        return f"Szkic {wsk.szkic.Label} · otwory: {ile}"
    if len(wsk.polozenia) == 1:
        xyz = ", ".join(f"{x:.2f}" for x in wsk.polozenia[0].Base)
        return f"Punkt na ścianie · {xyz}"
    return f"Punkty na ścianach: {len(wsk.polozenia)}"


class PanelOtworu(QtWidgets.QWidget):
    def __init__(self, wsk=None, edytowany=None):
        super().__init__(Gui.getMainWindow())
        self.setObjectName(styl.NAZWA_PANELU)
        self.setStyleSheet(styl.STYL)
        self.setMinimumWidth(330)
        self.wsk, self.nowe_wskazanie = wsk, None
        self.edytowany = self.ostatni_wynik = edytowany
        self.wykonuje = self.reczne_dlugosci = self.wskazuje = False
        self._pamiec = (None, None)
        self.punkty, self.srednica_punktow = [], 0.0
        self.przeciagany, self.start_px, self.przesunieto = None, (0, 0), False
        self._ostatni_blad_ruchu = ""
        self._zegar_przeciagania = QtCore.QTimer(self)
        self._zegar_przeciagania.setInterval(40)
        self._zegar_przeciagania.timeout.connect(self._sprawdz_przycisk)
        self._buduj()
        if edytowany is not None:
            self._wczytaj(edytowany)
        elif wsk is not None:
            self._przyjmij(wsk)
        else:
            self.opis_zrodla.setText(CZEKAM)
        self._przyciski_wskazywania()

    # ── budowa ──────────────────────────────────────────────────

    def _buduj(self):
        glowny = QtWidgets.QVBoxLayout(self)
        glowny.setContentsMargins(12, 8, 12, 10)
        glowny.setSpacing(7)
        self.naglowek = QtWidgets.QLabel("Otwór gwintowany")
        self.naglowek.setObjectName("naglowek")
        glowny.addWidget(self.naglowek)
        glowny.addWidget(self._przewijanie(), 1)
        self._stopka(glowny)
        self._polacz()

    def _przewijanie(self):
        przewijanie = QtWidgets.QScrollArea()
        przewijanie.setFrameShape(QtWidgets.QFrame.NoFrame)
        przewijanie.setWidgetResizable(True)
        przewijanie.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        tresc = QtWidgets.QWidget()
        przewijanie.setWidget(tresc)
        uklad = QtWidgets.QVBoxLayout(tresc)
        uklad.setContentsMargins(2, 2, 2, 2)
        uklad.addLayout(self._zrodlo())
        formularz = QtWidgets.QFormLayout()
        formularz.setRowWrapPolicy(QtWidgets.QFormLayout.WrapLongRows)
        formularz.setFieldGrowthPolicy(QtWidgets.QFormLayout.AllNonFixedFieldsGrow)
        uklad.addLayout(formularz)
        self._pola(formularz)
        self.podglad = QtWidgets.QLabel()
        self.podglad.setObjectName("wymiary")
        self.podglad.setWordWrap(True)
        uklad.addWidget(self.podglad)
        self._sekcja_polozenia(uklad)
        self._sekcja_ustawien(uklad)
        uklad.addStretch()
        return przewijanie

    def _zrodlo(self):
        uklad = QtWidgets.QVBoxLayout()
        self.opis_zrodla = QtWidgets.QLabel()
        self.opis_zrodla.setObjectName("zrodlo")
        self.opis_zrodla.setWordWrap(True)
        self.opis_zrodla.setTextFormat(QtCore.Qt.PlainText)
        rzad = QtWidgets.QHBoxLayout()
        self.wskaz = QtWidgets.QPushButton("Zmień punkty")
        self.wskaz.setToolTip("LPM na ścianie dodaje punkt, LPM na czerwonym punkcie go usuwa.")
        self.cofnij = QtWidgets.QPushButton("Cofnij punkt")
        self.edytuj_szkic = QtWidgets.QPushButton("Edytuj szkic")
        self.edytuj_szkic.setToolTip("Przesuń okrąg w szkicu; otwór podąży za nim.")
        for przycisk in (self.wskaz, self.cofnij, self.edytuj_szkic):
            rzad.addWidget(przycisk)
        uklad.addWidget(self.opis_zrodla)
        uklad.addLayout(rzad)
        return uklad

    def _pola(self, f):
        pasek, self.typy = styl.para_wyboru(TYPY, self, self.odswiez)
        self.typy[1].setChecked(True)
        f.addRow(pasek)
        self.rodzina = styl.lista(NAZWY_RODZIN)
        self.rozmiar = QtWidgets.QComboBox()
        f.addRow("Rodzina", self.rodzina)
        f.addRow("Rozmiar", self.rozmiar)
        self.model = styl.lista([(NAZWY_MODELI[m], m) for m in MODELE])
        for i, m in enumerate(MODELE):
            self.model.setItemData(i, PODPOWIEDZI_MODELI[m], QtCore.Qt.ToolTipRole)
        f.addRow("Model", self.model)
        self.na_wylot = QtWidgets.QCheckBox("Gwint na całej grubości")
        self.na_wylot.setChecked(True)
        f.addRow(self.na_wylot)
        self.dlugosc, self.glebokosc = styl.liczba(9), styl.liczba(12)
        self.et_dlugosci = QtWidgets.QLabel("Długość gwintu")
        self.et_glebokosci = QtWidgets.QLabel("Głębokość otworu")
        f.addRow(self.et_dlugosci, self.dlugosc)
        f.addRow(self.et_glebokosci, self.glebokosc)
        self.dno = styl.lista(((DNA[0], DNA[0]), (DNA[1], DNA[1])))
        self.et_dna = QtWidgets.QLabel("Dno")
        f.addRow(self.et_dna, self.dno)
        self._wykonczenie(f)

    def _wykonczenie(self, f):
        self.faza = QtWidgets.QCheckBox("Faza wejściowa 45°")
        self.faza.setChecked(True)
        self.faza.setToolTip("Pogłębienie 90° do ok. 1,05 średnicy gwintu.")
        self.podciecie = QtWidgets.QCheckBox("Podcięcie za gwintem")
        self.podciecie.setToolTip("Pierścieniowy rowek między końcem gwintu a dnem otworu.")
        self.szerokosc, self.luz_podciecia = styl.liczba(1), styl.liczba(.1, .01, 2)
        self.luz_podciecia.setSingleStep(.05)
        self.et_szerokosci = QtWidgets.QLabel("Szerokość podcięcia")
        self.et_luzu = QtWidgets.QLabel("Pod dnem zwoju")
        f.addRow(self.faza)
        f.addRow(self.podciecie)
        f.addRow(self.et_szerokosci, self.szerokosc)
        f.addRow(self.et_luzu, self.luz_podciecia)

    def _sekcja(self, uklad, tytul):
        przelacznik = styl.sekcja(tytul)
        zawartosc = QtWidgets.QWidget()
        przelacznik.toggled.connect(zawartosc.setVisible)
        zawartosc.hide()
        uklad.addWidget(przelacznik)
        uklad.addWidget(zawartosc)
        return przelacznik, QtWidgets.QFormLayout(zawartosc)

    def _sekcja_polozenia(self, uklad):
        self.przelacznik_polozenia, f = self._sekcja(uklad, "Korekta położenia")
        self.du, self.dv = styl.liczba(0, -10000, 10000), styl.liczba(0, -10000, 10000)
        for pole in (self.du, self.dv):
            pole.setSingleStep(.5)
        self.et_u, self.et_v = QtWidgets.QLabel("Wzdłuż U"), QtWidgets.QLabel("Wzdłuż V")
        f.addRow(self.et_u, self.du)
        f.addRow(self.et_v, self.dv)
        uwaga = QtWidgets.QLabel("Przesunięcie w płaszczyźnie ściany, w osiach Body. "
                                 "Przy szkicu możesz też przesunąć sam okrąg.")
        uwaga.setWordWrap(True)
        f.addRow(uwaga)

    def _sekcja_ustawien(self, uklad):
        _, f = self._sekcja(uklad, "Ustawienia")
        self.luz = styl.liczba(0, 0, 10)
        self.luz.setToolTip("Luz promieniowy jednej strony. Nie zastępuje tolerancji normowej.")
        self.lewy = QtWidgets.QCheckBox("Lewy")
        f.addRow("Luz promieniowy", self.luz)
        f.addRow("Kierunek", self.lewy)
        tuleja = QtWidgets.QPushButton("Tuleja lub nakrętka jako nowa bryła")
        tuleja.setToolTip("Osobna bryła z gwintem wewnętrznym, bez wskazywania ściany.")
        tuleja.clicked.connect(_nowa_tuleja)
        f.addRow(tuleja)

    def _stopka(self, glowny):
        self.status = QtWidgets.QLabel()
        self.status.setTextFormat(QtCore.Qt.PlainText)
        self.status.setWordWrap(True)
        self.status.setMinimumHeight(34)
        self.postep = QtWidgets.QProgressBar()
        self.postep.setRange(0, 0)
        self.postep.setTextVisible(False)
        self.postep.hide()
        rzad = QtWidgets.QHBoxLayout()
        zamknij = QtWidgets.QPushButton("Zamknij panel")
        zamknij.clicked.connect(self.zamknij)
        self.przycisk = QtWidgets.QPushButton("Utwórz otwór")
        self.przycisk.setObjectName("utworz")
        self.przycisk.clicked.connect(self.utworz)
        rzad.addWidget(zamknij)
        rzad.addWidget(self.przycisk)
        for widzet in (self.status, self.postep):
            glowny.addWidget(widzet)
        glowny.addLayout(rzad)

    def _polacz(self):
        self.wskaz.clicked.connect(self.przelacz_wskazywanie)
        self.cofnij.clicked.connect(self.cofnij_punkt)
        self.edytuj_szkic.clicked.connect(self._otworz_szkic)
        self.rodzina.currentIndexChanged.connect(self._zmien_rodzine)
        self.rozmiar.currentIndexChanged.connect(self._domyslne_dlugosci)
        for pole in (self.dlugosc, self.glebokosc):
            pole.editingFinished.connect(self._zapamietaj_reczne)
        for pole in (self.dlugosc, self.glebokosc, self.szerokosc, self.luz_podciecia,
                     self.du, self.dv, self.luz):
            pole.valueChanged.connect(self.odswiez)
        for pole in (self.rozmiar, self.dno):
            pole.currentIndexChanged.connect(self.odswiez)
        self.model.currentIndexChanged.connect(self._domyslne_dlugosci)
        for pole in (self.na_wylot, self.faza, self.podciecie, self.lewy):
            pole.toggled.connect(self.odswiez)
        self._zmien_rodzine()

    # ── wartości ────────────────────────────────────────────────

    def parametry(self):
        return ParametryOtworu(
            self.rodzina.currentData(), self.rozmiar.currentText(),
            TYPY[int(self.typy[1].isChecked())], self.model.currentData(),
            self.dlugosc.value(), self.glebokosc.value(), self.na_wylot.isChecked(),
            self.dno.currentData(), self.faza.isChecked(), self.podciecie.isChecked(),
            self.szerokosc.value(), self.luz_podciecia.value(), self.luz.value(),
            self.lewy.isChecked())

    def _ustaw(self, p):
        self.rodzina.setCurrentIndex(self.rodzina.findData(p.rodzina))
        self.rozmiar.setCurrentText(p.rozmiar)
        self.typy[TYPY.index(p.typ)].setChecked(True)
        for pole, wartosc in ((self.model, p.model), (self.dno, p.dno)):
            pole.setCurrentIndex(pole.findData(wartosc))
        for pole, wartosc in ((self.dlugosc, p.dlugosc_mm), (self.glebokosc, p.glebokosc_mm),
                              (self.szerokosc, p.szerokosc_podciecia_mm),
                              (self.luz_podciecia, p.luz_podciecia_mm), (self.luz, p.luz_promieniowy_mm)):
            pole.setValue(wartosc)
        for pole, stan in ((self.na_wylot, p.gwint_na_wylot), (self.faza, p.faza),
                           (self.podciecie, p.podciecie), (self.lewy, p.lewy)):
            pole.setChecked(stan)

    def _zmien_rodzine(self, *_):
        self.rozmiar.blockSignals(True)
        self.rozmiar.clear()
        self.rozmiar.addItems(list(RODZINY[self.rodzina.currentData()]))
        rodzina = self.rodzina.currentData()
        self.rozmiar.setCurrentText("M6" if rodzina == "M" else DOMYSLNE_ROZMIARY[rodzina])
        self.rozmiar.blockSignals(False)
        self._domyslne_dlugosci()

    def _zapamietaj_reczne(self):
        self.reczne_dlugosci = True

    def _domyslne_dlugosci(self, *_):
        """Wkręcenie ok. 1,5 d i zapas trzech zwojów pod gwintem, dopóki nie wpiszesz własnych."""
        if self.reczne_dlugosci or self.edytowany is not None:
            self.odswiez()
            return
        w = wymiary(self.rodzina.currentData(), self.rozmiar.currentText())
        dlugosc = round(1.5 * w.srednica_mm, 1)
        glebokosc = round(dlugosc + 3 * w.podzialka_mm, 1)
        if self.model.currentData() == "Wkładka termiczna":
            try:
                # Otwór 1 mm głębszy niż wkładka: miejsce na wypchnięty materiał.
                glebokosc = wkladka(self.parametry())[1] + 1.0
            except ValueError:
                pass
        for pole, wartosc in ((self.dlugosc, dlugosc), (self.glebokosc, glebokosc)):
            pole.blockSignals(True)
            pole.setValue(wartosc)
            pole.blockSignals(False)
        self.odswiez()
        # Domyślna głębokość nie może dać błędu: za cienki materiał → na wylot.
        self._dobierz_typ()

    # ── wskazanie miejsca ───────────────────────────────────────

    def przelacz_wskazywanie(self):
        if self.wskazuje:
            self.zakoncz_wskazywanie()
        else:
            self.wskazuj()

    def wskazuj(self):
        """Tryb punktów: pomarańczowy znacznik pod kursorem, LPM zostawia czerwony punkt."""
        try:
            widok = _widok_3d()
        except ValueError as blad:
            self.status.setText(str(blad))
            return
        zatrzymaj_wskazywanie()
        self._punkty_do_edycji()
        self.pokaz_znaczniki(widok)
        _STAN["obserwator"] = _Obserwator(self)
        Gui.Selection.addObserver(_STAN["obserwator"])
        self.wskazuje = True
        self._przyciski_wskazywania()

    def zakoncz_wskazywanie(self):
        zatrzymaj_wskazywanie()
        self.wskazuje = False
        self._przyciski_wskazywania()

    def _przyciski_wskazywania(self):
        self.wskaz.setText("Zakończ wskazywanie" if self.wskazuje else "Zmień punkty")
        self.cofnij.setVisible(self.wskazuje)
        self.cofnij.setEnabled(bool(self.punkty))
        wsk = self._wskazanie()
        opis = _opis_wskazania(wsk) if wsk is not None else ""
        if self.wskazuje:
            opis = (opis + "\n" if opis else "") + PODPOWIEDZ
        self.opis_zrodla.setText(opis or CZEKAM)

    def _punkty_do_edycji(self):
        """Istniejące punkty z wliczoną korektą U/V, żeby dalsze kliknięcia ich nie przesuwały."""
        wsk = self._wskazanie()
        if self.punkty or wsk is None or wsk.szkic is not None:
            return
        przesuniete = bool(self.du.value() or self.dv.value())
        self.punkty = [uklad(punkt, os) for punkt, os, _ in surowe_polozenia(wsk, self.du.value(), self.dv.value())]
        self.body_punktow, self.obiekt_punktow = wsk.body, wsk.obiekt
        for pole in (self.du, self.dv):
            pole.blockSignals(True)
            pole.setValue(0)
            pole.blockSignals(False)
        if przesuniete:
            self._po_zmianie_punktow(pierwszy=False)

    # ── mysz: przeciąganie i dodawanie ───────────────────────────

    def _punkty_z_osiami(self):
        """[(punkt, oś)] globalnie dla punktów, które można chwycić; szkic przesuwa się w szkicu."""
        if self.punkty:
            gp = self.body_punktow.getGlobalPlacement()
            return [(gp.multVec(pl.Base), gp.Rotation.multVec(pl.Rotation.multVec(App.Vector(0, 0, 1))))
                    for pl in self.punkty]
        wsk = self._wskazanie()
        if wsk is None or wsk.szkic is not None:
            return []
        gp = wsk.body.getGlobalPlacement()
        return [(gp.multVec(p), gp.Rotation.multVec(os))
                for p, os, _ in surowe_polozenia(wsk, self.du.value(), self.dv.value())]

    def _trafiony(self, info, pozycja):
        """Indeks punktu pod kursorem: znacznik na ekranie albo ściana samego otworu lub fazy."""
        widok = _widok_3d()
        lista = self._punkty_z_osiami()
        for i, (punkt, _) in enumerate(lista):
            if blisko(widok, punkt, pozycja):
                return i
        if not info or not lista:
            return None
        trafienie = App.Vector(info["x"], info["y"], info["z"])
        zasieg = 0.55 * wymiary(self.rodzina.currentData(), self.rozmiar.currentText()).srednica_mm + 0.5
        for i, (punkt, os) in enumerate(lista):
            d = trafienie - punkt
            if d.dot(os) > -0.5 and (d - os * d.dot(os)).Length <= zasieg:
                return i
        return None

    def _ruch(self, info, pozycja, shift):
        try:
            if self.przeciagany is not None:
                self._przeciagnij(pozycja, shift)
                return
            znaczniki = _STAN["znaczniki"]
            if znaczniki is None:
                return
            i = self._trafiony(info, pozycja)
            if i is not None:
                znaczniki.pokaz_kursor(self._punkty_z_osiami()[i][0])
            else:
                znaczniki.pokaz_kursor(_punkt_pod_kursorem(info) if self.wskazuje else None)
        except Exception as blad:
            # Ruch myszy nie może przerywać pracy w widoku, ale błąd nie może zniknąć bez śladu.
            if str(blad) != self._ostatni_blad_ruchu:
                self._ostatni_blad_ruchu = str(blad)
                App.Console.PrintWarning(f"Thread Studio · ruch myszy: {blad}\n")

    def _wcisniecie(self, info, pozycja):
        """True = zdarzenie nasze. Chwytamy punkt; w trybie dodawania stawiamy nowy."""
        try:
            i = self._trafiony(info, pozycja)
            if i is not None:
                self._punkty_do_edycji()
                self.przeciagany, self.start_px, self.przesunieto = i, pozycja, False
                self._zegar_przeciagania.start()
                return True
            if self.wskazuje:
                self._dodaj(info)
                return True
        except Exception as blad:
            self.status.setText(str(blad))
            return self.wskazuje
        return False

    def _przeciagnij(self, pozycja, shift):
        """Punkt jedzie po płaszczyźnie swojej ściany; krok 0,1 mm, z Shift 1 mm."""
        if max(abs(pozycja[0] - self.start_px[0]), abs(pozycja[1] - self.start_px[1])) < 3:
            return
        pl = self.punkty[self.przeciagany]
        gp = self.body_punktow.getGlobalPlacement()
        os = pl.Rotation.multVec(App.Vector(0, 0, 1))
        poczatek, kierunek = promien_myszy(_widok_3d(), pozycja)
        trafienie = przeciecie(poczatek, kierunek, gp.multVec(pl.Base), gp.Rotation.multVec(os))
        if trafienie is None:
            return
        lokalny = przyciagnij(gp.inverse().multVec(trafienie), os, 1.0 if shift else 0.1)
        self.punkty[self.przeciagany] = uklad(lokalny, os)
        self.przesunieto = True
        xyz = ", ".join(f"{x:.2f}".replace(".", ",") for x in lokalny)
        self.status.setText(f"Przesuwanie · {xyz} · Shift: skok 1 mm")
        _STAN["znaczniki"].pokaz_punkty([p for p, _ in self._punkty_z_osiami()])
        _STAN["znaczniki"].pokaz_kursor(None)

    def _puszczenie(self, info, pozycja):
        self._zakoncz_przeciaganie()

    def _sprawdz_przycisk(self):
        """FreeCAD czasem połyka puszczenie przycisku (nagranie 13.12): Qt zna prawdziwy stan myszy."""
        if self.przeciagany is None:
            self._zegar_przeciagania.stop()
        elif not QtWidgets.QApplication.mouseButtons() & QtCore.Qt.LeftButton:
            self._zakoncz_przeciaganie()

    def _zakoncz_przeciaganie(self, zapisz=True):
        """Punkt zostaje tam, gdzie go widać; istniejący otwór od razu się przelicza."""
        self._zegar_przeciagania.stop()
        if _STAN["wskaznik"] is not None:
            _STAN["wskaznik"].przechwycony = False
        i, self.przeciagany = self.przeciagany, None
        if i is None:
            return
        if not self.przesunieto:
            if self.wskazuje:       # klik bez ruchu w trybie dodawania usuwa punkt
                del self.punkty[i]
                self._po_zmianie_punktow()
            return
        self._po_zmianie_punktow(pierwszy=False)
        if zapisz and self.edytowany is not None:
            # Poza obsługą zdarzenia Coin: przeliczenie gwintu trwa chwilę.
            QtCore.QTimer.singleShot(0, self.utworz)

    def _dodaj(self, info):
        if not info:
            raise ValueError("Kliknij na bryle. Obrót i przesuwanie widoku działają jak zwykle.")
        obj, nazwa = _obiekt_z_info(info)
        nowy = z_elementu(obj, nazwa, App.Vector(info["x"], info["y"], info["z"]))
        if self.punkty and nowy.body is not self.body_punktow:
            raise ValueError("Wszystkie punkty jednego otworu muszą leżeć w tym samym Body.")
        if not self.punkty:
            self.body_punktow, self.obiekt_punktow = nowy.body, nowy.obiekt
            self.srednica_punktow = nowy.srednica_mm
        self.punkty.append(nowy.polozenia[0])
        self._po_zmianie_punktow(nowy.opis)

    def cofnij_punkt(self):
        if self.punkty:
            self.punkty.pop()
            self._po_zmianie_punktow()

    def _po_zmianie_punktow(self, opis="", pierwszy=None):
        if not self.punkty:
            self._ustaw_wskazanie(None)
            return
        wsk = Wskazanie(self.body_punktow, self.obiekt_punktow, polozenia=tuple(self.punkty),
                        srednica_mm=self.srednica_punktow, opis=opis if len(self.punkty) == 1 else "")
        self._ustaw_wskazanie(wsk, pierwszy=len(self.punkty) == 1 if pierwszy is None else pierwszy)

    def po_zaznaczeniu(self):
        try:
            wsk = pobierz_wskazanie(Gui)
        except ValueError:
            return
        if wsk.szkic is None:
            return      # ściany obsługuje kliknięcie w widoku
        self.zakoncz_wskazywanie()
        self.punkty = []
        self._ustaw_wskazanie(wsk)

    def _przyjmij(self, wsk):
        """Wskazanie z zaznaczenia przy otwarciu panelu."""
        if wsk.szkic is None:
            self.punkty = list(wsk.polozenia)
            self.body_punktow, self.obiekt_punktow = wsk.body, wsk.obiekt
            self.srednica_punktow = wsk.srednica_mm
        self._ustaw_wskazanie(wsk)

    def _ustaw_wskazanie(self, wsk, pierwszy=True):
        if self.edytowany is not None:
            self.nowe_wskazanie = wsk
            if wsk is not None:
                self.status.setText("Nowe położenie. Naciśnij „Zapisz zmiany”.")
        else:
            self.wsk = wsk
            if wsk is not None and pierwszy:
                self._dobierz_z_okregu(wsk)
        self._przyciski_wskazywania()
        self.odswiez()
        if wsk is not None and pierwszy:
            self._dobierz_typ()

    def _dobierz_z_okregu(self, wsk):
        if not wsk.srednica_mm:
            return
        self.rodzina.setCurrentIndex(self.rodzina.findData("M"))
        self.rozmiar.setCurrentText(dobierz_rozmiar(wsk.srednica_mm))

    def _dobierz_typ(self):
        """Cienka ścianka: od razu otwór przelotowy z gwintem na całej grubości."""
        try:
            grubosc = min(s.grubosc_mm for s in self._stanowiska())
        except Exception:
            return
        if grubosc <= self.glebokosc.value():
            self.typy[0].setChecked(True)
            self.odswiez()

    def _otworz_szkic(self):
        szkic = self._wskazanie().szkic
        if szkic is not None:
            Gui.getDocument(szkic.Document.Name).setEdit(szkic.Name)
            self.status.setText("Po zamknięciu szkicu naciśnij „Zmień otwór”, aby odświeżyć podgląd.")

    # ── podgląd ─────────────────────────────────────────────────

    def _wskazanie(self):
        return self.nowe_wskazanie or self.wsk

    def _ksztalt(self):
        if self.edytowany is not None:
            return self.edytowany.Zrodlo.Shape
        return podstawa(self.wsk.body).Shape

    def _stanowiska(self):
        wsk, ksztalt = self._wskazanie(), self._ksztalt()
        du, dv = self.du.value(), self.dv.value()
        # Odczyt surowych położeń jest tani i wychwytuje zmiany w szkicu.
        klucz = (id(wsk), ksztalt.hashCode(), repr(surowe_polozenia(wsk, du, dv)))
        if self._pamiec[0] != klucz:
            self._pamiec = (klucz, stanowiska(ksztalt, wsk, du, dv))
        return self._pamiec[1]

    def _widocznosc(self):
        slepy = self.typy[1].isChecked()
        zwoje = self.model.currentData() in ZWOJE
        caly = not slepy and self.na_wylot.isChecked()
        _pokaz((self.na_wylot,), zwoje and not slepy)
        _pokaz((self.et_dlugosci, self.dlugosc), zwoje and not caly)
        self.faza.setVisible(self.model.currentData() != "Gniazdo nakrętki")
        _pokaz((self.et_glebokosci, self.glebokosc, self.et_dna, self.dno, self.podciecie), slepy)
        self.podciecie.setEnabled(zwoje)
        podciecie = slepy and zwoje and self.podciecie.isChecked()
        _pokaz((self.et_szerokosci, self.szerokosc, self.et_luzu, self.luz_podciecia), podciecie)
        wsk = self._wskazanie()
        self.edytuj_szkic.setVisible(wsk is not None and wsk.szkic is not None)

    def _opisz_osie(self, wsk):
        os = (os_szkicu(wsk.szkic) if wsk.szkic is not None
              else wsk.polozenia[0].Rotation.multVec(App.Vector(0, 0, 1)))
        _, _, nazwa_u, nazwa_v = osie_sciany(os)
        self.et_u.setText(f"Wzdłuż {nazwa_u}")
        self.et_v.setText(f"Wzdłuż {nazwa_v}")

    def _srodki(self, lista):
        if len(lista) == 1:
            xyz = ", ".join(f"{x:.2f}".replace(".", ",") for x in lista[0].punkt)
            return f"\nŚrodek w Body   {xyz}   ·   materiał {lista[0].grubosc_mm:.2f} mm"
        najmniej = min(s.grubosc_mm for s in lista)
        return f"\nOtworów: {len(lista)}   ·   najcieńszy materiał {najmniej:.2f} mm"

    def odswiez(self, *_):
        if self.wykonuje:
            return
        self._widocznosc()
        self._odswiez_znaczniki()
        wsk = self._wskazanie()
        if wsk is None:
            self.podglad.clear()
            self.przycisk.setEnabled(False)
            return
        try:
            self._opisz_osie(wsk)
            if self.edytowany is None:
                sprawdz_zrodlo(wsk)
            lista, p = self._stanowiska(), self.parametry()
            geometrie = [rozwiaz_otwor(p, s.grubosc_mm) for s in lista]
            self.podglad.setText(opis(geometrie[0], p) + self._srodki(lista))
            uwaga = ostrzezenie(p.rodzina, p.rozmiar)
            self.status.setText(STATUS_MODELI[p.model] + ("\n" + uwaga if uwaga else ""))
            self.przycisk.setEnabled(True)
        except Exception as blad:
            self.podglad.clear()
            self.status.setText(str(blad))
            self.przycisk.setEnabled(False)

    # ── znaczniki ───────────────────────────────────────────────

    def pokaz_znaczniki(self, widok=None):
        try:
            widok = widok or _widok_3d()
        except ValueError:
            return
        if _STAN["znaczniki"] is None:
            _STAN["znaczniki"] = Znaczniki(widok)
        if _STAN["wskaznik"] is None:
            _STAN["wskaznik"] = Wskaznik(widok, self._ruch, self._wcisniecie, self._puszczenie)
        self._odswiez_znaczniki()

    def _punkty_biezace(self):
        wsk = self._wskazanie()
        if self.punkty or wsk is None or wsk.szkic is None:
            return [p for p, _ in self._punkty_z_osiami()]
        surowe = surowe_polozenia(wsk, self.du.value(), self.dv.value())
        return _do_globalnych(wsk.body, [punkt for punkt, _, _ in surowe])

    def _odswiez_znaczniki(self):
        znaczniki = _STAN["znaczniki"]
        if znaczniki is None:
            return
        try:
            znaczniki.pokaz_punkty(self._punkty_biezace())
            znaczniki.pokaz_inne(_inne_otwory(self.edytowany))
        except Exception:
            znaczniki.pokaz_punkty([])     # np. szkic w trakcie edycji

    # ── zapis ───────────────────────────────────────────────────

    def _wczytaj(self, obj):
        self.wsk = wskazanie(obj)
        self.naglowek.setText("Edycja · " + obj.Label)
        self.przycisk.setText("Zapisz zmiany")
        self._ustaw(parametry(obj))
        self.du.setValue(obj.PrzesuniecieU.Value)
        self.dv.setValue(obj.PrzesuniecieV.Value)
        self.przelacznik_polozenia.setChecked(True)
        self.opis_zrodla.setText(_opis_wskazania(self.wsk))
        self.odswiez()

    def _wykonaj_zapis(self):
        p, du, dv = self.parametry(), self.du.value(), self.dv.value()
        if self.edytowany is None:
            return utworz_otwor(self.wsk, p, du, dv)
        return zapisz_otwor(self.edytowany, p, du, dv, self.nowe_wskazanie)

    def utworz(self):
        # Przycisk wciśnięty w trakcie przeciągania: zapisujemy to, co pokazuje czerwony punkt.
        self._zakoncz_przeciaganie(zapisz=False)
        if self.wykonuje or not self.przycisk.isEnabled():
            return
        self.wykonuje = True
        self.przycisk.setEnabled(False)
        self.status.setText("Trwa wycinanie otworu…")
        self.postep.show()
        self.repaint()
        try:
            obj = self._wykonaj_zapis()
        except Exception as blad:
            self.status.setText(f"{self.rozmiar.currentText()} · {blad}")
        else:
            self._po_zapisie(obj)
        finally:
            self.wykonuje = False
            self.postep.hide()
            self.przycisk.setEnabled(True)

    def _po_zapisie(self, obj):
        komunikat = ("Utworzono: " if self.edytowany is None else "Zapisano zmiany · ") + obj.Label
        self.edytowany = self.ostatni_wynik = obj
        self.wsk, self.nowe_wskazanie = wskazanie(obj), None
        self.przycisk.setText("Zmień otwór")
        self.punkty = []
        self.zakoncz_wskazywanie()
        self._odswiez_znaczniki()
        # Bez zmiany widoku: użytkownik patrzy na miejsce otworu.
        self.status.setText("\n".join([komunikat] + zakoncz(Gui, obj, False)))

    def zamknij(self):
        sprzatnij()
        rodzic = self.parentWidget()
        while rodzic is not None:
            if isinstance(rodzic, QtWidgets.QDockWidget):
                rodzic.hide()
                return
            rodzic = rodzic.parentWidget()
        self.close()


def pokaz_panel_otworu(wsk=None, edytowany=None, z_zaznaczenia=False):
    """Bez wskazania panel czeka na kliknięcie w widoku 3D."""
    from threadstudio_panel import osadz
    if wsk is None and edytowany is None and z_zaznaczenia:
        try:
            wsk = pobierz_wskazanie(Gui)
        except ValueError:
            wsk = None
    panel = PanelOtworu(None if edytowany else wsk, edytowany)
    osadz(panel)    # sprząta znaczniki i nasłuch poprzedniego panelu
    panel.pokaz_znaczniki()
    if wsk is None and edytowany is None:
        panel.wskazuj()
    return panel
