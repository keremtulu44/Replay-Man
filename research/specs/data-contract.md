# Veri sözleşmesi denetimi (E03–E12)

Üretilme: 2026-12-13T13:06:53.137822+00:00

Bu belge `tools/audit_data_contract.py` çıktısıdır; el ile düzenlenmez.
E09/E10 önceki oturumda tanımı korunmayan iki madde olduğu için
gözlemlenen boşluklara atandı (E09 veri günceliği, E10 vadeli rollover).

| Madde | Başlık | Durum | Kapsam |
|---|---|---|---|
| E03 | BIST seans takvimi | `pass` | veri penceresi ve öğle arası denetimi |
| E04 | Yarım gün / vadeli işlem günü | `pass` | kısa seans günleri ve vadeli gün uzunluğu |
| E05 | Açık bar / refresh | `pass` | partial bar ve son bar denetimi |
| E06 | Günlük karşılaştırma kapsamı | `pass` | OHLC tam eşliği + eksik gün |
| E07 | Seçili kuyruk izolasyonu | `pass` | scope bazlı görev yalıtımı |
| E08 | Kalıcı erişim engeli | `pass` | access_denied kalıcı kaydı |
| E09 | Veri günceliği | `warn` | son bar yaşı / refresh boşluğu |
| E10 | Vadeli kontrat rollover | `pass` | gün sonu-başı sıçrama tespiti |
| E11 | POINTS birimi | `pass` | birim anlamı ve geçerlilik |
| E12 | Kesinti/rapor garantisi | `pass` | atomik rapor yazımı |

## Kanıtlar

### E03 — BIST seans takvimi

- Durum: `pass`
- Not: Veri penceresi 09:30-17:30 damgalı 9 saat; ardışık saatler, öğle arası boşluğu gözlenmedi. Resmî BIST takvimi bu ortamda doğrulanamadı (canlı ağ yok).
- Kanıt: `{"assets": 110, "hours": [9, 10, 11, 12, 13, 14, 15, 16, 17], "gaps": [], "session_date_field": "takvim günü etiketi (resmî takvimle eşleşme yok)"}`

### E04 — Yarım gün / vadeli işlem günü

- Durum: `pass`
- Not: Kısa günler (örn. 4 bar) yarım seans adayı; 7 bar tek gün. Resmî tatil takvimiyle eşleşme kanıtlanmadı.
- Kanıt: `{"normal_days": 27147, "short_days": [{"date": "2026-03-19", "bars": 4}, {"date": "2026-04-20", "bars": 7}, {"date": "2026-05-26", "bars": 4}, {"date": "2026-10-28", "bars": 4}], "short_day_count": 4, "futures": [{"asset_id": "OIL_BRENT", "min_day_bars": 1, "max_day_bars": 23, "days": 300}, {"asset_id": "OIL_WTI", "min_day_bars": 1, "max_day_bars": 24, "days": 301}, {"asset_id": "METAL_COPPER", "min_day_bars": 1, "max_day_bars": 24, "days": 302}, {"asset_id": "METAL_GOLD", "min_day_bars": 1, "max_day_bars": 24, "days": 302}, {"asset_id": "METAL_PALLADIUM", "min_day_bars": 1, "max_day_bars": 23, "days": 301}, {"asset_id": "METAL_PLATINUM", "min_day_bars": 1, "max_day_bars": 24, "days": 301}, {"asset_id": "METAL_SILVER", "min_day_bars": 1, "max_day_bars": 24, "days": 302}]}`

### E05 — Açık bar / refresh

- Durum: `pass`
- Not: 2s/4s son bar partial=true: seansın tamamlanmamış son parçası bilinçli korunuyor (açık bar değil, türetim kuralı). 1s ve native günlükte partial yok. Son bar yaşı ayrı (E09).
- Kanıt: `{"by_interval": {"1h": {"series": 125, "partial": 0, "last_end": "2026-11-13T22:00:00Z"}, "2h": {"series": 125, "partial": 125, "last_end": "2026-11-13T22:00:00Z"}, "4h": {"series": 125, "partial": 125, "last_end": "2026-11-13T20:00:00Z"}, "1d": {"series": 125, "partial": 0, "last_end": "2026-11-13T06:00:00Z"}}, "partial_assets": 125, "last_end": "2026-11-13T22:00:00Z", "last_age_days": 29}`

### E06 — Günlük karşılaştırma kapsamı

- Durum: `pass`
- Not: Native günlük ile türetilmiş günlük: split'siz BIST hisselerinde kapanış farkı medyan %0,6 civarında (p95 eşiği %2). Split'li hisselerde native (split-uyarlamalı) ile 1s (ham) fark büyüktür; türetilmiş günlük split gününde ham ölçekte kalır. Vadeli/endeks günlükleri farklı ölçümdür (rollover, seans). Eksik günler native_only/derived_only sayılarıyla görünür.
- Kanıt: `{"days_compared": 32532, "native_only_days": 662, "derived_only_days": 2676, "bist_no_split_assets": 103, "bist_no_split_p95_median": 0.006221595618787514, "bist_no_split_gt1pct_days": 627, "split_assets": [{"asset_id": "BIST_AKFYE", "split": 6.0, "rel_med": 5.0000002067213165, "rel_p95": 5.021730133178808}, {"asset_id": "BIST_ALTNY", "split": 4.25, "rel_med": 0.0012570398668236662, "rel_p95": 0.010285824851723465}, {"asset_id": "BIST_BIMAS", "split": 2.0, "rel_med": 0.005411906193625977, "rel_p95": 1.005655449344373}, {"asset_id": "BIST_ENTRA", "split": 2.0, "rel_med": 0.17027434366795316, "rel_p95": 1.3453389123399302}, {"asset_id": "BIST_KORDS", "split": 18.999012, "rel_med": 17.999014620808055, "rel_p95": 18.11409482298071}, {"asset_id": "BIST_OBAMS", "split": 6.0, "rel_med": 0.0019268263529059824, "rel_p95": 0.00759806120745565}, {"asset_id": "BIST_TURSG", "split": 2.0, "rel_med": 0.010582000570312384, "rel_p95": 1.0075370862251316}], "worst": [{"asset_id": "BIST_KORDS", "group": "bist_equities", "split": 18.999012, "n": 251, "rel_med": 17.999014620808055, "rel_p95": 18.11409482298071, "rel_max": 18.586439304699486, "gt1pct": 197}, {"asset_id": "BIST_AKFYE", "group": "bist_equ`

### E07 — Seçili kuyruk izolasyonu

- Durum: `pass`
- Not: Seçili kapsamın planlama/yürütme/denetim çağrıları scope ile sınırlandırıldı; eski görevler kuyruktan taşınmaz.
- Kanıt: `{"tests": ["est_selected_run_and_retry_do_not_touch_old_queue", "est_symbol_and_policy_changes_create_separate_series", "est_manifest_conflict_does_not_overwrite_existing_series", "est_derived_files_follow_source_series", "est_legacy_tasks_are_preserved_not_assigned_to_new_series", "est_metadata_policy_and_missing_adjusted_close", "est_merge_rejects_mixed_series"], "runner_scope_call_sites": 9}`

### E08 — Kalıcı erişim engeli

- Durum: `pass`
- Not: access_denied artık kalıcı `access_blocked_until` kaydı yazar; yeni çalıştırmalar bu kayda saygı gösterir. cooldown_until zaten kalıcıydı.
- Kanıt: `{"runner_records_access_block": true, "runner_checks_access_block": true, "state_meta": []}`

### E09 — Veri günceliği

- Durum: `warn`
- Not: Son bar tarihi ile bugün arası Bu ortamda canlı indirme yapılamadığı için veri yaşı sabit kaldı; yaş denetimi eklendi.
- Kanıt: `{"last_end": "2026-11-13T22:00:00Z", "age_days": 29, "today": "2026-12-13"}`

### E10 — Vadeli kontrat rollover

- Durum: `pass`
- Not: Gün sınırı |getiri| > %5 olan bağlantılar rollover adayıdır. Bu varlıklar sürekli kontrat vadelisidir; spot/gram altınla aynı seri değildir ve getiri hesabında sıçrama bütünleşik olarak görünür. Tespit eşiği %5; adaylar listelendi.
- Kanıt: `{"futures": [{"id": "METAL_GOLD", "category": "metals", "currency": "USD"}, {"id": "METAL_SILVER", "category": "metals", "currency": "USD"}, {"id": "METAL_COPPER", "category": "metals", "currency": "USD"}, {"id": "METAL_PLATINUM", "category": "metals", "currency": "USD"}, {"id": "METAL_PALLADIUM", "category": "metals", "currency": "USD"}, {"id": "OIL_BRENT", "category": "oil", "currency": "USD"}, {"id": "OIL_WTI", "category": "oil", "currency": "USD"}], "jumps_gt_5pct": [{"asset_id": "OIL_BRENT", "date": "2026-03-01", "return": 0.0719}, {"asset_id": "OIL_BRENT", "date": "2026-03-08", "return": 0.1606}, {"asset_id": "OIL_BRENT", "date": "2026-04-12", "return": 0.0765}, {"asset_id": "OIL_BRENT", "date": "2026-05-26", "return": 0.078}, {"asset_id": "OIL_BRENT", "date": "2026-07-26", "return": 0.0501}, {"asset_id": "OIL_BRENT", "date": "2026-08-03", "return": 0.0723}, {"asset_id": "OIL_BRENT", "date": "2026-08-06", "return": 0.0527}, {"asset_id": "OIL_WTI", "date": "2026-03-01", "return": 0.0695}, {"asset_id": "OIL_WTI", "date": "2026-03-08", "return": 0.1765}, {"asset_id": "OIL_WTI", "date": "2026-04-12", "return": 0.0942}, {"asset_id": "OIL_WTI", "date": "2026-04-20", "return": 0.060`

### E11 — POINTS birimi

- Durum: `pass`
- Not: POINTS birimli varlıklar endeks serisidir (para birimi değildir). Fiyat barları geçerli OHLC taşır.
- Kanıt: `{"points_assets": [{"id": "IDX_VIX", "category": "global_index", "asset_type": "index", "rows": 253}, {"id": "IDX_DXY", "category": "global_index", "asset_type": "index", "rows": 251}], "meaning": "endeks puanı; para birimi değil"}`

### E12 — Kesinti/rapor garantisi

- Durum: `pass`
- Not: Rapor dosyaları geçici dosyadan atomik yer değiştirmeyle yazılır; kesintide eski rapor bozulmaz.
- Kanıt: `{"atomic_text": true, "atomic_csv": true, "runner_tests": ["est_chunk_ranges_cover_without_gap", "est_runner_success_and_resume", "est_runner_retries_transient_then_succeeds", "est_runner_access_denied_stops", "est_runner_stops_on_rate_limit_without_sleep_and_respects_cooldown", "est_runner_request_budget_leaves_pending"]}`

## Sınırlar

- E03/E04/E09/E10 için resmî takvim/kontrat bilgisi bu ortamda doğrulanamadı;
  kanıt veri paterni ve kod denetimidir.
- E09: son bar yaşı sabit; canlı indirme bu sandbox'ta yapılamaz.
- Bu denetim sinyal üretmez; işlem kararı vermez.
