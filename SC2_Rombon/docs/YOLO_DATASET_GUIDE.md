# Panduan Pembuatan Dataset YOLO & Standardisasi Citra Biometrik

Untuk mendukung sistem **PalmTag** yang mengombinasikan deteksi tandan, klasifikasi kematangan, ekstraksi biometrik alamiah, tim Sistem Cerdas (SC 1 — Muhammad Reza Sugiarto) menyusun panduan pembangunan dataset terstandarisasi berikut.

---

## 1. Pengambilan Gambar Terstandarisasi (Standardized Data Collection)

Pengambilan foto di lapangan harus mensimulasikan sudut pandang (*point of view* / POV) kamera drone yang berada pada jarak aman.

* **Jarak Pemotretan Terstandarisasi:** $1.5 - 2.0\text{ meter}$ dari tajuk pohon (dapat diverifikasi menggunakan sensor ToF atau meteran laser saat pengambilan manual dengan galah).
* **Sudut Pandang (Camera Angle):** Diagonal miring ($30^\circ - 45^\circ$) menghadap ke arah tandan buah dan sela pelepah pohon sawit.
* **Variasi Pencahayaan & Kondisi Kebun:**
  - Cahaya matahari langsung (terik siang hari).
  - Bayangan pelepah lebat (kontras tinggi / bayangan gelap).
  - Kondisi mendung atau sore hari.
* **Target Volume Data:**
  - Minimal **500 citra asli** beresolusi tinggi (Full HD $1920 \times 1080$).

---

## 2. Struktur Kelas Deteksi & Anotasi (Bounding Box)

Pelabelan dilakukan menggunakan platform anotasi kolaboratif (seperti **Roboflow**).

### A. Kategori Deteksi Tandan & Kematangan (Ripeness Classification)
1. `bunch_ripe`: Tandan buah matang sempurna (berwarna oranye-merah menyala, minimal 5–10 brondolan lepas/jatuh secara alami).
2. `bunch_underripe`: Tandan buah mentah (berwarna hitam pekat atau keunguan, brondolan belum merekah).
3. `bunch_overripe`: Tandan buah lewat matang (berwarna merah tua kehitaman, brondolan banyak yang membusuk atau rontok).

> **Aturan Bounding Box:** Kotak anotasi (*bounding box*) harus mencakup seluruh kontur tampak tandan buah secara presisi, bukan hanya sebagian kecil brondolan.

### B. Kategori Tambahan untuk Multitask Kesehatan Pohon
1. `canopy_healthy`: Pelepah hijau segar normal dengan susunan tajuk simetris.
2. `chlorosis_leaf`: Pelepah menguning (indikasi defisiensi hara Nitrogen/N atau Kalium/K).
3. `ganoderma_symptom`: Pelepah patah terkulai ke bawah menyerupai bentuk rok (*skirt-like pattern*) di sekeliling batang.
4. `pest_defoliation`: Helaian anak daun compang-camping atau habis termakan (indikasi serangan ulat api / *Setothosea asigna*).

---

## 3. Standardisasi Pemotongan Citra Biometrik (RoI Crop Normalization)

Setelah model YOLO mendeteksi koordinat *bounding box* tandan matang (`bunch_ripe`), sistem memotong area *Region of Interest* (RoI) terstandarisasi untuk keperluan ekstraksi ciri biometrik:

```python
def extract_standardized_roi(image, bbox, target_size=(256, 256)):
    """
    Memotong area tengah tandan dengan diameter terstandarisasi 10 cm (dikonversi ke piksel
    berdasarkan jarak ToF) dan meresize ke ukuran baku 256x256 piksel.
    """
    x1, y1, x2, y2 = bbox
    cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
    w = x2 - x1
    h = y2 - y1
    
    # Ambil crop bujur sangkar di tengah tandan (representasi 10 cm x 10 cm)
    crop_size = min(w, h)
    half_crop = crop_size // 2
    
    crop = image[max(0, cy - half_crop):min(image.shape[0], cy + half_crop),
                 max(0, cx - half_crop):min(image.shape[1], cx + half_crop)]
    
    # Normalisasi dimensi ke 256x256 piksel
    normalized_roi = cv2.resize(crop, target_size, interpolation=cv2.INTER_AREA)
    return normalized_roi
```

---

## 4. Augmentasi Data (Data Augmentation)

Untuk melatih model YOLO Nano yang kokoh terhadap guncangan angin dan variasi cuaca perkebunan tropis:
* **Horizontal Flip:** Simetri kiri-kanan.
* **Rotasi Acak:** Rentang $-15^\circ$ hingga $+15^\circ$ (mensimulasikan sudut kemiringan drone saat terkena hembusan angin).
* **Variasi Kecerahan & Kontras:** $\pm 20\%$ (mensimulasikan perubahan intensitas sinar matahari di sela kanopi daun).
* **Motion Blur:** Mensimulasikan getaran motor wahana saat melayang (*hovering*).
* **Scaling:** Zoom in/out $10\%$ untuk melatih deteksi pada variasi jarak $1.5 - 2.5\text{ meter}$.

Melalui teknik augmentasi ini, 500 citra asli dapat dilipatgandakan menjadi **2.000+ citra dataset siap latih**.

---

## 5. Pelatihan Model (Training YOLOv8n / YOLO11n)

Model dilatih menggunakan arsitektur Nano yang paling ringan agar mampu berjalan pada CPU Raspberry Pi dengan kecepatan $\ge 10\text{ FPS}$:

```python
from ultralytics import YOLO

# Inisialisasi model YOLO Nano pretrained
model = YOLO('yolov8n.pt') # atau 'yolo11n.pt'

# Latih model dengan dataset sawit
results = model.train(
    data='dataset_sawit/data.yaml',
    epochs=120,
    imgsz=640,
    batch=16,
    device=0, # GPU Colab
    name='palmtag_biometric_yolo'
)

# Ekspor model ke format teroptimasi Edge
model.export(format='tflite', int8=True) # Kuantisasi INT8 untuk efisiensi CPU Raspberry Pi
```
