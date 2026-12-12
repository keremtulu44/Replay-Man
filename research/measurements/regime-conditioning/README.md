# Rejim koşullaması denemesi — olay sonuçları piyasa rejimine göre değişiyor mu?

**Durum: keşif denemesi. Yeni bir kural adayı üretmedi. Mevcut 60/20/20 bölme yönteminin
rejimle karıştığını gösteren bir yöntem bulgusudur.**

## Soru

Mevcut 71 kuralın 19'u `regime_dependent` / `rejime_bagli` etiketli. Bu, "kural bazı
dönemlerde çalışıyor, bazılarında çalışmıyor" demek. Sistematik olarak sorulmamış olan:

1. Bu değişkenlik **piyasa rejimi** ile açıklanabilir mi?
2. Rejime göre dilimlemek, train→test işaret kararsızlığını çözer mi?

## Yöntem

Satır satır olay verisi bulunan tek ölçüm `attempts` kullanıldı (112.790 olay, dört periyot).

- `data/ohlcv/bist_indices/IDX_XU100/.../bars/4h.csv` — 746 bar, 2025-11-14 → 2026-11-13.
- Rejim etiketi her bar için: son 20 bar getirisi (>+%2 → YUKARI, <−%2 → AŞAĞI, arası YATAY)
  ve 50 bar ortalamaya uzaklık (MA_USTU / MA_ALTI).
- Rejim etiketi **olay anındaki son kapanmış bara** göre `bisect` ile as-of bağlandı; ileri veri kullanılmadı.
- 4h olaylar filtrelendi, `directional_excess_60` (`event_ts` + 60 bar XU100-aşırı) hedef.
- `time_split` mevcut ölçümden aynen alındı (sembol bazında olay sırasına göre 0,6/0,2/0,2).

Komut: `python3 research/measurements/regime-conditioning/rejim_deneyi.py`

## Bulgu 1: Rejim dilimleri kararsızlığı ÇÖZMÜYOR

`new_extreme_success`, tez yönü yukarı, 60 bar XU100-aşırı medyan:

| Koşul | TRAIN | TEST | Kararlı? |
|---|---:|---:|---|
| Rejimsiz (hepsi) | −%2,85 (n=1.625) | +%1,44 (n=181) | **HAYIR** |
| + XU100 YUKARI | −%2,01 (n=961) | +%2,46 (n=44) | **HAYIR** |
| + XU100 YATAY | −%4,02 (n=535) | +%1,67 (n=66) | **HAYIR** |
| + XU100 AŞAĞI | −%7,10 (n=129) | +%0,84 (n=71) | **HAYIR** |

Dilimleme sonrası işaret uyumu artmadı; bazı dilimlerde fark büyüdü. Dört olay tipi ×
üç dilim kombinasyonunun çoğunda işaret uyumu yok.

## Bulgu 2: Asıl sebep, dönemlerin piyasa rejimiyle örtüşmesi

`time_split` sınırları ve aynı tarih aralığında XU100 getirisi:

| Dönem | Tarih aralığı | Süre | XU100 getirisi | Olay sayısı |
|---|---|---|---:|---:|
| train | 2025-11-21 → 2026-07-21 | ~8 ay | **+%30,2** | 6.755 |
| validation | 2026-05-15 → 2026-09-17 | ~4 ay | −%9,0 | — |
| test | 2026-08-03 → 2026-10-01 | **~2 ay** | **−%11,3** | 927 |

Test dönemi hem **kısa** hem de **düşüş dönemi**. Sonuç, tez yönüne göre tam ters dönüyor:

| Tez yönü | TRAIN (yükseliş) | TEST (düşüş) |
|---|---:|---:|
| down | **+%3,51** | **−%0,01** |
| up | **−%2,81** | **+%1,41** |

Yani "eğitimde %62,9, testte %46,4" türü bütün ters dönüşler, kuralın bozulmasından çok
**değerlendirilen piyasa döneminin ters dönmesinden** kaynaklanıyor olabilir.

## Bulgu 3 (yöntem): `time_split` tek bir kesim tarihi değil

`tools/measure_cilt2_multi_candles.py` satır 37:

```python
rank = ev.groupby(['asset_id','interval']).event_ts.rank(method='first', pct=True)
ev['time_split'] = pd.cut(rank, [0,.6,.8,1], labels=['train','validation','test'])
```

Bölme **her sembolün kendi olay sayısına göre** yapılıyor. 50 olayı olan bir hissede ilk 30
olay train, son 10 test; farklı olay yoğunluğundaki hisselerde bu **farklı takvim tarihlerine**
denk gelir. Dolayısıyla "test dönemi" tek bir piyasa dönemi değildir ve dönemler arası
rejim karşılaştırması yapısal olarak mümkün değildir.

Bu, test dönemi ile eğitim döneminin **farklı piyasa rejimlerine** denk gelmesine yol açar;
işaret değişimleri rejim artefaktı olarak okunmalıdır. `strategy_schema.py` yalnız
`chronological_split == [0.6,0.2,0.2]` şartını denetliyor, kesimin **takvim tarihine göre**
yapıldığını denetlemiyor.

## Karar

- Rejim koşullaması (olay anındaki piyasa yönüne göre dilimleme) **tek başına** kararsızlığı
  çözmüyor: `context_gerekli_ama_yetersiz`.
- Önerilen sıradaki adım: `time_split`'i **tek kesim tarihine** çevirip tüm ölçümleri yeniden
  bölmek, sonra rejim koşullamasını bu bölmeyle tekrarlamak. Mevcut train/test sonuçları bu
  değişiklik yapılmadan dönemler arası karşılaştırma için güvenilir değildir.
- Yeni kural adayı ilan edilmedi. Hiçbir olumlu sonuç bu denemeden türetilmedi.

## Dosyalar

- `rejim_deneyi.py`: rejim etiketleme + dilim karşılaştırması (yeniden üretilebilir)
- `kosullama-sonuc.txt`: olay tipi × piyasa yönü ve train/test karşılaştırmaları
- `donem-analizi.txt`: dönem sınırları, XU100 getirileri, yön simetrisi

## Sınırlar

- Yalnız `attempts` ölçümü kullanıldı; diğer 33 ölçümde satır satır olay verisi diskte yok
  (özet CSV'ler yalnız grup düzeyinde). Bu bulgu genellenmeden önce olay dökümlerinin
  üretilmesi gerekir.
- Rejim tanımı (20 bar, ±%2, 50 bar MA) keyfi bir ilk seçimdir; komşu tanımlar denenmedi.
- Test dönemindeki dilimlerin çoğu n<100; oran okumak için yetersiz.
