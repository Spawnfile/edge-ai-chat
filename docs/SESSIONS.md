# Session Management Feature

Bu dokuman Edge AI Chat sistemine eklenen session (oturum) yonetimi ozelligini aciklamaktadir.

## Genel Bakis

Session yonetimi ozelligi, chat konusmalarin PostgreSQL veritabaninda saklanmasini saglar. Kullanicilar:
- Birden fazla sohbet oturumu olusturabilir
- Gecmis oturumlara donup sohbete devam edebilir
- Oturumlari silebilir
- LLM, son 10 mesaj baglamini kullanarak tutarli yanıtlar verebilir

## Mimari

```
Browser (JS)
    |
    v
Pi Server (FastAPI + PostgreSQL) <-- Session yonetimi burada
    |
    v
Jetson Server (Flask) <-- Degisiklik: messages array destegi
    |
    v
Ollama (LLM)
```

PostgreSQL Pi uzerinde calisir cunku:
- Pi, frontend/proxy gorevini ustlenir ve kullaniciya daha yakin
- Python 3.13+ modern async ORM destegi saglar
- Jetson'in GPU kaynaklari sadece LLM inference icin ayrilir

## Kurulum

### 1. PostgreSQL Kurulumu (Pi uzerinde)

```bash
# PostgreSQL kurulumu
sudo apt update
sudo apt install postgresql postgresql-contrib

# Servisi baslat ve enable et
sudo systemctl enable postgresql
sudo systemctl start postgresql
```

### 2. Veritabani ve Kullanici Olusturma

```bash
# PostgreSQL shell'e gir
sudo -u postgres psql

# Asagidaki SQL komutlarini calistir:
CREATE USER edgeai WITH PASSWORD 'edgeai';
CREATE DATABASE edge_ai_chat OWNER edgeai;
GRANT ALL PRIVILEGES ON DATABASE edge_ai_chat TO edgeai;
\q
```

### 3. Environment Konfigurasyonu

`.env` dosyasina asagidaki satiri ekleyin:

```bash
DATABASE_URL=postgresql+asyncpg://edgeai:edgeai@localhost:5432/edge_ai_chat
```

### 4. Python Bagimliliklari

```bash
cd pi_server
pip install -r requirements.txt
```

Yeni bagimliliklar:
- `sqlalchemy[asyncio]` - Async ORM
- `asyncpg` - PostgreSQL async driver

### 5. Veritabani Tablolarini Olusturma

```bash
cd pi_server
python init_db.py
```

Basarili ciktı:
```
Connecting to database...
Database connection established
Tables created successfully!
Existing tables: sessions, messages
```

## Veritabani Semasi

### Sessions Tablosu

| Sutun | Tip | Aciklama |
|-------|-----|----------|
| id | UUID | Primary key |
| title | VARCHAR(255) | Oturum basligi (ilk mesajdan otomatik olusturulur) |
| model | VARCHAR(100) | Kullanilan LLM modeli |
| created_at | TIMESTAMP | Olusturulma zamani |
| updated_at | TIMESTAMP | Son guncelleme zamani |

### Messages Tablosu

| Sutun | Tip | Aciklama |
|-------|-----|----------|
| id | UUID | Primary key |
| session_id | UUID | Foreign key -> sessions.id |
| role | VARCHAR(20) | "user" veya "assistant" |
| content | TEXT | Mesaj icerigi |
| created_at | TIMESTAMP | Mesaj zamani |

## API Endpointleri

### Session Endpointleri

| Endpoint | Method | Aciklama |
|----------|--------|----------|
| `/api/sessions` | GET | Tum oturumlari listele |
| `/api/sessions` | POST | Yeni oturum olustur |
| `/api/sessions/{id}` | GET | Oturum detayi + mesajlar |
| `/api/sessions/{id}` | DELETE | Oturumu sil |
| `/api/sessions/{id}/title` | PATCH | Oturum basligini guncelle |

### Chat Endpoint Degisikligi

`POST /api/chat` artik opsiyonel `session_id` parametresi kabul eder:

```json
{
    "message": "Merhaba",
    "model": "qwen2.5:0.5b",
    "session_id": "uuid-string"  // Opsiyonel
}
```

Session ID verildiginde:
1. Kullanici mesaji veritabanina kaydedilir
2. Son 10 mesaj LLM'e context olarak gonderilir
3. LLM yaniti veritabanina kaydedilir

Session ID verilmediginde:
- Chat normaldeki gibi calisir (session'siz)
- Graceful degradation - DB olmadan da calisir

## Frontend Degisiklikleri

### Yeni UI Elemanlari

1. **Sidebar** - Sol tarafta session listesi
2. **Yeni Sohbet Butonu** (+) - Yeni oturum olusturur
3. **Session Listesi** - Gecmis oturumlari gosterir
4. **Silme Butonu** (x) - Oturumu siler
5. **DB Durumu** - Veritabani baglanti durumu

### LocalStorage

- `currentSessionId`: Aktif session ID'si saklanir
- Sayfa yenilendiginde son oturum otomatik yuklenir

## Testler

Testleri calistirmak icin:

```bash
cd pi_server
pip install pytest pytest-asyncio aiosqlite
python -m pytest tests/ -v
```

Test kategorileri:
- `TestGenerateTitle` - Baslik uretme fonksiyonu
- `TestSessionCRUD` - Session CRUD operasyonlari
- `TestMessageCRUD` - Mesaj CRUD operasyonlari
- `TestSessionModel` - Session model metodlari
- `TestMessageModel` - Message model metodlari

## Graceful Degradation

Sistem veritabani olmadan da calisir:
- DB baglanamezse, chat session'siz olarak devam eder
- UI'da "DB: Offline" gosterilir
- Session listesi "DB offline" mesaji gosterir
- Mesajlar sadece tarayici DOM'unda tutulur (sayfa yenilenince kaybolur)

## Dosya Yapisi

```
pi_server/
├── database/
│   ├── __init__.py      # Module exports
│   ├── connection.py    # Async DB baglantisi
│   ├── models.py        # SQLAlchemy modelleri
│   └── crud.py          # CRUD operasyonlari
├── tests/
│   ├── __init__.py
│   ├── conftest.py      # Test fixtures
│   └── test_crud.py     # CRUD testleri
├── init_db.py           # DB kurulum scripti
└── main.py              # FastAPI + session endpoints
```

## Troubleshooting

### PostgreSQL Baglanti Hatasi

```
Database connection failed: ...
Running without session persistence
```

Kontrol edin:
1. PostgreSQL servisi calisiyor mu: `sudo systemctl status postgresql`
2. Kullanici ve veritabani olusturuldu mu
3. `.env` dosyasindaki `DATABASE_URL` dogru mu

### Tablolar Olusturulamadi

```bash
# Tablolari sifirla ve tekrar olustur
cd pi_server
python init_db.py --drop  # DİKKAT: Tum verileri siler!
python init_db.py
```

### Test Hatalari

SQLite async driver eksikse:
```bash
pip install aiosqlite
```

## Gelecek Gelistirmeler

- [ ] Kullanici kimlik dogrulama (multi-user)
- [ ] Session arama/filtreleme
- [ ] Mesaj duzenleme/silme
- [ ] Export (JSON/Markdown)
- [ ] LLM ile akilli baslik uretme
