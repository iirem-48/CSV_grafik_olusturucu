"""Matplotlib grafik üretici (koyu tema)."""
import matplotlib.dates as mdates
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator
from pandas.api import types

from app.theme import COLORS

GRID = "#3a3a3a"
PALETTE = ["#3b8ed0", "#2fa572", "#d4a017", "#c0392b", "#8e6fd1",
           "#38b2ac", "#e07b39", "#d16ba5", "#7f9f3f", "#8892a6"]


class ChartBuilder:
    def __init__(self):
        self.fig = None
        self.ax = None

    def build(self, df, chart_type: str, x: str, y: str | None, title: str = "") -> Figure:
        """chart_type: 'bar' | 'line' | 'pie' | 'scatter'"""
        if y is None:
            raise ValueError("Y ekseni seçilmedi.")
        if not types.is_numeric_dtype(df[y]):
            raise ValueError("Y ekseni sayısal bir sütun olmalı.")

        # X ve Y aynı sütun olabileceği için geçici adlar kullanılır
        data = pd.DataFrame({"x": df[x], "y": df[y]}).dropna()
        if chart_type == "pie":
            data = data[data["y"] >= 0]  # negatif değerler pasta grafiğine giremez
        if data.empty or (chart_type == "pie" and data["y"].sum() == 0):
            raise ValueError("Grafik çizilecek uygun veri yok.")

        self.fig = Figure(figsize=(8, 4.5), dpi=100, facecolor=COLORS["bg_panel"],
                          layout="constrained")
        self.ax = self.fig.add_subplot(111)
        self.ax.set_facecolor(COLORS["bg_panel"])

        draw = {"bar": self._bar, "line": self._line, "pie": self._pie, "scatter": self._scatter}
        draw[chart_type](data)

        default = f"{x} - {y}"
        self.ax.set_title(title or default, color=COLORS["chart_fg"], fontsize=13)
        if chart_type != "pie":
            self._style_axes(x, y)
        return self.fig

    def heatmap(self, corr) -> Figure:
        """Korelasyon matrisini renk kodlu ısı haritası olarak çizer."""
        count = len(corr.columns)
        figure = Figure(figsize=(max(4.5, count * 0.72), max(3.6, count * 0.58)), dpi=100,
                        facecolor=COLORS["bg_panel"],
                        layout="constrained")
        ax = figure.add_subplot(111)
        image = ax.imshow(corr.values, cmap="coolwarm", vmin=-1, vmax=1)
        names = [self._label(c) for c in corr.columns]
        rotation = 90 if count >= 8 else (35 if count >= 5 else 0)
        font_size = max(6, min(10, 11 - count // 2))
        ax.set_xticks(range(len(names)), names, rotation=rotation,
                      ha="right" if rotation else "center", fontsize=font_size)
        ax.set_yticks(range(len(names)), names, fontsize=font_size)
        ax.tick_params(colors=COLORS["chart_fg"], pad=3)
        ax.set_aspect("equal", adjustable="box")
        # Çok sütun varsa sayılar birbirine girmesin
        if len(names) <= 8:
            for i, row in enumerate(corr.values):
                for j, value in enumerate(row):
                    if value == value:
                        ax.text(j, i, f"{value:.2f}", ha="center", va="center",
                                color="white" if abs(value) > 0.6 else "black")
        bar = figure.colorbar(image, ax=ax)
        bar.ax.tick_params(colors=COLORS["chart_fg"])
        return figure

    def _bar(self, data):
        totals = data.groupby("x")["y"].sum()
        positions = range(len(totals))
        self.ax.bar(positions, totals.values, color=PALETTE[0], zorder=2)
        labels = [self._label(v) for v in totals.index]
        # Çok fazla kategori varsa etiketler seyreltilir
        step = max(1, len(labels) // 25)
        self.ax.set_xticks(list(positions)[::step], labels[::step],
                           rotation=45 if len(labels) > 6 else 0,
                           ha="right" if len(labels) > 6 else "center")

    def _line(self, data):
        data = data.sort_values("x")
        is_date = types.is_datetime64_any_dtype(data["x"])
        is_number = types.is_numeric_dtype(data["x"])
        values = data["x"] if is_date or is_number else data["x"].astype(str)
        self.ax.plot(values, data["y"], marker="o", color=PALETTE[0], zorder=2)
        if is_date:
            locator = mdates.AutoDateLocator()
            self.ax.xaxis.set_major_locator(locator)
            self.ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
        elif not is_number:
            self.ax.xaxis.set_major_locator(MaxNLocator(20, integer=True))
            self.ax.tick_params(axis="x", labelrotation=45)

    def _scatter(self, data):
        self.ax.scatter(data["x"], data["y"], color=PALETTE[0], zorder=2)

    def _pie(self, data):
        totals = data.groupby("x")["y"].sum()
        totals = totals[totals > 0].sort_values(ascending=False)
        labels = [self._label(v) for v in totals.index]
        values = list(totals.values)
        # 10'dan fazla dilim okunmaz: küçükler "Diğer" altında toplanır
        if len(values) > 10:
            labels = labels[:9] + ["Diğer"]
            values = values[:9] + [sum(values[9:])]
        self.ax.pie(values, labels=labels, autopct="%1.1f%%", colors=PALETTE, startangle=90,
                    textprops={"color": COLORS["chart_fg"]})

    def _style_axes(self, x, y):
        self.ax.grid(True, color=GRID, zorder=0)
        self.ax.tick_params(colors=COLORS["chart_fg"])
        self.ax.set_xlabel(x, color=COLORS["chart_fg"])
        self.ax.set_ylabel(y, color=COLORS["chart_fg"])
        for spine in self.ax.spines.values():
            spine.set_color(GRID)

    @staticmethod
    def _label(value):
        if isinstance(value, pd.Timestamp):
            return value.strftime("%d.%m.%Y")
        text = str(value)
        return text if len(text) <= 20 else text[:19] + "…"

    def save(self, fig, filepath: str, dpi: int = 150):
        fig.savefig(filepath, dpi=dpi, facecolor=fig.get_facecolor())
