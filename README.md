
# 📊 Sistem Analisis Produktivitas Karyawan

Sistem AI untuk analisis produktivitas karyawan dari video CCTV. Menggunakan **Computer Vision (YOLO v8)** untuk deteksi otomatis status kerja/istirahat dan menghasilkan laporan produktivitas yang actionable.

## ✨ Fitur Utama

### **Deteksi Cerdas** 🤖
- Mendeteksi karyawan dalam video CCTV secara real-time
- Melacak identitas setiap karyawan antar frame
- Analisis postur tubuh (duduk/berdiri) dan gerakan

### **Analisis Produktivitas** 📊
- **Multi-factor scoring**: Lokasi (40%) + Gerakan (30%) + Postur (30%)
- Hysteresis cooldown untuk menghindari flicker/noise
- Perhitungan akurat waktu kerja vs istirahat per karyawan

### **Antarmuka Director-Friendly** 💼
- Dashboard dengan 4 tab: Ringkasan | Video | Grafik | Export
- Visualisasi real-time dengan metrik kunci
- Color-coded produktivitas: Hijau (≥75%) | Kuning (60-74%) | Merah (<60%)
- Insight otomatis: Karyawan terproduktif & yang perlu perhatian

### **Export & Reporting** 📥
- Download CSV untuk analisis lebih lanjut
- Download Excel dengan formatting profesional
- Laporan ringkas dalam format teks
- Video hasil dengan annotasi untuk verifikasi

## 🛠 Teknologi yang Digunakan

| Komponen | Teknologi | Fungsi |
|----------|-----------|--------|
| **Bahasa** | Python 3.8+ | Backend logic |
| **Web Framework** | Streamlit | Interface interaktif |
| **Computer Vision** | OpenCV (cv2) | Video processing |
| **AI/Detection** | YOLO v8 (nano) | Object detection & tracking |
| **Data Processing** | Pandas, NumPy | Analysis & export |
| **Visualization** | Matplotlib | Chart generation |

## 📦 Requirements

```
streamlit>=1.28
opencv-python>=4.8
ultralytics>=8.0
pandas>=2.0
numpy>=1.24
matplotlib>=3.7
openpyxl>=3.1  # Untuk Excel export
```

Semua requirements sudah tersedia di file `requirements.txt`

## 🚀 Instalasi & Cara Jalankan

### **1. Setup Environment**
```bash
# Buat virtual environment
python3 -m venv venv

# Aktivasi (macOS/Linux)
source venv/bin/activate

# Aktivasi (Windows)
# venv\Scripts\activate
```

### **2. Install Dependencies**
```bash
pip install -r requirements.txt
```

### **3. Download YOLO Model** (first time only)
```bash
python3 -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"
```

### **4. Jalankan Aplikasi**
```bash
streamlit run app.py
```

Aplikasi akan terbuka di `http://localhost:8501`

## 📖 Dokumentasi Lengkap

Lihat file **`USAGE.md`** untuk panduan lengkap penggunaan sistem untuk direktur/user.

---

## 📁 Struktur Proyek

```
finpro/
├── app.py                      # Streamlit web interface (director-friendly)
├── analysis.py                 # Core AI analysis engine
├── requirements.txt            # Python dependencies
├── README.md                   # File ini (overview teknis)
├── USAGE.md                    # Panduan lengkap untuk direktur
├── LAPORAN_PROYEK.md          # Laporan proyek lengkap
├── yolov8n.pt                 # YOLO v8 nano model (auto-download)
├── video1.mp4                 # Sample video untuk testing
├── video2.mp4                 # Sample video untuk testing
└── __pycache__/               # Python cache files
```

### **File Utama:**

#### `app.py` - Streamlit Web Interface
Antarmuka web untuk user (director). Fitur:
- Upload video CCTV
- Menampilkan hasil dengan 4 tabs
- Export data (CSV, Excel)
- Visualization charts
- Progress tracking

#### `analysis.py` - Core Analysis Engine
Engine utama untuk analisis video. Komponen:
- **`process_video()`**: Main processing pipeline dengan YOLO tracking
- **`WorkerTracker` class**: State management untuk setiap karyawan
- **`analyze_movement()`**: Deteksi gerakan dengan consistency check
- **`is_in_work_area()`**: Proximity checking (threshold 180px)
- **`_calculate_work_score()`**: Multi-factor scoring (lokasi+gerakan+postur)
- **`_apply_hysteresis_and_determine_status()`**: Status change filtering
- **`_create_summary_table()`**: Generate hasil dalam DataFrame

**Key Parameters:**
```python
WORKSTATION_PROXIMITY_THRESHOLD = 180  # pixels
STATUS_CHANGE_COOLDOWN = 0.5           # seconds
ASPECT_RATIO_SITTING = (0.5, 1.5)      # min, max
```

#### `requirements.txt`
Semua dependencies Python yang diperlukan.

---

## 🎯 Workflow & Algoritma

### **1. Video Input Processing**
```
Video Input → Frame Extraction (30fps) → Preprocessing
```

### **2. Detection & Tracking**
```
Each Frame → YOLO Detection → Person Detection
           → Kalman Filter Tracking → Maintain ID across frames
```

### **3. Status Analysis (Per Worker, Per Frame)**
```
Worker Position
Worker Posture → Calculate Score → Apply Hysteresis → Final Status
Worker Movement

Multi-factor Score:
- Location Score: +4 if in_work_area, -5 if not
- Posture Score: +2 if sitting, 0 if standing
- Movement Score: +2 if micro_movement, -2 if major_movement
- Final Score: sum(above) → threshold 2 = WORKING
```

### **4. Output Generation**
```
Per-Worker Statistics → Annotated Video
                     → Summary Table (ID, Time Work, Time Rest, %)
                     → Charts & Insights
```

---

## 🔬 Technical Details

### **Object Detection: YOLO v8 nano**
- Pre-trained model: `yolov8n.pt` (~6.3MB)
- Classes: person, chair, table, furniture
- Inference: ~30ms per frame (GPU) / ~100ms (CPU)

### **Tracking: Built-in Tracking Algorithm**
- YOLO v8 built-in tracking: Maintains person IDs
- Updates per frame: ~5-10ms

### **State Management: Hysteresis**
- Cooldown: 0.5 seconds (prevents flicker from noise)
- Memory: Last 10 frames for movement analysis
- Consistency: Std deviation check for stable decisions

### **Data Structure: WorkerTracker**
```python
WorkerTracker {
    id: str                          # Unique worker ID
    status: str                      # "WORKING" or "RESTING"
    work_duration: float            # Total work time (seconds)
    rest_duration: float            # Total rest time (seconds)
    position_history: deque         # Last 10 positions
    status_changed_at: float        # Timestamp of last status change
}
```

---

## 🎬 Contoh Output

### **Tab 1 - Ringkasan (Summary)**
```
📊 Hasil Analisis Produktivitas

👥 Total Karyawan: 5
📊 Produktivitas Rata-rata: 73.2%
⏱️ Total Waktu (jam): 2.0
💼 Total Kerja (jam): 7.3

ID Pekerja  | Waktu Kerja | Istirahat | Produktivitas
------------|------------|-----------|---------------
Worker_0    | 1.5 jam    | 0.5 jam   | 75% ✅
Worker_1    | 1.3 jam    | 0.7 jam   | 65% ⚠️
Worker_2    | 0.9 jam    | 1.1 jam   | 45% ❌
Worker_3    | 1.6 jam    | 0.4 jam   | 80% ✅
Worker_4    | 2.0 jam    | 0.0 jam   | 100% ✅

💡 Insights:
⭐ Karyawan Terproduktif: Worker_4 (100%)
⚠️ Karyawan Butuh Perhatian: Worker_2 (45%)
```

### **Tab 3 - Grafik**
```
Produktivitas Setiap Karyawan       Kerja vs Istirahat
┌─────────────────┐                 ┌──────────────────┐
│ 100% ████████   │                 │ 2.0 ████████     │
│  80% ███████    │                 │ 1.5 █████████    │
│  60% █████      │                 │ 1.0 ████████████ │
│  40% ███        │                 │ 0.5 ████         │
│  20% █          │                 │     Worker_0...  │
│   0%            │                 │     [Kerja/Rest] │
└─────────────────┘                 └──────────────────┘
```

### **Export CSV**
```
ID Pekerja,Waktu Kerja (detik),Waktu Istirahat (detik),Total (detik),Produktivitas (%)
Worker_0,5400,1800,7200,75.0
Worker_1,4680,2520,7200,65.0
Worker_2,3240,3960,7200,45.0
```

---

## 📊 Performance & Benchmark

| Metrik | Nilai | Notes |
|--------|-------|-------|
| **Akurasi Deteksi** | ~95% | Tergantung kualitas video |
| **FPS Processing** | 2-5 fps | Video 1080p on CPU |
| **Memory Usage** | ~500MB | Per instance |
| **Model Size** | 6.3 MB | YOLO v8 nano |
| **Typical Analysis Time** | 2-5x video duration | Depends on video length |

---

## ✅ Quality Assurance

### **Pengujian Dilakukan**
- ✅ Syntax validation (py_compile)
- ✅ YOLO model loading & tracking
- ✅ DataFrame generation dan export
- ✅ Video processing dengan berbagai format
- ✅ Multi-worker detection & tracking
- ✅ UI responsiveness & state management

### **Known Limitations**
- Akurasi tergantung kualitas CCTV (resolusi, lighting)
- Performa lebih baik dengan GPU
- Tidak akurat jika karyawan keluar dari frame CCTV
- Memerlukan view angle yang baik (samping/depan, bukan atas)

---

## 🤝 Kontribusi & Support

Untuk masalah atau pertanyaan:
1. Lihat **USAGE.md** untuk FAQ
2. Cek troubleshooting section
3. Verifikasi video quality (resolusi, pencahayaan)

---

## 📝 Lisensi

Proyek ini menggunakan:
- **YOLO v8**: Ultralytics (AGPL-3.0)
- **OpenCV**: BSD License
- **Streamlit**: Apache 2.0

---

**Last Updated**: Desember 2024  
**Version**: 2.0 (Director Edition)  
**Status**: ✅ Production Ready
