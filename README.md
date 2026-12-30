# CSV Grafik & Analiz

CSV dosyalarını önizleyen, temizleyen, grafik oluşturan ve istatistiksel analiz sunan koyu temalı masaüstü uygulaması.

## Gereksinimler

Python 3.10 veya üzeri gerekir. Uygulama `customtkinter`, `matplotlib`, `pandas` ve `numpy` kullanır.

## Kurulum

Komutları bu klasörün içinde çalıştırın.

Windows:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

## Kullanım

- **Veri Önizleme:** CSV yükleyin, sütunlarda arama yapın ve ilk 50 satırı inceleyin.
- **Temizleme:** Eksik satırları silin veya eksik hücreleri doldurun. “Ham Veriye Dön (Geri Al)” yüklenen ilk dosyanın verisini geri getirir.
- **Grafikler:** Önerilen ya da elle yapılandırılan sütun, çizgi ve pasta grafiklerini oluşturup PNG olarak kaydedin.
- **Analiz:** Satır ve sütun özetlerini, temel istatistikleri, Pearson korelasyonlarını ve IQR aykırı değerlerini görün. Otomatik bulguları PNG raporu olarak dışa aktarın.

Denemek için `ornek_veri.csv` dosyasını yükleyin. CSV ayıracı virgül, noktalı virgül veya sekme ise otomatik algılanır; noktalı virgüllü dosyalarda ondalık virgül de desteklenir.

## Dosya yapısı

- `app/core/`: CSV okuma, temizleme, analiz ve grafik üretimi
- `app/ui/`: Ana pencere ve sekmeler
- `app/theme.py`: Renk, font ve ortak görünüm sabitleri
