# BAĞLAM LABORATUVARI

**240 bağlam** üretildi, 6,201 hücre test edildi.
**351** hücre FDR q<0,05 eşiğini geçti.

Bağlam = piyasanın o anki hâli (trend, volatilite, momentum, konum, hacim,
piyasa endeksi konumu ve bunların kesişimleri).

> Tavsiye değil. Betimleyici istatistik.

## 1. Kapsam

| Periyot | Bar | Hisse | Bağlam | Hücre |
|---|---:|---:|---:|---:|
| 1h | 217,993 | 100 | 60 | 1,599 |
| 2h | 93,608 | 100 | 60 | 1,597 |
| 4h | 43,754 | 100 | 60 | 1,561 |
| 1d | 21,095 | 100 | 60 | 1,444 |

## 2. Hangi bağlam ailesi daha üretken?

| Aile | Bağlam sayısı | Bar-gözlem | Ortalama taban |
|---|---:|---:|---:|
| Volatilite | 9 | 1,092,550 | %43.4 |
| Momentum | 8 | 1,105,346 | %42.9 |
| Konum | 6 | 725,700 | %43.2 |
| Piyasa | 5 | 531,549 | %43.9 |
| Bileşik: trend×piyasa | 4 | 109,402 | %44.3 |
| Bileşik: ADX×vol | 4 | 239,965 | %44.7 |
| Bileşik: trend×sıkışma | 4 | 228,579 | %43.3 |
| Bileşik: trend×vol | 4 | 150,584 | %44.5 |
| Hacim | 3 | 368,728 | %42.9 |
| MA konumu | 3 | 376,450 | %42.5 |
| Trend gücü | 3 | 366,050 | %43.1 |
| Trend | 3 | 376,450 | %42.3 |
| Supertrend | 2 | 371,250 | %38.6 |
| Sıkışma | 2 | 376,450 | %42.7 |

### FDR'yi geçen bulguların aile dağılımı

| Aile | Bulgu | Ortalama lift | En büyük |
|---|---:|---:|---:|
| Momentum | 65 | -0.02 pp | 14.33 pp |
| Volatilite | 62 | +0.59 pp | 15.05 pp |
| Piyasa | 38 | +0.24 pp | 12.14 pp |
| Konum | 37 | -0.09 pp | 14.60 pp |
| MA konumu | 25 | -0.66 pp | 13.81 pp |
| Hacim | 18 | -0.24 pp | 9.79 pp |
| Supertrend | 17 | -0.56 pp | 10.47 pp |
| Trend | 17 | -0.12 pp | 12.63 pp |
| Sıkışma | 15 | -1.29 pp | 7.40 pp |
| Bileşik: trend×sıkışma | 14 | -0.85 pp | 13.53 pp |
| Trend gücü | 14 | +0.23 pp | 10.15 pp |
| Bileşik: ADX×vol | 13 | -5.51 pp | 15.84 pp |
| Bileşik: trend×piyasa | 11 | +5.68 pp | 13.63 pp |
| Bileşik: trend×vol | 5 | -4.20 pp | 11.42 pp |

## 3. Gürültü kontrolü

Aynı boru hattı, sonuç etiketi blok-permüte edilerek çalıştırıldı.

| Periyot | Gerçek q<0,05 | Null medyan | Null maks | Karar |
|---|---:|---:|---:|---|
| 1h | **253** | 0 | 5 | ✅ sinyal var |
| 2h | **139** | 0 | 6 | ✅ sinyal var |
| 4h | **3** | 0 | 0 | ✅ sinyal var |
| 1d | **1** | 0 | 2 | ❌ ayırt edilemez |

**Null'da medyan 0 bulgu.** Yani bir şey bulunduğunda tesadüf değil.

## 4. En güçlü 25 bulgu

| Periyot | Bağlam | Teknik | n | Lift | q |
|---|---|---|---:|---:|---:|
| 1d | ADX güçlü ∧ düşük vol | Üç siyah karga | 120 | **-15.84 pp** | 0.025 |
| 1d | Düşük volatilite | Ayı marubozu | 129 | **-15.05 pp** | 0.023 |
| 2h | MA50 altı | Boğa marubozu | 280 | **-14.60 pp** | 0.000 |
| 2h | Stoch düşük | Boğa marubozu | 128 | **-14.33 pp** | 0.026 |
| 2h | MA altı | Boğa marubozu | 219 | **-13.81 pp** | 0.003 |
| 4h | yükseliş ∧ XU100 altı | Sıkışma kırılım ↓ | 149 | **+13.63 pp** | 0.024 |
| 1d | ADX zayıf ∧ düşük vol | 3 yeşil mum | 174 | **-13.54 pp** | 0.019 |
| 2h | düşüş ∧ sıkışma var | 3 yeşil mum | 130 | **+13.53 pp** | 0.043 |
| 2h | RSI düşük | Boğa marubozu | 213 | **-13.38 pp** | 0.004 |
| 1h | düşüş ∧ XU100 üstü | 3 yeşil mum | 152 | **+13.10 pp** | 0.031 |
| 1d | ADX güçlü ∧ düşük vol | 3 kırmızı mum | 269 | **-12.88 pp** | 0.009 |
| 2h | düşüş ∧ sıkışma yok | Boğa marubozu | 262 | **-12.84 pp** | 0.002 |
| 1d | yükseliş ∧ XU100 üstü | Sıkışma kırılım ↓ | 171 | **+12.66 pp** | 0.025 |
| 2h | Düşüş trendi | Boğa marubozu | 305 | **-12.63 pp** | 0.001 |
| 2h | yükseliş ∧ XU100 altı | Sıkışma kırılım ↓ | 152 | **+12.42 pp** | 0.049 |
| 1d | HV düşük | Ayı marubozu | 172 | **-12.41 pp** | 0.033 |
| 1d | MA50 altı | Üst sonda reddi | 194 | **+12.17 pp** | 0.023 |
| 2h | XU100 20bar düşüş | Boğa marubozu | 217 | **-12.14 pp** | 0.013 |
| 1d | RSI düşük | Üst sonda reddi | 166 | **+11.86 pp** | 0.044 |
| 2h | yükseliş ∧ XU100 altı | Üst sonda reddi | 185 | **+11.61 pp** | 0.042 |
| 1h | düşüş ∧ düşük vol | Boğa marubozu | 193 | **-11.42 pp** | 0.033 |
| 2h | XU100 MA altı | Boğa marubozu | 229 | **-10.61 pp** | 0.032 |
| 2h | Supertrend ↑ | 3 yeşil mum | 288 | **+10.47 pp** | 0.013 |
| 1d | ADX orta | Alt sonda reddi | 334 | **+10.15 pp** | 0.011 |
| 1d | XU100 MA civarı | Sıkışma kırılım ↑ | 301 | **-10.06 pp** | 0.020 |

## 5. Hangi bağlam en çok bulgu veriyor?

| Aile | Bağlam | Bulgu | Ortalama lift | En büyük |
|---|---|---:|---:|---:|
| Piyasa | **XU100 MA civarı** | 19 | +0.12 pp | 10.06 pp |
| MA konumu | **MA civarı** | 17 | +0.34 pp | 8.14 pp |
| Volatilite | **Normal volatilite** | 15 | +2.68 pp | 6.79 pp |
| Momentum | **MACD pozitif** | 13 | -0.19 pp | 8.22 pp |
| Momentum | **RSI düşük** | 13 | -0.26 pp | 13.38 pp |
| Supertrend | **Supertrend ↓** | 12 | -0.40 pp | 5.01 pp |
| Momentum | **Stoch düşük** | 12 | -0.09 pp | 14.33 pp |
| Konum | **BB alt** | 10 | +0.99 pp | 8.12 pp |
| Momentum | **MACD negatif** | 10 | +1.19 pp | 6.11 pp |
| Volatilite | **Düşük volatilite** | 10 | -1.75 pp | 15.05 pp |
| Volatilite | **ATR orta** | 10 | +0.94 pp | 6.35 pp |
| Volatilite | **HV düşük** | 10 | -1.77 pp | 12.41 pp |

## 6. Hangi teknik bağlama en duyarlı?

Aynı tekniğin farklı bağlamlardaki lift aralığı. Açıklık büyükse teknik
ortamdan bağımsız yorumlanamaz.

| Periyot | Teknik | En kötü | En iyi | Açıklık | Bağlam |
|---|---|---:|---:|---:|---:|
| 1d | Çekiç | -11.1 pp | +12.2 pp | **23.3 pp** | 54 |
| 1d | Sıkışma kırılım ↓ | -10.1 pp | +12.7 pp | **22.7 pp** | 54 |
| 1d | Ayı marubozu | -15.1 pp | +7.0 pp | **22.1 pp** | 51 |
| 1d | 3 yeşil mum | -13.5 pp | +7.5 pp | **21.0 pp** | 51 |
| 1d | Üst sonda reddi | -7.8 pp | +12.2 pp | **19.9 pp** | 53 |
| 1d | Üç siyah karga | -15.8 pp | +3.8 pp | **19.7 pp** | 55 |
| 2h | Sıkışma kırılım ↓ | -7.2 pp | +12.4 pp | **19.7 pp** | 58 |
| 4h | Sıkışma kırılım ↓ | -6.0 pp | +13.6 pp | **19.6 pp** | 55 |
| 1d | Sabah yıldızı | -8.4 pp | +10.9 pp | **19.4 pp** | 41 |
| 1d | Uzun kırmızı | -14.1 pp | +5.3 pp | **19.4 pp** | 58 |
| 2h | Boğa marubozu | -14.6 pp | +3.8 pp | **18.4 pp** | 53 |
| 4h | Sabah yıldızı | -8.9 pp | +9.4 pp | **18.3 pp** | 55 |
| 4h | Alt sonda reddi | -9.6 pp | +8.4 pp | **18.0 pp** | 59 |
| 1d | 3 kırmızı mum | -12.9 pp | +4.5 pp | **17.4 pp** | 58 |
| 4h | Akşam yıldızı | -8.4 pp | +8.6 pp | **16.9 pp** | 57 |

## 7. Beklentinin tersine çalışan kombinasyonlar

Tekniğin adı neyi ima ediyorsa tersini yapan, FDR'yi geçen hücreler.

| Periyot | Bağlam | Teknik | Beklenen | Bulunan | q |
|---|---|---|---:|---:|---:|
| 2h | MA50 altı | Boğa marubozu | yukarı | **-14.60 pp** | 0.000 |
| 2h | Stoch düşük | Boğa marubozu | yukarı | **-14.33 pp** | 0.026 |
| 2h | MA altı | Boğa marubozu | yukarı | **-13.81 pp** | 0.003 |
| 4h | yükseliş ∧ XU100 altı | Sıkışma kırılım ↓ | aşağı | **+13.63 pp** | 0.024 |
| 1d | ADX zayıf ∧ düşük vol | 3 yeşil mum | yukarı | **-13.54 pp** | 0.019 |
| 2h | RSI düşük | Boğa marubozu | yukarı | **-13.38 pp** | 0.004 |
| 2h | düşüş ∧ sıkışma yok | Boğa marubozu | yukarı | **-12.84 pp** | 0.002 |
| 1d | yükseliş ∧ XU100 üstü | Sıkışma kırılım ↓ | aşağı | **+12.66 pp** | 0.025 |
| 2h | Düşüş trendi | Boğa marubozu | yukarı | **-12.63 pp** | 0.001 |
| 2h | yükseliş ∧ XU100 altı | Sıkışma kırılım ↓ | aşağı | **+12.42 pp** | 0.049 |
| 2h | XU100 20bar düşüş | Boğa marubozu | yukarı | **-12.14 pp** | 0.013 |
| 1h | düşüş ∧ düşük vol | Boğa marubozu | yukarı | **-11.42 pp** | 0.033 |
| 2h | XU100 MA altı | Boğa marubozu | yukarı | **-10.61 pp** | 0.032 |
| 1d | ADX orta | Alt sonda reddi | aşağı | **+10.15 pp** | 0.011 |
| 1d | XU100 MA civarı | Sıkışma kırılım ↑ | yukarı | **-10.06 pp** | 0.020 |

**15** ters bulgu. Bunlar "teknik adı" ile "veri" arasındaki
en büyük kopukluklar.

## 8. Nasıl okunur — üç örnek

**1d · ADX güçlü ∧ düşük vol ∧ Üç siyah karga**
→ Bu bağlamda teknik görüldüğünde sonraki dönem **aşağı** yönlü
  sapma -15.84 pp (bağlam içi taban %58.3, teknikli %42.5, n=120).

**1d · Düşük volatilite ∧ Ayı marubozu**
→ Bu bağlamda teknik görüldüğünde sonraki dönem **aşağı** yönlü
  sapma -15.05 pp (bağlam içi taban %52.3, teknikli %37.2, n=129).

**2h · MA50 altı ∧ Boğa marubozu**
→ Bu bağlamda teknik görüldüğünde sonraki dönem **aşağı** yönlü
  sapma -14.60 pp (bağlam içi taban %42.5, teknikli %27.9, n=280).

## 9. Sınırlar ve uyarılar

1. **Bağlam seçimi sonradan yapıldı.** 240 bağlam denendi, FDR uygulandı ama
   bağlamları **biz seçtik**. Seçilmemiş başka bir bağlam daha iyi olabilir.
2. **1d'de güç yetersiz** — null'la ayırt edilemiyor (1 bulgu, null maks 2).
3. **Tek test dönemi**, piyasa düşüyordu. Aynı bağlamlar yükselen piyasada
   test edilmedi.
4. **İşlem maliyeti yok.** ±10 pp lift, %0,1 komisyon + kayma sonrası
   küçülebilir.
5. **Bileşik bağlamlarda örnek daralıyor.** n=100-350 arası hücreler var;
   bunlar `ipucu` sınırında.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `BAGLAM_tarama.csv` | tüm hücreler (bağlam × teknik × periyot) |
| `BAGLAM_bulgular.csv` | FDR q<0,05 geçenler |
| `BAGLAM_liste.csv` | üretilen bağlamların listesi |
| `BAGLAM_sifir.json` | permütasyon sonuçları |