# Veri sorunu → etki matrisi

## 1h seansın ilk barının hacmi 0 yazılı

- **olculen_buyukluk**: ilk barı 0 olan seans 24.703/25.077; 1h barların ~%11,0'i 0 hacimli; 0 barlarda high≠low
- **kanit**: volume_profile.csv, first_bar_of_session.csv
- **etkilenen_calismalar**: cilt1-volume-vwap; cilt1-volume-profile; cilt2-volume-mtf; EV/AVWAP ve POC'a dayanan her yeni ölçüm
- **etki_turu**: Olay kirlenmesi: düşük hacim 19.5% (6345/32461), vwap_cross_up 24.4% (2988/12266), poc_cross_up 18.8% (2089/11130), avwap_cross_up 17.9% (5433/30429) sıfır hacimli barda tetikleniyor
- **bilinmeyenler**: 0 değerinin sağlayıcı tarafından 'işlem yok' mu, 'alan doldurulmadı' mı olduğu; kaynak API yanıtı depoda yok
- **oneri**: Eski sonuçlar korunur. Yeni çalışmalar `low_volume_flag(exclude_zero=True)` ve hacim kapısı kullanır; sıfır hacim 'nötr/düşük hacim' sayılmaz, tamamlanmaz.
- **durum**: işaretlendi (eski sonuç değişmedi)

## Seansın ilk barı dışındaki 0 hacimli barlar

- **olculen_buyukluk**: 57 bar (SASA 47, ENTRA 2, EGGUB/ENJSA/GLRMK/GLYHO 1)
- **kanit**: volume_profile.csv
- **etkilenen_calismalar**: aynı hacim ailesi; SASA özelinde tek sembol ölçümü
- **etki_turu**: Seyrek olay kirlenmesi; SASA'da seri bazlı sapma
- **bilinmeyenler**: Neden yalnız bu barlar 0 (işlem durması? veri boşluğu?)
- **oneri**: Sembol bazlı bayrak; toplu düzeltme yok. SASA sonuçları ayrı raporlanmalı.
- **durum**: işaretlendi

## Native 1d ile 1h'den türetilen 1d uyuşmuyor

- **olculen_buyukluk**: bist_equities 100 sembol / 25.077 ortak gün: hacim tam eşit gün 0; kapanış ≤%0,1 fark %37,15, ≤%0,5 %86,29; native/sum(1h) hacim oranı medyan 1.211
- **kanit**: daily_reconciliation.csv
- **etkilenen_calismalar**: 1d ağırlıklı çalışmalar (ohlcv-baseline 1d, cilt1-*, cilt2-*), `derive_timeframes=true` ile üretilen 2h/4h seriler
- **etki_turu**: Seviye farkı (hacim), gün kapanışının farklı tanımı; bazı günlerde fiyat etiketi kayması
- **bilinmeyenler**: Sağlayıcının gün kapanış saati/uzlaştırma kuralı; düzeltme (split/temettü) politikası
- **oneri**: Günlük çalışmalarda native 1d kullanılmalı ve çıktıda 'veri kaynağı: native|türetilmiş' yazılmalı; iki kaynak karıştırılmamalı.
- **durum**: incelenecek

## Fiyat serisinde tek barlık büyük düşüşler (düzeltme kopmaları)

- **olculen_buyukluk**: 9 olay: 6 split ile eşleşen, 1 belirsiz, 2 açıklanamayan
- **kanit**: adjustment_findings.csv, price_jumps_1h.csv
- **etkilenen_calismalar**: Bütün fiyat aileleri: mum anatomisi, tepe/dip, daralma, konum; özellikle CVKMD ve FENER
- **etki_turu**: Çöküş barında yapay 'aşırı' mum, sahte dönüş/kırılım olayı; getiri uçları
- **bilinmeyenler**: Split tarihleri çöküşten sonra; CVKMD/FENER için kurumsal işlem bilgisi depoda yok
- **oneri**: Olay bazında `corporate_action_flag` ile işaretle; seriyi geriye dönük düzeltme YOK. CVKMD/FENER için dış kaynak (KAP) gerekli.
- **durum**: incelenecek (dış veri)

## Kısa seans günleri (2026-03-19, 04-20, 05-26, 10-28)

- **olculen_buyukluk**: 100 sembolde 4 gün: 03-19/05-26/10-28 dörder bar, 04-20 yedi bar ve ilk bar 08:30Z (06:30Z barları dosyada yok); modal seans 9 bar
- **kanit**: session_coverage alanları (first_bar_of_session.csv), volume_profile.csv
- **etkilenen_calismalar**: Seans içi çalışmalar (seans bantları, ilk-bar, value area), 1h→1d türetimi
- **etki_turu**: Seans uzunluğu ve ilk-bar istatistikleri tek günde sapıyor
- **bilinmeyenler**: Yarım gün mü, veri eksikliği mi; resmî takvim depoda yok
- **oneri**: Günü çöpe atma; `short_session` bayrağı ekle ve etkilenen günleri raporla.
- **durum**: işaretlendi

## Hacim alanı hiç sunulmayan seriler (endeks vb.)

- **olculen_buyukluk**: Grup kapısı: bist_indices 'data_unsuitable', metals/energy 'quality_gate'
- **kanit**: cilt1-volume-vwap/volume_gate.csv
- **etkilenen_calismalar**: Hacim ailesi (endeks üzerinde)
- **etki_turu**: Hacim tabanlı olaylar anlamsız/seyrek
- **bilinmeyenler**: Endeks hacminin gerçekten 0 mı, temsili mi olduğu
- **oneri**: Mevcut grup kapısı korunur; kapsam dışı açıkça yazılır.
- **durum**: mevcut kapı korunuyor

