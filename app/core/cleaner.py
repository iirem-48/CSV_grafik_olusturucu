"""Eksik değer işlemleri. Her fonksiyon yeni bir DataFrame döndürür."""
import pandas as pd
from pandas.api import types


class Cleaner:
    def drop_missing_rows(self, df: pd.DataFrame) -> pd.DataFrame:
        return df.dropna().reset_index(drop=True)

    def fill_missing_mean(self, df: pd.DataFrame, cols: list) -> pd.DataFrame:
        return self._fill(df, cols, "mean")

    def fill_missing_median(self, df: pd.DataFrame, cols: list) -> pd.DataFrame:
        return self._fill(df, cols, "median")

    def fill_missing_mode(self, df: pd.DataFrame, cols: list) -> pd.DataFrame:
        return self._fill(df, cols, "mode")

    def _fill(self, df, cols, method):
        """Ortalama/medyan yalnızca sayısal sütunlara, diğerlerine mod uygulanır."""
        result = df.copy()
        for col in cols:
            series = result[col]
            if not series.isna().any() or series.isna().all():
                continue
            numeric = types.is_numeric_dtype(series) and not types.is_bool_dtype(series)
            if numeric and method == "mean":
                value = series.mean()
            elif numeric and method == "median":
                value = series.median()
            else:
                value = series.mode().iloc[0]
            result[col] = series.fillna(value)
        return result
