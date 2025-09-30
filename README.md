# Asenkron Telegram & Discord Paylaşım Orkestrasyonu

Bu depo, tek bir kampanya içeriğini aynı anda Telegram ve Discord üzerinde paylaşmak
üzere tasarlanmış modüler ve asenkron bir iş akışını barındırır. İş akışı,
"Orkestra" adlı hafif orkestratör sayesinde görevler arası bağımlılıkları çözer
ve paylaşımlar için tekrar kullanılabilir adımlar sunar.

## Özellikler

- ✅ `asyncio` tabanlı asenkron mimari
- ✅ Telegram Bot API ve Discord Webhook desteği
- ✅ Ortak görsel + caption üretimi ve platformlara dağıtımı
- ✅ Kuru çalışma (dry-run) modu ile güvenli test imkânı

## Kurulum

> Projeyi çalıştırmadan önce Python 3.11+ sürümünü kullanmanızı öneririz.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows için .venv\Scripts\activate
pip install -r requirements.txt
```

## Çalıştırma

Çevre değişkenlerini ayarlayın:

```bash
export TELEGRAM_BOT_TOKEN="bot-token"
export TELEGRAM_CHAT_ID="chat-id"
export DISCORD_WEBHOOK_URL="https://discord.com/api/webhooks/..."
```

> Eğer bu değişkenler tanımlanmazsa uygulama otomatik olarak `dry-run`
> moduna geçer ve gerçek istek göndermek yerine beklenen çıktıyı simüle eder.

Ardından örnek iş akışını başlatın:

```bash
python -m src.main
```

Komut, örnek görsel dosyasını (`assets/demo.png`) üretir ve caption'ı işler.
Dry-run modunda sonuçlar terminale yazdırılır. Gerçek kimlik bilgileri
sağlandığında görsel ve caption hem Telegram hem de Discord'a gönderilir.

## Modüller

- `src/orchestration/orchestrator.py`: Görev tanımı ve bağımlılık yönetimini yapan orkestratör.
- `src/social/telegram.py`: Telegram Bot API için asenkron istemci yardımcıları.
- `src/social/discord.py`: Discord webhook gönderimleri için asenkron istemci yardımcıları.
- `src/tasks/social_tasks.py`: Görsel yükleme, caption hazırlama ve platformlara gönderim görevleri.
- `src/main.py`: Örnek kampanya iş akışını oluşturan giriş noktası.

## Özelleştirme

Caption şablonu `CaptionContext` üzerinden yönetilir. `format` uyumlu
place-holder'lar kullanarak dinamik içerik üretebilirsiniz. Örneğin:

```python
caption = CaptionContext(
    template="🎉 {event} başlıyor! {date} tarihinde görüşmek üzere.",
    variables={"event": "Topluluk Buluşması", "date": "15 Mart"},
)
```

## Lisans

Bu depo MIT lisansı ile lisanslanmıştır.
