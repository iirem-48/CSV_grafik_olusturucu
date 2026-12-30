"""İstatistik, korelasyon ve grafik öneri motoru."""
import pandas as pd
from pandas.api import types


def numeric_columns(df):
    return [c for c in df.columns
            if types.is_numeric_dtype(df[c]) and not types.is_bool_dtype(df[c])]


def detect_outliers(df) -> dict:
    """IQR 1,5 kuralıyla sayısal sütunlardaki aykırı hücre sayılarını döndürür."""
    result = {}
    if df is None:
        return result
    for column in numeric_columns(df):
        values = df[column].dropna()
        if values.empty:
            continue
        q1, q3 = values.quantile([0.25, 0.75])
        spread = q3 - q1
        if spread == 0:
            count = int(((values < q1) | (values > q3)).sum())
        else:
            count = int(((values < q1 - 1.5 * spread) | (values > q3 + 1.5 * spread)).sum())
        if count:
            result[column] = count
    return result


def _number(value) -> str:
    """Sayıyı Türkçe ondalık ve binlik ayırıcıyla biçimlendirir."""
    if pd.isna(value):
        return "—"
    return f"{value:,.2f}".replace(",", "#").replace(".", ",").replace("#", ".")


def generate_insights(df) -> list[str]:
    """Korelasyon, tepe satırı, eksik değer ve aykırı değer bulguları üretir."""
    if df is None or df.empty:
        return ["İncelenecek veri bulunmuyor."]
    findings = []
    numeric = numeric_columns(df)
    if len(numeric) > 1:
        corr = df[numeric].corr()
        pairs = []
        for index, first in enumerate(numeric):
            for second in numeric[index + 1:]:
                value = corr.loc[first, second]
                if pd.isna(value):
                    continue
                strength = abs(value)
                if strength >= 0.4:
                    level = "güçlü" if strength >= 0.7 else "orta"
                    direction = "pozitif" if value > 0 else "negatif"
                    pairs.append((strength, f"{first} ile {second} arasında {level} {direction} korelasyon var (r = {_number(value)})."))
        findings.extend(text for _, text in sorted(pairs, reverse=True))

    categories = [c for c in df.columns if c not in numeric and not types.is_datetime64_any_dtype(df[c])]
    if numeric:
        available = [c for c in numeric if df[c].notna().any()]
        if available:
            column = max(available, key=lambda c: df[c].max())
            row = df.loc[df[column].idxmax()]
            detail = " / ".join(str(row[c]) for c in categories if pd.notna(row[c]))
            text = f"En yüksek {column}: {_number(row[column])}"
            if detail:
                text += f" — {detail}"
            findings.append(text + ".")

    missing = df.isna().sum()
    for column, count in missing[missing > 0].items():
        findings.append(f"{column} sütununda {int(count)} eksik değer var.")
    for column, count in detect_outliers(df).items():
        findings.append(f"{column} sütununda IQR kuralına göre {count} aykırı değer var.")
    return findings or ["Belirgin bir örüntü bulunamadı."]


class Analyzer:
    def describe(self, df) -> pd.DataFrame:
        """Tüm sütunların özet istatistikleri."""
        return df.describe(include="all")

    def correlation_matrix(self, df) -> pd.DataFrame | None:
        """Sayısal sütunlar arası Pearson korelasyonu (en az 2 sütun gerekir)."""
        cols = numeric_columns(df)
        if len(cols) < 2:
            return None
        return df[cols].corr(method="pearson")

    def suggest_charts(self, df) -> list[dict]:
        """Veriye bakarak en fazla 3 grafik önerir."""
        numeric = numeric_columns(df)
        dates = [c for c in df.columns if types.is_datetime64_any_dtype(df[c])]
        categories = [c for c in df.columns if c not in numeric and c not in dates]
        # Az sayıda farklı değeri olan kategori, sütun grafiğinde daha okunaklıdır
        categories.sort(key=lambda c: df[c].nunique())
        categories = [c for c in categories if df[c].nunique() > 1]
        suggestions = []

        # 1) Güçlü korelasyon -> dağılım grafiği (en güçlü çift)
        corr = self.correlation_matrix(df)
        if corr is not None:
            pairs = [(abs(corr.loc[a, b]), a, b)
                     for i, a in enumerate(numeric) for b in numeric[i + 1:]
                     if abs(corr.loc[a, b]) > 0.7]
            if pairs:
                _, x, y = max(pairs, key=lambda p: p[0])
                suggestions.append({
                    "chart": "scatter", "x": x, "y": y,
                    "reason": f"'{x}' ile '{y}' güçlü ilişkili (r = {corr.loc[x, y]:.2f})",
                })

        # 2) Kategori + sayı -> sütun grafiği
        if categories and numeric:
            x, y = categories[0], numeric[0]
            suggestions.append({
                "chart": "bar", "x": x, "y": y,
                "reason": f"'{x}' gruplarına göre toplam '{y}' karşılaştırması",
            })

        # 3) Tarih + sayı -> çizgi grafiği
        if dates and numeric:
            x, y = dates[0], numeric[0]
            suggestions.append({
                "chart": "line", "x": x, "y": y,
                "reason": f"'{y}' değerinin zaman içindeki değişimi",
            })

        # 4) Toplamı 100'e yakın sütun ve 3-10 satır -> pasta grafiği
        if categories and 3 <= len(df) <= 10:
            for y in numeric:
                if (df[y].dropna() >= 0).all() and 95 <= df[y].sum() <= 105:
                    suggestions.append({
                        "chart": "pie", "x": categories[-1], "y": y,
                        "reason": f"'{y}' toplamı yaklaşık 100: oran dağılımı",
                    })
                    break

        return suggestions[:3]
