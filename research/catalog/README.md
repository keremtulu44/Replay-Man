# Araştırma kataloğu (2026-12-17)

Bu klasör **yeni** durum kaydıdır; mevcut raporların, ölçüm paketlerinin veya veri
dosyalarının yerine geçmez. Hiçbir sonucu yeniden hesaplamaz, hiçbir etiketi sessizce
değiştirmez.

| Dosya | İçerik |
| --- | --- |
| `baseline_manifest.sha256` | 17.12.2026 18:20Z itibarıyla 1.639 dosyanın SHA-256'sı |
| `baseline_snapshot.json` | tarih, dal, commit, çalışma ağacı durumu, dosya dağılımı |
| `studies.json` | 32 araştırma paketi: yol, başlık, aile, çıktılar, kapsam desteği, sınırlamalar, **kod/veri sürümü = bilinmiyor** |
| `families.json` | 7 aile ve gerçek durumları (harmonik/OBO **yok**) |
| `decisions.json` | 43 eski karar etiketi (aynen korunur) + 10 standart terim önerisi + güven düzeyi |
| `label_map.json` | elle tutulan eşleme tablosu (kaynak dosya; `decisions.json` bunu kullanır) |
| `data_versions.json` | mevcut veri indeksi sürümü, eski çalıştırmaların sürümü = bilinmiyor |
| `data_quality/` | veri kalitesi ölçümleri ve `impact_matrix.csv`/`.md` |

Kurallar:

1. Eski çalıştırmaların commit'i ve veri indeksi kayıtlı değil → `unknown`. Bugünkü
   commit geçmişe atfedilmez.
2. Eski karar etiketi her zaman korunur; `standart_oneri` yalnız öneridir, `guven`
   `exact` / `close` / `review` olabilir. Anlamı aynı olmayan terimler birleştirilmedi.
3. Veri sorunları (0 hacim, düzeltme kopması, kısa seans, native/türetilmiş uyumsuzluğu)
   **işaretlenir**; veri tamamlanmaz, düzeltilmez.

Üreticiler: `tools/build_catalog.py`, `tools/audit_data_quality.py`,
`tools/audit_volume_effect.py`, `tools/build_impact_matrix.py`.
