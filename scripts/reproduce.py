#!/usr/bin/env python3
"""Reproduce the quail probiotic duplicate-publication audit.

Reads the four bundled JATS XML files in ../data, checks their SHA-256 sums,
re-parses every table value used in the README, checks each numerical claim,
and (with --figures) regenerates the proof figures in ../figures.

Usage:
    python3 scripts/reproduce.py            # verify checksums and all claims
    python3 scripts/reproduce.py --figures  # also regenerate figures/*.png

Dependencies: Python >= 3.8 standard library; matplotlib only for --figures.
"""
import hashlib
import os
import re
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
FIGS = os.path.join(ROOT, "figures")

PASS = 0
FAIL = 0


def check(cond, msg):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  PASS  {msg}")
    else:
        FAIL += 1
        print(f"  FAIL  {msg}")


def txt(e):
    return " ".join("".join(e.itertext()).split()) if e is not None else ""


NUM = re.compile(r"^[<>]?\s*-?\d+(?:\.\d+)?")


def num(cell):
    """Numeric value at the start of a table cell, ignoring superscript letters."""
    m = NUM.match(cell.replace("\u2212", "-").strip())
    if not m:
        raise ValueError(f"no number in cell {cell!r}")
    return float(m.group(0).replace("<", "").replace(">", "").strip())


def load(pmcid):
    return ET.parse(os.path.join(DATA, pmcid + ".xml")).getroot()


def tables(root):
    out = {}
    for tw in root.iter("table-wrap"):
        label = txt(tw.find("label"))
        rows = []
        for tr in tw.iter("tr"):
            rows.append([txt(c) for c in tr if c.tag in ("td", "th")])
        out[label] = rows
    return out


def data_rows(rows, n_groups):
    """Return the first n_groups rows whose first cell is a treatment label."""
    res = []
    for r in rows:
        if not r or len(r) < 2:
            continue
        first = r[0].strip()
        if not re.match(r"^(T\d|Control|\d\.\d+\s*B)", first):
            continue
        res.append(r)
        if len(res) == n_groups:
            break
    return res


def stat_row(rows, key):
    for r in rows:
        if r and r[0].strip().lower().replace(" ", "").startswith(key):
            return r
    raise KeyError(key)


def row_by_label(rows, label):
    for r in rows:
        if r and r[0].strip().lower().startswith(label.lower()):
            return r
    raise KeyError(label)


def meta(root):
    am = root.find(".//article-meta")
    ids = {i.get("pub-id-type"): (i.text or "").strip() for i in am.findall("article-id")}
    authors = []
    for cg in am.iter("contrib-group"):
        for c in cg.findall("contrib"):
            n = c.find("name")
            if n is not None:
                authors.append((txt(n.find("surname")), txt(n.find("given-names"))))
    return {
        "doi": ids.get("doi"),
        "pmcid": ids.get("pmcid"),
        "pmid": ids.get("pmid"),
        "title": txt(am.find(".//title-group/article-title")),
        "journal": txt(root.find(".//journal-meta//journal-title")),
        "volume": txt(am.find("volume")),
        "issue": txt(am.find("issue")),
        "pages": (txt(am.find("page-range")) or
                   (txt(am.find("fpage")) + ("-" + txt(am.find("lpage")) if txt(am.find("lpage")) else ""))
                   or txt(am.find("elocation-id"))),
        "authors": authors,
    }


def body_text(root):
    parts = []
    for tag in ("abstract",):
        for e in root.iter(tag):
            parts.append(txt(e))
    body = root.find("body")
    if body is not None:
        parts.append(txt(body))
    else:
        art = root.find("article")
        if art is not None and art.find("body") is not None:
            parts.append(txt(art.find("body")))
    return " ".join(parts)


def ref_text(root):
    return " ".join(txt(r) for r in root.iter("ref"))


def r2(x):
    return round(x + 1e-9, 2)


# --------------------------------------------------------------------------
def verify_checksums():
    print("[1] Source file SHA-256 checksums")
    with open(os.path.join(DATA, "SHA256SUMS")) as f:
        lines = [l.split() for l in f if l.strip()]
    check(len(lines) == 4, "SHA256SUMS lists 4 files")
    for digest, name in lines:
        with open(os.path.join(DATA, name), "rb") as f:
            got = hashlib.sha256(f.read()).hexdigest()
        check(got == digest, f"{name}: {got}")


def lead1():
    print("[2] Lead 1: Paper A (Poultry Science 2020, PMC7772674) vs Paper B (SJBS 2021, PMC8325023)")
    A = load("PMC7772674")
    B = load("PMC8325023")
    mA, mB = meta(A), meta(B)
    tA, tB = tables(A), tables(B)

    # --- metadata
    check(mA["doi"] == "10.1016/j.psj.2020.04.019", f"Paper A DOI {mA['doi']}")
    check(mA["pmcid"] == "PMC7772674" and mA["pmid"] == "33357710", "Paper A PMCID PMC7772674, PMID 33357710")
    check(mA["journal"] == "Poultry Science" and mA["volume"] == "100" and mA["issue"] == "1"
          and mA["pages"].replace("\u2013", "-") == "84-93", "Paper A Poult Sci 100(1):84-93")
    check(mA["title"].startswith("Growth, carcass characteristics, meat quality, and microbial aspects of growing quail"),
          "Paper A title")
    check(len(mA["authors"]) == 10 and mA["authors"][0] == ("Abou-Kassem", "DE"),
          "Paper A 10 authors, first Abou-Kassem DE")
    check(mB["doi"] == "10.1016/j.sjbs.2021.04.054", f"Paper B DOI {mB['doi']}")
    check(mB["pmcid"] == "PMC8325023" and mB["pmid"] == "34354439", "Paper B PMCID PMC8325023, PMID 34354439")
    check(mB["journal"] == "Saudi Journal of Biological Sciences" and mB["volume"] == "28" and mB["issue"] == "8"
          and mB["pages"] == "4532-4541", "Paper B Saudi J Biol Sci 28(8):4532-4541")
    check(mB["title"].startswith("Effect of graded levels of dietary Bacillus toyonensis and Bifidobacterium bifidum"),
          "Paper B title")
    check(len(mB["authors"]) == 8 and mB["authors"][0] == ("Nour", "Mohamed A."),
          "Paper B 8 authors, first Nour Mohamed A.")
    surA = {a[0] for a in mA["authors"]}
    surB = {a[0] for a in mB["authors"]}
    shared = sorted(surA & surB)
    check(shared == ["Abdel-Moneim", "Abou-Kassem", "Ashour"], f"shared author surnames: {', '.join(shared)}")

    # --- design
    bA, bB = body_text(A), body_text(B)
    check("A total of 1,360 day-old quail chicks were randomly allotted into equal 10 treatments" in bA,
          "Paper A: 1,360 day-old quail chicks, 10 treatments")
    check("One thousand and three hundred sixty at one day of age, quail chicks were randomly divided into ten equal groups" in bB,
          "Paper B: 1,360 one-day-old quail chicks, ten equal groups")

    # --- citation
    refsB = ref_text(B)
    check("psj.2020.04.019" not in refsB and "psj.2020.04.019" not in bB,
          "Paper B reference list/body does not contain Paper A's DOI")
    check("Growth, carcass characteristics, meat quality" not in refsB,
          "Paper B reference list does not contain Paper A's title")
    abouk = [txt(r) for r in B.iter("ref") if "Abou-Kassem" in txt(r)]
    check(len(abouk) == 1 and "2018" in abouk[0] and "Age and sex-related differences" in abouk[0],
          "Paper B's only Abou-Kassem reference is the 2018 Poult Sci paper")

    # --- tables
    A2 = tA["Table 2"]
    A4 = tA["Table 4"]
    B2 = tB["Table 2"]
    B3 = tB["Table 3"]
    B6 = tB["Table 6"]
    a2 = data_rows(A2, 10)
    a4 = data_rows(A4, 10)
    b2 = data_rows(B2, 10)
    b3 = data_rows(B3, 10)
    b6 = data_rows(B6, 10)
    check([r[0] for r in a2] == [f"T{i}" for i in range(1, 11)], "Paper A Table 2 groups T1-T10")
    check([r[0] for r in b2] == ["Control", "0.50 BT", "0.75 BT", "1.00 BT", "1.25 BT", "1.00 BB",
                                 "0.50 BT + 0.50 BB", "0.75 BT + 0.50 BB", "1.00 BT + 0.50 BB",
                                 "1.25 BT + 0.50 BB"], "Paper B Table 2 groups Control, BT/BB doses")

    A_d1 = [num(r[1]) for r in a2]
    A_d21 = [num(r[2]) for r in a2]
    A_d42 = [num(r[3]) for r in a2]
    B_bw = [[num(r[k]) for k in range(1, 8)] for r in b2]  # d1,7,14,21,28,35,42
    B_g = [[num(r[k]) for k in range(1, 8)] for r in b3]   # 6 weekly daily gains + overall
    B_d1 = [r[0] for r in B_bw]
    B_d21 = [r[3] for r in B_bw]
    B_d42 = [r[6] for r in B_bw]
    A_ps = [num(r[1]) for r in a4]
    A_dress = [num(r[2]) for r in a4]
    A_cy = [num(r[4]) for r in a4]
    B_ps = [num(r[1]) for r in b6]
    B_dress = [num(r[2]) for r in b6]
    B_cy = [num(r[6]) for r in b6]

    check(A_d42 == [182.53, 183.52, 191.73, 199.45, 218.21, 203.78, 201.72, 198.62, 206.15, 208.43],
          f"Paper A Table 2 d42 BW: {A_d42}")
    check(B_d42 == [209.83, 206.93, 213.79, 225.07, 241.64, 226.86, 223.22, 221.57, 227.67, 240.97],
          f"Paper B Table 2 d42 BW: {B_d42}")
    check(sum(a == b for a, b in zip(A_d1, B_d1)) == 10, "d1 BW identical in 10/10 groups")
    check(sum(a == b for a, b in zip(A_d21, B_d21)) == 10, "d21 BW identical in 10/10 groups")

    def sem_p(rows, col, stat):
        return stat_row(rows, stat)[col].strip()

    check(sem_p(A2, 1, "sem") == "0.09" and sem_p(B2, 1, "sem") == "0.09"
          and sem_p(A2, 1, "p") == "0.748" and sem_p(B2, 1, "p") == "0.748",
          "d1 SEM 0.09 and P 0.748 identical in both papers")
    check(sem_p(A2, 2, "sem") == "1.91" and sem_p(B2, 4, "sem") == "1.91"
          and sem_p(A2, 2, "p") == "<0.001" and sem_p(B2, 4, "p") == "<0.001",
          "d21 SEM 1.91 and P <0.001 identical in both papers")
    check(sem_p(A2, 3, "sem") == "2.22" and sem_p(B2, 7, "sem") == "2.22",
          "d42 SEM 2.22 in both papers")
    check(sem_p(A2, 3, "p") == "<0.001" and sem_p(B2, 7, "p") == "0.009",
          "d42 P-value differs: Paper A <0.001, Paper B 0.009")

    check(sum(a == b for a, b in zip(A_ps, B_ps)) == 10, "pre-slaughter weight identical in 10/10 groups")
    check(sum(a == b for a, b in zip(A_dress, B_dress)) == 10, "dressing % identical in 10/10 groups")
    check(sum(a == b for a, b in zip(A_cy, B_cy)) == 10, "carcass yield % identical in 10/10 groups")
    for col_a, col_b, name, sem, p in ((1, 1, "pre-slaughter weight", "2.25", "<0.001"),
                                       (2, 2, "dressing %", "0.29", "0.003"),
                                       (4, 6, "carcass yield %", "0.75", "0.001")):
        check(sem_p(A4, col_a, "sem") == sem and sem_p(B6, col_b, "sem") == sem
              and sem_p(A4, col_a, "p") == p and sem_p(B6, col_b, "p") == p,
              f"{name}: SEM {sem}, P {p} identical in both papers")

    diff = [r2(b - a) for a, b in zip(A_d42, B_d42)]
    check(diff == [27.30, 23.41, 22.06, 25.62, 23.43, 23.08, 21.50, 22.95, 21.52, 32.54],
          f"Paper B d42 minus Paper A d42: {diff}")
    check(min(diff) == 21.50 and max(diff) == 32.54 and all(d > 0 for d in diff),
          "Paper B d42 BW is 21.50 to 32.54 g higher in every group")

    # Paper A internal consistency: BW gains equal BW differences
    A_g142 = [num(r[6]) for r in a2]
    check(all(abs((A_d42[i] - A_d1[i]) - A_g142[i]) <= 0.011 for i in range(10)),
          "Paper A Table 2: 1-42 d BW gain = d42 BW - d1 BW in 10/10 groups")

    # Paper B Table 3 vs its own Table 2
    days = [1, 7, 14, 21, 28, 35, 42]
    mism = 0
    mism_1521 = 0
    for i in range(10):
        for k in range(6):
            span = days[k + 1] - days[k]
            rec7 = (B_bw[i][k + 1] - B_bw[i][k]) / 7
            recspan = (B_bw[i][k + 1] - B_bw[i][k]) / span
            ok = min(abs(B_g[i][k] - rec7), abs(B_g[i][k] - recspan)) <= 0.0151
            if not ok:
                mism += 1
                if k == 2:
                    mism_1521 += 1
        rec_all = min(abs(B_g[i][6] - (B_d42[i] - B_d1[i]) / 41), abs(B_g[i][6] - (B_d42[i] - B_d1[i]) / 42))
        if rec_all > 0.0151:
            mism += 1
    check(mism == 23, f"Paper B Table 3 daily gains: {mism} of 70 cells disagree with its own Table 2 BW")
    check(mism_1521 == 10, f"Paper B 15-21 d gain disagrees with its Table 2 BW row in {mism_1521}/10 groups")
    t1_1521 = r2((B_bw[0][3] - B_bw[0][2]) / 7)
    check(B_g[0][2] == 3.12 and t1_1521 == 6.84,
          f"Control 15-21 d: reported {B_g[0][2]} g/d vs {t1_1521} g/d from Table 2 ((d21 - d14)/7)")

    fwd = [r2(B_d1[i] + 7 * sum(B_g[i][:6])) for i in range(10)]
    check(fwd == [184.30, 183.39, 189.87, 197.98, 216.38, 202.94, 200.07, 197.14, 204.96, 216.21],
          f"Paper B d1 + 7 x sum of six weekly daily gains: {fwd}")
    fwd_minus_A = [r2(f - a) for f, a in zip(fwd, A_d42)]
    close = sum(abs(x) <= 2.0 for x in fwd_minus_A)
    check(close == 9, f"gain-integrated d42 within 2 g of Paper A d42 in {close}/10 groups "
                      f"(diffs {fwd_minus_A})")
    check(abs(fwd_minus_A[9] - 7.78) < 1e-9, f"exception T10: integrated {fwd[9]} vs Paper A {A_d42[9]} ({fwd_minus_A[9]:+.2f} g)")
    check(all(B_d42[i] - fwd[i] > 20 for i in range(10)),
          "gain-integrated d42 is >20 g below Paper B's printed d42 in 10/10 groups")

    from21 = [r2(B_d21[i] + 7 * sum(B_g[i][3:6])) for i in range(10)]
    d_from21 = [r2(x - y) for x, y in zip(from21, B_d42)]
    check(all(abs(x) <= 1.0 for x in d_from21),
          f"Paper B d21 BW + 7 x sum(22-28, 29-35, 36-42 d gains) = Paper B d42 BW within 1 g "
          f"(diffs {d_from21})")

    # where the BW trajectory leaves the gain trajectory
    offsets = []
    for i in range(10):
        cum = B_d1[i]
        off = []
        for k in range(6):
            cum += 7 * B_g[i][k]
            off.append(r2(B_bw[i][k + 1] - cum))
        offsets.append(off)
    check(all(abs(o[0]) <= 0.011 and abs(o[1]) <= 0.37 for o in offsets),
          "cumulative gains reproduce Paper B BW at d7 and d14 (within 0.37 g)")
    jump = [o[2] for o in offsets]
    check(min(jump) >= 22.7 and max(jump) <= 27.1,
          f"at d21 Paper B BW exceeds cumulative gains by {min(jump):.2f} to {max(jump):.2f} g")
    check(all(max(o[2:]) - min(o[2:]) <= 1.01 for o in offsets),
          "that gap stays constant (within 1.01 g) from d21 through d42 in every group")

    ratio_A = [p / a for p, a in zip(A_ps, A_d42)]
    ratio_B = [p / b for p, b in zip(B_ps, B_d42)]
    check(abs(min(ratio_A) - 1.003) < 5e-4 and abs(max(ratio_A) - 1.073) < 5e-4,
          f"pre-slaughter / Paper A d42 BW: {min(ratio_A):.3f} to {max(ratio_A):.3f}")
    check(abs(min(ratio_B) - 0.875) < 5e-4 and abs(max(ratio_B) - 0.962) < 5e-4,
          f"pre-slaughter / Paper B d42 BW: {min(ratio_B):.3f} to {max(ratio_B):.3f}")
    pct_below = [(1 - x) * 100 for x in ratio_B]
    check(all(3.5 < x < 13.0 for x in pct_below),
          f"pre-slaughter weight is {min(pct_below):.1f}% to {max(pct_below):.1f}% below Paper B d42 BW")

    return dict(A_d1=A_d1, A_d21=A_d21, A_d42=A_d42, B_bw=B_bw, B_g=B_g, B_d42=B_d42,
                A_ps=A_ps, B_ps=B_ps, fwd=fwd, diff=diff, ratio_A=ratio_A, ratio_B=ratio_B,
                offsets=offsets)


def lead2():
    print("[3] Lead 2 (secondary): Arif et al. Poultry Science 2022 (PMC8851265) vs SJBS 2022 (PMC8913552)")
    C = load("PMC8851265")
    D = load("PMC8913552")
    mC, mD = meta(C), meta(D)
    check(mC["doi"] == "10.1016/j.psj.2022.101702" and mC["pmcid"] == "PMC8851265", "Aloe/clove paper DOI and PMCID")
    check(mD["doi"] == "10.1016/j.sjbs.2021.11.002" and mD["pmcid"] == "PMC8913552", "Betaine paper DOI and PMCID")
    check(mC["authors"][0][0] == "Arif" and mD["authors"][0][0] == "Arif", "both first-authored by Arif")
    tC, tD = tables(C), tables(D)
    c2, c4 = tC["Table 2"], tC["Table 4"]
    d2, d4 = tD["Table 2"], tD["Table 4"]
    c_wg = [num(x) for x in row_by_label(c2, "Weight gain")[1:5]]
    c_fi = [num(x) for x in row_by_label(c2, "Feed intake")[1:5]]
    c_ly = [num(x) for x in row_by_label(c4, "Lymphocyte")[1:5]]
    d_fi = [num(x) for x in row_by_label(d2, "Feed intake")[1:5]]
    d_wg = [num(x) for x in row_by_label(d2, "Body weight gain")[1:5]]
    d_br = [num(x) for x in row_by_label(d4, "Breast yield")[1:5]]
    check(c_wg == [181.17, 189.80, 188.41, 193.53], f"Aloe/clove weight gain T1-T4: {c_wg}")
    check(c_fi == [505.41, 487.35, 484.46, 481.94], f"Aloe/clove feed intake T1-T4: {c_fi}")
    check(d_wg == [182.16, 184.85, 188.41, 193.53], f"Betaine body weight gain BS1-BS4: {d_wg}")
    check(d_fi == [506.40, 487.35, 485.06, 484.46], f"Betaine feed intake BS1-BS4: {d_fi}")
    shared = sorted(set(c_wg + c_fi) & set(d_wg + d_fi))
    check(shared == [188.41, 193.53, 484.46, 487.35], f"shared two-decimal growth means: {shared}")
    check(c_wg[2] == d_wg[2] and c_wg[3] == d_wg[3], "Aloe T3/T4 weight gain = betaine BS3/BS4 weight gain")
    check(c_fi[1] == d_fi[1], "feed intake 487.35 in Aloe T2 and betaine BS2")
    check(c_fi[2] == d_fi[3], "feed intake 484.46 in Aloe T3 and betaine BS4")
    check(c_ly[2] == 91.40 and d_br[0] == 91.40, "91.40 = Aloe T3 lymphocyte % and betaine BS1 breast yield (g)")
    bC, bD = body_text(C), body_text(D)
    check("400 seven-d old" in bC and "aloe vera" in bC.lower(), "Aloe/clove trial: 400 seven-day-old quail, Aloe vera/clove")
    check("betaine" in bD.lower() and "400" in bD, "Betaine trial: 400 quail, betaine")
    check("psj.2022.101702" not in ref_text(D), "betaine paper does not cite the Aloe/clove paper by DOI")


def figures(L):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    os.makedirs(FIGS, exist_ok=True)
    groups = [f"T{i}" for i in range(1, 11)]
    x = np.arange(10)

    # Figure 1: four day-42 series
    fig, ax = plt.subplots(figsize=(13, 7.2), dpi=160)
    w = 0.2
    series = [
        (L["A_d42"], "Paper A (Poult Sci 2020) Table 2: day-42 BW", "#1f4e79"),
        (L["B_d42"], "Paper B (SJBS 2021) Table 2: day-42 BW as printed", "#c0392b"),
        (L["fwd"], "Paper B Table 3: day 1 + 7 x sum of weekly daily gains", "#e6a817"),
        (L["B_ps"], "Paper B Table 6: pre-slaughter weight (= Paper A Table 4)", "#2e8b57"),
    ]
    for j, (vals, lab, col) in enumerate(series):
        bars = ax.bar(x + (j - 1.5) * w, vals, w, label=lab, color=col, edgecolor="black", linewidth=0.4)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 1.5, f"{v:.2f}", ha="center", va="bottom",
                    fontsize=6.2, rotation=90)
    ax.set_xticks(x)
    ax.set_xticklabels(groups, fontsize=11)
    ax.set_xlabel("Treatment group (same 10 probiotic treatments in both papers)", fontsize=11)
    ax.set_ylabel("Body weight (g)", fontsize=11)
    ax.set_ylim(0, 300)
    ax.set_title("Day-42 body weight: Paper B's printed day-42 column stands apart from\n"
                 "Paper A, from Paper B's own weekly gain table, and from Paper B's pre-slaughter weights",
                 fontsize=12.5)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.11), fontsize=9.5, framealpha=0.95, ncol=2)
    ax.grid(axis="y", alpha=0.3)
    note = ("Paper B day-42 BW is +" + f"{min(L['diff']):.2f}" + " to +" + f"{max(L['diff']):.2f}"
            + " g above Paper A in every group.  Paper B's gain-integrated day-42 value lies within 2 g of\n"
            "Paper A's day-42 BW in 9/10 groups (T10: +7.78 g).  Pre-slaughter weights are identical in both papers.")
    fig.text(0.5, 0.012, note, ha="center", va="bottom", fontsize=9)
    fig.tight_layout(rect=(0, 0.13, 1, 1))
    p1 = os.path.join(FIGS, "fig1_day42_comparison.png")
    fig.savefig(p1)
    plt.close(fig)

    # Figure 2: weekly trajectory, Paper B printed BW vs cumulative gains
    fig, axes = plt.subplots(2, 5, figsize=(16, 7.2), dpi=160, sharex=True, sharey=True)
    ages = [1, 7, 14, 21, 28, 35, 42]
    for i, ax in enumerate(axes.flat):
        bw = L["B_bw"][i]
        cum = [bw[0]]
        for k in range(6):
            cum.append(cum[-1] + 7 * L["B_g"][i][k])
        ax.plot(ages, bw, "o-", color="#c0392b", label="Paper B Table 2 BW (printed)", ms=4.5)
        ax.plot(ages, cum, "s--", color="#e6a817", label="Paper B Table 3 cumulative gains", ms=4.5)
        ax.plot([1, 21], [L["A_d1"][i], L["A_d21"][i]], "^", color="#1f4e79", ms=7,
                label="Paper A BW, day 1 and day 21")
        ax.plot([42], [L["A_d42"][i]], "D", color="#1f4e79", ms=7, label="Paper A BW, day 42")
        ax.plot([42], [L["B_ps"][i]], "x", color="#2e8b57", ms=9, mew=2.2, label="Paper B pre-slaughter weight")
        ax.axvspan(14, 21, color="grey", alpha=0.12)
        ax.set_title(groups[i], fontsize=11)
        ax.grid(alpha=0.3)
        ax.set_xticks(ages)
    for ax in axes[1]:
        ax.set_xlabel("Age (days)")
    for ax in axes[:, 0]:
        ax.set_ylabel("Body weight (g)")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=5, fontsize=10, frameon=False,
               bbox_to_anchor=(0.5, 0.0))
    fig.suptitle("Paper B (SJBS 2021): printed body weights vs body weights rebuilt from its own weekly gain table\n"
                 "The two part company in the shaded 15-21 d interval; the printed day-42 weights sit ~22-27 g above the gain-based trajectory",
                 fontsize=12.5)
    fig.tight_layout(rect=(0, 0.05, 1, 0.93))
    p2 = os.path.join(FIGS, "fig2_weekly_trajectory.png")
    fig.savefig(p2)
    plt.close(fig)
    print(f"  wrote {os.path.relpath(p1, ROOT)}")
    print(f"  wrote {os.path.relpath(p2, ROOT)}")
    return [p1, p2]


def main():
    verify_checksums()
    L = lead1()
    lead2()
    if "--figures" in sys.argv:
        print("[4] Figures")
        figures(L)
    print(f"\nResult: {PASS} passed, {FAIL} failed")
    sys.exit(0 if FAIL == 0 else 1)


if __name__ == "__main__":
    main()
