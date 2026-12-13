# Zaman bölme karşılaştırması — rank vs ortak takvim

**Durum:** S0/D1 ilk sonucu. Keşifsel, betimleyicir; işlem tavsiyesi değildir.
**Üretim:** `.venv/bin/python -m tools/compare_time_splits`
**Girdi:** `research/measurements/attempts/attempt_events.csv` (112.790 olay, 4 periyot)
**Tarih:** 12 Aralık 2026

## Soru

`regime-conditioning` bulgusu: birçok ölçüm `time_split`'i **her sembolün kendi
olay sırasına göre** rank'ler. Bu, "test dönemi"nin tüm sembollerde aynı takvim
aralığına denk gelmesini garanti etmez. Bu araç aynı olay tablosunda iki bölmeyi
yan yana uygular ve dönemler arası işaret tutarlılığını karşılaştırır.

- `rank` = eski sembol-bazlı bölme (dosyadaki `time_split` ile birebir aynı;
  `rank_matches_stored_column: true`).
- `calendar` = `replayman/time_split.py::calendar_time_split`, periyot içinde
  tüm semboller arası ortak takvim; horizon kadar geri kaydırılmış, kuyruk
  `unlabeled`.

## Ana sayılar

| Ölçüm | Değer |
|---|---:|
| Hücre (periyot × ufuk × olay × yön) | **60** |
| Her iki bölmeyle de test işareti hesaplanabilen | 60 |
| **Test işareti farklı (rank ≠ calendar)** | **19 / 60 = %31,7** |
| Rank: train→test aynı işaret (kararlı) | 12 / 60 = %20 |
| Calendar: train→test aynı işaret (kararlı) | 9 / 60 = %15 |
| Yalnız rank kararlı, calendar kararsız | 7 |
| Yalnız calendar kararlı, rank kararsız | 4 |
| İkisi de kararlı | 5 |
| İkisi de kararsız | 44 |

### Periyot bazında anlaşmazlık

| Periyot | Hücre | Test işareti farklı | Rank kararlı | Calendar kararlı |
|---|---:|---:|---:|---:|
| 1d | 12 | **6** | 4 | 3 |
| 1h | 16 | **6** | 2 | 2 |
| 2h | 16 | 3 | 2 | 1 |
| 4h | 16 | 4 | 4 | 3 |

### Ufuk bazında anlaşmazlık

| Ufuk | Hücre | Test işareti farklı |
|---|---:|---:|
| 5 bar | 16 | **10** |
| 20 bar | 16 | 6 |
| 40 bar | 16 | 2 |
| 60 bar | 12 | 1 |

Kısa ufuklarda bölme yöntemine duyarlılık daha yüksek.

## Somut örnekler

**1d · 40 bar · `new_extreme_failure` · yön `down`**

| Bölme | train medyan | test medyan | Görünüm |
|---|---:|---:|---|
| rank | +%4,15 | +%0,88 | "kararlı pozitif" |
| calendar | +%4,27 | **−%2,60** | **ters dönüyor** |

Rank bölmeyle "kararlı" görünen bu hücre, ortak takvimde testte negatife
dönüyor. Yani rank'ın kararlılığı kısmen bölme artefaktıdır.

Diğer örnekler (rank kararlı, calendar kararsız): `2h/5b success up`,
`4h/20b success down`, `4h/40b failure down`, `4h/60b success down`.

## Okunuş

1. **Bölme yöntemi sonucu değiştiriyor:** 60 hücrenin 19'unda test işareti iki
   bölme arasında farklı. Bunlar, `time_split`'in sembol sırasına göre olmasının
   doğrudan sonucudur; "test dönemi" tek bir takvim dönemi değildir.
2. **Takvim düzeltmesi kararlılık üretmiyor:** calendar kararlılık oranı rank'ten
   yüksek değil (%15 vs %20). Bu, bulguyü güçlendirir: etki **gerçekten**
   kararsız/rejim-güdümlü; bölme düzeltmesi karşılaştırmayı *geçerli* kılar ama
   kural üretmez. Tam da bağlam-öncelikli sistemin gereklilik gerekçesi.
3. **Kısa ufuklar daha hassas:** 5 bar'da 10/16 anlaşmazlık. Ufuk bilinmeden
   bölme/sonuç karşılaştırması yapılamaz.

## Sınırlar

- Tek ölçüm (`attempts`) ve tek test dönemi; maliyet, spread, kurumsal işlem
  filtresi yok.
- Calendar test penceresi horizon kadar geri kaydırıldığı için test örnekleri
  rank'ten farklıdır; bu, karşılaştırmanın parçasıdır.
- İşaret "kararlılık" n≥30 örnekli hücrelerle hesaplanır; n<30 hücreler hariç.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `comparison_long.csv` | periyot × ufuk × olay × yön × bölme × dönem: n, medyan, pozitif oran |
| `comparison_wide.csv` | her hücre için iki bölmenin train/val/test medyanları ve kararlılık bayrakları |
| `summary.json` | sınır tarihleri, bars_per_day, sayılar |

**Sonraki adım:** aynı modülü diğer ölçümlere uygulamak ve `strategy_schema.py`'ye
`common_calendar` + `split_dates` doğrulayıcısını eklemek. Bkz.
`research/plans/baglam-oncelikli-atk-sistemi.md` S0.
