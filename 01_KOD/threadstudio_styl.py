"""Wspólny wygląd paneli STUDIO · Precision 01.

Jeden arkusz i te same fabryki kontrolek dla wszystkich paneli Thread Studio,
żeby gwint na bryle, na powierzchni i otwór gwintowany wyglądały jednakowo.
"""
try:
    from PySide import QtWidgets
except ImportError:
    from PySide6 import QtWidgets

NAZWA_PANELU = "ThreadStudioPanel"

STYL = (
    "#ThreadStudioPanel QLabel#naglowek {font-weight: 650; font-size: 18px;}"
    "#ThreadStudioPanel QPushButton#utworz {border: 1px solid #E3AE83;"
    "background: #E3AE83; color: #24201D; font-weight: bold; border-radius: 6px; padding: 8px;}"
    "#ThreadStudioPanel QPushButton#utworz:hover {background: #F2C6A0;}"
    "#ThreadStudioPanel QPushButton#utworz:disabled {background: palette(button); color: palette(mid); border-color: palette(mid);}"
    "#ThreadStudioPanel QLabel#wymiary {border-left: 3px solid #D69B6A; padding: 6px; background: #253443; color: #F2F6FB; border-radius: 5px;}"
    "#ThreadStudioPanel QLabel#zrodlo {border: 1px dashed #D69B6A; padding: 6px; border-radius: 5px;}"
    "#ThreadStudioPanel QPushButton#wybor {padding: 6px; border: 1px solid palette(mid); border-radius: 6px;}"
    "#ThreadStudioPanel QPushButton#wybor:checked {background: #314252; color: #FFE0C4; border: 1px solid #D69B6A; font-weight: bold;}"
    "#ThreadStudioPanel QPushButton#wybor:hover {border-color: #D69B6A;}"
    "#ThreadStudioPanel QToolButton#sekcja {background:#293847; color:#F1F4F7; border-radius:5px; padding:6px; text-align:left;}"
    "#ThreadStudioPanel QToolButton#sekcja:checked {color:#FFC28E;}"
    "#ThreadStudioPanel QComboBox, #ThreadStudioPanel QDoubleSpinBox {min-height: 25px;}"
)


def lista(wartosci):
    pole = QtWidgets.QComboBox()
    for nazwa, kod in wartosci:
        pole.addItem(nazwa, kod)
    return pole


def liczba(wartosc, minimum=.01, maksimum=1000):
    pole = QtWidgets.QDoubleSpinBox()
    pole.setDecimals(3)
    pole.setRange(minimum, maksimum)
    pole.setSuffix(" mm")
    pole.setValue(wartosc)
    return pole


def sekcja(tytul):
    guzik = QtWidgets.QToolButton()
    guzik.setObjectName("sekcja")
    guzik.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
    guzik.setCheckable(True)
    guzik.setText("▸  " + tytul)
    guzik.toggled.connect(lambda stan: guzik.setText(("▾  " if stan else "▸  ") + tytul))
    return guzik


def para_wyboru(nazwy, rodzic, po_kliknieciu):
    """Dwa wzajemnie wykluczające się przyciski, jak Zewnętrzny / Wewnętrzny."""
    pasek = QtWidgets.QWidget(rodzic)
    rzad = QtWidgets.QHBoxLayout(pasek)
    rzad.setContentsMargins(0, 0, 0, 0)
    rzad.setSpacing(4)
    przyciski = []
    for nazwa in nazwy:
        przycisk = QtWidgets.QPushButton(nazwa)
        przycisk.setObjectName("wybor")
        przycisk.setCheckable(True)
        przycisk.setAutoExclusive(True)
        przycisk.clicked.connect(po_kliknieciu)
        przyciski.append(przycisk)
        rzad.addWidget(przycisk)
    return pasek, przyciski
