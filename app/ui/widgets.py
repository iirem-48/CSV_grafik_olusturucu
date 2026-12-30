"""Sekmelerin ortak kullandığı tablo ve yazı yardımcıları."""
from tkinter import ttk
from numbers import Integral

import customtkinter as ctk
import pandas as pd

from app.theme import CARD, COLORS, FONTS


def style_treeview(widget):
    """ttk.Treeview için koyu stil tanımlar."""
    scale = ctk.ScalingTracker.get_widget_scaling(widget)
    style = ttk.Style(widget)
    style.theme_use("clam")
    # Varsayılan açık renkli çerçeve kaldırılır
    style.layout("Dark.Treeview", [("Dark.Treeview.treearea", {"sticky": "nswe"})])
    style.configure("Dark.Treeview", background=COLORS["bg_card"], fieldbackground=COLORS["bg_card"],
                    foreground=COLORS["text_primary"], font=FONTS["body"],
                    rowheight=int(28 * scale), borderwidth=0)
    style.configure("Dark.Treeview.Heading", background=COLORS["bg_dark"],
                    foreground=COLORS["text_primary"], font=FONTS["heading"], relief="flat")
    style.map("Dark.Treeview", background=[("selected", COLORS["accent"])])
    style.map("Dark.Treeview.Heading", background=[("active", COLORS["accent_hover"])])


def label(master, text, font="body", color="text_primary", **kwargs):
    return ctk.CTkLabel(master, text=text, font=FONTS[font], text_color=COLORS[color], **kwargs)


def format_value(value):
    """Tablo hücresinde gösterilecek metin."""
    if pd.isna(value):
        return "—"
    if isinstance(value, Integral) and not isinstance(value, bool):
        return f"{value:,}"
    if isinstance(value, float):
        return f"{value:,.0f}" if value.is_integer() else f"{value:,.2f}"
    if isinstance(value, pd.Timestamp):
        return value.strftime("%d.%m.%Y" if value == value.normalize() else "%d.%m.%Y %H:%M")
    return str(value)


def kpi_card(master, title, value="—", color="numeric"):
    """Başlık + büyük değerden oluşan kart. Değer etiketi card.value ile güncellenir."""
    card = ctk.CTkFrame(master, **CARD)
    label(card, title, "small", "text_muted").pack(anchor="w", padx=15, pady=(8, 0))
    card.value = label(card, value, "kpi", color)
    card.value.pack(anchor="w", padx=15, pady=(0, 8))
    return card


def empty_state(master, on_load):
    """Dosya yüklenmediğinde ortak, yönlendirici boş durum kartı oluşturur."""
    card = ctk.CTkFrame(master, **CARD)
    label(card, "▤", "title", "accent").pack(pady=(28, 4))
    label(card, "Başlamak için bir CSV dosyası yükleyin", "heading").pack(pady=4)
    label(card, "Veri yüklendiğinde bu bölümün içeriği burada gösterilir.",
          "small", "text_muted").pack(pady=(0, 12))
    ctk.CTkButton(card, text="📂  CSV Yükle", command=on_load, height=42,
                  corner_radius=10, font=FONTS["icon_button"],
                  fg_color=COLORS["accent"], hover_color=COLORS["accent_hover"]
                  ).pack(pady=(0, 28))
    return card


class Table(ctk.CTkFrame):
    """Zebra satırlı koyu tablo. Kaydırma çubukları yalnızca taşma olunca görünür."""

    MIN_WIDTH = 110

    def __init__(self, master, height=10):
        super().__init__(master, **CARD)
        style_treeview(self)
        self.tree = ttk.Treeview(self, style="Dark.Treeview", show="headings", height=height)
        vertical = ctk.CTkScrollbar(self, orientation="vertical", command=self.tree.yview)
        horizontal = ctk.CTkScrollbar(self, orientation="horizontal", command=self.tree.xview)
        self.tree.grid(row=0, column=0, sticky="nsew", padx=(8, 8), pady=(8, 8))
        vertical.grid(row=0, column=1, sticky="ns", padx=(0, 6), pady=8)
        horizontal.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 6))
        self.tree.configure(yscrollcommand=self._auto_hide(vertical),
                            xscrollcommand=self._auto_hide(horizontal))
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self.tree.tag_configure("odd", background=COLORS["row_odd"])
        self.tree.tag_configure("even", background=COLORS["row_even"])
        self.tree.bind("<Configure>", self._fit_columns)

    @staticmethod
    def _auto_hide(bar):
        def update(first, last):
            if float(first) <= 0 and float(last) >= 1:
                bar.grid_remove()
            else:
                bar.grid()
            bar.set(first, last)
        return update

    def _fit_columns(self, event=None):
        """Sütunları tablo genişliğine eşit olarak yayar."""
        ids = self.tree.cget("columns")
        width = event.width if event else self.tree.winfo_width()
        if ids and width > 1:
            each = max(self.MIN_WIDTH, (width - 4) // len(ids))
            for col_id in ids:
                self.tree.column(col_id, width=each)

    def show(self, columns, rows, anchors=None):
        """anchors: her sütun için "w" (sola) veya "e" (sağa) hizalama."""
        self.tree.delete(*self.tree.get_children())
        # Sütun adları yerine sıra numarası: özel karakterler Tk'yi bozmasın
        ids = [f"c{i}" for i in range(len(columns))]
        self.tree.configure(columns=ids)
        anchors = anchors or ["w"] * len(ids)
        for col_id, name, anchor in zip(ids, columns, anchors):
            self.tree.heading(col_id, text=str(name), anchor="center")
            self.tree.column(col_id, minwidth=self.MIN_WIDTH, stretch=True, anchor=anchor)
        for index, row in enumerate(rows):
            self.tree.insert("", "end", values=list(row), tags=("even" if index % 2 else "odd",))
        self._fit_columns()
