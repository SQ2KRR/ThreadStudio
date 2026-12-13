import FreeCADGui as Gui
import os

POLECENIA = ("ThreadStudio_GwintWewnetrzny", "ThreadStudio_GwintZewnetrzny",
             "ThreadStudio_Tuleja", "ThreadStudio_Edytuj")


class ThreadStudioWorkbench(Gui.Workbench):
    MenuText = "Thread Studio"
    ToolTip = "Parametryczne gwinty — STUDIO Precision 01"
    Icon = os.path.join(os.path.dirname(__file__), "thread.svg")

    def Initialize(self):
        import threadstudio_panel as panel
        nowe = (panel.PolecenieWewnetrzny(), panel.PolecenieZewnetrzny(),
                panel.PolecenieTulei(), panel.PolecenieEdycji())
        for nazwa, polecenie in zip(POLECENIA, nowe):
            Gui.addCommand(nazwa, polecenie)
        # Stare nazwy z 0.2–0.3.2, gdyby były w paskach użytkownika.
        Gui.addCommand("ThreadStudio_NowyGwint", panel.PolecenieZewnetrzny())
        Gui.addCommand("ThreadStudio_GwintujPowierzchnie", panel.PolecenieZaznaczenia())
        Gui.addCommand("ThreadStudio_OtworGwintowany", panel.PolecenieWewnetrzny())
        self.appendToolbar("Thread Studio", list(POLECENIA[:2]))
        self.appendMenu("Thread Studio", list(POLECENIA))

    def Activated(self):
        # Gwint wewnętrzny metodą punktów jest domyślnym startem.
        from threadstudio_panel import gwint_wewnetrzny
        gwint_wewnetrzny()

    def Deactivated(self):
        from threadstudio_panel import ukryj_panel
        ukryj_panel()

    def GetClassName(self):
        return "Gui::PythonWorkbench"
