# Replay-Man — İyileştirme Uygulama Raporu (17.12.2026)

**Kaynak ayrımı.** Raporda üç tür bilgi ayrı tutulur:
**〔K〕** kod/veri üzerinde bu turda çalıştırılarak doğrulandı (komut çıktısı veya üretilen dosya),
**〔S〕** sizin aktardığınız bilgi/karar, **〔Ö〕** benim önerim veya yorumum.
Ölçülen hiçbir sayı "yatırım başarısı" iddiası değildir; testlerin geçmesi veri doğruluğu kanıtı sayılmaz.

Bu turda yapılan iş: önceki inceleme raporundaki bulguları **tekrar doğrulamak**, eksik
kalan ölçümleri yapmak, kapsam/katalog/çalıştırma kaydı altyapısını **kurmak ve çalıştırmak**,
eski sonuçların **değişmediğini kanıtlamak**. Hiçbir eski rapor, ölçüm paketi, veri dosyası
veya etiket silinmedi/değiştirilmedi; veri indirilmedi, satın alınmadı, dış servise
gönderilmedi.

---

## 1. Yönetici özeti

- **Eski sonuçlar korundu.** 1.639 dosyalık baseline manifestinde değişen tek şey, bu turda
  bilerek dokunulan **11 kod dosyası**; `data/ohlcv`, `research/measurements`,
  `research/experiments`, `research/knowledge`, `research/library`, `config` altında
  **tek bir bayt değişmedi** 〔K〕.
- **Eşdeğerlik kanıtı üretildi.** `cilt2-single-candles` tam evrende yeniden çalıştırıldı:
  `summary.json`, `event_study.csv`, `inventory.csv` **SHA-256 düzeyinde birebir aynı**;
  `attempts` çalışması yalnız ASELS kapsamında koşturuldu ve sonuç, eski evren özetindeki
  ASELS satırlarının **16/16 satırında sıfır farkla** aynı çıktı 〔K〕.
- **Tek sembol / seçili sembol / tam evren artık aynı kod üzerinden** çalışıyor
  (`replayman.scope` + `tools/study.py`); her çalıştırma `run.json` içinde sembol, evren,
  dönem, veri sürümü ve çıktı hash'lerini yazıyor 〔K〕.
- **İlk saatlik bar hacmi bulgusu doğrulandı ve etkisi ölçüldü.** 100 hissede 223.993
  saatlik barın 24.760'ı 0 hacimli; seansların **%98,51'inde** ilk bar 0. Bu barların
  24.735'inde high≠low, yani bar "işlem yok" görüntüsü vermiyor. Hacim ailesindeki
  olayların sıfır hacimli barda tetiklenme oranı: `vwap_cross_up` **%24,4**,
  `low_volume_progress_loss` **%19,5**, `poc_cross_up` **%18,8**, `avwap_cross_up` **%17,9**.
  En kritik nokta: mevcut tanım 0 hacmi **"düşük hacim"** sayıyor — bu bir yapay olay
  kaynağı 〔K〕〔Ö〕. Eski sonuç değiştirilmedi; yeni adlandırılmış varyant eklendi.
- **Önceki turun iki sayısı düzeltildi:** kısa seans **tek gün değil dört gün**
  (2026-03-19, 04-20, 05-26, 10-28; modal seans 9 bar, sanıldığı gibi 8 değil) ve karar
  etiketi sayısı **43** (önceki taramada 42) 〔K〕.
- **Katalog kuruldu:** 32 paket, 7 aile, 43 korunmuş eski etiket + 10 standart terim önerisi
  (11 birebir, 13 yakın, 19 incelemede; 7 etiketin anlamca karşılığı yok) 〔K〕.
- **Giriş modeli ayrımı uygulandı:** eski `signal_close` korunur, yeni `next_open`
  adlandırılmış model eklendi; 10 sembolde 21.426 olayla karşılaştırıldı. 1d/5 bar:
  medyan yönlü getiri `next_open` +%0,24, `signal_close` −%0,14; olumlu oran
  %49,6 vs %50,5. Fark küçük ama **sistematik değil** — bu yüzden eski yöntem
  "doğru yöntem" ilan edilmedi 〔K〕.
- **Harmonik/OBO yok.** AB=CD, Gartley, Bat ve OBO dedektörü kodda gerçekten yok;
  isim benzerliği taşıyan `formation_events` yalnız ikili tepe/dip üretir 〔K〕.
- **AŞAMA 6 belgeleri depoda yok** ("Replay genişletilmiş araştırma planı", "BIST teknik
  araştırması"). İçerik uydurulmadı; durum yeniden belirtildi 〔K〕〔S〕.
- **Testler:** 112 test geçiyor (13'ü yeni dosyada); kapsam, katalog, hacim
  ayrımı, giriş modeli, bilinmeyen sürüm ve baseline koruması dâhil 〔K〕.

---

## 2. Başlangıç durumu

〔K〕 Bu turun başındaki iz (değişmez kayıt):

| Alan | Değer |
| --- | --- |
| Zaman | 2026-12-17T18:20:58Z |
| Dal | `arena/a0d74b53-replay-man` |
| Commit | `b66a54409c5840be2b2a9dc73a3a77f39f6d76dd` |
| Çalışma ağacı | `?? research/catalog/`, `?? research/plans/…-2026-12-17.md` |
| Hash'lenen dosya | 1.639 (`baseline_manifest.sha256`) |

- `data/ohlcv` **git'te izleniyor** (878 dosya); önceki raporda "git'te değil" yazması
  yanlıştı, düzeltildi 〔K〕.
- Ortam: sistem `python3`'te pandas/pytest yok; `.venv` (`requirements-dev.txt`, pandas 3.1.2)
  kullanıldı 〔K〕.
- Mevcut yapı korunmuş durumda: 32 ölçüm paketi (288 MB, salt okunur referans), 36 araç
  betiği (2.585 satır), 125 varlık, `derive_timeframes=true`.

---

## 3. Değişen ve eklenen dosyalar

### 3.1 Yeni kod (hepsi bu turda yazıldı, çalıştırıldı)

| Dosya | İş |
| --- | --- |
| `replayman/dataquality.py` | Hacim durumu (pozitif/0/null/kolon yok), ilk-bar profili, seans kapsamı, günlük↔saatlik uzlaştırma, sıçrama tespiti, düzeltme sınıflandırması, `low_volume_flag(exclude_zero=…)`. **Hiçbir düzeltme/tamamlama yapmaz.** |
| `replayman/scope.py` | Tek sembol / seçili sembol / tam evren; tarih aralığı kırpması; referans (benchmark) serileri; `describe()` ile kapsam özeti. Kapsam yokken davranış birebir eski. |
| `replayman/runlog.py` | `run.json` (kod sürümü, veri sürümü, kapsam, parametreler, çıktı hash'leri), `verify_baseline()`, bilinmeyende `unknown`. |
| `replayman/outcomes.py` | `entry_model` = `signal_close` \| `next_open`, ileri getiri/MFE/MAE, maliyet varsayımı yok. |
| `replayman/studies.py` | 32 paketin kaydı: betik, eski çıktı yolu, aile, kapsam desteği, "başka ölçümleri okur" işareti. |
| `tools/study.py` | Kapsamlı çalıştırma CLI'si; `research/measurements/**` altına yazmayı **reddeder** (koruma). |
| `tools/audit_data_quality.py` | Veri kalitesi taraması → `research/catalog/data_quality/`. |
| `tools/audit_volume_effect.py` | Sıfır hacmin hacim ailesi olaylarına etkisi. |
| `tools/build_impact_matrix.py` | "Veri sorunu → etki → öneri" tablosu. |
| `tools/build_catalog.py` | `studies/families/decisions/data_versions.json` üretimi. |
| `tools/compare_entry_models.py` | İki giriş modelinin adlandırılmış karşılaştırması. |
| `tests/test_scope_catalog_outcomes.py` | 13 yeni test. |

### 3.2 Değişen kod (yalnız kapsam/giriş modeli; varsayılan davranış aynı)

- `replayman/advanced_features.py` — `risk_outcomes(..., entry_model='signal_close')`;
  varsayılan eski davranış, sonlu fiyat kontrolü eklendi.
- 10 ölçüm betiği `_scope.bar_paths/load/output_dir` kullanıyor:
  `measure_cilt2_single_candles`, `…_multi_candles`, `…_compression`, `…_pressure_quality`,
  `measure_book_batch1`, `measure_book_batch2`, `measure_attempts`,
  `measure_cilt1_p2_p6`, `measure_cilt1_p7_p9`, `measure_ohlcv_replay`.
- `measure_ohlcv_replay` ayrıca `--symbols/--start/--end` aldı.
- `measure_attempts`, `measure_book_batch1/2` referans serilerini artık `context_paths()`
  ile alıyor (tek sembolde benchmark kaybolup ölçüm çökmesin diye; evrende davranış aynı).

### 3.3 Yeni çıktı/veri (git'e eklenmedi, çalışma alanında)

- `research/catalog/`: `README.md`, `baseline_manifest.sha256`, `baseline_snapshot.json`,
  `studies.json`, `families.json`, `decisions.json`, `label_map.json`, `data_versions.json`.
- `research/catalog/data_quality/`: `volume_profile.csv`, `first_bar_of_session.csv`,
  `daily_reconciliation.csv`, `adjustment_findings.csv`, `price_jumps_1h.csv`,
  `volume_effect.csv`, `volume_effect_by_asset.csv`, `impact_matrix.csv/.md`, `summary.json`.
- `research/runs/`: 7 çalıştırma dizini (her birinde `run.json`). 509 MB'lık evren
  `events.csv` depo boyutu için silindi, özet/hash'ler korundu.

---

## 4. Korunan veri ve sonuçların doğrulanması

〔K〕 `runlog.verify_baseline('research/catalog/baseline_manifest.sha256')`:

```
checked 1639  changed 11  missing 0
replayman/advanced_features.py
tools/measure_attempts.py, measure_book_batch1.py, measure_book_batch2.py,
      measure_cilt1_p2_p6.py, measure_cilt1_p7_p9.py,
      measure_cilt2_compression.py, measure_cilt2_multi_candles.py,
      measure_cilt2_pressure_quality.py, measure_cilt2_single_candles.py,
      measure_ohlcv_replay.py
```

- Değişen 11 dosya **tam olarak** bu turda bilerek düzenlenenler; veri, rapor, katalog
  dışı çıktı, `config` dosyalarında değişiklik yok, silinen dosya yok 〔K〕.
- Bağımsız ikinci kanıt — davranış değişmedi:
  - `cilt2-single-candles` evren koşusu → eski paketle `summary.json`, `event_study.csv`,
    `inventory.csv` **SHA-256 aynı** 〔K〕.
  - `attempts` ASELS koyusu → eski evren özetindeki ASELS satırlarıyla 16/16 satır,
    tüm sayısal kolonlarda fark 0 〔K〕.
- Sınır: bu iki paket dışındaki 30 paket için evren eşdeğerliği **tekrar koşturulmadı**
  (zaman/boyut). Kod yolu aynı olduğu için beklenen sonuç aynıdır, ama **kanıt değildir** 〔Ö〕.

---

## 5. Veri bulguları (AŞAMA 1)

Tam tablo: `research/catalog/data_quality/impact_matrix.md` (CSV'si yanında). Özet:

| Veri sorunu | Ölçüm 〔K〕 | Etkilenen | Etki türü | Bilinmeyen | Öneri |
| --- | --- | --- | --- | --- | --- |
| 1h ilk bar hacmi 0 | 24.703/25.077 seans (**%98,51**); 1h barların %11,05'i; 0 barların 24.735'inde high≠low | Hacim ailesi (VWAP/AVWAP/POC/value area/RVOL) | Olay kirlenmesi: sıfır → "düşük hacim" | 0 = "işlem yok" mu, "alan doldurulmadı" mı? Kaynak yanıtı depoda yok | Koru; yeni çalışmada `exclude_zero` + oran raporla |
| İlk bar dışı 0 hacim | 57 bar (SASA 47, ENTRA 2, diğer 4×1) | Aynı aile, SASA | Seyrek kirlenme | Nedeni bilinmiyor | Sembol bayrağı; toplu düzeltme yok |
| Native 1d ≠ 1h→1d | 25.077 ortak gün: hacim **tam eşit 0**, oran medyan **1,211**; kapanış ≤%0,1 fark **%37,15** | 1d çalışmaları, türetilmiş 2h/4h | Seviye farkı, kapanış tanımı | Sağlayıcı kapanış/uzlaştırma ve düzeltme politikası | Günlükte native kullan; çıktıda kaynak etiketi |
| Düzeltme kopmaları | 9 olay: 6 split ile uyumlu, 1 belirsiz (ENTRA), 2 açıklanamayan (CVKMD, FENER) | Tüm fiyat aileleri | Çöküş barında yapay uç/mum | Split tarihleri çöküşten sonra; KAP verisi yok | Olay bayrağı; geriye dönük düzeltme **yok** |
| Kısa seanslar | 4 gün × 100 sembol: 03-19/05-26/10-28 = 4 bar, 04-20 = 7 bar (ilk bar 08:30Z) | Seans içi çalışmalar, 1h→1d | Seans uzunluğu/ilk-bar sapması | Resmî yarım gün takvimi depoda yok | `short_session` bayrağı; günü atma |
| Hacimsiz seriler | Endeks: "data_unsuitable"; metals/energy: kalite kapısı | Hacim ailesi | Anlamsız/seyrek olay | Endeks hacminin anlamı | Mevcut grup kapısı korunur |

Ayrım notları 〔Ö〕:

- **Split/temettü politikası ayrı:** 6 olayda oran değişimi 1/split ile tolerans içinde;
  ama split tarihi çöküşten **sonra** (ör. KORDS çöküş 2026-08-27, split 2026-09-14).
  Yani bunlar "düzeltme uygulanmış seride kopma" gibi davranıyor, tarih sırası tutarsız.
  Bu bir **veri tedarik/sıralama** sorunudur, fiyat araştırmasının kendisi değil.
- **Seans bileşimi:** modal seans 9 bar (06:30Z…14:30Z). Kısa günlerde bar sayısı 4/7;
  2026-04-20'de ilk bar 08:30Z, 06:30Z barları dosyada hiç yok — "eksik bar" ile
  "geç açılış" ayrımı veriden yapılamıyor.
- **Saat dilimi/etiket:** tüm dosyalarda `ts_utc`; BIST açılışı 06:30Z = 09:30 TRT ile tutarlı.
  Etiket kayması bulgusu yok 〔K〕.
- **Farklı kaynak olasılığı:** native 1d hacminin sistematik olarak 1h toplamından büyük
  olması (%98,9 gün) tek başına "farklı kaynak" kanıtı değil; seans dışı işlem (Açılış/
  Kapanış seansı, VWAP) veya farklı toplama kuralı da olabilir. Kaynak bilgisi depoda yok 〔Ö〕.

---

## 6. İlk saatlik mum hacmi (ayrı bölüm)

〔S〕 Sizin kuralınız: bunu "Replay-Man bozuk / bütün veri kullanılamaz" diye sınıflandırma;
ama "bütün sağlayıcılarda aynı" diye de kanıt sayma. Bu bölüm o kurala göre yazıldı.

**Kaynağın ne döndürdüğü ve projede nasıl temsil edildiği** 〔K〕

- `volume` kolonu **var**; null/NaN **0**, negatif **0**. Yani alan boş bırakılmamış,
  **0 değeri yazılmış**.
- 0 hacimli ilk barların **24.735'inde high ≠ low**, yani bar düz değil; bu, "hiç işlem
  olmadı" varsayımıyla çelişir (işlem olmasa OHLC düz olurdu).
- 0'ların dağılımı: `hour == 6` barlarında 24.703/24.977 sıfır; diğer saatlerde 57/199.016.
  Yani sorun **seans açılışı barında yoğunlaşıyor**, gün geneline yayılmıyor.
- Kısa seans günlerinde (4 gün) ilk barın saati değişiyor; o günlerde 06:30Z barı yok.

**Sıfır / eksik-null / sağlayıcının sunmadığı / dönüşümde kaybolan ayrımı** 〔K〕

| Durum | Adet | Yorum |
| --- | --- | --- |
| `supplied_zero` (0 yazılı) | 24.760 | Alan dolu, değer 0 — kaynak davranışı bilinmiyor |
| `missing_null` | 0 | Yok |
| `column_absent` | 0 (bu 100 hissede) | Endeks tarafında ayrı grup kapısı var |
| Dönüşümde kaybolma | Tespit edilmedi | 1h dosyaları doğrudan okunuyor; türetme yok |

**Hangi araştırmalar nasıl etkileniyor** 〔K〕 (`volume_effect.csv`, 1h / bist_equities)

| Olay | Toplam | Sıfır hacimli barda | Oran |
| --- | --- | --- | --- |
| `vwap_cross_up` | 12.266 | 2.988 | **%24,4** |
| `low_volume_progress_loss` | 32.461 | 6.345 | **%19,5** |
| `poc_cross_up` | 11.130 | 2.089 | %18,8 |
| `avwap_cross_up` | 30.429 | 5.433 | %17,9 |
| `vwap_cross_down` | 12.285 | 2.009 | %16,4 |
| `value_area_accept` | 104.980 | 10.616 | %10,1 |
| `rvol_high_up/down` | 55.639 | 0 | %0,0 |

- `rvol_high_*` **hiç** etkilenmiyor: 0 hacim RVOL=0 üretir, "yüksek hacim" eşiğine
  ulaşmaz. Yani sapma **tek yönlü**: sıfır → "düşük hacim" görünümü.
- `low_volume_progress_loss` olayının beşte biri sıfır hacimli bardan geliyor —
  bu, tanım gereği (RVOL < 0,7) **yapay** bir olay üretimidir 〔K〕〔Ö〕.
- 1d serilerde etki ihmal edilebilir (%0,3–0,8) 〔K〕.

**Verilmiş kararlar ve uygulananlar**

- Sıfır hacim "nötr/düşük hacim/işlem yok" sayılmadı; geriye dönük tamamlama, sentetik
  değer, sessiz düzeltme **yapılmadı** 〔K〕.
- `low_volume_flag(bars, exclude_zero=True)` adlandırılmış yeni varyant eklendi; eski
  davranış (`exclude_zero=False`) varsayılan olarak korunuyor, çünkü eski sonuçlar onunla
  üretildi 〔K〕.
- Fiyat/konum araştırmaları hacim eksikliği nedeniyle **engellenmiyor**: `attach_outcomes`
  ve tüm fiyat aileleri 0 hacimli barla çalışmaya devam ediyor (test 1) 〔K〕.
- İlk bar veya gün varsayılan olarak çöpe atılmadı; dışlama yok, yalnız bayrak/rapor var.
- Hacim tek başına yön veya kurum niyeti kanıtı sayılmadı; bu turda kurum niyeti
  çıkarımı yapılmadı 〔S〕.

---

## 7. Katalog (AŞAMA 2)

`research/catalog/` 〔K〕:

- **`studies.json` — 32 paket.** Her paket için: kimlik, başlık, aile, betik, çıktı dizini,
  var mı, dosya sayısı, öne çıkan dosyalar, özet anahtarları, olay sayıları, sınırlamalar,
  kapsam desteği (`full`/`none` + gerekçe), "başka ölçümleri girdi olarak okuyor" işareti.
- **Kod/veri sürümü alanı bilinçli olarak `unknown`.** Eski çalıştırmalarda `run.json`
  yoktu; o günkü commit ve veri indeksi bilinmiyor. Bugünkü commit geçmişe yazılmadı 〔S〕〔K〕.
- **`families.json` — 7 aile, gerçek duruma göre:**
  `mum_anatomisi` var · `tepe_dip_ve_yapi` var · `hacim_fiyat` **var ama veri kapılı** ·
  `daralma_genisleme` var · `gecmis_fiyat_konumu` var · `harmonik_ve_formasyon` **yok** ·
  `hisse_grup_evren` **kısmi**.
- **`decisions.json` — 43 eski etiket aynen korunuyor.** Standart sözlük 10 terim;
  dağılım: **11 birebir**, **13 yakın**, **19 incelemede** (7'sinin anlamca karşılığı yok,
  `standart_oneri: null`). Zorla birleştirme yok: `regime_dependent`, `rejime_bagli`,
  `cogu_rejime_bagli`, `mostly_regime_dependent` **ayrı satırlar** olarak duruyor.
- **`data_versions.json`**: mevcut veri indeksi `dv-21ae60f8fec9` + SHA-256; eski
  çalıştırmalar `unknown` + nedeni.
- **`label_map.json`** elle tutulan kaynak tablo; karar değişikliği tek dosyada yapılabilir.

Neden 42 → 43: önceki turda tarama dar bir dosya kümesindeydi; bu tur
`cross_book_evidence_matrix.csv` (71 kural) tam tarandı ve 43 ayrı `status` değeri çıktı 〔K〕.
**Eski etiketler değiştirilmedi, rapor dosyalarına dokunulmadı.**

---

## 8. Tek hisse çalıştırma (AŞAMA 3)

**Ortak seçim katmanı** 〔K〕: `replayman.scope` + `tools/study.py`.

```
python -m tools.study --list
python -m tools.study --study attempts --symbols ASELS --compare --out research/runs/...
python -m tools.study --study cilt2-single-candles --symbols ASELS,THYAO --out ...
python -m tools.study --study ohlcv-baseline            # tam evren, eski davranış
```

- Sembol yazımı: `ASELS`, `ASELS.IS`, `BIST_ASELS` aynı seriye çözülür; bilinmeyen sembol
  `UnknownSymbolError`, kapsamda veri yoksa `NoDataError` (uydurma yok, test 4).
- **Tek sembol sonucu evren sonucuyla karışmıyor:** `run.json` içinde
  `scope.label` (`single_symbol` / `selected_symbols` / `universe`), çözülen semboller,
  dosya/bar sayıları, dönem, veri sürümü; ayrıca "tek sembol kapsamı: sonuç evren kanıtı
  değildir" uyarısı yazılıyor.
- `--compare` **yeniden hesaplamıyor**: eski pakette sembol bazlı özet varsa yalnız o
  sembolün satırlarını `universe_reference.csv` olarak kopyalıyor ve kaynağını yazıyor.

**Ölçülen sonuçlar** 〔K〕

| Çalıştırma | Kapsam | Sonuç |
| --- | --- | --- |
| `cilt2-single-candles` | ASELS (4 dosya) | 1,2 sn; `run.json` + 4 çıktı; kod `b66a54409c58-dirty`, veri `dv-21ae60f8fec9` |
| `cilt2-single-candles` | ASELS, THYAO | 2 sembol; `selected_symbols` etiketi |
| `cilt2-single-candles` | **tam evren** | 77 sn; eski paketle **birebir aynı** 3 dosya |
| `attempts` | ASELS | 808 olay (1h 467 / 2h 195 / 4h 101 / 1d 45); 16 satırlık referans |
| `attempts` | ASELS vs eski evren özeti | 16/16 satır, tüm sayısal kolonlarda fark **0** |
| `cilt1-p2-p6` (5 paket) | ASELS | 15 çıktı dosyası; olaylar: hareketli ort. 4.645, momentum 1.629, volatilite 2.974, hacim-VWAP 2.715, hacim profili 2.752 |

**Hangi araştırmalar tek hisseyle anlamlı?** 〔K〕〔Ö〕

- Anlamlı (`scope=full`): ohlcv-baseline, book-batch1/2, attempts, cilt2-single/multi-candles,
  compression, pressure-quality, cilt1-p2-p6/p7-p9 paketleri, cilt2-lifecycle.
- Anlamlı değil (`scope=none`): cilt1-information-families, cilt1-decision-robustness,
  cilt1-final-acceptance, cilt2-p7-p12 ailesi, atk-final, market-context, macro-risk-screen,
  metal-filter-backtest, 10bar-commodity-reactions — bunlar **başka ölçüm dosyalarını**
  veya **evrenler arası eşleştirmeyi** girdi olarak okuyor; tek sembolde anlamı değişir.
  Bu betikler `--symbols` verilince **açık hata** ile durur (test 9).

**Minimum veri:** varsayılan uyarı eşiği 200 bar. ASELS gibi sembollerde 1d 251 bar → uyarı
yok; kısa geçmişli sembollerde `run.json`'da `files_below_min_bars` olarak görünür.
"Yetersiz örnekle yüzde verme" kuralı gereği eşik **sert kesme değil, uyarı** 〔Ö〕.

**Hata durumları:** olmayan sembol, seçilen periyotta veri yokluğu, çalışmanın kapsam
desteklememesi ve eski sonuç dizinine yazma denemesi (test 12) — dördü de test edildi.

---

## 9. İşlem simülasyonu / giriş modeli (AŞAMA 4)

Üç yerde `close[position]` girişi vardı; incelendi 〔K〕:

| Modül | Ne yapıyor | Olay ne zaman bilinir? | Gap/belirsizlik |
| --- | --- | --- | --- |
| `measure_ohlcv_replay` (`attach_forward`) | **Betimleme**: ileri getiri/MFE/MAE | Sinyal barı kapanışında | Gap hesaba katılmıyor; giriş kapanış varsayımı |
| `measure_book_batch1` (`attach_forward`) | Aynı betimleme | Aynı | Aynı |
| `measure_book_batch2` → `advanced_features.risk_outcomes` | Hedef/stop ilk erişim **betimlemesi** (simülasyon değil) | Aynı | Aynı barda iki seviye → `ambiguous` |

Yapılanlar:

1. `replayman.outcomes` eklendi: `entry_model='signal_close'` **eski davranış**, yeni
   `'next_open'` (giriş = sonraki barın açılışı, hedef/stop yeni fiyattan). Maliyet, kayma,
   komisyon **eklenmiyor**; sonuç betimleyici olarak etiketleniyor.
2. `risk_outcomes` aynı parametreyi aldı; varsayılan eski davranış.
3. Adlandırılmış karşılaştırma: `tools/compare_entry_models.py`.

**Ölçüm** 〔K〕 (10 sembol, 21.426 olay; medyan yönlü getiri / olumlu oran)

| Periyot | Ufuk | `signal_close` | `next_open` | Gap medyan \|gap\|>%1 |
| --- | --- | --- | --- | --- |
| 1d | 5 | −%0,14 / %50,5 | **+%0,24** / %49,6 | %0,16 / %16,2 |
| 1d | 20 | +%0,10 / %50,8 | −%0,10 / %50,3 | %0,16 / %16,2 |
| 4h | 20 | +%0,24 / %50,6 | +%0,19 / %50,3 | 0 / %11,2 |
| 1h | 5 | +%0,02 / %49,6 | 0,00 / %49,6 | 0 / %2,3 |

Yorum 〔Ö〕: tek sembolde (ASELS) 1d 5 bar farkı işaret değiştirecek kadar büyüktü;
10 sembolde fark küçülüyor ve **sistematik üstünlük yok**. Bu yüzden eski yöntem
"doğru yöntem" ilan edilmedi, yeni yöntem de "daha iyi" ilan edilmedi. Gap etkisi
günlükte %16 olayda %1'i aşıyor — yani `next_open` farkı önemsiz değil.

**Simülasyon mu, betimleme mi?** Üç modül de **betimlemedir**: maliyet yok, pozisyon
büyüklüğü yok, likidite yok, aynı barda sıra belirsizliği `ambiguous` olarak korunuyor.
Gerçek işlem simülasyonu olarak sunulmadı 〔K〕〔Ö〕.

---

## 10. Harmonikler ve formasyonlar (AŞAMA 5)

〔K〕 Kod taraması ve `families.json`:

- **AB=CD, Gartley, Bat, kelebek, OBO: YOK.** Bu isimlerle dedektör, şablon veya kural yok.
- Tek benzer fonksiyon `advanced_features.formation_events`: teyitli pivotlardan
  **ikili tepe / ikili dip** (double top/bottom) üretir; tolerans ATR cinsinden.
- Doğru isimlendirme **AB=CD**'dir (AB=BC değil) 〔S〕 — kodda bu formasyon hiç yok.
- Aday → olası bölge → temas → teyit → tepki zinciri **kurulu değil**. Var olan:
  pivot (oluşum) → **teyit barı** → olay; seviye çalışmaları "seviye" üretir, "tepki
  süresi" ayrı ölçülmez. "Acele dedektör" yok.
- Formasyon olayı **teyit barında** bilinir (`known_at_position = confirmed_position`);
  sonradan teyitli pivot "o an biliniyordu" gibi gösterilmiyor. Test 5 bunu koruyor.

Sonuç: harmonik/OBO **katalogda var sayılmadı**; `families.json` içinde
`"gercek_durum": "yok"` ve gerekçesiyle duruyor 〔K〕.

---

## 11. Testler

`PYTHONPATH=. .venv/bin/python -m pytest -q` → **112 passed** 〔K〕.
Yeni dosya `tests/test_scope_catalog_outcomes.py` (13 test) ve istenen 10 senaryo:

| # | Senaryo | Test |
| --- | --- | --- |
| 1 | İlk bar hacmi eksikken fiyat araştırması kapanmıyor | `test_price_research_survives_zero_first_bar_volume` |
| 2 | Hacim araştırması eksikliği gösteriyor / 0 "düşük hacim" sayılmıyor | `test_zero_volume_is_not_reinterpreted`, `test_low_volume_flag_zero_volume_is_separated` |
| 3 | Tek / çoklu / tam evren aynı kod | `test_scope_universe_single_and_multi` |
| 4 | Olmayan sembol / yetersiz veri | `test_unknown_symbol_and_missing_data_are_explicit`, `test_window_clips_without_touching_file` |
| 5 | Pivot oluşumu vs teyidi | `test_formation_uses_confirmation_position_not_pivot_position` + mevcut `test_swings.py` |
| 6 | İki eşiğe temas sıra belirsizliği | `test_same_bar_target_stop_is_ambiguous` |
| 7 | Kapanışta bilinen olay vs sonraki giriş | `test_entry_models_are_distinct_and_labelled` |
| 8 | Eski etiket + yeni öneri ayrımı | `test_legacy_decision_labels_are_preserved` |
| 9 | Bilinmeyen sürüm doldurulmuyor | `test_unknown_versions_stay_unknown`, `test_unscoped_study_rejects_single_symbol` |
| 10 | Eski sonuçlar değişmiyor | `test_baseline_files_unchanged`, `test_study_cli_refuses_legacy_output` |

Sınırlar 〔Ö〕: testler sentetik/küçük veriyle sözleşmeyi doğrular; **veri doğruluğu,
istatistiksel anlamlılık veya yatırım başarısı kanıtı değildir**. Evren eşdeğerliği
yalnız iki paket için fiilen koşturuldu.

---

## 12. Bekleyen karşılaştırmalar

1. **Kalan 30 paketin evren eşdeğerliği** koşturulmadı (`scope` dönüşümü sonrası).
   Öneri: gece/uzun koşuda paket paket çalıştırıp `summary.json` hash'lerini karşılaştırmak 〔Ö〕.
2. **native 1d vs türetilmiş 1d**: hangi kaynağın kullanılacağı kararı verilmedi; günlük
   çalışmalarda iki kaynak hâlâ karışık olabilir (mevcut paketlerde hangisi kullanıldığı
   kayıtlı değil) 〔K〕.
3. **Düzeltme kopmaları**: CVKMD ve FENER için kurumsal işlem/split bilgisi yok; dış kaynak
   (KAP) karşılaştırması bekliyor 〔K〕.
4. **0 hacim**: kaynak API'nin ne döndürdüğü (işlem yok / alan boş / dönüşüm) depoda
   belgelenmediği için "bilinmiyor" kaldı; sağlayıcı yanıtı olmadan ilerlenemez 〔K〕.
5. **Hacim ailesinin sıfır-dışlamalı yeniden ölçümü**: yeni varyant var ama eski paketlerin
   yeni varyantla yeniden üretilmesi yapılmadı (geriye dönük toplu yeniden hesap yasağı) 〔S〕.
6. **Kapsam desteklemeyen 9 paket** için tek sembol anlamı tanımlanmadı; tanım gerekiyor 〔Ö〕.

---

## 13. Karar gerektiren konular

1. **Günlük veri kaynağı politikası**: günlük çalışmalarda native 1d mi, 1h→1d türetimi mi
   standart olacak? (Fark: hacim +%21, kapanış %37 günde %0,1'den fazla sapıyor.) 〔Ö〕
2. **Sıfır hacim politikası**: yeni çalışmalarda `exclude_zero=True` **varsayılan** mı olsun,
   yoksa iki sonuç yan yana mı raporlansın? 〔Ö〕
3. **Kurumsal işlem verisi**: KAP/düzeltme verisi alınacak mı? (Veri indirme/satın alma
   **onayınız olmadan yapılmayacak**.) 〔S〕
4. **Kısa seans günleri**: 4 gün çıkarılsın mı, yoksa bayrakla mı kalsın? (Önerim: bayrak.) 〔Ö〕
5. **AŞAMA 6 belgeleri**: "Replay genişletilmiş araştırma planı" ve "BIST teknik araştırması"
   depoda yok. Yüklenecek mi? İçerikleri olmadan o bölüm boş kalır 〔K〕〔S〕.
6. **Kapsam desteklemeyen 9 paket** için tek sembol semantiği: "sembolün kendi evren
   içindeki yeri" mi, "tek sembol ölçümü" mü? 〔Ö〕
7. **Etiket sözlüğü onayı**: 43 etiketin 19'u "incelenecek"; hangi eşlemelerin kabul
   edileceğine siz karar vermelisiniz 〔S〕.

---

## 14. Sonraki aşama (önerilen sıra)

1. **Eşdeğerlik taraması**: kalan 30 paketi kapsamsız çalıştırıp hash karşılaştırması
   (yeni sonuç üretmez, kanıt üretir) 〔Ö〕.
2. **Günlük kaynak politikası** kararı + `run.json`'a `data_source: native|derived` alanı 〔Ö〕.
3. **Hacim ailesinin yeni sürümü**: `exclude_zero` ile ayrı, açıkça adlandırılmış paket;
   eski paket olduğu gibi kalır (AŞAMA 4/6 kuralı) 〔Ö〕.
4. **Kurumsal işlem bayrağı**: KAP verisi gelirse olay bazında eşleştirme; gelmezse
   "bilinmiyor" kalır 〔S〕.
5. **AŞAMA 6**: belgeler yüklenirse katalog ve aile eşlemesi bunlara göre genişletilir;
   şimdilik uydurma yok 〔S〕.
6. **Kapsam genişletme**: `scope=none` paketler için "tek sembol" tanımı ve minimum veri
   eşiği netleştirmesi 〔Ö〕.

---

### Ek: komut özeti (tekrar üretilebilirlik)

```bash
PYTHONPATH=. .venv/bin/python tools/audit_data_quality.py
PYTHONPATH=. .venv/bin/python tools/audit_volume_effect.py
PYTHONPATH=. .venv/bin/python tools/build_catalog.py
PYTHONPATH=. .venv/bin/python tools/build_impact_matrix.py
PYTHONPATH=. .venv/bin/python -m tools.study --study attempts --symbols ASELS --compare \
    --out research/runs/2026-12-17-asels-attempts
PYTHONPATH=. .venv/bin/python tools/compare_entry_models.py \
    --symbols ASELS,THYAO,GARAN,AKBNK,EREGL,TUPRS,BIMAS,KCHOL,SISE,TCELL \
    --out research/runs/2026-12-17-entry-models-10-symbols
PYTHONPATH=. .venv/bin/python -m pytest -q
```
