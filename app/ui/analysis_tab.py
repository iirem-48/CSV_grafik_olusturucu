"""Analiz sayfası: özet, korelasyon ve otomatik bulgular."""
from tkinter import filedialog, messagebox

import customtkinter as ctk
import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from app.core.analyzer import Analyzer, detect_outliers, generate_insights, numeric_columns
from app.core.chart_builder import ChartBuilder
from app.theme import BUTTON, CARD, COLORS, FONTS, PAD, RADIUS
from app.ui.widgets import Table, empty_state, format_value, kpi_card, label

STAT_NAMES = {
    "count": "Adet", "unique": "Farklı", "top": "En sık", "freq": "Sıklık",
    "mean": "Ortalama", "std": "Std. sapma", "min": "En küçük",
    "25%": "%25", "50%": "Medyan", "75%": "%75", "max": "En büyük",
}


def turkish_number(value) -> str:
    """Sayıyı Türkçe ondalık ve binlik ayırıcıyla, iki basamakta gösterir."""
    if pd.isna(value):
        return "—"
    return f"{float(value):,.2f}".replace(",", "#").replace(".", ",").replace("#", ".")


class AnalysisTab(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, corner_radius=RADIUS, fg_color=COLORS["bg_dark"])
        self.app = app
        self.analyzer = Analyzer()
        self.builder = ChartBuilder()
        self.df = None
        self.figure = None
        self.canvas = None
        self.placeholder = empty_state(self, lambda: self.app.pages["Veri Önizleme"].load_file())
        # Yalnızca analiz alanı kayar; ana pencereye dış scrollbar eklenmez.
        self.content = ctk.CTkScrollableFrame(self, corner_radius=RADIUS, fg_color="transparent")

    def _cell(self, value, column, stat):
        """Özet tablosu hücresini sütun türüne göre biçimlendirir."""
        series = self.df[column]
        if pd.api.types.is_datetime64_any_dtype(series):
            if stat in ("mean", "50%", "25%", "75%"):
                dates = series.dropna()
                if dates.empty:
                    return "—"
                return f"{dates.min():%d.%m.%Y} – {dates.max():%d.%m.%Y}"
            if isinstance(value, pd.Timestamp):
                return value.strftime("%d.%m.%Y")
            return "—"
        if pd.api.types.is_numeric_dtype(series):
            return turkish_number(value)
        return format_value(value)

    def _remove_chart(self):
        if self.canvas is not None:
            self.canvas.get_tk_widget().destroy()
        self.canvas = None
        self.figure = None

    def refresh(self, df):
        self.df = df
        self._remove_chart()
        for child in self.content.winfo_children():
            child.destroy()
        if df is None or df.empty:
            self.content.pack_forget()
            self.placeholder.pack(expand=True)
            return
        self.placeholder.pack_forget()
        self.content.pack(fill="both", expand=True)
        numeric = numeric_columns(df)
        corr = self.analyzer.correlation_matrix(df)

        top_actions = ctk.CTkFrame(self.content, fg_color="transparent")
        top_actions.pack(fill="x", padx=15, pady=(8, 0))
        ctk.CTkButton(top_actions, text="📤 Raporu Kaydet", command=self.save_report,
                      height=36, **BUTTON).pack(side="right")

        # Dört eşit KPI kartı her veri setinde aynı genişliği korur.
        cards = ctk.CTkFrame(self.content, fg_color="transparent")
        cards.pack(fill="x", padx=10, pady=(8, 2))
        strongest = "—"
        if corr is not None:
            pairs = [(abs(corr.iloc[i, j]), corr.iloc[i, j], corr.index[i], corr.columns[j])
                     for i in range(len(corr)) for j in range(i + 1, len(corr))
                     if pd.notna(corr.iloc[i, j])]
            if pairs:
                _, value, first, second = max(pairs, key=lambda item: item[0])
                strongest = f"{first} ↔ {second}: {value:+.2f}"
        missing = int(df.isna().sum().sum())
        kpi_specs = [
            ("Satır Sayısı", f"{len(df):,}".replace(",", "."), "numeric"),
            ("Sayısal Sütun", str(len(numeric)), "numeric"),
            ("Eksik Hücre", f"{missing:,}".replace(",", "."), "warning" if missing else "success"),
            ("En Güçlü Korelasyon", strongest, "accent"),
        ]
        for index, (title, value, color) in enumerate(kpi_specs):
            card = kpi_card(cards, title, value, color)
            card.grid(row=0, column=index, sticky="nsew", padx=5, pady=5)
            cards.grid_columnconfigure(index, weight=1, uniform="analysis-kpi")

        # Seçilebilir sayısal sütunun temel istatistikleri.
        strip = ctk.CTkFrame(self.content, **CARD)
        strip.pack(fill="x", **PAD)
        label(strip, "İncelenecek Sütun", "small", "text_muted").pack(side="left", padx=(12, 6), pady=10)
        self.column_box = ctk.CTkComboBox(strip, values=[str(c) for c in numeric] or ["Yok"],
                                          state="readonly", width=180, font=FONTS["body"],
                                          command=lambda _value: self._update_stats())
        self.column_box.pack(side="left", padx=5, pady=8)
        if numeric:
            previous = getattr(self, "selected_column", None)
            self.column_box.set(previous if previous in numeric else str(numeric[0]))
        else:
            self.column_box.set("Yok")
        self.stats_text = label(strip, "", "small", "text_primary", anchor="w", justify="left")
        self.stats_text.pack(side="left", fill="x", expand=True, padx=12, pady=10)
        self._update_stats()

        insights_card = ctk.CTkFrame(self.content, **CARD)
        insights_card.pack(fill="x", **PAD)
        label(insights_card, "💡 Otomatik Bulgular", "heading").pack(anchor="w", padx=15, pady=(10, 4))
        self.insight_lines = generate_insights(df)
        for finding in self.insight_lines:
            label(insights_card, f"•  {finding}", "body", "text_muted", anchor="w",
                  justify="left", wraplength=1050).pack(fill="x", padx=18, pady=2)
        outliers = detect_outliers(df)
        badge = "Aykırı değer yok" if not outliers else "Aykırı değer: " + ", ".join(
            f"{name} {count}" for name, count in outliers.items())
        label(insights_card, badge, "small", "warning" if outliers else "success").pack(
            anchor="w", padx=18, pady=(6, 10))

        grid = ctk.CTkFrame(self.content, fg_color="transparent")
        grid.pack(fill="both", expand=True, padx=10, pady=(0, 12))
        grid.grid_columnconfigure(0, weight=1, uniform="analysis-panels")
        grid.grid_columnconfigure(1, weight=1, uniform="analysis-panels")
        grid.grid_rowconfigure(1, weight=1)
        label(grid, "Özet İstatistikler", "heading").grid(row=0, column=0, sticky="w", padx=8, pady=5)
        label(grid, "Korelasyon Matrisi (Pearson)", "heading").grid(row=0, column=1, sticky="w", padx=8, pady=5)
        summary = self.analyzer.describe(df)
        rows = [[STAT_NAMES.get(stat, stat)] + [self._cell(summary.loc[stat, col], col, stat)
                                                  for col in summary.columns]
                for stat in summary.index]
        table = Table(grid, height=min(12, max(6, len(rows))))
        table.grid(row=1, column=0, sticky="nsew", padx=8, pady=5)
        anchors = ["w"] + ["e" if col in numeric else "w" for col in summary.columns]
        table.show(["İstatistik"] + list(summary.columns), rows, anchors)
        heat_card = ctk.CTkFrame(grid, **CARD)
        heat_card.grid(row=1, column=1, sticky="nsew", padx=8, pady=5)
        if corr is None:
            label(heat_card, "Korelasyon matrisi için en az iki sayısal sütun gerekir.",
                  color="text_muted", wraplength=420).pack(expand=True, padx=20, pady=20)
        else:
            self.figure = self.builder.heatmap(corr)
            self.canvas = FigureCanvasTkAgg(self.figure, master=heat_card)
            self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=5, pady=5)
            self.canvas.draw()

    def _update_stats(self):
        """Seçili sütunun beş temel istatistiğini günceller."""
        if self.df is None or not numeric_columns(self.df):
            self.stats_text.configure(text="Sayısal sütun bulunmuyor.")
            return
        column = self.column_box.get()
        if column not in self.df.columns:
            return
        self.selected_column = column
        series = self.df[column].dropna()
        if series.empty:
            self.stats_text.configure(text="Ortalama: —   Medyan: —   Min: —   Maks: —   Std Sapma: —")
            return
        values = (series.mean(), series.median(), series.min(), series.max(), series.std())
        names = ("Ortalama", "Medyan", "Min", "Maks", "Std Sapma")
        self.stats_text.configure(text="   •   ".join(f"{name}: {turkish_number(value)}"
                                                        for name, value in zip(names, values)))

    def save_report(self):
        """Özet tablo, bulgular ve korelasyon haritasını PNG raporu olarak kaydeder."""
        if self.df is None:
            return
        path = filedialog.asksaveasfilename(title="Analiz raporunu kaydet", defaultextension=".png",
                                            filetypes=[("PNG görseli", "*.png")])
        if not path:
            return
        try:
            report = Figure(figsize=(14, 10), dpi=160, facecolor=COLORS["bg_panel"],
                            layout="constrained")
            grid = report.add_gridspec(3, 2, height_ratios=[0.5, 1.2, 4])
            heading = report.add_subplot(grid[0, :])
            heading.axis("off")
            heading.text(0.01, 0.75, "CSV Studio — Analiz Raporu", color=COLORS["chart_fg"],
                         fontsize=18, weight="bold")
            heading.text(0.01, 0.2, f"{len(self.df)} satır • {len(numeric_columns(self.df))} sayısal sütun • "
                         f"{int(self.df.isna().sum().sum())} eksik hücre", color=COLORS["text_muted"], fontsize=11)
            findings = report.add_subplot(grid[1, :])
            findings.set_facecolor(COLORS["bg_panel"])
            findings.axis("off")
            findings.text(0.01, 0.95, "Otomatik Bulgular", color=COLORS["chart_fg"], fontsize=13, weight="bold", va="top")
            findings.text(0.02, 0.78, "\n".join(f"• {item}" for item in self.insight_lines),
                          color=COLORS["chart_fg"], fontsize=10, va="top", linespacing=1.5)
            summary_ax = report.add_subplot(grid[2, 0])
            summary_ax.set_facecolor(COLORS["bg_panel"])
            summary_ax.axis("off")
            summary = self.analyzer.describe(self.df)
            cols = ["İstatistik"] + [str(col) for col in summary.columns]
            cells = [[STAT_NAMES.get(stat, stat)] + [self._cell(summary.loc[stat, col], col, stat)
                                                     for col in summary.columns]
                     for stat in summary.index]
            summary_ax.set_title("Özet İstatistikler", color=COLORS["chart_fg"], loc="left", pad=10)
            table = summary_ax.table(cellText=cells, colLabels=cols, loc="center", cellLoc="left")
            table.auto_set_font_size(False)
            table.set_fontsize(8)
            table.scale(1, 1.35)
            for cell in table.get_celld().values():
                cell.set_facecolor(COLORS["bg_card"])
                cell.set_edgecolor(COLORS["border"])
                cell.get_text().set_color(COLORS["chart_fg"])
            heat_ax = report.add_subplot(grid[2, 1])
            corr = self.analyzer.correlation_matrix(self.df)
            if corr is None:
                heat_ax.axis("off")
                heat_ax.text(0.5, 0.5, "Korelasyon için en az iki sayısal sütun gerekir.",
                             ha="center", va="center", color=COLORS["chart_fg"])
            else:
                heat_ax.set_facecolor(COLORS["bg_panel"])
                image = heat_ax.imshow(corr.values, cmap="coolwarm", vmin=-1, vmax=1)
                heat_ax.set_xticks(range(len(corr.columns)), [str(c) for c in corr.columns], rotation=45, ha="right")
                heat_ax.set_yticks(range(len(corr.index)), [str(c) for c in corr.index])
                heat_ax.tick_params(colors=COLORS["chart_fg"], labelsize=8)
                heat_ax.set_title("Korelasyon Matrisi (Pearson)", color=COLORS["chart_fg"], loc="left", pad=10)
                report.colorbar(image, ax=heat_ax, fraction=0.046, pad=0.04)
            report.savefig(path, dpi=180, facecolor=report.get_facecolor())
            messagebox.showinfo("Rapor kaydedildi", f"Analiz raporu kaydedildi:\n{path}")
        except (OSError, ValueError, TypeError) as error:
            messagebox.showerror("Rapor kaydedilemedi", f"PNG raporu oluşturulamadı.\n\n{error}")
