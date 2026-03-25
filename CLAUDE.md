# Çok Ajanlı Yapay Zeka — Proje Bilgi Dosyası

Bu dosya Claude'un proje bağlamını her konuşmada sıfırdan yeniden öğrenmemesi için tutulur.
**Her geliştirme sonrası güncelle.**

---

## Proje Özeti

Windows masaüstü uygulaması (`.exe` veya `python main.py` ile çalışır).
Kullanıcı tek bir Türkçe prompt yazar; **CrewAI hiyerarşik süreci** devreye girerek
dinamik olarak ajan takımı oluşturur, görevleri dağıtır ve QA döngüsünden geçirerek
final rapor üretir.

---

## Teknoloji Yığını

| Katman | Teknoloji | Notlar |
|---|---|---|
| GUI | `customtkinter` 5.x + `tkinter.Canvas` | Dark mode, `ctk.set_appearance_mode("dark")` |
| AI Orkestrasyon | `crewai` 1.11.0 | `Process.hierarchical`, `manager_llm` |
| AI Tools | `crewai_tools` (`SerperDevTool`, `FileReadTool`, `FileWriterTool`) | Serper isteğe bağlı |
| LLM Sağlayıcı | Anthropic Claude (litellm üzerinden) | Model: `anthropic/claude-sonnet-4-6` |
| Planlama LLM | `anthropic` SDK 0.86.0 (direkt) | CrewAI devreye girmeden önce plan üretir |
| Config | `python-dotenv` + `config.json` | `.env` öncelikli |
| Rate Limit | `backoff` 2.2.1 | Exponential backoff, max 5 deneme |
| JSON Onarım | `json_repair` 0.25.3 | LLM bozuk JSON döndürürse düzeltir |
| Packaging | `pyinstaller` → `--onefile --windowed` | `build.bat` ile tek komut |

---

## Dizin Yapısı

```
multi_agent_ai/
│
├── main.py              # Giriş: SSL fix + dotenv yükle + AppWindow başlat
├── config.py            # Ayar yönetimi (.env > config.json > defaults)
├── models.py            # AgentDef, TaskDef, ExecutionPlan dataclass'ları
├── planner.py           # 1. aşama: Anthropic SDK ile ajan/görev planı üret
├── crew_builder.py      # 2. aşama: CrewAI Crew kur, çalıştır, QA döngüsü
├── agents_config.py     # Kullanıcı tanımlı ajan kütüphanesi (agents.json)
│
├── ui/
│   ├── app_window.py    # Ana pencere — SaaS 3-bölge layout
│   ├── office_canvas.py # Canlı ajan ofisi (tkinter.Canvas, animasyonlar)
│   ├── terminal_log.py  # Hacker-style log (zaman damgası + renk kodları)
│   ├── file_tree.py     # Kod çıkarımı + ZIP export (ttk.Treeview)
│   ├── synthesis_panel.py # Final rapor (sol) + dosya ağacı (sağ)
│   ├── prompt_panel.py  # Prompt girişi + Çalıştır/Durdur
│   ├── plan_preview.py  # Plan onay modalı (görev listesi + düzenleme)
│   ├── agents_manager.py # Ajan kitaplığı yönetimi
│   └── settings_panel.py # API key + model + Serper key
│
├── .env                 # API anahtarları (git'e ekleme!)
├── .env.example         # Şablon
├── config.json          # Kullanıcı ayarları (UI'dan kaydedilir)
├── agents.json          # Kullanıcı tanımlı ajanlar (agents_config.py)
├── requirements.txt     # Tüm bağımlılıklar
├── build.bat            # PyInstaller ile .exe üretir
├── baslat.bat           # Geliştirme için hızlı başlatıcı
└── CLAUDE.md            # Bu dosya
```

---

## Uygulama Akışı (End-to-End)

```
Kullanıcı → prompt yazar → [Çalıştır]
    │
    ▼
1. PLANLAMA (planner.py + Anthropic SDK)
   • "Planlayıcı" kartı office canvas'a eklenir, THINKING animasyonu
   • Anthropic'e temperature=0 ile JSON plan isteği gönderilir
   • QA ajanı + QA görevi her plana otomatik eklenir
   • json_repair ile bozuk JSON kurtarılır
    │
    ▼
2. PLAN ÖNİZLEME (ui/plan_preview.py)
   • Görev listesi modal'da gösterilir (ajan badge + görev özeti)
   • Kullanıcı görev ekle/sil/sırala yapabilir
   • "Onayla ve Crew'ı Başlat" → devam
    │
    ▼
3. CREW ÇALIŞMASI (crew_builder.py + CrewAI)
   • CrewAI Agent + Task objeleri oluşturulur
   • Process.hierarchical + manager_llm ile Crew başlatılır
   • Her agent'a: SerperDevTool (varsa), FileReadTool, FileWriterTool
   • stdout yakalanır → terminal log'a akar
   • step_callback → terminal'e adım logları
   • task_callback → agent kartı DONE + transfer animasyonu
    │
    ▼
4. QA DÖNGÜSÜ (crew_builder._qa_loop)
   • Ana crew biter → QA ajanı REVIEWING animasyonu
   • QA: "VERDICT: PASS" veya "VERDICT: FAIL + sorunlar"
   • FAIL ise düzeltme turu (max 2 tur), sonra tekrar QA
    │
    ▼
5. SONUÇ
   • Final raw sonuç → SynthesisPanel'e stream edilir
   • set_complete() → dosya ağacı otomatik doldurulur (``` blokları)
   • "⬇ .md İndir" + "⬇ ZIP İndir" aktif olur
```

---

## Ajan Durumları (office_canvas.py)

| Durum | Renk | Animasyon |
|---|---|---|
| `IDLE` | Gri | Statik |
| `THINKING` | Mavi `#1565C0` ↔ `#42A5F5` | Border pulse 480ms |
| `WORKING` | Turuncu `#E65100` ↔ `#FF9800` | Border pulse 480ms |
| `REVIEWING` | Mor `#6A1B9A` ↔ `#AB47BC` | Border pulse 480ms |
| `DONE` | Yeşil `#2E7D32` | Statik |
| `ERROR` | Kırmızı `#B71C1C` | Statik |

Transfer animasyonu: `#00E5FF` rengi, ease-in-out hareket, 24 kare, 42ms/kare.

---

## Konfigürasyon (.env / config.json)

```env
ANTHROPIC_API_KEY=sk-ant-...   # zorunlu
MODEL=anthropic/claude-sonnet-4-6  # isteğe bağlı
SERPER_API_KEY=...             # isteğe bağlı (internet araması)
MAX_TOKENS=8192                # isteğe bağlı
```

`config.py` öncelik sırası: `.env` → `config.json` → defaults
Model string'i `claude-...` ise otomatik `anthropic/` prefix eklenir.

---

## UI Layout (app_window.py)

```
┌─────────────────────────────────────────────────────────────┐
│  🤖 Çok Ajanlı Yapay Zeka · CrewAI    ● Durum  [👥] [⚙]   │
├──────────────┬──────────────────────────────────────────────┤
│              │  🏢 Canlı Ajan Ofisi (tkinter.Canvas)        │
│   PROMPT     │  ┌────┐ ~~~→ ┌─────┐ ~~~→ ┌────┐           │
│   PANELİ     │  │ QA │      │ Dev │       │ Mkt│           │
│              ├──────────────────────────────────────────────┤
│              │  🖥 Terminal Log (hacker-style, timestamp)   │
├──────────────┴──────────────────────────────────────────────┤
│  📋 Final Rapor (markdown)     │  📁 Dosya Ağacı + ZIP    │
└─────────────────────────────────────────────────────────────┘
```

Grid: `col0(weight=1)` prompt | `col1(weight=4)` ana içerik
`row0` office canvas | `row1` terminal | `row2` synthesis (colspan=2)

---

## Geliştirme Notları

### Kritik Kurallar
- **Thread safety**: Tüm widget güncellemeleri `self.after(0, lambda: ...)` ile yapılır. Worker thread'den direkt widget erişimi **kesinlikle yasak**.
- **CrewAI + Anthropic**: litellm üzerinden; model string `anthropic/claude-...` formatında olmalı.
- **QA döngüsü**: `crew_builder.py → MAX_QA_RETRIES = 2` sabiti ile kontrol edilir.
- **Canvas emojileri**: `font=("Segoe UI Emoji", size)` — Windows 10'da çalışır.
- **ttk.Treeview**: dark tema için `ttk.Style().configure("Dark.Treeview", ...)` ile ayarlanır.

### Bilinen Sınırlamalar
- CrewAI'ın `task_callback`'i hangi task'ın tamamlandığını indeks ile takip eder (CrewAI doğrudan task ID vermez).
- `OfficeCanvas._on_resize` 50ms debounce ile çalışır; çok hızlı yeniden boyutlandırmada kısa gecikme olabilir.
- Görsel üretici ajan **gerçek görsel üretemez** — DALL-E/Midjourney için detaylı prompt üretir.

### Eski Dosyalar (artık kullanılmıyor)
Bunlar hâlâ disk üzerinde durabilir ama import edilmiyor:
- `orchestrator.py` → yerini `planner.py` aldı
- `agent_runner.py` → yerini `models.py` + `crew_builder.py` aldı
- `agent_pool.py` → yerini `crew_builder.py` aldı

---

## Çalıştırma Kılavuzu

```bash
# Geliştirme modu
cd C:\Users\benme\multi_agent_ai
python main.py

# .exe paketi oluştur
build.bat

# Bağımlılıkları kur (ilk kurulum)
pip install -r requirements.txt
```

`.env` dosyasına mutlaka `ANTHROPIC_API_KEY` eklenmiş olmalı.

---

## n8n SaaS Factory (Eklendi)

### Genel Bakış
Her gün saat 10:00'da n8n otomatik olarak 1 micro-SaaS üretir.
Manuel tetikleme de mümkün (masaüstü uygulamasından veya doğrudan webhook ile).

### Bileşenler

| Bileşen | Açıklama |
|---|---|
| `n8n_client.py` | n8n API + webhook istemcisi |
| `ui/n8n_panel.py` | SaaS Factory kontrol paneli (modal) |
| `baslat_n8n.bat` | n8n'i başlatır (dev modu) |
| `C:\Users\benme\saas_factory\` | Üretilen projeler + factory_log.json |

### n8n Workflow'ları

| Workflow | ID | Tetikleyici |
|---|---|---|
| 🏭 Daily Micro-SaaS Factory | `0y2XmFfwOBFL1p8P` | Her gün 10:00 (cron) |
| 🚀 Manual SaaS Generator | `KIOaGB5cLfzONWcq` | POST /webhook/saas-generate |

### Üretim Akışı (her iki workflow için aynı)
```
1. Claude → 5 SaaS fikri üret (JSON)
2. En yüksek puanlı fikri seç
3. Claude → Tam proje kodu üret:
   index.html, app.js, server.py,
   requirements.txt, README.md, BUSINESS_PLAN.md
4. Dosyaları diske kaydet
   → C:\Users\benme\saas_factory\output\YYYY-MM-DD_proje-adi\
5. factory_log.json'a kayıt ekle
```

### Manuel Tetikleme (webhook)
```bash
curl -X POST http://localhost:5678/webhook/saas-generate \
  -H "Content-Type: application/json" \
  -d '{"topic": "freelancer araçları", "anthropic_key": "sk-ant-..."}'
```

### Masaüstü Entegrasyonu
- Ana pencere topbar'ında **🏭 SaaS Fabrika** butonu
- Açılan panelde: manuel üretim + proje geçmişi + dosya explorer

### Çalıştırma
```bash
# n8n'i başlat (gerekli)
baslat_n8n.bat
# veya
npx n8n start

# Sonra uygulamayı başlat
python main.py
```

---

## Sıradaki Geliştirme Fikirleri (backlog)

- [ ] Konuşma geçmişi: önceki çalıştırmaları kaydet/yükle
- [ ] Ajan çıktılarını karşılaştırmalı göster (diff view)
- [ ] Özel tool ekleme UI'ı (kullanıcı kendi araçlarını tanımlasın)
- [ ] Paralel crew desteği (birden fazla projeyi aynı anda çalıştır)
- [ ] SaaS Factory: Netlify/Vercel otomatik deploy
- [ ] SaaS Factory: Stripe ödeme linki otomatik oluşturma
- [ ] Maliyet takibi (token sayısı + tahmini fiyat)
