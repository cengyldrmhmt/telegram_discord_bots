# Asenkron Excel Orkestrasyonu

Bu depo, `openpyxl` kütüphanesini kullanarak Excel dosyaları üzerinde çalışan, modüler ve asenkron bir iş akışı örneği sunar. İş akışı "Orkestra" adlı hafif bir orkestratör ile yönetilir ve farklı görevler (`load_workbook`, `read_cells`, `write_cells`, `save_workbook`) arasında bağımlılık ilişkilerini tanımlar.

## Özellikler

- ✅ `asyncio` tabanlı asenkron mimari
- ✅ `openpyxl` ile Excel dosyası okuma, yazma ve kaydetme
- ✅ Modüler görev tanımları ve yeniden kullanılabilir orkestratör
- ✅ Örnek uçtan uca senaryo (`src/main.py`)

## Kurulum

> Projeyi çalıştırmadan önce Python 3.11+ sürümünü kullanmanızı öneririz.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows için .venv\\Scripts\\activate
pip install -r requirements.txt
```

## Kullanım

Örnek iş akışını çalıştırmak için aşağıdaki komutu kullanın:

```bash
python -m src.main
```

Komut çalıştığında `data/demo.xlsx` dosyası oluşturulur, örnek veriler yazılır ve aynı dosyadan okumalar yapılarak çıktı olarak yazdırılır.

## Modüller

- `src/orchestration/orchestrator.py`: Orkestra sınıfı ve görev tanımı yardımcıları.
- `src/excel/workbook.py`: Excel dosyalarıyla etkileşim kuran asenkron yardımcı sınıflar.
- `src/tasks/excel_tasks.py`: Excel odaklı görevleri orkestratöre kaydeden modül.
- `src/main.py`: İş akışının nasıl kurulup çalıştırılacağını gösteren örnek giriş noktası.

## Geliştirme

Yeni görevler oluşturmak için `Orkestra.task` dekoratörünü kullanabilir ve görevler arası bağımlılıkları tanımlayabilirsiniz. Görevler, ortak verileri paylaşmak için `context.shared` sözlüğünü kullanır.

```python
@orchestrator.task("my_task", dependencies=("load_workbook",))
async def my_task(context):
    manager = context.shared["workbook_manager"]
    # ...
```

## Lisans

Bu depo MIT lisansı ile lisanslanmıştır.
