"""Veri temizleme sayfası."""
from tkinter import messagebox

import customtkinter as ctk

from app.core.analyzer import detect_outliers
from app.core.cleaner import Cleaner
from app.theme import BUTTON, CARD, COLORS, PAD, RADIUS
from app.ui.widgets import empty_state, kpi_card, label


class CleanTab(ctk.CTkFrame):
    def __init__(self, master, app, on_change):
        super().__init__(master, corner_radius=RADIUS, fg_color=COLORS["bg_dark"])
        self.app = app
        self.on_change = on_change  # güncel df ana pencereye bildirilir
        self.cleaner = Cleaner()
        self.df = None

        self.placeholder = empty_state(self, lambda: self.app.pages["Veri Önizleme"].load_file())
        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.total = kpi_card(self.content, "Toplam Eksik Değer")
        self.total.pack(anchor="w", ipadx=40, **PAD)
        self.outlier_badge = label(self.content, "Aykırı değer özeti", "small", "text_muted")
        self.outlier_badge.pack(anchor="w", padx=15, pady=(0, 4))

        # Renk kodlu 4 aksiyon butonu
        buttons = ctk.CTkFrame(self.content, fg_color="transparent")
        buttons.pack(fill="x")
        actions = [
            ("🗑 Eksik Satırları Sil", self.cleaner.drop_missing_rows, "danger", "danger_hover"),
            ("Ortalama ile Doldur", self.cleaner.fill_missing_mean, "accent", "accent_hover"),
            ("Medyan ile Doldur", self.cleaner.fill_missing_median, "teal", "teal_hover"),
            ("Mod ile Doldur", self.cleaner.fill_missing_mode, "green", "green_hover"),
        ]
        for index, (text, function, color, hover) in enumerate(actions):
            style = dict(BUTTON, fg_color=COLORS[color], hover_color=COLORS[hover])
            ctk.CTkButton(buttons, text=text, height=40,
                          command=lambda f=function: self.apply(f), **style
                          ).grid(row=0, column=index, sticky="ew", **PAD)
            buttons.grid_columnconfigure(index, weight=1, uniform="actions")

        undo_style = dict(BUTTON, fg_color=COLORS["bg_card"], hover_color=COLORS["border"])
        ctk.CTkButton(buttons, text="↩ Ham Veriye Dön (Geri Al)", command=self.undo,
                      height=38, **undo_style).grid(row=1, column=0, columnspan=5,
                                                    sticky="e", padx=15, pady=(0, 8))
        buttons.grid_columnconfigure(4, weight=1, uniform="actions")

        self.rows = ctk.CTkScrollableFrame(self.content, **CARD)
        self.rows.pack(fill="both", expand=True, **PAD)
        self.rows.grid_columnconfigure(3, weight=1)

    def apply(self, function):
        if int(self.df.isna().sum().sum()) == 0:
            messagebox.showinfo("Bilgi", "Veride eksik değer yok.")
            return
        if function == self.cleaner.drop_missing_rows:
            result = function(self.df)
            if result.empty:
                messagebox.showwarning("Uyarı", "Her satırda eksik değer var; silinirse veri kalmaz.")
                return
        else:
            result = function(self.df, list(self.df.columns))
        self.on_change(result)

    def undo(self):
        """Yüklenen ilk CSV kopyasını geri yükler."""
        original = self.app.data_manager.original_df
        if original is None:
            messagebox.showwarning("Geri alınamadı", "Özgün veri kopyası bulunamadı.")
            return
        self.on_change(original.copy(deep=True))
        messagebox.showinfo("Bilgi", "Ham veri geri yüklendi.")

    def refresh(self, df):
        self.df = df
        for child in self.rows.winfo_children():
            child.destroy()
        if df is None or df.empty:
            self.content.pack_forget()
            self.placeholder.pack(expand=True)
            return
        self.placeholder.pack_forget()
        self.content.pack(fill="both", expand=True)
        summary = self.app.data_manager.get_missing_summary()
        total = int(summary["Eksik Sayısı"].sum())
        self.total.value.configure(
            text=str(total), text_color=COLORS["warning" if total else "success"])
        outliers = detect_outliers(df)
        text = "Aykırı değer yok" if not outliers else "Aykırı değer: " + ", ".join(
            f"{name} {count}" for name, count in outliers.items())
        self.outlier_badge.configure(text=text,
                                     text_color=COLORS["warning"] if outliers else COLORS["success"])

        # Her sütun için satır: ad, sayı, yüzde ve ilerleme çubuğu
        for column, title in enumerate(["Sütun", "Eksik Sayısı", "Eksik %", "Oran"]):
            label(self.rows, title, "heading").grid(row=0, column=column, sticky="w", padx=15, pady=5)
        for index, (name, count, percent) in enumerate(summary.itertuples(index=False), start=1):
            for column, text in enumerate([str(name), int(count), f"%{percent}"]):
                label(self.rows, str(text)).grid(row=index, column=column, sticky="w",
                                                 padx=15, pady=5)
            bar = ctk.CTkProgressBar(self.rows, progress_color=COLORS["warning"])
            if not count:
                bar.configure(progress_color=bar.cget("fg_color"))  # %0'da nokta görünmesin
            bar.set(percent / 100)
            bar.grid(row=index, column=3, sticky="ew", padx=15)
