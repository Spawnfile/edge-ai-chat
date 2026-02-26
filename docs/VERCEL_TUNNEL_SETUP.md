# Vercel ↔ Local Server Tunnel Setup

Vercel üzerinde deploy edilmiş bir frontend sitesinin, yerel ağdaki Pi & Jetson altyapısıyla güvenli iletişim kurması için tunnel mimarisi.

## Mevcut Mimari

```
Browser → Pi (FastAPI :8080) → Jetson (Flask :8000) → Ollama (:11434)
```

Tüm cihazlar aynı yerel ağda. Dışarıdan erişim yok.

## Hedef Mimari

```
Kullanıcı Tarayıcısı
    │ HTTPS
    ▼
Vercel (frontend)
    │ HTTPS
    ▼
ngrok edge sunucusu
    │ TLS tünel (şifreli)
    ▼
Pi üzerinde ngrok agent
    │ HTTP (localhost)
    ▼
Pi (FastAPI :8080)
    │ HTTP (yerel ağ)
    ▼
Jetson (Flask :8000) → Ollama
```

Vercel sitesi, ngrok üzerinden Pi'deki FastAPI sunucusuna istek atar. Pi zaten mevcut mimaride Jetson'a proxy yapar — bu kısım değişmez.

## Güvenlik Analizi

### Şifreli katmanlar

| Bağlantı | Protokol | Durum |
|-----------|----------|-------|
| Tarayıcı → Vercel | HTTPS | Güvenli |
| Vercel → ngrok edge | HTTPS | Güvenli |
| ngrok edge → Pi (ngrok agent) | TLS tünel | Güvenli |
| Pi → Jetson (yerel ağ) | HTTP | Yerel ağda, kabul edilebilir |

### Bilinen riskler

| Risk | Seviye | Açıklama |
|------|--------|----------|
| ngrok TLS termination | Orta | ngrok edge sunucusunda TLS çözülür, ngrok trafiği teknik olarak görebilir. Tüm reverse proxy/CDN servisleri için geçerli (Cloudflare dahil). |
| ngrok URL keşfi | Düşük | Rastgele subdomain tahmin edilebilir değil, ama URL sızarsa yetkisiz erişim olabilir. API key ile çözülür. |
| ngrok servis kesintisi | Düşük | Ücretsiz plan SLA garantisi vermez. Hobby proje için kabul edilebilir. |
| Yerel ağ dinleme | Düşük | Pi↔Jetson arası HTTP ama yerel ağda. Güvenilir ortam varsayılır. |

### Mitigasyon: API key authentication

ngrok URL'ini biri bulsa bile, API key olmadan sunucuya erişemez.

Pi sunucusunda gelen istekleri doğrula:

```python
# pi_server/main.py — middleware örneği
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

class APIKeyMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        # Yerel ağdan gelen istekleri muaf tut (mevcut chat UI için)
        if request.client.host in ("127.0.0.1", "::1"):
            return await call_next(request)
        # Dışarıdan gelen isteklerde API key kontrol et
        api_key = request.headers.get("x-api-key")
        if api_key != os.getenv("TUNNEL_API_KEY"):
            return JSONResponse({"error": "Unauthorized"}, status_code=401)
        return await call_next(request)
```

Vercel sitesinden istek atarken:

```javascript
const res = await fetch(process.env.NEXT_PUBLIC_API_URL + '/api/chat', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'x-api-key': process.env.API_KEY,           // server-side env var
    'ngrok-skip-browser-warning': 'true'
  },
  body: JSON.stringify({ message, model })
});
```

## Kurulum Adımları

### 1. ngrok kurulumu (Pi üzerinde)

```bash
# ARM64 (Pi 4/5)
curl -s https://ngrok-agent.s3.amazonaws.com/ngrok.asc | \
  sudo tee /etc/apt/trusted.gpg.d/ngrok.asc >/dev/null && \
  echo "deb https://ngrok-agent.s3.amazonaws.com buster main" | \
  sudo tee /etc/apt/sources.list.d/ngrok.list && \
  sudo apt update && sudo apt install ngrok
```

### 2. ngrok hesabı ve auth token

1. [dashboard.ngrok.com/signup](https://dashboard.ngrok.com/signup) adresinden ücretsiz hesap aç
2. Dashboard'dan auth token'ı kopyala
3. Pi üzerinde kaydet:

```bash
ngrok config add-authtoken <TOKEN>
```

### 3. Ortam değişkenleri

Pi'deki `.env` dosyasına ekle:

```bash
# Tunnel
TUNNEL_API_KEY=<rastgele-güçlü-bir-key-üret>
```

Vercel dashboard'unda (Settings → Environment Variables):

```
NEXT_PUBLIC_API_URL=https://<ngrok-subdomain>.ngrok-free.app
API_KEY=<aynı-TUNNEL_API_KEY-değeri>
```

### 4. ngrok'u başlat

```bash
# Pi üzerinde, FastAPI sunucusu çalışırken
ngrok http 8080
```

Çıktıdaki `Forwarding` URL'ini not et ve Vercel env var'ını güncelle.

### 5. Doğrulama

```bash
# Tunnel çalışıyor mu?
curl -H "x-api-key: <KEY>" -H "ngrok-skip-browser-warning: true" \
  https://<subdomain>.ngrok-free.app/api/health/pi

# Jetson'a proxy çalışıyor mu?
curl -H "x-api-key: <KEY>" -H "ngrok-skip-browser-warning: true" \
  https://<subdomain>.ngrok-free.app/api/health/jetson
```

## Kısıtlamalar (ngrok ücretsiz plan)

- Her başlatmada **yeni rastgele URL** atanır — Vercel env var'ını güncelle
- Ayda **20.000 istek** limiti
- **1 eşzamanlı tunnel**
- Tarayıcıdan doğrudan erişimde uyarı sayfası gösterir (`ngrok-skip-browser-warning` header'ı ile bypass edilir)

## Başlatma Sırası (güncellenmiş)

```bash
# 1. Jetson: Ollama
ollama serve

# 2. Jetson: Flask sunucu
./scripts/start_jetson.sh

# 3. Pi: FastAPI sunucu
./scripts/start_pi.sh

# 4. Pi: ngrok tunnel
ngrok http 8080
# → Vercel env var'ını güncelle (URL değiştiyse)
```
