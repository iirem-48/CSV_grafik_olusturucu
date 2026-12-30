"""Renk paleti, font sabitleri ve ortak stil yardımcıları."""

COLORS = {
    "bg_dark":      "#121212",
    "bg_panel":     "#242424",
    "bg_card":      "#2b2b2b",
    "accent":       "#1f6aa5",
    "accent_hover": "#144870",
    "text_primary": "#e6e6e6",
    "text_muted":   "#a0a0a0",
    "success":      "#22c55e",
    "warning":      "#f59e0b",
    "danger":       "#ef4444",
    "chart_bg":     "#242424",
    "chart_fg":     "#e0e0e0",
}

FONTS = {
    "title":   ("Roboto", 20, "bold"),
    "heading": ("Roboto", 14, "bold"),
    "body":    ("Roboto", 12),
    "small":   ("Roboto", 10),
    "mono":    ("Consolas", 11),
}

# Tüm bileşenlerde tutarlı görünüm için ortak ayarlar
RADIUS = 10
PAD = {"padx": 15, "pady": 10}
BUTTON = {
    "corner_radius": RADIUS,
    "fg_color": COLORS["accent"],
    "hover_color": COLORS["accent_hover"],
    "text_color": COLORS["text_primary"],
    "font": FONTS["body"],
}

# Yeni arayüz: kart, tablo ve sütun tipi renkleri
COLORS.update({
    "sidebar": "#181818",
    "border": "#333333",
    "row_odd": "#242424",
    "row_even": "#2b2b2b",
    "datetime": "#3b82f6",
    "categorical": "#a855f7",
    "numeric": "#22c55e",
    "danger_hover": "#962d22",
    "teal": "#0f8b8d",
    "teal_hover": "#0b6a6c",
    "green": "#22c55e",
    "green_hover": "#16803d",
})
FONTS.update({
    "title": ("Segoe UI", 20, "bold"),
    "heading": ("Segoe UI", 14, "bold"),
    "body": ("Segoe UI", 12),
    "small": ("Segoe UI", 10),
    "badge": ("Segoe UI", 10, "bold"),
    "icon_button": ("Segoe UI", 12, "bold"),
    "kpi": ("Segoe UI", 18, "bold"),
})
CARD = {
    "corner_radius": RADIUS,
    "fg_color": COLORS["bg_panel"],
    "border_width": 1,
    "border_color": COLORS["border"],
}
