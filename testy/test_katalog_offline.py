"""Regresja katalogu i kontrola zarysów bez FreeCAD. Uruchom: python testy/test_katalog_offline.py.
Pełna kontrola wielokątów wymaga Shapely wyłącznie w środowisku testowym.
"""
from pathlib import Path
import sys
import unittest
import ast

BAZA = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BAZA))
from threadstudio_katalog import menu_generatora, menu_informacyjne, filtruj, ilustracje, opis_informacyjny
from threadstudio_wymiary import RODZINY, wymiary
from threadstudio_profile import zarys_narzedzia, kontur, ubytek_zwojow


class Katalog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, cls.aktywne = menu_generatora()
        _, cls.info = menu_informacyjne()

    def test_dotychczasowe_cele(self):
        self.assertEqual(len(self.aktywne), 521)
        for w in self.aktywne:
            r, n = w['cel']
            self.assertIn(n, RODZINY[r])

    def test_wpisy_informacyjne(self):
        self.assertEqual(len(self.info), 112)
        self.assertTrue(all(w['cel'] is None for w in self.info))
        self.assertEqual(len(filtruj(self.info, 'bagnety')), 23)
        self.assertEqual(len(filtruj(self.info, 'opakowania')), 30)

    def test_unikatowe_id(self):
        identyfikatory = [w['id'] for w in self.aktywne + self.info]
        self.assertEqual(len(identyfikatory), len(set(identyfikatory)))

    def test_wyszukiwarka(self):
        self.assertEqual({w['nazwa'] for w in filtruj(self.info, 'opakowania', 'coca cola')}, {'PCO 1881', 'PCO 1810'})
        self.assertEqual(filtruj(self.info, 'bagnety', 'canon rf')[0]['nazwa'], 'Canon RF')

    def test_ilustracje(self):
        for w in self.aktywne + self.info:
            self.assertTrue(any((BAZA/'grafiki'/s).is_file() for s in ilustracje(w)), w['id'])

    def test_opis(self):
        for w in self.info:
            self.assertIn('bez generatora', opis_informacyjny(w))
        ef = filtruj(self.info, 'bagnety', 'canon ef')[0]
        self.assertIn('44 mm', opis_informacyjny(ef))

    def test_skladnia(self):
        for plik in BAZA.rglob('*.py'):
            ast.parse(plik.read_text(encoding='utf-8'), filename=str(plik))

    def test_zarysy(self):
        try:
            from shapely.geometry import Polygon
        except ImportError:
            self.skipTest('Zainstaluj Shapely do kontroli konturów płaskich.')
        liczba = 0
        for rodzina, rozmiary in RODZINY.items():
            for nazwa in rozmiary:
                w = wymiary(rodzina, nazwa)
                for wew in (False, True):
                    with self.subTest(rodzina=rodzina, nazwa=nazwa, wewnetrzny=wew):
                        rd = w.rdzen_wew_mm if wew else w.rdzen_zew_mm
                        gr = (w.granica_wew_mm or w.srednica_mm) if wew else w.srednica_mm
                        z = zarys_narzedzia(w.podzialka_mm, w.kat_deg, rd, gr, wew, rodzina)
                        poly = Polygon(z.punkty)
                        self.assertTrue(poly.is_valid and poly.area > 0)
                        self.assertGreater(min(r for r, _ in z.punkty), 0)
                        self.assertLess(max(t for _,t in z.punkty)-min(t for _,t in z.punkty), w.podzialka_mm)
                        self.assertTrue(kontur(z.punkty, rd/2, gr/2))
                        self.assertGreater(ubytek_zwojow(z.punkty, rd, gr, w.podzialka_mm, 2*w.podzialka_mm), 0)
                        liczba += 1
        self.assertEqual(liczba, 1032)


if __name__ == '__main__':
    unittest.main(verbosity=2)
