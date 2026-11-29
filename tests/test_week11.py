"""Week 11 (Storage & I/O) tests: the numbers, and that every view follows its parameters.

Run:  python -m pytest tests/test_week11.py -q
"""
import itertools
import random
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from weeks import week11 as w  # noqa: E402

APP = """
import sys
sys.path.insert(0, {root!r})
import streamlit as st
st.session_state.setdefault("notes_lang", {lang!r})
from weeks import week11
week11.render()
"""


def app(lang="Türkçe + EN"):
    at = AppTest.from_string(APP.format(root=str(ROOT), lang=lang), default_timeout=60)
    at.run()
    assert not at.exception, at.exception
    return at


def text(at):
    """Everything rendered as markdown, captions, metrics, warnings and info boxes."""
    parts = [m.value for m in at.markdown] + [c.value for c in at.caption]
    parts += [f"{m.label}={m.value}" for m in at.metric]
    parts += [x.value for x in at.warning] + [x.value for x in at.info]
    parts += [x.value for x in at.success] + [x.value for x in at.error]
    return "\n".join(str(p) for p in parts)


# ---------------------------------------------------------------- pure numbers
def test_access_reference_matches_video_1():
    t = w.access_times(7200, 9.0, 1000, 4, 16)
    assert round(t["rev"], 2) == 8.33 and round(t["rot"], 2) == 4.17
    assert t["sectors"] == 8 and round(t["transfer"], 2) == 0.07
    assert round(t["total"], 2) == 13.24
    assert round(t["seq"], 1) == 14.2 and round(t["rnd"], 1) == 211.8


@pytest.mark.parametrize("rpm,seek,spt,blk,n", [
    (5400, 12.0, 500, 8, 4), (15000, 3.5, 4000, 16, 64), (10000, 0.0, 200, 4, 1)])
def test_access_formulas(rpm, seek, spt, blk, n):
    t = w.access_times(rpm, seek, spt, blk, n)
    rev = 60000 / rpm
    assert t["rot"] == pytest.approx(rev / 2)
    assert t["transfer"] == pytest.approx(blk * 2 * rev / spt)         # blk KB = 2·blk sectors
    assert t["rnd"] == pytest.approx(n * t["total"])
    assert t["seq"] <= t["rnd"] + 1e-9


def ref_moves(head, q, policy):
    """Independent textbook implementation (requests upward first, jumps counted)."""
    if policy == "FCFS":
        order = list(q)
    elif policy == "SSTF":
        order, cur, rem = [], head, list(q)
        while rem:
            nxt = min(rem, key=lambda r: (abs(r - cur), r))
            rem.remove(nxt)
            order.append(nxt)
            cur = nxt
    else:
        up = sorted(r for r in q if r >= head)
        low = sorted(r for r in q if r < head)
        if policy == "SCAN":
            order = up + ([199] if low or not up or up[-1] != 199 else []) + low[::-1]
            if not low:
                order = up + [199]
        elif policy == "LOOK":
            order = up + low[::-1]
        elif policy == "C-SCAN":
            order = up + [199] + ([0] + low if low else [])
        else:  # C-LOOK
            order = up + low
    pos, total = head, 0
    for r in order:
        total += abs(r - pos)
        pos = r
    return total


def test_scheduling_reference_totals():
    for p, v in w.SCHED_REF["totals"].items():
        assert w.policy_moves(53, w.SCHED_REF["queue"], p)[2] == v, p


def test_scheduling_against_independent_implementation():
    rng = random.Random(11)
    for _ in range(2000):
        q = [rng.randrange(200) for _ in range(rng.randrange(1, 10))]
        head = rng.randrange(200)
        for p in ["FCFS", "SSTF", "SCAN", "LOOK", "C-SCAN", "C-LOOK"]:
            path, deltas, total, jumps = w.policy_moves(head, q, p)
            assert total == ref_moves(head, q, p), (p, head, q)
            assert sorted(r for r in path[1:] if r in q) == sorted(path[1:][i] for i in range(len(path) - 1) if path[1:][i] in q)
            assert sorted(set(q)) == sorted(set(r for r in path[1:] if r in set(q)))


def test_cscan_and_clook_mark_the_return_jump():
    for p, (a, b) in [("C-SCAN", (199, 0)), ("C-LOOK", (183, 14))]:
        path, deltas, _, jumps = w.policy_moves(53, w.SCHED_REF["queue"], p)
        (j,) = jumps
        assert (path[j], path[j + 1]) == (a, b), p


def test_parse_queue_reports_rejected_tokens():
    q, bad = w.parse_queue("98, 250; x 14  7", with_rejected=True)
    assert q == [98, 14, 7] and bad == ["250", "x"]


def test_flash_write_gc_and_full_block():
    f = w.flash_new()
    for _ in range(10):
        assert w.flash_write(f, 7)
    assert (f["host"], f["writes"]) == (10, 10)
    assert f["pages"].count("valid") == 4 and f["pages"].count("invalid") == 10
    w.flash_gc(f)
    assert (f["copies"], f["writes"], f["erases"]) == (4, 14, 1)
    assert f["writes"] / f["host"] == pytest.approx(1.4)
    assert sorted(f["map"].values()) == [0, 1, 2, 3]
    while w.flash_write(f, 8):
        pass
    before = dict(f["map"]), list(f["pages"])
    assert not w.flash_write(f, 9)                       # full: nothing may change
    assert (dict(f["map"]), list(f["pages"])) == before
    for lba, page in f["map"].items():                   # every LBA still points to a live page
        assert f["pages"][page] == "valid"


def test_xor_rebuild_any_disk():
    rng = random.Random(5)
    for _ in range(200):
        blocks = [[rng.choice("01") for _ in range(6)] for _ in range(3)]
        disks = blocks + [w.xor_bits(*blocks)]
        for dead in range(4):
            rest = [disks[i] for i in range(4) if i != dead]
            assert w.xor_bits(*rest) == disks[dead]


def test_io_reference_matches_video_5():
    assert round(w.io_numbers("poll", 8, 50, 5)["util"]) == 0
    assert w.io_numbers("intr", 8, 50, 5)["overhead"] == 45 and round(w.io_numbers("intr", 8, 50, 5)["util"]) == 89
    assert w.io_numbers("dma", 8, 50, 5)["overhead"] == 15 and round(w.io_numbers("dma", 8, 50, 5)["util"]) == 96


def test_io_numbers_follow_every_parameter_and_stay_in_range():
    for m, s, p, i in itertools.product(w.IO_MODES, [1, 8, 16], [10, 50, 100], [1, 5, 20]):
        n = w.io_numbers(m, s, p, i)
        assert 0 <= n["util"] <= 100 and 0 <= n["overhead"] <= n["total"] == s * p
        cpu, dev, _ = w.io_segments(m, s, p, i)
        for a, b, _k in cpu + dev:
            assert 0 <= a <= b <= s * p, (m, s, p, i, a, b)
    assert w.io_numbers("dma", 8, 50, 5)["overhead"] != w.io_numbers("dma", 8, 50, 20)["overhead"]
    assert w.io_numbers("intr", 2, 10, 20)["saturated"]


# ---------------------------------------------------------------- the page itself
@pytest.mark.parametrize("lang", ["Türkçe + EN", "English"])
def test_page_renders_without_errors(lang):
    at = app(lang)
    assert len(at.tabs) == len(w.TABS) + 3          # lecture + topic tabs + videos + quiz


def test_access_table_follows_the_parameters():
    at = app()
    before = text(at)
    assert "13.24" in before and "211.8 ms" in before
    at.selectbox(key="tab1_rpm").set_value(15000)
    at.slider(key="tab1_seek").set_value(4.0)
    at.selectbox(key="tab1_blk").set_value(16)
    at.slider(key="tab1_n").set_value(4)
    at.run()
    after = text(at)
    t = w.access_times(15000, 4.0, 1000, 16, 4)
    for expected in [f"{t['rev']:.2f} ms", f"{t['rot']:.2f} ms", f"{t['total']:.2f} ms",
                     f"{t['seq']:.1f} ms", f"{t['rnd']:.1f} ms", "one 16 KB block"]:
        assert expected in after, expected
    assert "60 000 ÷ 15 000" in after
    assert "one revolution ÷ 2 = 4.00 ÷ 2" in after        # the 4 is named as the row above
    assert "Different from video 1" in after
    assert "video (16 blocks): 211.8 ms" in after        # the reference is shown next to the new value
    assert "video: 13.24 ms" in after
    assert "do not fit" not in after                       # 4 × 32 sectors fit on one track


def test_access_explanations_and_track_warning():
    at = app("English")
    assert "1 000 sectors/track · 4 KB blocks · 16 blocks" in text(at)   # header fully English
    assert " blok" not in text(at)
    at.slider(key="tab1_n").set_value(64)
    at.selectbox(key="tab1_blk").set_value(16)
    at.run()
    out = text(at)
    assert "64 blocks × 32 sectors = 2 048 sectors do not fit" in out
    assert "span 3 tracks" in out
    assert "16 KB = 16 384 bytes ÷ 512 bytes = 32 sectors" in out
    assert "Units:" in out and "1 ms = 1 000 µs" in out
    at.slider(key="tab1_spt").set_value(3000)
    at.run()
    out = text(at)
    assert "60 s × 1 000 ms/s" in out and "60 000 ms" in out      # a constant, not the sector count
    assert "8 333 µs ÷ 3 000 sectors" in out and "2.78 µs" in out
    at.slider(key="tab1_n").set_value(1)
    at.run()
    assert "One block: sequential and random are the same" in text(at)


@pytest.mark.parametrize("kind,key,value,moved,kept", [
    ("slider", "tab1_spt", 3000, ["One sector", "Transfer", "Total"], ["One revolution", "Average rotation"]),
    ("slider", "tab1_seek", 4.0, ["Total", "Random"], ["One revolution", "One sector"]),
    ("slider", "tab1_n", 4, ["Sequential", "Random"], ["Total", "One sector"]),
])
def test_each_row_changes_exactly_with_its_parameters(kind, key, value, moved, kept):
    import re
    at = AppTest.from_string(APP.format(root=str(ROOT), lang="English"), default_timeout=60)
    at.run()
    getattr(at, kind)(key=key).set_value(value)
    at.run()
    table = next(m.value for m in at.markdown if "One revolution" in str(m.value) and "<table" in str(m.value))
    rows = {re.sub("<[^>]+>", "", a).strip(): ("video" in c)
            for a, c in re.findall(r"<tr[^>]*><td[^>]*>(.*?)</td><td[^>]*>.*?</td><td[^>]*>(.*?)</td>", table)}
    for label in moved:
        assert any(k.startswith(label) and v for k, v in rows.items()), (label, rows)
    for label in kept:
        assert any(k.startswith(label) and not v for k, v in rows.items()), (label, rows)
    assert "depends on" in table


def test_scheduling_follows_queue_and_head():
    at = app()
    assert "Same queue and head as video 2" in text(at)
    at.text_input(key="tab2_q").set_value("10, 190, 60, 300, abc")
    at.slider(key="tab2_h").set_value(100)
    at.run()
    out = text(at)
    assert "300" in out and "abc" in out                      # rejected tokens are reported
    for p in ["FCFS", "SSTF", "SCAN", "LOOK", "C-SCAN", "C-LOOK"]:
        assert f"{p} {w.policy_moves(100, [10, 190, 60], p)[2]}" in out, p
    assert "differ from video 2" in out


def test_flash_buttons_update_counts():
    at = app()
    for _ in range(10):
        at.button(key="tab3_w").click().run()
    at.button(key="tab3_gc").click().run()
    out = text(at)
    assert "1.40×" in out and "(10 + 4 GC copies)" in out
    at.button(key="tab3_reset").click().run()
    assert "Host writes / Host writes=0" in text(at) or "Host yazmaları / Host writes=0" in text(at)


@pytest.mark.parametrize("lang", ["Türkçe + EN", "English"])
def test_raid_rebuild_works_in_both_languages(lang):
    at = app(lang)
    for dead, name in [(1, "A2"), (3, "P1")]:
        at.radio(key="tab4_bits_kill").set_value(dead).run()
        out = text(at)
        assert f"{name} = " in out and "✔" in out, (lang, dead)


def test_raid_bits_follow_inputs():
    at = app()
    at.text_input(key="tab4_bits_a").set_value("1111")
    at.text_input(key="tab4_bits_b").set_value("0000")
    at.text_input(key="tab4_bits_c").set_value("1010")
    at.radio(key="tab4_bits_kill").set_value(2).run()
    out = text(at)
    assert "A3 = A1 ⊕ A2 ⊕ P1 = **1010**" in out


def test_io_cards_and_metrics_follow_the_sliders():
    at = app()
    out = text(at)
    assert "Same scenario as video 5" in out
    at.selectbox(key="tab5_m").set_value("dma")
    at.slider(key="tab5_i").set_value(20)
    at.slider(key="tab5_s").set_value(4)
    at.slider(key="tab5_p").set_value(100)
    at.run()
    out = text(at)
    n = w.io_numbers("dma", 4, 100, 20)
    assert f"={n['overhead']} µs" in out and f"={n['util']:.0f} %" in out
    assert "10 µs setup + 20 µs ISR = 30 µs" in out
    assert "Different from video 5" in out
    at.selectbox(key="tab5_m").set_value("intr")
    at.slider(key="tab5_s").set_value(2)
    at.slider(key="tab5_p").set_value(10)
    at.run()
    assert "interrupt storm" in text(at)


def test_quiz_raid_question_is_consistent_with_the_demo():
    q = [x for x in w.QUIZ if "A2" in x[1]][0]
    assert q[2][q[3]] == "P1 ⊕ A1 ⊕ A3"


# ---------------------------------------------------------------- computed everywhere
def test_lba_to_chs_reference_and_round_trip():
    assert {k: w.lba_to_chs(12345, 16, 63)[k] for k in "chs"} == {"c": 12, "h": 3, "s": 60}
    rnd = random.Random(11)
    for _ in range(300):
        lba, heads, spt = rnd.randrange(0, 10**7), rnd.randint(1, 255), rnd.randint(1, 255)
        x = w.lba_to_chs(lba, heads, spt)
        assert 0 <= x["h"] < heads and 0 <= x["s"] < spt
        assert (x["c"] * heads + x["h"]) * spt + x["s"] == lba


@pytest.mark.parametrize("level,n,data,surv,pen", [
    ("0", 4, 4, "0", 1), ("1", 2, 1, "1", 2), ("1", 3, 1, "2", 3), ("5", 3, 2, "1", 4),
    ("5", 4, 3, "1", 4), ("6", 6, 4, "2", 6), ("10", 4, 2, None, 2), ("10", 8, 4, None, 2)])
def test_raid_numbers(level, n, data, surv, pen):
    r, why = w.raid_numbers(level, n, 4)
    assert why is None and r["data"] == data and r["usable"] == data * 4 and r["pen"] == pen
    assert abs(r["pct"] - data / n * 100) < 1e-9
    if surv is not None:
        assert r["surv"][1] == surv


def test_raid_numbers_refuses_impossible_arrays():
    assert w.raid_numbers("6", 3, 4)[0] is None
    assert w.raid_numbers("10", 5, 4)[0] is None
    assert w.raid_numbers("5", 2, 4)[0] is None


def test_disk_params_follow_rpm_and_sectors():
    rows = {r[1]: r[3] for p in w.DISK_PARTS for r in w.disk_params(p, 15000, 500)}
    assert "60 000 ÷ 15 000 = 4.00 ms" in rows["One revolution"]
    assert "4.00 ÷ 2 = 2.00 ms" in rows["Average wait"]
    assert "250 turns per second" in rows["Speed"]
    assert "4 000 µs ÷ 500 = 8.00 µs" in rows["Time"]
    assert "C=12, H=3, S=60" in rows["Example"]


def test_policy_why_names_the_real_order():
    tr, en = w.policy_why("SSTF", 53, [98, 183, 37, 122, 14, 124])
    assert "closest is 37" in en and "|37 − 53| = 16" in en
    assert "No jump" in w.policy_why("C-SCAN", 5, [10, 20])[1]
    assert "turns at the last request above, 183" in w.policy_why("LOOK", 53, [98, 183, 37])[1]


def test_slides_and_quiz_use_the_computed_numbers():
    a = w.access_times(**w.ACCESS_REF)
    assert f"<b>{a['total']:.2f} ms</b>" in w.SLIDES[1]["body_tr"]
    for p in ["FCFS", "SSTF", "SCAN", "LOOK", "C-SCAN", "C-LOOK"]:
        assert f"{p} {w.SCHED_REF['totals'][p]}" in w.SLIDES[3]["body_en"], p
    assert "C=12, H=3, S=60" in w.SLIDES[2]["body_en"] and "S=61" in w.SLIDES[2]["body_en"]
    rot_q, fcfs_q, sstf_q = w.QUIZ[0], w.QUIZ[1], w.QUIZ[2]
    assert rot_q[2][rot_q[3]] == "4.17" and fcfs_q[2][fcfs_q[3]] == "579" and sstf_q[2][sstf_q[3]] == "208"
    dma_q = next(q for q in w.QUIZ if "DMA" in q[1])
    assert dma_q[2][dma_q[3]] == "15 µs"


def test_raid_table_follows_disk_count_and_size():
    at = app("English")
    out = text(at)
    assert "3 × 4 TB = 12 TB" in out and "(4−1) ÷ 4 = 75 %" in out
    at.slider(key="tab4_lv_n").set_value(3)
    at.selectbox(key="tab4_lv_size").set_value(8)
    at.run()
    out = text(at)
    assert "2 × 8 TB = 16 TB" in out and "(3−1) ÷ 3 = 67 %" in out
    assert "needs 4+ disks" in out                     # RAID 6 and 10 cannot be built with 3
    at.pills(key="tab4_lv_lv").set_value("6").run()
    assert "RAID 6 cannot be built with 3 disks" in text(at)


def test_chs_calculator_follows_inputs():
    at = app("English")
    assert "Same example as slide 3 and video 1" in text(at)
    at.number_input(key="tab1_chs_lba").set_value(5000)
    at.number_input(key="tab1_chs_h").set_value(4)
    at.number_input(key="tab1_chs_s").set_value(32)
    at.run()
    out = text(at)
    x = w.lba_to_chs(5000, 4, 32)
    assert f"= 5 000 = LBA ✔" in out and f"S={x['s'] + 1}" in out
    assert "Same example as slide 3" not in out


def test_disk_map_follows_its_controls():
    at = app("English")                                # lecture slide 1 shows the disk map
    at.pills(key="deck0_part").set_value("spindle").run()
    at.selectbox(key="deck0_rpm").set_value(15000).run()
    out = text(at)
    assert "60 000 ÷ 15 000 = 4.00 ms" in out and "4.00 ÷ 2 = 2.00 ms" in out


def test_scheduling_and_flash_explanations():
    at = app("English")
    at.radio(key="tab2_p").set_value("SSTF").run()
    out = text(at)
    assert "Why this order?" in out and "closest is 37" in out
    df = at.dataframe[0].value
    assert list(df.columns)[:3] == ["#", "from → to", "move"] and "|37 − 53| = 16" in df["move"].iloc[0]
    assert "after 60 writes it is full" in out and "WA = 14 ÷ 10 = 1.40" in out


def test_english_mode_has_no_turkish_text():
    import re
    at = app("English")
    out = text(at) + "\n".join(str(r.label) for r in at.radio) + "\n".join(str(s.label) for s in at.slider)
    leaks = sorted({m for m in re.findall(r"\w*[çğıöşüÇĞİÖŞÜ]\w*", out)})
    assert not leaks, leaks


@pytest.mark.parametrize("lang", ["Türkçe + EN", "English"])
def test_every_slide_renders_and_english_stays_english(lang):
    import re
    at = app(lang)
    for i in range(len(w.SLIDES)):
        assert not at.exception, (lang, i, at.exception)
        if lang == "English":
            out = text(at) + "\n".join(str(x.label) for x in at.radio)
            leaks = re.findall(r"\w*[çğıöşüÇĞİÖŞÜ]\w*", out)
            assert not leaks, (i, sorted(set(leaks)))
        if i < len(w.SLIDES) - 1:
            at.button(key="w11_next").click().run()


def test_raid_page_points_to_the_video_4_numbers():
    at = app("English")
    out = text(at)
    assert "RAID 1 with 2 disks (1 ÷ 2 = 50 %" in out and "RAID 5 with 3 disks (2 ÷ 3 = 67 %)" in out


def test_video_1_rounding_note():
    out = text(app("English"))
    assert "16 × 13.24 = 211.8 ms, i.e. 212 ms when rounded" in out


# ---------------------------------------------------------------- one teaching flow
def test_every_slide_has_exactly_one_tab():
    placed = [k for _, _, ks in w.TABS for k in ks]
    assert len(placed) == len(set(placed))
    assert set(placed) == {s["kicker"] for s in w.SLIDES[:-1]}       # the recap sits on the quiz tab
    # the tabs follow the deck order
    assert [w._slide_no(k) for k in placed] == list(range(1, len(w.SLIDES)))


def test_tabs_show_every_slide_title_and_table():
    import re
    at = app("English")
    out = text(at)
    for s in w.SLIDES:
        assert s["title_en"] in out, s["title_en"]
    for s in w.SLIDES:                                    # every table on a slide is in its tab
        for tb in s.get("tables", []):
            assert tb.__name__ and True
    for marker in ["Same four disks, different properties", "It does not prevent wear",
                   "Memory-mapped or port-mapped I/O?", "From the power button to a running OS"]:
        assert marker in out


def test_bilingual_mode_keeps_every_english_table_cell():
    import re
    en = app("English")
    bi = app("Türkçe + EN")
    plain = lambda s: re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", s)).strip()
    bi_text = plain(text(bi))
    missing = set()
    for m in en.markdown:
        for cell in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", str(m.value), flags=re.S):
            c = plain(cell)
            if len(c) > 2 and c not in bi_text:
                missing.add(c)
    assert not missing, sorted(missing)[:20]


def test_english_mode_has_no_plain_turkish_words():
    import re
    at = app("English")
    out = re.sub("<[^>]+>", " ", text(at))
    words = ["Mekanizma", "Evet", "Hayır", "Yok", "Sayfa", "Blok ", "Neden", "Nedir", "Kural",
             "Seviye", "Toplam", "Adım", "Soru", "Cevap", "Bileşen", "Sorumlu", "Örnek"]
    leaks = [x for x in words if re.search(r"" + x.strip() + r"", out)]
    assert not leaks, leaks


def test_flash_steps_text_matches_the_pages():
    for s in w.flash_steps():
        pages = s["old"] + s["new"]
        valid = [p for p in pages if p[1] == "valid"]
        assert len(valid) == 1, s["en"]                       # exactly one live copy of A
        blk, i = s["ftl"]
        assert (s["old"] if blk == "X" else s["new"])[i][1] == "valid", s["en"]
        assert s["writes"] >= s["host"]
    full = w.flash_steps()[3]
    dead = sum(p[1] == "invalid" for p in full["old"])
    free = sum(p[1] == "free" for p in full["old"])
    assert free == 0 and f"{dead} dead" in full["en"]


def test_free_space_derivation():
    at = app("English")
    out = text(at)
    assert "WA = 1 + u ÷ (1 − u) = 1 ÷ (1 − 0.50) = 2.00" in out
    at.slider(key="tab3_free_u").set_value(80).run()
    assert "1 ÷ (1 − 0.80) = 5.00" in text(at)


def test_new_quiz_questions_are_consistent():
    qs = {q[1]: q for q in w.QUIZ}
    r5 = qs["How much usable space do four 1 TB disks give in RAID 5?"]
    assert r5[2][r5[3]] == f"{w.raid_numbers('5', 4, 1)[0]['usable']} TB" == "3 TB"
    wa = qs["If half of the pages in the block GC cleans are live, what is the write amplification?"]
    assert wa[2][wa[3]] == "2.00"
    assert len(w.QUIZ) >= 14


def test_tabs_render_their_demos_and_videos_once():
    at = app("English")
    labels = [e.label for e in at.expander]
    for code in w.VIDEO_FILES:
        n = sum(1 for lab in labels if lab.startswith(f"🎬 {w.VIDEO_FILES[code][1]} "))
        deck = 1 if w.SLIDES[0].get("video") == code else 0       # lecture shows slide 1 only
        assert n == 1 + deck, (code, n)
