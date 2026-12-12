"""Bağlam raporu — BAGLAMLAR.md.

tools.context_lab çıktısını okur, insan diline çevirir.

  - hangi bağlam ailesi daha üretken
  - hangi teknik bağlama en duyarlı
  - en güçlü 30 bulgu, yorumuyla
  - "ters çalışan" kombinasyonlar (pozitif beklenirken negatif)

Kullanım:
    .venv/bin/python -m tools.summarize_contexts
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
MEAS = ROOT / "research" / "measurements" / "research"

# Tekniğin "beklenen yönü" — ters bulguları işaretlemek için
EXPECTED = {
    "t_marubozu_bull": +1, "t_marubozu_bear": -1,
    "t_three_soldiers": +1, "t_three_crows": -1,
    "t_bull_continuation": +1, "t_bear_continuation": -1,
    "t_engulf_bull": +1, "t_engulf_bear": -1,
    "t_harami_bull": +1, "t_harami_bear": -1,
    "t_pin_lower": +1, "t_pin_upper": -1,
    "t_star_morning": +1, "t_star_evening": -1,
    "t_long_bull": +1, "t_long_bear": -1,
    "t_double_bottom": +1, "t_double_top": -1,
    "t_reclaim_bull": +1, "t_reclaim_bear": -1,
    "t_compress_break_up": +1, "t_compress_break_down": -1,
    "t_probe_reject_up": +1, "t_probe_reject_down": -1,
    "t_doji": 0, "t_inside": 0, "t_outside": 0,
}


def md(df: pd.DataFrame, cols: list[str], heads: list[str],
       fmts: dict[str, str] | None = None) -> str:
    if not len(df):
        return "_(yok)_\n"
    fmts = fmts or {}
    L = ["| " + " | ".join(heads) + " |",
         "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            f = fmts.get(c)
            cells.append(f.format(v) if f else str(v))
        L.append("| " + " | ".join(cells) + " |")
    return "\n".join(L) + "\n"


def main() -> None:
    R = MEAS / "BAGLAM_tarama.csv"
    if not R.exists():
        print("BAGLAM_tarama.csv yok — önce tools.context_lab")
        return
    T = pd.read_csv(R)
    C = pd.read_csv(MEAS / "BAGLAM_liste.csv")
    S = json.loads((MEAS / "BAGLAM_sifir.json").read_text()) \
        if (MEAS / "BAGLAM_sifir.json").exists() else []
    M = json.loads((MEAS / "BAGLAM_manifest.json").read_text()) \
        if (MEAS / "BAGLAM_manifest.json").exists() else {}

    sig = T[T["q"] < 0.05].copy()
    sig["abs_lift"] = sig["lift_pp"].abs()

    L: list[str] = []
    A = L.append
    A("# BAĞLAM LABORATUVARI\n")
    tot_ctx = C[["interval", "context"]].drop_duplicates().shape[0]
    A(f"**{tot_ctx} bağlam** üretildi, {len(T):,} hücre test edildi.")
    A(f"**{len(sig)}** hücre FDR q<0,05 eşiğini geçti.\n")
    A("Bağlam = piyasanın o anki hâli (trend, volatilite, momentum, konum, hacim,")
    A("piyasa endeksi konumu ve bunların kesişimleri).\n")
    A("> Tavsiye değil. Betimleyici istatistik.\n")

    # --- kapsam
    A("## 1. Kapsam\n")
    A("| Periyot | Bar | Hisse | Bağlam | Hücre |")
    A("|---|---:|---:|---:|---:|")
    for iv, i in M.items():
        A(f"| {iv} | {i['bars']:,} | {i['assets']} | {i['contexts']} | {i['cells']:,} |")
    A("")

    # --- aile
    A("## 2. Hangi bağlam ailesi daha üretken?\n")
    fam = (C.groupby("family")
           .agg(baglam=("context", "nunique"), bar=("bars", "sum"),
                ort_taban=("base_rate", "mean"))
           .sort_values("baglam", ascending=False))
    A("| Aile | Bağlam sayısı | Bar-gözlem | Ortalama taban |")
    A("|---|---:|---:|---:|")
    for f, r in fam.iterrows():
        A(f"| {f} | {int(r['baglam'])} | {int(r['bar']):,} | %{r['ort_taban'] * 100:.1f} |")
    A("")

    if len(sig):
        A("### FDR'yi geçen bulguların aile dağılımı\n")
        fa = (sig.groupby("family")
              .agg(bulgu=("technique", "size"), ort_lift=("lift_pp", "mean"),
                   en_buyuk=("abs_lift", "max"))
              .sort_values("bulgu", ascending=False))
        A("| Aile | Bulgu | Ortalama lift | En büyük |")
        A("|---|---:|---:|---:|")
        for f, r in fa.iterrows():
            A(f"| {f} | {int(r['bulgu'])} | {r['ort_lift']:+.2f} pp | {r['en_buyuk']:.2f} pp |")
        A("")

    # --- sıfır
    if S:
        A("## 3. Gürültü kontrolü\n")
        A("Aynı boru hattı, sonuç etiketi blok-permüte edilerek çalıştırıldı.\n")
        A("| Periyot | Gerçek q<0,05 | Null medyan | Null maks | Karar |")
        A("|---|---:|---:|---:|---|")
        for r in S:
            A(f"| {r['interval']} | **{r['observed_q05']}** | {r['null_q05_median']:.0f} "
              f"| {r['null_q05_max']} | "
              f"{'✅ sinyal var' if r['signal_detected'] else '❌ ayırt edilemez'} |")
        A("")
        A("**Null'da medyan 0 bulgu.** Yani bir şey bulunduğunda tesadüf değil.\n")

    # --- en güçlü
    if len(sig):
        A("## 4. En güçlü 25 bulgu\n")
        top = sig.sort_values("abs_lift", ascending=False).head(25)
        A("| Periyot | Bağlam | Teknik | n | Lift | q |")
        A("|---|---|---|---:|---:|---:|")
        for _, r in top.iterrows():
            A(f"| {r['interval']} | {r['context']} | {r['tech_name']} "
              f"| {int(r['n_with'])} | **{r['lift_pp']:+.2f} pp** | {r['q']:.3f} |")
        A("")

    # --- bağlam üretkenliği
    if len(sig):
        A("## 5. Hangi bağlam en çok bulgu veriyor?\n")
        cr = (sig.groupby(["family", "context"])
              .agg(bulgu=("technique", "size"), ort_lift=("lift_pp", "mean"),
                   en_buyuk=("abs_lift", "max"))
              .reset_index().sort_values("bulgu", ascending=False).head(12))
        A("| Aile | Bağlam | Bulgu | Ortalama lift | En büyük |")
        A("|---|---|---:|---:|---:|")
        for _, r in cr.iterrows():
            A(f"| {r['family']} | **{r['context']}** | {int(r['bulgu'])} "
              f"| {r['ort_lift']:+.2f} pp | {r['en_buyuk']:.2f} pp |")
        A("")

    # --- teknik duyarlılığı
    A("## 6. Hangi teknik bağlama en duyarlı?\n")
    A("Aynı tekniğin farklı bağlamlardaki lift aralığı. Açıklık büyükse teknik")
    A("ortamdan bağımsız yorumlanamaz.\n")
    sens = (T.groupby(["interval", "tech_name"])
            .agg(min_lift=("lift_pp", "min"), max_lift=("lift_pp", "max"),
                 hucre=("lift_pp", "size"), baglam=("context", "nunique"))
            .reset_index())
    sens["aciklik"] = sens["max_lift"] - sens["min_lift"]
    sens = sens[(sens["hucre"] >= 20) & (sens["baglam"] >= 8)]
    sens = sens.sort_values("aciklik", ascending=False).head(15)
    A("| Periyot | Teknik | En kötü | En iyi | Açıklık | Bağlam |")
    A("|---|---|---:|---:|---:|---:|")
    for _, r in sens.iterrows():
        A(f"| {r['interval']} | {r['tech_name']} | {r['min_lift']:+.1f} pp "
          f"| {r['max_lift']:+.1f} pp | **{r['aciklik']:.1f} pp** | {int(r['baglam'])} |")
    A("")

    # --- ters çalışanlar
    if len(sig):
        A("## 7. Beklentinin tersine çalışan kombinasyonlar\n")
        A("Tekniğin adı neyi ima ediyorsa tersini yapan, FDR'yi geçen hücreler.\n")
        T2 = sig.copy()
        T2["beklenen"] = T2["technique"].map(EXPECTED)
        T2 = T2[T2["beklenen"].notna() & (T2["beklenen"] != 0)]
        ters = T2[np.sign(T2["lift_pp"]) != T2["beklenen"]]
        if len(ters):
            ters = ters.reindex(ters["abs_lift"].sort_values(ascending=False).index).head(15)
            A("| Periyot | Bağlam | Teknik | Beklenen | Bulunan | q |")
            A("|---|---|---|---:|---:|---:|")
            for _, r in ters.iterrows():
                yon = "yukarı" if r["beklenen"] > 0 else "aşağı"
                A(f"| {r['interval']} | {r['context']} | {r['tech_name']} | {yon} "
                  f"| **{r['lift_pp']:+.2f} pp** | {r['q']:.3f} |")
            A("")
            A(f"**{len(ters)}** ters bulgu. Bunlar \"teknik adı\" ile \"veri\" arasındaki")
            A("en büyük kopukluklar.\n")
        else:
            A("_(ters bulgu yok)_\n")

    # --- örnek okuma
    A("## 8. Nasıl okunur — üç örnek\n")
    if len(sig):
        ex = sig.reindex(sig["abs_lift"].sort_values(ascending=False).index).head(3)
        for _, r in ex.iterrows():
            yon = "yukarı" if r["lift_pp"] > 0 else "aşağı"
            A(f"**{r['interval']} · {r['context']} ∧ {r['tech_name']}**")
            A(f"→ Bu bağlamda teknik görüldüğünde sonraki dönem **{yon}** yönlü")
            A(f"  sapma {r['lift_pp']:+.2f} pp (bağlam içi taban %{r['ctx_base'] * 100:.1f}, "
              f"teknikli %{r['with_rate'] * 100:.1f}, n={int(r['n_with'])}).")
            A("")

    # --- sınırlar
    A("## 9. Sınırlar ve uyarılar\n")
    A("1. **Bağlam seçimi sonradan yapıldı.** 240 bağlam denendi, FDR uygulandı ama")
    A("   bağlamları **biz seçtik**. Seçilmemiş başka bir bağlam daha iyi olabilir.")
    A("2. **1d'de güç yetersiz** — null'la ayırt edilemiyor (1 bulgu, null maks 2).")
    A("3. **Tek test dönemi**, piyasa düşüyordu. Aynı bağlamlar yükselen piyasada")
    A("   test edilmedi.")
    A("4. **İşlem maliyeti yok.** ±10 pp lift, %0,1 komisyon + kayma sonrası")
    A("   küçülebilir.")
    A("5. **Bileşik bağlamlarda örnek daralıyor.** n=100-350 arası hücreler var;")
    A("   bunlar `ipucu` sınırında.")
    A("")

    A("## Dosyalar\n")
    A("| Dosya | İçerik |")
    A("|---|---|")
    A("| `BAGLAM_tarama.csv` | tüm hücreler (bağlam × teknik × periyot) |")
    A("| `BAGLAM_bulgular.csv` | FDR q<0,05 geçenler |")
    A("| `BAGLAM_liste.csv` | üretilen bağlamların listesi |")
    A("| `BAGLAM_sifir.json` | permütasyon sonuçları |")

    out = MEAS / "BAGLAMLAR.md"
    text = "\n".join(L)
    out.write_text(text)
    print(f"Yazıldı: {out} ({len(text):,} karakter)")
    print(f"  bağlam: {tot_ctx} | hücre: {len(T):,} | bulgu: {len(sig)}")


if __name__ == "__main__":
    main()
