# Replay-Man — Yahoo Veri İndirme Sistemi

Araştırma/replay tasarım kaynakları, sürümlü kitap kataloğu ve kavram haritası [`research/library/README.md`](research/library/README.md) altında tutulur.

BIST odaklı replay/araştırma havuzu için **tek Python komutuyla çalışan**, beklemeli, yeniden denemeli ve kaldığı yerden devam eden veri indirici.

Bu sürümün kapsamı:

- `data/universe.csv` içindeki **125 etkin varlık**: 100 BIST 100 hissesi, 10 BIST endeksi, 6 küresel endeks/gösterge, 2 döviz, 5 maden vadeli, 2 petrol vadeli.
- Varsayılan geçmiş: **1 yıl**.
- Varsayılan periyotlar: **1 saat (`1h`) + 1 gün (`1d`)**.
- Saatlik veriden **2s / 4s / türetilmiş günlük** üretimi.
- SQLite görev kuyruğu, disk önbelleği, CSV fiyat çıktıları ve raporlar.

> Bu bir canlı alım-satım sistemi değildir. Yahoo/yfinance araştırma amaçlıdır; veri uygunluğu sembol bazında değişebilir. `yfinance`, Yahoo ile bağlantılı/resmî olarak onaylı bir ürün değildir ve Yahoo kullanım koşullarına uyulmalıdır.

---

## Hızlı kurulum

Python **3.11+** önerilir.

### Windows

PowerShell veya CMD içinde proje klasöründe:

```bat
python -m venv .venv
.venv\Scripts\python.exe run.py --install
.venv\Scripts\python.exe run.py --check
.venv\Scripts\python.exe run.py --limit 3 --interval 1d
.venv\Scripts\python.exe run.py
```

### macOS / Linux

```bash
python3 -m venv .venv
.venv/bin/python run.py --install
.venv/bin/python run.py --check
.venv/bin/python run.py --limit 3 --interval 1d
.venv/bin/python run.py
```

### Android / Termux

Termux'ta Google Play'deki eski paketi değil, **F-Droid veya GitHub sürümünü** kullanın. Ayrıntılı, kopyala-yapıştır kurulum ve çalıştırma adımları için [`TERMUX.md`](TERMUX.md) dosyasına bakın. Önerilen sıra: önce günlük üç sembollük test, sonra saatlik test, en son tam havuzdur.

Sanal ortam oluşturmadan da kurabilirsiniz:

```bash
python run.py --install
python run.py
```

İlk gerçek uygunluk testi için önerilen sekiz sembol:

```text
ASELS,THYAO,XU100,TRY=X,^GSPC,DX-Y.NYB,GC=F,BZ=F
```

Bu test canlı ağ erişimi gerektirir ve **henüz yapılmadı**. Tam havuzdan ayrı `--config` dosyasında `cache_dir`, `output_dir`, `derived_dir`, `report_dir`, `state_path`, `lock_path` ve `log_dir` yollarını izole edin; göreli yollar depo köküne göre çözülür. Önce yalnızca `1d`, düşük `--max-requests` bütçesiyle; günlük sonuçlar uygunsa aynı izole ortamda `1h` denenmelidir. Örnek seçimi ağa çıkmadan doğrulamak için:

```bash
python run.py --check --symbols 'ASELS,THYAO,XU100,TRY=X,^GSPC,DX-Y.NYB,GC=F,BZ=F' --interval 1d
```

E03–E12 veri sözleşmesi denetimi (`tools/audit_data_contract`) kapatıldı; ancak E09 (veri günceliği) açık sınırı ve canlı uygunluk kontrolleri tamamlanmadan tam havuzu "canlıya yakın" veya onaylanmış kabul etmeyin. `python run.py` tüm etkin varlıkların indirmesini başlatır; yukarıdaki kurulum örneği bir veri kalitesi onayı değildir.

---

## Komutlar

```bash
python run.py --install        # bağımlılıkları kur
python run.py --check          # ağa çıkmadan katalog/ayar/görev planını doğrula
python run.py                  # tüm etkin varlıkları indir/sürdür
python run.py --status         # son rapor özetini göster
```

Seçici indirme:

```bash
python run.py --symbols ASELS,THYAO,XU100
python run.py --symbols GC=F,BZ=F,TRY=X
python run.py --limit 10
python run.py --interval 1h
python run.py --interval 1d
```

Yeniden deneme ve devam:

```bash
python run.py                  # tamamlanan görevleri atlar, bekleyenleri sürdürür
python run.py --retry-failed   # geçici/hız sınırı kaynaklı başarısız görevleri yeniden kuyruğa al
python run.py --max-requests 50
```

Kilit dosyası kaldıysa ve **başka indirici çalışmadığından eminseniz**:

```bash
python run.py --force-unlock
```

---

## Çıktılar

Varlıklar fiziksel olarak altı gruba ayrılır: `bist_equities` (100), `bist_indices` (10), `global_indices` (6), `fx` (2), `metals` (5), `energy` (2). Böylece hisse, endeks, döviz ve emtia serileri birbirine karışmaz.

| Yol | İçerik |
|---|---|
| `data/ohlcv/<group>/<asset_id>/<series_id>/series.json` | Enstrüman ve fiyat politikası manifesti |
| `data/ohlcv/index.csv` | Tüm varlık/periyot dosyalarının satır, tarih, SHA-256 ve kalite indeksi |
| `data/ohlcv/<group>/<asset_id>/<series_id>/bars/1h.csv` | Saatlik OHLCV + temettü/bölünme kolonları |
| `data/ohlcv/<group>/<asset_id>/<series_id>/bars/2h.csv` | 1s veriden matematiksel olarak türetilmiş 2s |
| `data/ohlcv/<group>/<asset_id>/<series_id>/bars/4h.csv` | 1s veriden matematiksel olarak türetilmiş 4s |
| `data/ohlcv/<group>/<asset_id>/<series_id>/bars/1d.csv` | Sağlayıcının native günlük OHLCV serisi |
| `data/ohlcv/<group>/<asset_id>/<series_id>/quality/1d_from_1h.csv` | Yalnızca kalite kontrolü için 1s'den günlük |
| `data/ohlcv/<group>/<asset_id>/<series_id>/quality/daily_comparison.csv` | Native günlük/türetilmiş günlük karşılaştırması |
| `data/reports/latest.md` | İnsan-okunur son rapor |
| `data/reports/summary.json` | Makine-okunur özet |
| `data/reports/tasks.csv` | Seçili varlık/seri/periyot görevleri, deneme sayıları, sonraki deneme zamanları |
| `data/reports/errors.csv` | Seçili kapsamdaki hatalı/başarısız görevler |
| `data/reports/coverage.csv` | Seçili varlık/seri/periyot kapsama özeti |
| `data/state.sqlite3` | Görev kuyruğu ve kaldığı yerden devam durumu |
| `data/cache/` | Yahoo yanıt önbelleği |
| `logs/replayman.log` | Çalıştırma günlüğü |

CSV fiyat kolonları:

```text
ts_utc, session_date, open, high, low, close, adj_close, volume,
dividends, stock_splits, capital_gains,
asset_id, series_id, symbol, interval, currency, source,
auto_adjust, back_adjust, repair, adj_close_source, exchange_timezone,
timestamp_basis, session_date_basis, fetched_at
```

Varsayılan olarak `auto_adjust=false`: ham OHLC korunur, sağlayıcının verdiği `adj_close` ayrı tutulur. Sağlayıcı `adj_close` vermezse veya NaN/sonsuz değer verirse `close` kopyalanmaz; değer boş kalır ve `adj_close_source=missing` yazılır. Sağlayıcının ilettiği sembol/para birimi/enstrüman türü uyuşmazlığı reddedilir; eksik metadata doğrulanmış sayılmaz. `POINTS` katalog biriminin para birimi/birim anlamı ayrıca doğrulanacaktır. Naive timestamp ancak sağlayıcı borsa zaman dilimi varsa yorumlanır; yoksa reddedilir.

`series_id`; sembol, varlık sınıfı, katalog para birimi ve fiyat politikasının SHA-256 kimliğidir. Sembol veya `auto_adjust/back_adjust/repair/keepna/actions/prepost` değişirse yeni dizin ve yeni görev kuyruğu oluşur; eski seri silinmez. Seri kimliği olmayan eski SQLite görevleri `tasks_legacy_v1` tablosunda korunur ve yeni seriye otomatik `complete` olarak taşınmaz. Eski `/data/ohlcv/<group>/<asset_id>/1h.csv` düzenindeki dosyalar da yerinde bırakılır; yeni düzen sürümlü dizindir.

`--symbols`, `--limit`, `--interval` ve `--retry-failed` yalnızca seçili varlık/seri/periyot görevlerini etkiler. `task_counts` seçili koşuyu, `queue_task_counts` tüm veritabanını gösterir. `coverage.csv` yalnızca seçili kapsamı içerir; `task_rows` görev satırları toplamıdır, benzersiz fiziksel CSV satır sayısı değildir.

**Veri sözleşmesi denetimi (E03–E12):** `python -m tools.audit_data_contract` çalıştırılabilir; sonuçlar `data/ohlcv/data_contract_audit.json` ve `research/specs/data-contract.md`. E03–E08, E10–E12 denetim kapatıldı: seans penceresi (09:30–17:30 damgalı 9 saat, öğle arası yok), yarım günler (4 bar: 19 Mar / 26 May / 28 Eki 2026; 7 bar: 20 Nis), 2s/4s son barın `partial=true` bilinçli korunması, günlük karşılaştırmada OHLC + eksik gün + split uyarlaması, scope bazlı kuyruk yalıtımı, `access_denied` için kalıcı `access_blocked_until` kaydı ve atomik rapor yazımı. **E09 (veri günceliği) açık sınır:** son bar 13 Kasım 2026; bu sandbox canlı Yahoo indirmesi yapamaz, bu yüzden veri yaşı sabittir. E09/E10 önceki oturumda tanımı korunmayan maddeler olduğu için veri günceliğine ve vadeli rollover'a atandı.

---

## Bekleme, yeniden deneme ve bot korumasına saygı

Sistem **engeli aşmaya çalışmaz**; istekleri sınırlar ve erişim engeliğinde durur.

Varsayılan korumalar:

- Tek iş parçacığı / sıralı indirme.
- Mantıksal yfinance veri çağrıları arasında en az **1 sn + 0–0,5 sn jitter**; her **10 veri çağrısından sonra 15 sn ara** (10. çağrı ile 11. çağrı arasında). Sayaç yeniden başlatma sonrasında da korunur. yfinance'ın kendi cookie/crumb alt çağrıları ayrı ayrı sayılmaz; ağ oturumu yfinance'a bırakılır.
- Saatlik veri çağrısı bütçesi: **1500 çağrı/saat**; bu sınır dolarsa boşluk açılana kadar beklenir.
- Çalıştırma başına veri çağrısı bütçesi: **2500 çağrı**.
- İstek başına zaman aşımı: **en fazla 15 sn** (bağlantı/okuma zaman aşımları, toplam işlem süresi garantisi değildir).
- Geçici hatalarda üstel yeniden deneme: **10 sn → 20 sn → … → en fazla 120 sn**; diğer hazır görevler önce işlenebilir.
- Görev başına en fazla **3 ağ denemesi**.
- HTTP **429**: gerçek HTTP yanıtı alındığında rapor sunucu, uç türü (cookie/crumb/chart) ve okunabilen `Retry-After` bilgisini gösterir; query/cookie/yanıt gövdesi kaydedilmez. yfinance yalnızca hız sınırı istisnası bildirirse HTTP kodu doğrulanmış sayılmaz. İlk hız sınırı bildiriminde işlem beklemede tutulmaz, `blocked` durumuyla durur. `Retry-After` ve en az **30 dk cooldown** kaydedilir; süre dolmadan yeniden çalıştırmak istek göndermeden durur. Süre dolunca komutu tekrar çalıştırın. Eski `rate_limit_strike_limit` ayarı geriye dönük yüklenebilir ama artık kullanılmaz.
- HTTP **401/403**: mevcut çalıştırma erişim reddedildi olarak durdurulur; CAPTCHA/proxy/kimlik taklidi denenmez. Yeni çalıştırmalar arası kalıcı erişim engeli henüz yoktur (E08); reddedilme sonrası tekrar zorlamayın.
- Art arda **6 geçici hata**: devre kesici açılır.
- Aynı anda ikinci indiriciyi engelleyen atomik (`O_EXCL`) kilit dosyası. Yine de iki indirici başlatmayın.
- Atomik CSV yazımı ve SQLite görev durumu.
- Tamamlanan görevler tekrar indirilmez; disk önbelleği kullanılır. Önbellek veri/metadata çifti SHA-256 ile doğrulanır; yarım veya karışmış çift ağdan yeniden alınır. Pickle dosyaları yalnızca güvenilir yerel dosya olmalıdır; dışarıdan alınan önbelleği yüklemeyin.

Ayarlar: `config/settings.json`.

Örnek daha yavaş profil:

```json
{
  "min_request_interval_seconds": 10,
  "jitter_seconds": 3,
  "max_requests_per_hour": 120,
  "max_requests_per_run": 500
}
```

Bu değerler erişim garantisi vermez. Yahoo hız sınırı/erişim politikası değiştirirse sistem raporlayıp durabilir.

---

## Zaman dilimi ve türetme mantığı

- Saatlik istekler 55 günlük parçalara bölünür.
- Günlük veri ayrı çekilir.
- BIST için 2s/4s türetimi `Europe/Istanbul` işlem günü içinde sıralanan saatlik barların matematiksel parçalarıyla yapılır:
  - 2s: ardışık ikişer 1s bar; 4s: ardışık dörder 1s bar.
  - Yahoo'nun 09:30 damgalı ilk BIST barı dahil hiçbir kaynak bar sabit saat veya öğle arası varsayımıyla düşürülmez.
  - Gün sonundaki 2/4 bara tamamlanmayan kısa parça korunur ve `complete=false` işaretlenir.
  - `open=ilk`, `high=max`, `low=min`, `close=son`; hacim kaynak barların toplamıdır. Hacmin native günlük Yahoo hacmiyle eşleşmesi beklenmez.
  - `complete` bar sayısını doğrular; resmî seans takvimi/yarım gün doğrulaması ayrıca gereklidir (E03/E04).
- BIST olmayan varlıklarda UTC tabanlı genel birleştirme kullanılır; bu, doğrulanmış borsa işlem günü değildir.
- Türetilmiş günlük ile native günlük `daily_comparison.csv` içinde karşılaştırılır. Şimdilik yalnızca ortak günlerde close/hacim karşılaştırılır; eksik günler ve OHLC farkları için E06 açıktır. Bu rapor tam doğrulama yerine geçmez.

Önemli: **Günlük veriden saatlik/dakikalık veri üretilmez.** Bu sürüm dakikalık veri indirmez.

---

## Katalog ve sembol ekleri

Katalog: `data/universe.csv`.

Yahoo sembolleri otomatik uydurulmaz; katalogdaki `yahoo_symbol` aynen kullanılır. Örnekler:

- BIST hisse/endeks: `ASELS.IS`, `XU100.IS`, `XBANK.IS`
- USD/TRY: `TRY=X`
- EUR/TRY: `EURTRY=X`
- DXY: `DX-Y.NYB`
- Altın vadeli: `GC=F`
- Brent: `BZ=F`
- WTI: `CL=F`
- S&P 500: `^GSPC`
- VIX: `^VIX`

BIST 100 listesi 13 Kasım 2026 tarihli ikincil kaynak anlık listesidir; resmî dönemsel üyelik listesi değildir. Endeks üyeleri zamanla değişebilir. Vadeli emtialar sürekli kontrat/rollover etkisi taşıyabilir; spot/gram altınla aynı seri değildir.

---

## Tam veri denetimi ve testler

Tüm 125 varlığın 500 ana OHLCV dosyasını; şema, zaman sırası, tekrar, OHLC matematiği ve 1s→2s/4s yeniden üretim eşitliği açısından denetlemek için:

```bash
python -m tools.audit_ohlcv
python -m tools.audit_data_contract   # E03–E12 veri sözleşmesi denetimi
```

Sonuçlar `data/ohlcv/audit_summary.json` ve `audit_findings.csv` dosyalarına yazılır. Sözleşme denetimi `data/ohlcv/data_contract_audit.json` ve `research/specs/data-contract.md` üretir. Yazılım testleri:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Testler ağa çıkmaz. Katalog, ayarlar, OHLC doğrulama, mevcut BIST seans varsayımı, SQLite retry/resume, istek bütçesi, cooldown, 401/403/429 davranışı ve önbellek kontrol edilir. Gerçek yfinance akışı sahte HTTP yanıtlarıyla ayrıca sınanır; canlı Yahoo bağlantısı ve Termux uyumluluğu kanıtlanmış değildir. E01/E02/E07 için seçili kuyruk izolasyonu, sembol/politika seri ayrımı, sürümlü türetim, eski görevlerin korunması ve metadata regresyonları da vardır. Bu testler canlı Yahoo uygunluğunu veya henüz doğrulanmamış seans takvimini kanıtlamaz.

---

## Sık durumlar

### `limited`

Çalıştırma istek bütçesi doldu. İlerleme kaydedildi. Aynı komutu tekrar çalıştırın:

```bash
python run.py
```

### `blocked`

Yahoo 401/403 veya 429 döndürdü. Raporu inceleyin:

```bash
python run.py --status
cat data/reports/latest.md
```

Cooldown süresi dolmadan tekrar zorlamayın. Gerekirse `config/settings.json` içinde bekleme sürelerini artırın.

### `completed_with_errors`

Bazı görevler indirildi, bazıları kalıcı/veri yok hatası aldı. `data/reports/errors.csv` ve `coverage.csv` dosyalarına bakın. Yahoo’da sembol/periyot mevcut olmayabilir.

### `incomplete`

Yeniden deneme hakkı olan görevler kaldı. Tekrar çalıştırın veya geçici hatalar için:

```bash
python run.py --retry-failed
```

---

## Bu sürümde olmayanlar

- Dakikalık veri arşivi.
- Supabase senkronizasyonu.
- Canlı replay arayüzü.
- Otomatik strateji keşfi/backtest.
- CAPTCHA çözme, proxy rotasyonu veya cihaz kimliği taklidi.

Sonraki veri katmanı adımı: E09 kapsamında canlı uygunluk testi (bu sandbox'ta yapılamadı) ve veri güncellemesi. Sözleşme denetimi: `python -m tools.audit_data_contract`. Replay/strateji motoru bu paketin kapsamında değildir ve ayrıca kullanıcı onayı gerektirir.
