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

VIDEO_FILES = {    # stem, title, duration, (subtitle tr, subtitle en)
    "v1": ("v1_hdd_access_time", "HDD access time", "04:01",
           ("erişim süresi = seek + rotasyon + transfer", "seek + rotation + transfer")),
    "v2": ("v2_disk_scheduling", "Disk scheduling", "03:46",
           ("altı politika, tek kuyruk", "six policies, one queue")),
    "v3": ("v3_ssd_flash", "Flash & SSD", "03:22",
           ("sayfa, blok, çöp toplama", "pages, blocks, GC")),
    "v4": ("v4_raid", "RAID", "02:38",
           ("şeritleme, parite, kurtarma", "striping, parity, rebuild")),
    "v5": ("v5_io_mechanisms", "I/O mechanisms", "02:56",
           ("polling, kesme ve DMA", "polling vs interrupts vs DMA")),
    "v6": ("v6_write_path", "The write() path", "03:14",
           ("VFS → ext4 → cache → sürücü", "VFS → ext4 → cache → driver")),
}

YT = {
    "dextutor": ("https://www.youtube.com/watch?v=oRgX6ixIipU",
                 "DexTutor · Disk Scheduling Algorithms (FCFS, SSTF, LOOK, SCAN)",
                 ("10 dk · İngilizce animasyon", "10 min · animated, in English")),
    "vrushali": ("https://www.youtube.com/watch?v=sgO6fUKplEw",
                 "CS & IT Tutorials by Vrushali · FCFS to C-LOOK, one shot",
                 ("23 dk · çözümlü örnekler", "23 min · worked examples")),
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
        if en_only():
            val, label = ven or vtr, len_ or ltr
        else:
            val = vtr
            if ven and ven != vtr:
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
            f"white-space:nowrap;vertical-align:top'>{len_ if en_only() else f'{ltr} / {len_}'}</td>"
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
               f"{L('servis sırası', 'service order')}</text>")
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
ACCESS_REF = dict(rpm=7200, seek=9.0, spt=1000, blk=4, n=16)   # video 1 reference drive


def access_times(rpm, seek, spt, blk, n):
    """All access-time numbers for one set of parameters (ms unless stated)."""
    rev = 60_000.0 / rpm                    # 60 000 ms per minute ÷ RPM
    rot = rev / 2.0                         # average: half a revolution
    sector_us = rev * 1000.0 / spt          # one revolution in µs ÷ sectors per track
    sectors = blk * 1024 // 512             # 512-byte sectors in one block
    transfer = sectors * sector_us / 1000.0
    total = round(seek, 2) + round(rot, 2) + round(transfer, 2)
    seq = total + (n - 1) * transfer        # one seek + rotation, then back-to-back transfers
    rnd = n * total                         # every block pays seek + rotation again
    return dict(rev=rev, rot=rot, sector_us=sector_us, sectors=sectors, transfer=transfer,
                total=total, seq=seq, rnd=rnd)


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

    t = access_times(rpm, seek, spt, blk, n)
    rev, rot, sector_us, sectors = t["rev"], t["rot"], t["sector_us"], t["sectors"]
    transfer, total, seq, rnd = t["transfer"], t["total"], t["seq"], t["rnd"]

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
                f"{L(f'bir {blk} KB blok', f'one {blk} KB block')}</div>", unsafe_allow_html=True)

    a, b = st.columns(2)
    a.metric(L(f"Sıralı · {n} blok", f"Sequential · {n} blocks"), f"{seq:.1f} ms",
             L("tek seek", "one seek"))
    b.metric(L(f"Rastgele · {n} blok", f"Random · {n} blocks"), f"{rnd:.1f} ms",
             L(f"{rnd / seq:.1f}× yavaş", f"{rnd / seq:.1f}× slower"), delta_color="inverse")

    with st.expander("🧮 " + L("Sayılar nereden geliyor? Adım adım",
                               "Where do the numbers come from? Step by step"), expanded=True):
        g = lambda v: f"{v:,.0f}".replace(",", " ")      # 15000 → 15 000
        st.markdown(
            f"<div style='background:#EEF3FF;border:1px solid #C9D8FF;border-radius:10px;"
            f"padding:6px 10px;font-size:.88rem;color:#1E3A8A;margin-bottom:6px'><b>"
            + L(f"Bu tablo şu ayarlarla hesaplandı: {g(rpm)} RPM · {seek:.1f} ms seek · "
                f"{g(spt)} sector/track · {blk} KB blok · {n} blok",
                f"This table was computed with: {g(rpm)} RPM · {seek:.1f} ms seek · "
                f"{g(spt)} sectors/track · {blk} KB blocks · {n} blocks")
            + "</b></div>", unsafe_allow_html=True)
        st.markdown(L(
            "**60 000 nereden geliyor?** Bir dakika 60 saniyedir; milisaniye cinsinden "
            "60 × 1 000 = **60 000 ms**. Disk dakikada `RPM` tur attığı için bir turun süresi "
            "`60 000 ÷ RPM` milisaniyedir.",
            "**Where does 60 000 come from?** One minute is 60 seconds, so in milliseconds "
            "60 × 1 000 = **60 000 ms**. The disk makes `RPM` turns per minute, so one turn "
            "takes `60 000 ÷ RPM` milliseconds."))
        rows = [
            (L("1 dakika", "One minute"), "60 s × 1 000 ms/s", "60 000 ms",
             L("RPM dakikadaki tur sayısıdır; diğer süreler ms olduğu için dakikayı ms'ye çeviririz. "
               "Buradaki 1 000, bir saniyedeki milisaniye sayısıdır; track başına sektörle ilgisi yoktur, "
               "bu yüzden hiçbir ayarla değişmez.",
               "RPM counts turns per minute; the other times are in ms, so the minute is written in ms. "
               "This 1 000 is milliseconds per second, not sectors per track, so no setting changes it.")),
            (L("Bir tur", "One revolution"), f"60 000 ÷ {g(rpm)}", f"{rev:.2f} ms",
             L("Bir dakika, o dakikadaki tur sayısına bölünür: disk ne kadar hızlıysa tur o kadar kısa.",
               "The minute is shared by the turns made in it: the faster the disk, the shorter one turn.")),
            (L("Ortalama rotasyon", "Average rotation"),
             L(f"bir tur ÷ 2 = {rev:.2f} ÷ 2", f"one revolution ÷ 2 = {rev:.2f} ÷ 2"), f"{rot:.2f} ms",
             L("Aranan sektör bazen hemen gelir, bazen neredeyse tam tur sonra; ortalama yarım tur beklenir. "
               "Yalnızca Devir (RPM) değişince değişir: seek, sektör sayısı, blok boyutu ve blok sayısı "
               "tabağın dönüş hızını etkilemez (5 400 → 5.56 · 7 200 → 4.17 · 10 000 → 3.00 · "
               "15 000 → 2.00 ms).",
               "The wanted sector may arrive at once or almost a full turn later; on average half a turn. "
               "Only the spindle speed (RPM) changes it: seek, sectors per track, block size and block "
               "count do not change how fast the platter spins (5 400 → 5.56 · 7 200 → 4.17 · "
               "10 000 → 3.00 · 15 000 → 2.00 ms).")),
            (L("Bir sektör", "One sector"), L(f"{g(rev * 1000)} µs ÷ {g(spt)} sektör", f"{g(rev * 1000)} µs ÷ {g(spt)} sectors"),
             f"{sector_us:.2f} µs",
             L((f"Bir turda track'teki {g(spt)} sektörün hepsi kafanın altından geçer; tur süresi µs'ye "
                  f"çevrilip ({rev:.2f} ms = {g(rev * 1000)} µs) sektör sayısına bölünür."),
               (f"In one turn all {g(spt)} sectors of the track pass under the head; the turn in µs "
                  f"({rev:.2f} ms = {g(rev * 1000)} µs) is divided by the sector count."))),
            (L(f"Transfer ({blk} KB)", f"Transfer ({blk} KB)"), f"{sectors} × {sector_us:.2f} µs",
             f"{transfer * 1000:.1f} µs",
             L((f"{blk} KB = {g(blk * 1024)} bayt ÷ 512 bayt = {sectors} sektör; kafa bunları art arda "
                  f"okur. ms olarak {transfer:.3f} ms."),
               (f"{blk} KB = {g(blk * 1024)} bytes ÷ 512 bytes = {sectors} sectors, read back to back. "
                  f"In ms: {transfer:.3f} ms."))),
            (L("Toplam (bir blok)", "Total (one block)"), f"{seek:.2f} + {rot:.2f} + {transfer:.2f}",
             f"{total:.2f} ms",
             L(f"Önce kafa track'e gider (seek), sonra sektörü bekler (rotasyon), sonra okur (transfer). "
               f"Transfer burada ms'ye çevrildi: {transfer * 1000:.1f} µs ≈ {transfer:.2f} ms.",
               f"The head moves to the track (seek), waits for the sector (rotation), then reads "
               f"(transfer). Transfer is converted to ms here: {transfer * 1000:.1f} µs ≈ {transfer:.2f} ms.")),
            (L(f"Sıralı {n} blok", f"Sequential {n} blocks"),
             f"{total:.2f} + ({n}−1) × {transfer:.3f}", f"{seq:.1f} ms",
             L(f"İlk blok tam bedeli öder ({total:.2f} ms). Kalan {n - 1} blok hemen arkasından gelir: "
               f"kafa zaten yerinde, yalnızca transfer ({transfer:.3f} ms) eklenir.",
               f"The first block pays the full cost ({total:.2f} ms). The other {n - 1} follow right "
               f"behind it: the head is already there, so only the transfer ({transfer:.3f} ms) is added.")
             if n > 1 else L("Tek blok: sıralı ve rastgele aynıdır, ikisi de bir tam okuma.",
                             "One block: sequential and random are the same, one full read.")),
            (L(f"Rastgele {n} blok", f"Random {n} blocks"), f"{n} × {total:.2f}", f"{rnd:.1f} ms",
             L(f"Bloklar diskin farklı yerlerinde: her biri yeniden seek ve rotasyon bekler, yani "
               f"her blok tam {total:.2f} ms öder. Sıralıdan {rnd / seq:.1f}× yavaş.",
               f"The blocks are scattered: each one pays seek and rotation again, i.e. the full "
               f"{total:.2f} ms. {rnd / seq:.1f}× slower than sequential.")),
        ]
        # which settings move each row, and the video-1 value of the same row
        r = access_times(**ACCESS_REF)
        ref_n = ACCESS_REF["n"]
        refs = ["60 000 ms", f"{r['rev']:.2f} ms", f"{r['rot']:.2f} ms", f"{r['sector_us']:.2f} µs",
                f"{r['transfer'] * 1000:.1f} µs", f"{r['total']:.2f} ms", f"{r['seq']:.1f} ms",
                f"{r['rnd']:.1f} ms"]
        ref_labels = ["video"] * 6 + [L(f"video ({ref_n} blok)", f"video ({ref_n} blocks)")] * 2
        above = L("yukarıdakiler + blok sayısı", "all above + number of blocks")
        deps = [L("sabit — hiçbir ayara bağlı değil", "constant — no setting"), "RPM", "RPM",
                L("RPM · sector/track", "RPM · sectors/track"),
                L("RPM · sector/track · blok boyutu", "RPM · sectors/track · block size"),
                L("seek · RPM · sector/track · blok boyutu", "seek · RPM · sectors/track · block size"),
                above, above]
        st.markdown(L(
            "Her satır yalnızca **bağlı olduğu** ayarlarla değişir: örneğin sector/track değişince "
            "bir turun süresi (RPM'e bağlı) aynı kalır, ama sektör, transfer ve toplam değişir. "
            "<span style='background:#FFF1D6;padding:1px 6px;border-radius:4px'>Sarı</span> "
            "sonuçlar video 1'deki referans diskten farklıdır.",
            "Each row changes only with the settings it **depends on**: e.g. changing sectors/track "
            "leaves one revolution (an RPM matter) unchanged, but changes the sector, transfer and "
            "total rows. <span style='background:#FFF1D6;padding:1px 6px;border-radius:4px'>"
            "Amber</span> results differ from the video-1 reference drive."),
            unsafe_allow_html=True)
        html = []
        for (k, formula, val, why), ref, ref_label, dep in zip(rows, refs, ref_labels, deps):
            diff = val != ref
            shown = (f"{val}<div style='font-size:.72rem;color:{MUTED};font-weight:400'>"
                     f"{ref_label}: {ref}</div>") if diff else val
            html.append(
                f"<tr style='border-top:1px solid #E2E8F0'>"
                f"<td style='padding:5px 8px;font-size:.86rem;vertical-align:top'>{k}</td>"
                f"<td style='padding:5px 8px;font-family:Consolas,monospace;font-size:.86rem;"
                f"white-space:nowrap'>{formula}</td>"
                f"<td style='padding:5px 8px;font-weight:700;white-space:nowrap;"
                f"background:{'#FFF1D6' if diff else 'transparent'}'>{shown}</td>"
                f"<td style='padding:5px 8px;color:{ACCENT};font-size:.78rem'>{dep}</td>"
                f"<td style='padding:5px 8px;color:{MUTED};font-size:.82rem'>{why}</td></tr>")
        th = "<th style='text-align:left;padding:4px 8px;font-size:.78rem;color:#64748B'>"
        st.markdown("<table style='width:100%;border-collapse:collapse'><tr>"
                    + th + L("adım", "step") + "</th>" + th + L("formül", "formula") + "</th>"
                    + th + L("sonuç", "result") + "</th>" + th + L("bağlı olduğu", "depends on")
                    + "</th>" + th + L("neden", "why") + "</th></tr>" + "".join(html) + "</table>",
                    unsafe_allow_html=True)
        raw = seek + rot + transfer
        st.caption(L(
            f"Birimler: seek, rotasyon ve toplam ms; sektör ve transfer çok küçük olduğu için µs "
            f"(1 ms = 1 000 µs). Toplam, slayttaki gibi 2 ondalığa yuvarlanmış bileşenlerin "
            f"toplamıdır: {seek:.2f} + {rot:.2f} + {transfer:.2f} = {total:.2f} ms "
            f"(yuvarlamadan {raw:.3f} ms).",
            f"Units: seek, rotation and the total are in ms; sector and transfer are tiny, so they "
            f"are in µs (1 ms = 1 000 µs). As on the slide, the total adds the components rounded "
            f"to 2 decimals: {seek:.2f} + {rot:.2f} + {transfer:.2f} = {total:.2f} ms "
            f"({raw:.3f} ms unrounded)."))
        st.caption(L(
            "Varsayımlar: sıralı okumada bloklar aynı track üzerinde art arda durur (track/cylinder "
            "geçişi yok); rastgele okumada her blok ortalama bir seek ve yarım tur bekler. "
            "1 KB = 1 024 bayt, sector = 512 bayt.",
            "Assumptions: in the sequential case the blocks sit back-to-back on one track (no "
            "track or cylinder switch); in the random case every block pays an average seek and "
            "half a turn. 1 KB = 1 024 bytes, sector = 512 bytes."))
        if n * sectors > spt:
            tracks = -(-n * sectors // spt)
            st.warning((L(
                f"Dikkat: {n} blok × {sectors} sektör = {g(n * sectors)} sektör, bir track'teki "
                f"{g(spt)} sektöre sığmaz; gerçekte bloklar {tracks} track'e yayılır ve her track "
                f"geçişi küçük bir ek gecikme getirir. Sıralı sonuç bu geçişleri saymaz, yani "
                f"gerçekte biraz daha uzundur.",
                f"Note: {n} blocks × {sectors} sectors = {g(n * sectors)} sectors do not fit in the "
                f"{g(spt)} sectors of one track; in reality they span {tracks} tracks and each track "
                f"switch adds a small delay. The sequential result ignores these switches, so the "
                f"real time is a little longer.")))
        if (rpm, round(seek, 1), spt, blk, n) == tuple(ACCESS_REF.values()):
            st.caption(L("Video 1 ve slayt 1–2 ile aynı referans: 7 200 RPM, 9 ms seek, "
                         "1 000 sector/track, 4 KB blok, 16 blok → 13.24 ms, 14.2 ms ve 211.8 ms.",
                         "Same reference as video 1 and slides 1–2: 7 200 RPM, 9 ms seek, "
                         "1 000 sectors/track, 4 KB blocks, 16 blocks → 13.24 ms, 14.2 ms and 211.8 ms."))
        else:
            st.caption(L(
                f"Video 1'den farklı ayarlar ({rpm:,} RPM · {seek:.1f} ms seek · {spt:,} sector/track · "
                f"{blk} KB · {n} blok) — bu yüzden sayılar videodakiyle aynı değil. Referansa dönmek "
                f"için 7 200 RPM · 9 ms · 1 000 · 4 KB · 16 seçin.",
                f"Different from video 1 ({rpm:,} RPM · {seek:.1f} ms seek · {spt:,} sectors/track · "
                f"{blk} KB · {n} blocks) — so the numbers differ from the clip. Choose 7 200 RPM · "
                f"9 ms · 1 000 · 4 KB · 16 to return to the reference.").replace(",", " "))
        r16 = access_times(**ACCESS_REF)["rnd"]
        st.info(L(
            f"📌 Video 1 notu: anlatımda dağınık 16 blok için bir yerde \"212 ms\", bir yerde "
            f"\"211 ms\" denir. Doğru değer 16 × 13.24 = {r16:.1f} ms, yani yuvarlanınca "
            f"{r16:.0f} ms'dir.",
            f"📌 Note on video 1: the narration says \"212 ms\" in one place and \"211 ms\" in "
            f"another for the 16 scattered blocks. The exact value is 16 × 13.24 = {r16:.1f} ms, "
            f"i.e. {r16:.0f} ms when rounded."))


def demo_starvation(key="w11_starve"):
    import random as _rnd

    st.markdown(L(
        "Kafa 50'de, **90'daki istek** bekliyor. Araya 40–60 arasında yeni istekler geliyor. "
        "SSTF her adımda en yakını seçtiği için 90 sıraya hiç gelmiyor.",
        "The head is at 50 and a request at **90** is waiting while new requests keep arriving "
        "between 40 and 60. SSTF always picks the nearest one, so 90 never gets its turn."))

    c1, c2 = st.columns([1, 2])
    n = c1.slider(L("Araya giren yeni istek", "New requests in between"), 4, 16, 10,
                  key=f"{key}_n")
    endless = c2.toggle(L("İstekler hiç bitmesin (açık uçlu akış)",
                          "Arrivals never stop (open-ended stream)"), key=f"{key}_end")

    rnd = _rnd.Random(7)
    near = [rnd.randint(42, 58) for _ in range(n)]
    q = near + [90]

    sstf_path, sstf_d, sstf_total, _ = policy_moves(50, q, "SSTF")
    look_path, look_d, look_total, _ = policy_moves(50, q, "LOOK")

    left, right = st.columns(2)
    with left:
        st.markdown(f"**SSTF** — {L('90 en sona kalıyor', '90 ends up last')}")
        st.markdown(_svg_schedule(sstf_path, sstf_d, set(), q, 50), unsafe_allow_html=True)
        st.caption(f"{L('Servis sırası', 'Service order')}: "
                   f"{' → '.join(map(str, sstf_path))} · "
                   f"{L('toplam', 'total')} {sstf_total}")
    with right:
        st.markdown(f"**LOOK** — {L('90 yolda servis ediliyor', '90 is served on the way')}")
        st.markdown(_svg_schedule(look_path, look_d, set(), q, 50), unsafe_allow_html=True)
        st.caption(f"{L('Servis sırası', 'Service order')}: "
                   f"{' → '.join(map(str, look_path))} · "
                   f"{L('toplam', 'total')} {look_total}")

    pos90 = sstf_path.index(90) + 1
    m = st.columns(3)
    m[0].metric(L("SSTF'te 90 kaçıncı sırada?", "When does SSTF serve 90?"),
                f"{pos90}. / {len(sstf_path)}")
    m[1].metric(L("90'dan önce servis edilen", "Served before 90"), f"{pos90 - 2}")
    m[2].metric(L("LOOK'ta 90 kaçıncı sırada?", "When does LOOK serve 90?"),
                f"{look_path.index(90) + 1}. / {len(look_path)}")

    if endless:
        st.error(L(
            "Akış bitmezse SSTF 90'ı **hiç** servis etmez: her yeni yakın istek onu bir kez daha "
            "erteler. Bu, CPU zamanlamadaki SJF starvation'ının disk karşılığıdır.",
            "If the stream never ends, SSTF **never** serves 90: every new nearby request pushes "
            "it back again. This is the disk counterpart of SJF starvation in CPU scheduling."))
    else:
        st.info(L(
            f"Akış bitince SSTF 90'ı yine de servis eder ({pos90}. sırada) — yani **sabit ve sonlu** "
            f"bir kuyrukta starvation oluşmaz, yalnızca bekleme uzar. Starvation için sürekli gelen "
            f"istek gerekir.",
            f"Once the stream stops, SSTF does serve 90 (position {pos90}) — with a **fixed, finite** "
            f"queue there is no starvation, only a long wait. Starvation needs a continuous stream."))
    st.caption(L("SJF kısa işleri, SSTF yakın istekleri öne alır; ikisinde de uzaktaki iş/istek "
                 "sürekli ertelenebilir.",
                 "SJF favours short jobs, SSTF favours nearby requests; in both, the far one can be "
                 "postponed indefinitely."))


# ------------------------------------------------------------------ 2 scheduling
SCHED_REF = dict(queue=[98, 183, 37, 122, 14, 124], head=53,
                 totals={"FCFS": 579, "SSTF": 208, "SCAN": 331, "LOOK": 299,
                         "C-SCAN": 382, "C-LOOK": 322})


def parse_queue(text, with_rejected=False):
    """Track numbers 0–199 separated by commas, semicolons or spaces."""
    out, bad = [], []
    for tok in text.replace(";", ",").replace(" ", ",").split(","):
        tok = tok.strip()
        if not tok:
            continue
        if tok.isdigit() and 0 <= int(tok) <= 199:
            out.append(int(tok))
        else:
            bad.append(tok)
    return (out, bad) if with_rejected else out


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
        rest = sorted([r for r in q if r < head])
        if not rest:                     # nothing below the head: sweep to the edge and stop
            return [head] + up + [199], set()
        # path index of 199 is len(up) + 1, so the return jump 199 → 0 starts there
        return [head] + up + [199, 0] + rest, {len(up) + 1}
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


def policy_why(policy, head, q):
    """(tr, en) sentence explaining the visiting order for this queue and head."""
    up = sorted(r for r in q if r >= head)
    down = sorted((r for r in q if r < head), reverse=True)
    low = sorted(r for r in q if r < head)
    j = lambda xs: ", ".join(map(str, xs)) or "—"
    first = min(q, key=lambda r: (abs(r - head), r))
    if policy in ("C-SCAN", "C-LOOK") and not low:
        end = "199'a kadar gider" if policy == "C-SCAN" else "son istekte durur"
        end_en = "goes on to 199" if policy == "C-SCAN" else "stops at the last request"
        return (f"Kafanın konumundan küçük track'te istek yok; yukarı yönde {j(up)} karşılanır ve "
                f"{end}. Atlama gerekmez.",
                f"No request on a lower track than the head; it serves {j(up)} on the way up and {end_en}. "
                f"No jump is needed.")
    return {
        "FCFS": (f"İstekler geliş sırasıyla ({j(q)}) karşılanır; konum hiç dikkate alınmaz, bu yüzden "
                 f"kafa ileri geri gidip gelir.",
                 f"Requests are served in arrival order ({j(q)}); position is ignored, so the head "
                 f"swings back and forth."),
        "SSTF": (f"Her adımda kafaya en yakın istek seçilir: {head}'ten en yakını {first} "
                 f"(|{first} − {head}| = {abs(first - head)}). Toplam küçüktür ama uzaktaki istekler "
                 f"bekleyebilir (starvation).",
                 f"Each step picks the request closest to the head: from {head} the closest is {first} "
                 f"(|{first} − {head}| = {abs(first - head)}). Small total, but far requests may "
                 f"starve."),
        "SCAN": (f"Önce yukarı: {j(up)}, istek olmasa da kenara (199) kadar gider, sonra döner: "
                 f"{j(down)}.",
                 f"Up first: {j(up)}, all the way to the edge (199) even with no request there, then "
                 f"back down: {j(down)}."),
        "LOOK": (f"SCAN gibi ama kenara gitmez: yukarıda son istek {up[-1] if up else head} olduğu için "
                 f"orada döner. Yukarı {j(up)}, aşağı {j(down)}.",
                 f"Like SCAN but it does not go to the edge: it turns at the last request above, "
                 f"{up[-1] if up else head}. Up {j(up)}, down {j(down)}."),
        "C-SCAN": (f"Yalnızca yukarı yönde hizmet verir: {j(up)}, 199'a gider, 0'a atlar (atlama da "
                   f"toplamda sayılır) ve yine yukarı: {j(low)}.",
                   f"Serves only on the way up: {j(up)}, goes to 199, jumps to 0 (the jump counts "
                   f"in the total) and goes up again: {j(low)}."),
        "C-LOOK": (f"C-SCAN gibi tek yön, ama kenara gitmez: son istekten ({up[-1] if up else head}) "
                   f"en küçük isteğe ({low[0] if low else '—'}) atlar, sonra yukarı: {j(low)}.",
                   f"One direction like C-SCAN, but no trip to the edge: it jumps from the last "
                   f"request ({up[-1] if up else head}) to the lowest one ({low[0] if low else '—'}), "
                   f"then goes up: {j(low)}."),
    }[policy]


def demo_scheduling(key="w11_sched"):
    c1, c2 = st.columns([3, 1])
    text = c1.text_input(L("İstek kuyruğu (0–199, virgülle)", "Request queue (0–199, comma)"),
                         "98, 183, 37, 122, 14, 124", key=f"{key}_q")
    head = c2.slider(L("Kafa", "Head"), 0, 199, 53, key=f"{key}_h")
    q, rejected = parse_queue(text, with_rejected=True)
    if rejected:
        st.warning(L(f"Yok sayılan değerler (0–199 arası tam sayı olmalı): {', '.join(rejected)}",
                     f"Ignored values (must be whole numbers 0–199): {', '.join(rejected)}"))
    if not q:
        st.info(L("En az bir istek girin.", "Enter at least one request."))
        return
    st.caption(L("Disk 0–199 arası 200 track'tir. SCAN, LOOK, C-SCAN ve C-LOOK önce büyüyen "
                 "track yönünde (199'a doğru) gider. C-SCAN ve C-LOOK'taki geri dönüş atlaması "
                 "(kırmızı kesikli çizgi) toplama dahildir.",
                 "The disk has 200 tracks, 0–199. SCAN, LOOK, C-SCAN and C-LOOK first move toward "
                 "higher tracks (toward 199). The return jump of C-SCAN and C-LOOK (red dashed "
                 "line) is included in the total."))

    names = ["FCFS", "SSTF", "SCAN", "LOOK", "C-SCAN", "C-LOOK"]
    chosen = st.radio(L("Politika", "Policy"), names, horizontal=True, key=f"{key}_p")
    path, deltas, total, jumps = policy_moves(head, q, chosen)

    left, right = st.columns([3, 2])
    with left:
        st.markdown(_svg_schedule(path, deltas, jumps, q, head), unsafe_allow_html=True)
    with right:
        st.metric(L("Toplam kafa hareketi", "Total head movement"), f"{total} track")
        rows, cum = [], 0
        c_from, c_move, c_total = (L("nereden → nereye", "from → to"), L("hareket", "move"),
                                   L("toplam", "total"))
        for i, ((a, b), d) in enumerate(zip(zip(path[:-1], path[1:]), deltas)):
            cum += d
            rows.append({"#": i + 1, c_from: f"{a} → {b}",
                         c_move: (L("atlama ", "jump ") if i in jumps else "") + f"|{b} − {a}| = {d}",
                         c_total: cum})
        st.dataframe(rows, hide_index=True, height=280, width="stretch")
    st.markdown(f"**{L('Bu sıra neden?', 'Why this order?')}** "
                + note(*policy_why(chosen, head, q)), unsafe_allow_html=True)

    totals = {p: policy_moves(head, q, p)[2] for p in names}
    best = min(totals.values())
    st.markdown("**" + L("Aynı kuyruk, altı politika", "Same queue, six policies") + "**")
    st.markdown("".join(
        _bar(p, "", f"{v} track", v / max(totals.values()), GREEN if v == best else ACCENT)
        for p, v in totals.items()), unsafe_allow_html=True)
    with st.expander("🧮 " + L("Toplamlar nasıl hesaplandı? Adım adım",
                              "How were the totals computed? Step by step")):
        st.markdown(L("Her adımda kafanın gittiği mesafe |hedef − konum| olarak eklenir.",
                      "Each step adds the distance the head travels, |target − position|."))
        for p in names:
            pth, dl, tot, jp = policy_moves(head, q, p)
            st.markdown(
                f"**{p}** · `{' → '.join(map(str, pth))}`  \n"
                f"`{' + '.join(str(d) for d in dl)} = {tot}`"
                + (L(" (kırmızı atlama dahil)", " (jump included)") if jp else ""))
    summary = " · ".join(f"{p} {v}" for p, v in totals.items())
    if q == SCHED_REF["queue"] and head == SCHED_REF["head"]:
        st.caption(L(f"Video 2 ve slayt 4 ile aynı kuyruk ve kafa: {summary}.",
                     f"Same queue and head as video 2 and slide 4: {summary}."))
    else:
        st.caption(L(f"Bu kuyruk için toplamlar: {summary}. Video 2'deki referans (kafa 53, "
                     f"98, 183, 37, 122, 14, 124) farklı olduğu için sayılar da farklıdır.",
                     f"Totals for this queue: {summary}. They differ from video 2, which uses "
                     f"head 53 and 98, 183, 37, 122, 14, 124."))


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


FLASH_PAGES = 64                      # 64 × 4 KB pages = one 256 KB erase block
FLASH_LBAS = [7, 8, 9, 10]


def flash_new():
    """Four logical blocks (LBA 7–10) already hold data in pages 0–3."""
    pages = ["valid"] * len(FLASH_LBAS) + ["free"] * (FLASH_PAGES - len(FLASH_LBAS))
    return dict(pages=pages, map={lba: i for i, lba in enumerate(FLASH_LBAS)},
                host=0, writes=0, copies=0, erases=0)


def flash_write(f, lba):
    """Out-of-place update. Returns False (and changes nothing) when no free page is left."""
    i = next((n for n, s in enumerate(f["pages"]) if s == "free"), None)
    if i is None:
        return False
    old = f["map"].get(lba)
    if old is not None:
        f["pages"][old] = "invalid"          # the old copy becomes dead, it is not overwritten
    f["pages"][i] = "valid"
    f["map"][lba] = i
    f["host"] += 1
    f["writes"] += 1
    return True


def flash_gc(f):
    """Copy the live pages to the front of a freshly erased block, keep the LBA→page map."""
    order = sorted(f["map"].items(), key=lambda kv: kv[1])     # live pages in physical order
    f["copies"] += len(order)
    f["writes"] += len(order)
    f["erases"] += 1
    f["pages"] = ["valid"] * len(order) + ["free"] * (FLASH_PAGES - len(order))
    f["map"] = {lba: n for n, (lba, _old) in enumerate(order)}


def demo_flash(key="w11_flash"):
    state_key = f"{key}_state"
    if state_key not in st.session_state:
        st.session_state[state_key] = flash_new()
    f = st.session_state[state_key]

    c1, c2, c3, c4 = st.columns([1, 1, 1.4, 0.8])
    lba = c1.selectbox(L("Mantıksal blok (LBA)", "Logical block (LBA)"), FLASH_LBAS,
                       key=f"{key}_lba")
    if c2.button(L("4 KB yaz", "Write 4 KB"), width="stretch", key=f"{key}_w"):
        if not flash_write(f, lba):
            st.warning(L("Blokta boş sayfa kalmadı — önce çöp toplamayı (GC) çalıştırın. "
                         "Yazma yapılmadı, eski veri korunuyor.",
                         "No free page left in the block — run garbage collection first. "
                         "Nothing was written; the old data is kept."))
    if c3.button(L("Çöp toplama (GC)", "Run garbage collection"), width="stretch",
                 key=f"{key}_gc"):
        flash_gc(f)
    if c4.button(L("Sıfırla", "Reset"), width="stretch", key=f"{key}_reset"):
        st.session_state[state_key] = f = flash_new()

    st.markdown(_grid(f["pages"]), unsafe_allow_html=True)
    where = " · ".join(f"LBA {k} → {L('sayfa', 'page')} {v}" for k, v in sorted(f["map"].items()))
    st.caption(L("mavi = geçerli · kırmızı = ölü (invalid) · beyaz = boş", "blue = valid · "
                 "red = dead (invalid) · white = free") + f" — FTL: {where}")

    valid = sum(1 for s in f["pages"] if s == "valid")
    dead = sum(1 for s in f["pages"] if s == "invalid")
    used = FLASH_PAGES - sum(1 for s in f["pages"] if s == "free")
    m = st.columns(6)
    m[0].metric(L("Host yazmaları", "Host writes"), f["host"])
    m[1].metric(L("GC kopyaları", "GC copies"), f["copies"])
    m[2].metric(L("Flash sayfa yazmaları", "Flash page writes"), f["writes"])
    m[3].metric(L("Geçerli / ölü", "Valid / dead"), f"{valid} / {dead}")
    m[4].metric(L("Doluluk · silme", "Used · erases"), f"{used}/{FLASH_PAGES} · {f['erases']}")
    m[5].metric(L("Yazma büyütmesi", "Write amplification"),
                f"{f['writes'] / f['host']:.2f}×" if f["host"] else "—")
    if f["host"]:
        st.caption(L(
            f"WA = flash sayfa yazmaları ÷ host yazmaları = ({f['host']} + {f['copies']} GC kopyası) "
            f"÷ {f['host']} = {f['writes'] / f['host']:.2f}",
            f"WA = flash page writes ÷ host writes = ({f['host']} + {f['copies']} GC copies) "
            f"÷ {f['host']} = {f['writes'] / f['host']:.2f}"))

    st.caption(L(
        f"Host yazmaları: sizin bastığınız yazmalar. GC kopyaları: çöp toplamanın taşıdığı canlı "
        f"sayfalar. Flash sayfa yazmaları = ikisinin toplamı ({f['host']} + {f['copies']} = "
        f"{f['writes']}). Geçerli = şu an bir LBA'ya ait sayfalar; ölü = üzerine yeni sürüm "
        f"yazılmış eski sayfalar. Doluluk = geçerli + ölü = {valid} + {dead} = {used} / {FLASH_PAGES}.",
        f"Host writes: the writes you pressed. GC copies: live pages moved by garbage collection. "
        f"Flash page writes = both together ({f['host']} + {f['copies']} = {f['writes']}). Valid = "
        f"pages that currently belong to an LBA; dead = old pages replaced by a newer version. "
        f"Used = valid + dead = {valid} + {dead} = {used} / {FLASH_PAGES}."))

    live, k = len(FLASH_LBAS), 10
    room = FLASH_PAGES - live
    st.markdown(L(
        f"**Deney:** aynı LBA'ya {k} kez yazın, sonra *GC*'ye basın. Her yazma eski sayfayı ölü "
        f"bırakır (yerinde güncelleme yok). GC canlı {live} sayfayı yeni silinmiş bloğa kopyalar; "
        f"host {k} sayfa istedi ama flash'a {k} + {live} = {k + live} sayfa yazıldı → "
        f"WA = {k + live} ÷ {k} = {(k + live) / k:.2f}. Blokta {FLASH_PAGES} sayfa var ve {live}'ü "
        f"başta dolu, bu yüzden {room} yazmadan sonra blok dolar ve GC çalışmadan yazma yapılamaz.",
        f"**Try it:** write the same LBA {k} times, then press *GC*. Every write leaves the old "
        f"page dead (no in-place update). GC copies the {live} live pages into a freshly erased "
        f"block; the host asked for {k} pages but flash wrote {k} + {live} = {k + live} → "
        f"WA = {k + live} ÷ {k} = {(k + live) / k:.2f}. The block has {FLASH_PAGES} pages and "
        f"{live} are in use at the start, so after {room} writes it is full and nothing can be "
        f"written until GC runs."))
    st.caption(L(f"Video 3 ile aynı parametreler: 4 KB sayfa, {FLASH_PAGES} sayfa = "
                 f"{FLASH_PAGES * 4} KB blok. Basitleştirme: tek blok kullanılır ve GC canlı sayfaları "
                 f"aynı bloğun silinmiş hâline taşır; gerçek SSD'de canlı sayfalar başka bir boş "
                 f"bloğa kopyalanır.",
                 f"Same parameters as video 3: 4 KB pages, {FLASH_PAGES} pages = {FLASH_PAGES * 4} KB "
                 f"block. Simplified: one block, and GC moves live pages into the same block after "
                 f"erasing it; a real SSD copies them to another free block."))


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


def xor_bits(*blocks):
    """Column-wise XOR of equal-length bit lists ('0'/'1')."""
    return [str(sum(int(b[i]) for b in blocks) % 2) for i in range(len(blocks[0]))]


def demo_raid(key="w11_raid"):
    st.markdown(L("Bir RAID 5 şeridi: üç veri bloğu (disk 0–2) ve bir parite bloğu (disk 3). "
                  "Dört bitlik bloklar; parite XOR'un kendisidir.",
                  "One RAID 5 stripe: three data blocks (disks 0–2) and one parity block (disk 3). "
                  "Four-bit blocks; parity is just XOR."))
    c1, c2, c3 = st.columns(3)
    raw = [c1.text_input("A1 (disk 0)", "1011", key=f"{key}_a"),
           c2.text_input("A2 (disk 1)", "0110", key=f"{key}_b"),
           c3.text_input("A3 (disk 2)", "1001", key=f"{key}_c")]
    blocks = [[ch for ch in r if ch in "01"] for r in raw]
    if any(len(r.strip()) != len(b) for r, b in zip(raw, blocks)):
        st.warning(L("Yalnızca 0 ve 1 kullanın; diğer karakterler yok sayıldı.",
                     "Use only 0 and 1; other characters were ignored."))
    if len({len(b) for b in blocks}) != 1 or not blocks[0]:
        st.warning(L("Üç blok da aynı uzunlukta 0/1 dizisi olmalı.",
                     "All three blocks must be 0/1 strings of the same length."))
        return
    a, b, cc = blocks
    p = xor_bits(a, b, cc)
    names = ["A1", "A2", "A3", "P1"]
    colours = [ACCENT, GREEN, PURPLE, AMBER]
    disks = [a, b, cc, p]
    st.markdown(_bits_html([("A1 · disk 0", a, ACCENT), ("A2 · disk 1", b, GREEN),
                            ("A3 · disk 2", cc, PURPLE), ("P1 = A1⊕A2⊕A3 · disk 3", p, AMBER)]),
                unsafe_allow_html=True)
    ones = [sum(int(d[i]) for d in disks) for i in range(len(p))]
    st.caption(L(f"Sütun başına 1 sayısı (P1 dahil): {', '.join(map(str, ones))} — hepsi çift; "
                 f"parite her sütunda 1'lerin sayısını çift yapar.",
                 f"Number of 1s per column (including P1): {', '.join(map(str, ones))} — all even; "
                 f"parity makes every column's count of 1s even."))

    options = ["none", 0, 1, 2, 3]
    label = {"none": L("Yok", "None")}
    label.update({i: L(f"Disk {i} öldü ({names[i]})", f"Disk {i} failed ({names[i]})")
                  for i in range(4)})
    kill = st.radio(L("Disk arızası", "Disk failure"), options, format_func=lambda o: label[o],
                    horizontal=True, key=f"{key}_kill")
    if kill != "none":
        rest = [i for i in range(4) if i != kill]
        rec = xor_bits(*[disks[i] for i in rest])
        rows = [(names[i], disks[i], colours[i]) for i in rest]
        rows.append((L(f"{names[kill]} (kurtarıldı)", f"{names[kill]} (rebuilt)"), rec, colours[kill]))
        st.markdown(_bits_html(rows), unsafe_allow_html=True)
        same = rec == disks[kill]
        st.caption(f"{names[kill]} = {' ⊕ '.join(names[i] for i in rest)} = **{''.join(rec)}**  "
                   f"({L('orijinal', 'original')}: {''.join(disks[kill])} "
                   f"{'✔' if same else '✘'})")
        st.caption(L("Kayıp blok, kalan üç bloğun XOR'udur — parite diski ölse bile aynı kural "
                     "işler. İki disk aynı anda ölürse RAID 5 kurtaramaz; bunun için RAID 6 gerekir.",
                     "The lost block is the XOR of the other three — the same rule works when the "
                     "parity disk dies. If two disks die at once RAID 5 cannot recover; that needs RAID 6."))
    st.caption(L("Buradaki şeritte üç veri bloğu var (dört disk). Video 4 aynı fikri üç diskle, "
                 "iki veri bloğuyla gösterir: P1 = A1 ⊕ A2, kurtarma A2 = P1 ⊕ A1 = 1101 ⊕ 1011 = 0110.",
                 "This stripe has three data blocks (four disks). Video 4 shows the same idea with "
                 "three disks and two data blocks: P1 = A1 ⊕ A2, rebuild A2 = P1 ⊕ A1 = 1101 ⊕ 1011 = 0110."))



# ------------------------------------------------------------------ 5 I/O
IO_ISSUE_US = 5        # CPU time to issue a command (interrupt mode)
DMA_SETUP_US = 10      # CPU time to program the DMA controller
IO_REF = dict(sectors=8, per=50, isr=5)   # video 5 scenario


def io_numbers(mode, sectors, per_sector, isr):
    """CPU overhead (µs) and useful-CPU share (%) during one block transfer of sectors × per_sector µs."""
    total = sectors * per_sector
    if mode == "poll":
        overhead = total                                   # the CPU spins for the whole transfer
    elif mode == "intr":
        overhead = IO_ISSUE_US + sectors * isr             # issue once, one ISR per sector
    else:
        overhead = DMA_SETUP_US + isr                      # set up once, one ISR at the end
    capped = min(overhead, total)
    return dict(total=total, overhead=capped, raw_overhead=overhead,
                util=(total - capped) / total * 100, saturated=overhead > total)


def io_segments(mode, sectors, per_sector, isr):
    """Timeline segments for the CPU row and the device row(s)."""
    n = io_numbers(mode, sectors, per_sector, isr)
    total = n["total"]
    dev = [(0, total, "dev")]
    if mode == "poll":
        return [(0, total, "wait")], dev, n
    if mode == "intr":
        segs, t = [(0, min(IO_ISSUE_US, total), "over")], IO_ISSUE_US
        work = max(0, per_sector - isr)
        for _ in range(sectors):
            if t >= total:
                break
            if work:
                segs.append((t, min(t + work, total), "useful"))
                t += work
            if t < total:
                segs.append((t, min(t + isr, total), "over"))
            t += isr
        return segs, dev, n
    end = max(DMA_SETUP_US, total - isr)
    segs = [(0, min(DMA_SETUP_US, total), "over")]
    if end > DMA_SETUP_US:
        segs.append((DMA_SETUP_US, end, "useful"))
    if end < total:
        segs.append((end, total, "over"))
    return segs, dev + [(min(DMA_SETUP_US, total), end, "dma")], n


def io_defs(sectors, per, isr):
    """Definition cards whose cost line follows the current sliders."""
    total = sectors * per
    i, d = (io_numbers(m, sectors, per, isr) for m in ("intr", "dma"))
    return {
        "poll": ("Yoklama", "Polling", [
            ("Nedir", "What",
             "CPU'nun cihazın durum register'ını sürekli okuyup 'hazır mı?' diye sorması.",
             "The CPU keeps reading the device status register, asking 'are you ready?'."),
            ("Neden", "Why",
             "En basit yöntem: ek donanım gerekmez, gecikme öngörülebilirdir. Çok hızlı cihazlarda "
             "(bekleme birkaç µs ise) mantıklıdır.",
             "The simplest method: no extra hardware, predictable latency. Reasonable for very "
             "fast devices (when the wait is a few µs)."),
            ("Nasıl", "How",
             "Döngü: durumu oku → hazır değilse tekrar oku → hazırsa veriyi kopyala → tekrar başa dön.",
             "Loop: read status → if not ready, read again → if ready, copy the data → repeat."),
            ("Maliyet", "Cost",
             f"Cihaz {total} µs meşgulse CPU {total} µs boyunca yoklama yapar: faydalı iş %0.",
             f"If the device is busy for {total} µs the CPU polls for {total} µs: 0 % useful work."),
        ]),
        "intr": ("Kesme", "Interrupt", [
            ("Nedir", "What",
             "Cihazın her sektör bitince CPU'ya bir sinyal (IRQ) göndermesi; CPU araya girip kısa bir "
             "handler (ISR) çalıştırır.",
             "The device raises a signal (IRQ) after each sector; the CPU interrupts itself, runs a "
             "short handler (ISR) and returns."),
            ("Neden", "Why",
             "CPU beklemez, bu sırada başka iş yapar. Yavaş ve seyrek olaylar için doğru seçimdir.",
             "The CPU does not wait; it does other work meanwhile. The right choice for slow or "
             "occasional events."),
            ("Nasıl", "How",
             f"CPU komutu verir ({IO_ISSUE_US} µs) → işine döner → cihaz IRQ üretir → bağlam kaydedilir "
             f"→ ISR çalışır ({isr} µs) → bağlam geri yüklenir.",
             f"CPU issues the command ({IO_ISSUE_US} µs) → returns to work → device raises IRQ → context "
             f"saved → ISR runs ({isr} µs) → context restored."),
            ("Maliyet", "Cost",
             f"{sectors} sektör × {isr} µs + {IO_ISSUE_US} µs komut = {i['raw_overhead']} µs; "
             f"faydalı iş ({total} − {i['overhead']}) ÷ {total} = %{i['util']:.0f}.",
             f"{sectors} sectors × {isr} µs + {IO_ISSUE_US} µs to issue = {i['raw_overhead']} µs; "
             f"useful work ({total} − {i['overhead']}) ÷ {total} = {i['util']:.0f} %."),
        ]),
        "dma": ("DMA", "Direct Memory Access", [
            ("Nedir", "What",
             "Cihaz ile bellek arasında veriyi CPU'ya kopyalatmadan taşıyan ayrı bir denetleyici.",
             "A separate controller that moves data between device and memory without the CPU "
             "copying it."),
            ("Neden", "Why",
             "Blok aktarımında CPU'yu serbest bırakır; her sektör için kesme yerine tek kesme ile bitirir.",
             "It frees the CPU for bulk transfers and finishes with a single interrupt instead of "
             "one per sector."),
            ("Nasıl", "How",
             "CPU adres + uzunluk + yön yazar → DMA taşır → bitince tek IRQ. CPU veriye hiç dokunmaz.",
             "CPU writes address + length + direction → DMA moves the data → one IRQ at the end. "
             "The CPU never touches the bytes."),
            ("Maliyet", "Cost",
             f"{DMA_SETUP_US} µs kurulum + {isr} µs ISR = {d['raw_overhead']} µs; faydalı iş "
             f"({total} − {d['overhead']}) ÷ {total} = %{d['util']:.0f}. Sektör sayısından bağımsızdır.",
             f"{DMA_SETUP_US} µs setup + {isr} µs ISR = {d['raw_overhead']} µs; useful work "
             f"({total} − {d['overhead']}) ÷ {total} = {d['util']:.0f} %. It does not grow with the "
             f"number of sectors."),
        ]),
    }


IO_MODES = ["poll", "intr", "dma"]
IO_NAMES = {"poll": "Polling", "intr": "Interrupts", "dma": "DMA"}


def demo_io(key="w11_io"):
    c1, c2, c3, c4 = st.columns(4)
    mode = c1.selectbox(L("Mekanizma", "Mechanism"), IO_MODES,
                        format_func=lambda m: IO_NAMES[m], key=f"{key}_m")
    sectors = c2.slider(L("Sektör sayısı", "Sectors"), 1, 16, 8, key=f"{key}_s")
    per = c3.slider(L("Sektör başına µs", "µs per sector"), 10, 100, 50, 5, key=f"{key}_p")
    isr = c4.slider(L("ISR maliyeti (µs)", "ISR cost (µs)"), 1, 20, 5, key=f"{key}_i")
    cpu, dev, n = io_segments(mode, sectors, per, isr)
    total = n["total"]

    if mode == "dma":
        rows = [("CPU", cpu), ("DMA", [s for s in dev if s[2] == "dma"]),
                (L("CİHAZ", "DEVICE"), [s for s in dev if s[2] == "dev"])]
    else:
        rows = [("CPU", cpu), (L("CİHAZ", "DEVICE"), dev)]
    st.markdown(_timeline(rows, total), unsafe_allow_html=True)
    st.caption(L("kırmızı = CPU yükü · mavi = faydalı iş · turuncu = bekleme · yeşil = cihaz · "
                 "mor = DMA aktarımı",
                 "red = CPU overhead · blue = useful work · amber = waiting · green = device · "
                 "purple = DMA transfer"))

    a, b, c = st.columns(3)
    a.metric(L(f"Blok süresi ({sectors} × {per} µs)", f"Block time ({sectors} × {per} µs)"),
             f"{total} µs")
    b.metric(L("CPU yükü", "CPU overhead"), f"{n['overhead']} µs")
    c.metric(L("Faydalı CPU", "Useful CPU"), f"{n['util']:.0f} %")
    if n["saturated"] and mode == "intr":
        st.warning(L(f"Bu ayarlarda kesme maliyeti ({n['raw_overhead']} µs) blok süresini "
                     f"({total} µs) aşıyor: CPU kesmelere yetişemez (interrupt storm). "
                     f"Bu durumda DMA daha iyidir.",
                     f"With these settings the interrupt cost ({n['raw_overhead']} µs) exceeds the "
                     f"block time ({total} µs): the CPU cannot keep up (an interrupt storm). "
                     f"DMA is better here."))
    elif n["saturated"]:
        st.warning(L(f"Aktarım çok kısa: DMA'nın sabit maliyeti ({n['raw_overhead']} µs) blok "
                     f"süresinden ({total} µs) uzun. Çok küçük aktarımlarda DMA kurmaya değmez.",
                     f"The transfer is very short: DMA's fixed cost ({n['raw_overhead']} µs) is "
                     f"longer than the block time ({total} µs). DMA does not pay off for tiny "
                     f"transfers."))

    st.markdown("**" + L("Aynı aktarım, üç mekanizma", "Same transfer, three mechanisms") + "**")
    allm = {m: io_numbers(m, sectors, per, isr) for m in IO_MODES}
    st.markdown("".join(
        _bar(IO_NAMES[m], "", f"{allm[m]['util']:.0f} % · {allm[m]['overhead']} µs",
             allm[m]["util"] / 100, GREEN if m == mode else ACCENT) for m in IO_MODES),
        unsafe_allow_html=True)
    st.caption(L("Çubuk = faydalı CPU payı; sağdaki sayı CPU yükü. Formül: faydalı = "
                 "(blok süresi − CPU yükü) ÷ blok süresi.",
                 "Bar = useful CPU share; the number on the right is the CPU overhead. Formula: "
                 "useful = (block time − CPU overhead) ÷ block time."))

    p_, i_, d_ = (allm[m] for m in IO_MODES)
    st.caption(L(
        f"CPU yükü nereden geliyor? Polling: CPU blok boyunca bekler = {p_['overhead']} µs. "
        f"Interrupt: {IO_ISSUE_US} µs komut + {sectors} sektör × {isr} µs ISR = {i_['raw_overhead']} µs. "
        f"DMA: {DMA_SETUP_US} µs kurulum + 1 × {isr} µs ISR = {d_['raw_overhead']} µs. "
        f"Komut ({IO_ISSUE_US} µs) ve DMA kurulumu ({DMA_SETUP_US} µs) sabit örnek değerlerdir; "
        f"diğer her şey kaydırıcılardan hesaplanır.",
        f"Where does the CPU overhead come from? Polling: the CPU waits for the whole block = "
        f"{p_['overhead']} µs. Interrupts: {IO_ISSUE_US} µs to issue + {sectors} sectors × {isr} µs ISR "
        f"= {i_['raw_overhead']} µs. DMA: {DMA_SETUP_US} µs setup + 1 × {isr} µs ISR = "
        f"{d_['raw_overhead']} µs. The issue ({IO_ISSUE_US} µs) and DMA setup ({DMA_SETUP_US} µs) "
        f"costs are fixed example values; everything else comes from the sliders."))

    def_card(*io_defs(sectors, per, isr)[mode])
    ref = {m: io_numbers(m, *IO_REF.values()) for m in IO_MODES}
    ref_txt = (f"{IO_REF['sectors']} × {IO_REF['per']} µs = {ref['poll']['total']} µs → "
               f"polling {ref['poll']['util']:.0f} %, interrupt {ref['intr']['util']:.0f} %, "
               f"DMA {ref['dma']['util']:.0f} %")
    pick = f"{IO_REF['sectors']} · {IO_REF['per']} · {IO_REF['isr']}"
    if (sectors, per, isr) == tuple(IO_REF.values()):
        st.caption(L(f"Video 5 ile aynı senaryo: {ref_txt}.", f"Same scenario as video 5: {ref_txt}."))
    else:
        st.caption(L(f"Video 5'ten farklı ayarlar ({sectors} sektör · {per} µs · ISR {isr} µs). "
                     f"Video: {ref_txt}. Videodaki sayılar için {pick} seçin.",
                     f"Different from video 5 ({sectors} sectors · {per} µs · ISR {isr} µs). "
                     f"Video: {ref_txt}. Choose {pick} for the numbers in the clip."))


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
    "LOOK": ("LOOK", "SCAN gibi süpürür ama diskin ucuna gitmez; son istekte döner.",
             "Sweeps like SCAN but turns at the last request instead of the disk edge."),
    "TRIM": ("TRIM", "OS'nin SSD'ye 'bu bloklar artık boş' demesi; GC ölü veriyi taşımaz.",
             "The OS tells the SSD which blocks are free, so GC does not copy dead data."),
    "Over-provisioning": ("Over-provisioning", "SSD'nin kullanıcıya göstermediği yedek boş alan; GC'ye nefes aldırır.",
                          "Spare space the SSD hides from the user so GC always has room to work."),
    "Wear levelling": ("Wear levelling", "Silme/yazmaları bloklara eşit dağıtarak SSD ömrünü uzatır.",
                       "Spreads program/erase cycles evenly across blocks to extend the drive's life."),
    "Striping": ("Striping", "Veriyi parçalara bölüp disklere sırayla dağıtmak; paralellik sağlar.",
                 "Splitting data into chunks spread across disks in turn; gives parallelism."),
    "Mirroring": ("Mirroring", "Aynı veriyi birden fazla diske yazmak; bir disk ölünce kopya devam eder.",
                  "Writing the same data to several disks; a copy survives a dead disk."),
    "MMIO": ("Memory-mapped I/O", "Cihaz register'ları CPU adres uzayında görünür; load/store ile erişilir.",
             "Device registers appear in the CPU address space and are reached with load/store."),
    "Spooling": ("Spooling", "Yavaş, tek kullanıcılı cihaz (yazıcı) için işleri kuyrukta bekletmek.",
                 "Queueing jobs for a slow, exclusive device such as a printer."),
    "Bootloader": ("Bootloader", "Firmware'den sonra çalışıp çekirdeği belleğe yükleyen program (ör. GRUB).",
                   "The program that runs after the firmware and loads the kernel (e.g. GRUB)."),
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
        "margin:2px 0 4px 8px'>" + ("TERMS" if en_only() else "TERİMLER · TERMS") + "</div>"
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
    with st.expander(f"🎬 {title} · {dur} — {L(*sub)}", expanded=expanded):
        _player(code, key, caption=title)


def render_video(code, key, label=None):
    stem, title, dur, sub = VIDEO_FILES[code]
    f = VIDEO_DIR / f"{stem}.mp4"
    caption = label or f"{title} · {dur} — {L(*sub)}"
    if not f.exists():
        st.info(L(f"Video bulunamadı: {f}", f"Video not found: {f}"))
        return
    if st.toggle(f"▶ {caption}", key=f"vid_{key}_{code}"):
        _player(code, key, caption=title)


def render_youtube(key, title, url, sub):
    if st.toggle(f"▶ {title}", key=f"yt_{key}"):
        st.video(url)
        st.caption(L(*sub) if isinstance(sub, tuple) else sub)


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
            ("Örnek", "Example", "LBA 12345 → C=12, H=3, S=60 (sektör 0'dan sayılır)",
             "LBA 12345 → C=12, H=3, S=60 (sectors counted from 0)"),
        ]),
}


CHS_REF = dict(lba=12345, heads=16, spt=63)      # slide 3 / video 1 legacy geometry


def _g(v):
    """Thousands with a space: 15000 → 15 000."""
    return f"{v:,.0f}".replace(",", " ")


def lba_to_chs(lba, heads, spt):
    """Cylinder, head and 0-based sector of a logical block address."""
    per_cyl = heads * spt
    c, rest = divmod(lba, per_cyl)
    h, s = divmod(rest, spt)
    return dict(c=c, h=h, s=s, per_cyl=per_cyl, rest=rest)


def disk_params(part, rpm=7200, spt=1000):
    """Parameter rows of a disk part; the timing rows follow the chosen RPM and sectors/track."""
    t = access_times(rpm, ACCESS_REF["seek"], spt, ACCESS_REF["blk"], 1)
    rev, rot, sec = t["rev"], t["rot"], t["sector_us"]
    tps = rpm / 60
    tps_s = f"{tps:.0f}" if tps == int(tps) else f"{tps:.1f}"
    turn = f"60 000 ÷ {_g(rpm)} = {rev:.2f} ms"
    half = (f"yarım tur = {rev:.2f} ÷ 2 = {rot:.2f} ms", f"half a turn = {rev:.2f} ÷ 2 = {rot:.2f} ms")
    x = lba_to_chs(**CHS_REF)
    dyn = {
        "Devir": (f"{_g(rpm)} RPM = saniyede {_g(rpm)} ÷ 60 = {tps_s} tur",
                  f"{_g(rpm)} RPM = {_g(rpm)} ÷ 60 = {tps_s} turns per second"),
        "Bir tur": (turn, turn),
        "Ortalama bekleme": half,
        "Sector / track": (f"{_g(spt)} (seçilen)", f"{_g(spt)} (selected)"),
        "Süre": (f"{_g(rev * 1000)} µs ÷ {_g(spt)} = {sec:.2f} µs",
                 f"{_g(rev * 1000)} µs ÷ {_g(spt)} = {sec:.2f} µs"),
        "Örnek": (f"LBA {_g(CHS_REF['lba'])} → C={x['c']}, H={x['h']}, S={x['s']} "
                  f"({CHS_REF['heads']} head × {CHS_REF['spt']} sector; sektör 0'dan sayılır)",
                  f"LBA {_g(CHS_REF['lba'])} → C={x['c']}, H={x['h']}, S={x['s']} "
                  f"({CHS_REF['heads']} heads × {CHS_REF['spt']} sectors; sectors counted from 0)"),
    }
    if part == "platter":
        dyn.pop("Devir")                # the platter card keeps the 5 400 – 15 000 RPM range
    return [(ltr, len_, *dyn[ltr]) if ltr in dyn else (ltr, len_, vtr, ven)
            for ltr, len_, vtr, ven in DISK_PARTS[part]["params"]]


def demo_chs(key="w11_chs"):
    c1, c2, c3 = st.columns(3)
    lba = c1.number_input("LBA", 0, 10_000_000, CHS_REF["lba"], key=f"{key}_lba")
    heads = c2.number_input(L("Head sayısı (H)", "Heads (H)"), 1, 255, CHS_REF["heads"], key=f"{key}_h")
    spt = c3.number_input(L("Track başına sektör (S)", "Sectors per track (S)"), 1, 255,
                          CHS_REF["spt"], key=f"{key}_s")
    x = lba_to_chs(int(lba), int(heads), int(spt))
    rows = [
        (L("Silindir başına sektör", "Sectors per cylinder"), f"{heads} × {spt}", _g(x["per_cyl"]),
         L("Bir silindirde her yüzeyden bir track vardır: H track × S sektör.",
           "A cylinder has one track per surface: H tracks × S sectors.")),
        (L("Silindir C", "Cylinder C"), f"{_g(lba)} ÷ {_g(x['per_cyl'])}", str(x["c"]),
         L(f"Kaç tam silindir dolduğu (tam sayı bölme); kalan {_g(x['rest'])} sektör son silindirde.",
           f"How many whole cylinders are full (integer division); {_g(x['rest'])} sectors remain "
           f"in the last one.")),
        (L("Head H", "Head H"), f"{_g(x['rest'])} ÷ {spt}", str(x["h"]),
         L("Kalan sektörlerle kaç tam track (yüzey) dolduğu.",
           "How many whole tracks (surfaces) the remainder fills.")),
        (L("Sektör S", "Sector S"), f"{_g(x['rest'])} mod {spt}", str(x["s"]),
         L(f"Son track'te kalan sektör; 0'dan sayılır. Klasik CHS 1'den saydığı için orada S={x['s'] + 1}.",
           f"What is left on the last track, counted from 0. Classic CHS counts from 1, so there "
           f"S={x['s'] + 1}.")),
    ]
    th = f"<th style='text-align:left;padding:4px 8px;font-size:.78rem;color:{MUTED}'>"
    st.markdown("<table style='width:100%;border-collapse:collapse'><tr>"
                + "".join(th + h + "</th>" for h in (L("adım", "step"), L("formül", "formula"),
                                                       L("sonuç", "result"), L("neden", "why")))
                + "</tr>" + "".join(
                    f"<tr style='border-top:1px solid #E2E8F0'><td style='padding:5px 8px'>{a}</td>"
                    f"<td style='padding:5px 8px;font-family:Consolas,monospace'>{b}</td>"
                    f"<td style='padding:5px 8px;font-weight:700'>{c}</td>"
                    f"<td style='padding:5px 8px;color:{MUTED};font-size:.84rem'>{d}</td></tr>"
                    for a, b, c, d in rows) + "</table>", unsafe_allow_html=True)
    back = (x["c"] * heads + x["h"]) * spt + x["s"]
    st.caption(L(f"Sağlama (geri hesap): (C × head sayısı + H) × S + sektör = ({x['c']} × {heads} + "
                 f"{x['h']}) × {spt} + {x['s']} = {_g(back)} = LBA ✔",
                 f"Check (reverse): (C × heads + H) × S + sector = ({x['c']} × {heads} + {x['h']}) × "
                 f"{spt} + {x['s']} = {_g(back)} = LBA ✔"))
    if (int(lba), int(heads), int(spt)) == tuple(CHS_REF.values()):
        st.caption(L("Slayt 3 ve video 1 ile aynı örnek.", "Same example as slide 3 and video 1."))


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
    labels = {k: f"{DISK_PARTS[k]['n']} · {DISK_PARTS[k]['en'] if en_only() else short[k]}" for k in opts}
    part = st.pills(L("Bir parçaya tıklayın", "Click a part"), opts,
                    format_func=lambda k: labels[k],
                    default=st.session_state.get(f"{key}_part", "platter"),
                    key=f"{key}_part")
    part = part or "platter"
    c1, c2 = st.columns(2)
    rpm = c1.selectbox(L("Devir", "Spindle speed"), [5400, 7200, 10000, 15000], index=1,
                       format_func=lambda v: f"{_g(v)} RPM", key=f"{key}_rpm")
    spt = c2.slider(L("Track başına sector", "Sectors per track"), 200, 4000, 1000, 100,
                    key=f"{key}_spt")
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
        st.caption(L(f"Süreler yukarıdaki ayarlardan hesaplanır ({_g(rpm)} RPM · {_g(spt)} sector/track). "
                     f"Seek, çap ve yoğunluk tipik örnek değerlerdir.",
                     f"Times are computed from the settings above ({_g(rpm)} RPM · {_g(spt)} "
                     f"sectors/track). Seek, diameter and density are typical example values."))
        param_table(disk_params(part, rpm, spt))


RAID_LEVELS = {
    "0": dict(
        n=2,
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
        n=2,
        what_tr="Aynalama: her blok dizideki her diske aynen yazılır (genellikle 2 disk).",
        what_en="Mirroring: every block is written to every disk in the set (usually 2).",
        why_tr="Bir disk ölürse diğeri aynen devam eder; okuma kopyalardan herhangi birinden yapılır. "
               "Bedeli: n disk olsa da kapasite tek disk kadardır (2 diskte yarısı).",
        why_en="If one disk dies another carries on; reads come from any copy. "
               "The cost: n disks give the capacity of one (half with 2 disks).",
        use_tr="Küçük ama kritik diskler: boot, veritabanı log'u, işletim sistemi.",
        use_en="Small but critical volumes: boot, database logs, the OS itself.",
        disks=[[("A1", "d"), ("A2", "d"), ("A3", "d")],
               [("A1", "m"), ("A2", "m"), ("A3", "m")]]),
    "5": dict(
        n=4,
        what_tr="Şeritleme + her satırda bir parite bloğu; parite diski satır satır değişir.",
        what_en="Striping plus one parity block per row; the parity rotates across disks.",
        why_tr="Tek disk kaybına dayanır, kapasitenin yalnızca 1/n'ini pariteye ayırır. "
               "Küçük yazma 4 I/O'ya çıkar.",
        why_en="Survives one disk while spending only 1/n of capacity on parity. "
               "A small write costs 4 I/Os.",
        use_tr="Genel amaçlı sunucu depolaması: dosya sunucusu, web sunucusu.",
        use_en="General-purpose server storage: file and web servers.",
        # 4 disks, 3 stripes (rows A, B, C); P1/P2/P3 are the parities of rows A/B/C
        disks=[[("A1", "d"), ("B1", "d"), ("C1", "d")],
               [("A2", "d"), ("B2", "d"), ("P3", "p")],
               [("A3", "d"), ("P2", "p"), ("C2", "d")],
               [("P1", "p"), ("B3", "d"), ("C3", "d")]]),
    "6": dict(
        n=4,
        what_tr="RAID 5 gibi şeritleme, ama her satırda iki bağımsız parite bloğu (P ve Q).",
        what_en="Striping like RAID 5, but with two independent parity blocks (P and Q) per row.",
        why_tr="Aynı anda iki disk kaybına dayanır; büyük disklerde uzun süren rebuild sırasında "
               "ikinci arızaya karşı koruma sağlar. Küçük yazma 6 I/O.",
        why_en="Survives two simultaneous disk failures, protecting the long rebuild of large "
               "disks against a second failure. A small write costs 6 I/Os.",
        use_tr="Büyük kapasiteli arşiv ve yedekleme dizileri.",
        use_en="Large archive and backup arrays.",
        disks=[[("A1", "d"), ("B1", "d"), ("Q3", "p")],
               [("A2", "d"), ("P2", "p"), ("C1", "d")],
               [("P1", "p"), ("Q2", "p"), ("C2", "d")],
               [("Q1", "p"), ("B2", "d"), ("P3", "p")]]),
    "10": dict(
        n=4,
        what_tr="Önce aynala, sonra şeritle: RAID 1 çiftleri üzerine RAID 0.",
        what_en="Mirror first, then stripe: RAID 0 on top of RAID 1 pairs.",
        why_tr="En iyi okuma performansı + disk kaybına dayanıklılık; kapasitenin yarısı gider.",
        why_en="Best read performance plus fault tolerance, at half the capacity.",
        use_tr="Veritabanı sunucuları, yüksek IOPS gereken kritik iş yükleri.",
        use_en="Database servers and critical high-IOPS workloads.",
        disks=[[("A1", "d"), ("A3", "d")], [("A1", "m"), ("A3", "m")],
               [("A2", "d"), ("A4", "d")], [("A2", "m"), ("A4", "m")]]),
}


RAID_MIN_DISKS = {"0": 2, "1": 2, "5": 3, "6": 4, "10": 4}


def raid_numbers(level, n, size_tb):
    """Capacity, failures survived and small-write penalty of one level with n disks of size_tb.
    Returns None (and the reason) when the level cannot be built with n disks."""
    if n < RAID_MIN_DISKS[level]:
        return None, (f"en az {RAID_MIN_DISKS[level]} disk", f"needs {RAID_MIN_DISKS[level]}+ disks")
    if level == "10" and n % 2:
        return None, ("çift sayıda disk", "needs an even number")
    data = {"0": n, "1": 1, "5": n - 1, "6": n - 2, "10": n // 2}[level]
    formula = {"0": (f"{n} ÷ {n}", f"{n} ÷ {n}"),
               "1": (f"1 ÷ {n}", f"1 ÷ {n}"),
               "5": (f"({n}−1) ÷ {n}", f"({n}−1) ÷ {n}"),
               "6": (f"({n}−2) ÷ {n}", f"({n}−2) ÷ {n}"),
               "10": (f"({n}÷2) ÷ {n}", f"({n}÷2) ÷ {n}")}[level]
    why = {"0": ("tüm diskler veri tutar, yedek yok", "every disk holds data, no redundancy"),
           "1": (f"{n} diskin hepsi aynı veriyi tutar → 1 disklik kapasite",
                 f"all {n} disks hold the same data → one disk of capacity"),
           "5": ("bir diskin kapasitesi pariteye gider", "one disk's worth goes to parity"),
           "6": ("iki diskin kapasitesi P ve Q paritesine gider", "two disks' worth go to P and Q parity"),
           "10": ("her blok iki kez yazılır → yarısı", "every block is stored twice → half")}[level]
    surv = {"0": ("0", "0"), "1": (str(n - 1), str(n - 1)), "5": ("1", "1"), "6": ("2", "2"),
            "10": (f"en az 1, en çok {n // 2} (her ayna çiftinden 1)",
                   f"at least 1, up to {n // 2} (one per mirror pair)")}[level]
    pen = {"0": 1, "1": n, "5": 4, "6": 6, "10": 2}[level]
    return dict(data=data, pct=data / n * 100, usable=data * size_tb, formula=formula, why=why,
                surv=surv, pen=pen), None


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

    c1, c2 = st.columns(2)
    n = c1.slider(L("Disk sayısı (n)", "Number of disks (n)"), 2, 8, 4, key=f"{key}_n")
    size = c2.selectbox(L("Disk boyutu", "Disk size"), [1, 2, 4, 8, 16], index=2,
                        format_func=lambda v: f"{v} TB", key=f"{key}_size")
    r, why_not = raid_numbers(lv, n, size)

    left, right = st.columns([3, 2])
    with left:
        _raid_diagram(lv)
        st.caption(L(f"Örnek yerleşim ({d['n']} disk). Sağdaki sayılar seçtiğiniz {n} disk için "
                     f"hesaplanır.",
                     f"Example layout ({d['n']} disks). The numbers on the right are computed for "
                     f"your {n} disks."))
        st.markdown(f"**{L('Ne yapar', 'What it does')}:** "
                    f"{note(d['what_tr'], d['what_en'])}", unsafe_allow_html=True)
    with right:
        if r is None:
            st.warning(L(f"RAID {lv} {n} diskle kurulamaz: {why_not[0]} gerekir.",
                         f"RAID {lv} cannot be built with {n} disks: it {why_not[1]}."))
        else:
            param_table([
                ("En az disk", "Minimum disks", str(RAID_MIN_DISKS[lv]), str(RAID_MIN_DISKS[lv])),
                ("Veri tutan disk", "Disks' worth of data",
                 f"{r['data']} ({r['why'][0]})", f"{r['data']} ({r['why'][1]})"),
                ("Kapasite oranı", "Capacity share",
                 f"{r['formula'][0]} = %{r['pct']:.0f}", f"{r['formula'][1]} = {r['pct']:.0f} %"),
                ("Kullanılabilir alan", "Usable space",
                 f"{r['data']} × {size} TB = {r['usable']} TB ({n} × {size} = {n * size} TB ham)",
                 f"{r['data']} × {size} TB = {r['usable']} TB (of {n * size} TB raw)"),
                ("Kaç disk kaybına dayanır", "Disk failures survived", *r["surv"]),
                ("Küçük yazma cezası (I/O)", "Small-write penalty (I/Os)", str(r["pen"]), str(r["pen"])),
            ])

    st.markdown(f"**{L('Neden var', 'Why it exists')}:** "
                f"{note(d['why_tr'], d['why_en'])}", unsafe_allow_html=True)
    st.markdown(f"**{L('Nerede kullanılır', 'Where it is used')}:** "
                f"{note(d['use_tr'], d['use_en'])}", unsafe_allow_html=True)

    st.markdown(L(
        f"**Seviyelerin karşılaştırması** — {n} disk × {size} TB",
        f"**Comparing the levels** — {n} disks × {size} TB"))
    td = "<td style='padding:5px 8px'>"
    rows = []
    for k in RAID_LEVELS:
        rk, no = raid_numbers(k, n, size)
        cells = ([f"{rk['formula'][1 if en_only() else 0]} = {rk['pct']:.0f} %", f"{rk['usable']} TB",
                  L(*rk["surv"]) if rk["surv"][0] != rk["surv"][1] else rk["surv"][0], str(rk["pen"])]
                 if rk else [f"— ({L(*no)})", "—", "—", "—"])
        rows.append(f"<tr style='background:{'#EEF3FF' if k == lv else 'transparent'}'>"
                    f"<td style='padding:5px 8px;font-weight:700'>RAID {k}</td>"
                    f"{td}{RAID_MIN_DISKS[k]}</td>" + "".join(f"{td}{c}</td>" for c in cells) + "</tr>")
    th = f"<th style='text-align:left;padding:4px 8px;font-size:.78rem;color:{MUTED}'>"
    st.markdown(
        f"<table style='width:100%;border-collapse:collapse;font-size:.9rem'><tr>"
        f"{th}{L('seviye', 'level')}</th>{th}{L('en az disk', 'min disks')}</th>"
        f"{th}{L('kapasite', 'capacity')}</th>{th}{L('kullanılabilir', 'usable')}</th>"
        f"{th}{L('dayanır', 'survives')}</th>"
        f"{th}{L('küçük yazma cezası', 'small-write penalty')}</th></tr>{''.join(rows)}</table>",
        unsafe_allow_html=True)
    st.caption(L(
        f"Kapasite = veri tutan disk ÷ toplam disk. Küçük yazma cezası: tek bir bloğu değiştirmek "
        f"için gereken disk I/O sayısı. RAID 0: 1 yazma. RAID 1: veri {n} diskin hepsine yazılır "
        f"({n}). RAID 10: veri bir ayna çiftine yazılır (2). RAID 5: eski veri + eski parite okunur, "
        f"yeni veri + yeni parite yazılır (2 + 2 = 4). RAID 6: iki parite olduğu için 3 + 3 = 6. "
        f"Ceza disk sayısına bağlı değildir (RAID 1 hariç).",
        f"Capacity = disks' worth of data ÷ total disks. Small-write penalty: disk I/Os needed to "
        f"change one block. RAID 0: one write. RAID 1: the data goes to all {n} disks ({n}). RAID 10: "
        f"it goes to one mirror pair (2). RAID 5 reads old data + old parity and writes new data + "
        f"new parity (2 + 2 = 4). RAID 6 has two parities, so 3 + 3 = 6. The penalty does not "
        f"depend on the disk count (except RAID 1)."))
    v5, v1 = raid_numbers("5", 3, size)[0], raid_numbers("1", 2, size)[0]
    st.caption(L(
        f"Video 4 ile karşılaştırma: video RAID 1'i 2 diskle anlatır (1 ÷ 2 = %{v1['pct']:.0f}, 1 disk "
        f"kaybına dayanır) ve RAID 5'i 3 diskle (2 ÷ 3 = %{v5['pct']:.0f}). Aynı sayıları görmek için "
        f"disk sayısını RAID 1'de 2'ye, RAID 5'te 3'e getirin. RAID 1'de n disk seçerseniz tüm "
        f"diskler aynı veriyi tuttuğu için kapasite 1 ÷ n olur.",
        f"Compared with video 4: the clip shows RAID 1 with 2 disks (1 ÷ 2 = {v1['pct']:.0f} %, survives "
        f"one failure) and RAID 5 with 3 disks (2 ÷ 3 = {v5['pct']:.0f} %). Set the disk count to 2 for "
        f"RAID 1 or 3 for RAID 5 to see the same numbers. With n disks in RAID 1 every disk holds the "
        f"same data, so the capacity is 1 ÷ n."))


def demo_raid_all(key="w11_raid"):
    demo_raid_levels(f"{key}_lv")
    st.divider()
    st.markdown("**" + L("Parite nasıl hesaplanır? Bit bit XOR",
                         "How is parity computed? Bit by bit with XOR") + "**")
    demo_raid(f"{key}_bits")


FSTEP_PAGES = 4        # one small erase block, so it fills after four writes


def flash_steps():
    """Out-of-place update of one logical address, then GC into a fresh block and erase."""
    F, V, I, E = "free", "valid", "invalid", "erased"
    s = []
    old = [("", F)] * FSTEP_PAGES
    new = [("", F)] * FSTEP_PAGES
    for k, val in enumerate((10, 20, 30, 40)):
        old = [(lab, I if st_ == V else st_) for lab, st_ in old]
        old[k] = (f"A={val}", V)
        s.append(dict(old=list(old), new=list(new), ftl=("X", k), host=k + 1, writes=k + 1, erases=0))
    s[0].update(tr="1 · İlk yazma: A = 10 boş sayfa X.P0'a yazılır.",
                en="1 · First write: A = 10 goes into free page X.P0.",
                note_tr="FTL, mantıksal adres 100'ü fiziksel sayfa X.P0'a eşler.",
                note_en="The FTL maps logical address 100 to physical page X.P0.")
    s[1].update(tr="2 · Güncelleme: A = 20, X.P0'ın üzerine yazılamaz → X.P1.",
                en="2 · Update: A = 20 cannot overwrite X.P0 → X.P1.",
                note_tr="Yeni değer boş sayfaya yazılır, FTL güncellenir, X.P0 invalid (ölü) olur. "
                        "Eski veri fiziksel olarak hâlâ oradadır.",
                note_en="The new value goes into a free page, the FTL is updated and X.P0 becomes "
                        "invalid (dead). The old data is still physically there.")
    s[2].update(tr="3 · Tekrar güncelleme: A = 30 → X.P2, X.P1 ölü.",
                en="3 · Update again: A = 30 → X.P2, X.P1 is dead.",
                note_tr="Her güncelleme bir sayfa daha tüketir; blok dolana kadar sorun görünmez.",
                note_en="Every update consumes another page; nothing looks wrong until the block fills.")
    s[3].update(tr=f"4 · Blok X doldu: 1 canlı, {FSTEP_PAGES - 1} ölü sayfa, boş sayfa yok.",
                en=f"4 · Block X is full: 1 live page, {FSTEP_PAGES - 1} dead, no free page.",
                note_tr="Bir sonraki güncellemeye yer yok. Blok silinmeden önce canlı sayfa başka "
                        "bir bloğa taşınmalı; yoksa silme onu da yok eder.",
                note_en="There is no room for the next update. Before the block can be erased the "
                        "live page must move elsewhere, or the erase would destroy it too.")
    gc_old = [(lab, I) for lab, _ in old]
    gc_new = [("A=40", V)] + [("", F)] * (FSTEP_PAGES - 1)
    s.append(dict(old=gc_old, new=gc_new, ftl=("Y", 0), host=4, writes=5, erases=0,
                  tr="5 · Garbage collection: canlı A = 40, boş blok Y'ye kopyalanır; FTL → Y.P0.",
                  en="5 · Garbage collection: the live A = 40 is copied into free block Y; FTL → Y.P0.",
                  note_tr="Bu kopya host'un istemediği bir yazmadır — write amplification buradan doğar: "
                          "4 host yazması, 5 flash yazması.",
                  note_en="The copy is a write the host never asked for — that is write amplification: "
                          "4 host writes, 5 flash writes."))
    s.append(dict(old=[("", E)] * FSTEP_PAGES, new=gc_new, ftl=("Y", 0), host=4, writes=5, erases=1,
                  tr="6 · Blok X silinir (erase): sayfaları yeniden kullanılabilir.",
                  en="6 · Block X is erased: its pages can be used again.",
                  note_tr="Silme blok düzeyindedir (~2 ms); tek sayfa silinemez. Aşınmayı dengelemek "
                          "için wear leveling, boş alanı bildirmek için TRIM vardır.",
                  note_en="Erase works on whole blocks (~2 ms); a single page cannot be erased. Wear "
                          "levelling balances the wear, TRIM tells the device what is free."))
    return s


def demo_flash_steps(key="w11_fsteps"):
    """Out-of-place write -> FTL -> invalid pages -> GC -> erase, one step at a time."""
    steps = flash_steps()
    st.session_state.setdefault(f"{key}_i", 0)
    i = min(st.session_state[f"{key}_i"], len(steps) - 1)
    s = steps[i]

    def row(name, pages, block):
        cells = []
        for n, (label, state) in enumerate(pages):
            bg = {"valid": "#2563EB", "invalid": "#E8A0AC", "free": "#FFFFFF",
                  "erased": "#DFE7F2"}[state]
            fg = "#FFFFFF" if state == "valid" else ("#7F1D1D" if state == "invalid" else "#94A3B8")
            ring = f"3px solid {AMBER}" if s["ftl"] == (block, n) else "1px solid #CBD5E1"
            cells.append(
                f"<div style='height:52px;border-radius:8px;background:{bg};border:{ring};"
                f"display:flex;flex-direction:column;align-items:center;justify-content:center;"
                f"color:{fg};font-size:.8rem'><b>{block}.P{n}</b>{label}</div>")
        return (f"<div style='font-size:.78rem;color:{MUTED};margin:6px 0 2px 0'>{name}</div>"
                f"<div style='display:grid;grid-template-columns:repeat({FSTEP_PAGES},1fr);gap:8px;"
                f"max-width:560px'>{''.join(cells)}</div>")

    st.markdown(row(L("Blok X (güncellenen)", "Block X (being updated)"), s["old"], "X")
                + row(L("Blok Y (boş, GC hedefi)", "Block Y (free, GC target)"), s["new"], "Y")
                + f"<div style='font-size:.78rem;color:{MUTED};margin-top:4px'>"
                + L("mavi = geçerli · kırmızı = ölü (invalid) · beyaz = boş · gri = silinmiş · "
                    "turuncu çerçeve = FTL'nin gösterdiği sayfa",
                    "blue = valid · red = dead (invalid) · white = free · grey = erased · "
                    "amber frame = the page the FTL points to") + "</div>",
                unsafe_allow_html=True)
    blk, page = s["ftl"]
    st.markdown(
        f"<div style='margin-top:8px;font-family:Consolas,monospace;font-size:.9rem;"
        f"color:#334155'>FTL · LBA 100 → {blk}.P{page}</div>", unsafe_allow_html=True)

    st.markdown(f"**{s['en'] if en_only() else s['tr']}**"
                + ("" if en_only() else f"  \n*{s['en']}*"))
    st.markdown(f"<div style='color:{MUTED};font-size:.9rem'>{note(s['note_tr'], s['note_en'])}</div>",
                unsafe_allow_html=True)

    c1, c2, c3, _ = st.columns([1, 1, 1, 3])
    if c1.button("◀ " + L("Geri", "Back"), key=f"{key}_prev", disabled=i == 0, width="stretch"):
        st.session_state[f"{key}_i"] = i - 1
        st.rerun()
    if c2.button(L("İleri", "Next") + " ▶", key=f"{key}_next", disabled=i == len(steps) - 1,
                 width="stretch"):
        st.session_state[f"{key}_i"] = i + 1
        st.rerun()
    if c3.button(L("Baştan", "Restart"), key=f"{key}_reset", width="stretch"):
        st.session_state[f"{key}_i"] = 0
        st.rerun()

    m = st.columns(5)
    m[0].metric(L("Host yazması", "Host writes"), s["host"])
    m[1].metric(L("Flash sayfa yazması", "Flash page writes"), s["writes"])
    m[2].metric("WA", f"{s['writes'] / s['host']:.2f}×")
    m[3].metric(L("Silme", "Erases"), s["erases"])
    m[4].metric(L("Adım", "Step"), f"{i + 1} / {len(steps)}")
    st.caption(L(f"WA = flash sayfa yazması ÷ host yazması = {s['writes']} ÷ {s['host']} = "
                 f"{s['writes'] / s['host']:.2f}",
                 f"WA = flash page writes ÷ host writes = {s['writes']} ÷ {s['host']} = "
                 f"{s['writes'] / s['host']:.2f}"))

    with st.expander(L("Problem → çözüm zinciri", "Problem → solution chain"), expanded=False):
        rows = [
            (("Sayfanın üzerine doğrudan yazılamıyor", "The page cannot be overwritten in place"),
             ("Out-of-place write", "Out-of-place write")),
            (("Verinin fiziksel adresi sürekli değişiyor", "The physical address keeps changing"),
             ("FTL", "FTL")),
            (("Geçersiz sayfalar birikiyor", "Invalid pages pile up"),
             ("Garbage collection", "Garbage collection")),
            (("Bazı bloklar daha hızlı aşınıyor", "Some blocks wear out faster"),
             ("Wear levelling", "Wear levelling")),
            (("SSD, OS'nin artık kullanmadığı alanı bilmiyor", "The SSD cannot see freed space"),
             ("TRIM", "TRIM")),
        ]
        st.markdown(_tbl([L("Problem", "Problem"), L("Çözüm", "Solution")], rows,
                         widths=("62%", "38%")), unsafe_allow_html=True)


def demo_free_space(key="w11_free"):
    """Why a fuller SSD writes more: the block GC cleans still holds u live pages."""
    u = st.slider(L("Doluluk u — GC'nin temizlediği bloktaki canlı veri oranı",
                    "Utilisation u — share of live pages in the block GC cleans"),
                  10, 95, 50, 5, key=f"{key}_u")
    frac = u / 100.0
    wa = 1.0 / (1.0 - frac)
    n = 32
    live = round(n * frac)
    cells = "".join(
        f"<div style='height:26px;border-radius:5px;background:{'#2563EB' if i < live else '#E8A0AC'};"
        f"border:1px solid #CBD5E1'></div>" for i in range(n))
    st.markdown("<div style='display:grid;grid-template-columns:repeat(8,1fr);gap:5px;"
                f"max-width:420px'>{cells}</div>"
                f"<div style='font-size:.78rem;color:{MUTED};margin-top:4px'>"
                + L(f"GC'nin seçtiği dolu blok ({n} sayfa): mavi = canlı ({live}), kırmızı = ölü ({n - live})",
                    f"The full block GC picks ({n} pages): blue = live ({live}), red = dead ({n - live})")
                + "</div>", unsafe_allow_html=True)

    m = st.columns(3)
    m[0].metric(L("Write amplification (WA)", "Write amplification (WA)"), f"{wa:.2f}×")
    m[1].metric(L("Geri kazanılan sayfa", "Pages reclaimed"), f"{n - live} / {n}")
    m[2].metric(L("Host sayfası başına GC kopyası", "GC copies per host page"),
                f"{frac / (1 - frac):.2f}")
    st.caption(L(
        f"Neden? GC bu bloğu silmeden önce {live} canlı sayfayı kopyalar ve yalnızca {n - live} boş "
        f"sayfa kazanır. Kazanılan her sayfaya host bir kez yazar, ama önce {live} ÷ {n - live} = "
        f"{frac / (1 - frac):.2f} kopya yapılmıştır. WA = 1 + u ÷ (1 − u) = 1 ÷ (1 − {frac:.2f}) = {wa:.2f}.",
        f"Why? Before erasing this block GC copies its {live} live pages and gains only {n - live} free "
        f"pages. The host writes once into each gained page, but {live} ÷ {n - live} = "
        f"{frac / (1 - frac):.2f} copies were made first. WA = 1 + u ÷ (1 − u) = 1 ÷ (1 − {frac:.2f}) = {wa:.2f}."))

    if u >= 90:
        st.error(L("Neredeyse dolu: GC neredeyse her yazmada çalışır, gecikme ve aşınma artar. "
                   "SSD'ler bu yüzden boş alanın bir kısmını (çoğu zaman %7 civarı) over-provisioning "
                   "olarak gizler.",
                   "Almost full: GC runs on nearly every write, latency and wear climb. That is why "
                   "SSDs hide part of their space (often about 7 %) as over-provisioning."))
    elif u >= 70:
        st.warning(L("Doluluk yüksek: GC sıklaşır, yazma gecikmesi dalgalanır.",
                     "High utilisation: GC runs often and write latency becomes spiky."))
    else:
        st.success(L("Bol boş alan: GC az kopyalar, yazmalar hızlı kalır.",
                     "Plenty of free space: GC copies little and writes stay fast."))
    st.caption(L("Basit model: GC'nin temizlediği blokta canlı oran u ise WA = 1 / (1 − u). Gerçek "
                 "değer GC politikası, TRIM ve over-provisioning'e göre değişir.",
                 "Simple model: if the block GC cleans is a fraction u live, WA = 1 / (1 − u). Real "
                 "values depend on the GC policy, TRIM and over-provisioning."))


# ------------------------------------------------------------------ slides
def slide(k, t_tr, t_en, b_tr, b_en, **kw):
    d = dict(kicker=k, title_tr=t_tr, title_en=t_en, body_tr=b_tr, body_en=b_en)
    d.update(kw)
    return d


_A = access_times(**ACCESS_REF)
_T = {p: policy_moves(SCHED_REF["head"], SCHED_REF["queue"], p) for p in
      ["FCFS", "SSTF", "SCAN", "LOOK", "C-SCAN", "C-LOOK"]}
_TOT = " · ".join(f"{p} {v[2]}" for p, v in _T.items())
_Q = ", ".join(map(str, SCHED_REF["queue"]))
_X = lba_to_chs(**CHS_REF)
_IO = {m: io_numbers(m, *IO_REF.values()) for m in IO_MODES}


def _cell(tr, en):
    if en_only():
        return en
    return f"{tr}<br><span style='color:#94A3B8;font-style:italic'>EN: {en}</span>"


def _tbl(head, rows, widths=("34%", "33%", "33%")):
    th = "".join(
        f"<th style='text-align:left;padding:5px 8px;font-size:.74rem;color:{MUTED};"
        f"width:{w};border-bottom:1px solid #CBD5E1'>{c}</th>" for c, w in zip(head, widths))
    body = "".join(
        "<tr>" + "".join(
            f"<td style='padding:5px 8px;font-size:.84rem;vertical-align:top;"
            f"border-bottom:1px solid #E2E8F0'>{_cell(tr, en)}</td>" for tr, en in row)
        + "</tr>"
        for row in rows)
    return ("<table style='width:100%;border-collapse:collapse;margin:6px 0 10px 0'>"
            f"<thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>")


def _tbl_hdd_ssd():
    rows = [
        (("Fiziksel yapı", "Physical structure"), ("Mekanik", "Mechanical"),
         ("Elektronik — NAND flash", "Electronic — NAND flash")),
        (("Seek", "Seek"), ("Var", "Yes"), ("Mekanik seek yok", "No mechanical seek")),
        (("Rotasyon", "Rotation"), ("Var", "Yes"), ("Yok", "None")),
        (("Rastgele erişim", "Random access"), ("Görece yavaş", "Comparatively slow"),
         ("Hızlı", "Fast")),
        (("Üzerine yazma", "Overwrite"), ("Aynı konuma yazabilir", "Can write in place"),
         ("Genellikle yeni sayfaya yazar", "Usually writes a new page")),
        (("Yazmadan önce silme", "Erase before write"), ("Gerekmez", "Not needed"),
         ("Gerekir", "Required")),
        (("Garbage collection", "Garbage collection"), ("NAND tipi GC yok", "No NAND GC"),
         ("Gerekir", "Required")),
        (("Write amplification", "Write amplification"), ("Yok", "None"), ("Var", "Yes")),
        (("Fiziksel aşınma", "Physical wear"), ("Mekanik parçalar", "Mechanical parts"),
         ("Sınırlı P/E döngüsü", "Limited P/E cycles")),
        (("Wear leveling", "Wear levelling"), ("Gerekmez", "Not needed"),
         ("Gerekir", "Required")),
        (("Enerji", "Energy"), ("Genellikle daha yüksek", "Usually higher"),
         ("Genellikle daha düşük", "Usually lower")),
        (("Maliyet / GB", "Cost per GB"), ("Genellikle daha düşük", "Usually lower"),
         ("Genellikle daha yüksek", "Usually higher")),
    ]
    return _tbl(["", "HDD", "SSD"], rows)


def _tbl_ssd_mech():
    rows = [
        (("Sayfanın üzerine doğrudan yazılamaması", "A page cannot be written in place"),
         ("Out-of-place write", "Out-of-place write")),
        (("Fiziksel adresin sürekli değişmesi", "The physical address keeps changing"),
         ("FTL", "FTL")),
        (("Ölü sayfaların alan kaplaması", "Dead pages hold space"),
         ("Garbage collection", "Garbage collection")),
        (("Gereksiz verinin taşınması", "Pointless copying of freed data"),
         ("TRIM", "TRIM")),
        (("Hücrelerin sınırlı yazma/silme ömrü", "Cells have limited erase cycles"),
         ("Wear levelling", "Wear levelling")),
        (("Temizlik için boş alan ihtiyacı", "Cleaning needs spare space"),
         ("Over-provisioning", "Over-provisioning")),
    ]
    return _tbl([L("Problem", "Problem"), L("Mekanizma", "Mechanism")], rows, widths=("62%", "38%"))


def _tbl_wide(head, rows):
    """Seven-column comparison table; scrolls sideways on narrow screens."""
    def c(pair):
        tr, en = pair
        if en_only():
            return en
        return f"{tr}<br><span style='color:#94A3B8;font-style:italic;font-size:.94em'>{en}</span>"

    th = "".join(
        f"<th style='text-align:left;padding:5px 7px;font-size:.72rem;color:{MUTED};"
        f"border-bottom:1px solid #CBD5E1;white-space:nowrap'>{h}</th>" for h in head)
    body = "".join(
        "<tr>" + "".join(
            f"<td style='padding:5px 7px;font-size:.8rem;vertical-align:top;"
            f"border-bottom:1px solid #E2E8F0'>{c(cell)}</td>" for cell in row) + "</tr>"
        for row in rows)
    return ("<div style='overflow-x:auto;margin:6px 0 8px 0'>"
            "<table style='width:100%;min-width:980px;border-collapse:collapse'>"
            f"<thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>")


def _tbl_sched_compare():
    Y, N, D = ("Evet", "Yes"), ("Hayır", "No"), ("—", "—")
    rows = [
        [("Açılım", "Full name"), ("First Come First Served", "First Come First Served"),
         ("Shortest Seek Time First", "Shortest Seek Time First"),
         ("Asansör taraması", "Elevator sweep"), ("Dairesel SCAN", "Circular SCAN"),
         ("Son istekte dönen tarama", "Sweep that turns at the last request"),
         ("Dairesel LOOK", "Circular LOOK")],
        [("Seçim kriteri", "Selection rule"), ("Geliş sırası", "Arrival order"),
         ("En yakın istek", "Nearest request"), ("Hareket yönü", "Direction of travel"),
         ("Tek yönlü servis", "One-way service"), ("Hareket yönü", "Direction of travel"),
         ("Tek yönlü servis", "One-way service")],
        [("Başlangıç yönü önemli mi?", "Does the initial direction matter?"),
         N, N, Y, Y, Y, Y],
        [("Diskin fiziksel ucuna gider mi?", "Travels to the physical end?"),
         ("Zorunlu değil", "Not required"), ("Zorunlu değil", "Not required"),
         Y, Y, N, N],
        [("Son istekte döner mi?", "Turns at the last request?"), D, D, N, N, Y,
         ("Dönmez, en küçük isteğe sarar", "No, it wraps to the lowest request")],
        [("Başa sarma var mı?", "Wrap-around?"), N, N, N, Y, N, Y],
        [("İki yönde de servis verir mi?", "Serves both directions?"), Y, Y, Y, N, Y, N],
        [("Starvation riski", "Starvation risk"), ("Yok*", "None*"), ("Var", "Yes"),
         ("Düşük", "Low"), ("Düşük", "Low"), ("Düşük", "Low"), ("Düşük", "Low")],
        [("Temel amaç", "Main goal"), ("Adalet", "Fairness"),
         ("Kafa hareketini azaltmak", "Minimise head travel"),
         ("Dengeli servis", "Balanced service"),
         ("Daha dengeli bekleme", "More even waiting"),
         ("Gereksiz uç hareketini azaltmak", "Avoid pointless end travel"),
         ("Dengeli bekleme + az uç hareketi", "Even waiting + less end travel")],
    ]
    head = ["", "FCFS", "SSTF", "SCAN", "C-SCAN", "LOOK", "C-LOOK"]
    return (_tbl_wide(head, rows) +
            f"<div style='font-size:.78rem;color:{MUTED};margin:0 0 10px 0'>"
            f"{L('* Normal işleyen bir FIFO kuyruğu varsayımıyla.', '* Assuming a well-behaved FIFO queue.')}"
            f"</div>")


def _tbl_sched_proscons():
    rows = [
        [("FCFS", "FCFS"), ("Basit ve geliş sırasına göre adil", "Simple and fair to arrival order"),
         ("Gereksiz kafa hareketleri", "Pointless head travel")],
        [("SSTF", "SSTF"), ("Genellikle düşük kafa hareketi", "Usually little head travel"),
         ("Starvation riski", "Risk of starvation")],
        [("SCAN", "SCAN"), ("Dengeli servis", "Balanced service"),
         ("Gereksiz yere disk ucuna gidebilir", "May travel to the disk end for nothing")],
        [("C-SCAN", "C-SCAN"), ("Daha homojen bekleme süreleri", "More even waiting times"),
         ("Başa sarma maliyeti", "Cost of the wrap")],
        [("LOOK", "LOOK"), ("Gereksiz uç hareketlerini önler", "Avoids pointless end travel"),
         ("Bekleme süreleri konuma göre değişir", "Waiting depends on position")],
        [("C-LOOK", "C-LOOK"),
         ("Tek yönlü servis + gereksiz uç hareketi yok", "One-way service without end travel"),
         ("Başa sarma maliyeti", "Cost of the wrap")],
    ]
    return _tbl([L("Algoritma", "Algorithm"), L("Avantajı", "Advantage"),
                 L("Dezavantajı", "Disadvantage")], rows,
                widths=("14%", "45%", "41%"))


def _sched_hooks():
    hooks = [
        ("FCFS", "Kim önce geldiyse onu seç.", "Serve whoever arrived first."),
        ("SSTF", "Bana en yakın olanı seç.", "Pick the nearest one."),
        ("SCAN", "Diskin ucuna kadar git ve dön.", "Go to the edge, then reverse."),
        ("C-SCAN", "Uca git, başa sar, aynı yönde devam et.", "Go to the edge, wrap, keep going."),
        ("LOOK", "Son isteğe kadar git ve dön.", "Go to the last request, then reverse."),
        ("C-LOOK", "Son isteğe git, ilk bekleyene sar.", "Go to the last request, wrap to the first waiting one."),
    ]
    def _line(tr, en):
        if en_only():
            return en
        return (f"{tr}<br><span style='color:#94A3B8;font-style:italic'>{en}</span>")

    cards = "".join(
        f"<div style='border:1px solid #CBD5E1;border-radius:10px;padding:8px 10px;"
        f"background:#F8FAFC'><div style='font-weight:800;color:{ACCENT};font-size:.84rem'>{k}</div>"
        f"<div style='font-size:.85rem;color:#334155'>{_line(tr, en)}</div></div>"
        for k, tr, en in hooks)
    return ("<div style='display:grid;grid-template-columns:repeat(3,1fr);gap:8px;"
            f"margin:6px 0 10px 0'>{cards}</div>")

def _tbl_components():
    rows = [
        [("Uygulama", "Application"),
         ("Dosya işlemi ister, erişim desenini seçer", "Requests file I/O; selects the access pattern")],
        [("Dosya sistemi", "File system"),
         ("Offseti mantıksal bloğa eşler; metadata ve boş alanı yönetir",
          "Maps offsets to logical blocks; tracks metadata and free space")],
        [("OS blok katmanı", "OS block layer"),
         ("İstekleri kuyruklar, birleştirir ve sıralayabilir",
          "Queues, merges and may schedule block requests")],
        [("Sürücü", "Driver"),
         ("Aygıt komutlarını, DMA'yı ve tamamlanmayı yönetir",
          "Configures device registers, DMA and completion handling")],
        [("Denetleyici", "Controller"),
         ("Komutları uygular, veriyi taşır", "Executes device commands, transfers data")],
        [("Aygıt yazılımı", "Firmware"),
         ("SSD'de FTL, iç kuyruklar, GC ve wear levelling",
          "On an SSD: FTL, internal queues, GC and wear levelling")],
        [("Donanım", "Hardware"),
         ("Fiziksel manyetik veya flash saklama; olay sinyalleri",
          "Physical magnetic or flash storage; signals events")],
        [("RAID katmanı", "RAID layer"),
         ("Şerit/ayna/pariteyi yazılımda veya denetleyicide eşler",
          "Maps stripes, mirrors and parity in software or in the controller")],
        [("Spooler", "Spooler"),
         ("İşleri kuyruğa alır; politika önceliğe göre sıralayabilir",
          "Queues jobs; the policy may reorder them by priority")],
    ]
    return _tbl([L("Bileşen", "Component"), L("Sorumluluğu", "Responsibility")], rows,
                widths=("24%", "76%"))


def _tbl_mechanisms():
    rows = [
        [("Polling", "Polling"), ("Durum kontrolü", "Check status"), ("CPU + sürücü", "CPU + driver")],
        [("Interrupt", "Interrupt"), ("Olay bildirimi", "Notify an event"), ("Aygıt + OS", "Device + OS")],
        [("DMA", "DMA"), ("Toplu aktarım", "Bulk transfer"), ("Denetleyici + sürücü", "Controller + driver")],
        [("Buffer", "Buffer"), ("Veriyi geçici beklet", "Stage data"), ("OS / uygulama", "OS / app")],
        [("Cache", "Cache"), ("Tekrar erişimi hızlandır", "Reuse data"), ("OS / uygulama", "OS / app")],
        [("Spool", "Spool"), ("İş kuyruğu", "Queue jobs"), ("Spooler", "Spooler")],
        [("FTL", "FTL"), ("Adres eşleme", "Map addresses"), ("SSD yazılımı", "SSD firmware")],
        [("GC", "GC"), ("Blok geri kazanma", "Reclaim blocks"), ("SSD yazılımı", "SSD firmware")],
        [("TRIM", "TRIM"), ("Boş aralıkları bildirme", "Report unused ranges"), ("OS → SSD", "OS → SSD")],
        [("Wear leveling", "Wear levelling"), ("Aşınmayı yayma", "Spread the wear"),
         ("SSD yazılımı", "SSD firmware")],
    ]
    return _tbl([L("Mekanizma", "Mechanism"), L("Amacı", "Purpose"), L("Sorumlusu", "Owner")],
                rows, widths=("22%", "48%", "30%"))


def _raid_layers():
    box = ("display:inline-block;padding:6px 12px;border-radius:8px;border:1px solid #CBD5E1;"
           "background:white;font-size:.84rem;font-weight:700;color:#334155")
    arrow = f"<div style='color:{MUTED};font-size:.9rem;margin:2px 0'>↓</div>"
    disks = "".join(
        f"<div style='flex:1;border:1px solid #CBD5E1;border-radius:8px;padding:6px 8px;"
        f"background:#F8FAFC;text-align:center'><div style='font-weight:700;font-size:.82rem'>"
        f"SSD {i}</div><div style='color:{MUTED};font-size:.76rem'>FTL · GC · wear levelling</div></div>"
        for i in (1, 2, 3))
    return (
        "<div style='border:1px solid #CBD5E1;border-radius:12px;padding:10px 12px;"
        "background:#F8FAFC;margin:6px 0 10px 0'>"
        f"<div style='text-align:center'><span style='{box}'>{L('Uygulama', 'Application')}</span>{arrow}"
        f"<span style='{box}'>{L('Dosya sistemi — mantıksal bloklar', 'File system — logical blocks')}</span>{arrow}"
        f"<span style='{box};border-color:{ACCENT};color:{ACCENT}'>"
        f"{L('RAID — hangi disk, hangi kopya, hangi parite', 'RAID — which disk, which copy, which parity')}</span>"
        f"{arrow}<div style='display:flex;gap:8px'>{disks}</div></div></div>")


def _tbl_raid_tech():
    rows = [
        [('HDD', 'HDD'), ("Evet", "Yes")],
        [('SATA SSD', 'SATA SSD'), ("Evet", "Yes")],
        [('NVMe SSD', 'NVMe SSD'), ("Evet", "Yes")],
        [("USB flash bellek", "USB flash drive"),
         ("Teknik olarak evet — uygun yazılım ve sistem desteğiyle",
          "Technically yes, with suitable software and system support")],
        [("NAND flash", "NAND flash"),
         ("Uygun denetleyici mimarisiyle benzer mekanizmalar",
          "Similar mechanisms with a suitable controller architecture")],
    ]
    return _tbl([L("Depolama teknolojisi", "Storage technology"),
                 L("RAID uygulanabilir mi?", "Can RAID be applied?")], rows, widths=("34%", "66%"))


def _tbl_raid_modes():
    rows = [
        [("Ek kart gerekli mi?", "Extra card required?"),
         ("Hayır", "No"), ("Genellikle evet", "Usually yes"), ("Hayır", "No")],
        [("Kim yönetir?", "Managed by?"),
         ("İşletim sistemi", "Operating system"),
         ("RAID denetleyicisi", "RAID controller"),
         ("Firmware + sürücü", "Firmware + driver")],
        [("Sistem CPU'sunu kullanır mı?", "Uses the system CPU?"),
         ("Evet", "Yes"), ("Daha sınırlı", "More limited"), ("Genellikle evet", "Usually yes")],
        [("Ek donanım maliyeti", "Extra hardware cost"),
         ("Yok", "None"), ("Var", "Yes"), ("Genellikle yok", "Usually none")],
        [("Seviye seçilebilir mi?", "Can you choose the level?"),
         ("Evet", "Yes"), ("Evet", "Yes"), ("Evet", "Yes")],
        [("Örnek", "Example"),
         ("Linux mdadm, Storage Spaces", "Linux mdadm, Storage Spaces"),
         ("MegaRAID, PERC", "MegaRAID, PERC"),
         ("Anakart BIOS/UEFI RAID", "Motherboard BIOS/UEFI RAID")],
    ]
    return _tbl([L("Özellik", "Property"), L("Yazılımsal", "Software"),
                 L("Donanımsal", "Hardware"), L("Anakart üzerinde", "Onboard")],
                rows, widths=("28%", "24%", "24%", "24%"))


def _tbl_raid_who():
    rows = [
        [("Sistem yöneticisi", "System administrator"),
         ("Hangi RAID seviyesinin kullanılacağını seçer", "Chooses the RAID level")],
        [("Dosya sistemi", "File system"),
         ("Dosyaların mantıksal bloklara yerleşimini yönetir",
          "Decides which logical blocks a file occupies")],
        [("RAID", "RAID"),
         ("Verinin hangi disklere dağıtılacağını, kopyalanacağını ve pariteyi yönetir",
          "Decides which disks, which copies, which parity")],
        [("Disk scheduler", "Disk scheduler"),
         ("Disk erişim isteklerinin sırasını yönetir", "Orders the disk requests")],
        [("HDD denetleyicisi", "HDD controller"),
         ("Fiziksel kafa hareketlerini yönetir", "Drives the physical head movement")],
        [("SSD FTL", "SSD FTL"),
         ("Mantıksal adresi fiziksel flash adresine eşler",
          "Maps logical addresses to physical flash pages")],
        [("Garbage collection", "Garbage collection"),
         ("SSD'deki ölü sayfaların alanını geri kazanır", "Reclaims dead pages on the SSD")],
        [("Wear levelling", "Wear levelling"),
         ("SSD'deki aşınmayı dengeler", "Balances the wear across the SSD")],
    ]
    return _tbl([L("Bileşen", "Component"), L("Sorumluluğu", "Responsibility")], rows,
                widths=("26%", "74%"))


def _raid_primitives():
    def cell(txt, bg="#DBE7FB", fg=ACCENT):
        return (f"<div style='width:34px;height:26px;border-radius:5px;background:{bg};"
                f"color:{fg};font-weight:700;font-size:.78rem;display:flex;align-items:center;"
                f"justify-content:center;margin:2px 3px 0 0'>{txt}</div>")

    def disk(name, cells):
        return (f"<div style='margin-bottom:2px'><span style='color:{MUTED};font-size:.7rem;"
                f"display:inline-block;width:38px'>{name}</span>"
                f"<span style='display:inline-flex'>{''.join(cells)}</span></div>")

    cards = [
        ("Striping",
         disk("Disk 1", [cell("A"), cell("C")]) + disk("Disk 2", [cell("B"), cell("D")]),
         ("Veriyi dağıtma — diskler paralel çalışır.", "Spread the data — disks work in parallel.")),
        ("Mirroring",
         disk("Disk 1", [cell("A", "#DCF3E4", GREEN), cell("B", "#DCF3E4", GREEN)]) +
         disk("Disk 2", [cell("A", "#DCF3E4", GREEN), cell("B", "#DCF3E4", GREEN)]),
         ("Veriyi kopyalama — bir disk bozulunca diğeri devam eder.",
          "Copy the data — one disk can die and the copy carries on.")),
        ("Parity",
         disk("Disk 1", [cell("A")]) + disk("Disk 2", [cell("B")]) +
         disk("Disk 3", [cell("P", "#FCEBC8", AMBER)]) +
         f"<div style='margin-top:4px;font-family:Consolas,monospace;font-size:.8rem;"
         f"color:{AMBER}'>P = A ⊕ B</div>",
         ("Kurtarma bilgisi — tümünü kopyalamadan kayıp bloğu yeniden kurar.",
          "Recovery information — rebuilds a lost block without copying everything.")),
    ]
    def _desc(tr, en):
        if en_only():
            return en
        return f"{tr}<br><span style='color:#94A3B8;font-style:italic'>{en}</span>"

    html = "".join(
        f"<div style='border:1px solid #CBD5E1;border-radius:12px;padding:8px 10px;"
        f"background:#F8FAFC'><div style='font-weight:800;color:#0F172A;font-size:.86rem;"
        f"margin-bottom:4px'>{name}</div>{diag}"
        f"<div style='font-size:.78rem;color:#334155;margin-top:5px'>{_desc(tr, en)}</div></div>"
        for name, diag, (tr, en) in cards)
    return ("<div style='display:grid;grid-template-columns:repeat(3,1fr);gap:10px;"
            f"margin:6px 0 10px 0'>{html}</div>")


def _tbl_raid_levels2():
    rows = [
        [("RAID 0", "RAID 0"), ("Striping", "Striping"),
         ("Performans ve kapasite", "Performance and capacity"), ("2", "2")],
        [("RAID 1", "RAID 1"), ("Mirroring", "Mirroring"),
         ("Veri yedekliliği", "Redundancy"), ("2", "2")],
        [("RAID 4", "RAID 4"), ("Striping + tek parite diski", "Striping + dedicated parity"),
         ("Arıza toleransı", "Fault tolerance"), ("3", "3")],
        [("RAID 5", "RAID 5"), ("Striping + dağıtık parite", "Striping + distributed parity"),
         ("Kapasite ve tolerans dengesi", "Balance of capacity and tolerance"), ("3", "3")],
        [("RAID 6", "RAID 6"), ("Striping + çift parite", "Striping + dual parity"),
         ("İki disk arızasına tolerans", "Tolerance of two failures"), ("4", "4")],
        [("RAID 10", "RAID 10"), ("Mirroring + striping", "Mirroring + striping"),
         ("Performans ve tolerans", "Performance and tolerance"), ("4", "4")],
    ]
    return _tbl([L("Seviye", "Level"), L("Mekanizma", "Mechanism"), L("Temel amaç", "Main goal"),
                 L("Min. disk", "Min. disks")], rows,
                widths=("15%", "37%", "34%", "14%"))


def _tbl_raid_4disks():
    """Four 1 TB disks under each level — computed by raid_numbers, like the RAID demo."""
    rows = []
    for lv in ("0", "1", "5", "6", "10"):
        r = raid_numbers(lv, 4, 1)[0]
        name = (("RAID 1 — dört diskli aynalama", "RAID 1 — four-disk mirror") if lv == "1"
                else (f"RAID {lv}", f"RAID {lv}"))
        tol = {"0": ("Yok", "None"), "10": ("Hangi disklerin bozulduğuna göre 1 veya 2",
                                         "1 or 2, depending on which disks fail")}.get(
            lv, (f"{r['surv'][0]} disk", f"{r['surv'][1]} disk{'s' if r['surv'][1] != '1' else ''}"))
        cap = (f"{r['formula'][0]} × 4 TB = {r['usable']} TB", f"{r['formula'][1]} × 4 TB = {r['usable']} TB")
        rows.append([name, cap, tol])
    return _tbl([L("Seçilen yöntem", "Configuration"), L("Kullanılabilir kapasite", "Usable capacity"),
                 L("Arıza toleransı", "Fault tolerance")], rows,
                widths=("40%", "24%", "36%"))


def _raid_groups():
    groups = [
        ("İşletim sistemi", "Operating system", "RAID 1", ACCENT),
        ("Veritabanı", "Database", "RAID 10", GREEN),
        ("Arşiv", "Archive", "RAID 6", AMBER),
    ]
    def _lab(tr, en):
        return en if en_only() else (f"{tr}<br><span style='font-style:italic'>{en}</span>")

    cards = "".join(
        f"<div style='border:1px solid #CBD5E1;border-left:4px solid {c};border-radius:10px;"
        f"padding:8px 10px;background:#F8FAFC'><div style='font-size:.8rem;color:{MUTED}'>"
        f"{_lab(tr, en)}</div>"
        f"<div style='font-weight:800;color:{c};font-size:.95rem;margin-top:2px'>{lvl}</div></div>"
        for tr, en, lvl, c in groups)
    return ("<div style='display:grid;grid-template-columns:repeat(3,1fr);gap:10px;"
            f"margin:4px 0 10px 0'>{cards}</div>")


def _wl_bars():
    def panel(title, sub, values, accent):
        rows = []
        for i, v in enumerate(values):
            pct = v / 3000
            col = RED if pct > 0.66 else (AMBER if pct > 0.33 else GREEN)
            rows.append(
                f"<div style='margin:3px 0'><div style='display:flex;justify-content:space-between;"
                f"font-size:.76rem;color:#334155'><span>{L('Blok', 'Block')} {i}</span>"
                f"<span style='color:{col};font-weight:700'>{_g(v)} / 3 000 · {pct * 100:.0f} %</span></div>"
                f"<div style='height:10px;background:#EEF2F7;border-radius:6px'>"
                f"<div style='width:{max(2, pct * 100):.1f}%;background:{col};height:10px;"
                f"border-radius:6px'></div></div></div>")
        return (f"<div style='border:1px solid #CBD5E1;border-radius:12px;padding:8px 10px;"
                f"background:#F8FAFC'><div style='font-weight:800;color:{accent};font-size:.84rem'>"
                f"{title}</div><div style='font-size:.74rem;color:{MUTED};margin-bottom:5px'>"
                f"{sub}</div>{''.join(rows)}</div>")

    left = panel(L("Wear leveling olmadan", "Without wear levelling"),
                 L("Aynı 3 000 silme işlemi", "The same 3 000 erases"),
                 [2700, 200, 80, 20], RED)
    right = panel(L("Wear leveling ile", "With wear levelling"),
                  L("Aynı 3 000 silme işlemi", "The same 3 000 erases"),
                  [750, 750, 750, 750], GREEN)
    return (f"<div style='display:grid;grid-template-columns:repeat(2,1fr);gap:10px;"
            f"margin:6px 0 6px 0'>{left}{right}</div>"
            f"<div style='font-size:.76rem;color:{MUTED};margin-bottom:10px'>"
            f"{L('Basitleştirilmiş ideal dağılım; gerçek değerler kullanıma göre değişir.', 'Simplified ideal distribution; real numbers depend on the workload.')}"
            f"</div>")


def _tbl_wl_types():
    rows = [
        [("Dynamic wear levelling", "Dynamic wear levelling"),
         ("Yeni yazmaları daha az aşınmış uygun bloklara yönlendirir",
          "Sends new writes to the least-worn suitable block")],
        [("Static wear levelling", "Static wear levelling"),
         ("Uzun süredir değişmeyen verileri de gerektiğinde taşır; aşınmayı daha dengeli dağıtır",
          "Also moves long-unchanged data when needed, spreading wear more evenly")],
    ]
    return _tbl([L("Yöntem", "Method"), L("Nasıl çalışır", "What it does")], rows,
                widths=("28%", "72%"))


def _wl_compare():
    cards = [
        ("Garbage collection", "Boş alanı yönetir — ölü sayfaların alanını geri kazanır.",
         "Manages free space — reclaims the pages that are dead."),
        ("Wear levelling", "Fiziksel ömrü yönetir — aşınmayı bloklara dağıtır.",
         "Manages physical endurance — spreads the wear across blocks."),
    ]
    html = "".join(
        f"<div style='border:1px solid #CBD5E1;border-left:4px solid {c};border-radius:10px;"
        f"padding:8px 10px;background:#F8FAFC'><div style='font-weight:800;color:{c};"
        f"font-size:.84rem'>{name}</div>"
        f"<div style='font-size:.8rem;color:#334155'>{en if en_only() else tr}</div>"
        + ("" if en_only() else
           f"<div style='font-size:.78rem;color:#94A3B8;font-style:italic'>{en}</div>")
        + "</div>"
        for (name, tr, en), c in zip(cards, (ACCENT, PURPLE)))
    return (f"<div style='display:grid;grid-template-columns:repeat(2,1fr);gap:10px;"
            f"margin:4px 0 8px 0'>{html}</div>")


SLIDES = [
    slide("WEEK 11 · DEPOLAMA / STORAGE",
          "Aynı dosya, aynı disk, iki farklı süre",
          "Same file, same disk, two very different times",
          "<p>64 KB'lık bir dosya 4 KB'lık 16 bloktur. Bitişik okursanız kafa <b>bir</b> kez "
          "seek yapar; dağıtırsanız <b>on altı</b> kez. Donanım aynı, yalnızca yerleşim farklı.</p>",
          "<p>A 64 KB file is sixteen 4 KB blocks. Read them contiguously and the head seeks "
          "once; scatter them and it seeks sixteen times. Same hardware, different layout.</p>",
          terms=["Seek", "Rotational latency", "Transfer"], defs=DEF_HDD, demo="disk", video="v1",
          say_tr=[f"Tahtaya iki çubuk çizin: {_A['seq']:.0f} ms ve {_A['rnd']:.0f} ms. Soru: aynı dosya, aynı disk — fark nerede? "
                  "Cevabı vermeyin; üç maliyeti gösterene kadar bekletin."],
          say_en=[f"Draw two bars: {_A['seq']:.0f} ms and {_A['rnd']:.0f} ms. Ask where the difference comes from; do not answer yet."]),
    slide("ERİŞİM SÜRESİ / ACCESS TIME",
          "T = seek + rotasyon + transfer",
          "T = seek + rotation + transfer",
          "<p>Seek <b>mesafeye</b>, rotasyon <b>zamana</b>, transfer <b>boyuta</b> bağlıdır. "
          f"7 200 RPM'de {ACCESS_REF['seek']:g} + {_A['rot']:.2f} + {_A['transfer']:.2f} = "
          f"<b>{_A['total']:.2f} ms</b> (rastgele 4 KB okuma).</p>",
          "<p>Seek depends on distance, rotation on timing, transfer on size. At 7 200 RPM: "
          f"{ACCESS_REF['seek']:g} + {_A['rot']:.2f} + {_A['transfer']:.2f} = <b>{_A['total']:.2f} ms</b> "
          f"per random 4 KB read.</p>",
          demo="access", video="v1",
          qa=[("Transfer neden bu kadar küçük?",
               f"4 KB = {_A['sectors']} sektör; bir turda {_g(ACCESS_REF['spt'])} sektör geçer, yani "
               f"transfer turun {_A['sectors']}/{_g(ACCESS_REF['spt'])}'i = {_A['transfer']:.3f} ms. "
               f"Baskın maliyet mekaniktir (seek + rotasyon = {ACCESS_REF['seek'] + _A['rot']:.2f} ms).",
               "Why is transfer so small?",
               f"4 KB = {_A['sectors']} sectors; {_g(ACCESS_REF['spt'])} sectors pass in one turn, so the "
               f"transfer is {_A['sectors']}/{_g(ACCESS_REF['spt'])} of a turn = {_A['transfer']:.3f} ms. "
               f"The cost is mechanical (seek + rotation = {ACCESS_REF['seek'] + _A['rot']:.2f} ms).")]),
    slide("GEOMETRİ / GEOMETRY",
          "Track, sector, cylinder ve LBA→CHS hesabı",
          "Track, sector, cylinder, and the LBA→CHS sum",
          f"<p>Eski adresleme: {CHS_REF['heads']} head × {CHS_REF['spt']} sector = {_g(_X['per_cyl'])} "
          f"sector/cylinder. <code>LBA {CHS_REF['lba']}</code> → <b>C={_X['c']}, H={_X['h']}, S={_X['s']}</b>. "
          "Modern diskler bunu düz blok "
          "numarasıyla saklar; geometri yine de her seek'i fiyatlandırır.</p>"
          "<p style='font-size:.9em'>Formül: C = LBA ÷ (H×S), H = (LBA ÷ S) mod H, "
          "sektör = LBA mod S (tam sayı bölme). Burada, videodaki gibi, sektörler 0'dan sayılır; "
          f"klasik CHS sektörleri 1'den başlattığı için aynı adres orada <b>S={_X['s'] + 1}</b> yazılır.</p>",
          f"<p>Legacy addressing: {CHS_REF['heads']} heads × {CHS_REF['spt']} sectors = {_g(_X['per_cyl'])} "
          f"sectors/cylinder. <code>LBA {CHS_REF['lba']}</code> → <b>C={_X['c']}, H={_X['h']}, S={_X['s']}</b>. "
          "Modern drives hide this behind a "
          "flat block number, but geometry still prices every seek.</p>"
          "<p style='font-size:.9em'>Formula: C = LBA ÷ (H×S), H = (LBA ÷ S) mod H, "
          "sector = LBA mod S (integer division). Sectors are counted from 0 here, as in the "
          f"video; classic CHS numbers sectors from 1, so the same address is written <b>S={_X['s'] + 1}</b> "
          "there.</p>",
          demo="chs", video="v1",
          say_tr=[f"Bölmeyi tahtada yapın: {_g(CHS_REF['lba'])} ÷ {_g(_X['per_cyl'])} = {_X['c']} kalan "
                  f"{_X['rest']}; {_X['rest']} ÷ {CHS_REF['spt']} = {_X['h']} kalan {_X['s']}."],
          say_en=[f"Do the division on the board: {_g(CHS_REF['lba'])} ÷ {_g(_X['per_cyl'])} = {_X['c']} "
                  f"remainder {_X['rest']}; {_X['rest']} ÷ {CHS_REF['spt']} = {_X['h']} remainder {_X['s']}."]),
    slide("DİSK ZAMANLAMA / DISK SCHEDULING",
          "Altı politika, tek kuyruk",
          "Same queue, six policies",
          f"<p>Kuyruk <code>{_Q}</code>, kafa {SCHED_REF['head']}'te. OS kolu hızlandıramaz; "
          f"sırayı seçer. Toplam hareket: {_TOT}.</p>",
          f"<p>Queue <code>{_Q}</code>, head at {SCHED_REF['head']}. The OS cannot make the "
          f"arm faster; it chooses the order. Totals: {_TOT}.</p>",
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
    slide("ZAMANLAMA · KARŞILAŞTIRMA / COMPARISON",
          "Altı politika: tek bakışta farklar",
          "Six policies: the differences at a glance",
          "<p>Kural, uç davranışı, sarma ve starvation tek tabloda. Altında avantaj/dezavantaj ve "
          "akılda kalacak tek cümleler var.</p>",
          "<p>Rule, end behaviour, wrap-around and starvation in one table, followed by the "
          "pros/cons and a one-line memory hook for each policy.</p>",
          terms=["SCAN", "LOOK", "C-SCAN", "Starvation"],
          tables=[_tbl_sched_compare, _tbl_sched_proscons, _sched_hooks],
          qa=[("SCAN ile LOOK arasındaki tek fark nedir?",
               "SCAN disk ucuna kadar gider, LOOK son istekte döner; servis sırası aynı olabilir, "
               "toplam hareket farklıdır.",
               "What is the only difference between SCAN and LOOK?",
               "SCAN travels to the disk end, LOOK turns at the last request; the service order can "
               "be identical, the total movement is not.")]),
    slide("SSTF · STARVATION",
          "Sabit kuyrukta bitirir, akan kuyrukta aç bırakır",
          "It finishes a fixed queue and starves an endless one",
          "<p>Kafa 50'de, 90'daki istek bekliyor; araya 40–60 arasında yeni istekler geliyor. SSTF "
          "her adımda en yakını seçtiği için 90 sıraya hiç gelmiyor. Bu, CPU zamanlamadaki "
          "<b>SJF</b> ile aynı mantık: kısa iş / yakın istek sürekli öne alınır, uzaktaki süresiz "
          "ertelenir. Ama dikkat: <b>sabit ve sonlu</b> bir kuyrukta SSTF eninde sonunda hepsini "
          "bitirir — starvation için sürekli gelen istek gerekir.</p>",
          "<p>The head is at 50 with a request waiting at 90, while new requests arrive between "
          "40 and 60. SSTF always picks the nearest, so 90 never comes up. It is the same idea as "
          "<b>SJF</b> in CPU scheduling: the short job, or the near request, always wins and the far "
          "one is postponed indefinitely. But note: with a <b>fixed, finite</b> queue SSTF does "
          "finish everything — starvation needs a continuous stream.</p>",
          terms=["SSTF", "Starvation"],
          demo="starve",
          qa=[("SSTF her zaman starvation'a yol açar mı?",
               "Hayır. Sonlu bir kuyrukta yalnızca bekleme uzar; sürekli yeni yakın istek gelirse "
               "uzaktaki istek hiç servis edilmez.",
               "Does SSTF always starve?",
               "No. With a finite queue the wait only grows; with a continuous stream of nearby "
               "requests the far one is never served.")]),
    slide("FLASH / SSD",
          "Yazma, yazma değildir",
          "A write is not a write",
          "<p>Sayfalar (4 KB) okunur ve yazılır; bloklar (256 KB, 64 sayfa) silinir. Sayfa yerinde "
          "güncellenemez: kontrolcü başka yere yazar ve <b>FTL</b>'yi günceller.</p>",
          "<p>Pages (4 KB) are read and written; blocks (256 KB, 64 pages) are erased. A page "
          "cannot be rewritten in place: the controller writes elsewhere and updates the <b>FTL</b>.</p>",
          terms=["FTL", "Garbage collection", "Write amplification"], defs=DEF_SSD,
          qa=[("HDD'de rastgele erişim neden SSD'den yavaş?",
               f"HDD her blokta seek + rotasyon bekler ({_A['total']:.2f} ms); flash'ta hareketli parça yoktur, "
               "sayfa ~50 µs'de okunur. Flash'ın kendi bedelleri erase, GC ve aşınmadır.",
               "Why is random access slower on an HDD than on an SSD?",
               f"The HDD pays seek + rotation per block ({_A['total']:.2f} ms); flash has no moving parts and reads "
               "a page in ~50 µs. Flash pays elsewhere: erase, GC and wear.")],
          demo="flash", video="v3"),
    slide("FLASH · NEDEN BÖYLE? / WHY",
          "Güncelleme = yeni sayfa + FTL + invalid",
          "An update = a new page + FTL + an invalid page",
          "<p>SSD bir sayfayı güncellerken onu silmez: yeni değeri <b>boş</b> bir sayfaya yazar, "
          "FTL'deki adresi değiştirir ve eski sayfayı <b>invalid</b> işaretler. Sayfa düzeyinde "
          "okuma/yazma, blok düzeyinde silme olduğu için başka yol yoktur. Adımları ilerletin: "
          f"dört yazmadan (ilk yazma + üç güncelleme) sonra {FSTEP_PAGES} sayfalık blok dolar — bir "
          f"canlı, {FSTEP_PAGES - 1} ölü sayfa. GC canlı sayfayı boş bir bloğa taşır, sonra eski "
          "bloğu siler.</p>",
          "<p>Updating a page does not erase it: the SSD writes the new value into a <b>free</b> "
          "page, changes the address in the FTL and marks the old page <b>invalid</b>. Pages are "
          "read and written; only whole blocks are erased, so there is no other way. Step through "
          f"it: after four writes (the first write + three updates) the {FSTEP_PAGES}-page block is "
          f"full — one live page, {FSTEP_PAGES - 1} dead. GC moves the live page to a free block, then "
          "erases the old one.</p>",
          demo="fsteps", video="v3",
          qa=[("Neden tek sayfayı silip yeniden yazamıyoruz?",
               "Silme işlemi yalnızca blok düzeyinde yapılabilir; sayfa silme diye bir işlem yoktur.",
               "Why can a single page not be erased and rewritten?",
               "Erase only exists at block granularity; there is no page erase.")]),
    slide("FLASH · ÇÖP TOPLAMA / GC",
          "Garbage collection ve write amplification",
          "Garbage collection and write amplification",
          "<p>GC canlı sayfaları taşır, sonra bloğu siler. Blok %50 doluysa her host sayfası iki "
          "flash sayfasına dönüşür: <b>WA = 1/(1−u) = 2</b>. TRIM, GC'nin ölü veriyi atlamasını sağlar.</p>",
          "<p>GC copies live pages out, then erases the block. At 50 % utilisation each host page "
          "becomes two flash pages: <b>WA = 1/(1−u) = 2</b>. TRIM lets GC skip dead data.</p>",
          demo="flash", video="v3"),
    slide("FLASH · DOLULUK / FULLNESS",
          "SSD neden dolunca yavaşlar?",
          "Why does an SSD slow down as it fills?",
          "<p>Boş alan fazlaysa yeni veri doğrudan boş sayfalara gider; GC seyrek çalışır. "
          "Alan azaldıkça GC daha sık devreye girer: her yazma için canlı sayfa kopyalanır, "
          "gecikme ve aşınma artar. Bu yüzden SSD'ler boş alanı <b>over-provisioning</b> ile "
          "ayırır ve yoğun yazma olan sistemlerde boş alan bırakmak gerekir.</p>",
          "<p>With plenty of free space, new data goes straight into free pages and GC is rare. "
          "As free space shrinks, GC fires more often: each write copies live pages, so latency "
          "and wear climb. That is why SSDs reserve <b>over-provisioning</b> and why write-heavy "
          "systems should keep free space.</p>",
          demo="free", video="v3", tables=[_tbl_ssd_mech], terms=["Over-provisioning", "TRIM"],
          qa=[("Dolu SSD neden yavaşlar?",
               "Boş sayfa kalmadığında her yazma önce GC'yi tetikler; GC canlı sayfaları kopyalar, "
               "yani ek yazma ve gecikme üretir.",
               "Why is a full SSD slower?",
               "With no free page, every write triggers GC first; GC copies live pages, which "
               "costs extra writes and latency.")]),
    slide("FLASH · WEAR LEVELING",
          "Aşınmayı engellemez, dağıtır",
          "It does not prevent wear — it spreads it",
          "<p>NAND hücreleri sınırlı sayıda <b>program/erase</b> döngüsüne dayanır. Aynı fiziksel "
          "blok sürekli kullanılırsa diğerleri sağlamken o blok erkenden ömrünü doldurur. "
          "Wear leveling, yeni yazmaları ve silmeleri daha az aşınmış bloklara yönlendirir. OS "
          "mantıksal adrese yazmaya devam eder; hangi fiziksel bloğa gidileceğine <b>FTL</b> karar "
          "verir ve OS bunu bilmek zorunda değildir. Mekanizma SSD'nin kendi firmware'indedir.</p>",
          "<p>NAND cells take a limited number of <b>program/erase</b> cycles. If one physical "
          "block is always used, it wears out while the others are still healthy. Wear levelling "
          "sends new writes and erases to less-worn blocks. The OS keeps writing to the same "
          "logical address; the <b>FTL</b> decides which physical block is used, and the OS never "
          "needs to know. The mechanism lives in the SSD firmware.</p>",
          terms=["Wear levelling", "FTL", "Garbage collection", "TRIM"],
          tables=[_wl_bars, _tbl_wl_types, _wl_compare],
          qa=[("Wear leveling aşınmayı önler mi?",
               "Hayır, dağıtır. Toplam yazma miktarı azalmaz; yalnızca bloklara eşit yayılır, "
               "böylece SSD'nin ömrü uzar.",
               "Does wear levelling prevent wear?",
               "No, it spreads it. The total number of writes does not fall; it is spread evenly "
               "across blocks, which extends the drive's life.")]),
    slide("HDD ↔ SSD",
          "Mekanik problem mi, silme/alan/ömür problemi mi?",
          "A mechanical problem, or an erase/space/endurance problem?",
          "<p><b>HDD: mekanik hareket problemi.</b> Veriye ulaşmak için kafa hareket eder ve "
          "disk döner; maliyet seek + rotasyon + transferdir.</p>"
          "<p><b>SSD: silme, alan yönetimi ve ömür problemi.</b> Hareket yok, ama sayfa "
          "yerinde güncellenemez; alan GC ile geri kazanılır ve hücreler sınırlı sayıda silinir.</p>"
          "<p>Yeni ve hızlı olmak her açıdan üstün olmak değildir: burada da bir "
          "<b>mühendislik ödünleşimi (engineering trade-off)</b> vardır. Bir teknolojinin çözümü, yönetilmesi gereken yeni "
          "problemler getirir.</p>",
          "<p><b>HDD: mechanical movement problem.</b> Reaching data costs a head movement and a "
          "rotation: seek + rotation + transfer.</p>"
          "<p><b>SSD: erase, space management and endurance problems.</b> No movement, but a page "
          "cannot be updated in place; space is reclaimed by GC and cells only take so many erases.</p>"
          "<p>Newer and faster is not better on every axis: this is an <b>engineering trade-off</b>. "
          "A technology's solution brings new problems that need new mechanisms.</p>",
          tables=[_tbl_hdd_ssd],
          terms=["Seek", "Rotational latency", "FTL", "Garbage collection",
                 "Write amplification"]),
    slide("İKİ ANLAMDA SAYFA / TWO PAGES",
          "Sanal bellek sayfası ≠ flash sayfası",
          "A virtual-memory page is not a flash page",
          "<p>Aynı sözcük iki farklı katmanı anlatır. Sanal bellek sayfası sürecin adres uzayının "
          "birimidir ve page table ile RAM çerçevesine eşlenir; flash sayfası NAND'ın okuma/yazma "
          "birimidir ve bloğuyla birlikte silinir. Bir page fault disk I/O'sına yol açabilir, ama "
          "bu iki sayfa aynı şey değildir.</p>",
          "<p>The same word names two layers. A virtual-memory page is a unit of a process's "
          "address space, mapped by page tables to a RAM frame; a flash page is the NAND read/write "
          "unit and is erased with its block. A page fault may cause disk I/O, but the two pages "
          "are not the same object.</p>",
          terms=["FTL"]),
    slide("RAID · NEDİR / WHAT IT IS",
          "RAID bir donanım değil, bir yönetim teknolojisidir",
          "RAID is a technology, not a piece of hardware",
          "<p><b>RAID = Redundant Array of Independent Disks.</b> Birden fazla depolama aygıtını "
          "birlikte yönetme teknolojisidir; donanımla (denetleyici + firmware) veya yazılımla "
          "(OS + CPU) yapılabilir. Üç ihtiyaca hizmet eder: <b>performance</b>, <b>reliability</b>, "
          "<b>capacity</b> — ama hiçbir seviye üçünü aynı ölçüde karşılamaz.</p>"
          "<p>RAID, verinin disk içinde fiziksel olarak nasıl yazıldığını değil, <b>birden fazla "
          "aygıta nasıl dağıtılacağını</b> yönetir. Bu yüzden SSD'nin FTL, GC ve wear levelling "
          "işlerinin yerine geçmez: üç SSD'lik bir RAID'de her SSD kendi firmware'ini çalıştırmaya "
          "devam eder.</p>"
          "<p>Kurmak için ayrı kart almak <b>şart değil</b>: yazılımsal (OS + CPU), donanımsal "
          "(RAID denetleyici kartı) veya anakart üzerindeki firmware ile yapılabilir. Evdeki "
          "bilgisayara ikinci bir SSD takıp, OS desteğiyle kart almadan RAID 1 kurmak yeterlidir.</p>",
          "<p><b>RAID = Redundant Array of Independent Disks.</b> It is a technology for managing "
          "several storage devices together, implemented in hardware (controller + firmware) or in "
          "software (OS + CPU). It serves three needs — <b>performance</b>, <b>reliability</b>, "
          "<b>capacity</b> — and no level satisfies all three equally.</p>"
          "<p>RAID does not decide how data is physically written inside a drive; it decides "
          "<b>how data is spread across drives</b>. It therefore does not replace the SSD's FTL, "
          "GC or wear levelling: in a three-SSD RAID each SSD still runs its own firmware.</p>"
          "<p>No extra card is <b>required</b>: RAID can be software (OS + CPU), hardware (a RAID "
          "controller card) or onboard (motherboard firmware). Adding a second SSD to a home PC "
          "and creating RAID 1 with OS support is enough.</p>",
          terms=["RAID", "Parity", "FTL"],
          tables=[_raid_layers, _tbl_raid_tech, _tbl_raid_modes],
          qa=[("Evde ikinci bir SSD ile RAID 1 kurmak için kart almak gerekir mi?",
               "Hayır. Yazılımsal RAID (ör. Linux mdadm) OS ve CPU ile aynı işi yapar; kart yalnızca "
               "bir uygulama seçeneğidir.",
               "Do you need a controller card to build RAID 1 with a second SSD at home?",
               "No. Software RAID (e.g. Linux mdadm) does the same job with the OS and CPU; a card "
               "is only one way to implement it."),
              ("RAID, SSD'nin GC ve wear levelling işini devralır mı?",
               "Hayır. RAID dağıtım katmanıdır; FTL/GC/wear levelling her SSD'nin kendi "
               "firmware'inde kalır.",
               "Does RAID take over the SSD's GC and wear levelling?",
               "No. RAID is the distribution layer; FTL, GC and wear levelling stay in each SSD's "
               "firmware.")]),
    slide("RAID · SEVİYELER / LEVELS",
          "Numaralar versiyon değil, seviye",
          "The numbers are levels, not versions",
          "<p>RAID 5, RAID 1'in yeni sürümü değildir: her seviye, verinin birden fazla diske "
          "dağıtılması için farklı bir tasarımdır. Hepsini üç temel mekanizma kurar — "
          "<b>striping</b>, <b>mirroring</b>, <b>parity</b> — ve seviyeler bunların farklı "
          "kombinasyonlarıdır. Tıpkı FCFS, SJF ve Round Robin'in birbirinin versiyonu olmaması "
          "gibi: hangisinin seçileceğini sistemin ihtiyacı belirler.</p>",
          "<p>RAID 5 is not a newer RAID 1: each level is a different design for spreading data "
          "across drives. All of them are built from three primitives — <b>striping</b>, "
          "<b>mirroring</b>, <b>parity</b> — and the levels are combinations of those. Just as "
          "FCFS, SJF and Round Robin are not versions of each other: the system's need decides "
          "which one to pick.</p>",
          terms=["Striping", "Mirroring", "Parity", "RAID"],
          tables=[_raid_primitives, _tbl_raid_levels2],
          qa=[("RAID 5, RAID 1'in gelişmiş sürümü müdür?",
               "Hayır. Farklı mekanizmalar kullanırlar: RAID 1 aynalar, RAID 5 dağıtık parite "
               "kullanır. Seçim performans, kapasite ve tolerans ihtiyacına göre yapılır.",
               "Is RAID 5 an upgraded RAID 1?",
               "No. They use different mechanisms — RAID 1 mirrors, RAID 5 uses distributed "
               "parity — and the choice follows the need for performance, capacity or tolerance.")]),
    slide("RAID",
          "Bitler nereye gider, ne ayakta kalır",
          "Where the bits land, what survives",
          "<p>Şeritleme hız, aynalama güvenlik, parite daha az kapasite kaybıyla güvenlik verir. "
          "XOR kendi tersidir; bu yüzden kayıp blok kalanlardan kurulabilir.</p>",
          "<p>Striping buys throughput, mirroring buys safety, parity buys safety at a lower "
          "capacity cost. XOR is its own inverse, so a lost block can be rebuilt.</p>",
          terms=["RAID", "Parity"], defs=DEF_RAID, demo="raidall", video="v4",
          qa=[("RAID, yanlışlıkla silinen dosyayı kurtarır mı?",
               "Hayır. RAID bir disk arızasına karşı erişilebilirlik sağlar; silme ve bozulma her "
               "kopyaya yansır. Yedek ayrı bir şeydir.",
               "Does RAID protect a file from accidental deletion?",
               "No. RAID is availability after a drive failure; deletion and corruption hit every "
               "copy. That is what backups are for."),
              ("RAID 5'te küçük yazma neden 4 I/O?",
               "Eski veri + eski parite okunur, yeni veri + yeni parite yazılır.",
               "Why does a small write cost 4 I/Os on RAID 5?",
               "Read old data and parity; write new data and parity.")]),
    slide("RAID · YAPILANDIRMA / CONFIGURATION",
          "Aynı dört disk, farklı özellikler",
          "Same four disks, different properties",
          "<p>Dört adet 1 TB SSD aynı donanımdır; seçilen seviye kapasiteyi ve toleransı "
          "değiştirir. Diskler RAID ile birlikte satılmaz: RAID desteğini işletim sistemi veya "
          "denetleyici sağlar, sistem yöneticisi desteklenen seviyelerden birini seçer ve mekanizma "
          "o seviyenin kurallarını uygular. Aynı sunucuda farklı gruplar farklı seviyeler "
          "kullanabilir.</p>",
          "<p>The four 1 TB SSDs are the same hardware; the chosen level decides capacity and "
          "tolerance. Disks do not ship with RAID: the operating system or a controller provides "
          "RAID support, the administrator picks one of the supported levels, and the mechanism "
          "enforces that level's rules. One server can use different levels for different groups.</p>",
          terms=["RAID"],
          tables=[_tbl_raid_4disks, _raid_groups],
          qa=[("Dört 1 TB diskle RAID 5 kurarsak kaç TB kullanırız, kaç disk arızasına dayanır?",
               "3 TB kullanılır (n−1) ve 1 disk arızasına dayanır. Aynı dört disk RAID 10'da 2 TB "
               "verir ama daha hızlıdır.",
               "Four 1 TB disks in RAID 5: capacity and tolerance?",
               "3 TB usable (n−1) and one failure. The same disks in RAID 10 give 2 TB but more "
               "speed.")]),
    slide("RAID · NEDEN / WHY",
          "SSD hızlıysa neden RAID?",
          "If an SSD is fast, why RAID?",
          "<p>Hızlı olmak, arızalanmamak demek değildir. İki adet 1 TB SSD ile: <b>RAID 0</b> "
          "şeritler — 2 TB kullanılabilir, paralel erişim, ama tek disk arızasında her şey gider. "
          "<b>RAID 1</b> aynalar — 1 TB kullanılabilir, bir disk arızasına dayanır.</p>"
          "<p>Üç teknoloji birbirinin alternatifi değil, tamamlayıcısıdır: <b>HDD/SSD</b> veri "
          "fiziksel olarak nasıl saklanır, <b>dosya sistemi</b> mantıksal olarak nasıl düzenlenir, "
          "<b>RAID</b> birden fazla disk arasında nasıl dağıtılır.</p>",
          "<p>Being fast is not the same as being reliable. With two 1 TB SSDs: <b>RAID 0</b> "
          "stripes — 2 TB usable, parallel access, but one dead disk loses everything. "
          "<b>RAID 1</b> mirrors — 1 TB usable, survives one disk failure.</p>"
          "<p>The three technologies complement each other: <b>HDD/SSD</b> is how data is stored "
          "physically, the <b>file system</b> is how it is organised logically, <b>RAID</b> is how "
          "it is distributed across drives.</p>",
          terms=["RAID", "Parity"],
          tables=[_tbl_raid_who],
          qa=[("İki 1 TB SSD'yi RAID 0 yaparsak kaç TB kullanırız, arıza toleransı ne olur?",
               "2 TB kullanılır, arıza toleransı yoktur. RAID 1'de 1 TB kullanılır ve bir disk "
               "arızasına dayanır.",
               "Two 1 TB SSDs in RAID 0: capacity and fault tolerance?",
               "2 TB usable, no tolerance. RAID 1 gives 1 TB and survives one disk failure.")]),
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
    slide("I/O ADRESLEME / ADDRESSING",
          "Memory-mapped mı, port-mapped mı?",
          "Memory-mapped or port-mapped I/O?",
          "<p><b>MMIO:</b> cihaz register'ları CPU'nun adres uzayında görünür; normal load/store "
          "komutlarıyla erişilir. <b>Port-mapped:</b> ayrı bir port adres uzayı vardır ve "
          "<code>in</code>/<code>out</code> gibi özel komutlar gerekir. MMIO, cihaz verisinin RAM'de "
          "saklanması <b>değildir</b>; yalnızca register'ların adreslenme biçimidir.</p>",
          "<p><b>MMIO:</b> device registers appear in the CPU address space and are reached with "
          "ordinary load/store instructions. <b>Port-mapped:</b> a separate port space needs "
          "special <code>in</code>/<code>out</code> instructions. MMIO does <b>not</b> mean the "
          "device's data sits in ordinary RAM; it is an addressing technique for its registers.</p>",
          terms=["MMIO"],
          qa=[("“Memory-mapped” cihaz verisinin RAM'e kopyalandığı anlamına mı gelir?",
               "Hayır. Register'lar adres uzayında görünür; veri aktarımı DMA ile ayrıca yapılır.",
               "Does “memory-mapped” mean the device data is copied into RAM?",
               "No. The registers are addressable; the bulk data is moved by DMA separately.")]),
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
    slide("KERNEL I/O HİZMETLERİ / SERVICES",
          "Uygulama basit çağırır, çekirdek dört işi yapar",
          "The application calls once; the kernel does four jobs",
          "<p><b>Sürücüler</b> genel isteği cihaza özgü komuta çevirir. <b>Buffering</b> üretici ile "
          "tüketici arasındaki hız farkını yutar. <b>Caching</b> sık kullanılan veriyi bellekte "
          "tutup cihazı atlar. <b>Spooling</b> yavaş ve tek kullanıcılı bir cihazı (yazıcı) "
          "kuyruğa alır: üç yazdırma işi sıraya girer, uygulama beklemez.</p>",
          "<p><b>Drivers</b> translate a generic request into device-specific commands. "
          "<b>Buffering</b> absorbs the speed mismatch between producer and consumer. "
          "<b>Caching</b> keeps hot data in memory and skips the device. <b>Spooling</b> queues "
          "work for a slow exclusive device such as a printer: three jobs wait in line while the "
          "application moves on.</p>",
          terms=["Spooling"],
          qa=[("Yazıcı meşgulken üç iş kuyruğa girdi. Hangi mekanizma?",
               "Spooling. Buffering ve caching farklı işler yapar.",
               "A printer is busy and three jobs queue up. Which mechanism?",
               "Spooling; buffering and caching do different jobs.")]),
    slide("KATMANLAR · KİM NE YAPIYOR? / WHO DOES WHAT",
          "Aynı yazmada hangi katman neyi yapar?",
          "Which layer does what in the same write?",
          "<p>Bir yazma isteği uygulamadan fiziksel hücreye inerken sorumluluk el değiştirir: her "
          "katmanın tek bir işi ve tek bir sahibi vardır. Alttaki ikinci tablo, adı geçen "
          "mekanizmaların kime ait olduğunu gösterir — sınavda 'kim yapar?' sorusunun cevabı budur.</p>",
          "<p>A write request hands responsibility down from the application to the physical cell: "
          "each layer owns one job. The second table shows who owns each mechanism — the answer to "
          "'who does it?' in an exam.</p>",
          tables=[_tbl_components, _tbl_mechanisms],
          qa=[("FTL ve GC kimin sorumluluğunda?",
               "SSD'nin kendi yazılımında (firmware). OS bunları görmez; yalnızca TRIM ile boş "
               "alanı bildirir.",
               "Who owns the FTL and GC?",
               "The SSD's own firmware. The OS never sees them; it only reports freed space via TRIM.")]),
    slide("AÇILIŞ / BOOT",
          "Güç düğmesinden hazır işletim sistemine",
          "From the power button to a running OS",
          "<p><b>Güç</b> → <b>UEFI/BIOS</b> donanımı başlatır, önyükleme aygıtını seçer → "
          "<b>bootloader</b> (GRUB) çekirdeği yükler → <b>kernel</b> sürücüleri ve dosya "
          "sistemlerini bağlar → <b>init/systemd</b> kullanıcı alanını başlatır. Dosya sistemleri "
          "ancak çekirdek çalıştıktan sonra <b>bağlanır (mount)</b>: bootloader, kernel'den <b>önce</b> "
          "çalışır. (Firmware ve bootloader ihtiyaç duydukları dosyaları — EFI bölümü, /boot — "
          "kendi basit okuyucularıyla okur.)</p>",
          "<p><b>Power</b> → <b>UEFI/BIOS</b> initialises hardware and picks a boot device → "
          "<b>bootloader</b> (GRUB) loads the kernel → <b>kernel</b> brings up drivers and mounts "
          "file systems → <b>init/systemd</b> starts user space. File systems are <b>mounted</b> only "
          "after the kernel runs: the bootloader runs <b>before</b> the kernel. (The firmware and the "
          "bootloader read the few files they need — the EFI partition, /boot — with their own "
          "simple readers.)</p>",
          terms=["Bootloader"],
          qa=[("Hangisi çekirdekten önce olur: bootloader'ın çalışması mı, dosya sistemlerinin "
               "bağlanması mı?",
               "Bootloader. Dosya sistemlerini çekirdek başladıktan sonra kendisi bağlar.",
               "Which happens before the kernel: the bootloader running or the file systems being "
               "mounted?",
               "The bootloader; the kernel mounts the file systems after it starts.")]),
    slide("TEKRAR / RECAP",
          "Akılda kalacak dört soru",
          "Four questions to leave with",
          f"<ol><li>4 KB rastgele okuma neden {_A['total']:.0f} ms sürer? <i>(V1)</i></li>"
          "<li>Aynı kuyrukta altı politika neden farklı toplam verir; SSTF neden aç bırakabilir? <i>(V2)</i></li>"
          "<li>Flash'ta neden yerinde yazma yok; GC ve wear leveling neyi çözer? <i>(V3)</i></li>"
          "<li>RAID neyi korur, neyi korumaz? <i>(V4)</i></li>"
          "<li>DMA'nın CPU'ya faydası nedir? <i>(V5)</i></li>"
          "<li>Bir write() hangi katmanlardan geçer, ne zaman kalıcıdır? <i>(V6)</i></li></ol>",
          f"<ol><li>Why does a random 4 KB read take {_A['total']:.0f} ms? <i>(V1)</i></li>"
          "<li>Why do six policies give six totals on one queue, and why can SSTF starve? <i>(V2)</i></li>"
          "<li>Why can flash not overwrite in place; what do GC and wear levelling solve? <i>(V3)</i></li>"
          "<li>What does RAID protect against, and what not? <i>(V4)</i></li>"
          "<li>What does DMA buy the CPU? <i>(V5)</i></li>"
          "<li>Which layers does a write() pass, and when is it durable? <i>(V6)</i></li></ol>",
          say_tr=["Bu altı soruyu sözlü sorun; her birinin cevabı parantezdeki videodadır."],
          say_en=["Ask these six orally; each answer is in the video in brackets."]),
]

DEMOS = {"disk": demo_disk, "access": demo_access, "sched": demo_scheduling,
         "flash": demo_flash, "raid": demo_raid, "raidall": demo_raid_all, "fsteps": demo_flash_steps, "free": demo_free_space, "starve": demo_starvation, "io": demo_io,
         "chs": demo_chs}


# ------------------------------------------------------------------ sections
# The topic tabs show the same slides as Lecture Mode, so both views always agree.
TABS = [
    ("1 Disk & Access Time", ("Bir 4 KB okuma neden 13 ms?", "Why does a 4 KB read cost 13 ms?"),
     ["WEEK 11 · DEPOLAMA / STORAGE", "ERİŞİM SÜRESİ / ACCESS TIME", "GEOMETRİ / GEOMETRY"]),
    ("2 Scheduling", ("Altı politika, tek kuyruk", "Six policies, one queue"),
     ["DİSK ZAMANLAMA / DISK SCHEDULING", "ZAMANLAMA · ADALET / FAIRNESS",
      "ZAMANLAMA · KARŞILAŞTIRMA / COMPARISON", "SSTF · STARVATION"]),
    ("3 Flash / SSD", ("Sayfa yaz, blok sil, çöp topla", "Write a page, erase a block, collect garbage"),
     ["FLASH / SSD", "FLASH · NEDEN BÖYLE? / WHY", "FLASH · ÇÖP TOPLAMA / GC",
      "FLASH · DOLULUK / FULLNESS", "FLASH · WEAR LEVELING", "HDD ↔ SSD",
      "İKİ ANLAMDA SAYFA / TWO PAGES"]),
    ("4 RAID", ("RAID seviyeleri, parite ve kurtarma", "RAID levels, parity and recovery"),
     ["RAID · NEDİR / WHAT IT IS", "RAID · SEVİYELER / LEVELS", "RAID",
      "RAID · YAPILANDIRMA / CONFIGURATION", "RAID · NEDEN / WHY"]),
    ("5 I/O", ("CPU kimin için bekliyor?", "What is the CPU waiting for?"),
     ["I/O SİSTEMLERİ / I/O SYSTEMS", "I/O ADRESLEME / ADDRESSING"]),
    ("6 Kernel I/O & Boot", ("Bir write() aşağı inerken; açılışta yukarı çıkarken",
                             "A write() going down; the boot coming up"),
     ["KERNEL I/O", "KERNEL I/O HİZMETLERİ / SERVICES",
      "KATMANLAR · KİM NE YAPIYOR? / WHO DOES WHAT", "AÇILIŞ / BOOT"]),
]
# widget keys of each demo inside the tabs (kept stable for students' sessions and the tests)
DEMO_TAB_KEYS = {"disk": "tab1_disk", "access": "tab1", "chs": "tab1_chs", "sched": "tab2",
                 "starve": "tab2_starve", "flash": "tab3", "fsteps": "tab3_steps",
                 "free": "tab3_free", "raidall": "tab4", "raid": "tab4_bits", "io": "tab5"}


def _slide_no(kicker):
    return next(i for i, s in enumerate(SLIDES) if s["kicker"] == kicker) + 1


def _kicker(s):
    k = s["kicker"]
    if en_only():                       # "ERİŞİM SÜRESİ / ACCESS TIME" → "ACCESS TIME"
        k = " · ".join(part.split(" / ")[-1] for part in k.split(" · "))
    return k


def render_section(s, key, seen=None, level="###"):
    """Title, text, definitions, terms, demo, video, tables and links of one slide.
    seen (a set) skips a demo, video or link already shown higher up in the same tab."""
    st.markdown(f"<div style='color:{ACCENT};font-weight:700;letter-spacing:.08em;"
                f"font-size:.78rem'>{_kicker(s)}</div>", unsafe_allow_html=True)
    st.markdown(f"{level} {s['title_en'] if en_only() else s['title_tr']}")
    if not en_only():
        st.markdown(f"<div style='color:{MUTED};font-size:1.05rem;font-weight:600;"
                    f"margin-top:-.6rem'>{s['title_en']}</div>", unsafe_allow_html=True)
    st.markdown(body(s["body_tr"], s["body_en"]), unsafe_allow_html=True)
    if s.get("defs"):
        def_card(*s["defs"])
    render_terms(s.get("terms"))

    def first(kind, name):
        if seen is None:
            return True
        if (kind, name) in seen:
            return False
        seen.add((kind, name))
        return True

    if s.get("demo") and first("demo", s["demo"]):
        st.markdown("<div class='demo-label'>" + ("LIVE DEMO" if en_only() else "CANLI DEMO · LIVE DEMO")
                    + "</div>", unsafe_allow_html=True)
        DEMOS[s["demo"]](key=key if seen is None else DEMO_TAB_KEYS[s["demo"]])
    if s.get("video") and first("video", s["video"]):
        video_block(s["video"], key)
    for tb in s.get("tables", []):
        st.markdown(tb() if callable(tb) else tb, unsafe_allow_html=True)
    if s.get("yt") and first("yt", s["yt"]):
        y = YT[s["yt"]]
        st.markdown("**" + L("Harici anlatım", "External explainer") + "**")
        render_youtube(f"{key}_{s['yt']}", y[1], y[0], y[2])


def render_tab(n):
    label, (sub_tr, sub_en), kickers = TABS[n]
    nums = [_slide_no(k) for k in kickers]
    st.subheader(L(sub_tr, sub_en))
    st.caption(L(f"Ders Modu'ndaki slayt {nums[0]}–{nums[-1]} ile aynı içerik; demolar burada da canlı.",
                 f"The same content as slides {nums[0]}–{nums[-1]} in Lecture Mode; the demos are live "
                 f"here too."))
    seen = set()
    for j, k in enumerate(kickers):
        s = SLIDES[_slide_no(k) - 1]
        if j:
            st.divider()
        render_section(s, f"tab{n + 1}", seen, level="####")
        if s.get("qa"):
            with st.expander("❓ " + L("Kendini sına", "Check yourself"), expanded=False):
                for q_tr, a_tr, q_en, a_en in s["qa"]:
                    st.markdown(f"**{L('Soru', 'Q')}:** {note(q_tr, q_en)}", unsafe_allow_html=True)
                    st.markdown(f"**{L('Cevap', 'A')}:** {note(a_tr, a_en)}", unsafe_allow_html=True)


# ------------------------------------------------------------------ deck
def render_deck():
    key = "w11_slide_idx"
    st.session_state.setdefault(key, 0)
    n = len(SLIDES)
    i = max(0, min(st.session_state[key], n - 1))
    s = SLIDES[i]

    render_section(s, f"deck{i}")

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
     [f"{_A['rot']:.2f}", f"{_A['rev']:.2f}", f"{ACCESS_REF['seek']:.2f}", f"{_A['total']:.2f}"], 0,
     f"Bir tur 60 000 ÷ 7 200 = {_A['rev']:.2f} ms; ortalama yarım tur = {_A['rev']:.2f} ÷ 2 = {_A['rot']:.2f} ms.",
     f"One revolution is 60 000 ÷ 7 200 = {_A['rev']:.2f} ms; half of it is {_A['rot']:.2f} ms."),
    (f"Head {SCHED_REF['head']}, kuyruk {_Q}. FCFS toplam hareket?",
     f"Head {SCHED_REF['head']}, queue {_Q}. FCFS total movement?",
     [str(_T[p][2]) for p in ("SSTF", "SCAN", "FCFS", "C-SCAN")], 2,
     "+".join(map(str, _T["FCFS"][1])) + f" = {_T['FCFS'][2]} (geliş sırası).",
     "+".join(map(str, _T["FCFS"][1])) + f" = {_T['FCFS'][2]} (arrival order)."),
    ("Aynı kuyrukta SSTF toplamı?",
     "SSTF total on the same queue?",
     [str(_T[p][2]) for p in ("SSTF", "LOOK", "C-LOOK", "FCFS")], 0,
     "+".join(map(str, _T["SSTF"][1])) + f" = {_T['SSTF'][2]} (her adımda en yakın istek).",
     "+".join(map(str, _T["SSTF"][1])) + f" = {_T['SSTF'][2]} (closest request each time)."),
    ("Flash'ta 4 KB'lik sayfayı yerinde güncelleyememenizin nedeni?",
     "Why can a 4 KB flash page not be updated in place?",
     ["Sayfa çok küçük / The page is too small",
      "Programlama yalnızca 1→0 yapabilir / Programming only turns bits 1→0",
      "FTL yavaş / The FTL is slow", "ECC"], 1,
     "0→1 ancak blok silme ile mümkündür.", "Turning bits back to 1 requires a block erase."),
    ("RAID 5 şeridi: A1, A2, A3 ve P1 = A1 ⊕ A2 ⊕ A3. Disk 1 ölürse A2 nasıl kurtarılır?",
     "A RAID 5 stripe holds A1, A2, A3 and P1 = A1 ⊕ A2 ⊕ A3. Disk 1 dies: how is A2 rebuilt?",
     ["P1 ⊕ A1 ⊕ A3", "P1 ⊕ A1", "A1 ⊕ A3", "Yedekten / From backup"], 0,
     "XOR kendi tersidir: kalan üç bloğun XOR'u kayıp bloğu verir. Parite üç bloktan "
     "hesaplandığı için A3 de gerekir.",
     "XOR is its own inverse: the XOR of the three surviving blocks gives the lost one. "
     "The parity covers three blocks, so A3 is needed too."),
    (f"{IO_REF['sectors']} sector × {IO_REF['per']} µs transferde DMA'nın CPU yükü yaklaşık?",
     f"CPU overhead of DMA on an {IO_REF['sectors']} × {IO_REF['per']} µs transfer?",
     [f"{_IO['dma']['overhead']} µs", f"{_IO['intr']['overhead']} µs", f"{_IO['poll']['overhead']} µs", "0 µs"], 0,
     f"{DMA_SETUP_US} µs kurulum + {IO_REF['isr']} µs ISR = {_IO['dma']['overhead']} µs (interrupt: "
     f"{_IO['intr']['overhead']} µs, polling: {_IO['poll']['overhead']} µs).",
     f"{DMA_SETUP_US} µs setup + {IO_REF['isr']} µs ISR = {_IO['dma']['overhead']} µs (interrupts: "
     f"{_IO['intr']['overhead']} µs, polling: {_IO['poll']['overhead']} µs)."),
    ("Sabit ve sonlu bir kuyrukta SSTF bir isteği aç bırakır mı?",
     "Does SSTF starve a request in a fixed, finite queue?",
     ["Hayır, yalnızca bekleme uzar / No, the wait only grows",
      "Evet, her zaman / Yes, always",
      "Yalnızca kafa 0'daysa / Only if the head is at 0",
      "SSTF hiçbir zaman bekletmez / SSTF never delays anyone"], 0,
     "Starvation için sürekli gelen yakın istekler gerekir; sonlu kuyruk eninde sonunda biter.",
     "Starvation needs a continuous stream of nearby requests; a finite queue always drains."),
    ("GC'nin temizlediği blokta sayfaların %50'si canlıysa write amplification kaçtır?",
     "If half of the pages in the block GC cleans are live, what is the write amplification?",
     [f"{1 / (1 - 0.5):.2f}", "1.50", "1.00", "4.00"], 0,
     f"WA = 1 / (1 − u) = 1 / (1 − 0.5) = {1 / (1 - 0.5):.2f}: her host sayfası için bir GC kopyası.",
     f"WA = 1 / (1 − u) = 1 / (1 − 0.5) = {1 / (1 - 0.5):.2f}: one GC copy per host page."),
    ("Wear leveling ne yapar?", "What does wear levelling do?",
     ["Aşınmayı bloklara dağıtır / Spreads the wear across blocks",
      "Toplam yazmayı azaltır / Reduces the total writes",
      "Ölü sayfaları geri kazanır / Reclaims dead pages",
      "Bozuk sektörleri onarır / Repairs bad sectors"], 0,
     "Aşınmayı önlemez, dağıtır. Ölü sayfaları geri kazanmak GC'nin işidir.",
     "It does not prevent wear, it spreads it. Reclaiming dead pages is GC's job."),
    ("Dört adet 1 TB disk RAID 5 ile kaç TB kullanılabilir alan verir?",
     "How much usable space do four 1 TB disks give in RAID 5?",
     [f"{raid_numbers('5', 4, 1)[0]['usable']} TB", "4 TB", "2 TB", "1 TB"], 0,
     "(n − 1) × 1 TB = (4 − 1) × 1 TB = 3 TB; bir diskin kapasitesi pariteye gider.",
     "(n − 1) × 1 TB = (4 − 1) × 1 TB = 3 TB; one disk's worth goes to parity."),
    ("RAID 1 yanlışlıkla silinen bir dosyayı geri getirir mi?",
     "Does RAID 1 bring back an accidentally deleted file?",
     ["Hayır, silme iki kopyaya da yansır / No, the delete reaches both copies",
      "Evet, ayna diskten / Yes, from the mirror",
      "Yalnızca RAID 5'te / Only in RAID 5",
      "Yalnızca SSD'de / Only on SSDs"], 0,
     "RAID disk arızasına karşı erişilebilirlik sağlar; yedek değildir.",
     "RAID gives availability after a disk failure; it is not a backup."),
    ("Memory-mapped I/O ne demektir?", "What does memory-mapped I/O mean?",
     ["Cihaz register'ları CPU adres uzayında görünür / Device registers appear in the CPU address space",
      "Cihaz verisi RAM'e kopyalanır / The device data is copied into RAM",
      "in/out komutları gerekir / It needs in/out instructions",
      "DMA'nın diğer adıdır / It is another name for DMA"], 0,
     "Register'lara normal load/store ile erişilir; in/out port-mapped I/O içindir.",
     "Registers are reached with ordinary load/store; in/out belongs to port-mapped I/O."),
    ("Yazıcı meşgulken üç yazdırma işi sırada bekliyor. Hangi çekirdek hizmeti?",
     "The printer is busy and three print jobs wait in line. Which kernel service?",
     ["Spooling", "Caching", "Buffering", "Polling"], 0,
     "Spooling yavaş ve tek kullanıcılı cihaz için işleri kuyruğa alır.",
     "Spooling queues jobs for a slow, exclusive device."),
    ("Açılışta hangisi önce çalışır?", "Which runs first during boot?",
     ["Bootloader (GRUB)", "Kernel", "init/systemd",
      "Dosya sistemlerinin bağlanması / Mounting the file systems"], 0,
     "Firmware → bootloader → kernel → dosya sistemleri bağlanır → init/systemd.",
     "Firmware → bootloader → kernel → file systems mounted → init/systemd."),
]


def render_quiz():
    st.markdown("**" + L("Hızlı kontrol", "Quick check") + f" · {len(QUIZ)} " +
                L("soru", "questions") + "**")
    score = answered = 0
    for i, (q_tr, q_en, opts, ans, why_tr, why_en) in enumerate(QUIZ):
        q = q_en if en_only() else (q_tr if q_tr == q_en else f"{q_tr}  \n{q_en}")
        # options written as "tr / en" show only the English half in English mode
        shown = {o: (o.split(" / ", 1)[1] if en_only() and " / " in o else o) for o in opts}
        choice = st.radio(q, opts, index=None, format_func=lambda o: shown[o], key=f"w11_q{i}")
        if choice is not None:
            answered += 1
            if opts.index(choice) == ans:
                score += 1
                st.success(why_en if en_only() else f"{why_tr} / {why_en}")
            else:
                st.error((f"Doğrusu: **{opts[ans]}**. {why_tr}" if not en_only()
                          else f"Correct answer: **{shown[opts[ans]]}**. {why_en}"))
    if answered == len(QUIZ):
        st.info(f"{score}/{len(QUIZ)} — " + L("yanlışların videosunu tekrar izleyin.",
                                              "re-watch the video for the ones you missed."))
    if st.button(L("Sıfırla", "Reset"), key="w11_qreset"):
        for i in range(len(QUIZ)):
            st.session_state[f"w11_q{i}"] = None
        st.rerun()


# ------------------------------------------------------------------ entry
def render():
    st.header("💾 Week 11 — " + L("Depolama ve I/O", "Storage & I/O Systems"))
    st.caption(L("Aynı dört katman: uygulama kodu → kernel → sitede çalıştır → sonuç. "
                 "Her slaytta kapalı eğitmen paneli, video ve hesap adımları vardır.",
                 "Same four layers: application code → kernel → run it on the site → result. "
                 "Every slide has collapsed instructor notes, a video and the worked steps."))

    tabs = st.tabs(["🎓 Lecture Mode"] + [label for label, _, _ in TABS] + ["🎬 Videos", "✍️ Quiz"])
    with tabs[0]:
        render_deck()
    for n in range(len(TABS)):
        with tabs[n + 1]:
            render_tab(n)
    with tabs[len(TABS) + 1]:
        secs = sum(int(m) * 60 + int(s) for _, _, dur, _ in VIDEO_FILES.values()
                   for m, s in [dur.split(":")])
        st.subheader(L(f"{len(VIDEO_FILES)} klip · toplam {round(secs / 60)} dk",
                       f"{len(VIDEO_FILES)} clips · {round(secs / 60)} min total"))
        for code in VIDEO_FILES:
            stem, title, dur, sub = VIDEO_FILES[code]
            render_video(code, "videos", label=f"{code.upper()} · {title} · {dur} — {L(*sub)}")
            st.divider()
        st.markdown("**" + L("Harici anlatımlar", "External explainers") + "**")
        render_youtube("videos_dex", YT["dextutor"][1], YT["dextutor"][0], YT["dextutor"][2])
        render_youtube("videos_vru", YT["vrushali"][1], YT["vrushali"][0], YT["vrushali"][2])
    with tabs[len(TABS) + 2]:
        recap = SLIDES[-1]
        st.markdown("**" + L(recap["title_tr"], recap["title_en"]) + "**")
        st.markdown(body(recap["body_tr"], recap["body_en"]), unsafe_allow_html=True)
        st.divider()
        render_quiz()


def main():
    """Standalone entry point (not used when imported by app.py)."""
    st.set_page_config(page_title="Week 11 · Storage & I/O", layout="wide", page_icon="💾")
    with st.sidebar:
        st.radio("Eğitmen notları", ["Türkçe + EN", "English"], key="notes_lang")
    render()


if __name__ == "__main__":
    main()
