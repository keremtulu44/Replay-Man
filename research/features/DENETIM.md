# Uçuş öncesi denetim — saçma senaryo avı

**Durum: altyapı denetimi. Hiçbir ölçüm sonucu değildir. Hiçbir kural test edilmedi.**

Bu belge, ölçüme başlamadan önce "bu sistem bize yanlış sonuç üretebilir mi?" sorusunu
yedi denetimle yanıtlar. Denetimler: `denetim-audit1.txt` … `denetim-audit7.txt`.

---

## Denetim özeti

| # | Denetim | Sonuç |
|---|---|---|
| 1 | Sızıntı (gelecek veri) | ✅ **Temiz** |
| 2 | İstatistiksel saçmalık | ✅ Temiz (1 yanlış alarm açıklandı) |
| 3 | Bölme tutarlılığı | ✅ **Düzeltildi** (kritik hata) |
| 4 | Sembol yoğunlaşması | ✅ Sağlıklı |
| 5 | Piyasa artefaktı | ⚠️ **Uyarı: dönem etkisi çok güçlü** |
| 6 | Horizon vs dönem boyu | ❌ **Kritik hata bulundu ve düzeltildi** |
| 7 | Mantıksal çelişki | ✅ Temiz |

---

## D1 — Sızıntı avı ✅

**Yöntem:** 300. bardan sonraki tüm fiyatları rastgele bozduk, feature'ları yeniden hesapladık.

**Sonuç:** İlk 300 barın **hiçbir feature'ı değişmedi.** Yani hiçbir indikatör, teknik veya
bağlam kolonu gelecek barı görmüyor.

---

## D2 — İstatistiksel saçmalık ✅

| Kontrol | Sonuç |
|---|---|
| 60 barda \|getiri\| > %100 | 0 ✅ |
| Sonsuz (inf) değer | 0 ✅ |
| `fwd_ret` ∈ [`mae`, `mfe`] aralığında | 0 ihlal ✅ |
| Sabit kolon | 1 (`volume_available`, beklenen) |
| n<100 teknik | yok ✅ |

**Yanlış alarm açıklaması:** İlk kontrolde "1019 bar MAE>0 veya MFE<0" çıktı. Ham veriden
elle doğrulandı: bu bir hata değil, **tanım**. MAE/MFE "mevcut kapanışa göre" tanımlıdır;
60 bar içinde hiç düşüş olmazsa MAE **pozitif** olur. Ham veriyle birebir eşleşti.

---

## D3 — Bölme tutarlılığı ✅

| Kontrol | 4h | 1d |
|---|---|---|
| train→val→test tarih sırası bozuk hisse | **0** ✅ | **0** ✅ |
| Yinelenen zaman damgası | 0 ✅ | 0 ✅ |
| Zaman sırası bozuk hisse | 0 ✅ | 0 ✅ |
| `time_split` atanmamış bar | 0 ✅ | 0 ✅ |
| Dönem payları | 58,8 / 20,5 / 20,7 | 59,0 / 20,3 / 20,7 |

**Kritik doğrulama:** Test dönemi **tüm 100 hissede aynı takvim aralığına** denk geliyor
(4h: 2026-09-02 → 2026-11-13). Eski yöntemin (sembol başına olay sırası) yarattığı
"her hissede farklı test dönemi" hatası **çözüldü**.

---

## D4 — Sembol yoğunlaşması ✅

Soru: bir hücredeki olaylar tek hissede mi toplanmış?

| RSI bandı | teknik | n | sembol | en büyük pay |
|---|---|---:|---:|---:|
| 30-50 | engulf_bull | 1.204 | 100 | **%2** |
| 50-70 | three_crows | 548 | 98 | %2 |
| 70-80 | pin_upper | 204 | 81 | %4 |
| 80-101 | pin_upper | 47 | 28 | %15 |

**Sonuç:** Yeterli örnekli hücrelerde yığınlaşma **yok** — olaylar 100 hisseye dağılmış.
Yalnız n<30 hücrelerde yoğunlaşma var (beklenen).

---

## D5 — Piyasa artefaktı ⚠️ UYARI

Aynı ailede bull/bear tekniklerinin medyanı (4h):

| Dönem | XU100 60-bar ort. | engulf bull/bear | 3-mum bull/bear |
|---|---:|---|---|
| train | **+%5,46** | −3,68 / −3,45 | −3,02 / −3,91 |
| validation | −%3,90 | — | — |
| test | **−%14,62** | +2,18 / +1,18 | +4,38 / +1,75 |

**Uyarı:** Dönemler arası XU100 farkı **20 puan**. Ve bull/bear teknikleri aynı yönde
hareket ediyor (ikisi de pozitif veya ikisi de negatif) — yani teknik değil **dönem** konuşuyor.

**Karar:** Her ölçümde (a) ham, (b) XU100-aşırı, (c) yön simetrisi birlikte raporlanacak.
Yön simetrisi sağlanmazsa sonuç `piyasa_artefakti` etiketi alacak. Bu denetim, ölçüm
sırasında zorunlu.

---

## D6 — Horizon vs dönem boyu ❌ KRİTİK HATA (düzeltildi)

**Bulgu:** 60 bar ufku, test döneminin tamamını yiyordu.

| Periyot | test bar | `fwd_excess_60` dolu | Kayıp | Eski karar |
|---|---:|---:|---:|---|
| **1d** | 1.040 | **0** | **%100** | **ÖLÇÜLEMEZ** |
| 4h | 2.060 | 860 | %58 | ZAYIF |
| 2h | 4.120 | 2.920 | %29 | OK |
| 1h | 9.260 | 8.060 | %13 | OK |

**Kök neden:** 1d'de test dönemi 52 bar, horizon 60 bar. Kesim son %20'ye denk geldiği için
test'in her barı "60 bar ileri" gerektiriyor, veri bitiyor.

**Düzeltme:** `assign_time_split` artık `horizon_bars` parametresi alıyor; kesim sınırı
**horizon kadar geri kaydırılıyor** ve etiketlenemeyen kuyruk `unlabeled` olarak işaretleniyor.
Ayrıca 1d için birincil ufuk 60 → **40** yapıldı (`PRIMARY_HORIZON`).

**Düzeltme sonrası:**

| Periyot | dönem | bar | fwd_60 | fwd_40 | fwd_20 |
|---|---|---:|---:|---:|---:|
| 1d | test | 900 | **%31** | %76 | **%100** |
| 4h | test | 1.940 | %76 | %97 | %100 |
| 1h | test | 9.260 | **%87** | %91 | %96 |

1d'de 60 bar ufku test'te hâlâ yalnız %31 (kaçınılmaz — test sonu horizon'a giriyor).
**Kural: 1d'de 60-bar sonucu raporlanmayacak, 20 veya 40 kullanılacak.**

---

## D7 — Mantıksal çelişki ✅

| Kontrol | Sonuç |
|---|---|
| RSI band toplamı = RSI dolu bar | ✅ eşit |
| RSI <0 veya >100 | 0 ✅ |
| `atr_pct` ≤ 0 | 0 ✅ |
| `bb_width` > 5 (aşırı) | 0 ✅ |
| `rvol` > 50 | 0 ✅ |
| `hv_percentile` ∈ [0,1] | 0,004–1,000 ✅ |
| Teknik kolonlarında NaN | 0 ✅ |
| Aynı barda engulf_bull **ve** engulf_bear | **0** ✅ |
| Aynı barda üç asker **ve** üç karga | **0** ✅ |

---

## Denetim sonrası durum

| | |
|---|---|
| Test sayısı | **108 geçti** (2 yeni: horizon ve unlabeled kuyruk) |
| Düzeltilen hata | 1 kritik (D6), 1 tanım netleşmesi (D2) |
| Açık uyarı | D5: dönem etkisi — ölçümde zorunlu kontrol |
| Ölçüme hazır | ✅ |

### Ölçüm sırasında zorunlu kurallar (denetimden doğdu)

1. **1d'de 60-bar ufku raporlanmaz** — 20 veya 40 kullanılır (D6)
2. **Her sonuçta yön simetrisi** — bull/bear aynı işaretliyse `piyasa_artefakti` (D5)
3. **Her sonuçta dönem XU100 getirisi** — dönem etkisi ayrıştırılmadan yorum yok (D5)
4. **`unlabeled` barlar hiçbir ölçüme girmez** (D6)
5. **n<30 hücre = `örnek yetersiz`**, sonuç değil (D4)
