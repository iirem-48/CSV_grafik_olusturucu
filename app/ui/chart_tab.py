"""Grafik oluşturma sekmesi."""
from tkinter import filedialog, messagebox

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from app.core.analyzer import Analyzer, numeric_columns
from app.core.chart_builder import ChartBuilder
from app.theme import BUTTON, CARD, COLORS, FONTS, PAD, RADIUS
from app.ui.widgets import empty_state, label

# "Dağılım", korelasyon önerisinin çizilebilmesi için eklendi
CHART_TYPES = {"Sütun": "bar", "Çizgi": "line", "Pasta": "pie", "Dağılım": "scatter"}
SELECT = "Seçiniz"


class ChartTab(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, corner_radius=RADIUS, fg_color=COLORS["bg_dark"])
        self.app = app
        self.df = None
        self.figure = None
        self.canvas = None
        self.builder = ChartBuilder()
        self.analyzer = Analyzer()

        self.placeholder = empty_state(self, lambda: self.app.pages["Veri Önizleme"].load_file())
        self.content = ctk.CTkFrame(self, fg_color="transparent", corner_radius=RADIUS)

        # Üstte akıllı öneri kartı
        card = ctk.CTkFrame(self.content, **CARD)
        card.pack(fill="x", **PAD)
        label(card, "💡 Akıllı Öneri", "heading").pack(anchor="w", padx=15, pady=(10, 0))
        self.suggestion_box = ctk.CTkFrame(card, fg_color="transparent")
        self.suggestion_box.pack(fill="x", padx=15, pady=(5, 10))

        body = ctk.CTkFrame(self.content, fg_color="transparent")
        body.pack(fill="both", expand=True)

        # Solda 280 px kontrol paneli
        panel = ctk.CTkFrame(body, width=280, **CARD)
        panel.pack(side="left", fill="y", padx=(15, 0), pady=10)
        panel.pack_propagate(False)
        label(panel, "Grafik Türü").pack(anchor="w", padx=15, pady=(10, 0))
        self.type_box = ctk.CTkSegmentedButton(
            panel, values=list(CHART_TYPES), command=self._update_columns, corner_radius=RADIUS,
            font=FONTS["small"], selected_color=COLORS["accent"],
            selected_hover_color=COLORS["accent_hover"])
        self.type_box.set("Sütun")
        self.type_box.pack(fill="x", padx=15, pady=(0, 10))
        self.x_box = self._combo(panel, "X Ekseni")
        self.y_label, self.y_box = self._combo(panel, "Y Ekseni", with_label=True)
        label(panel, "Grafik Başlığı").pack(anchor="w", padx=15)
        self.title_entry = ctk.CTkEntry(panel, placeholder_text="İsteğe bağlı",
                                        corner_radius=RADIUS, font=FONTS["body"])
        self.title_entry.pack(fill="x", padx=15, pady=(0, 10))
        ctk.CTkButton(panel, text="📈 Grafik Oluştur", command=self.draw, height=38,
                      **BUTTON).pack(fill="x", **PAD)
        self.save_button = ctk.CTkButton(panel, text="💾 PNG Kaydet", command=self.save, height=38,
                                         state="disabled", **BUTTON)
        self.save_button.pack(fill="x", padx=15)

        # Sağda büyük önizleme kartı
        preview = ctk.CTkFrame(body, **CARD)
        preview.pack(side="left", fill="both", expand=True, **PAD)
        self.chart_frame = ctk.CTkFrame(preview, fg_color="transparent")
        self.chart_frame.pack(fill="both", expand=True, padx=8, pady=8)

    def _combo(self, master, text, with_label=False):
        caption = label(master, text)
        caption.pack(anchor="w", padx=15)
        box = ctk.CTkComboBox(master, values=[SELECT], state="readonly", corner_radius=RADIUS,
                              font=FONTS["body"], dropdown_font=FONTS["body"])
        box.set(SELECT)
        box.pack(fill="x", padx=15, pady=(0, 10))
        return (caption, box) if with_label else box

    def refresh(self, df):
        self.df = df
        self._clear_chart()
        for child in self.suggestion_box.winfo_children():
            child.destroy()
        if df is None or df.empty:
            self.content.pack_forget()
            self.placeholder.pack(expand=True)
            return
        self.placeholder.pack_forget()
        self.content.pack(fill="both", expand=True)
        self._update_columns()

        suggestions = self.analyzer.suggest_charts(df)
        if not suggestions:
            label(self.suggestion_box, "Bu veri için öneri bulunamadı.", color="text_muted").pack(anchor="w")
        names = {code: name for name, code in CHART_TYPES.items()}
        for item in suggestions:
            text = f"{names[item['chart']]} grafiği: {item['reason']}"
            ctk.CTkButton(self.suggestion_box, text=text, anchor="w",
                          command=lambda s=item: self.use_suggestion(s), **BUTTON).pack(fill="x", pady=3)

    def _update_columns(self, _choice=None):
        """Seçilen grafik türüne göre sütun listelerini günceller."""
        chart = CHART_TYPES[self.type_box.get()]
        numeric = [str(c) for c in numeric_columns(self.df)]
        x_values = numeric if chart == "scatter" else [str(c) for c in self.df.columns]
        for box, values in ((self.x_box, x_values), (self.y_box, numeric)):
            box.configure(values=values or [SELECT])
            if box.get() not in values:
                box.set(SELECT)
        self.y_label.configure(text="Değer" if chart == "pie" else "Y Ekseni")

    def use_suggestion(self, suggestion):
        names = {code: name for name, code in CHART_TYPES.items()}
        self.type_box.set(names[suggestion["chart"]])
        self._update_columns()
        self.x_box.set(suggestion["x"])
        self.y_box.set(suggestion["y"])
        self.draw()

    def draw(self):
        chart = CHART_TYPES[self.type_box.get()]
        x, y = self.x_box.get(), self.y_box.get()
        if x not in self.df.columns or y not in self.df.columns:
            messagebox.showwarning("Uyarı", "Lütfen X ve Y ekseni için sütun seçin.")
            return
        if chart == "pie" and (self.df[y] < 0).any():
            messagebox.showwarning("Uyarı", "Negatif değerli satırlar pasta grafiğine dahil edilmeyecek.")
        try:
            figure = self.builder.build(self.df, chart, x, y, self.title_entry.get().strip())
        except Exception as error:
            messagebox.showerror("Grafik çizilemedi", str(error))
            return
        self._clear_chart()
        self.figure = figure
        self.canvas = FigureCanvasTkAgg(figure, master=self.chart_frame)
        widget = self.canvas.get_tk_widget()
        widget.configure(bg=COLORS["bg_panel"], highlightthickness=0, height=200)
        widget.pack(fill="both", expand=True)
        self.canvas.draw()
        self.save_button.configure(state="normal")

    def _clear_chart(self):
        if self.canvas is not None:
            self.canvas.get_tk_widget().destroy()
        self.canvas = None
        self.figure = None
        if hasattr(self, "save_button"):
            self.save_button.configure(state="disabled")

    def save(self):
        if self.figure is None:
            messagebox.showwarning("Uyarı", "Önce bir grafik oluşturun.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG", "*.png")])
        if not path:
            return
        try:
            self.builder.save(self.figure, path)
        except (OSError, ValueError) as error:
            messagebox.showerror("Kaydedilemedi", str(error))
            return
        messagebox.showinfo("Kaydedildi", f"Grafik kaydedildi:\n{path}")
