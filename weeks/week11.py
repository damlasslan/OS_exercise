"""Week 11 — Storage Structures & I/O Systems.

Bilingual (TR + EN) module for the OS Exercise Lab. Rendered from a single
top-level tab; nothing in app.py's Week 6 flow is touched.

Numbers are identical to the six Week 11 video clips:
  7 200 RPM -> 8.33 ms/rev, 4.17 ms average rotation, 9 ms seek
  4 KB random read 13.24 ms | queue 98,183,37,122,14,124 @ 53
  FCFS 579 / SSTF 208 / SCAN 331 / LOOK 299 / C-SCAN 382 / C-LOOK 322
  XOR 1011 ^ 0110 ^ 1001 = 0100
  8 x 50 us transfer: polling 0 %, interrupts 89 %, DMA 96 %
"""
from __future__ import annotations

from pathlib import Path

import streamlit as st

BASE = Path(__file__).resolve().parent.parent
VIDEO_DIR = BASE / "assets" / "video" / "week11"

ACCENT = "#1F6FEB"
AMBER = "#B45309"
GREEN = "#047857"
RED = "#B91C1C"
PURPLE = "#6D28D9"
MUTED = "#64748B"
GRID = "#CBD5E1"

VIDEO_FILES = {
    "v1": ("v1_hdd_access_time", "HDD access time", "04:01",
           "seek + rotation + transfer / erişim süresi"),
    "v2": ("v2_disk_scheduling", "Disk scheduling", "03:46",
           "six policies, one queue / altı politika, tek kuyruk"),
    "v3": ("v3_ssd_flash", "Flash & SSD", "03:22",
           "pages, blocks, GC / sayfa, blok, çöp toplama"),
    "v4": ("v4_raid", "RAID", "02:38",
           "striping, parity, rebuild / şeritleme, parite, kurtarma"),
    "v5": ("v5_io_mechanisms", "I/O mechanisms", "02:56",
           "polling vs interrupts vs DMA"),
    "v6": ("v6_write_path", "The write() path", "03:14",
           "VFS → ext4 → cache → driver"),
}

YT = {
    "dextutor": ("https://www.youtube.com/watch?v=oRgX6ixIipU",
                 "DexTutor · Disk Scheduling Algorithms (FCFS, SSTF, LOOK, SCAN)",
                 "10 dk · İngilizce animasyon · slayt 19–21"),
    "vrushali": ("https://www.youtube.com/watch?v=sgO6fUKplEw",
                 "CS & IT Tutorials by Vrushali · FCFS to C-LOOK, one shot",
                 "23 dk · çözümlü örnekler · slayt 19–21"),
}


# ------------------------------------------------------------------ bilingual
def en_only():
    return st.session_state.get("notes_lang", "Türkçe + EN") == "English"


def L(tr: str, en: str) -> str:
    """Widget label: both languages at once, unless the site is in English mode."""
    return en if en_only() else f"{tr} / {en}"


def body(tr_html: str, en_html: str) -> str:
    if en_only():
        return en_html
    return (tr_html +
            f"<div style='color:#64748B;font-size:.94em;margin-top:-.4rem'>{en_html}</div>")


def note(tr: str, en: str) -> str:
    if en_only():
        return en
    return f"{tr}<br><span style='color:#64748B;font-style:italic'>EN: {en}</span>"


def param_table(rows):
    """rows: (label_tr, label_en, value_tr, value_en) — every cell bilingual."""
    out = []
    for ltr, len_, vtr, ven in rows:
        val = vtr
        if not en_only() and ven and ven != vtr:
            val = (f"{vtr}<br><span style='color:#94A3B8;font-style:italic'>{ven}</span>")
        label = f"{ltr} / {len_}" if len_ else ltr
        out.append(
            f"<tr><td style='padding:6px 8px;color:{MUTED};font-size:.86rem;"
            f"vertical-align:top'>{label}</td>"
            f"<td style='padding:6px 8px;font-weight:600;font-size:.9rem'>{val}</td></tr>")
    st.markdown("<table style='width:100%;border-collapse:collapse'>" + "".join(out) +
                "</table>", unsafe_allow_html=True)


def def_card(title_tr, title_en, rows):
    """Definition card: what it is, what the acronym means, why it exists, how it works."""
    head = title_en if en_only() else f"{title_tr} · {title_en}"
    body = []
    for ltr, len_, tr, en in rows:
        text = en if en_only() else (
            f"{tr}<br><span style='color:{MUTED};font-style:italic'>EN: {en}</span>")
        body.append(
            f"<tr><td style='padding:6px 10px;color:{MUTED};font-size:.8rem;"
            f"white-space:nowrap;vertical-align:top'>{ltr} / {len_}</td>"
            f"<td style='padding:6px 10px;font-size:.92rem'>{text}</td></tr>")
    st.markdown(
        f"<div style='border:1px solid #CBD5E1;border-left:4px solid {ACCENT};"
        f"border-radius:12px;padding:10px 12px;background:#F8FAFC;margin:6px 0 10px 0'>"
        f"<div style='font-weight:800;color:#0F172A;margin-bottom:4px'>{head}</div>"
        f"<table style='width:100%;border-collapse:collapse'>{''.join(body)}</table></div>",
        unsafe_allow_html=True)


DEF_HDD = ("Sabit disk", "Hard disk drive", [
    ("Nedir", "What",
     "Veriyi dönen manyetik tabaklara yazan ve mekanik kafalarla okuyan kalıcı depolama birimi.",
     "Persistent storage that writes data magnetically onto spinning platters and reads it "
     "with mechanical heads."),
    ("Kısaltma", "Acronym",
     "HDD = <b>H</b>ard <b>D</b>isk <b>D</b>rive (sabit disk sürücüsü).",
     "HDD = <b>H</b>ard <b>D</b>isk <b>D</b>rive."),
    ("Neden var", "Why",
     "TB başına en düşük maliyet: büyük arşivler, yedekler ve ardışık akış (video, log) için "
     "hâlâ tercih edilir.",
     "Lowest cost per TB: still the choice for archives, backups and sequential streaming "
     "(video, logs)."),
    ("Nasıl çalışır", "How",
     "Tabak döner (7 200 RPM) → kol kafayı track'e taşır (<b>seek</b>) → doğru sektör altından "
     "geçer (<b>rotation</b>) → bitler okunur (<b>transfer</b>). Üç maliyetin toplamı erişim süresidir.",
     "Platter spins → the arm moves the head to a track (<b>seek</b>) → the sector passes "
     "underneath (<b>rotation</b>) → bits stream (<b>transfer</b>). The three add up to access time."),
])

DEF_SSD = ("Katı hâl sürücüsü", "Solid-state drive", [
    ("Nedir", "What",
     "Hareketli parçası olmayan, veriyi NAND flash yongalarında tutan depolama birimi.",
     "Storage with no moving parts that keeps data in NAND flash chips."),
    ("Kısaltma", "Acronym",
     "SSD = <b>S</b>olid-<b>S</b>tate <b>D</b>rive; 'solid state' yarı iletken demektir, "
     "hareket eden parça yok.",
     "SSD = <b>S</b>olid-<b>S</b>tate <b>D</b>rive; 'solid state' means semiconductor, not mechanics."),
    ("Neden var", "Why",
     "Mekanik gecikme yok: rastgele okuma ~50 µs, yüz binlerce IOPS; darbeye dayanıklı, sessiz, "
     "az güç. Dezavantajı GB başına maliyet ve sınırlı silme ömrü.",
     "No mechanical delay: ~50 µs random reads, hundreds of thousands of IOPS; shock resistant, "
     "silent, low power. The costs are price per GB and limited erase endurance."),
    ("Nasıl çalışır", "How",
     "Sayfa (4 KB) okunur/yazılır, blok (256 KB) silinir. Kontrolcü FTL ile mantıksal bloğu "
     "fiziksel sayfaya eşler; GC ve TRIM bu eşlemeyi yönetir.",
     "Pages (4 KB) are read/written, blocks (256 KB) erased. The controller's FTL maps logical "
     "blocks to physical pages; GC and TRIM manage that mapping."),
])

DEF_RAID = ("RAID", "Redundant Array of Independent Disks", [
    ("Nedir", "What",
     "Birden çok diski tek bir mantıksal birim gibi kullanma yöntemi.",
     "A way to use several disks as one logical unit."),
    ("Kısaltma", "Acronym",
     "RAID = <b>R</b>edundant <b>A</b>rray of <b>I</b>ndependent <b>D</b>isks. İlk açılımı "
     "'Inexpensive' (ucuz) idi; zamanla 'Independent' oldu.",
     "RAID = <b>R</b>edundant <b>A</b>rray of <b>I</b>ndependent <b>D</b>isks. It originally "
     "stood for 'Inexpensive'; 'Independent' is the modern reading."),
    ("Neden var", "Why",
     "Tek disk yavaş, küçük ve ölümlüdür. RAID kapasite, hız ve güvenlikten ikisini birden verir; "
     "ama yedek değildir.",
     "One disk is slow, small and mortal. RAID gives you two of capacity, speed and safety — "
     "but it is not a backup."),
    ("Nasıl çalışır", "How",
     "Şeritleme (RAID 0) hız, aynalama (RAID 1) güvenlik, parite (RAID 5/6) daha az kapasite "
     "kaybıyla güvenlik verir. Parite XOR'dur; kayıp blok kalanlardan yeniden kurulur.",
     "Striping (RAID 0) buys speed, mirroring (RAID 1) buys safety, parity (RAID 5/6) buys "
     "safety for less capacity. Parity is XOR, so a lost block is rebuilt from the rest."),
])

DEF_USB = ("USB", "Universal Serial Bus", [
    ("Nedir", "What",
     "Cihazları bilgisayara bağlayan seri veri yolu standardı.",
     "A standard serial bus that connects devices to a computer."),
    ("Kısaltma", "Acronym",
     "USB = <b>U</b>niversal <b>S</b>erial <b>B</b>us (evrensel seri yol).",
     "USB = <b>U</b>niversal <b>S</b>erial <b>B</b>us."),
    ("Neden var", "Why",
     "Tak-çalıştır, tek tip konektör, güç ve veri aynı kabloda. Klavye, disk ve kamera aynı "
     "arayüzü paylaşır.",
     "Hot-plug, one connector shape, power and data on the same cable. Keyboards, disks and "
     "cameras share one interface."),
    ("Nasıl çalışır", "How",
     "Host kontrolcü cihazları <b>polling</b> ile yoklar (USB 1/2), her cihazın adreslenebilir "
     "endpoint'leri vardır; aktarımlar interrupt, bulk veya isochronous olarak sınıflanır.",
     "The host controller <b>polls</b> devices (USB 1/2); each device exposes addressable "
     "endpoints, and transfers are interrupt, bulk or isochronous."),
])

# ------------------------------------------------------------------ components
def _svg_schedule(path, deltas, jumps, q, head):
    w, h = 700, 360
    pad_l, pad_r, pad_t, pad_b = 46, 54, 18, 30
    n = len(path)

    def X(i):
        return pad_l + (w - pad_l - pad_r) * (i / max(1, n - 1))

    def Y(v):
        return h - pad_b - (h - pad_t - pad_b) * (v / 199.0)

    out = [f"<svg viewBox='0 0 {w} {h}' width='100%' style='max-width:{w}px'>"]
    for tv in (0, 50, 100, 150, 199):
        y = Y(tv)
        out.append(f"<line x1='{pad_l}' y1='{y:.1f}' x2='{w - pad_r}' y2='{y:.1f}' "
                   f"stroke='#E2E8F0' stroke-width='1'/>")
        out.append(f"<text x='{pad_l - 8}' y='{y + 4:.1f}' font-size='11' fill='{MUTED}' "
                   f"text-anchor='end'>{tv}</text>")
    for r in sorted(set(q)):
        y = Y(r)
        out.append(f"<line x1='{pad_l}' y1='{y:.1f}' x2='{w - pad_r}' y2='{y:.1f}' "
                   f"stroke='#CBD5E1' stroke-width='1' stroke-dasharray='4 4'/>")
        out.append(f"<text x='{w - pad_r + 6}' y='{y + 4:.1f}' font-size='11' "
                   f"fill='{MUTED}'>{r}</text>")

    pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(path))
    out.append(f"<polyline points='{pts}' fill='none' stroke='{ACCENT}' stroke-width='2.4' "
               f"stroke-linejoin='round'/>")
    for j in jumps:
        x = X(j + 0.5)
        out.append(f"<line x1='{x:.1f}' y1='{Y(path[j]):.1f}' x2='{x:.1f}' "
                   f"y2='{Y(path[j + 1]):.1f}' stroke='{RED}' stroke-width='1.6' "
                   f"stroke-dasharray='3 3'/>")
        out.append(f"<text x='{x + 4:.1f}' y='{(Y(path[j]) + Y(path[j + 1])) / 2:.1f}' "
                   f"font-size='10' fill='{RED}'>jump {deltas[j]}</text>")
    for i, v in enumerate(path):
        fill = AMBER if i == 0 else "white"
        out.append(f"<circle cx='{X(i):.1f}' cy='{Y(v):.1f}' r='4.5' fill='{fill}' "
                   f"stroke='{AMBER if i == 0 else ACCENT}' stroke-width='2'/>")
    out.append(f"<text x='{pad_l}' y='{h - 8}' font-size='11' fill='{MUTED}'>"
               f"service order / servis sırası</text>")
    out.append(f"<text x='{X(0):.1f}' y='{Y(head) - 10:.1f}' font-size='11' fill='{AMBER}' "
               f"text-anchor='middle'>{head}</text>")
    out.append("</svg>")
    return "".join(out)


def _bar(label_tr, label_en, value_text, frac, color):
    pct = max(0.6, min(100.0, frac * 100))
    lab = label_tr if (not label_en or label_en == label_tr) else f"{label_tr} · {label_en}"
    return (f"<div style='margin:6px 0'><div style='font-size:.85rem;color:#334155;"
            f"margin-bottom:2px'>{lab}</div>"
            f"<div style='display:flex;align-items:center;gap:10px'>"
            f"<div style='flex:1;background:#EEF2F7;border-radius:8px;height:26px'>"
            f"<div style='width:{pct:.1f}%;background:{color};height:26px;border-radius:8px'>"
            f"</div></div><div style='min-width:110px;font-weight:700;color:{color};"
            f"font-size:.95rem'>{value_text}</div></div></div>")


def _timeline(rows, total):
    """rows = [(label, [(start, end, kind)])]; kind -> colour."""
    col = {"useful": ACCENT, "over": RED, "wait": "#D97706", "dev": GREEN, "dma": PURPLE}
    h = 34
    out = [f"<div style='position:relative;width:100%;height:{len(rows) * (h + 26)}px'>"]
    for i, (label, segs) in enumerate(rows):
        top = i * (h + 26)
        out.append(f"<div style='position:absolute;top:{top + 4}px;left:0;width:96px;"
                   f"font-size:.8rem;color:{MUTED};line-height:{h}px'>{label}</div>")
        out.append(f"<div style='position:absolute;top:{top + 4}px;left:100px;right:0;"
                   f"height:{h}px;background:#EEF2F7;border-radius:4px'>")
        for a, b, kind in segs:
            left = a / total * 100
            width = max(0.4, (b - a) / total * 100)
            out.append(f"<div title='{kind}' style='position:absolute;left:{left:.2f}%;"
                       f"width:{width:.2f}%;height:{h}px;background:{col[kind]};"
                       f"border-radius:3px'></div>")
        out.append("</div>")
    out.append("</div>")
    return "".join(out)


# ------------------------------------------------------------------ 1 access time
def demo_access(key="w11_access"):
    c1, c2, c3, c4 = st.columns(4)
    rpm = c1.selectbox(L("Devir", "Spindle speed"), [5400, 7200, 10000, 15000], index=1,
                       format_func=lambda v: f"{v:,} RPM", key=f"{key}_rpm")
    seek = c2.slider(L("Ortalama seek (ms)", "Average seek (ms)"), 0.0, 15.0, 9.0, 0.5,
                     key=f"{key}_seek")
    spt = c3.slider(L("Track başına sector", "Sectors per track"), 200, 4000, 1000, 100,
                    key=f"{key}_spt")
    blk = c4.selectbox(L("Blok", "Block size"), [4, 8, 16], index=0,
                       format_func=lambda v: f"{v} KB", key=f"{key}_blk")
    n = st.slider(L("İş yükündeki blok sayısı", "Blocks in the workload"), 1, 64, 16,
                  key=f"{key}_n")

    rev = 60_000.0 / rpm                    # 60 000 ms per minute ÷ RPM
    rot = rev / 2.0                         # average: half a revolution
    sector_us = rev * 1000.0 / spt          # one revolution in µs ÷ sectors per track
    sectors = blk * 1024 / 512
    transfer = sectors * sector_us / 1000.0
    total = round(seek, 2) + round(rot, 2) + round(transfer, 2)
    seq = total + (n - 1) * transfer
    rnd = n * total

    m = st.columns(4)
    m[0].metric(L("Seek", "Seek"), f"{seek:.2f} ms")
    m[1].metric(L("Rotasyon", "Rotation"), f"{rot:.2f} ms")
    m[2].metric(L("Transfer", "Transfer"), f"{transfer * 1000:.1f} µs")
    m[3].metric(L("Tek okuma", "One read"), f"{total:.2f} ms")

    # stacked bar; a label is only drawn inside a segment wide enough to hold it
    segs = [("seek", seek, AMBER, "seek"), ("rotation", rot, ACCENT, "rotation"),
            ("transfer", transfer, GREEN, "transfer")]
    bar = []
    for _, v, c, _name in segs:
        width = v / total * 100
        if width >= 9:
            bar.append(f"<div style='width:{width:.2f}%;background:{c};height:38px;"
                       f"display:flex;align-items:center;justify-content:center;"
                       f"color:white;font-size:.8rem;font-weight:700'>{v:.2f}</div>")
        else:
            bar.append(f"<div title='{v:.3f} ms' style='width:{max(width, 0.9):.2f}%;"
                       f"background:{c};height:38px'></div>")
    legend = (" · ".join(f"<span style='color:{c};font-weight:700'>{v:.2f}</span> ms {name}"
                         for name, v, c, _ in segs))
    st.markdown(f"<div style='display:flex;border-radius:8px;overflow:hidden;margin:6px 0'>"
                f"{''.join(bar)}</div>"
                f"<div style='font-size:.82rem;color:{MUTED}'>{legend} — "
                f"{L('bir 4 KB blok', 'one 4 KB block')}</div>", unsafe_allow_html=True)

    a, b = st.columns(2)
    a.metric(L(f"Sıralı · {n} blok", f"Sequential · {n} blocks"), f"{seq:.1f} ms",
             L("tek seek", "one seek"))
    b.metric(L(f"Rastgele · {n} blok", f"Random · {n} blocks"), f"{rnd:.1f} ms",
             L(f"{rnd / seq:.1f}× yavaş", f"{rnd / seq:.1f}× slower"), delta_color="inverse")

    with st.expander("🧮 " + L("Sayılar nereden geliyor? Adım adım", "Where do the numbers come from?"),
                     expanded=True):
        st.markdown(
            f"<div style='background:#EEF3FF;border:1px solid #C9D8FF;border-radius:10px;"
            f"padding:6px 10px;font-size:.88rem;color:#1E3A8A;margin-bottom:6px'>"
            f"{L('Bu tablo şu ayarlarla hesaplandı', 'This table was computed with')}: "
            f"<b>{rpm:,} RPM · {seek:.1f} ms seek · {spt:,} sector/track · {blk} KB · {n} blok</b>"
            f"</div>".replace(",", " "), unsafe_allow_html=True)
        st.markdown(L(
            "**60 000 nereden geliyor?** Bir dakika 60 saniyedir; milisaniye cinsinden "
            "60 × 1 000 = **60 000 ms**. Disk dakikada `RPM` tur attığı için bir turun süresi "
            "`60 000 ÷ RPM` milisaniyedir.",
            "**Where does 60 000 come from?** One minute is 60 seconds, so in milliseconds "
            "60 × 1 000 = **60 000 ms**. The disk makes `RPM` turns per minute, so one turn "
            "takes `60 000 ÷ RPM` milliseconds."))
        rows = [
            (L("1 dakika", "One minute"), "60 s × 1 000",
             "60 000 ms", "60 s × 1 000 = 60 000 ms"),
            (L("Bir tur", "One revolution"), f"60 000 ÷ {rpm:,}".replace(",", " "),
             f"{rev:.2f} ms", f"60 000 ÷ {rpm:,} = {rev:.2f} ms".replace(",", " ")),
            (L("Ortalama rotasyon", "Average rotation"), f"{rev:.2f} ÷ 2",
             f"{rot:.2f} ms", L("sektör rastgele geldiği için ortalama yarım tur",
                                "a random sector arrives after half a turn on average")),
            (L("Bir sektör", "One sector"),
             f"{rev * 1000:.0f} µs ÷ {spt:,}".replace(",", " "),
             f"{sector_us:.2f} µs",
             f"{rev * 1000:.0f} ÷ {spt:,} = {sector_us:.2f} µs".replace(",", " ")),
            (L(f"Transfer ({blk} KB)", f"Transfer ({blk} KB)"),
             f"{int(sectors)} × {sector_us:.2f} µs",
             f"{transfer * 1000:.1f} µs", f"{int(sectors)} × {sector_us:.2f} = {transfer * 1000:.1f} µs"),
            (L("Toplam", "Total"), f"{seek:.2f} + {rot:.2f} + {transfer:.2f}",
             f"{total:.2f} ms", L("üç maliyetin toplamı",
                                  "sum of the three costs")),
            (L(f"Sıralı {n} blok", f"Sequential {n} blocks"),
             f"{total:.2f} + ({n}−1) × {transfer:.3f}",
             f"{seq:.1f} ms", L("ilk blokta seek+rotasyon, sonra sadece transfer",
                                "one seek+rotation, then transfers only")),
            (L(f"Rastgele {n} blok", f"Random {n} blocks"),
             f"{n} × {total:.2f}", f"{rnd:.1f} ms",
             L("her blok kendi seek ve rotasyonunu öder",
               "every block pays its own seek and rotation")),
        ]
        html = []
        for (k, formula, val, why) in rows:
            html.append(
                f"<tr><td style='padding:5px 8px;font-size:.86rem;vertical-align:top'>{k}</td>"
                f"<td style='padding:5px 8px;font-family:Consolas,monospace;font-size:.86rem;"
                f"white-space:nowrap'>{formula}</td>"
                f"<td style='padding:5px 8px;font-weight:700;white-space:nowrap'>{val}</td>"
                f"<td style='padding:5px 8px;color:{MUTED};font-size:.82rem'>{why}</td></tr>")
        st.markdown("<table style='width:100%;border-collapse:collapse'>"
                    "<tr><th style='text-align:left;padding:4px 8px;font-size:.78rem;color:#64748B'>"
                    + L("adım", "step") +
                    "</th><th style='text-align:left;padding:4px 8px;font-size:.78rem;color:#64748B'>"
                    + L("formül", "formula") +
                    "</th><th style='text-align:left;padding:4px 8px;font-size:.78rem;color:#64748B'>"
                    + L("sonuç", "result") +
                    "</th><th style='text-align:left;padding:4px 8px;font-size:.78rem;color:#64748B'>"
                    + L("neden", "why") + "</th></tr>" + "".join(html) + "</table>",
                    unsafe_allow_html=True)
        raw = seek + rot + transfer
        st.caption(L(
            f"Not: toplam, gösterilen (2 ondalığa yuvarlanmış) bileşenlerin toplamıdır: "
            f"{seek:.2f} + {rot:.2f} + {transfer:.2f} = {total:.2f} ms. "
            f"Ham değerlerle {raw:.3f} ms çıkar.",
            f"Note: the total is the sum of the displayed (2-decimal) components: "
            f"{seek:.2f} + {rot:.2f} + {transfer:.2f} = {total:.2f} ms. "
            f"Raw values give {raw:.3f} ms."))
        if (rpm, round(seek, 1), spt) == (7200, 9.0, 1000):
            st.caption(L("Video 1 ile aynı referans disk: 7 200 RPM, 9 ms seek, 1 000 sector/track.",
                         "Same reference drive as video 1: 7 200 RPM, 9 ms seek, 1 000 sectors/track."))
        else:
            st.caption(L(
                f"Video 1'den farklı ayarlar: {rpm:,} RPM · {seek:.1f} ms seek · {spt:,} sector/track — "
                f"bu yüzden sayılar video ile aynı değil.",
                f"Different from video 1: {rpm:,} RPM · {seek:.1f} ms seek · {spt:,} sectors/track — "
                f"so the numbers differ from the clip.").replace(",", " "))


# ------------------------------------------------------------------ 2 scheduling
def parse_queue(text):
    out = []
    for tok in text.replace(";", ",").split(","):
        tok = tok.strip()
        if tok.isdigit() and 0 <= int(tok) <= 199:
            out.append(int(tok))
    return out


def order_policy(head, q, policy):
    q = list(q)
    up = sorted([r for r in q if r >= head])
    down = sorted([r for r in q if r < head], reverse=True)
    if policy == "FCFS":
        return [head] + q, set()
    if policy == "SSTF":
        cur, rem, path = head, list(q), [head]
        while rem:
            nxt = min(rem, key=lambda r: (abs(r - cur), r))
            rem.remove(nxt)
            path.append(nxt)
            cur = nxt
        return path, set()
    if policy in ("SCAN", "LOOK"):
        path = [head] + up + ([199] if policy == "SCAN" else []) + down
        return path, set()
    if policy == "C-SCAN":
        return [head] + up + [199, 0] + sorted([r for r in q if r < head]), {len(up)}
    if policy == "C-LOOK":
        rest = sorted([r for r in q if r < head])
        if not rest:
            return [head] + up, set()
        return [head] + up + [rest[0]] + rest[1:], {len(up)}
    return [head] + q, set()


def policy_moves(head, q, policy):
    path, jumps = order_policy(head, q, policy)
    deltas = [abs(b - a) for a, b in zip(path[:-1], path[1:])]
    return path, deltas, sum(deltas), jumps


def demo_scheduling(key="w11_sched"):
    c1, c2 = st.columns([3, 1])
    text = c1.text_input(L("İstek kuyruğu (0–199, virgülle)", "Request queue (0–199, comma)"),
                         "98, 183, 37, 122, 14, 124", key=f"{key}_q")
    head = c2.slider(L("Kafa", "Head"), 0, 199, 53, key=f"{key}_h")
    q = parse_queue(text)
    if not q:
        st.info(L("En az bir istek girin.", "Enter at least one request."))
        return

    names = ["FCFS", "SSTF", "SCAN", "LOOK", "C-SCAN", "C-LOOK"]
    chosen = st.radio(L("Politika", "Policy"), names, horizontal=True, key=f"{key}_p")
    path, deltas, total, jumps = policy_moves(head, q, chosen)

    left, right = st.columns([3, 2])
    with left:
        st.markdown(_svg_schedule(path, deltas, jumps, q, head), unsafe_allow_html=True)
    with right:
        st.metric(L("Toplam kafa hareketi", "Total head movement"), f"{total} track")
        rows, cum = [], 0
        for i, ((a, b), d) in enumerate(zip(zip(path[:-1], path[1:]), deltas)):
            cum += d
            rows.append({"#": i + 1, "from → to": f"{a} → {b}",
                         "move": ("jump " if i in jumps else "") + f"+{d}",
                         "total": cum})
        st.dataframe(rows, hide_index=True, height=280, width="stretch")

    totals = {p: policy_moves(head, q, p)[2] for p in names}
    best = min(totals.values())
    st.markdown("**" + L("Aynı kuyruk, altı politika", "Same queue, six policies") + "**")
    st.markdown("".join(
        _bar(p, "", f"{v} track", v / max(totals.values()), GREEN if v == best else ACCENT)
        for p, v in totals.items()), unsafe_allow_html=True)
    st.caption(L("Slayt 61 ile aynı kuyruk: FCFS 579 · SSTF 208 · SCAN 331 · LOOK 299 · "
                 "C-SCAN 382 · C-LOOK 322.",
                 "Same queue as slide 61: FCFS 579 · SSTF 208 · SCAN 331 · LOOK 299 · "
                 "C-SCAN 382 · C-LOOK 322."))


# ------------------------------------------------------------------ 3 flash
def _grid(states, cols=8):
    color = {"valid": "#2563EB", "invalid": "#E8A0AC", "free": "#FFFFFF",
             "erased": "#DFE7F2"}
    border = {"valid": "#2563EB", "invalid": "#C9737F", "free": "#C9D3E3",
              "erased": "#B9C5D8"}
    cells = "".join(
        f"<div title='page {i}: {s}' style='height:34px;border-radius:5px;"
        f"background:{color[s]};border:1px solid {border[s]}'></div>"
        for i, s in enumerate(states))
    return (f"<div style='display:grid;grid-template-columns:repeat({cols},1fr);gap:6px;"
            f"max-width:560px'>{cells}</div>")


def demo_flash(key="w11_flash"):
    if "w11_flash" not in st.session_state:
        st.session_state.w11_flash = dict(pages=["free"] * 64, writes=0, host=0,
                                          erases=0, map={7: 0, 8: 1, 9: 2, 10: 3})
    f = st.session_state.w11_flash

    def next_free():
        return next((i for i, s in enumerate(f["pages"]) if s == "free"), None)

    c1, c2, c3 = st.columns([1, 1, 1.4])
    lba = c1.selectbox(L("Mantıksal blok", "Logical block"), [7, 8, 9, 10], key=f"{key}_lba")
    if c2.button(L("4 KB yaz", "Write 4 KB"), width="stretch", key=f"{key}_w"):
        old = f["map"].get(lba)
        if old is not None:
            f["pages"][old] = "invalid"
        i = next_free()
        if i is None:
            st.warning(L("Blok dolu — önce çöp toplama çalıştırın.",
                         "Block full — run garbage collection first."))
        else:
            f["pages"][i] = "valid"
            f["map"][lba] = i
            f["writes"] += 1
            f["host"] += 1
    if c3.button(L("Çöp toplama (GC)", "Run garbage collection"), width="stretch",
                 key=f"{key}_gc"):
        valid = [i for i, s in enumerate(f["pages"]) if s == "valid"]
        f["copies"] = f.get("copies", 0) + len(valid)
        f["writes"] += len(valid)
        f["erases"] += 1
        f["pages"] = ["valid"] * len(valid) + ["free"] * (64 - len(valid))
        f["map"] = {k: n for n, k in enumerate(f["map"].keys())}

    st.markdown(_grid(f["pages"]), unsafe_allow_html=True)
    st.caption(L("mavi = geçerli · kırmızı = ölü (invalid) · beyaz = boş",
                 "blue = valid · red = dead (invalid) · white = free"))

    valid = sum(1 for s in f["pages"] if s == "valid")
    dead = sum(1 for s in f["pages"] if s == "invalid")
    used = 64 - sum(1 for s in f["pages"] if s == "free")
    m = st.columns(5)
    m[0].metric(L("Host yazmaları", "Host writes"), f["host"])
    m[1].metric(L("Flash sayfa yazmaları", "Flash page writes"), f["writes"])
    m[2].metric(L("Geçerli / ölü", "Valid / dead"), f"{valid} / {dead}")
    m[3].metric(L("Doluluk", "Block used"), f"{used}/64")
    m[4].metric(L("Yazma büyütmesi", "Write amplification"),
                f"{f['writes'] / f['host']:.2f}×" if f["host"] else "—")

    st.markdown(L(
        "**Deney:** aynı LBA'ya 8–10 kez yazın, sonra *GC*'ye basın. Host 10 yazma isterken "
        "flash'a kaç sayfa yazıldı? Fark, GC'nin kopyaladığı canlı sayfalardır.",
        "**Try it:** write the same LBA 8–10 times, then press *GC*. How many flash page "
        "writes did the host's 10 writes cost? The difference is the live data GC copied."))
    st.caption(L("Video 3 ile aynı parametreler: 4 KB sayfa, 64 sayfa = 256 KB blok.",
                 "Same parameters as video 3: 4 KB pages, 64 pages = 256 KB block."))


# ------------------------------------------------------------------ 4 RAID
def _bits_html(rows):
    out = []
    for label, bits, col in rows:
        cells = "".join(
            f"<span style='display:inline-flex;width:34px;height:34px;align-items:center;"
            f"justify-content:center;margin-right:5px;border-radius:6px;"
            f"font-family:Consolas,monospace;font-size:14px;"
            f"background:{'#DCE8FF' if b == '1' else '#FFFFFF'};"
            f"border:1px solid {'#9FB9E8' if b == '1' else '#DCE3EE'};"
            f"color:{col if b == '1' else '#94A3B8'}'>{b}</span>"
            for b in bits)
        out.append(f"<div style='margin:4px 0'><span style='display:inline-block;width:190px;"
                   f"color:#64748B;font-weight:600'>{label}</span>{cells}</div>")
    return "".join(out)


def demo_raid(key="w11_raid"):
    st.markdown(L("Dört bitlik bloklar: parite XOR'ın kendisidir.",
                  "Four-bit blocks: parity is just XOR."))
    c1, c2, c3 = st.columns(3)
    a = [ch for ch in c1.text_input(L("A1 (disk 0)", "A1 (disk 0)"), "1011", key=f"{key}_a")
         if ch in "01"]
    b = [ch for ch in c2.text_input(L("A2 (disk 1)", "A2 (disk 1)"), "0110", key=f"{key}_b")
         if ch in "01"]
    cc = [ch for ch in c3.text_input(L("B1 (disk 2)", "B1 (disk 2)"), "1001", key=f"{key}_c")
          if ch in "01"]
    if not (len(a) == len(b) == len(cc)) or not a:
        st.warning(L("Üç blok da aynı uzunlukta 0/1 olmalı.",
                     "All three blocks must be 0/1 of the same length."))
        return

    p = [str((int(x) + int(y) + int(z)) % 2) for x, y, z in zip(a, b, cc)]
    st.markdown(_bits_html([("A1", a, ACCENT), ("A2", b, GREEN),
                            ("B1", cc, PURPLE), ("P1 = A1⊕A2⊕B1", p, AMBER)]),
                unsafe_allow_html=True)
    ok = all(sum(int(ch) for ch in col) % 2 == 0
             for col in ("".join(x) for x in zip(a, b, cc, p)))
    if ok:
        st.success(L("Her sütunda çift sayıda 1 var → parite doğru.",
                     "Every column has an even number of 1s → parity is correct."))
    else:
        st.error(L("Parite hatalı.", "Parity check failed."))

    kill = st.radio(L("Disk arızası", "Disk failure"),
                    [L("Yok", "None"), L("Disk 1 öldü (A2)", "Disk 1 failed (A2)"),
                     L("Disk 0 öldü (A1)", "Disk 0 failed (A1)")],
                    horizontal=True, key=f"{key}_kill")
    if kill.startswith(L("Disk 1", "Disk 1")):
        rec = [str(int(x) ^ int(y) ^ int(z)) for x, y, z in zip(p, a, cc)]
        st.markdown(_bits_html([("P1", p, AMBER), ("A1", a, ACCENT), ("B1", cc, PURPLE),
                                (L("A2 (kurtarıldı)", "A2 (rebuilt)"), rec, GREEN)]),
                    unsafe_allow_html=True)
        st.caption(f"A2 = P1 XOR A1 XOR B1 = **{''.join(rec)}**  "
                   f"({L('orijinal', 'original')}: {''.join(b)})")
    elif kill.startswith(L("Disk 0", "Disk 0")):
        rec = [str(int(x) ^ int(y) ^ int(z)) for x, y, z in zip(p, b, cc)]
        st.markdown(_bits_html([("P1", p, AMBER), ("A2", b, GREEN), ("B1", cc, PURPLE),
                                (L("A1 (kurtarıldı)", "A1 (rebuilt)"), rec, ACCENT)]),
                    unsafe_allow_html=True)
        st.caption(f"A1 = P1 XOR A2 XOR B1 = **{''.join(rec)}**  "
                   f"({L('orijinal', 'original')}: {''.join(a)})")

    st.divider()
    st.markdown(L(
        "| seviye | min disk | kapasite | dayanır | yazma cezası |\n|---|---|---|---|---|\n"
        "| RAID 0 | 2 | %100 | 0 | 1 |\n| RAID 1 | 2 | %50 | 1 | 2 |\n"
        "| RAID 5 | 3 | (n−1)/n | 1 | 4 |\n| RAID 6 | 4 | (n−2)/n | 2 | 6 |\n"
        "| RAID 10 | 4 | %50 | ayna başına 1 | 2 |",
        "| level | min disks | capacity | survives | write penalty |\n|---|---|---|---|---|\n"
        "| RAID 0 | 2 | 100% | 0 | 1 |\n| RAID 1 | 2 | 50% | 1 | 2 |\n"
        "| RAID 5 | 3 | (n−1)/n | 1 | 4 |\n| RAID 6 | 4 | (n−2)/n | 2 | 6 |\n"
        "| RAID 10 | 4 | 50% | 1 per mirror | 2 |"))


# ------------------------------------------------------------------ 5 I/O
def io_segments(mode, sectors, per_sector, isr, setup=5):
    total = sectors * per_sector
    if mode.startswith("Polling"):
        return [(0, total, "wait")], [(0, total, "dev")], 0.0, total
    if mode.startswith("Interrupt"):
        segs, t = [(0, setup, "over")], setup
        for _ in range(sectors):
            segs.append((t, min(t + per_sector - isr, total), "useful"))
            t += per_sector - isr
            segs.append((t, min(t + isr, total), "over"))
            t += isr
        overhead = setup + sectors * isr
        return segs, [(0, total, "dev")], (total - overhead) / total * 100, overhead
    segs = [(0, 10, "over"), (10, total - 5, "useful"), (total - 5, total, "over")]
    dma = [(10, total - 5, "dma")]
    return segs, [(0, total, "dev")] + dma, (total - 15) / total * 100, 15


IO_DEFS = {
    "poll": ("Yoklama", "Polling", [
        ("Nedir", "What",
         "CPU'nun cihazın durum register'ını sürekli okuyup 'hazır mı?' diye sorması.",
         "The CPU keeps reading the device status register, asking 'are you ready?'."),
        ("Neden", "Why",
         "En basit yöntem: ek donanım gerekmez, gecikme öngörülebilirdir. Çok hızlı cihazlarda "
         "mantıklıdır.",
         "The simplest method: no extra hardware, predictable latency. Reasonable for very "
         "fast devices."),
        ("Nasıl", "How",
         "Döngü: durumu oku → hazır değilse tekrar oku → hazırsa veriyi kopyala → tekrar başa dön.",
         "Loop: read status → if not ready, read again → if ready, copy the data → repeat."),
        ("Maliyet", "Cost",
         "Cihaz 400 µs meşgulse CPU 400 µs boyunca yoklama yapar: faydalı iş %0.",
         "If the device is busy for 400 µs the CPU polls for 400 µs: 0 % useful work."),
    ]),
    "intr": ("Kesme", "Interrupt", [
        ("Nedir", "What",
         "Cihazın işi bitince CPU'ya bir sinyal (IRQ) göndermesi; CPU araya girip kısa bir "
         "handler çalıştırır.",
         "The device raises a signal (IRQ) when it is ready; the CPU interrupts itself, runs a "
         "short handler and returns."),
        ("Neden", "Why",
         "CPU beklemez, bu sırada başka iş yapar. Yavaş ve seyrek olaylar için doğru seçimdir.",
         "The CPU does not wait; it does other work meanwhile. The right choice for slow or "
         "occasional events."),
        ("Nasıl", "How",
         "CPU komutu verir → işine döner → cihaz IRQ üretir → bağlam kaydedilir → ISR çalışır "
         "(~5 µs) → bağlam geri yüklenir.",
         "CPU issues the command → returns to work → device raises IRQ → context saved → ISR "
         "runs (~5 µs) → context restored."),
        ("Maliyet", "Cost",
         "8 sektör × 5 µs + 5 µs komut = 45 µs; faydalı iş %89.",
         "8 sectors × 5 µs + 5 µs to issue = 45 µs; 89 % useful work."),
    ]),
    "dma": ("DMA", "Direct Memory Access", [
        ("Nedir", "What",
         "Cihaz ile bellek arasında veriyi CPU'ya kopyalatmadan taşıyan ayrı bir denetleyici.",
         "A separate controller that moves data between device and memory without the CPU "
         "copying it."),
        ("Neden", "Why",
         "Blok aktarımında CPU'yu serbest bırakır; tek tek sektör yerine tek kesme ile bitirir.",
         "It frees the CPU for bulk transfers and finishes with a single interrupt instead of "
         "one per sector."),
        ("Nasıl", "How",
         "CPU adres + uzunluk + yön yazar → DMA taşır → bitince tek IRQ. CPU veriye hiç dokunmaz.",
         "CPU writes address + length + direction → DMA moves the data → one IRQ at the end. "
         "The CPU never touches the bytes."),
        ("Maliyet", "Cost",
         "10 µs kurulum + 5 µs ISR = 15 µs; faydalı iş %96.",
         "10 µs setup + 5 µs ISR = 15 µs; 96 % useful work."),
    ]),
}


def demo_io(key="w11_io"):
    c1, c2, c3, c4 = st.columns(4)
    mode = c1.selectbox(L("Mekanizma", "Mechanism"),
                        [L("Polling", "Polling"), L("Interrupts", "Interrupts"), "DMA"],
                        key=f"{key}_m")
    sectors = c2.slider(L("Sector", "Sectors"), 1, 16, 8, key=f"{key}_s")
    per = c3.slider(L("Sector başına µs", "µs per sector"), 10, 100, 50, 5, key=f"{key}_p")
    isr = c4.slider(L("ISR maliyeti (µs)", "ISR cost (µs)"), 1, 20, 5, key=f"{key}_i")
    total = sectors * per
    cpu, dev, util, overhead = io_segments(mode, sectors, per, isr)

    if mode == "DMA":
        rows = [("CPU", cpu), ("DMA", [s for s in dev if s[2] == "dma"]),
                (L("CİHAZ", "DEVICE"), [s for s in dev if s[2] == "dev"])]
    else:
        rows = [("CPU", cpu), (L("CİHAZ", "DEVICE"), dev)]
    st.markdown(_timeline(rows, total), unsafe_allow_html=True)
    st.caption(L("kırmızı = CPU yükü · mavi = faydalı iş · turuncu = bekleme · yeşil = cihaz",
                 "red = CPU overhead · blue = useful work · amber = waiting · green = device"))

    a, b, c = st.columns(3)
    a.metric(L("Blok süresi", "Block time"), f"{total} µs")
    b.metric(L("CPU yükü", "CPU overhead"), f"{overhead:.0f} µs")
    c.metric(L("Faydalı CPU", "Useful CPU"), f"{util:.0f} %")
    ck = "poll" if mode.startswith("Polling") else ("intr" if mode.startswith("Interrupt") else "dma")
    def_card(*IO_DEFS[ck])
    st.caption(L("Video 5 ile aynı senaryo: 8 sector × 50 µs = 400 µs → polling %0, "
                 "interrupt %89, DMA %96.",
                 "Same scenario as video 5: 8 sectors × 50 µs = 400 µs → polling 0%, "
                 "interrupts 89%, DMA 96%."))


# ------------------------------------------------------------------ glossary
GLOSSARY = {
    "Seek": ("Seek time", "Kafanın hedef track'e gitme süresi; mesafeyle artar.",
             "Time to move the head to the target track; grows with distance."),
    "Rotational latency": ("Rotational latency", "Sector'ın kafanın altına gelmesini bekleme; ortalama yarım tur.",
                           "Waiting for the sector to arrive; half a revolution on average."),
    "Transfer": ("Transfer time", "Bitlerin okunması; boyut ve track yoğunluğuna bağlı.",
                 "Streaming the sectors; depends on size and density."),
    "SSTF": ("Shortest Seek Time First", "Her zaman en yakın isteği seçer; uzak track'ler aç kalabilir.",
             "Always serve the nearest request; far tracks can starve."),
    "SCAN": ("SCAN (elevator)", "Tek yönde sonuna kadar gider, sonra döner.",
             "Sweeps to the edge in one direction, then reverses."),
    "C-SCAN": ("Circular SCAN", "Tek yönde süpürür, başa dönüp yeniden süpürür.",
               "Sweeps one way, jumps back to the start, sweeps again."),
    "Starvation": ("Starvation", "Bir isteğin sürekli ertelenmesi.",
                   "A request waits indefinitely because others are always chosen."),
    "RAID": ("Redundant Array of Independent Disks", "Diskleri kapasite, hız veya güvenlik için birleştirir.",
             "Combines disks for capacity, speed or safety."),
    "Parity": ("Parity", "Bir stripe'taki blokların XOR'u; tek kayıp bloğu yeniden kurar.",
               "XOR of the stripe's blocks; rebuilds one lost block."),
    "FTL": ("Flash Translation Layer", "Mantıksal blokları fiziksel flash sayfalarına eşler.",
            "Maps logical block addresses to physical flash pages."),
    "Garbage collection": ("Garbage collection", "Canlı sayfaları taşıyıp ölü blokları siler.",
                           "Copies live pages out, then erases dead blocks."),
    "Write amplification": ("Write amplification", "Flash'a yazılan bayt / host'un istediği bayt.",
                            "Bytes written to flash divided by bytes requested by the host."),
}


def render_terms(keys):
    rows = []
    for k in keys or []:
        e = GLOSSARY.get(k)
        if not e:
            continue
        full, tr, en = e
        if en_only():
            rows.append(f"<tr><td style='padding:6px 10px;font-weight:700;color:#0F172A'>"
                        f"{k}</td><td style='padding:6px 10px;color:#334155'>{full}</td>"
                        f"<td style='padding:6px 10px;color:#475569'>{en}</td></tr>")
        else:
            rows.append(f"<tr><td style='padding:6px 10px;font-weight:700;color:#0F172A'>"
                        f"{k}</td><td style='padding:6px 10px;color:#334155'>{full}</td>"
                        f"<td style='padding:6px 10px;color:#475569'>{tr}<br>"
                        f"<span style='color:#94A3B8;font-style:italic'>EN: {en}</span>"
                        f"</td></tr>")
    if not rows:
        return
    st.markdown(
        "<div style='border:1px solid #CBD5E1;border-radius:14px;padding:8px 10px;"
        "margin:4px 0 12px 0;background:#F8FAFC'>"
        "<div style='font-size:.75rem;letter-spacing:.08em;color:#64748B;font-weight:700;"
        "margin:2px 0 4px 8px'>TERMS · TERİMLER</div>"
        "<table style='width:100%;border-collapse:collapse;font-size:.92rem;color:#0F172A'>"
        f"{''.join(rows)}</table></div>", unsafe_allow_html=True)


# ------------------------------------------------------------------ videos
def _player(code, key, caption=None):
    """Player + subtitle download, no extra toggle."""
    stem, title, dur, sub = VIDEO_FILES[code]
    f = VIDEO_DIR / f"{stem}.mp4"
    if not f.exists():
        st.info(L(f"Video bulunamadı: {f}", f"Video not found: {f}"))
        return
    st.video(str(f))
    srt = f.with_suffix(".srt")
    if srt.exists():
        with open(srt, "rb") as fh:
            st.download_button("SRT · " + (caption or title), fh.read(),
                               file_name=srt.name, key=f"dl_{key}_{code}")


def video_block(code, key, expanded=False):
    """Collapsible but visible player row (not buried in the instructor panel)."""
    _stem, title, dur, sub = VIDEO_FILES[code]
    with st.expander(f"🎬 {title} · {dur} — {sub}", expanded=expanded):
        _player(code, key, caption=title)


def render_video(code, key, label=None):
    stem, title, dur, sub = VIDEO_FILES[code]
    f = VIDEO_DIR / f"{stem}.mp4"
    caption = label or f"{title} · {dur} — {sub}"
    if not f.exists():
        st.info(L(f"Video bulunamadı: {f}", f"Video not found: {f}"))
        return
    if st.toggle(f"▶ {caption}", key=f"vid_{key}_{code}"):
        _player(code, key, caption=title)


def render_youtube(key, title, url, sub):
    if st.toggle(f"▶ {title}", key=f"yt_{key}"):
        st.video(url)
        st.caption(sub)


# ------------------------------------------------------------------ 0 disk map
DISK_PARTS = {
    "platter": dict(
        n=1, tr="Tabak", en="Platter",
        what_tr="Verinin manyetik olarak tutulduğu, sabit hızda dönen disk.",
        what_en="The spinning disk that holds the data magnetically.",
        move_tr="Spindle etrafında sabit açısal hızda döner; seek sırasında bile dönmeye devam eder.",
        move_en="Spins at constant angular speed around the spindle, even during a seek.",
        params=[
            ("Çap", "Diameter", "3.5 inç", "3.5 inches"),
            ("Devir", "Speed", "5 400 – 15 000 RPM", "5 400 – 15 000 RPM"),
            ("Kaplama", "Coating", "alüminyum veya cam + manyetik katman",
             "aluminium or glass + magnetic layer"),
            ("Bir tur", "One turn", "7 200 RPM'de 8.33 ms", "8.33 ms at 7 200 RPM"),
        ]),
    "spindle": dict(
        n=2, tr="Mil", en="Spindle",
        what_tr="Tüm tabakları taşıyan motor mili.",
        what_en="The motor shaft that carries all platters.",
        move_tr="Sabit hızla döner; hızı OS değiştiremez, disk kendi kendini yönetir.",
        move_en="Rotates at a fixed speed; the OS cannot change it.",
        params=[
            ("Devir", "Speed", "7 200 RPM = saniyede 120 tur", "7 200 RPM = 120 turns per second"),
            ("Bir tur", "One revolution", "60 000 ÷ 7 200 = 8.33 ms", "60 000 ÷ 7 200 = 8.33 ms"),
            ("Ortalama bekleme", "Average wait", "yarım tur = 4.17 ms", "half a turn = 4.17 ms"),
        ]),
    "arm": dict(
        n=3, tr="Aktüatör kolu", en="Actuator arm",
        what_tr="Kafayı track'ler arasında taşıyan kol.",
        what_en="The arm that moves the head between tracks.",
        move_tr="İçeri–dışarı hareket eder (radyal). Yanal hareket yoktur; bu yüzden her track "
                "değişimi bir seek maliyetidir.",
        move_en="Moves in and out radially. There is no sideways motion, so every track change "
                "costs a seek.",
        params=[
            ("Ortalama seek", "Average seek", "9 ms", "9 ms"),
            ("Tam strok", "Full stroke", "15 ms (en içten en dışa)", "15 ms (innermost to outermost)"),
            ("Yerleşme", "Settle", "~0.5–1 ms (hedefe oturma)", "~0.5–1 ms to settle on target"),
            ("Neye bağlı", "Depends on", "mesafe — bu yüzden sıralama önemlidir",
             "distance — which is why request order matters"),
        ]),
    "head": dict(
        n=4, tr="Okuma-yazma kafası", en="Read/write head",
        what_tr="Bitleri okuyan ve yazan manyetik eleman; her yüzeyde bir tane.",
        what_en="The magnetic element that reads and writes bits; one per surface.",
        move_tr="Yüzeyin 3–10 nm üstünde hava yastığında uçar, asla dokunmaz. Kolla birlikte "
                "radyal hareket eder.",
        move_en="Flies 3–10 nm above the surface and never touches it; moves radially with the arm.",
        params=[
            ("Yükseklik", "Fly height", "3–10 nm", "3–10 nm"),
            ("Adet", "Count", "yüzey başına 1 tane", "one per surface"),
            ("Okuma", "Read", "µs mertebesinde, manyetik direnç", "microseconds, magnetoresistive"),
            ("Aşınma", "Wear", "temas yok → mekanik aşınma yok", "no contact → no mechanical wear"),
        ]),
    "track": dict(
        n=5, tr="Track (iz)", en="Track",
        what_tr="Kafanın izlediği eşmerkezli daire.",
        what_en="A concentric circle traced by the head.",
        move_tr="Kafa bir track'e oturduğunda platter döner ama kafa aynı daire üzerinde kalır; "
                "track içinde kalmak yalnızca rotasyon maliyeti getirir.",
        move_en="Once the head sits on a track, the platter spins but the head stays on that "
                "circle; staying on a track costs only rotation.",
        params=[
            ("Sector / track", "Sectors per track", "~1 000", "~1 000"),
            ("Track yoğunluğu", "Areal density", "1–2 Tb/in²", "1–2 Tb/in²"),
            ("Erişim", "Access", "kafa konumu + dönüş", "head position + rotation"),
            ("Track değişimi", "Changing track", "seek (9 ms ortalama)", "a seek (9 ms average)"),
        ]),
    "sector": dict(
        n=6, tr="Sektör", en="Sector",
        what_tr="Track'in açısal dilimi; en küçük adreslenebilir birim.",
        what_en="An angular slice of a track; the smallest addressable unit.",
        move_tr="Platter ile birlikte döner ve kafanın altından geçer. Bekleme süresi rotational "
                "latency'dir.",
        move_en="Rotates with the platter and passes under the head; the wait is rotational latency.",
        params=[
            ("Boyut", "Size", "512 B (klasik) veya 4 KB", "512 B (classic) or 4 KB"),
            ("Süre", "Time", "1 000 sector/track'te 8.33 µs", "8.33 µs at 1 000 sectors/track"),
            ("Ortalama bekleme", "Average wait", "yarım tur = 4.17 ms", "half a turn = 4.17 ms"),
            ("Hata koruması", "Error handling", "ECC + yedek sektörler", "ECC + spare sectors"),
        ]),
    "cylinder": dict(
        n=7, tr="Silindir", en="Cylinder",
        what_tr="Tüm yüzeylerde aynı yarıçaptaki track'lerin kümesi.",
        what_en="The set of tracks at the same radius on every surface.",
        move_tr="Silindir içinde kalmak yalnızca head değişimi (elektronik, ~0 ms) gerektirir; "
                "silindirden çıkmak seek'tir.",
        move_en="Staying inside a cylinder only switches the head (electronic, ~0 ms); leaving "
                "it is a seek.",
        params=[
            ("Head sayısı", "Heads", "16 head → silindirde 16 track", "16 heads → 16 tracks per cylinder"),
            ("Kapasite", "Capacity", "silindir × head × sector", "cylinders × heads × sectors"),
            ("Avantaj", "Advantage", "ardışık okumada seek yok", "no seek in sequential reads"),
            ("Örnek", "Example", "C=12, H=3, S=60", "C=12, H=3, S=60"),
        ]),
}


def _wedge_pts(cx, cy, r1, r2, a0, a1, n=8):
    import math
    pts = []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        pts.append((cx + r1 * math.cos(a), cy - r1 * math.sin(a)))
    for i in range(n, -1, -1):
        a = a0 + (a1 - a0) * i / n
        pts.append((cx + r2 * math.cos(a), cy - r2 * math.sin(a)))
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)


def _disk_svg(part):
    import math
    cx, cy, R = 236, 214, 168
    r_head = R * 0.72
    x_rail = cx + R + 96

    def sel(k):
        return ACCENT if part == k else "#CBD5E1"

    o = [f"""<svg viewBox="0 0 620 430" width="100%" style="max-width:620px">
    <style>
      @keyframes hdspin {{ to {{ transform: rotate(360deg); }} }}
      @keyframes hdseek {{ 0%,100% {{ transform: translateX(-22px); }}
                          50% {{ transform: translateX(26px); }} }}
      @keyframes hdpulse {{ 0%,100% {{ opacity:.30; }} 50% {{ opacity:1; }} }}
      .hd-rot {{ animation: hdspin 9s linear infinite; transform-origin:{cx}px {cy}px; }}
      .hd-arm {{ animation: hdseek 7s ease-in-out infinite; }}
      .hd-pulse {{ animation: hdpulse 1.5s ease-in-out infinite; }}
    </style>"""]

    fill = "#DBE7FB" if part == "platter" else "#E8EEF9"
    o.append(f"<circle cx='{cx}' cy='{cy}' r='{R}' fill='{fill}' "
             f"stroke='{sel('platter')}' stroke-width='{3 if part == 'platter' else 1.5}'/>")
    for i in range(9):
        r = R * (0.40 + 0.56 * i / 8)
        hot = part in ("track", "cylinder") and i == 5
        o.append(f"<circle cx='{cx}' cy='{cy}' r='{r:.1f}' fill='none' "
                 f"stroke='{AMBER if hot else '#C6D0E0'}' stroke-width='{3 if hot else 1}'/>")

    r_mid, band = R * 0.62, R * 0.055
    wedges = []
    for k in range(8):
        a0 = k * math.pi / 4
        a1 = a0 + math.pi / 4
        hot = part == "sector" and k == 6
        fill_w = "#F6C177" if hot else ("#DDE5F2" if k % 2 else "#E9EFF9")
        cls = " class='hd-pulse'" if hot else ""
        wedges.append(f"<polygon points='{_wedge_pts(cx, cy, r_mid - band, r_mid + band, a0, a1)}' "
                      f"fill='{fill_w}' stroke='#C3CEDF' stroke-width='1'{cls}/>")
    o.append("<g class='hd-rot'>" + "".join(wedges) +
             f"<line x1='{cx}' y1='{cy - r_mid - band}' x2='{cx}' y2='{cy - r_mid + band}' "
             f"stroke='#94A3B8' stroke-width='2'/></g>")

    o.append(f"<circle cx='{cx}' cy='{cy}' r='26' fill='#DCE4F0' "
             f"stroke='{sel('spindle')}' stroke-width='{3 if part == 'spindle' else 1.5}'/>")
    o.append(f"<circle cx='{cx}' cy='{cy}' r='5' fill='#8A99AE'/>")

    hot_arm = part in ("arm", "head")
    col = AMBER if hot_arm else "#7B8AA1"
    o.append(f"<g class='hd-arm'>"
             f"<line x1='{x_rail + 13}' y1='{cy}' x2='{cx + r_head}' y2='{cy}' "
             f"stroke='{col}' stroke-width='{7 if part == 'arm' else 5}' stroke-linecap='round'/>"
             f"<polygon points='{cx + r_head},{cy} {cx + r_head + 24},{cy - 13} "
             f"{cx + r_head + 24},{cy + 13}' fill='{AMBER if hot_arm else '#6B7A90'}'/></g>")
    o.append(f"<rect x='{x_rail}' y='{cy - 44}' width='28' height='88' rx='9' fill='#D7E0EE' "
             f"stroke='#AFBCCF'/>")

    marks = [("platter", 1, cx - 132, cy - 128), ("spindle", 2, cx + 42, cy - 14),
             ("arm", 3, x_rail - 40, cy - 34), ("head", 4, cx + r_head + 44, cy + 26),
             ("track", 5, cx + 10, cy - R + 16), ("sector", 6, cx + 92, cy - 92),
             ("cylinder", 7, 92, 292)]
    for k, n, x, y in marks:
        on = part == k
        o.append(f"<circle cx='{x}' cy='{y}' r='13' fill='{ACCENT if on else 'white'}' "
                 f"stroke='{ACCENT}' stroke-width='2'/>")
        o.append(f"<text x='{x}' y='{y + 4}' font-size='12' font-weight='700' "
                 f"text-anchor='middle' fill='{'white' if on else ACCENT}'>{n}</text>")
    o.append("</svg>")
    return "".join(o)




def _cylinder_inset():
    o = ["<svg viewBox='0 0 220 122' width='100%' style='max-width:230px'>"]
    for i in range(3):
        yy = 28 + i * 30
        o.append(f"<ellipse cx='80' cy='{yy}' rx='58' ry='12' fill='#E8EEF9' stroke='#B9C5D8'/>")
        o.append(f"<ellipse cx='80' cy='{yy}' rx='35' ry='7' fill='none' stroke='{AMBER}' "
                 f"stroke-width='2'/>")
    o.append(f"<text x='148' y='52' font-size='10' fill='{MUTED}'>H0</text>")
    o.append(f"<text x='148' y='82' font-size='10' fill='{MUTED}'>H1</text>")
    o.append(f"<text x='148' y='112' font-size='10' fill='{MUTED}'>H2</text>")
    o.append("</svg>")
    return "".join(o)


def demo_disk(key="w11_disk"):
    opts = list(DISK_PARTS)
    short = {"platter": "Tabak", "spindle": "Mil", "arm": "Kol", "head": "Kafa",
             "track": "Track", "sector": "Sektör", "cylinder": "Silindir"}
    labels = {k: f"{DISK_PARTS[k]['n']} · {short[k]}" for k in opts}
    part = st.pills(L("Bir parçaya tıklayın", "Click a part"), opts,
                    format_func=lambda k: labels[k],
                    default=st.session_state.get(f"{key}_part", "platter"),
                    key=f"{key}_part")
    part = part or "platter"
    left, right = st.columns([3, 2])
    with left:
        st.markdown(_disk_svg(part), unsafe_allow_html=True)
        st.caption(L("Platter sürekli döner, kol içeri–dışarı hareket eder. Numaraya veya "
                     "yukarıdaki etikete tıklayın.",
                     "The platter keeps spinning and the arm sweeps in and out. Click a number "
                     "or a label above."))
    with right:
        d = DISK_PARTS[part]
        st.markdown(f"<div style='font-size:.78rem;letter-spacing:.08em;color:{MUTED};"
                    f"font-weight:700'>{d['n']} / 7</div>", unsafe_allow_html=True)
        st.markdown(f"#### {d['tr']} · {d['en']}")
        st.markdown(note(d["what_tr"], d["what_en"]), unsafe_allow_html=True)
        st.markdown(f"**{L('Nasıl hareket eder', 'How it moves')}:** "
                    f"{note(d['move_tr'], d['move_en'])}", unsafe_allow_html=True)
        if part == "cylinder":
            st.markdown(_cylinder_inset(), unsafe_allow_html=True)
        param_table(d["params"])


RAID_LEVELS = {
    "0": dict(
        cap="100 %", surv="0", pen="1",
        what_tr="Şeritleme: dosya parçalara bölünür, parçalar sırayla disklere dağıtılır.",
        what_en="Striping: the file is split and the chunks are spread across disks in turn.",
        why_tr="Kapasitenin tamamı kullanılır ve okuma/yazma paralel olduğu için hızlıdır. "
               "Ama tek disk ölürse tüm şerit gider.",
        why_en="Full capacity and parallel reads/writes make it fast — but one dead disk "
               "destroys every stripe.",
        use_tr="Geçici veri, render/scratch alanı, hızın güvenlikten önemli olduğu yerler.",
        use_en="Scratch space, rendering, anywhere speed beats safety.",
        disks=[[("A1", "d"), ("A3", "d")], [("A2", "d"), ("A4", "d")]]),
    "1": dict(
        cap="50 %", surv="1", pen="2",
        what_tr="Aynalama: her blok iki diske birden yazılır.",
        what_en="Mirroring: every block is written to two disks.",
        why_tr="Bir disk ölürse diğeri aynen devam eder; okuma iki kopyadan birinden yapılır. "
               "Bedeli: kapasitenin yarısı.",
        why_en="If one disk dies the other carries on; reads come from either copy. "
               "The cost is half the capacity.",
        use_tr="Küçük ama kritik diskler: boot, veritabanı log'u, işletim sistemi.",
        use_en="Small but critical volumes: boot, database logs, the OS itself.",
        disks=[[("A1", "d"), ("A2", "d"), ("A3", "d")],
               [("A1", "m"), ("A2", "m"), ("A3", "m")]]),
    "5": dict(
        cap="(n−1)/n", surv="1", pen="4",
        what_tr="Şeritleme + her satırda bir parite bloğu; parite diski satır satır değişir.",
        what_en="Striping plus one parity block per row; the parity rotates across disks.",
        why_tr="Tek disk kaybına dayanır, kapasitenin yalnızca 1/n'ini pariteye ayırır. "
               "Küçük yazma 4 I/O'ya çıkar.",
        why_en="Survives one disk while spending only 1/n of capacity on parity. "
               "A small write costs 4 I/Os.",
        use_tr="Genel amaçlı sunucu depolaması: dosya sunucusu, web sunucusu.",
        use_en="General-purpose server storage: file and web servers.",
        disks=[[("A1", "d"), ("B1", "d"), ("P3", "p"), ("D1", "d")],
               [("A2", "d"), ("P2", "p"), ("C1", "d"), ("D2", "d")],
               [("P1", "p"), ("B2", "d"), ("C2", "d"), ("P4", "p")]]),
    "10": dict(
        cap="50 %", surv="ayna başına 1", pen="2",
        what_tr="Önce aynala, sonra şeritle: RAID 1 çiftleri üzerine RAID 0.",
        what_en="Mirror first, then stripe: RAID 0 on top of RAID 1 pairs.",
        why_tr="En iyi okuma performansı + disk kaybına dayanıklılık; kapasitenin yarısı gider.",
        why_en="Best read performance plus fault tolerance, at half the capacity.",
        use_tr="Veritabanı sunucuları, yüksek IOPS gereken kritik iş yükleri.",
        use_en="Database servers and critical high-IOPS workloads.",
        disks=[[("A1", "d"), ("A3", "d")], [("A1", "m"), ("A3", "m")],
               [("A2", "d"), ("A4", "d")], [("A2", "m"), ("A4", "m")]]),
}


def _raid_diagram(level):
    d = RAID_LEVELS[level]
    cols = []
    for i, disk in enumerate(d["disks"]):
        cells = []
        for label, kind in disk:
            bg = {"d": "#DBE7FB", "m": "#DCF3E4", "p": "#FCEBC8"}[kind]
            fg = {"d": ACCENT, "m": GREEN, "p": AMBER}[kind]
            cells.append(f"<div style='height:30px;margin:4px 0;border-radius:6px;"
                         f"background:{bg};color:{fg};font-weight:700;font-size:.8rem;"
                         f"display:flex;align-items:center;justify-content:center'>{label}</div>")
        cols.append(
            f"<div style='flex:1;min-width:64px'><div style='font-size:.72rem;color:{MUTED};"
            f"text-align:center;margin-bottom:2px'>D{i}</div>{''.join(cells)}</div>")
    st.markdown(f"<div style='display:flex;gap:10px;margin:6px 0 4px 0'>{''.join(cols)}</div>"
                f"<div style='font-size:.78rem;color:{MUTED}'>"
                f"{L('mavi = veri · sarı = parite · yeşil = ayna kopyası', 'blue = data · amber = parity · green = mirror copy')}"
                f"</div>", unsafe_allow_html=True)


def demo_raid_levels(key="w11_raidlv"):
    st.markdown(L("RAID bir kısaltmadır: **R**edundant **A**rray of **I**ndependent **D**isks. "
                  "Amacı tek diskin üç sınırını (yavaş, küçük, ölümlü) birlikte aşmaktır.",
                  "RAID is an acronym: **R**edundant **A**rray of **I**ndependent **D**isks. "
                  "Its purpose is to overcome three limits of one disk: slow, small, mortal."))

    levels = list(RAID_LEVELS)
    lv = st.pills(L("Bir seviyeye tıklayın", "Click a level"), levels,
                  format_func=lambda k: f"RAID {k}", default="5", key=f"{key}_lv")
    lv = lv or "5"
    d = RAID_LEVELS[lv]

    left, right = st.columns([3, 2])
    with left:
        _raid_diagram(lv)
        st.markdown(f"**{L('Ne yapar', 'What it does')}:** "
                    f"{note(d['what_tr'], d['what_en'])}", unsafe_allow_html=True)
    with right:
        param_table([
            (L("Kapasite", "Capacity"), "", d["cap"], d["cap"]),
            (L("Kaç disk", "Survives"), "", d["surv"], d["surv"]),
            (L("Yazma cezası", "Write penalty"), "", d["pen"], d["pen"]),
        ])

    st.markdown(f"**{L('Neden var', 'Why it exists')}:** "
                f"{note(d['why_tr'], d['why_en'])}", unsafe_allow_html=True)
    st.markdown(f"**{L('Nerede kullanılır', 'Where it is used')}:** "
                f"{note(d['use_tr'], d['use_en'])}", unsafe_allow_html=True)

    st.markdown(L(
        "**Seviyelerin karşılaştırması** (n = disk sayısı)",
        "**Comparing the levels** (n = number of disks)"))
    rows = "".join(
        f"<tr><td style='padding:5px 8px;font-weight:700'>RAID {k}</td>"
        f"<td style='padding:5px 8px'>{v['cap']}</td>"
        f"<td style='padding:5px 8px;white-space:nowrap'>{v['surv']}</td>"
        f"<td style='padding:5px 8px'>{v['pen']}</td>"
        "</tr>"
        for k, v in RAID_LEVELS.items())
    st.markdown(
        f"<table style='width:100%;border-collapse:collapse;font-size:.9rem'>"
        f"<tr><th style='text-align:left;padding:4px 8px;font-size:.78rem;color:{MUTED}'>"
        f"{L('seviye', 'level')}</th>"
        f"<th style='text-align:left;padding:4px 8px;font-size:.78rem;color:{MUTED}'>"
        f"{L('kapasite', 'capacity')}</th>"
        f"<th style='text-align:left;padding:4px 8px;font-size:.78rem;color:{MUTED}'>"
        f"{L('dayanır', 'survives')}</th>"
        f"<th style='text-align:left;padding:4px 8px;font-size:.78rem;color:{MUTED}'>"
        f"{L('yazma cezası', 'write penalty')}</th></tr>{rows}</table>",
        unsafe_allow_html=True)
    st.caption(L("RAID 6 bu listede yok: iki parite bloğu kullanır, 2 disk kaybına dayanır, "
                 "küçük yazma cezası 6'dır.",
                 "RAID 6 is not in the list: two parity blocks, survives 2 disks, small-write "
                 "penalty 6."))


def demo_raid_all(key="w11_raid"):
    demo_raid_levels(f"{key}_lv")
    st.divider()
    st.markdown("**" + L("Parite nasıl hesaplanır? Bit bit XOR",
                         "How is parity computed? Bit by bit with XOR") + "**")
    demo_raid(f"{key}_bits")


# ------------------------------------------------------------------ slides
def slide(k, t_tr, t_en, b_tr, b_en, **kw):
    d = dict(kicker=k, title_tr=t_tr, title_en=t_en, body_tr=b_tr, body_en=b_en)
    d.update(kw)
    return d


SLIDES = [
    slide("WEEK 11 · DEPOLAMA / STORAGE",
          "Aynı dosya, aynı disk, iki farklı süre",
          "Same file, same disk, two very different times",
          "<p>64 KB'lık bir dosya 4 KB'lık 16 bloktur. Bitişik okursanız kafa <b>bir</b> kez "
          "seek yapar; dağıtırsanız <b>on altı</b> kez. Donanım aynı, yalnızca yerleşim farklı.</p>",
          "<p>A 64 KB file is sixteen 4 KB blocks. Read them contiguously and the head seeks "
          "once; scatter them and it seeks sixteen times. Same hardware, different layout.</p>",
          terms=["Seek", "Rotational latency", "Transfer"], defs=DEF_HDD, demo="disk", video="v1",
          say_tr=["Tahtaya iki çubuk çizin: 14 ms ve 212 ms. Soru: aynı dosya, aynı disk — fark nerede? "
                  "Cevabı vermeyin; üç maliyeti gösterene kadar bekletin."],
          say_en=["Draw two bars: 14 ms and 212 ms. Ask where the difference comes from; do not answer yet."]),
    slide("ERİŞİM SÜRESİ / ACCESS TIME",
          "T = seek + rotasyon + transfer",
          "T = seek + rotation + transfer",
          "<p>Seek <b>mesafeye</b>, rotasyon <b>zamana</b>, transfer <b>boyuta</b> bağlıdır. "
          "7 200 RPM'de 9 + 4.17 + 0.07 = <b>13.24 ms</b> (rastgele 4 KB okuma).</p>",
          "<p>Seek depends on distance, rotation on timing, transfer on size. At 7 200 RPM: "
          "9 + 4.17 + 0.07 = <b>13.24 ms</b> per random 4 KB read.</p>",
          demo="access", video="v1",
          qa=[("Transfer neden bu kadar küçük?", "4 KB, bir turun binde biri kadar sürer; baskın maliyet mekaniktir.",
               "Why is transfer so small?", "4 KB is a thousandth of a revolution; the cost is mechanical.")]),
    slide("GEOMETRİ / GEOMETRY",
          "Track, sector, cylinder ve LBA→CHS hesabı",
          "Track, sector, cylinder, and the LBA→CHS sum",
          "<p>Eski adresleme: 16 head × 63 sector = 1 008 sector/cylinder. "
          "<code>LBA 12345</code> → <b>C=12, H=3, S=60</b>. Modern diskler bunu düz blok "
          "numarasıyla saklar; geometri yine de her seek'i fiyatlandırır.</p>",
          "<p>Legacy addressing: 16 heads × 63 sectors = 1 008 sectors/cylinder. "
          "<code>LBA 12345</code> → <b>C=12, H=3, S=60</b>. Modern drives hide this behind a "
          "flat block number, but geometry still prices every seek.</p>",
          video="v1",
          say_tr=["Bölmeyi tahtada yapın: 12 345 ÷ 1 008 = 12 kalan 249; 249 ÷ 63 = 3 kalan 60."],
          say_en=["Do the division on the board: 12 345 ÷ 1 008 = 12 remainder 249; 249 ÷ 63 = 3 remainder 60."]),
    slide("DİSK ZAMANLAMA / DISK SCHEDULING",
          "Altı politika, tek kuyruk",
          "Same queue, six policies",
          "<p>Kuyruk <code>98, 183, 37, 122, 14, 124</code>, kafa 53'te. OS kolu hızlandıramaz; "
          "sırayı seçer. Toplam hareket: FCFS 579 · SSTF 208 · SCAN 331 · LOOK 299 · C-SCAN 382 · "
          "C-LOOK 322.</p>",
          "<p>Queue <code>98, 183, 37, 122, 14, 124</code>, head at 53. The OS cannot make the "
          "arm faster; it chooses the order. Totals: FCFS 579 · SSTF 208 · SCAN 331 · LOOK 299 · "
          "C-SCAN 382 · C-LOOK 322.</p>",
          terms=["SSTF", "SCAN", "C-SCAN", "Starvation"], demo="sched", video="v2",
          yt="dextutor",
          qa=[("SSTF en iyi toplamı veriyor; neden kullanmayalım?",
               "Uzak track'ler sürekli ertelenebilir: starvation. Toplam hareket adalet ölçüsü değildir.",
               "SSTF has the best total; why not use it?",
               "Far tracks can starve; total movement is not a fairness metric.")]),
    slide("ZAMANLAMA · ADALET / FAIRNESS",
          "SCAN/LOOK ile C-SCAN/C-LOOK farkı",
          "SCAN/LOOK vs C-SCAN/C-LOOK",
          "<p>SCAN asansör gibi kenara kadar gider — orada istek olmasa bile. LOOK son istekte döner. "
          "C-SCAN hep tek yönde süpürür; her track'in beklemesi eşitlenir, bedeli bir jump'dır.</p>",
          "<p>SCAN is an elevator: it sweeps to the edge even when nothing waits there. LOOK turns "
          "at the last request. C-SCAN always sweeps one way, paying a jump to equalise waiting.</p>",
          demo="sched", video="v2", yt="vrushali"),
    slide("FLASH / SSD",
          "Yazma, yazma değildir",
          "A write is not a write",
          "<p>Sayfalar (4 KB) okunur ve yazılır; bloklar (256 KB, 64 sayfa) silinir. Sayfa yerinde "
          "güncellenemez: kontrolcü başka yere yazar ve <b>FTL</b>'yi günceller.</p>",
          "<p>Pages (4 KB) are read and written; blocks (256 KB, 64 pages) are erased. A page "
          "cannot be rewritten in place: the controller writes elsewhere and updates the <b>FTL</b>.</p>",
          terms=["FTL", "Garbage collection", "Write amplification"], defs=DEF_SSD,
          demo="flash", video="v3"),
    slide("FLASH · ÇÖP TOPLAMA / GC",
          "Garbage collection ve write amplification",
          "Garbage collection and write amplification",
          "<p>GC canlı sayfaları taşır, sonra bloğu siler. Blok %50 doluysa her host sayfası iki "
          "flash sayfasına dönüşür: <b>WA = 1/(1−u) = 2</b>. TRIM, GC'nin ölü veriyi atlamasını sağlar.</p>",
          "<p>GC copies live pages out, then erases the block. At 50 % utilisation each host page "
          "becomes two flash pages: <b>WA = 1/(1−u) = 2</b>. TRIM lets GC skip dead data.</p>",
          demo="flash", video="v3"),
    slide("RAID",
          "Bitler nereye gider, ne ayakta kalır",
          "Where the bits land, what survives",
          "<p>Şeritleme hız, aynalama güvenlik, parite daha az kapasite kaybıyla güvenlik verir. "
          "XOR kendi tersidir; bu yüzden kayıp blok kalanlardan kurulabilir.</p>",
          "<p>Striping buys throughput, mirroring buys safety, parity buys safety at a lower "
          "capacity cost. XOR is its own inverse, so a lost block can be rebuilt.</p>",
          terms=["RAID", "Parity"], defs=DEF_RAID, demo="raidall", video="v4",
          qa=[("RAID 5'te küçük yazma neden 4 I/O?",
               "Eski veri + eski parite okunur, yeni veri + yeni parite yazılır.",
               "Why does a small write cost 4 I/Os on RAID 5?",
               "Read old data and parity; write new data and parity.")]),
    slide("I/O SİSTEMLERİ / I/O SYSTEMS",
          "Polling, interrupt, DMA",
          "Polling, interrupts, DMA",
          "<p>Cihaz CPU'dan on binlerce kat yavaştır. Polling CPU'yu yakar, interrupt her olayda "
          "handler ister, DMA tek kurulum ve tek bitiş interrupt'ıyla toplu taşır.</p>",
          "<p>The device is tens of thousands of times slower than the CPU. Polling burns the CPU, "
          "interrupts cost a handler per event, DMA needs one setup and one completion interrupt.</p>",
          defs=DEF_USB, demo="io", video="v5",
          qa=[("DMA interrupt'ları kaldırır mı?",
               "Hayır: bitiş, hatalar ve sıradaki istek hâlâ interrupt ile bildirilir.",
               "Does DMA remove interrupts?",
               "No: completion, errors and the next request are still interrupt-driven.")]),
    slide("KERNEL I/O",
          "Bir write(), sekiz katman",
          "One write(), eight layers",
          "<p>VFS baytı adlandırır, dosya sistemi bloğa eşler ve metadata'yı journal'a yazar, page "
          "cache erken dönmeyi sağlar, block layer sırayı kurar, sürücü ve DMA veriyi taşır.</p>",
          "<p>The VFS names the bytes, the file system maps them to blocks and journals metadata, "
          "the page cache lets the call return early, the block layer orders requests, and the "
          "driver and DMA move the data.</p>",
          video="v6",
          say_tr=["3 µs'de dönen write() ile 13 ms'de kalıcı olan veriyi ayırın; fsync ve O_SYNC bu farkı yönetir."],
          say_en=["Separate the 3 µs return from the 13 ms durability; fsync and O_SYNC manage that gap."]),
    slide("TEKRAR / RECAP",
          "Akılda kalacak dört soru",
          "Four questions to leave with",
          "<ol><li>4 KB okuma neden 13 ms?</li><li>Aynı kuyrukta altı politika neden farklı toplam verir?</li>"
          "<li>Flash'ta neden yerinde yazma yok?</li><li>DMA'nın CPU'ya faydası nedir?</li></ol>",
          "<ol><li>Why does a 4 KB read cost 13 ms?</li><li>Why do six policies give six totals on one queue?</li>"
          "<li>Why can flash not overwrite in place?</li><li>What does DMA buy the CPU?</li></ol>",
          say_tr=["Bu dört soruyu sözlü sorun; cevaplar sırasıyla V1, V2, V3 ve V5."],
          say_en=["Ask these four orally; the answers are V1, V2, V3 and V5."]),
]

DEMOS = {"disk": demo_disk, "access": demo_access, "sched": demo_scheduling,
         "flash": demo_flash, "raid": demo_raid, "raidall": demo_raid_all, "io": demo_io}


# ------------------------------------------------------------------ deck
def render_deck():
    key = "w11_slide_idx"
    st.session_state.setdefault(key, 0)
    n = len(SLIDES)
    i = max(0, min(st.session_state[key], n - 1))
    s = SLIDES[i]

    st.markdown(f"<div style='color:{ACCENT};font-weight:700;letter-spacing:.08em;"
                f"font-size:.78rem'>{s['kicker']}</div>", unsafe_allow_html=True)
    st.markdown(f"### {s['title_tr']}")
    if not en_only():
        st.markdown(f"<div style='color:{MUTED};font-size:1.05rem;font-weight:600;"
                    f"margin-top:-.6rem'>{s['title_en']}</div>", unsafe_allow_html=True)
    st.markdown(body(s["body_tr"], s["body_en"]), unsafe_allow_html=True)
    if s.get("defs"):
        def_card(*s["defs"])
    render_terms(s.get("terms"))

    if s.get("demo"):
        st.markdown("<div class='demo-label'>LIVE DEMO · CANLI DEMO</div>", unsafe_allow_html=True)
        DEMOS[s["demo"]](key=f"deck{i}")

    if s.get("video"):
        video_block(s["video"], f"deck{i}")

    if s.get("yt"):
        y = YT[s["yt"]]
        st.markdown("**" + L("Harici anlatım", "External explainer") + "**")
        render_youtube(f"deck{i}_{s['yt']}", y[1], y[0], y[2])

    with st.expander("📝 " + L("Eğitmen notları", "Instructor notes"), expanded=False):
        if s.get("say_tr") or s.get("say_en"):
            st.markdown("**" + L("Anlatım", "Say") + "**")
            for idx in range(max(len(s.get("say_tr", [])), len(s.get("say_en", [])))):
                tr = (s.get("say_tr") or [""])[idx] if idx < len(s.get("say_tr", [])) else ""
                en = (s.get("say_en") or [""])[idx] if idx < len(s.get("say_en", [])) else ""
                st.markdown(f"- {note(tr, en)}", unsafe_allow_html=True)
        for q_tr, a_tr, q_en, a_en in s.get("qa", []):
            st.markdown(f"**{L('Soru', 'Q')}:** {note(q_tr, q_en)}", unsafe_allow_html=True)
            st.markdown(f"**{L('Cevap', 'A')}:** {note(a_tr, a_en)}", unsafe_allow_html=True)

    c1, c2, c3 = st.columns([1, 2, 1])
    if c1.button("← " + L("Önceki", "Previous"), width="stretch", disabled=i == 0,
                 key="w11_prev"):
        st.session_state[key] = i - 1
        st.rerun()
    c2.markdown(f"<div class='nav-caption'>{i + 1} / {n}</div>", unsafe_allow_html=True)
    if c3.button(L("Sonraki", "Next") + " →", width="stretch", disabled=i == n - 1,
                 key="w11_next"):
        st.session_state[key] = i + 1
        st.rerun()


# ------------------------------------------------------------------ quiz
QUIZ = [
    ("7 200 RPM diskte ortalama rotational latency kaç ms?",
     "What is the average rotational latency on a 7 200 RPM drive?",
     ["4.17", "8.33", "9.00", "13.24"], 0,
     "Bir tur 8.33 ms; ortalama yarım tur = 4.17 ms.", "One revolution is 8.33 ms; half is 4.17 ms."),
    ("Head 53, kuyruk 98,183,37,122,14,124. FCFS toplam hareket?",
     "Head 53, queue 98,183,37,122,14,124. FCFS total movement?",
     ["208", "331", "579", "382"], 2, "45+85+146+85+108+110 = 579.", "45+85+146+85+108+110 = 579."),
    ("Aynı kuyrukta SSTF toplamı?",
     "SSTF total on the same queue?",
     ["208", "299", "338", "579"], 0, "16+23+84+24+2+59 = 208.", "16+23+84+24+2+59 = 208."),
    ("Flash'ta 4 KB'lik sayfayı yerinde güncelleyememenizin nedeni?",
     "Why can a 4 KB flash page not be updated in place?",
     ["Sayfa çok küçük / The page is too small",
      "Programlama yalnızca 1→0 yapabilir / Programming only turns bits 1→0",
      "FTL yavaş / The FTL is slow", "ECC"], 1,
     "0→1 ancak blok silme ile mümkündür.", "Turning bits back to 1 requires a block erase."),
    ("RAID 5'te tek disk arızasında A2 nasıl kurtarılır?",
     "How is A2 rebuilt after one RAID 5 disk failure?",
     ["P1 ⊕ A1", "P1 + A1", "A1 ⊕ B1", "Yedekten / From backup"], 0,
     "Parite XOR'u kendi tersidir: A2 = P1 ⊕ A1.", "XOR is its own inverse: A2 = P1 ⊕ A1."),
    ("8 sector × 50 µs transferde DMA'nın CPU yükü yaklaşık?",
     "CPU overhead of DMA on an 8 × 50 µs transfer?",
     ["15 µs", "45 µs", "400 µs", "0 µs"], 0,
     "10 µs kurulum + 5 µs ISR = 15 µs.", "10 µs setup + 5 µs ISR = 15 µs."),
]


def render_quiz():
    st.markdown("**" + L("Hızlı kontrol", "Quick check") + f" · {len(QUIZ)} " +
                L("soru", "questions") + "**")
    score = answered = 0
    for i, (q_tr, q_en, opts, ans, why_tr, why_en) in enumerate(QUIZ):
        q = q_tr if en_only() else (q_tr if q_tr == q_en else f"{q_tr}  \n{q_en}")
        choice = st.radio(q, opts, index=None, key=f"w11_q{i}")
        if choice is not None:
            answered += 1
            if opts.index(choice) == ans:
                score += 1
                st.success(why_en if en_only() else f"{why_tr} / {why_en}")
            else:
                st.error((f"Doğrusu: **{opts[ans]}**. {why_tr}" if not en_only()
                          else f"Correct answer: **{opts[ans]}**. {why_en}"))
    if answered == len(QUIZ):
        st.info(f"{score}/{len(QUIZ)} — " + L("yanlışların videosunu tekrar izleyin.",
                                              "re-watch the video for the ones you missed."))
    if st.button(L("Sıfırla", "Reset"), key="w11_qreset"):
        for i in range(len(QUIZ)):
            st.session_state[f"w11_q{i}"] = None
        st.rerun()


# ------------------------------------------------------------------ entry
def render():
    st.header("💾 Week 11 — Depolama ve I/O · Storage & I/O Systems")
    st.caption("Aynı dört katman: uygulama kodu → kernel → sitede çalıştır → sonuç. "
               "Her slaytta kapalı eğitmen paneli, video ve hesap adımları vardır. · "
               "Same four layers, with instructor notes and videos on every slide.")

    tabs = st.tabs(["🎓 Lecture Mode", "1 Access Time", "2 Scheduling", "3 Flash / SSD",
                    "4 RAID", "5 I/O", "🎬 Videos", "✍️ Quiz"])
    with tabs[0]:
        render_deck()
    with tabs[1]:
        st.subheader(L("Bir 4 KB okuma neden 13 ms?", "Why does a 4 KB read cost 13 ms?"))
        video_block("v1", "tab1")
        demo_access("tab1")
    with tabs[2]:
        st.subheader(L("Altı politika, tek kuyruk", "Six policies, one queue"))
        video_block("v2", "tab2")
        demo_scheduling("tab2")
        st.divider()
        st.markdown("**" + L("Harici anlatımlar (slayt 19–21)",
                             "External explainers (slides 19–21)") + "**")
        render_youtube("tab2_dex", YT["dextutor"][1], YT["dextutor"][0], YT["dextutor"][2])
        render_youtube("tab2_vru", YT["vrushali"][1], YT["vrushali"][0], YT["vrushali"][2])
    with tabs[3]:
        st.subheader(L("Sayfa yaz, blok sil, çöp topla", "Write a page, erase a block, collect garbage"))
        video_block("v3", "tab3")
        def_card(*DEF_SSD)
        demo_flash("tab3")
    with tabs[4]:
        st.subheader(L("RAID seviyeleri, parite ve kurtarma",
                       "RAID levels, parity and recovery"))
        video_block("v4", "tab4")
        demo_raid_all("tab4")
    with tabs[5]:
        st.subheader(L("CPU kimin için bekliyor?", "What is the CPU waiting for?"))
        video_block("v5", "tab5")
        demo_io("tab5")
    with tabs[6]:
        st.subheader(L("Altı klip · toplam 20 dk", "Six clips · 20 min total"))
        for code in VIDEO_FILES:
            render_video(code, "tab6", label=f"{VIDEO_FILES[code][1]} · {VIDEO_FILES[code][2]} — {VIDEO_FILES[code][3]}")
            st.divider()
        st.markdown("**" + L("Harici anlatımlar", "External explainers") + "**")
        render_youtube("tab6_dex", YT["dextutor"][1], YT["dextutor"][0], YT["dextutor"][2])
        render_youtube("tab6_vru", YT["vrushali"][1], YT["vrushali"][0], YT["vrushali"][2])
    with tabs[7]:
        render_quiz()


def main():
    """Standalone entry point (not used when imported by app.py)."""
    st.set_page_config(page_title="Week 11 · Storage & I/O", layout="wide", page_icon="💾")
    with st.sidebar:
        st.radio("Eğitmen notları", ["Türkçe + EN", "English"], key="notes_lang")
    render()


if __name__ == "__main__":
    main()
