"""Spójność historii Part Design. Geometria cech pozostaje lokalna."""
import FreeCAD as App


def sprawdz_body(obj, koniec=None):
    body = obj.getParentGeoFeatureGroup()
    if body is None or body.TypeId != "PartDesign::Body" or obj not in body.Group:
        raise ValueError("Body · cecha gwintu nie należy do bryły Part Design.")
    if body.Tip not in body.Group or (koniec is not None and body.Tip != koniec):
        raise ValueError("Body · nieprawidłowa ostatnia cecha. Sprawdź Tip w drzewie.")
    return body


def aktywuj(Gui, obj):
    body = sprawdz_body(obj)
    if obj.Document != App.ActiveDocument:
        raise ValueError("Wróć do dokumentu z gwintem.")
    widok = Gui.getDocument(obj.Document.Name).activeView()
    widok.setActiveObject("pdbody", body)
    if widok.getActiveObject("pdbody") != body:
        raise RuntimeError(f"Kliknij dwukrotnie {body.Label} w drzewie Part Design.")
    return body


def zakoncz(Gui, obj, nowy):
    ostrzezenia = []
    try:
        aktywuj(Gui, obj)
    except Exception as blad:
        ostrzezenia.append(f"Aktywacja Body · {blad}")
    if nowy and obj.Document == App.ActiveDocument:
        try:
            Gui.Selection.clearSelection()
        except Exception as blad:
            ostrzezenia.append(f"Zaznaczenie · {blad}")
        try:
            widok = Gui.getDocument(obj.Document.Name).activeView()
            widok.viewAxonometric()
            widok.fitAll()
            Gui.updateGui()
        except Exception as blad:
            ostrzezenia.append(f"Widok · {blad}. Użyj Dopasuj widok.")
    return ostrzezenia
