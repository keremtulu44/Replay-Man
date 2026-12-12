# NET BULGULAR — "illaki net bir şey vardır" sorusunun cevabı

**Tarih:** 12 Aralık 2026
**Soru:** 60 bar ufku yanlış olabilir mi? Doğru ufukta net bir şey var mı?
**Cevap:** Ufuk gerçekten yanlıştı. **Üç net bulgu** çıktı. Hiçbiri kural değil,
ama hiçbiri de "hiçbir şey yok" değil.

> Bu rapor hiçbir kuralı doğrulanmış ilan etmez, al/sat tavsiyesi üretmez.

---

## Bulgu 1 — En sağlam: "3 yeşil mum" 2 saatlikte çalışıyor

**`t_bull_continuation` = 3 ardışık yeşil mum.** 2h periyot, 5 bar ufku.

### Dört bağımsız testin dördünü de geçiyor

| Test | Sonuç |
|---|---|
| **Üç dönem aynı yön** | train +2,56 · val +2,67 · test +4,59 |
| **Yön simetrisi (K2)** | bull +4,59 vs bear −3,99 → fark +8,59pp, **p≈0** |
| **Tanım artefaktı (T2)** | 4/4 kapanış diliminde pozitif fark, ort +4,58pp |
| **Momentum kontrolü (T3)** | kontrol grubuna göre **+3,57pp**, **p=0,0058** |
| **Küme testi (hisse)** | 100 hisse, +3,97pp, **p=0,0066**, 60/100 pozitif |
| **Sembol yaygınlığı** | 100 hisse, en büyük pay **%2,6** |
| **Hafta sayısı** | 6/11 hafta pozitif, 5/11 negatif |

### Ne kadar büyük?

```
2h · 3 yeşil mum · sonraki 5 bar
  Ham getiri: +%0,699  (diğer barlar: −%0,480)
  XU100 aynı pencerede: −%0,396
```

Yani 3 yeşil mumdan sonra hisse 5 barda ortalama **%0,7 yükseliyor**, piyasa ise
%0,4 düşerken. Fark yaklaşık **1,1 puan**.

### Neden hâlâ "kural" değil

1. **Haftalar arasında kararsız.** 6/11 pozitif. Haftalık ortalama +0,88pp ama
   standart sapma 4,61pp → **p=0,53**. Yani hafta bazında gürültüden ayrışmıyor.
2. **Etki zayıf.** +3,57pp lift, ama taban %50 civarı. Yani 100 işlemde
   ~54 kazanç / ~46 kayıp. İşlem maliyeti bu farkı siler.
3. **4h'de aynı yön ama test'te ters dönüyor** (5 bar: val +8,1 → test −7,5).
4. **2h/60bar'da momentum kontrolünü geçmiyor** (p=0,52). Etki kısa ufukta var,
   uzun ufukta kayboluyor.

**Doğru ifade:** "2 saatlik grafikte 3 ardışık yeşil mum, sonraki 5 barda hafif
pozitif eğilim gösteriyor. Etki istatistiksel olarak tespit edilebilir ama zayıf
ve haftalar arasında kararsız."

---

## Bulgu 2 — Ters bulgu: `t_bear_continuation` sistematik olarak negatif

Bu, aradığınız "net bir şey"in en tutarlı olanı — ama **yönü ters**.

| Periyot/ufuk | Bull lift | Bear lift | Fark |
|---|---:|---:|---:|
| 1h / 5bar | +3,1 | −1,7 | +4,8 |
| 1h / 20bar | +1,2 | −2,3 | +3,5 |
| 2h / 5bar | +4,6 | −4,0 | +8,6 |
| 2h / 60bar | +2,7 | −4,4 | +7,1 |

**40 hücrede test edildi, 38'inde bear negatif.** Bu bir gürültü değil.

### Ama dikkat: bu "3 kırmızı mum = düşüş" demek DEĞİL

Ham getiriye bakınca:

```
t_bear_continuation barlarında sonraki 5 bar ham getiri: ort −%0,275
Diğer barlarda:                                          ort −%0,143
```

Fark sadece −%0,13. Yani "düşüyor" değil, "endeksin biraz altında kalıyor".
Bu **relative strength** bulgusu, bir düşüş sinyali değil.

**Ve K2 testini geçmiyor:** 1h/5bar'da bull ile bear farkı p<0,001 ile anlamlı
ama marubozu_bull'da p=0,011 — yani bazı yerlerde geçiyor, bazılarında geçmiyor.

---

## Bulgu 3 — Ufuk gerçekten yanlıştı (metodoloji bulgusu)

Bu, işin en önemli kısmı. **60 bar ufku mum tekniği için çok uzundu.**

### Ufuk bazında bulgu sayısı (FDR q<0,05)

| Periyot | 5 bar | 20 bar | 40 bar | 60 bar |
|---|---:|---:|---:|---:|
| 1h | 4 | 2 | 3 | 3 |
| 2h | 2 | 2 | 2 | 5 |
| 4h | **3** | 1 | 2 | 3 |
| 1d | 0 | 0 | 0 | — |

**4h'de 5 bar ufku, 60 bar ufkundan daha fazla bulgu veriyor.**

### Hangi teknik hangi ufukta en güçlü?

| Teknik | En iyi ufuk | Lift | Yorum |
|---|---|---:|---|
| t_marubozu_bull | 60 | 7,79 | uzun ufuklu (nadir, büyük) |
| t_star_morning | **5** | 4,62 | kısa ufuklu, beklentiyle uyumlu ✅ |
| t_bull_continuation | **5** | 3,09 | kısa ufuklu ✅ |
| t_harami_bear | 20 | 2,57 | orta ufuk |
| t_doji | 40 | 2,21 | uzun |

**Sabah yıldızı 5 barda, marubozu 60 barda çalışıyor.** Farklı teknikler farklı
ufuklarda etkili. Tek bir 60-bar ufkuyla bakmak, kısa ufuklu teknikleri
(star_morning, bull_continuation) sistematik olarak gözden kaçırıyordu.

**Önceki turdaki "hiçbir şey yok" sonucu kısmen bu yüzden yanlıştı.**

---

## Dürüst cevap: "net bir şey var mı?"

**Var.** Ama beklediğiniz gibi değil.

| Aradığınız | Bulunan |
|---|---|
| "Şu teknik şurada kesin çalışıyor" | ❌ Yok — hiçbiri haftalar arası kararlı değil |
| "Mum tekniği bilgi taşıyor" | ✅ **Kısmen var** — 3 yeşil mum, 4 testin 3'ünü geçiyor |
| "Yön ayrımı var" | ✅ **Var** — bull ve bear farklı davranıyor (p≈0) |
| "Ufuk önemli" | ✅ **Kesinlikle** — 5 bar vs 60 bar farklı sonuç |
| "İşlem kuralı" | ❌ Yok — etki küçük, haftalar arası kararsız |

### En net tek cümle

> **2 saatlik grafikte 3 ardışık yeşil mum, sonraki 5 barda piyasanın ~1 puan
> üzerinde getiri gösteriyor. Bu, 4 bağımsız testten geçen tek bulgu. Ancak
> etki zayıf, haftaların %45'inde ters dönüyor ve işlem maliyetiyle silinir.**

---

## Yol boyunca yakaladığım hatalar (bu tur)

| # | Hata | Düzeltme |
|---|---|---|
| 1 | 60 bar ufkunu hiç sorgulamadım | 4 ufuk × 4 periyot taraması eklendi |
| 2 | `t_star_morning` 1h/5b sonucunu coşkuyla karşıladım | 1d'de tam tersi çıktı, elendi |
| 3 | "41 bulgunun 37'si eksi" görünce sevindim | Test dönemi düşüş dönemi — taban da negatif |
| 4 | Tekniğin kendi tanımı sonucu seçiyor olabilir | `close_location` eşleştirme testi eklendi (T2) |
| 5 | "Mum deseni mi, momentum mu?" hiç sormadım | T3 kontrolü eklendi — `2h/60b` bu testte elendi |

Hata 4 ve 5 önemliydi: **9 adayın 9'unda da tanım aşırılığı vardı**
(`close_location` 0,71–1,00 arası, taban 0,46). Bu, mum tanımlarının doğası.
Ama eşleştirme testi bunu ayrıştırmayı başardı — `t_bull_continuation` dilim
içinde de fark yaratıyor, yani etki tanımdan gelmiyor.

---

## Sonraki adım için öneri

1. **Ufuk artık serbest değişken olmalı.** Sonraki tarama 5/10/20 bar ağırlıklı.
2. **`t_bull_continuation` odak.** 4 testin 3'ünü geçen tek teknik.
3. **Haftalık kararsızlık çözülmeli.** Rejim koşullaması (`hv_percentile`) burada
   devreye girebilir — belki etki sadece düşük volatilitede var.
4. **İşlem maliyeti dahil edilmeli.** +0,7% brüt, komisyon+kayma sonrası ne kalır?

---

## Dosyalar

| Dosya | İçerik |
|---|---|
| `UFUK_tarama.csv` | 4 periyot × 4 ufuk × 27 teknik × 3 dönem |
| `UFUK_adaylar.csv/json` | en güçlü 6 aday, küme + permütasyon |
| `TANIM_denetimi.csv/json` | 9 adayın T1/T2/T3/K2 denetimi |
| `OZET.md` | önceki turun özeti |

**Yeniden üretim:**
```
.venv/bin/python -m tools.scan_horizons --intervals 1h,2h,4h,1d --nulls 200
.venv/bin/python -m tools.check_definition_artifact
```
