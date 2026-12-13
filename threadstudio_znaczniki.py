"""Znaczniki otworów w widoku 3D i wskazywanie punktów myszą.

Rysujemy w SoAnnotation, więc punkty są widoczne także przez bryłę.
Znaczniki mają stały rozmiar na ekranie, niezależny od skali modelu.
"""
import FreeCAD as App
from pivy import coin

CZERWONY = (0.92, 0.10, 0.10)
POMARANCZ = (1.00, 0.55, 0.10)
ISTNIEJACE = (0.55, 0.08, 0.08)
PROMIEN_TRAFIENIA_PX = 10


class Znaczniki:
    """Trzy warstwy: punkty bieżącego otworu, kursor, środki innych otworów."""

    def __init__(self, widok):
        self.widok = widok
        self.korzen = coin.SoAnnotation()
        self.inne = self._warstwa(ISTNIEJACE, coin.SoMarkerSet.CIRCLE_LINE_9_9)
        self.punkty = self._warstwa(CZERWONY, coin.SoMarkerSet.CIRCLE_FILLED_9_9)
        self.kursor = self._warstwa(POMARANCZ, coin.SoMarkerSet.CIRCLE_LINE_9_9)
        widok.getSceneGraph().addChild(self.korzen)

    def _warstwa(self, kolor, rodzaj):
        grupa = coin.SoSeparator()
        barwa = coin.SoBaseColor()
        barwa.rgb = kolor
        wspolrzedne = coin.SoCoordinate3()
        znaczniki = coin.SoMarkerSet()
        znaczniki.markerIndex = rodzaj
        for wezel in (barwa, wspolrzedne, znaczniki):
            grupa.addChild(wezel)
        self.korzen.addChild(grupa)
        return wspolrzedne

    @staticmethod
    def _ustaw(wspolrzedne, punkty):
        punkty = [tuple(p) for p in punkty]
        wspolrzedne.point.setNum(len(punkty))
        if punkty:
            wspolrzedne.point.setValues(0, len(punkty), punkty)

    def pokaz_punkty(self, punkty_globalne):
        self._ustaw(self.punkty, punkty_globalne)

    def pokaz_inne(self, punkty_globalne):
        self._ustaw(self.inne, punkty_globalne)

    def pokaz_kursor(self, punkt_globalny):
        self._ustaw(self.kursor, [punkt_globalny] if punkt_globalny is not None else [])

    def usun(self):
        try:
            self.widok.getSceneGraph().removeChild(self.korzen)
        except Exception:
            pass    # widok zamknięty razem z dokumentem


class Wskaznik:
    """Mysz w widoku 3D. Lewy przycisk przechwytujemy tylko, gdy panel tego chce
    (chwycony punkt, tryb dodawania); obrót i przesuwanie widoku działają zawsze."""

    def __init__(self, widok, przy_ruchu, przy_wcisnieciu, przy_puszczeniu):
        self.widok = widok
        self.przy_ruchu = przy_ruchu
        self.przy_wcisnieciu, self.przy_puszczeniu = przy_wcisnieciu, przy_puszczeniu
        self.przechwycony = False
        self.typ_ruchu = coin.SoLocation2Event.getClassTypeId()
        self.typ_klik = coin.SoMouseButtonEvent.getClassTypeId()
        self.cb_ruch = widok.addEventCallbackPivy(self.typ_ruchu, self._ruch)
        self.cb_klik = widok.addEventCallbackPivy(self.typ_klik, self._klik)

    def _pod_kursorem(self, zdarzenie):
        x, y = zdarzenie.getPosition().getValue()
        pozycja = (int(x), int(y))
        return pozycja, self.widok.getObjectInfo(pozycja)

    def _ruch(self, wezel):
        zdarzenie = wezel.getEvent()
        pozycja, info = self._pod_kursorem(zdarzenie)
        self.przy_ruchu(info, pozycja, zdarzenie.wasShiftDown())
        if self.przechwycony:
            wezel.setHandled()      # bez podświetlania i obrotu podczas przeciągania

    def _klik(self, wezel):
        zdarzenie = wezel.getEvent()
        if zdarzenie.getButton() != coin.SoMouseButtonEvent.BUTTON1:
            return
        pozycja, info = self._pod_kursorem(zdarzenie)
        if zdarzenie.getState() == coin.SoButtonEvent.DOWN:
            self.przechwycony = bool(self.przy_wcisnieciu(info, pozycja))
            if self.przechwycony:
                wezel.setHandled()
            return
        if self.przechwycony:
            # Puszczenie też przechwytujemy, żeby FreeCAD nie zmienił zaznaczenia.
            self.przechwycony = False
            wezel.setHandled()
            self.przy_puszczeniu(info, pozycja)

    def usun(self):
        try:
            self.widok.removeEventCallbackPivy(self.typ_ruchu, self.cb_ruch)
            self.widok.removeEventCallbackPivy(self.typ_klik, self.cb_klik)
        except Exception:
            pass    # widok zamknięty razem z dokumentem


def promien_myszy(widok, pozycja):
    """Początek i kierunek promienia spod kursora, w układzie globalnym."""
    na_ogniskowej = widok.getPoint(pozycja[0], pozycja[1])
    if widok.getCameraType() == "Perspective":
        oko = App.Vector(*widok.getCameraNode().position.getValue())
        return oko, na_ogniskowej - oko
    return na_ogniskowej, App.Vector(widok.getViewDirection())


def blisko(widok, punkt_globalny, pozycja_px):
    """Czy kliknięcie trafiło w istniejący znacznik (do usuwania punktu)."""
    x, y = widok.getPointOnScreen(punkt_globalny)
    return abs(x - pozycja_px[0]) <= PROMIEN_TRAFIENIA_PX and abs(y - pozycja_px[1]) <= PROMIEN_TRAFIENIA_PX
