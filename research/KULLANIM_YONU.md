# KULLANIM YÖNÜ — sonuçların yorumu ve önerilen yön

**Tarih:** 13 Aralık 2026
**Kapsam:** Bu projenin ürettiği veri, bilgi ve ölçüm sonuçlarının toplu yorumu.
**Konu:** Bunların ne anlama geldiği ve projenin nereye gitmesi gerektiği.

> **S2–S4 güncellemesi (13 Aralık 2026):** Koşullu ölçüm (S2), karar ledger'ı
> (S3) ve replay/ekran (S4) tamamlandı. İki olay tablosunda da **validated hücre
> yok** (kitap: 0/4.170; attempts: 0/5.192). Bar-testinde gözlenen anlamlılık,
> null simülasyonundan çok daha düşük (54 vs 2.780; 0 vs 2.471). Detaylar
> §8'de. Bu, "bağlam öncelikli" yönün doğrulanması değil, **sinyal iddialarının
> bu tabanla kaybolması**dır; ekran katmanı bu hâliyle geçerli.

> Bu belge yatırım tavsiyesi değildir ve işlem kararı üretmez. Proje sözleşmesi
> gereği ölçümler betimleyicidir.

---

## 0. Tek cümle

Proje, "kullanılabilir işlem kuralı" aramaktan çok **bağlam/risk ölçüm altyapısı**
üretti. Veriler kural **yok** dersin; ama aynı zamanda "kuralın tek başına değil,
**bağlama bağlı** olduğunu" da gösteriyor. Önerilen yön: sinyal arayışını
durdurup bu bağlam katmanını kullanılabilir bir ürüne dönüştürmek.

---

## 1. Üç katmanın durumu

### Veri katmanı — sağlam

- 125 varlık, 500 dosya, 558.121 bar, 4 periyot (1h/2h/4h/1d).
- `tools/audit_ohlcv` sonucu: hata/uyarı **0/0**; 1250/1250 görev tamam.
- **Sözleşme denetimi (E03–E12):** `tools/audit_data_contract` kapatıldı
  (E03–E08, E10–E12 `pass`); kanıtlar `research/specs/data-contract.md`.
  **E09 (veri günceliği) açık sınır:** son bar 13 Kasım 2026 (29 gün); bu
  sandbox canlı Yahoo indirmesi yapamaz. E09/E10 tanımsız kaldığı için veri
  günceliğine ve vadeli rollover'a atandı.

### Bilgi katmanı — tamam

- 778 sayfa, 2.228 atomik claim, 71 kural, 40 tema.
- `tools/audit_research_completion` → **PASSED**, 0 unresolved.
- Üç kitabın tamamı indekslendi; çelişen görüşler silinmedi.

### Ölçüm katmanı — çalışıyor, ama "kural" üretmedi

- ~376.000 bar, 30.000+ hücre; FDR, blok-permütasyon sıfır simülasyonu, küme
  testi (hisse/hafta), ufuk taraması, bağlam laboratuvarı, güç analizi.
- İlk "543 tutarlı hücre" iddiası → n≥100: **317** → FDR q<0,05: **5**.
  Beşinin hepsi 1h ve hepsi negatif.
- 4h/1d: sıfır simülasyonuyle **ayırt edilemiyor** (güç yetersiz). "Etki yok"
  değil, **"kanıt yok"**.
- Küme testi: `marubozu_bull` p=0,0033 ama 84 hissenin **29**'unda; 10 haftanın
  **6**'sında geçerli.

---

## 2. Dürüst okuma: bulguların altında ne var?

### 2.1 Çoklu karşılaştırma ve piyasa artefaktı

K2 (yön simetrisi) en temiz kanıt: test döneminde **4h ve 1d'de 8 teknik
ailesinin 8'i** bull ve bear için aynı işareti veriyor. Engulfing, harami, pin,
üç asker/karga, yıldız, marubozu — hepsi "aynı yönde pozitif". Bu, tekniklerin
bilgi taşımadığının doğrudan işaretidir.

### 2.2 Dönem/rejim karışması — en güçlü bulgu

- train XU100 **+%30,2** / test **−%11,3**.
- Neredeyse tüm "sinyal" bu iki dönem arasında **işaret değiştiriyor**.
- `regime-conditioning` denemesi: olay anı piyasa yönüne göre dilimleme bunu
  **çözmüyor**; çünkü `time_split` her sembolün kendi olay sırasına göre
  yapılıyor, **takvim tarihine göre değil**. Yani "test dönemi" tek bir piyasa
  dönemi değil.

**Bu, projenin en önemli metodoloji bulgusudur:** mevcut train/test sonuçları
dönemler arası karşılaştırma için güvenilir değil.

### 2.3 Bağlam gerçekten işe yarıyor (ama tek başına değil)

- Aynı teknik bir ortamda **+10 pp**, başka ortamda **−10 pp**.
- **15** "beklentinin tersi" FDR-geçen hücre (örn. MA50 altı + boğa marubozu
  → −14,6 pp).
- Ama: bağlamlar **sonradan seçildi**, tek bir test dönemi var, maliyet yok.

### 2.4 Volatilite rejimi — en tutarlı aday

Üç bağımsız yoldan aynı yere çıkıyor:

| Yol | Bulgu |
|---|---|
| Y1 FDR | `hv_percentile` 0,66–1,01 × `marubozu_bull` → −9,62 pp (q=0,011) |
| Y5 AUC | `hv_percentile` en tutarlı ayrıştırıcı (4h 0,387 / 1d 0,429, train ile aynı yön) |
| Bağlam laboratuvarı | yüksek volatilite bandı birden fazla hücrede geçti |

Hiçbir indikatör 0,65 AUC geçmiyor; yani **sıralama bilgisi** var, **karar
bilgisi** yok. Ama bu aday diğer 16 indikatörden belirgin şekilde önde.

### 2.5 Ufuk serbest değişken

- 5 bar vs 60 bar farklı sonuç; 4h'de 5 bar, 60 bardan **daha fazla bulgu** veriyor.
- Sabah yıldızı 5 barda, marubozu 60 barda çalışıyor.
- Tek bir ufuk seçmek kısa ufuklu teknikleri sistematik olarak kaçırıyor.

### 2.6 Yapı olayları — aday, kural değil

- 4h aşağı acceptance 60 bar: XU100-aşırı test medyanı ~**%1,4**, pozitif oran
  ~%55. Eğitim %2,83 → doğrulama/test %0,6–1,4.
- **Brüt ve maliyetsiz**; follow-through ile büyük ölçüde aynı olay kümesi;
  tek parametre değişimi genel avantaj yaratmadı.

---

## 3. Kullanılabilir varlıklar

| Varlık | Durum |
|---|---|
| OHLCV arşivi (558k bar, 4 periyot) | Kullanılabilir; E03–E12 kapatılmalı |
| 71 kural / 2.228 claim / 778 sayfa bilgi tabanı | Kullanılabilir |
| Bağlam veri setleri (emtia 7×110, endeks/kur 18×100, 10-mum reaksiyon, metal filtre) | Kullanılabilir (**betimleyici**) |
| Ölçüm boru hattı (FDR, null, küme, ufuk, bağlam) | Kullanılabilir |
| **Doğrulanmış işlem kuralı** | **YOK** |

---

## 4. Önerilen kullanım yönü

### 4.1 Birincil: bağlam/risk katmanını ürüne dönüştür

**Ne yapılıyor:** `research/plans/genel-baglam-sistemi.md` (kullanıcı onaylı plan)
üzerinden, mevcut bağlam ölçümlerini bir **karar destek / risk bağlamı katmanı**
olarak sunmak.

**Neden bu yön:**

1. Veri en çok bunu destekliyor: teknik tek başına bilgi taşımıyor; **teknik ×
   bağlam** hareketli. Bağlam, projenin en güçlü kaldıraç.
2. Kullanıcının onayladığı plan zaten bu: "bağlam/uyarı sistemi", emir açmaz,
   tavsiye üretmez.
3. Projenin en temiz bulgusuyle (bağlamsallık) birebir örtüşüyor.
4. Doğrulanmış kural gerektirmez; mevcut veri yeterlidir.

**Ne üretilir (özet):**

- Hisse bazında bağlam ekranı: kaynak (XU100, sektör, USD/TRY, emtia) × koşul →
  geçmişte "sonraki 10 mumda düşen / bilinen" oranı + **baz oran** + dönem + n +
  veri yaşı + sıçrama duyarlılığı.
- Her satırda **n ve örnek durumu** görünür; n<10 "örnek yetersiz" sayılır.
- Tek bir güven puanına veya otomatik al/sat kararına **indirgenmez**.
- Negatif/çelişen sonuçlar silinmez.

**Teslimat biçimi:** Supabase + Vercel bağlı; önce mevcut veriyle çalışan bir
prototip ekran, sonra veri akışı. (Planın aşama 5'i.)

### 4.2 İkincil: araştırma cephesi — volatilite rejimi (ön koşullu)

**Sırasıyla:**

1. `time_split`'i **takvim tarihine göre** yeniden bölmek ve tüm ölçümleri yeniden
   çalıştırmak.
2. Maliyet/kayma/kurumsal işlem filtresi eklemek.
3. Uzun tarih (birden fazla piyasa döngüsü) ve yeni gelen verilerle ileri doğrulama.
4. Sonra tek hipotez: **"mum tekniklerinin etkisi volatilite rejimine göre ters
   döner mi?"**

Bu hipotez, mevcut marubozu bulgusunun haftalar arası tutarsızlığını da
açıklayabilen tek aday. Ancak 1–3 adımlar tamamlanmadan **yeni kural adayı
ilan edilmez**.

### 4.3 Veri sözleşmesi E03–E12 — kapatıldı (13 Aralık 2026)

`tools/audit_data_contract.py` → `research/specs/data-contract.md`. E03–E08,
E10–E12 denetimle kapatıldı; **E09 (veri günceliği) açık sınır** — son bar
13 Kasım 2026 ve bu ortamda canlı indirme yapılamaz. Bu yüzden veri "araştırma
amaçlı" kalır; E09 kapanmadıkça "canlıya yakın" denmez.

---

## 5. Yapılmaması gerekenler

- 5 FDR hücresini "sinyal" olarak sunmak (hepsi 1h, hepsi negatif, 6/10 hafta).
- Tek bir 60-bar ufukla taramak (ufuk sonucu belirliyor).
- Sembol-bazlı `time_split` ile dönemler arası karşılaştırma yapmak.
- Maliyet öncesi brüt medyanlarla kârlılık/avantaj iddiası.
- Otomatik işlem, emir gönderme veya al/sat tavsiyesi üreten bir sistem.
- Tek bir test dönemini (düşen piyasa) genel kabul etmek.

---

## 6. Somut ilk adım ve kabul kriterleri

**S0 ilk sonucu (12 Aralık 2026):** `attempts` ölçümünde rank ve ortak takvim
bölmeleri **60 hücrenin 19'unda (%31,7) farklı test işareti** veriyor; rank
kararlılığı %20, calendar kararlılığı %15. Yani bölme düzeltmesi karşılaştırmayı
geçerli kılıyor ama kararlı kural üretmiyor — etki gerçekten rejim-güdümlü.
Ayrıntı: `research/measurements/time-split-comparison/README.md`.

**İlk adım:** `genel-baglam-sistemi.md` aşama 2–3'ü kullanarak mevcut
`market-context` + `macro-risk-screen` + `10bar-commodity-reactions` çıktılarından
tek hisse için bir **bağlam ekranı prototipi** üretmek (örnek: TUPRS, 4h).
Kriterler:

- Her satırda n, baz oran, dönem, veri yaşı ve örnek durumu görünsün.
- n<10 "örnek yetersiz", n≥10 "tarihsel uyarı" gibi **keyfi eşikler açıkça**
  etiketlensin.
- Eşzamanlı (`same`) ve sinyal-sonrası (`post_open`) ayrı gösterilsin.
- Kullanıcı bu ekranın ne anlama geldiğini ve ne anlam gelmediğini açıkça görsün.

**Araştırma kabul kriteri (4.2 için):** takvim-kesimli yeniden bölme + maliyet
sonrasında, adayın (a) üç dönemde aynı işaret, (b) yön simetrisini geçmesi,
(c) hisse kümesinde tutarlı olması, (d) n≥100 ile raporlanması. Bunların hepsi
olmadan "kural" denmez.

---

## 7. Kapanış

Projenin sonuçları "başarısızlık" değil, **doğru sorunun bulunması** hâlinde
değerlendirilmeli: BIST 100, ~376.000 bar ve 30.000+ hücrede, kitaptaki teknik
tanım tek başına sürekli bir avantaj üretmiyor. Sürekli olan şey **bağlama
bağlılık**. Bu nedenle bir sonraki adım, yeni sinyaller aramak değil, bağlamı
kullanılabilir bir katmana çevirmektir.

**Karar özeti:**

| Soru | Karar |
|---|---|
| Doğrulanmış kural var mı? | **Yok** |
| Veri katmanı kullanılabilir mi? | Evet, araştırma için (E03–E12 denetimi kapandı; E09 veri günceliği açık sınır) |
| Önerilen birincil yön | **Bağlam/risk katmanı ürünü** |
| Önerilen ikincil yön | Volatilite rejimi + metodoloji düzeltmesi |
| Ön koşul | Kaldırıldı (E09 canlı indirme ile kapanabilir) |

**Yeniden üretme / doğrulama:**

```
.venv/bin/python -m tools.audit_ohlcv
.venv/bin/python -m tools.audit_research_completion
.venv/bin/python -m tools.audit_multiple_testing --nulls 20
```

---

## 8. Koşullu ölçüm (S2) ve ledger (S3) sonuçları

**Ön kayıt:** `research/specs/conditional-measurement-plan.json` (dondurulmuş,
13 Aralık 2026). Birim: `(bağlam × bant × olay × tez yönü × ufuk)`.

**Yöntem:** Her hücre için iki taban ayrıştırıldı. Birincisi olayların kendisi
(eski davranış); ikincisi, aynı (periyot, bağlam, bant, dönem) içindeki
**olay olmayan barların** tez yönüne göre pozitif oranı. Küme testi hisse
bazında "olay oranı − taban oranı" farkının t-testi + BH-FDR. Maliyet
0,0025; null 20 permütasyon; her permütasyonda aynı boru hattı yeniden koştu.

| Veri seti | Hücre | bar FDR q<0,05 | null bar | küme FDR q<0,05 | null küme |
|---|---:|---:|---:|---:|---:|
| `book-batch1` (1h,4h) | 4.170 | 54 | 2.780 | 853 | 1.634 |
| `attempts` (1h,2h,4h,1d) | 5.192 | 0 | 2.471 | 680 | 1.061 |

**Yorum:** Bar testinde "anlamlılık" null'un çok altında — yani bu olay
tablolarında, olayın bağlam bandı içinde olay-olmayan barlardan ayrı bir
işareti yok. Küme testi de null'un üstünde değil; hisse-bazında taban
zayıf olduğu için tek başına kapı sayılmaz. Daha önceki kitap-tablosu FDR
bulguları, **olaylar arası yön ayrımına** dayanıyordu; bu tabanla
kayboluyor.

**Ledger (S3):** `research/measurements/conditional/decision-ledger.csv` ve
`.../conditional-attempts/decision-ledger.csv`.

| Veri seti | validated | context_required | chance_like | negative | örnek yetersiz |
|---|---:|---:|---:|---:|---:|
| `book-batch1` | **0** | 143 | 2.618 | 101 | 1.308 |
| `attempts` | **0** | 291 | 1.670 | 299 | 2.932 |

`context_required` hücrelerinin **tümü test döneminde**; aynı hücrelerin
train/validation karşılıkları `chance_like`/`negative`. Tutarlılık kapısı
hiçbir hücreyi geçirmiyor; bu yüzden **strateji kartı üretilmedi**.

**Replay/ekran (S4):** `replayman/replay_contract.py` (8 test) ve
`tools/build_context_screen.py` →
`research/measurements/context-labels/<sembol>_<periyot>_screen.html`.
Ekranda bağlam dağılımları, ledger özeti, son olaylar (same kapanış vs
post_open sonraki açılış) ve veri yaşı ayrı görünür; tek güven puanı yok.
Toplam **131 test geçiyor**.

**Bu sonuçların anlamı:** "bağlam öncelikli" yön, "bağlamda doğrulanmış kural
var" anlamına gelmez. Ama bağlam **ölçüm/risk ekranı** olarak geçerli:
ekranın bulduğu şey "bu andaki bağlam"dır, "bu andaki sinyal" değil.
