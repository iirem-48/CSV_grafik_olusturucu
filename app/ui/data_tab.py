"""Veri önizleme sayfası: KPI kartları, arama, tip lejantı ve tablo."""
import os
from tkinter import filedialog, messagebox

import customtkinter as ctk

from app.theme import BUTTON, CARD, COLORS, FONTS, PAD, RADIUS
from app.ui.widgets import Table, empty_state, format_value, kpi_card, label


def normalize(text):
    """Türkçe İ/I harflerini de doğru eşleştiren küçük harf dönüşümü."""
    return text.replace("İ", "i").replace("I", "ı").lower()


class DataTab(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, corner_radius=RADIUS, fg_color=COLORS["bg_dark"])
        self.app = app

        # Yükleme butonu ve 4 KPI kartı
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x")
        load = dict(BUTTON, font=FONTS["icon_button"])
        ctk.CTkButton(top, text="📂 CSV Yükle", command=self.load_file, width=170, height=56,
                      **load).pack(side="left", **PAD)
        cards = ctk.CTkFrame(top, fg_color="transparent")
        cards.pack(side="left", fill="x", expand=True)
        self.kpis = []
        for index, title in enumerate(["Toplam Satır", "Sütun", "Eksik Değer", "Dosya"]):
            card = kpi_card(cards, title)
            card.grid(row=0, column=index, sticky="nsew", padx=5, pady=10)
            cards.grid_columnconfigure(index, weight=1, uniform="kpi")
            self.kpis.append(card)

        self.placeholder = empty_state(self, self.load_file)
        self.content = ctk.CTkFrame(self, fg_color="transparent")

        search_bar = ctk.CTkFrame(self.content, fg_color="transparent")
        search_bar.pack(fill="x")
        self.search = ctk.CTkEntry(search_bar, placeholder_text="🔍 Sütunlarda ara...", width=320,
                                   corner_radius=RADIUS, font=FONTS["body"])
        self.search.pack(side="left", **PAD)
        self.search.bind("<KeyRelease>", lambda _event: self.update_table())
        self.only_numeric = ctk.CTkSwitch(search_bar, text="Sadece sayısal sütunlar",
                                          font=FONTS["body"], progress_color=COLORS["accent"],
                                          command=self.update_table)
        self.only_numeric.pack(side="left", **PAD)
        self.info = label(search_bar, "", "small", "text_muted")
        self.info.pack(side="right", **PAD)

        self.legend = ctk.CTkFrame(self.content, **CARD)
        self.legend.pack(fill="x", padx=15)
        self.table = Table(self.content)
        self.table.pack(fill="both", expand=True, **PAD)

    def load_file(self):
        path = filedialog.askopenfilename(
            title="CSV dosyası seçin",
            filetypes=[("CSV dosyaları", "*.csv *.tsv *.txt"), ("Tüm dosyalar", "*.*")])
        if not path:
            return
        try:
            self.app.data_manager.load_csv(path)
        except Exception as error:  # bozuk dosyada uygulama kapanmasın
            messagebox.showerror("CSV yüklenemedi", f"Dosya okunamadı.\n\nAyrıntı: {error}")
            return
        if self.search.get():  # boşken silmek ipucu yazısını kaybettirir
            self.search.delete(0, "end")
        self.app.update_data(self.app.data_manager.df)

    def refresh(self, df):
        for child in self.legend.winfo_children():
            child.destroy()
        if df is None or df.empty:
            self.content.pack_forget()
            for card in self.kpis:
                card.value.configure(text="—")
            self.placeholder.pack(expand=True)
            return
        self.placeholder.pack_forget()
        self.content.pack(fill="both", expand=True)

        name = os.path.basename(self.app.data_manager.filepath)
        if len(name) > 16:
            name = name[:15] + "…"
        values = [len(df), len(df.columns), int(df.isna().sum().sum()), name]
        for card, value in zip(self.kpis, values):
            card.value.configure(text=str(value))

        # Sütun tipi lejantı
        for index, (col, kind) in enumerate(self.app.data_manager.detect_column_types().items()):
            ctk.CTkLabel(self.legend, text=f"{col}  •  {kind}", font=FONTS["badge"],
                         text_color=COLORS[kind], fg_color=COLORS["bg_card"],
                         corner_radius=6, padx=8, pady=2
                         ).grid(row=index // 6, column=index % 6, sticky="w", padx=6, pady=5)
        self.update_table()

    def update_table(self):
        """Arama ve sayısal sütun filtresine göre ilk 50 satırı gösterir."""
        df = self.app.df
        if df is None:
            return
        types = self.app.data_manager.detect_column_types()
        columns = [c for c in df.columns
                   if not self.only_numeric.get() or types[c] == "numeric"]
        data = df[columns]
        query = normalize(self.search.get().strip())
        if query and columns:
            mask = data.apply(lambda s: s.map(
                lambda v: query in normalize(format_value(v)))).any(axis=1)
            data = data[mask]
        preview = data.head(50)
        rows = [[format_value(v) for v in row] for row in preview.itertuples(index=False)]
        anchors = ["e" if types[c] == "numeric" else "w" for c in columns]
        self.table.show(columns, rows, anchors)
        self.info.configure(text=f"{len(data)} eşleşen satırdan {len(preview)} tanesi gösteriliyor")
