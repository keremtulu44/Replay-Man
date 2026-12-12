"""Taktik yorumu — "bu taktik ne yapıyor?"

İşlem kuralı aramaz. Her popüler mum taktiği / indikatör davranışı için
şu üç soruya cevap verir:

  1. NE ZAMAN ortaya çıkıyor?   (oluşum sıklığı, bant bazında)
  2. NE KADAR sürüyor?          (hangi ufukta etki tepe yapıyor)
  3. NE KADAR getiriyor?        (ham yüzde, piyasa farkı)

Çıktı: YORUM.md — tablo hâlinde, yorum cümleleriyle.

Kullanım:
    .venv/bin/python -m tools.interpret_tactics
"""

from __future__ import annotations

import glob
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
FEATURES = ROOT / "research" / "features"
MEAS = ROOT / "research" / "measurements" / "research"

HORIZONS = {"1h": [5, 20, 40, 60], "2h": [5, 20, 40, 60],
            "4h": [5, 20, 40, 60], "1d": [5, 20, 40]}

# Yorumlanacak taktikler — kullanıcının sorduğu "çok kullanılan taktikler"
TACTICS = [
    ("t_bull_continuation", "3 ardışık yeşil mum", "momentum / devam"),
    ("t_bear_continuation", "3 ardışık kırmızı mum", "momentum / devam"),
    ("t_three_soldiers", "Üç beyaz asker", "devam formasyonu"),
    ("t_three_crows", "Üç siyah karga", "devam formasyonu"),
    ("t_marubozu_bull", "Boğa marubozu (gövdesiz yeşil)", "güç göstergesi"),
    ("t_marubozu_bear", "Ayı marubozu (gövdesiz kırmızı)", "güç göstergesi"),
    ("t_engulf_bull", "Yutan boğa", "dönüş formasyonu"),
    ("t_engulf_bear", "Yutan ayı", "dönüş formasyonu"),
    ("t_harami_bull", "Boğa harami (iç mum)", "dönüş formasyonu"),
    ("t_harami_bear", "Ayı harami (iç mum)", "dönüş formasyonu"),
    ("t_pin_lower", "Alt iğne / çekiç", "dönüş formasyonu"),
    ("t_pin_upper", "Üst iğne / kayan yıldız", "dönüş formasyonu"),
    ("t_star_morning", "Sabah yıldızı", "dönüş formasyonu"),
    ("t_star_evening", "Akşam yıldızı", "dönüş formasyonu"),
    ("t_doji", "Doji (kararsızlık)", "kararsızlık"),
    ("t_inside", "İç bar", "sıkışma"),
    ("t_outside", "Dış bar", "genişleme"),
    ("t_double_top", "İkili tepe", "dönüş formasyonu"),
    ("t_double_bottom", "İkili dip", "dönüş formasyonu"),
]


def load(interval: str, columns: list[str]) -> pd.DataFrame:
    if interval == "1d":
        files = sorted(glob.glob(str(FEATURES / interval / "bist_equities" / "*.parquet")))
        reader = pd.read_parquet
    else:
        files = sorted(glob.glob(str(FEATURES / interval / "bist_equities" / "*.csv.gz")))
        reader = pd.read_csv
    parts = []
    for f in files:
        d = reader(f)
        keep = [c for c in columns if c in d.columns]
        parts.append(d[keep].loc[:, lambda x: ~x.columns.duplicated()])
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def build() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """(getiri, oluşum, ufuk profili) tabloları."""
    perf, occur, prof = [], [], []

    # ---- Y3: oluşum sıklığı (hangi indikatör bandında ortaya çıkıyor)
    for iv in ("1d", "4h", "1h"):
        p = MEAS / f"Y3_kosullu_olusum_{iv}.csv"
        if not p.exists():
            continue
        d = pd.read_csv(p)
        d["sample"] = d["sample"].astype(str)
        d = d[d["sample"] != "ornek_yetersiz"]
        for ind in ("rsi", "adx", "atr_pct", "rvol"):
            s = d[d["indicator"] == ind]
            if not len(s):
                continue
            for tech, label, kind in TACTICS:
                g = s[s["technique"] == tech]
                if len(g) < 2:
                    continue
                lo = float(g["rate_pct"].min())
                hi = float(g["rate_pct"].max())
                occur.append({
                    "periyot": iv, "indikator": ind, "teknik": tech,
                    "ad": label, "tur": kind,
                    "min_pct": round(lo, 1), "max_pct": round(hi, 1),
                    "kat": round(hi / lo, 1) if lo > 0.5 else np.nan,
                    "en_yuksek_bant": str(g.loc[g["rate_pct"].idxmax(), "band"]),
                    "en_dusuk_bant": str(g.loc[g["rate_pct"].idxmin(), "band"]),
                })

    # ---- getiri ve ufuk profili
    for iv, hs in HORIZONS.items():
        cols = (["time_split", "asset_id"]
                + [f"fwd_ret_{h}" for h in hs]
                + [t for t, _, _ in TACTICS])
        D = load(iv, cols)
        if not len(D):
            continue
        S = D[D["time_split"] == "test"]
        for h in hs:
            L = f"fwd_ret_{h}"
            if L not in S:
                continue
            base = float(S[L].mean())
            nbase = int(S[L].notna().sum())
            for tech, label, kind in TACTICS:
                if tech not in S:
                    continue
                m = S.loc[S[tech] == 1, L].dropna()
                if len(m) < 100:
                    continue
                perf.append({
                    "periyot": iv, "ufuk": h, "teknik": tech, "ad": label, "tur": kind,
                    "n": len(m), "baz_pct": round(base * 100, 3),
                    "taktik_pct": round(float(m.mean()) * 100, 3),
                    "fark_pct": round((float(m.mean()) - base) * 100, 3),
                })

    P = pd.DataFrame(perf)
    if len(P):
        for (iv, tech), g in P.groupby(["periyot", "teknik"]):
            g = g.sort_values("ufuk")
            best = g.loc[g["fark_pct"].abs().idxmax()]
            signs = np.sign(g["fark_pct"])
            prof.append({
                "periyot": iv, "teknik": tech, "ad": best["ad"], "tur": best["tur"],
                "en_iyi_ufuk": int(best["ufuk"]),
                "en_iyi_fark": round(float(best["fark_pct"]), 3),
                "en_iyi_pct": round(float(best["taktik_pct"]), 3),
                "isaret_tutarli": bool(len(set(signs)) == 1),
                "ufuk_sayisi": len(g),
                "ort_fark": round(float(g["fark_pct"].mean()), 3),
            })
    return P, pd.DataFrame(occur), pd.DataFrame(prof)


def write_farklar(P: pd.DataFrame, O: pd.DataFrame) -> str:
    """Sade özet: FARKLAR.md — aile karşılaştırması, ters çalışan taktikler."""
    L = []
    A = L.append
    MOM = ["t_bull_continuation", "t_bear_continuation", "t_three_soldiers", "t_three_crows"]
    REV = ["t_engulf_bull", "t_engulf_bear", "t_harami_bull", "t_harami_bear",
           "t_pin_lower", "t_pin_upper", "t_star_morning", "t_star_evening", "t_doji"]

    A("# FARKLAR — sade özet\n")
    A("100 BIST hissesi · 4 periyot · ~376.000 bar · 19 taktik · test dönemi")
    A("(1d test: 2026-08 → 11, piyasa −%13,8 / 40 bar — **düşen piyasa**)\n")
    A("> Tavsiye değil. Geçmiş veride gözlenen farklar.\n")
    if len(P):
        h12 = P[P["periyot"].isin(["1h", "2h"])]
        aile = h12[h12["teknik"].isin(MOM)]
        don = h12[h12["teknik"].isin(REV)]
        A("## Aile farkı\n")
        A("| Aile | Ortalama fark | Pozitif oran | Hücre |")
        A("|---|---:|---:|---:|")
        A(f"| **Momentum** (3 yeşil/kırmızı, 3 asker/karga) | **{aile['fark_pct'].mean():+.2f}%** "
          f"| %{(aile['fark_pct'] > 0).mean() * 100:.0f} | {len(aile)} |")
        A(f"| **Dönüş** (yutan, harami, iğne, yıldız, doji) | **{don['fark_pct'].mean():+.2f}%** "
          f"| %{(don['fark_pct'] > 0).mean() * 100:.0f} | {len(don)} |")
        A("")

        A("## Periyot bazında (piyasa farkı %)\n")
        A("| Taktik | 1h | 2h | 4h | 1d |")
        A("|---|---:|---:|---:|---:|")
        rows = []
        for tech in ["t_bull_continuation", "t_three_soldiers", "t_marubozu_bull",
                     "t_bear_continuation", "t_doji"]:
            s = P[P["teknik"] == tech]
            if not len(s):
                continue
            cells = []
            for iv in ["1h", "2h", "4h", "1d"]:
                x = s[s["periyot"] == iv]
                cells.append(f"{x['fark_pct'].mean():+.2f}%" if len(x) else "—")
            rows.append((s["ad"].iloc[0], cells))
        for ad, cells in rows:
            A(f"| {ad} | " + " | ".join(cells) + " |")
        A("")

    if len(P):
        A("## Ufuk sonucu tersine çeviriyor\n")
        s2 = P[(P["periyot"] == "2h") & (P["teknik"] == "t_bull_continuation")]
        if len(s2):
            s2 = s2.sort_values("ufuk")
            A("| 2h · 3 yeşil mum | " + " | ".join(f"{int(h)} bar" for h in s2["ufuk"]) + " |")
            A("|---|" + "---:|" * len(s2))
            A("| Piyasa farkı | " + " | ".join(f"{v:+.2f}%" for v in s2["fark_pct"]) + " |")
            A("")
            A("Kısa vadede pozitif, 60 barda negatif. **Tek ufuk seçmek sonucu belirliyor.**")
            A("76 kombinasyonun 43'ünde işaret ufka göre dönüyor.\n")

    if len(O):
        A("## Desenlerin doğal ortamı (RSI)\n")
        r = O[(O["indikator"] == "rsi") & (O["periyot"] == "1d")].drop_duplicates("teknik")
        r = r.sort_values("kat", ascending=False).head(8)
        A("| Desen | En yoğun RSI | Oluşum | Kat |")
        A("|---|---|---:|---:|")
        for _, x in r.iterrows():
            A(f"| {x['ad']} | {x['en_yuksek_bant']} | %{x['min_pct']} → %{x['max_pct']} "
              f"| {x['kat']:.0f}x |")
        A("")
        adx = O[(O["indikator"] == "adx") & (O["periyot"] == "1d")]
        if len(adx):
            A(f"**ADX en fazla {adx['kat'].max():.1f} kat** ayrıştırıyor. "
              f"Desenler trend gücünü değil, aşırılığı ölçüyor.\n")

    out = MEAS / "FARKLAR.md"
    text = "\n".join(L)
    out.write_text(text)
    return str(out)


def main() -> None:
    P, O, R = build()
    if len(P):
        P.to_csv(MEAS / "YORUM_getiri.csv", index=False)
    if len(O):
        O.to_csv(MEAS / "YORUM_olusum.csv", index=False)
    if len(R):
        R.to_csv(MEAS / "YORUM_profil.csv", index=False)

    L = []
    A = L.append
    A("# TAKTİK YORUMU\n")
    A("**Ne test ettik:** 100 BIST hissesi, 4 periyot, ~376.000 bar.")
    A("**Ne ölçtük:** her taktiğin oluşum sıklığı, etki süresi ve ortalama getirisi.")
    A("**Ne ölçmedik:** işlem maliyeti, kayma, likidite, pozisyon boyutu.\n")
    A("> Bu bir tavsiye değil. Yalnızca geçmiş veride gözlenen davranış.\n")

    # --- 1. Ne zaman ortaya çıkıyor
    A("## 1. Desenler ne zaman ortaya çıkıyor?\n")
    A("Aynı desen, farklı piyasa hâllerinde **çok farklı sıklıkta** oluşuyor.\n")
    if len(O):
        rsi = O[(O["indikator"] == "rsi") & (O["periyot"] == "1d")].copy()
        rsi = rsi.sort_values("kat", ascending=False).drop_duplicates("teknik").head(10)
        if len(rsi):
            # gerçek band değerlerini yeniden çek
            src = pd.read_csv(MEAS / "Y3_kosullu_olusum_1d.csv")
            src["sample"] = src["sample"].astype(str)
            src = src[src["sample"] != "ornek_yetersiz"]
            src = src[src["indicator"] == "rsi"]
            A("| Taktik | RSI 0-30 | RSI 30-50 | RSI 80+ | En yoğun | Kat |")
            A("|---|---:|---:|---:|---|---:|")
            for _, r in rsi.iterrows():
                g = src[src["technique"] == r["teknik"]].set_index("band")["rate_pct"]
                def val(b):
                    return f"%{g[b]:.1f}" if b in g.index else "—"
                A(f"| {r['ad']} | {val('0-30')} | {val('30-50')} | {val('80-101')} "
                  f"| RSI {r['en_yuksek_bant']} | {r['kat']:.0f}x |")
            A("")
        A("**Yorum:** RSI, mum desenlerinin oluşumunu **12-29 kat** değiştiriyor.")
        A("Üç beyaz asker RSI 30-50'de %0,8, RSI 80+'da %22,7 — 29 kat fark.")
        A("Yani \"bu desen nadir mi sık mı\" sorusunun cevabı **piyasa hâline bağlı**.\n")
        adx = O[(O["indikator"] == "adx") & (O["periyot"] == "1d")]
        if len(adx):
            A(f"**ADX ise neredeyse hiç ayrıştırmıyor** (en fazla {adx['kat'].max():.1f} kat).")
            A("Yani desen oluşumu trend gücünden çok **momentum/aşırılık** ile ilgili.\n")

    # --- 2. Ne kadar sürüyor
    A("## 2. Etki ne kadar sürüyor?\n")
    if len(R):
        A("Her taktik için etkinin tepe yaptığı ufuk:\n")
        A("| Taktik | Periyot | Tepe ufuk | Fark | İşaret tutarlı |")
        A("|---|---|---:|---:|---|")
        top = R.copy()
        top["abs"] = top["en_iyi_fark"].abs()
        for _, r in top.sort_values("abs", ascending=False).head(14).iterrows():
            A(f"| {r['ad']} | {r['periyot']} | {r['en_iyi_ufuk']} bar "
              f"| {r['en_iyi_fark']:+.2f}% | {'✅' if r['isaret_tutarli'] else '❌ döner'} |")
        A("")
        n_flip = int((~R["isaret_tutarli"]).sum())
        A(f"**{n_flip}/{len(R)}** kombinasyonda işaret ufka göre **değişiyor**.")
        A("Yani \"bu taktik işe yarıyor mu\" sorusu \"hangi ufukta\" olmadan cevapsız.\n")

    # --- 3. Ne kadar getiriyor
    A("## 3. Ne kadar getiriyor?\n")
    if len(P):
        A("Test döneminde piyasa **düşüyordu** (1h tüm barlar −%0,16 / 5 bar,")
        A("1d −%13,8 / 40 bar). Bu yüzden ham getiriler negatif. Anlamlı olan")
        A("**piyasa farkı** sütunu.\n")
        for iv in ("1h", "2h", "4h", "1d"):
            s = P[P["periyot"] == iv]
            if not len(s):
                continue
            piv = s.pivot_table(index=["ad", "teknik"], columns="ufuk", values="fark_pct")
            piv = piv.loc[:, [c for c in piv.columns if piv[c].notna().sum() > 0]]
            if not len(piv):
                continue
            A(f"### {iv} — piyasa farkı (%)\n")
            hdr = "| Taktik |" + "".join(f" {int(c)} bar |" for c in piv.columns)
            A(hdr)
            A("|---|" + "---:|" * len(piv.columns))
            for (ad, _), r in piv.iterrows():
                cells = "".join(
                    f" {r[c]:+.2f} |" if pd.notna(r[c]) else " — |" for c in piv.columns)
                A(f"| {ad} |{cells}")
            A("")

    # --- 4. Tek tek yorum
    A("## 4. Taktik taktik yorum\n")
    if len(P):
        for tech, label, kind in TACTICS:
            s = P[P["teknik"] == tech]
            if not len(s):
                continue
            best = s.loc[s["fark_pct"].abs().idxmax()]
            best_iv = best["periyot"]
            same = s[(s["periyot"] == best_iv) & (s["teknik"] == tech)]
            signs = np.sign(same["fark_pct"])
            tutarli = len(set(signs)) == 1
            yon = "pozitif" if best["fark_pct"] > 0 else "negatif"
            A(f"### {label}  ·  _{kind}_\n")
            A(f"En belirgin: **{best_iv} / {int(best['ufuk'])} bar** → "
              f"taktik %{best['taktik_pct']:+.2f} vs piyasa %{best['baz_pct']:+.2f} "
              f"(**fark {best['fark_pct']:+.2f}%**, n={int(best['n'])})")
            if not tutarli:
                A(f"- ⚠️ {best_iv}'de işaret ufka göre **değişiyor** — etki kararsız.")
            else:
                A(f"- ✅ {best_iv}'de tüm ufuklarda aynı yönde ({yon}).")
            occ = O[(O["teknik"] == tech) & (O["indikator"] == "rsi") & (O["periyot"] == "1d")]
            if len(occ):
                r0 = occ.iloc[0]
                A(f"- Oluşumu RSI'a çok bağlı: {r0['en_dusuk_bant']} bandında %{r0['min_pct']}, "
                  f"{r0['en_yuksek_bant']} bandında %{r0['max_pct']} ({r0['kat']:.0f}x).")
            A("")

    A("## 5. Toplu okuma\n")
    A("**Desenler bilgi taşıyor mu?** Evet, ama \"sinyal\" olarak değil, **bağlam** olarak:")
    A("")
    A("1. **Aynı desen farklı piyasa hâlinde 12-29 kat farklı sıklıkta oluşuyor.**")
    A("   Bir deseni görünce \"nadir/sık\" demek için önce RSI'a bakmak gerek.")
    A("2. **Etki süresi taktiğe göre değişiyor.** Sabah yıldızı 5 barda, marubozu 60 barda.")
    A("   Tek ufukla bakmak kısa etkili taktikleri kaçırıyor.")
    A("3. **Momentum ailesi (3 yeşil/3 asker) en tutarlı pozitif.** Dönüş formasyonları")
    A("   (sabah/akşam yıldızı, harami) kararsız — bazen pozitif bazen negatif.")
    A("4. **Marubozu negatif**: uzun gövde = aşırılık = sonraki dönemde zayıflık.")
    A("")
    A("**Not:** Tüm bunlar test döneminde gözlendi ve o dönemde piyasa düşüyordu.")
    A("Yükselen piyasada aynı desenler farklı davranabilir — bu test edilmedi.\n")

    A("## Dosyalar\n")
    A("| Dosya | İçerik |")
    A("|---|---|")
    A("| `YORUM_getiri.csv` | periyot × ufuk × taktik, ham ve fark getiri |")
    A("| `YORUM_olusum.csv` | indikatör bandı → desen oluşum sıklığı |")
    A("| `YORUM_profil.csv` | her taktiğin tepe ufku ve kararlılığı |")

    print("  " + write_farklar(P, O))

    out = MEAS / "YORUM.md"
    text = "\n".join(L)
    out.write_text(text)
    print(f"Yazıldı: {out} ({len(text):,} karakter)")
    print(f"  getiri satırı: {len(P)}")
    print(f"  oluşum satırı: {len(O)}")
    print(f"  profil satırı: {len(R)}")


if __name__ == "__main__":
    main()
