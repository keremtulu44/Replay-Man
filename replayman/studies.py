"""Kayıtlı araştırma paketlerinin kaydı (registry).

Bu kayıt **elle** tutulur: her paketin hangi betikle üretildiği, hangi çıktı dizinine
yazdığı ve sembol kapsamını destekleyip desteklemediği burada yazılıdır. Katalog
(`research/catalog/studies.json`) bu kaydı mevcut `summary.json`/CSV dosyalarıyla
zenginleştirir; hiçbir sonucu yeniden hesaplamaz.

`scope` alanı:
- `full`    : tek sembol ve seçilmiş sembol destekleniyor (ortak `replayman.scope`).
- `partial` : kapsam destekleniyor ama bazı çıktılar evreni varsayar (notta yazar).
- `none`    : kapsam desteklenmiyor (neden: başka ölçüm dosyalarını girdi olarak okuyor).
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class StudySpec:
    id: str
    module: str
    legacy_output: str
    title: str
    family: str
    scope: str = "none"
    scope_note: str = ""
    reads_other_studies: bool = False
    tags: tuple[str, ...] = field(default_factory=tuple)


STUDIES: tuple[StudySpec, ...] = (
    StudySpec("ohlcv-baseline", "tools.measure_ohlcv_replay", "research/measurements/ohlcv-baseline",
              "OHLCV replay temel ölçümleri (mum, örtüşme, volatilite, yapı, ileri sonuç)",
              "A1/A4/A6", scope="full",
              scope_note="--symbols/--start/--end doğrudan argparse ile; kendi --output'u var."),
    StudySpec("book-batch1", "tools.measure_book_batch1", "research/measurements/book-batch1",
              "Pullback, güçlü kapanış/engulfing, rejim ve çoklu zaman", "A2/A6/A9",
              scope="full"),
    StudySpec("book-batch2", "tools.measure_book_batch2", "research/measurements/book-batch2",
              "RSI/MACD/Bollinger olayları, ikili tepe/dip, seans, 1 ATR risk", "A10/A12/A14",
              scope="full"),
    StudySpec("attempts", "tools.measure_attempts", "research/measurements/attempts",
              "İkinci deneme ve yeni uç başarı/başarısızlığı", "A5", scope="full"),
    StudySpec("cilt2-single-candles", "tools.measure_cilt2_single_candles",
              "research/measurements/cilt2-single-candles",
              "Tek mum geometrisi: pin, marubozu, fitil reddi (12 varyant)", "A1", scope="full"),
    StudySpec("cilt2-multi-candles", "tools.measure_cilt2_multi_candles",
              "research/measurements/cilt2-multi-candles",
              "İki/üç mum dizileri: engulfing, harami, star, üç asker/karga", "A2", scope="full"),
    StudySpec("cilt2-compression", "tools.measure_cilt2_compression",
              "research/measurements/cilt2-compression",
              "Sıkışma (6/10/15 bar) ve ilk taşma", "A7", scope="full"),
    StudySpec("cilt2-pressure-quality", "tools.measure_cilt2_pressure_quality",
              "research/measurements/cilt2-pressure-quality",
              "Baskı kaybı: gövde/ilerleme küçülmesi, örtüşme artışı", "A6", scope="full"),
    StudySpec("cilt1-moving-averages", "tools.measure_cilt1_p2_p6",
              "research/measurements/cilt1-moving-averages",
              "SMA/EMA kesişimleri, SMA200 konumu, ortalama dizilimi", "A10", scope="full",
              scope_note="Betik beş paketi birlikte üretir; kapsam verildiğinde çıktı kökü değişir."),
    StudySpec("cilt1-momentum", "tools.measure_cilt1_p2_p6",
              "research/measurements/cilt1-momentum",
              "RSI, Stochastic, MACD olayları", "A10", scope="full"),
    StudySpec("cilt1-volatility", "tools.measure_cilt1_p2_p6",
              "research/measurements/cilt1-volatility",
              "Bollinger, Keltner, ATR sıkışma/genişleme", "A10", scope="full"),
    StudySpec("cilt1-volume-vwap", "tools.measure_cilt1_p2_p6",
              "research/measurements/cilt1-volume-vwap",
              "RVOL, rolling VWAP, AVWAP", "A8", scope="full",
              scope_note="Hacim ailesi; hacim uygunluğu grup kapısıyla sınırlı."),
    StudySpec("cilt1-volume-profile", "tools.measure_cilt1_p2_p6",
              "research/measurements/cilt1-volume-profile",
              "Rolling POC ve %70 value area (OHLCV yaklaşımı)", "A8", scope="full"),
    StudySpec("cilt1-trend-systems", "tools.measure_cilt1_p7_p9",
              "research/measurements/cilt1-trend-systems",
              "ADX/DMI, Supertrend, Ichimoku", "A10", scope="full"),
    StudySpec("cilt1-level-tools", "tools.measure_cilt1_p7_p9",
              "research/measurements/cilt1-level-tools",
              "Önceki gün pivotu, teyitli S/R, Fibonacci", "A4/A5", scope="full"),
    StudySpec("cilt1-drawing-tools", "tools.measure_cilt1_p7_p9",
              "research/measurements/cilt1-drawing-tools",
              "OLS kanal, Pitchfork vekili, Gann eğimi", "A11", scope="full"),
    StudySpec("cilt1-information-families", "tools.complete_cilt1_p10_p12",
              "research/measurements/cilt1-information-families",
              "Altı bilgi ailesinin Jaccard örtüşmesi", "A10", scope="none",
              reads_other_studies=True,
              scope_note="cilt1-* agregatlarını girdi olarak okur; tek sembol kapsamı anlamlı değil."),
    StudySpec("cilt1-decision-robustness", "tools.complete_cilt1_p10_p12",
              "research/measurements/cilt1-decision-robustness",
              "Karar zinciri ve maliyet stresi", "A10", scope="none", reads_other_studies=True),
    StudySpec("cilt1-final-acceptance", "tools.complete_cilt1_acceptance",
              "research/measurements/cilt1-final-acceptance",
              "106 parametre varyantı, ablation, ortak takvim sınırları", "A10", scope="none"),
    StudySpec("cilt2-swing-geometry", "tools.complete_cilt2_p7_p12",
              "research/measurements/cilt2-swing-geometry",
              "Minor/major pivot komşuluğu ve eşit-uç toleransı", "A5", scope="none",
              scope_note="Betik 6 paketi birlikte üretir ve diğer ölçümleri girdi olarak okur."),
    StudySpec("cilt2-second-attempt-pullback", "tools.complete_cilt2_p7_p12",
              "research/measurements/cilt2-second-attempt-pullback",
              "Deneme ve pullback bantları", "A5/A6", scope="none", reads_other_studies=True),
    StudySpec("cilt2-location-context", "tools.complete_cilt2_p7_p12",
              "research/measurements/cilt2-location-context",
              "Rejim/konum/ATR uzamışlığı bağlamı", "A9", scope="none", reads_other_studies=True),
    StudySpec("cilt2-volume-mtf", "tools.complete_cilt2_p7_p12",
              "research/measurements/cilt2-volume-mtf",
              "Göreceli hacim + üst zaman bağlamı", "A8", scope="none", reads_other_studies=True),
    StudySpec("cilt2-decision-chain", "tools.complete_cilt2_p7_p12",
              "research/measurements/cilt2-decision-chain",
              "Bağlam→kalite→pullback→MTF zinciri", "A9", scope="none", reads_other_studies=True),
    StudySpec("cilt2-robustness", "tools.complete_cilt2_p7_p12",
              "research/measurements/cilt2-robustness",
              "Maliyet stresi ve olay örtüşme matrisi", "A6", scope="none", reads_other_studies=True),
    StudySpec("cilt2-lifecycle", "tools.measure_cilt2_lifecycle",
              "research/measurements/cilt2-lifecycle",
              "Kırılım yaşam döngüsü ve karşı genişleme", "A4", scope="full"),
    StudySpec("atk-p2-p7", "tools.measure_atk_p2_p7", "research/measurements/atk-p2-p7",
              "Önceki gün/hafta bölge olayları", "A4", scope="none"),
    StudySpec("atk-final", "tools.complete_atk_p13_p16", "research/measurements/atk-final",
              "71 kuralın çapraz kanıt matrisi", "matris", scope="none", reads_other_studies=True),
    StudySpec("market-context", "tools.measure_market_context", "research/measurements/market-context",
              "Endeks ve kur hareketlerinde hisse bağlamı", "A13", scope="none",
              scope_note="Hedef evren ve kaynak eşleştirmesi birlikte kurulur; hacim kapsam dışı."),
    StudySpec("macro-risk-screen", "tools.measure_macro_risk", "research/measurements/macro-risk-screen",
              "Emtia hareketlerinde hisse risk bağlamı", "A13", scope="none"),
    StudySpec("metal-filter-backtest", "tools.measure_metal_filter",
              "research/measurements/metal-filter-backtest",
              "Altın/gümüş uyarısıyla sanal işlem karşılaştırması", "A13/risk", scope="none"),
    StudySpec("10bar-commodity-reactions", "tools.measure_tenbar_reactions",
              "research/measurements/10bar-commodity-reactions",
              "Emtia 10-mum tepkileri (Brent–TUPRS örnekleri)", "A13", scope="none"),
)

BY_ID = {spec.id: spec for spec in STUDIES}


def get(study_id: str) -> StudySpec:
    try:
        return BY_ID[study_id]
    except KeyError as exc:
        known = ", ".join(sorted(BY_ID))
        raise KeyError(f"Bilinmeyen çalışma: {study_id}. Kayıtlı olanlar: {known}") from exc
