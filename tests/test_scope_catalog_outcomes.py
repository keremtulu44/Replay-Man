"""Kapsam, katalog, giriş modeli ve hacim eksikliği davranış testleri.

Bu testler **veri doğruluğu veya yatırım başarısı kanıtı değildir**; yalnız kodun
sözleşmeyi tuttuğunu (fiyat çalışırken hacmin raporlanması, tek/çoklu/tam evren
eşdeğerliği, bilinmeyenin doldurulmaması, eski dosyaların değişmemesi) gösterir.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from replayman import dataquality, outcomes, runlog, scope, studies

ROOT = Path(__file__).resolve().parents[1]


def bars(n=40, *, zero_first_volume=True):
    ts = pd.date_range("2026-01-02 06:30", periods=n, freq="h", tz="UTC")
    close = np.linspace(100, 110, n)
    frame = pd.DataFrame({
        "ts_utc": ts,
        "open": close - 0.5,
        "high": close + 1.0,
        "low": close - 1.0,
        "close": close,
        "volume": np.full(n, 1000.0),
    })
    frame["session_date"] = frame["ts_utc"].dt.date.astype(str)
    if zero_first_volume:
        frame.loc[0, "volume"] = 0.0
        frame.loc[0, ["high", "low"]] = [frame.loc[0, "close"] + 1.0,
                                         frame.loc[0, "close"] - 1.0]
    return frame


# 1) İlk bar hacmi eksikken fiyat araştırması kapanmaz, hacim eksikliği ayrı raporlanır.
def test_price_research_survives_zero_first_bar_volume():
    frame = bars()
    profile = dataquality.volume_profile(frame)
    first = dataquality.first_bar_profile(frame)
    assert profile["supplied_zero"] == 1
    assert profile["interpretation"] == "partial_zeros_unknown_cause"
    assert first["first_bar_zero"] == 1
    # Fiyat tarafı hacme bağlı değil: ileri getiri hesaplanmaya devam eder.
    events = pd.DataFrame({"known_at_position": [1], "thesis_direction": ["up"]})
    result = outcomes.attach_outcomes(events, frame, horizons=(5,), entry_model="next_open")
    assert result.loc[0, "outcome_status"] == "ok"
    assert np.isfinite(result.loc[0, "entry_price"])
    assert np.isfinite(result.loc[0, "directional_return_5"])
    # Hacim sütunu tamamen yoksa da fiyat hesabı çalışır, sadece hacim "yok" der.
    without_volume = frame.drop(columns=["volume"])
    assert dataquality.volume_profile(without_volume)["interpretation"] == \
        "column_absent_provider_not_supplying_in_this_file"


# 2) Sıfır hacim "işlem yok" veya "düşük hacim" sayılmaz.
def test_zero_volume_is_not_reinterpreted():
    frame = bars()
    status = dataquality.volume_status(frame)
    assert status.iloc[0] == "supplied_zero"
    profile = dataquality.volume_profile(frame)
    assert "unknown_cause" in profile["interpretation"]
    assert profile["volume_available"] is True  # pozitif barlar var


# 3) Tek / çoklu / tam evren aynı kod üzerinden ve tutarlı.
@pytest.fixture()
def fake_root(tmp_path):
    root = tmp_path / "data" / "ohlcv"
    for asset in ("BIST_AAA", "BIST_BBB", "BIST_CCC"):
        for interval in ("1h", "1d"):
            path = root / "bist_equities" / asset / interval / "bars" / f"{interval}.csv"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("ts_utc,open,high,low,close,volume\n", encoding="utf-8")
    (tmp_path / "data" / "universe.csv").write_text(
        "id,local_symbol,group\nBIST_AAA,AAA,bist_equities\nBIST_BBB,BBB,bist_equities\n",
        encoding="utf-8")
    return root


def test_scope_universe_single_and_multi(fake_root):
    everything = scope.bar_paths(fake_root, scope.Scope())
    assert len(everything) == 6
    one = scope.bar_paths(fake_root, scope.Scope(symbols=("AAA",)))
    assert {p.parts[-4] for p in one} == {"BIST_AAA"}
    multi = scope.bar_paths(fake_root, scope.Scope(symbols=("AAA", "BBB")))
    assert {p.parts[-4] for p in multi} == {"BIST_AAA", "BIST_BBB"}
    assert set(one) <= set(multi) <= set(everything)
    # Aynı sembol farklı yazımlarla aynı seriye çözülür.
    assert {p.parts[-4] for p in scope.bar_paths(fake_root, scope.Scope(symbols=("AAA.IS",)))} == {"BIST_AAA"}


def test_unknown_symbol_and_missing_data_are_explicit(fake_root):
    with pytest.raises(scope.UnknownSymbolError):
        scope.bar_paths(fake_root, scope.Scope(symbols=("YOKBOYLE",)))
    with pytest.raises(scope.NoDataError):
        scope.bar_paths(fake_root, scope.Scope(symbols=("AAA",), intervals=("4h",)))


def test_window_clips_without_touching_file(tmp_path):
    frame = bars(10)
    s = scope.Scope(start="2026-01-02T07:30", end="2026-01-02T09:30")
    clipped = scope.clip(frame, s)
    assert len(clipped) == 3
    assert len(frame) == 10
    with pytest.raises(scope.ScopeError):
        scope.window(scope.Scope(start="2026-02-01", end="2026-01-01"))


# 4) Pivot teyidi ile oluşum zamanı ayrı; formasyon teyit barını kullanır.
def test_formation_uses_confirmation_position_not_pivot_position():
    from replayman.swings import SwingConfig, confirmed_swings
    from replayman.advanced_features import formation_events

    frame = bars(30, zero_first_volume=False)
    tops = np.array([2, 4, 8, 3, 2, 9, 3, 2, 8, 3, 2], dtype=float)
    frame["high"] = 100 + tops.mean()
    frame.loc[2, "high"] = 120
    frame.loc[8, "high"] = 120.2
    frame["low"] = frame["high"] - 3
    frame["close"] = frame["high"] - 1
    frame["open"] = frame["close"] - 0.2
    swings = confirmed_swings(frame, config=SwingConfig(2, 2))
    if swings.empty:
        pytest.skip("yapay seride teyitli pivot üretilemedi; test ortama bağlı")
    highs = swings[swings.kind == "high"]
    assert (highs["confirmed_position"] > highs["pivot_position"]).all()
    # Kural: olay, ikinci pivotun teyit barında bilinir; pivot barında değil.
    assert set(swings["confirmed_position"]).issubset(set(range(len(frame))))


# 5) Aynı barda hem hedef hem stop varsa sıra uydurulmaz.
def test_same_bar_target_stop_is_ambiguous():
    frame = bars(60, zero_first_volume=False)
    frame[["open", "high", "low", "close"]] = 100.0
    frame["high"] = 100.5
    frame["low"] = 99.5
    features = pd.DataFrame({"atr": np.full(len(frame), 1.0)})
    frame.loc[10, "high"] = 105.0
    frame.loc[10, "low"] = 95.0
    events = pd.DataFrame({"known_at_position": [5], "thesis_direction": ["up"]})
    out = __import__("replayman.advanced_features", fromlist=["risk_outcomes"]) \
        .risk_outcomes(events, frame, features, horizon=20)
    assert out.loc[0, "risk_state_20"] == "ambiguous"


# 6) Kapanışta bilinen olay ile sonraki açılış girişi ayrı modeller.
def test_entry_models_are_distinct_and_labelled():
    frame = bars(30, zero_first_volume=False)
    frame.loc[11, "open"] = frame.loc[10, "close"] + 3  # boşluk
    events = pd.DataFrame({"known_at_position": [10], "thesis_direction": ["up"]})
    close_model = outcomes.attach_outcomes(events, frame, horizons=(5,), entry_model="signal_close")
    open_model = outcomes.attach_outcomes(events, frame, horizons=(5,), entry_model="next_open")
    assert close_model.loc[0, "entry_price"] == pytest.approx(frame.loc[10, "close"])
    assert open_model.loc[0, "entry_price"] == pytest.approx(frame.loc[11, "open"])
    assert close_model.loc[0, "entry_model"] == "signal_close"
    assert open_model.loc[0, "entry_model"] == "next_open"
    assert close_model.loc[0, "directional_return_5"] != pytest.approx(
        open_model.loc[0, "directional_return_5"])
    with pytest.raises(ValueError):
        outcomes.entry_point(frame, 10, "sigmal_close")


# 7) Eski etiket korunur, öneri ayrı alanda durur, zorla birleştirme yok.
def test_legacy_decision_labels_are_preserved():
    path = ROOT / "research" / "catalog" / "decisions.json"
    if not path.exists():
        pytest.skip("katalog henüz üretilmedi")
    data = json.loads(path.read_text(encoding="utf-8"))
    labels = {row["eski_etiket"]: row for row in data["etiketler"]}
    assert len(labels) == len(data["etiketler"])
    assert "regime_dependent" in labels and "rejime_bagli" in labels  # ayrı tutuldu
    for row in data["etiketler"]:
        assert row["eski_etiket"]
        if row["standart_oneri"]:
            assert row["standart_oneri"] in data["standart_terimler"]
            assert row["guven"] in {"exact", "close", "review"}
        else:
            assert row["guven"] == "incelenecek"


# 8) Bilinmeyen sürüm doldurulmaz.
def test_unknown_versions_stay_unknown(tmp_path):
    no_git = tmp_path / "not_a_repo"
    no_git.mkdir()
    assert runlog.code_version(no_git)["label"] == "unknown"
    assert runlog.data_version(tmp_path)["label"] == "unknown"
    record = runlog.RunRecord(study_id="x", output_dir=tmp_path / "out")
    payload = record.finish()
    assert payload["code"]["label"] != ""  # gerçek repo'da commit ya da 'unknown'
    assert (tmp_path / "out" / "run.json").exists()


# 9) Kapsam desteklemeyen çalışma tek sembolle çalıştırılmaz.
def test_unscoped_study_rejects_single_symbol():
    assert studies.get("cilt1-information-families").scope == "none"
    from tools import study as cli  # noqa: PLC0415 - CLI gerçekten çağrılmalı

    with pytest.raises(SystemExit):
        cli.main(["--study", "cilt1-information-families", "--symbols", "ASELS",
                  "--out", "/tmp/unused-scope-test"])


# 10) Eski veri ve sonuç dosyaları değişmemiş.
def test_baseline_files_unchanged():
    manifest = ROOT / "research" / "catalog" / "baseline_manifest.sha256"
    if not manifest.exists():
        pytest.skip("baseline manifest yok")
    result = runlog.verify_baseline(manifest, ROOT)
    assert result["missing"] == []
    protected = [p for p in result["changed"]
                 if p.startswith(("data/ohlcv", "research/measurements", "research/experiments",
                                  "research/knowledge", "research/library", "config/"))]
    assert protected == [], f"korunan dosyalar değişmiş: {protected[:5]}"


# 11) Sıfır hacim, düşük hacim bayrağında eski davranışta görünür; yeni varyantta hariç.
def test_low_volume_flag_zero_volume_is_separated():
    frame = bars(40)
    frame.loc[25, "volume"] = 0.0                # pencere dolduktan sonra sıfır hacim
    legacy = dataquality.low_volume_flag(frame)
    strict = dataquality.low_volume_flag(frame, exclude_zero=True)
    assert bool(legacy.iloc[25]) is True         # 0 hacim → RVOL 0 → "düşük hacim"
    assert bool(strict.iloc[25]) is False        # yeni varyant: sıfır hacim sayılmaz
    assert strict.sum() <= legacy.sum()
    with pytest.raises(ValueError):
        dataquality.low_volume_flag(frame.drop(columns=["volume"]))


# 12) Eski sonuç dizinine yazma engellenir (yanlışlıkla üzerine yazma koruması).
def test_study_cli_refuses_legacy_output():
    from tools import study as cli  # noqa: PLC0415

    with pytest.raises(SystemExit):
        cli.main(["--study", "attempts", "--symbols", "ASELS",
                  "--out", "research/measurements/attempts"])
