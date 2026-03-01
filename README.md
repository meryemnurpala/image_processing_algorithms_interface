

## 1. GİRİŞ

Bu proje kapsamında, temel ve ileri seviye görüntü ve video işleme tekniklerini kullanıcı dostu bir masaüstü arayüz üzerinden sunan, **PyQt5 ve OpenCV tabanlı bir bilgisayar görmesi uygulaması** geliştirilmiştir.

## 2. PROJENİN AMACI

Bu çalışmanın temel amacı;

* Görüntü ve video işleme algoritmalarını **tek bir bütünleşik sistem** altında toplamak,
* Kullanıcı etkileşimine açık, gerçek zamanlı işlem yapabilen bir arayüz geliştirmek,
* OpenCV kütüphanesi kullanılarak yaygın görüntü işleme tekniklerini uygulamalı olarak göstermek,
* PyQt5 ile profesyonel bir masaüstü yazılım mimarisi oluşturmak,
* Akademik düzeyde anlaşılır, modüler ve genişletilebilir bir sistem tasarlamaktır.

## 3. SİSTEME AİT ÇALIŞMA VİDEOLARI

> **Sistemin çalıştığına dair video görüntüleri, `fotoğraf_kısmı_çalışması` ve `video_kısmı_çalışması` başlıkları altında eklenmiştir.
> Uygulamanın herhangi bir ortamda çalıştırılamaması durumunda, sistemin tüm fonksiyonları bu video kayıtları üzerinden ayrıntılı olarak izlenebilir.**

Bu videolarda:

* Resim işleme modüllerinin tamamı,
* Video oynatma ve gerçek zamanlı filtre uygulamaları,
* ROI (Region of Interest) seçimi,
* Histogram analizi,
* Split-view (önce/sonra karşılaştırma) gibi özellikler gösterilmektedir.

---

## 4. KULLANILAN TEKNOLOJİLER

Proje geliştirme sürecinde aşağıdaki teknolojiler kullanılmıştır:

* **Python 3.10**
* **PyQt5** – Masaüstü grafik kullanıcı arayüzü
* **OpenCV** – Görüntü ve video işleme
* **NumPy** – Sayısal hesaplamalar
* **Conda Sanal Ortamı** – Bağımlılık yönetimi

---

## 5. SİSTEM MİMARİSİ

Proje, modüler ve katmanlı bir yazılım mimarisi ile tasarlanmıştır. Arayüz, iş mantığı ve veri işleme katmanları birbirinden ayrılmıştır.

### 5.1 Klasör Yapısı

```text
cv_studio/
│
├── app/
│   ├── window.py          # Ana pencere ve uygulama akışı
│   └── widgets/
│       ├── video_view.py  # Görüntü/video gösterimi
│       ├── panels.py      # Kontrol ve ayar panelleri
│       ├── timeline.py    # Video zaman çizelgesi
│       └── histogram_view.py
│
├── core/
│   ├── media_source.py    # Medya okuma (resim/video)
│   ├── pipeline.py        # Görüntü işleme hattı
│   ├── video_controller.py
│   ├── settings.py        # Kullanıcı ayarları
│   └── utils.py           # Yardımcı fonksiyonlar
│
├── main.py                # Program başlangıç noktası
└── README.md
```

---

## 6. UYGULANAN GÖRÜNTÜ İŞLEME YÖNTEMLERİ

### 6.1 Renk Uzayı Dönüşümleri

* BGR
* RGB
* Grayscale
* HSV
* LAB
* YCrCb

### 6.2 Filtreleme Yöntemleri

* Gaussian Blur
* Bilateral Filtering 
ve diğer filtreleme yöntemleri

### 6.3 Kenar Algılama

* Canny Edge Detection

  * Alt ve üst eşik değerleri kullanıcı tarafından belirlenebilir.

### 6.4 Morfolojik İşlemler

* Erosion
* Dilation
* Opening
* Closing

### 6.5 Geometrik Dönüşümler

* Döndürme (90°, 180°, 270°)
* Yatay ve dikey çevirme (Flip)

### 6.6 Ek Görüntü İyileştirme Teknikleri

* Parlaklık ayarı
* Kontrast ayarı
* Gamma düzeltme
* RGB kanal kazançları
* Netleştirme (Sharpening)
* Çözünürlük artırma (Upscaling)

---

## 7. ROI (REGION OF INTEREST) MEKANİZMASI

Sistem, kullanıcının görüntü veya video üzerinde belirli bir alan seçmesine olanak tanır.
Seçilen ROI alanı üzerinde:

* Sadece ilgili bölgeye görüntü işleme uygulanabilir,
* ROI çerçevesi kullanıcı isteğine bağlı olarak gösterilebilir veya gizlenebilir,
* Görüntü ve video analizleri daha kontrollü şekilde yapılabilir.

---

## 8. VİDEO İŞLEME VE GERÇEK ZAMANLI AKIŞ

Video işleme sürecinde:

* Her kare (frame) ayrı ayrı işlenmektedir,
* Video oynatma hızı kullanıcı tarafından ayarlanabilmektedir,
* FPS ve zaman bilgileri anlık olarak gösterilmektedir,
* Oynatma sırasında parametre değişiklikleri gerçek zamanlı olarak uygulanmaktadır.

---

## 9. ÇIKTI VE KAYDETME İŞLEMLERİ

Uygulama aşağıdaki çıktı alma seçeneklerini sunmaktadır:

* İşlenmiş kare kaydetme
* İşlenmiş resim kaydetme
* İşlenmiş video kaydetme (MP4 / AVI)

---

## 10. UYGULAMANIN ÇALIŞTIRILMASI

Proje **Conda sanal ortamı** içerisinde çalıştırılmaktadır:

```bash
conda activate tf_env
cd gorme_project
cd cv_studio
python main.py
```

---

## 11. SONUÇ

Bu proje kapsamında, bilgisayar görmesi alanında sıkça kullanılan görüntü ve video işleme algoritmaları, PyQt5 tabanlı profesyonel bir masaüstü uygulama içerisinde başarıyla bir araya getirilmiştir.

Geliştirilen sistem;

* Eğitim amaçlı kullanım için uygundur,
* Modüler yapısı sayesinde geliştirilmeye açıktır,
* Gerçek zamanlı işleme kabiliyeti ile uygulamalı öğrenmeye katkı sağlamaktadır.

