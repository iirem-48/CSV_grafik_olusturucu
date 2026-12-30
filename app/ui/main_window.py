"""Ana pencere: sol menü ve sayfa yönetimi."""
import os

import customtkinter as ctk

from app.core.data_manager import DataManager
from app.theme import COLORS, FONTS, RADIUS
from app.ui.analysis_tab import AnalysisTab
from app.ui.chart_tab import ChartTab
from app.ui.clean_tab import CleanTab
from app.ui.data_tab import DataTab
from app.ui.widgets import label


class MainWindow(ctk.CTk):
    def __init__(self):
        super().__init__(fg_color=COLORS["bg_dark"])
        self.title("CSV Studio - CSV Grafik & Analiz")
        self.geometry("1280x800")
        self.minsize(1050, 700)
        self.data_manager = DataManager()
        self.df = None

        sidebar = ctk.CTkFrame(self, width=220, corner_radius=0, fg_color=COLORS["sidebar"])
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        label(sidebar, "📊 CSV Studio", "title").pack(anchor="w", padx=15, pady=(20, 25))

        # En altta aktif dosya bilgisi
        self.status = label(sidebar, "", "small", "text_muted", justify="left",
                            anchor="w", wraplength=190)
        self.status.pack(side="bottom", fill="x", padx=15, pady=15)

        workspace = ctk.CTkFrame(self, fg_color=COLORS["bg_dark"])
        workspace.pack(side="left", fill="both", expand=True)
        workspace.grid_rowconfigure(1, weight=1)
        workspace.grid_columnconfigure(0, weight=1)
        self.page_title = label(workspace, "Veri Önizleme", "title")
        self.page_title.grid(row=0, column=0, sticky="w", padx=20, pady=(16, 0))
        self.top_status = label(workspace, "Dosya yüklenmedi", "small", "text_muted")
        self.top_status.grid(row=0, column=1, sticky="e", padx=20, pady=(16, 0))
        container = ctk.CTkFrame(workspace, fg_color="transparent")
        container.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=15, pady=(4, 15))
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        pages = [
            ("Veri Önizleme", "📄", lambda m: DataTab(m, self)),
            ("Temizleme", "🧹", lambda m: CleanTab(m, self, on_change=self.update_data)),
            ("Grafikler", "📈", lambda m: ChartTab(m, self)),
            ("Analiz", "🔬", lambda m: AnalysisTab(m, self)),
        ]
        self.pages, self.nav = {}, {}
        for name, icon, factory in pages:
            button = ctk.CTkButton(sidebar, text=f"{icon}  {name}", anchor="w", height=42,
                                   corner_radius=RADIUS, font=FONTS["icon_button"],
                                   border_spacing=12,
                                   hover_color=COLORS["accent_hover"],
                                   command=lambda n=name: self.show_page(n))
            button.pack(fill="x", padx=12, pady=4)
            self.nav[name] = button
            page = factory(container)
            page.grid(row=0, column=0, sticky="nsew")
            self.pages[name] = page

        self.tabs = list(self.pages.values())
        self.update_data(None)
        self.show_page("Veri Önizleme")
        self.bind_all("<Control-o>", self._open_csv)
        self.bind_all("<Control-O>", self._open_csv)

    def _open_csv(self, _event=None):
        """Ctrl+O ile CSV yükleme penceresini açar."""
        self.pages["Veri Önizleme"].load_file()
        return "break"

    def show_page(self, name):
        """Seçilen sayfayı öne getirir ve menüde vurgular."""
        self.pages[name].tkraise()
        self.page_title.configure(text=name)
        for key, button in self.nav.items():
            button.configure(fg_color=COLORS["accent"] if key == name else "transparent")

    def update_data(self, df):
        """Güncel veriyi tüm sayfalara yayar."""
        self.df = df
        self.data_manager.df = df
        for tab in self.tabs:
            tab.refresh(df)
        if df is None:
            self.status.configure(text="Henüz dosya yüklenmedi")
            self.top_status.configure(text="Dosya yüklenmedi")
        else:
            name = os.path.basename(self.data_manager.filepath)
            self.status.configure(text=f"{name}\n{len(df)} satır • {len(df.columns)} sütun")
            self.top_status.configure(text=f"{len(df)} satır  •  {len(df.columns)} sütun")
