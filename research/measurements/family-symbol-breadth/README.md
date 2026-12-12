# Aile bazında sembol yaygınlığı (breadth) — "her veri için hangi koşulda çalışıyor?"

**Durum: keşif denemesi. Yeni kural adayı üretmedi. İki önemli yöntem bulgusu var.**

## Soru

Kullanıcının sorusu: "Elimizde bir sürü veri var (EMA, RSI, volatilite vb.). Her veri için bir
sistem bulsak, test ederek şunu diyebilsek: *bu veri, kitaptan alınan şu kural, şu koşulda en
iyi çalışıyor.*"

Bu, tek bir sembol veya tek bir dönemde iyi görünen bir kuralı **dürüst şekilde** seçmenin
yolu: kuralın 100 hissenin kaçında tutarlı olduğuna bakmak. Repo bunu `research-process.md`
içinde zaten istiyor ("olumlu sembol oranı raporlanır") ama ölçümlerin çoğunda uygulanmamış.

## Veri

9 aile × 100 hisse, sembol bazında 60 bar XU100-aşırı medyan (`symbol_results.csv`):

| Aile | Dosya |
|---|---|
| momentum | `cilt1-momentum/symbol_results.csv` |
| trend | `cilt1-trend-systems/symbol_results.csv` |
| volatility | `cilt1-volatility/symbol_results.csv` |
| level-tools | `cilt1-level-tools/symbol_results.csv` |
| drawing | `cilt1-drawing-tools/symbol_results.csv` |
| MA | `cilt1-moving-averages/symbol_results.csv` |
| vwap | `cilt1-volume-vwap/symbol_results.csv` |

(`cilt2-swing-geometry/symbol_results.csv` farklı şemada olduğu için dışlandı.)

Kriter: en az 30 sembolde test edilmiş (n≥5 olay/sembol) olaylar. Çalıştırma:
`python3 research/measurements/family-symbol-breadth/aile_sembol_testi.py`

## Bulgu 1: Yön simetrisi — piyasa artefaktı testi

Aynı ailede **up** ve **down** olaylarını karşılaştırdık. Momentum, 1h, 60 bar:

| Olay | Sembol | Pozitif oran | Medyan |
|---|---:|---:|---:|
| `macd_signal_down` | 100 | %68,0 | +%0,60 |
| `macd_signal_up` | 100 | **%29,0** | −%0,60 |
| `rsi_above_70` | 100 | %75,0 | +%1,68 |
| `rsi_below_30` | 100 | **%47,0** | −%0,11 |
| `stoch_cross_down_80` | 100 | %74,0 | +%0,81 |
| `stoch_cross_up_20` | 100 | **%37,0** | −%0,54 |

Down olayları %67–75 pozitif, up olayları %29–47. Bu **simetri**, kuralın bilgi taşıdığını
değil **piyasa döneminin tek yönlü olduğunu** gösterir: BIST 2026'da yükseldi, dolayısıyla
"düşüş" olaylarının hepsi XU100-aşırı pozitif çıktı. Aynı etki `regime-conditioning`
ölçümünde de bulundu (train +%30,2 / test −%11,3).

**Sonuç:** XU100-aşırı medyan, tek bir beta ile nötrlüyor ve piyasa trendi yüksekken
"aşağı" olayların tamamı mekanik olarak pozitif görünür. Yön simetrisi kontrolü zorunludur.

## Bulgu 2: 196 olayın dağılımı — çoğunluk "çalışmıyor"

| Grup | Olay sayısı | Oran |
|---|---:|---:|
| Sembollerin ≥%60'ında **pozitif** | 61 | %31 |
| Sembollerin ≥%60'ında **negatif** | **94** | **%48** |
| Karışık (~%50) | 41 | %21 |

Yani test edilebilir olayların **yarısı sembollerin çoğunda negatif**, üçte biri pozitif.
"Her veri için bir sistem bulunabilir" iddiası bu veriyle **desteklenmiyor**: verinin
çoğunluğu sistematik olarak ters yönde çalışıyor.

En negatif ve en pozitif uçlar:

| En negatif | Pozitif oran | En pozitif | Pozitif oran |
|---|---:|---|---:|
| drawing 1h regression_upper_break | %18 | volatility 1h bb_reentry_down | %79 |
| volatility 1h bb_break_up | %18 | volatility 2h bb_reentry_down | %76 |
| vwap 1h rvol_high_up | %21 | momentum 1d rsi_above_70 | %76 |
| trend 1h adx_trend_up | %22 | momentum 1h rsi_cross_70_down | %75 |
| level-tools 2h confirmed_resistance_break | %24 | momentum 1h rsi_above_70 | %75 |

Dikkat: en pozitiflerin **tamamı down**, en negatiflerin **tamamı up** olayı. Bu, Bulgu 1'in
doğrudan sonucudur; "en iyi koşul" listesi piyasa yönünün yeniden adlandırılmış hâlidir.

## Bulgu 3: Periyot, gerçek ve kullanılabilir bir koşul

Aynı olayın dört periyotta davranışı (sembollerin pozitif oranı):

| Olay | 1h | 2h | 4h | 1d |
|---|---:|---:|---:|---:|
| `rsi_above_70` | %75,0 | %72,0 | %73,5 | %75,9 |
| `bb_reentry_down` | %79,0 | %76,0 | %68,0 | %67,0 |
| `stoch_cross_down_80` | %74,0 | %73,0 | %68,0 | %68,1 |

Pozitif oran periyotlar arasında **kararlı** (%67–79). Sembol yaygınlığı düşmüyor. Bu,
kullanıcının "hangi koşulda en iyi çalışıyor" fikrinin **ölçülebilir ve işleyen** tek parçası:
periyot koşulu gerçek bir ayrıştırma sağlıyor, yön koşulu sağlamıyor.

Medyan büyüklüğü periyotla artıyor (+%0,79 → +%5,69) ama bu, bar süresinin uzamasının
doğal sonucudur; oranlar karşılaştırılabilir, mutlak büyüklükler değil.

## Karar

- "Her veri için hangi koşulda en iyi çalışıyor" sorusu **periyot boyutunda** cevaplanabilir:
  `devam_et_ornek_sinirli`.
- **Yön ve sembol** boyutunda cevaplanamaz: pozitif sonuçlar piyasa dönemiyle karışıyor
  (`piyasa_artefakti_riski`). XU100-aşırı nörtleme tek beta ile yetersiz.
- 196 olayın %48'i sembollerin çoğunda negatif; "her veri bir sistem üretir" varsayımı
  bu veriyle desteklenmiyor.
- Önerilen ek zorunluluk: her sonuçla birlikte **(a) yön simetrisi**, **(b) dönem piyasa
  getirisi**, **(c) sembol yaygınlığı** raporlanmalı. Üçü olmadan pozitif oran okunamaz.

## Dosyalar

- `aile_sembol_testi.py`: yeniden üretilebilir test
- `sonuc.txt`: tam çıktı

## Sınırlar

- Yalnız 60 bar ufku ve 7 aile kullanıldı; Cilt 2 aileleri (mum, baskı, sıkışma) bu şemada
  sembol kırılımı taşımıyor.
- `symbol_results.csv` yalnız medyan taşıyor; sembol başına olay sayısı düşükse (n=5) medyan
  gürültülü olabilir.
- Periyotlar bağımsız değil: 1h barlar 2h/4h'ın içinde. Periyot koşulu bu yüzden gerçek bir
  bağımsız bilgi değil, çözünürlük farkı.
