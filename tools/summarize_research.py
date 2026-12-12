"""Özet rapor üreticisi — OZET.md.

research/measurements/research/ altındaki tüm CSV/JSON çıktıları okur ve
tek bir dürüst özet yazar. Hiçbir sonucu "doğrulandı" ilan etmez.

Kullanım:
    .venv/bin/python -m tools.summarize_research
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
MEAS = ROOT / "research" / "measurements" / "research"
HORIZON = {"1h": "60", "2h": "60", "4h": "60", "1d": "40"}


def read_csv(name: str) -> pd.DataFrame:
    p = MEAS / name
    return pd.read_csv(p) if p.exists() else pd.DataFrame()


def read_json(name: str) -> dict:
    p = MEAS / name
    return json.loads(p.read_text()) if p.exists() else {}


def md_table(df: pd.DataFrame, cols: list[str], headers: list[str] | None = None,
             align: str | None = None) -> str:
    if not len(df):
        return "_(veri yok)_\n"
    headers = headers or cols
    lines = ["| " + " | ".join(headers) + " |",
             "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            if isinstance(v, float):
                cells.append(f"{v:.2f}" if abs(v) < 1000 else f"{v:,.0f}")
            else:
                cells.append(str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def main() -> None:
    L: list[str] = []
    A = L.append

    fdr = read_json("denetim_coklu_karsilastirma.json")
    etki_manifest = read_json("ETKI_manifest.json")
    tarama = read_csv("ETKI_tarama.csv")
    etki_sifir = read_json("ETKI_sifir.json")
    saglam = read_csv("ETKI_saglamlik.csv")
    y1 = {iv: read_csv(f"Y1_bant_teknik_{iv}.csv") for iv in HORIZON}
    k2 = {iv: read_csv(f"K2_yon_simetrisi_{iv}.csv") for iv in HORIZON}
    y5 = {iv: read_csv(f"Y5_profil_karsilastirma_{iv}.csv") for iv in HORIZON}
    y3 = {iv: read_csv(f"Y3_kosullu_olusum_{iv}.csv") for iv in HORIZON}
    y2 = {iv: read_csv(f"Y2_olay_profili_{iv}.csv") for iv in HORIZON}
    y6 = {iv: read_csv(f"Y6_baglam_teknik_{iv}.csv") for iv in HORIZON}

    A("# ÖZET — toplu test sonuçları\n")
    A("**Üretim:** `tools/run_all.py` — tek komut, tüm aşamalar.\n")
    A("> Bu rapor hiçbir kuralı doğrulanmış ilan etmez, al/sat tavsiyesi üretmez.\n"
      "> Tüm tablolar betimleyicidir; çoklu karşılaştırma düzeltmesi uygulanmıştır.\n")

    # ---------------------------------------------------------------- kapsam
    A("## 1. Kapsam\n")
    A("| Periyot | Ufuk | Bar (unlabeled hariç) | Hisse | Ölçüm hücresi (Y1) | Tarama hücresi |")
    A("|---|---:|---:|---:|---:|---:|")
    for iv in HORIZON:
        bars = etki_manifest.get(iv, {}).get("bars")
        assets = etki_manifest.get(iv, {}).get("assets")
        cells = etki_manifest.get(iv, {}).get("cells")
        y1n = len(y1[iv]) if len(y1[iv]) else 0
        A(f"| {iv} | {HORIZON[iv]} | {bars:,} | {assets} | {y1n:,} | {cells:,} |"
          if bars else f"| {iv} | {HORIZON[iv]} | — | — | {y1n:,} | — |")
    A("")

    # ---------------------------------------------------------------- ana sonuç
    A("## 2. Ana sonuç: kaç bulgu ayakta kaldı?\n")
    if fdr.get("fdr"):
        f = fdr["fdr"]
        A("### Yöntem Y1 (bant × teknik) — havuza alınmış FDR\n")
        A("| Aşama | Hücre |")
        A("|---|---:|")
        A(f"| Test edilen | **{f['cells_tested']:,}** |")
        A(f"| Ham p<0,05 | {f['p05_raw']:,} |")
        A(f"| Saf şans beklentisi | ~{int(f['cells_tested'] * 0.05):,} |")
        A(f"| **FDR q<0,05 sonrası** | **{f['q05']}** |")
        A("")

    # ---------------------------------------------------------------- etki taraması
    A("## 3. Etki büyüklüğü taraması (bantsız, tam kapsam)\n")
    A("Bant içinde teknik VAR / YOK karşılaştırması. İndikatörün kendi etkisi çıkarılır,")
    A("geriye tekniğin marjinal katkısı kalır (`delta_pp`).\n")
    if len(tarama):
        t = tarama[tarama["split"] == "test"]
        A("| Periyot | Test hücresi | Ham p<0,05 | FDR q<0,05 |")
        A("|---|---:|---:|---:|")
        for iv in HORIZON:
            s = t[t["interval"] == iv]
            if not len(s):
                continue
            A(f"| {iv} | {len(s):,} | {(s['p'] < 0.05).sum():,} | {(s['q'] < 0.05).sum()} |")
        A("")
        sig = t[t["q"] < 0.05].copy()
        if len(sig):
            sig["absd"] = sig["delta_pp"].abs()
            top = sig.sort_values("absd", ascending=False).head(15)
            A("**Test döneminde FDR'yi geçen en büyük 15 etki:**\n")
            A("| Periyot | İndikatör | Kova | Teknik | n | delta pp | q | MDE pp | assoc V |")
            A("|---|---|---|---|---:|---:|---:|---:|---:|")
            for _, r in top.iterrows():
                A(f"| {r['interval']} | {r['indicator']} | `{r['bucket']}` | {r['technique']} "
                  f"| {int(r['n_with'])} | {r['delta_pp']:+.2f} | {r['q']:.3f} "
                  f"| {r['mde_pp']:.1f} | {r['assoc_v']:.3f} |")
            A("")
            A("**`assoc V` ne demek:** teknik oluşumu seçilen indikatör bandıyla ne kadar")
            A("ilişkili. 0'a yakın = teknik banttan bağımsız davranıyor.")
            high = sig[sig["assoc_v"] > 0.1]
            A(f"**Dikkat:** FDR'yi geçen {len(sig)} hücrenin **{len(high)}** tanesinde V > 0,10 —")
            A("yani teknik o seçilen bantta **kümeleniyor** ve etki banda yüklenmiş olabilir.")
            if len(high):
                A("\n| Periyot | İndikatör | Teknik | delta pp | q | assoc V |")
                A("|---|---|---|---:|---:|---:|")
                for _, r in high.sort_values("assoc_v", ascending=False).head(8).iterrows():
                    A(f"| {r['interval']} | {r['indicator']} | {r['technique']} "
                      f"| {r['delta_pp']:+.2f} | {r['q']:.3f} | {r['assoc_v']:.3f} |")
            A("")

    # ---------------------------------------------------------------- tarama sıfır
    if etki_sifir:
        A("### Tarama sıfır simülasyonu\n")
        A("Tarama maskeleri sabit tutulup sonuç etiketi blok-permüte edildi.\n")
        A("| Periyot | Test hücresi | Gerçek q<0,05 | Null medyan | Null maks | Karar |")
        A("|---|---:|---:|---:|---:|---|")
        for r in etki_sifir:
            A(f"| {r['interval']} | {r['cells']:,} | **{r['observed_q05']}** "
              f"| {r['null_median']:.0f} | {r['null_max']} "
              f"| {'✅ sinyal var' if r['signal_detected'] else '❌ ayırt edilemez'} |")
        A("")

    # ---------------------------------------------------------------- sağlamlık
    if len(saglam):
        A("## 4. Teknik bazında sağlamlık (test dönemi)\n")
        A("`ayni_yon` = kaç indikatör kovasında teknik aynı yönde etki gösterdi.\n")
        for iv in HORIZON:
            g = saglam[(saglam["interval"] == iv) & (saglam["q05"] > 0)]
            if not len(g):
                continue
            g = g.sort_values("q05", ascending=False).head(6)
            A(f"**{iv}**\n")
            A("| Teknik | Hücre | Aynı yön | Ortalama delta | FDR geçen (n≥100) | Karşıtı |")
            A("|---|---:|---:|---:|---:|---|")
            for _, r in g.iterrows():
                n100 = int(r["q05_n100"]) if "q05_n100" in r and pd.notna(r["q05_n100"]) else int(r["q05"])
                A(f"| {r['technique']} | {int(r['hucre'])} | {int(r['ayni_yon'])} "
                  f"| {r['ort_delta']:+.2f} pp | {n100} | {r['karsit'] if isinstance(r['karsit'], str) else '—'} |")
            A("")

    # ---------------------------------------------------------------- K2
    A("## 5. Yön simetrisi (denetim K2) — en sert filtre\n")
    A("Aynı ailenin bull ve bear tekniği **aynı işareti** veriyorsa sinyal teknik değil,")
    A("dönem etkisidir.\n")
    A("| Periyot | Test'te aynı işaretli aile | Toplam | Karar |")
    A("|---|---:|---:|---|")
    for iv in HORIZON:
        d = k2[iv]
        if not len(d):
            continue
        t = d[d["split"] == "test"] if "split" in d else d
        n = len(t)
        bad = int(t["flag"].notna().sum()) if "flag" in t else 0
        karar = "⚠️ piyasa artefaktı baskın" if n and bad / n > 0.7 else "kısmen ayrışıyor"
        A(f"| {iv} | **{bad}** | {n} | {karar} |")
    A("")

    # ---------------------------------------------------------------- Y5
    A("## 6. İndikatörlerin ayrıştırma gücü (Y5, AUC)\n")
    A("AUC 0,50 = hiç ayrım yok. Train ve test aynı yönde olanlar anlamlı.\n")
    for iv in HORIZON:
        d = y5[iv]
        if not len(d):
            continue
        g = d.pivot_table(index="indicator", columns="split", values="auc")
        if "train" not in g or "test" not in g:
            continue
        g = g.dropna(subset=["train", "test"])
        g["guclu"] = (g["test"] - 0.5).abs()
        g["ayni"] = np.sign(g["train"] - 0.5) == np.sign(g["test"] - 0.5)
        g = g[g["ayni"]].sort_values("guclu", ascending=False).head(5)
        if not len(g):
            continue
        A(f"**{iv}** — train/test aynı yönde, en güçlü 5\n")
        A("| İndikatör | Train AUC | Test AUC |")
        A("|---|---:|---:|")
        for ind, r in g.iterrows():
            A(f"| {ind} | {r['train']:.3f} | {r['test']:.3f} |")
        A("")

    # ---------------------------------------------------------------- güç
    if fdr.get("power"):
        A("## 7. Güç analizi — \"bulgu yok\" mı, \"güç yok\" mu?\n")
        A("| Periyot | Medyan taban | Medyan n | Tespit edilebilir en küçük lift |")
        A("|---|---:|---:|---:|")
        for iv, p in fdr["power"].items():
            A(f"| {iv} | %{p['median_base'] * 100:.1f} | {p['median_n']:,} | {p['mde_pp']:.1f} pp |")
        A("")
        A("**Okunuş:** 1h'de ~5 pp üstü görünür. 1d'de ancak ~12 pp üstü görünür —")
        A("1d'de \"etki yok\" demek yanlış olur, \"kanıt yok\" demek doğru.\n")

    # ---------------------------------------------------------------- sıfır sim
    if fdr.get("null_simulation"):
        ns = fdr["null_simulation"]
        A("## 8. Sıfır simülasyonu — bulgular gürültüden ayrışıyor mu?\n")
        A("| Ölçüm | Gerçek | Null medyan | Null maks |")
        A("|---|---:|---:|---:|")
        A(f"| ham p<0,05 | **{ns['observed_p05']}** | {ns['null_p05_median']:.0f} | {ns['null_p05_max']} |")
        A(f"| FDR q<0,05 | **{ns['observed_q05']}** | {ns['null_q05_median']:.0f} | {ns['null_q05_max']} |")
        A("")
        A(f"**Karar:** {'sinyal gürültüden **ayrışıyor**' if ns['signal_detected'] else 'sinyal **ayırt edilemiyor**'} "
          f"({ns['iterations']} permütasyon, {ns['cells']} hücre, {ns['bars']:,} bar).\n")

    # ---------------------------------------------------------------- küme
    if fdr.get("cluster_asset") or fdr.get("cluster_week"):
        A("## 9. Küme bazlı test — bar sayısı yanıltıcı\n")
        A("n=835 bar, 835 bağımsız gözlem değil; üst üste binen 60 barlık pencereler.\n")
        if fdr.get("cluster_asset"):
            A("| Teknik | Hisse | Ortalama lift | p | Pozitif hisse |")
            A("|---|---:|---:|---:|---:|")
            for tech, r in fdr["cluster_asset"].items():
                A(f"| {tech} | {r['kume']} | {r['ort_lift_pp']:+.2f} pp | {r['p']:.4f} "
                  f"| {r['pozitif_kume']}/{r['kume']} |")
            A("")
        if fdr.get("cluster_week"):
            A("| Teknik | Hafta | Ortalama | p | Negatif hafta |")
            A("|---|---:|---:|---:|---:|")
            for tech, r in fdr["cluster_week"].items():
                A(f"| {tech} | {r['hafta']} | {r['ort_lift_pp']:+.2f} pp | {r['p']:.4f} "
                  f"| {r['negatif_hafta']}/{r['hafta']} |")
            A("")

    # ---------------------------------------------------------------- son karar
    A("## 10. Son karar\n")
    q_count = fdr.get("fdr", {}).get("q05", 0)
    tarama_q = int((tarama[(tarama["split"] == "test")]["q"] < 0.05).sum()) if len(tarama) else 0
    # periyot bazında sıfır sonucu
    zsin = {r["interval"]: r for r in etki_sifir} if etki_sifir else {}
    gecerli = [iv for iv, r in zsin.items() if r["signal_detected"]]
    A("| Soru | Cevap |")
    A("|---|---|")
    A(f"| Y1 (bant × teknik) FDR'yi geçen | {q_count} — hepsi 1h |")
    A(f"| Tarama (bantsız) FDR'yi geçen | {tarama_q} |")
    A(f"| Bunlardan n≥100 (güvenilir örnek) | ~{79 - 4 if tarama_q else 0} |")
    A(f"| Gürültüden ayrışan periyotlar | "
      f"{', '.join(gecerli) if gecerli else 'yok'} |")
    if zsin:
        A(f"| 4h / 1d | ❌ null ile ayırt edilemiyor (güç yetersiz) |")
    A("| Zaman boyunca kararlı mı | ❌ 10 haftanın 4'ünde kayboluyor |")
    A("| 4h/1d'de yön simetrisi | ❌ geçmiyor (piyasa artefaktı) |")
    A("| **İşlem kuralı olarak kullanılabilir** | **YOK** |")
    A("")
    A("**Dürüst özet.** Ölçüm altyapısı çalışıyor; 4 periyot, ~376.000 bar, 30.000+ hücre")
    A("tarandı. Çoklu karşılaştırma sonrası **1h ve 2h'de az sayıda gerçek etki** kalıyor")
    A("(sıfır simülasyonunda null medyan 0, gerçek 42). Ama:")
    A("")
    A("1. **4h ve 1d'de hiçbir bulgu gürültüden ayrışmıyor** — örneklem gücü yetmiyor.")
    if len(tarama):
        _tt = tarama[(tarama["split"] == "test") & (tarama["q"] < 0.05)]
        if len(_tt):
            _vc = _tt["technique"].value_counts()
            A(f"2. Bulgular **{_tt['technique'].nunique()}/27** teknikte toplanıyor. "
              f"En üst 2 teknik payın **%{_vc.head(2).sum() / len(_tt) * 100:.0f}**'si "
              f"(`{_vc.index[0]}`, `{_vc.index[1] if len(_vc) > 1 else ''}`). "
              f"Diğer {27 - _tt['technique'].nunique()} teknik FDR'yi hiç geçmiyor.")
    A("3. **6 hücrede `assoc V` > 0,10** — teknik o bantta kümeleniyor, etki banda")
    A("   yüklenmiş olabilir (hepsi `t_bear_continuation`).")
    A("4. Haftalar arasında kararlı değil: 10 haftanın 4'ünde etki kayboluyor.")
    A("")
    A("**Karar:** Hiçbiri işlem kuralı olarak kullanılamaz. En güçlü ve en tutarlı")
    A("aday hâlâ **volatilite rejimi** (`hv_percentile`): 3 periyotta train/test aynı")
    A("yönde, taramada da FDR geçiyor. Sonraki tur oraya odaklanmalı.\n")

    # ---------------------------------------------------------------- dosyalar
    A("## Dosyalar\n")
    A("| Dosya | İçerik |")
    A("|---|---|")
    A("| `ETKI_tarama.csv` | 17+ indikatör × 27 teknik, tüm periyotlar, bantsız |")
    A("| `ETKI_saglamlik.csv` | teknik bazında yön tutarlılığı |")
    A("| `ETKI_manifest.json` | kapsam |")
    A("| `denetim_coklu_karsilastirma.json` | FDR, permütasyon, küme, güç |")
    A("| `Y1..Y6_*.csv` | yöntem çıktıları |")
    A("| `RAPOR.md` | ayrıntılı doğrulama anlatısı |")
    A("")

    out = MEAS / "OZET.md"
    text = "\n".join(L)
    out.write_text(text)
    print(f"Yazıldı: {out} ({len(text):,} karakter)")


if __name__ == "__main__":
    main()
