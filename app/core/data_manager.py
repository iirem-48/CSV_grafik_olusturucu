"""CSV okuma ve sütun tipi algılama."""
import csv
import re

import pandas as pd
from pandas.api import types

# 2024-01-31, 31.01.2024, 31/01/2024 gibi (saat eklenmiş olabilir)
DATE_PATTERN = re.compile(r"^\s*(\d{4}[-./]\d{1,2}[-./]\d{1,2}|\d{1,2}[-./]\d{1,2}[-./]\d{4})([ T].*)?$")


class DataManager:
    def __init__(self):
        self.df = None
        self.original_df = None
        self.filepath = None

    def load_csv(self, filepath: str) -> pd.DataFrame:
        """CSV'yi yükler. Ayraç (virgül, noktalı virgül, tab) otomatik algılanır."""
        # utf-8 olmazsa Türkçe Windows/Excel kodlaması denenir
        for encoding in ("utf-8-sig", "cp1254"):
            try:
                with open(filepath, encoding=encoding, newline="") as file:
                    sample = file.read(65536)
                df = self._read(filepath, sample, encoding)
                break
            except UnicodeDecodeError:
                continue
        else:
            raise ValueError("Dosyanın karakter kodlaması okunamadı.")

        if df.empty:
            raise ValueError("Dosyada veri satırı yok.")

        df.columns = [str(c).strip() for c in df.columns]
        self._convert_dates(df)
        self.df = df
        self.original_df = df.copy(deep=True)
        self.filepath = filepath
        return df

    def _read(self, filepath, sample, encoding):
        # Ayracı başlık satırından bul: en çok geçen aday ayraçtır
        header = next((line for line in sample.splitlines() if line.strip()), "")
        unquoted = re.sub(r'"[^"]*"', "", header)
        sep = max((",", ";", "\t"), key=unquoted.count)
        if not unquoted.count(sep):
            sep = ","  # tek sütunlu dosya

        # Noktalı virgüllü Türkçe CSV'lerde ondalık ayracı genelde virgüldür
        decimal = "."
        if sep == ";":
            cells = [c for row in csv.reader(sample.splitlines()[1:], delimiter=";") for c in row]
            if any(re.fullmatch(r"\s*-?\d+,\d+\s*", c) for c in cells):
                decimal = ","

        return pd.read_csv(filepath, sep=sep, engine="python", encoding=encoding, decimal=decimal)

    def _convert_dates(self, df):
        """Tarihe benzeyen metin sütunlarını datetime'a çevirir."""
        for col in df.columns:
            # pandas 2'de metin "object", pandas 3'te "str" tipindedir
            if not (types.is_object_dtype(df[col]) or isinstance(df[col].dtype, pd.StringDtype)):
                continue
            values = df[col].dropna().astype(str)
            if values.empty or not values.str.match(DATE_PATTERN).all():
                continue
            year_first = values.str.match(r"^\s*\d{4}").all()
            try:
                df[col] = pd.to_datetime(df[col], format="mixed", dayfirst=not year_first)
            except (ValueError, TypeError, OverflowError):
                pass  # geçersiz tarih varsa sütun metin olarak kalır

    def detect_column_types(self) -> dict:
        """Her sütun için 'numeric', 'categorical' veya 'datetime' döndürür."""
        if self.df is None:
            return {}
        result = {}
        for col in self.df.columns:
            series = self.df[col]
            if types.is_datetime64_any_dtype(series):
                result[col] = "datetime"
            elif types.is_numeric_dtype(series) and not types.is_bool_dtype(series):
                result[col] = "numeric"
            else:
                # Metin ve mantıksal sütunlar kategorik kabul edilir
                result[col] = "categorical"
        return result

    def get_preview(self, n: int = 50) -> pd.DataFrame:
        return pd.DataFrame() if self.df is None else self.df.head(n)

    def get_missing_summary(self) -> pd.DataFrame:
        """Sütun adı, eksik sayısı, eksik yüzdesi."""
        if self.df is None:
            return pd.DataFrame(columns=["Sütun", "Eksik Sayısı", "Eksik %"])
        counts = self.df.isna().sum()
        percent = (counts / max(len(self.df), 1) * 100).round(1)
        return pd.DataFrame({
            "Sütun": counts.index,
            "Eksik Sayısı": counts.values,
            "Eksik %": percent.values,
        })
