# STOKITO 2.0 - Akıllı Stok ve Tedarik Asistanı (SWE307)

## Mimari ve Tasarım Desenleri
- **Katmanlı Mimari:** Sunum (`web/`, `api/`), İş Mantığı (`services/`, `domain/`) ve Veri Erişimi (`repositories/`).
- **Observer Deseni:** `LowStockObserver` ile satış sonrası kritik limit altına düşen ürünler için otomatik uyarı üretimi.
- **Strategy Deseni:** `TargetGapStrategy` ve `MovingAverageDemandStrategy` ile kurala/talebe dayalı yeniden sipariş önerisi.
- **Repository Deseni:** `MySQL*Repository` ve test/demo için `Memory*Repository` soyutlaması.
- **Durum Makinesi:** `DRAFT -> SENT -> PARTIAL -> RECEIVED / CANCELLED`.

## Kurulum ve Çalıştırma
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# MySQL kullanmak için schema.sql dosyasını çalıştırıp app.py içinde use_memory=False yapın:
mysql -u root -p < schema.sql

python app.py
```

## Testleri Çalıştırma
```bash
pytest -v
```
