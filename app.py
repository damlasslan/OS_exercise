import os
import sys
import json
import zipfile
import shutil
import subprocess
import tempfile
import urllib.request
import html as html_mod
from pathlib import Path

import pandas as pd
import streamlit as st

from weeks.week11 import render as render_week11

OSTEP_URL = "https://github.com/remzi-arpacidusseau/ostep-homework/archive/refs/heads/master.zip"
BASE_DIR = Path(__file__).parent
ASSETS = BASE_DIR / "assets"
# Store the downloaded OSTEP backend in /tmp on Streamlit Cloud.
# This avoids cross-device move errors with Streamlit's mounted source tree.
OSTEP_DIR = Path(tempfile.gettempdir()) / "ostep-homework"

st.set_page_config(page_title="OS Exercise Lab", page_icon="🧠", layout="wide")

CSS = """
<style>
.block-container {padding-top: 1.7rem; padding-bottom: 2rem; max-width: 1200px;}
.big-card {border: 1px solid #E5E7EB; border-radius: 18px; padding: 20px; background: #F8FAFC; margin: 8px 0 16px 0;}
.small {font-size: 0.92rem; color:#4B5563;}
.slide-card {border:1px solid #CBD5E1; border-radius:24px; padding:28px 32px; background:white; margin:18px 0 14px 0; box-shadow:0 6px 24px rgba(15,23,42,.06);}
.slide-kicker {font-size:.82rem; letter-spacing:.08em; text-transform:uppercase; color:#64748B; font-weight:700;}
.slide-title {font-size:2rem; line-height:1.15; font-weight:800; margin:.35rem 0 1rem 0; color:#0F172A;}
.slide-body {font-size:1.08rem; line-height:1.65; color:#334155;}
.flow {font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; background:#F8FAFC; border:1px dashed #94A3B8; padding:14px 18px; border-radius:14px; font-weight:700; text-align:center; margin:12px 0;}
.demo-label {display:inline-block;background:#0F172A;color:#fff;padding:5px 10px;border-radius:999px;font-size:.78rem;font-weight:700;margin-bottom:6px;}
.nav-caption {text-align:center;color:#64748B;font-size:.9rem;margin-top:.35rem;}
.layers {display:flex; gap:6px; flex-wrap:wrap; margin:0 0 4px 0;}
.layer {padding:4px 12px; border-radius:999px; font-size:.75rem; font-weight:700; letter-spacing:.04em; border:1px solid #CBD5E1; color:#94A3B8; background:#fff;}
.layer.on.app {background:#2563EB; color:#fff; border-color:#2563EB;}
.layer.on.os {background:#0D9488; color:#fff; border-color:#0D9488;}
.layer.on.run {background:#D97706; color:#fff; border-color:#D97706;}
.layer.on.res {background:#6D4AA8; color:#fff; border-color:#6D4AA8;}
.code-label {font-size:.8rem; font-weight:700; letter-spacing:.04em; text-transform:uppercase; margin:6px 0 2px 0;}
.code-label.app {color:#2563EB;}
.code-label.os {color:#0D9488;}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# OSTEP backend
# ---------------------------------------------------------------------------
@st.cache_resource(show_spinner="Downloading the OSTEP simulators (first run only)...")
def _download_ostep():
    """Download OSTEP once per server. cache_resource also serialises concurrent
    first clicks, so two students cannot delete each other's half-copied folder."""
    marker = OSTEP_DIR / "cpu-intro" / "process-run.py"
    if marker.exists():
        return True
    if OSTEP_DIR.exists():
        shutil.rmtree(OSTEP_DIR, ignore_errors=True)
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        zip_path = td_path / "ostep.zip"
        urllib.request.urlretrieve(OSTEP_URL, zip_path)
        with zipfile.ZipFile(zip_path, "r") as z:
            z.extractall(td_path)
        extracted = td_path / "ostep-homework-master"
        if not extracted.exists():
            raise RuntimeError("OSTEP archive was downloaded, but its extracted folder was not found.")
        # copytree works even when source and destination are on different mounts.
        shutil.copytree(extracted, OSTEP_DIR)
    if not marker.exists():
        raise RuntimeError("OSTEP repository was copied, but process-run.py is missing.")
    return True


def ensure_ostep():
    try:
        _download_ostep()
        return True, "OSTEP repository is available."
    except Exception as e:  # not cached, so the next click retries
        return False, f"Could not download OSTEP repository: {e}"


def run_ostep(folder, script, args):
    ok, msg = ensure_ostep()
    if not ok:
        return False, msg, ""
    cwd = OSTEP_DIR / folder
    cmd = [sys.executable, script] + args
    try:
        p = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, timeout=20)
        output = p.stdout.strip()
        err = p.stderr.strip()
        if p.returncode != 0:
            return False, "Command failed.", output + "\n" + err
        return True, "Command completed.", output
    except Exception as e:
        return False, "Execution error.", str(e)


def output_box(text):
    # st.code keeps column alignment and never interprets `$...$` as math.
    st.code(text or "(no output)", language="text")


def scenario_card(title, observe, explain):
    st.markdown(f"""
    <div class='big-card'>
    <h4>{title}</h4>
    <p><b>Observe:</b> {observe}</p>
    <p><b>Explain:</b> {explain}</p>
    </div>
    """, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Scheduling visualizer
# ---------------------------------------------------------------------------
def gantt_fcfs(jobs):
    t=0; rows=[]; metrics=[]
    for name, arrival, burst in sorted(jobs, key=lambda x:(x[1],x[0])):
        if t < arrival: t = arrival
        start=t; end=t+burst; t=end
        rows.append((name,start,end))
        metrics.append({"Process":name,"Start":start,"Finish":end,"Waiting":start-arrival,"Turnaround":end-arrival,"Response":start-arrival})
    return rows, pd.DataFrame(metrics)

def gantt_sjf(jobs):
    jobs=[dict(name=n,arrival=a,burst=b,remaining=b) for n,a,b in jobs]
    t=0; rows=[]; metrics=[]; done=set()
    while len(done)<len(jobs):
        avail=[j for j in jobs if j["arrival"]<=t and j["name"] not in done]
        if not avail:
            t=min(j["arrival"] for j in jobs if j["name"] not in done); continue
        j=sorted(avail, key=lambda x:(x["burst"],x["arrival"],x["name"]))[0]
        start=t; end=t+j["burst"]; t=end; done.add(j["name"])
        rows.append((j["name"],start,end))
        metrics.append({"Process":j["name"],"Start":start,"Finish":end,"Waiting":start-j["arrival"],"Turnaround":end-j["arrival"],"Response":start-j["arrival"]})
    return rows, pd.DataFrame(metrics)

def gantt_rr(jobs, q, trace=None):
    """trace (optional list) receives (start, ready queue after the pick) at every scheduling decision."""
    jobs={n:{"arrival":a,"burst":b,"remaining":b,"first":None,"finish":None} for n,a,b in jobs}
    t=0; rows=[]; ready=[]; seen=set()
    def add_arrivals():
        for n,j in sorted(jobs.items(), key=lambda kv:(kv[1]["arrival"],kv[0])):
            if j["arrival"]<=t and n not in seen and j["remaining"]>0:
                ready.append(n); seen.add(n)
    while any(j["remaining"]>0 for j in jobs.values()):
        add_arrivals()
        if not ready:
            t=min(j["arrival"] for n,j in jobs.items() if j["remaining"]>0 and n not in seen)
            add_arrivals()
        n=ready.pop(0); j=jobs[n]
        if trace is not None: trace.append((t, list(ready)))
        if j["first"] is None: j["first"]=t
        run=min(q,j["remaining"]); start=t; end=t+run; rows.append((n,start,end)); t=end; j["remaining"]-=run
        add_arrivals()
        if j["remaining"]>0: ready.append(n)
        else: j["finish"]=t
    metrics=[]
    for n,j in jobs.items():
        metrics.append({"Process":n,"Start":j["first"],"Finish":j["finish"],"Waiting":j["finish"]-j["arrival"]-j["burst"],"Turnaround":j["finish"]-j["arrival"],"Response":j["first"]-j["arrival"]})
    return rows, pd.DataFrame(metrics)

def render_gantt(rows):
    max_t=max(e for _,_,e in rows) if rows else 0
    html="<div style='display:flex;align-items:center;gap:2px;width:100%;margin:12px 0;'>"
    colors={"P1":"#DBEAFE","P2":"#DCFCE7","P3":"#FEF3C7","P4":"#FCE7F3","P5":"#EDE9FE"}
    for name,start,end in rows:
        w=max(4, (end-start)/max_t*100)
        html += f"<div style='width:{w}%;background:{colors.get(name,'#E5E7EB')};border:1px solid #CBD5E1;border-radius:8px;padding:10px 2px;text-align:center;font-weight:700;'>{name}<br><span class='small'>{start}-{end}</span></div>"
    html += "</div>"
    st.markdown(html, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Reusable demos (used by Lecture Mode and by the numbered tabs)
# ---------------------------------------------------------------------------
def render_process_demo(key_prefix, p0=(1, 0), p1=(4, 100), switch="SWITCH_ON_IO", show_cmd_open=False):
    c1,c2,c3,c4 = st.columns(4)
    with c1: p0_len = st.number_input("P0 instructions", 1, 20, p0[0], key=f"{key_prefix}_p0len", help=PARAM_HELP["len"])
    with c2: p0_cpu = st.slider("P0 CPU probability", 0, 100, p0[1], key=f"{key_prefix}_p0cpu", help=PARAM_HELP["cpu"])
    with c3: p1_len = st.number_input("P1 instructions", 1, 20, p1[0], key=f"{key_prefix}_p1len", help=PARAM_HELP["len"])
    with c4: p1_cpu = st.slider("P1 CPU probability", 0, 100, p1[1], key=f"{key_prefix}_p1cpu", help=PARAM_HELP["cpu"])
    options = ["SWITCH_ON_IO", "SWITCH_ON_END"]
    sw = st.selectbox("Switch behavior", options, index=options.index(switch), key=f"{key_prefix}_switch", help=PARAM_HELP["switch"])
    render_param_explainer()
    cmd_args=["-l", f"{p0_len}:{p0_cpu},{p1_len}:{p1_cpu}", "-S", sw, "-c", "-p"]
    with st.expander("Show the OSTEP command", expanded=show_cmd_open):
        st.code("python cpu-intro/process-run.py " + " ".join(cmd_args), language="bash")
    if st.button("▶ Run process-state simulation", type="primary", key=f"{key_prefix}_run_process"):
        ok,msg,out=run_ostep("cpu-intro", "process-run.py", cmd_args)
        (st.success if ok else st.error)(msg)
        output_box(out)
        st.caption("OSTEP prints BLOCKED for the WAITING state. An asterisk (*) marks the step where an I/O completes.")


SCHED_POLICY_HELP = {
    "FCFS": "**Who came first?** First-Come, First-Served: the process that arrived first runs to completion; no interruption.",
    "SJF": "**Who has the shortest job?** Shortest Job First (non-preemptive): when the CPU is free, the waiting process with the shortest burst runs to completion.",
    "Round Robin": "**Who is next in the queue?** Each process runs for at most one quantum, then goes to the end of the ready queue if it still has work. "
                   "It does not favour short jobs; it favours turn-taking.",
}


def schedule_explain(chosen, rows, policy, q, trace=None):
    """Per-tick grid and a why-table for a schedule (rows = (name, start, end) segments)."""
    arrival = {n: a for n, a, b in chosen}
    burst = {n: b for n, a, b in chosen}
    finish = {}
    for n, a, e in rows:
        finish[n] = max(finish.get(n, 0), e)
    total = max(finish.values()) if finish else 0
    run_at = ["idle"] * total
    for n, a, e in rows:
        for t in range(a, e):
            run_at[t] = n
    grid = {}
    for n in arrival:
        grid[n] = ["" if t < arrival[n] else ("RUN" if run_at[t] == n else ("done" if t >= finish[n] else "READY"))
                   for t in range(total)]
    grid["CPU"] = ["—" if x == "idle" else x for x in run_at]
    queue_at = dict(trace or [])
    if policy == "Round Robin":
        grid["Ready queue (after the pick)"] = [" ".join(queue_at[t]) or "empty" if t in queue_at else "" for t in range(total)]
    events = [""] * total
    for n in arrival:
        if arrival[n] < total:
            events[arrival[n]] += f"{n} arrives "
    why, prev = [], None
    done_left = dict(burst)
    for i, (n, st_, en) in enumerate(rows):
        nxt = rows[i + 1][0] if i + 1 < len(rows) else None
        waiting = [m for m in arrival if m != n and arrival[m] <= st_ and finish[m] > st_]
        if prev and prev[2] < st_:
            why.append((prev[2], st_, "idle", "No process has arrived yet: the CPU is idle."))
        if prev and prev[0] == n and prev[2] == st_:
            pick = f"Its quantum ended at {st_}, but the ready queue is empty → {n} continues (no context switch)"
        elif policy == "FCFS":
            pick = f"Arrived at {arrival[n]}, earliest among the waiting processes" if waiting else "No other process is waiting"
        elif policy == "SJF":
            pick = (f"Shortest burst ({burst[n]}) among the waiting processes ({', '.join(f'{m}: {burst[m]}' for m in waiting)})"
                    if waiting else "No other process is waiting")
        else:
            pick = (f"Head of the ready queue (queue: {' '.join([n] + list(dict(trace or []).get(st_, [])))})"
                    if waiting else "No other process is waiting")
        done_left[n] -= en - st_
        if done_left[n] == 0:
            end = f"finishes its burst of {burst[n]} at {en}"
        else:
            end = f"uses its full quantum of {q} and still needs {done_left[n]} → goes to the end of the ready queue"
            if en < total:
                events[en] += f"⏱ {n} stays (queue empty) " if nxt == n else f"⏱ {n} out → {nxt} "
        late = [m for m in arrival if m != n and st_ < arrival[m] < en]
        note = (f" {', '.join(late)} arrived meanwhile and {'waits' if len(late) == 1 else 'wait'}: " +
                ("no preemption in this policy." if policy != "Round Robin" else "the running process keeps the CPU until its quantum ends.")) if late else ""
        why.append((st_, en, n, f"{pick}; {end}.{note}"))
        prev = (n, st_, en)
    grid["Events"] = events
    return pd.DataFrame(grid, index=[str(t) for t in range(total)]).T, why


def render_schedule_explain(chosen, rows, metrics, policy, q, trace=None):
    grid, why = schedule_explain(chosen, rows, policy, q, trace)
    st.markdown("**Tick by tick** — one column per time unit")
    colors = {"RUN": "#BBF7D0", "READY": "#FEF08A"}
    st.dataframe(grid.style.map(lambda v: f"background-color: {colors[v]}" if v in colors else ""), width="stretch")
    st.caption("RUN = on the CPU · READY = arrived and waiting for the CPU (uses no CPU) · empty = not arrived yet · done = finished.")
    with st.expander("❓ Why did this happen? — every block of the Gantt chart explained", expanded=True):
        trs = "".join(f"<tr><td style='padding:4px 8px;white-space:nowrap'>{a}–{b}</td><td style='white-space:nowrap'><b>{n}</b></td>"
                      f"<td style='padding:4px 8px'>{html_mod.escape(w)}</td></tr>" for a, b, n, w in why)
        st.markdown("<table style='width:100%;border-collapse:collapse;font-size:.88rem'><tr style='background:#F1F5F9'>"
                    "<th style='padding:4px 8px;text-align:left'>Time</th><th style='text-align:left'>On CPU</th>"
                    "<th style='text-align:left'>Why?</th></tr>" + trs + "</table>", unsafe_allow_html=True)
    arrival = {n: a for n, a, b in chosen}
    burst = {n: b for n, a, b in chosen}
    lines = [f"**{r.Process}**: turnaround {r.Finish} − {arrival[r.Process]} = {r.Turnaround} · "
             f"waiting {r.Turnaround} − {burst[r.Process]} = {r.Waiting} · response {r.Start} − {arrival[r.Process]} = {r.Response}"
             for r in metrics.itertuples()]
    with st.expander("How are the metrics calculated?", expanded=False):
        st.markdown("- **Turnaround** = finish − arrival: total time in the system\n"
                    "- **Waiting** = turnaround − burst: time spent READY, not running\n"
                    "- **Response** = first start − arrival: how long until the process first got the CPU\n\n" + "\n\n".join(lines))


DEFAULT_JOBS = [("P1",0,8),("P2",1,4),("P3",2,2),("P4",3,5)]

def render_scheduling_demo(key_prefix, jobs=None, n_jobs=4, policy="FCFS", quantum=2):
    jobs = list(jobs or DEFAULT_JOBS)
    jobs += DEFAULT_JOBS[len(jobs):]
    n = st.radio("Number of processes", [2, 3, 4], index=[2, 3, 4].index(n_jobs), horizontal=True, key=f"{key_prefix}_n")
    chosen=[]
    cols=st.columns(4)
    for idx,(name,a,b) in enumerate(jobs[:4]):
        with cols[idx]:
            if idx < n:
                st.markdown(f"**{name}**")
                ar=st.number_input(f"{name} arrival",0,20,a,key=f"{key_prefix}_ar{name}",
                                   help="The time unit at which the process enters the ready queue.")
                bu=st.number_input(f"{name} burst",1,30,b,key=f"{key_prefix}_bu{name}",
                                   help="CPU burst: how many time units of CPU the process needs in total.")
                chosen.append((name,ar,bu))
    st.caption("**Arrival** = when the process becomes READY (enters the ready queue). "
               "**Burst** = how many time units of CPU work it needs. Time is in abstract units (think ms).")
    pols = ["FCFS", "SJF", "Round Robin"]
    pol=st.radio("Policy", pols, index=pols.index(policy), horizontal=True, key=f"{key_prefix}_policy")
    st.caption(SCHED_POLICY_HELP[pol])
    q=st.slider("Time Quantum (Round Robin)",1,10,quantum,key=f"{key_prefix}_quantum", disabled=pol!="Round Robin")
    st.caption("Quantum = the maximum CPU time per turn; a process that finishes earlier releases the CPU at once."
               if pol == "Round Robin" else "The quantum is used only by Round Robin.")
    if st.button("▶ Run scheduling simulation", type="primary", key=f"{key_prefix}_run_sched"):
        trace = []
        if pol=="FCFS": rows,metrics=gantt_fcfs(chosen)
        elif pol=="SJF": rows,metrics=gantt_sjf(chosen)
        else: rows,metrics=gantt_rr(chosen, q, trace)
        render_gantt(rows)
        render_schedule_explain(chosen, rows, metrics, pol, q, trace)
        st.dataframe(metrics, hide_index=True, width="stretch")
        c1,c2,c3=st.columns(3)
        c1.metric("Average waiting time", f"{metrics['Waiting'].mean():.2f}")
        c2.metric("Average turnaround time", f"{metrics['Turnaround'].mean():.2f}")
        c3.metric("Average response time", f"{metrics['Response'].mean():.2f}")


def render_thread_demo(key_prefix, backend_open=False):
    initial=st.number_input("Shared counter initial value", 0, 100, 5, key=f"{key_prefix}_counter")
    mode=st.radio("Execution pattern", ["Safe execution", "Interleaved race"], horizontal=True, key=f"{key_prefix}_mode")
    if mode=="Safe execution":
        rows=[("T1","LOAD",initial), ("T1","ADD",initial+1), ("T1","STORE",initial+1),
              ("T2","LOAD",initial+1), ("T2","ADD",initial+2), ("T2","STORE",initial+2)]
        final=initial+2; expected=initial+2
    else:
        rows=[("T1","LOAD",initial), ("T2","LOAD",initial), ("T1","ADD",initial+1),
              ("T2","ADD",initial+1), ("T1","STORE",initial+1), ("T2","STORE",initial+1)]
        final=initial+1; expected=initial+2
    st.table(pd.DataFrame(rows, columns=["Thread","Step","Value seen/written"]))
    c1,c2=st.columns(2)
    c1.metric("Expected final value", expected)
    c2.metric("Actual final value", final)
    if final==expected:
        st.success("No update was lost.")
        st.caption("T1 finishes its read-modify-write sequence before T2 reads the shared value.")
    else:
        st.error("Lost update: both threads used the same old value. This is a data race.")
        st.caption("Both threads read the same old value before either STORE completes, so one increment is overwritten.")
    with st.expander("Run the real OSTEP x86.py backend", expanded=backend_open):
        st.caption("Two threads run threads-intro/simple-race.s. The counter starts at 0, so the correct result is 2. "
                   "The final value is the leftmost number on the last line.")
        interval=st.slider("Interrupt interval (-i)",1,10,1,key=f"{key_prefix}_interval")
        cmd_args=["-p","simple-race.s","-t","2","-i",str(interval),"-M","2000","-c"]
        st.code("python threads-intro/x86.py " + " ".join(cmd_args), language="bash")
        if st.button("▶ Run OSTEP thread simulation", key=f"{key_prefix}_run_thread"):
            ok,msg,out=run_ostep("threads-intro", "x86.py", cmd_args)
            (st.success if ok else st.error)(msg)
            output_box(out)
            if ok:
                lines=[l for l in out.splitlines() if l.strip() and l.strip()[0].isdigit()]
                if lines:
                    val=lines[-1].split()[0]
                    (st.success if val=="2" else st.error)(f"Final counter value: {val} (expected 2)")


# ---------------------------------------------------------------------------
# Lecture Mode content
# ---------------------------------------------------------------------------
@st.cache_data
def _load_manifest(path_str, mtime):
    data = json.loads(Path(path_str).read_text(encoding="utf-8"))
    return {f"{e['code']}_{e['board']}": e for e in data}


def board_manifest():
    # keyed on the file's modification time, so a redeploy with new boards is picked up
    path = ASSETS / "board" / "manifest.json"
    if not path.exists():
        return {}
    return _load_manifest(str(path), path.stat().st_mtime)


# ---------------------------------------------------------------------------
# Glossary: expansion and definition of each mechanism (shown on slides)
# ---------------------------------------------------------------------------
GLOSSARY = {
    "FCFS": ("First-Come, First-Served", "Runs ready jobs in arrival order. Non-preemptive: a running job keeps the CPU until it finishes or blocks."),
    "SJF": ("Shortest Job First", "Picks the ready job with the shortest (predicted) CPU burst. Non-preemptive in our examples."),
    "SRTF": ("Shortest Remaining Time First", "Preemptive SJF: at every arrival it compares remaining times and preempts the running job if the newcomer is shorter."),
    "RR": ("Round Robin", "Each ready job runs for at most one time quantum, then goes to the back of the ready queue."),
    "Quantum": ("Time quantum (time slice)", "The maximum CPU time a job may use per turn in Round Robin. A job that finishes earlier releases the CPU immediately."),
    "Preemption": ("Preemption", "The OS takes the CPU away from a job that could still run (timer interrupt or a more urgent arrival)."),
    "Context switch": ("Context switch", "Saving the registers of the running thread and restoring another thread's registers. Useful, but it costs CPU time."),
    "Convoy effect": ("Convoy effect", "Short jobs stuck behind one long job in FCFS, so average waiting time grows."),
    "Priority": ("Priority scheduling", "The ready job with the highest priority runs first. Can be preemptive or non-preemptive."),
    "Starvation": ("Starvation", "A ready job waits indefinitely because others are always chosen first."),
    "Aging": ("Aging", "Gradually raising the priority of a job that has waited long, to prevent starvation."),
    "MLFQ": ("Multi-Level Feedback Queue", "Several priority queues; a job moves down when it uses its full slice and is periodically boosted back to the top."),
    "Thread": ("Thread", "An execution flow inside a process. Threads of one process share memory but each has its own registers, stack and state."),
    "Main thread": ("Main thread (T0)", "The first thread of a process; it runs main(). Here it creates T1 and T2 and waits for them in pthread_join() — like a parent process that waits for its children with wait()."),
    "Thread pool": ("Thread pool", "A fixed set of threads created up front and reused: each takes the next job from a shared queue, avoiding the cost of creating a thread per job."),
    "DMA": ("Direct Memory Access", "Hardware that copies data between a device and memory without the CPU executing a copy loop; an interrupt tells the CPU when it is done."),
    "Blocking call": ("Blocking call", "A call such as read() or sleep() that can make the thread wait (BLOCKED) without using the CPU."),
    "pthread_join": ("pthread_join()", "Makes the calling thread wait (BLOCKED) until the given thread has finished."),
    "Mutex": ("Mutual exclusion lock", "Only one thread at a time may hold it; others trying to lock it wait (WAITING)."),
    "Spinlock": ("Spinlock", "A lock whose waiters keep RUNNING in a loop, re-checking until it is free: no sleep, but it burns CPU."),
    "Semaphore": ("Semaphore", "A counter of permits: wait() takes one or sleeps (BLOCKED) if none is left; post() returns one and wakes a waiter."),
    "Transaction": ("Database transaction", "A group of reads and writes that the database applies atomically and in isolation (all or nothing)."),
    "Lost update": ("Lost update", "Two read-modify-write sequences overlap and one write overwrites the other."),
    "Real-time": ("Real-time scheduling", "Correctness depends on finishing before a deadline, not only on the result."),
    "SCHED_FIFO": ("POSIX real-time FIFO policy", "Fixed-priority, preemptive policy: the highest-priority runnable thread runs until it blocks or yields."),
    "Deadline": ("Deadline", "The latest time by which a job must finish; missing it is a failure in a real-time system."),
    "WCET": ("Worst-Case Execution Time", "The longest time a task can take; needed to prove that deadlines are met."),
    "Priority inversion": ("Priority inversion", "A high-priority thread waits for a lock held by a low-priority thread, while a medium-priority thread keeps the low one off the CPU."),
    "Priority inheritance": ("Priority inheritance", "A lock holder temporarily inherits the priority of the highest-priority thread waiting for that lock."),
    "Race condition": ("Race condition (check-then-act)", "The result depends on timing: two workers check a condition, both see it true, both act."),
    "Atomic": ("Atomic operation", "Happens as one indivisible step; no other worker can observe or act in the middle of it."),
    "Producer–consumer": ("Producer–consumer", "One thread fills a shared buffer, another empties it; they must coordinate when it is full or empty."),
    "Condition variable": ("Condition variable", "Lets a thread sleep (WAITING) until another thread signals that a condition may now be true."),
    "Underrun": ("Buffer underrun", "The consumer finds the buffer empty and must wait: for video, playback stalls."),
}


def render_terms(keys):
    """Small definitions table under a slide: term, full name, meaning."""
    keys = [k for k in (keys or []) if k in GLOSSARY]
    if not keys:
        return
    rows = "".join(
        f"<tr><td style='padding:6px 10px;font-weight:700;white-space:nowrap'>{k}</td>"
        f"<td style='padding:6px 10px;white-space:nowrap'>{GLOSSARY[k][0]}</td>"
        f"<td style='padding:6px 10px'>{GLOSSARY[k][1]}</td></tr>" for k in keys)
    st.markdown(
        "<div style='border:1px solid #CBD5E1;border-radius:14px;padding:8px 10px;margin:4px 0 12px 0;background:#F8FAFC'>"
        "<div class='slide-kicker' style='margin:2px 0 4px 10px'>Terms</div>"
        "<table style='width:100%;border-collapse:collapse;font-size:.95rem;color:#334155'>"
        f"{rows}</table></div>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Instructor panel (Turkish with English underneath, or English only)
# ---------------------------------------------------------------------------
def _bi(tr, en, lang):
    if lang == "en" or not tr:
        return en or tr
    if not en or en == tr:
        return tr
    return f"{tr}<br><span style='color:#64748B;font-style:italic'>EN: {en}</span>"


def render_board(board_keys, say_tr, say_en=None, lang="tr", links=False, qa=None):
    """Instructor-only panel: what to say, questions with answers, and the board drawing."""
    if not board_keys and not say_tr and not qa:
        return
    t = UI[lang]
    say_en = say_en or []
    with st.expander(t["panel"], expanded=False):
        if say_tr or say_en:
            st.markdown(f"**{t['say']}**")
            n = max(len(say_tr), len(say_en))
            for i in range(n):
                tr = say_tr[i] if i < len(say_tr) else ""
                en = say_en[i] if i < len(say_en) else ""
                st.markdown(f"- {_bi(tr, en, lang)}", unsafe_allow_html=True)
        if links:
            st.markdown(OSTEP_LINKS[lang] if lang == "en" else OSTEP_LINKS["tr"])
        if qa:
            st.markdown(f"**{t['qa']}**")
            for q_tr, a_tr, q_en, a_en in qa:
                st.markdown(f"**{t['q']}:** {_bi(q_tr, q_en, lang)}<br>**{t['a']}:** {_bi(a_tr, a_en, lang)}",
                            unsafe_allow_html=True)
        man = board_manifest()
        for key in board_keys:
            e = man.get(key)
            if not e:
                continue
            part = f" ({e['board']}/{e['boards']})" if e["boards"] > 1 else ""
            st.markdown(f"**{t['board']} {e['code']}{part} · {e['title']}** · {t['slides']} {e['slides']}")
            img = ASSETS / "board" / e["img"]
            if img.exists():
                st.image(str(img), width="stretch")
            st.markdown(f"**{t['steps']}**")
            caps_tr, caps_en = e["caps"], e.get("caps_en", e["caps"])
            lines = [f"{i}. {_bi(a, b, lang)}" for i, (a, b) in enumerate(zip(caps_tr, caps_en), 1)]
            st.markdown("<br>".join(lines), unsafe_allow_html=True)
        codes = sorted({k.split("_")[0] for k in board_keys})
        for code in codes:
            vid = ASSETS / "video" / ("en" if lang == "en" else "") / f"{code}.mp4"
            if vid.exists() and st.toggle(f"▶ {code} · {t['video']}", key=f"vid_{lang}_{code}_{'_'.join(board_keys)}"):
                st.video(str(vid))


def notes_lang():
    return "en" if st.session_state.get("notes_lang", "Türkçe + EN") == "English" else "tr"


# ---------------------------------------------------------------------------
# Generic slide deck (used by Lecture Mode and by Real-World Systems)
# ---------------------------------------------------------------------------
def render_deck(prefix, slides, demos, say_en_map=None, qa_map=None, links_on_first=False):
    n = len(slides)
    idx_key, jump_key = f"{prefix}_slide_idx", f"{prefix}_jump"
    if idx_key not in st.session_state:
        st.session_state[idx_key] = 0
    st.session_state[idx_key] = min(st.session_state[idx_key], n - 1)
    titles = [f"{i+1}. {s['title']}" for i, s in enumerate(slides)]

    def go(i):
        st.session_state[idx_key] = i
        st.session_state[jump_key] = titles[i]

    def on_jump():
        st.session_state[idx_key] = titles.index(st.session_state[jump_key])

    if st.session_state.get(jump_key) not in titles:
        st.session_state[jump_key] = titles[st.session_state[idx_key]]
    st.selectbox("Jump to slide", titles, key=jump_key, on_change=on_jump, label_visibility="collapsed")

    idx = st.session_state[idx_key]
    cur = slides[idx]
    layer_pills(cur.get("layers"))
    lecture_slide(cur["kicker"], cur["title"], cur["body"], cur.get("flow"))
    render_terms(cur.get("terms"))
    for sec_title, sec_md in cur.get("sections", []):
        with st.expander(sec_title, expanded=False):
            st.markdown(sec_md)
    if cur.get("code"):
        code_pair(*cur["code"])
    demo = cur.get("demo")
    if demo:
        st.markdown("<span class='demo-label'>LIVE DEMO</span>", unsafe_allow_html=True)
        demos[demo](f"{prefix}_s{idx+1}", **cur.get("demo_args", {}))
    if cur.get("demo2"):
        with st.expander("🔬 Measure it for real on the server (the /usr/bin/time -v counters)", expanded=False):
            demos[cur["demo2"]](f"{prefix}_s{idx+1}_real")

    lang = notes_lang()
    say_tr = cur.get("say", [])
    say_en = cur.get("say_en") or (say_en_map or {}).get(idx + 1, [])
    qa = cur.get("qa") or (qa_map or {}).get(idx + 1)
    render_board(cur.get("board", []), say_tr, say_en, lang, links=(links_on_first and idx == 0), qa=qa)

    st.divider()
    left, mid, right = st.columns([1, 2, 1])
    with left:
        st.button("← Previous", width="stretch", disabled=idx == 0, key=f"{prefix}_prev", on_click=go, args=(max(idx - 1, 0),))
    with mid:
        st.markdown(f"<div class='nav-caption'>Slide {idx + 1} of {n}</div>", unsafe_allow_html=True)
    with right:
        st.button("Next →", width="stretch", disabled=idx == n - 1, key=f"{prefix}_next", on_click=go, args=(min(idx + 1, n - 1),))


def layer_pills(active):
    if not active:
        return
    names = [("app", "APPLICATION"), ("os", "OS KERNEL"), ("run", "RUN ON SITE"), ("res", "RESULT")]
    html = "<div class='layers'>" + "".join(
        f"<span class='layer {k}{' on' if k in active else ''}'>{n}</span>" for k, n in names) + "</div>"
    st.markdown(html, unsafe_allow_html=True)


def lecture_slide(kicker, title, body_html, flow=None):
    flow_html = f"<div class='flow'>{flow}</div>" if flow else ""
    st.markdown(
        f"""
        <div class='slide-card'>
          <div class='slide-kicker'>{kicker}</div>
          <div class='slide-title'>{title}</div>
          <div class='slide-body'>{body_html}</div>
          {flow_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def code_pair(left, right):
    """Show application code next to OS pseudocode. Each item: (kind, label, code)."""
    cols = st.columns(len([c for c in (left, right) if c]))
    for col, item in zip(cols, [c for c in (left, right) if c]):
        kind, label, code = item
        with col:
            st.markdown(f"<div class='code-label {kind}'>{label}</div>", unsafe_allow_html=True)
            st.code(code, language="c")


APP_P0 = """int main(void) {
    char buffer[4096];
    int fd = open("data.txt", O_RDONLY);

    read(fd, buffer, sizeof buffer); // I/O
    close(fd);
    return 0;
}"""
APP_P1 = """int main(void) {
    volatile long result = 0;

    for (long i = 0; i < 100000000; i++)
        result += i;              // CPU work

    return 0;
}"""
OS_SWITCH_IO = """// SWITCH_ON_IO (pseudocode)
if (current_blocks_for_io()) {
    current->state = BLOCKED;
    next = ready_queue_pop();
    context_switch(next);   // CPU stays busy
}
on_io_complete(p):
    p->state = READY;       // back in the queue"""
OS_SWITCH_END = """// SWITCH_ON_END (OSTEP teaching policy)
if (current_blocks_for_io()) {
    current->state = BLOCKED;
    cpu_idle_until_io_done(); // no switch
}
// switch only when current FINISHES
// (not typical modern OS behavior)"""
APP_THREADS = """int counter = 5;               // shared data

void *worker(void *arg) {
    counter++;                 // LOAD, ADD, STORE
    return NULL;
}

int main(void) {
    pthread_t t1, t2;
    pthread_create(&t1, NULL, worker, NULL);
    pthread_create(&t2, NULL, worker, NULL);
    pthread_join(t1, NULL); pthread_join(t2, NULL);
    printf("%d\\n", counter);   // expect 7
}"""
OS_TIMER = """on_timer_interrupt():
    save_registers(current);   // T1's %eax = 5
    current->state = READY;
    ready_queue_push(current);

    next = pick_next();        // T2
    restore_registers(next);
    next->state = RUNNING;
    return_to_user(next);"""
APP_MUTEX = """pthread_mutex_t m = PTHREAD_MUTEX_INITIALIZER;

void *worker(void *arg) {
    pthread_mutex_lock(&m);
    counter++;               // critical section
    pthread_mutex_unlock(&m);
    return NULL;
}"""
OS_MUTEX = """mutex_lock(m):
    if (m->owner != NULL) {
        current->state = WAITING;
        schedule();          // run someone else
    }
    m->owner = current;

mutex_unlock(m): wake_one_waiter(m);"""
APP_TWO_JOBS = """P1: generate_report();   // arrives 0, 10 ms CPU
P2: handle_request();    // arrives 3,  2 ms CPU"""
OS_THREE_POLICIES = """// FCFS (non-preemptive)
on_arrival(p):  ready_queue_push(p);    // never interrupts

// Round Robin, quantum q
on_timer_tick(): if (++current->used == q) preempt(current);

// SRTF (preemptive shortest remaining time)
on_arrival(p):
    ready_queue_push(p);
    if (p->remaining < current->remaining) preempt(current);"""
APP_THREE_JOBS = """P1: encode_video();     // 12 ms
P2: make_thumbnail();   //  3 ms
P3: write_log();        //  2 ms
// all READY at t = 0"""
OS_PICK_NEXT = """Process *pick_next(void) {
  switch (policy) {
  case FCFS: return earliest_arrival(ready_queue);
  case SJF:  return shortest_burst(ready_queue); // needs an estimate!
  case RR:   return ready_queue_head();          // + preempt after quantum
  }
}"""
OS_TICK = """on_timer_tick():
    current->used++;
    if (current->used == QUANTUM) {
        if (ready_queue_empty())
            current->used = 0;   // keep running, no switch
        else
            preempt(current);    // to the back of the queue
    }

on_exit(p):  schedule();       // finished early: switch now"""

SAY_EN = {
    1: ["OSTEP is a free operating-systems textbook; we use the simulators from its homework as our engine.",
        "The simulator is not a real kernel; it models the behavior. We will not show the simulator's code."],
    2: ["In every demo we walk through these four layers in order. The coloured labels on top show which layer we are in."],
    3: ["READY: can run but waits for the CPU. WAITING: cannot run even if you give it the CPU; it waits for an event."],
    4: ["Ask: when P0 starts I/O and waits, must the CPU stay idle?",
        "A real read() does not always block; if the data is cached it returns immediately. The number of C lines does not map one-to-one to OSTEP instructions."],
    5: ["SWITCH_ON_END is not the same as non-preemptive: even a non-preemptive scheduler can run a READY thread when the running one blocks.",
        "SWITCH_ON_IO is not preemption either: the process gives up the CPU because it cannot continue during I/O."],
    6: ["Explain the parameters first: instructions = length of the program, CPU probability = computing or waiting (100 CPU-bound, 0 I/O-bound), switch behavior = when the OS moves to another process.",
        "Run A: at times 2–5 P0 is BLOCKED, but the CPU column shows 1. The CPU is not idle; it runs P1.",
        "Run B: change only the switch behavior. Total time goes from 7 to 11."],
    7: ["Both runs do the same work. The second takes longer because the I/O wait and P1's CPU work do not overlap.",
        "The second question is today's topic: FCFS, SJF, Round Robin, Priority, MLFQ."],
    10: ["Cases 1–2 are the top timeline, cases 3–4 the bottom one. Process or thread does not change the timeline."],
    11: ["The code is correct on its own. The problem appears when the steps of two threads interleave, even on one core."],
    12: ["The program is three instructions: read, add, write. If the interrupt lands between them, an update is lost.",
         "The code never changed, only the interrupt timing. A program that relies on timing for correctness is broken."],
    13: ["On Linux a thread waiting for a lock is put to sleep with a futex. Scheduling ≠ synchronization.",
         "The collapsible section is a Week 5 recap: do not reteach the five tools, only ask 'what state is the waiting thread in, does it use the CPU?'. Mutex, semaphore and condition variable make the waiter BLOCKED; a spinlock leaves it RUNNING; an atomic operation never waits.",
         "Live demo: first 1 core, critical section 4. In the spinlock row T2 is SPINNING for 3 ticks: the lock holder T1 cannot get the CPU, so the lock cannot be released. With the mutex T2 sleeps and T1 finishes: total 15 → 13 ticks.",
         "Then 2 cores: spinlock 9, mutex 10 ticks. The lock holder keeps running on the other core, so spinning for a short wait is cheaper than sleeping and waking up. Conclusion: spinlock for short critical sections on multicore (inside the kernel), mutex for long or unknown waits.",
         "Set the critical section to 1: nobody waits and both locks behave the same. The difference appears only under contention."],
    14: ["Link back: in the thread demo (LM 9) we said 'the OS gives each thread a time slice of at most 4 ticks'. That policy is Round Robin and the slice is the quantum; here the quantum is 2.",
         "FCFS: P2 arrived at time 3 but waits until P1 finishes.",
         "RR q=2: at time 2 P2 has not arrived yet, so P1 continues; at time 4 it is P2's turn."],
    15: ["The total work is still 14 ms. Only the order changed. A real OS does not know job lengths; it estimates them from the past."],
    16: ["SRTF is not on the site; draw it on the board. If short jobs keep arriving, a long job can starve."],
    17: ["The answer is SJF: P3 finishes at time 2, P2 at time 5. But SJF assumes job lengths are known in advance.",
         "Write the three questions on the board: FCFS: Who came first? · SJF: Who has the shortest job? · RR: Who is next in the queue? Each policy asks one of them.",
         "Ask: if P3 needs only 2 ms, why doesn't Round Robin run it first? Answer: RR does not prioritize short jobs; it prioritizes turn-taking. With RR q=4 P3 waits until 7; SJF is the policy that puts the short job first."],
    18: ["Students will see that q=1 is best on two criteria. But it makes 8 context switches, and each has a cost. This simulation does not add the switching cost to the total time; a real system must also measure CPU overhead, cache behaviour and throughput. So we cannot say q=1 is the best choice for every system.",
         "Do not declare q=2 or q=4 the optimum; they are candidates that trade fewer switches against better response time. Ask: 'Would you choose q=1 for a server handling millions of requests?' Expected answer: 'Not necessarily. We must also consider throughput, CPU overhead and workload characteristics.'",
         "The second section moves to system types: an interactive application considers a shorter quantum, batch a longer one; a general-purpose OS adapts to the workload; in a real-time system RR's quantum alone may be insufficient. Do not quote q values for real systems.",
         "Main engineering message: there is no universally best scheduling policy. Then go to tab 4 (Real-World Systems), slides 17–21.",
         "Link back: we named Round Robin on LM 14 and now study it in detail; the 4-tick time slice in the thread demo (LM 9) was also a quantum.",
         "The two P1 boxes at 9–13 and 13–17 are not a real switch; nobody else is in the queue.",
         "Tiny quantum: everyone gets a turn quickly, but switching costs grow. Huge quantum: RR turns into FCFS."],
    19: ["Matching the SJF order is a coincidence. Present MLFQ as a strategy, not as implementation detail."],
    20: ["Give students 5 minutes to draw it on paper, then check on the site."],
    21: ["Moving is not free: T3's data was in Core 1's cache."],
    22: ["Exit question: which of today's results came from waiting, which from scheduling, which from shared memory?"],
}

# (question_tr, answer_tr, question_en, answer_en) per Lecture Mode slide
QA = {
    1: [("OSTEP simülatörü gerçek işletim sistemini değiştirir mi?",
         "Hayır. Kullanıcı alanında çalışan sıradan bir Python programıdır; kernel'e dokunmaz, yalnızca davranışı modeller.",
         "Does the OSTEP simulator change the real operating system?",
         "No. It is an ordinary Python program in user space; it never touches the kernel, it only models the behavior.")],
    2: [("Uygulama ne zaman çalışacağına kendisi karar verebilir mi?",
         "Hayır. Uygulama öncelik veya çekirdek tercihi isteyebilir, ama kararı OS kendi politikasına göre verir.",
         "Can an application decide when it runs?",
         "No. It can request a priority or core affinity, but the OS makes the decision under its own policy.")],
    3: [("Her durumda süreç CPU'yu kullanıyor mu, kullanabilir mi?",
         "RUNNING: kullanıyor. READY: kullanmıyor ama CPU verilirse hemen kullanabilir. WAITING: kullanmıyor ve verilse de kullanamaz, bir olay bekliyor.",
         "In each state, is the process using the CPU, and could it?",
         "RUNNING: using it. READY: not using it, but could immediately. WAITING: not using it and could not even if given the CPU; it waits for an event."),
        ("Tek çekirdekte aynı anda kaç thread yürütülür?",
         "Bir. Diğerleri READY veya WAITING durumundadır.",
         "How many threads execute at the same instant on one core?",
         "One. The others are READY or WAITING."),
        ("I/O'su biten süreç doğrudan RUNNING olur mu?",
         "Hayır. Önce READY olur ve scheduler'ın onu seçmesini bekler.",
         "Does a process whose I/O completes go straight to RUNNING?",
         "No. It becomes READY and waits for the scheduler to pick it.")],
    4: [("P0 I/O başlatıp beklemeye geçince CPU boş kalmak zorunda mı?",
         "Hayır. OS P0'ı BLOCKED yapar ve READY olan P1'i çalıştırır. Demo 1'de bu zaman 2–5 arasında görünür.",
         "When P0 starts I/O and waits, must the CPU stay idle?",
         "No. The OS marks P0 BLOCKED and runs the READY process P1. In Demo 1 this is visible at times 2–5.")],
    5: [("SWITCH_ON_END non-preemptive scheduling ile aynı şey mi?",
         "Hayır. Non-preemptive bir scheduler çalışan işi zorla kesmez, ama iş bloke olunca READY olan başka işi çalıştırabilir. SWITCH_ON_END buna bile izin vermez.",
         "Is SWITCH_ON_END the same as non-preemptive scheduling?",
         "No. A non-preemptive scheduler never forces the running job off, but it can run another READY job when the current one blocks. SWITCH_ON_END does not even allow that."),
        ("Modern bir işletim sistemi hangisine benzer davranır?",
         "SWITCH_ON_IO'ya. Bloke olan thread'in yerine runnable bir thread çalıştırılır.",
         "Which one resembles a modern operating system?",
         "SWITCH_ON_IO: a runnable thread is scheduled when the current thread blocks.")],
    6: [("Bu parametreler gerçek hayatta neye karşılık gelir?",
         "CPU probability 100 = video kodlama, derleme gibi CPU-bound işler; 0 = dosya kopyalama, disk/ağ bekleyen sunucular gibi I/O-bound işler. Instructions işin uzunluğu. SWITCH_ON_IO bugünkü işletim sistemleri; SWITCH_ON_END tek görevli eski sistemler (ör. MS-DOS).",
         "What do these parameters correspond to in real life?",
         "CPU probability 100 = CPU-bound work such as video encoding or compiling; 0 = I/O-bound work such as copying files or servers waiting for disk/network. Instructions = length of the job. SWITCH_ON_IO = today's operating systems; SWITCH_ON_END = old single-tasking systems (e.g. MS-DOS)."),
        ("Gerçek bir programın CPU-bound mı I/O-bound mı olduğunu nasıl anlarız?",
         "Ölçeriz. time ./program çıktısında user + sys ≈ real ise CPU-bound. real ≫ user + sys ise program bekliyor demektir; nerede beklediğini araştırırız: I/O, kilit, sleep veya CPU sırası. I/O için iostat / pidstat -d, kilitler için perf kullanılır. vmstat'taki wa sistem geneli bir değerdir, sürece ait değildir.",
         "How do we find out whether a real program is CPU-bound or I/O-bound?",
         "We measure it. In time ./program, user + sys ≈ real means CPU-bound. real ≫ user + sys means the program is waiting; we then investigate where: I/O, a lock, sleep or the run queue. Use iostat / pidstat -d for I/O and perf for locks. vmstat's wa is system-wide, not per process."),
        ("P0 I/O beklerken CPU'yu kim kullanır?",
         "P1. Zaman 2–5 arasında P0 BLOCKED, P1 RUN:cpu ve CPU sütununda 1 var. Sonuç: Total Time 7, CPU %85,71.",
         "While P0 waits for I/O, who uses the CPU?",
         "P1. At times 2–5 P0 is BLOCKED, P1 is RUN:cpu and the CPU column shows 1. Result: total time 7, CPU 85.71%."),
        ("Run B'de aynı iş yapılıyor; neden daha uzun sürüyor?",
         "SWITCH_ON_END'de P1, P0'ın I/O'su bitene kadar READY bekliyor; I/O ile CPU işi örtüşmüyor. Süre 7'den 11'e çıkıyor, CPU %54,55.",
         "Run B does the same work; why is it slower?",
         "With SWITCH_ON_END, P1 waits READY until P0's I/O completes, so I/O and CPU work do not overlap. Time grows from 7 to 11, CPU 54.55%.")],
    7: [("Q1 · Çalışan süreç devam edemezse ne olur?",
         "BLOCKED olur ve CPU'yu bırakır; OS READY olan başka bir süreci çalıştırabilir.",
         "Q1 · What happens when the running process cannot continue?",
         "It becomes BLOCKED and gives up the CPU; the OS can run another READY process."),
        ("Q2 · Birden çok süreç READY ise hangisi çalışır?",
         "Bunu CPU scheduler, politikasına göre seçer: FCFS, SJF, Round Robin, Priority, MLFQ. Bugünün konusu bu.",
         "Q2 · If several processes are READY, which one runs?",
         "The CPU scheduler chooses according to its policy: FCFS, SJF, Round Robin, Priority, MLFQ. That is today's topic.")],
    10: [("Tek çekirdekte A ve B aynı milisaniyede çalışıyor mu?",
         "Hayır, sırayla çalışıyorlar. Ama ikisi de ilerliyor: bu concurrency.",
         "On one core, do A and B run in the same millisecond?",
         "No, they take turns. But both make progress: that is concurrency."),
        ("İki çekirdekte?",
         "Evet. Aynı zaman sütununda ikisi de gerçekten çalışıyor: bu parallelism.",
         "And on two cores?",
         "Yes. In the same time column both truly run: that is parallelism.")],
    11: [("Bu kodda hata var mı?",
         "Tek thread'le çalışınca yok. İki thread'de counter++ atomik değil: LOAD ile STORE arasında bir context switch olursa bir artırma kaybolur.",
         "Is there a bug in this code?",
         "Not with one thread. With two threads counter++ is not atomic: a context switch between LOAD and STORE loses one increment.")],
    12: [("Sayaç 5, iki thread birer kez artırıyor: sonuç 6 mı, 7 mi?",
          "Doğrusu 7. Adımlar araya girerse (iki thread de 5'i okursa) sonuç 6 olur.",
          "Counter 5, both threads increment once: is the result 6 or 7?",
          "The correct result is 7. If the steps interleave (both threads read 5), the result is 6."),
         ("x86.py'de kesme aralığı 3 olunca neden sonuç doğru çıkıyor?",
          "Program üç komut: oku, artır, yaz. Kesme her 3 komutta bir gelince her thread üç adımını kesintisiz bitiriyor ve sonuç 2 oluyor. Bu, programın güvenli olduğu anlamına gelmez; yalnızca bu zamanlamada şanslıyız.",
          "Why is the result correct in x86.py with interrupt interval 3?",
          "The program is three instructions: read, add, write. With an interrupt every 3 instructions, each thread finishes its three steps uninterrupted, giving 2. That does not make the program safe; we are just lucky with this timing.")],
    13: [("Preempt edilen thread tuttuğu mutex'i bırakır mı?",
          "Hayır. CPU'yu kaybetmek kilidi bırakmak demek değil; kilit sahibinde kalır ve diğer thread'ler bekler.",
          "Does a preempted thread release the mutex it holds?",
          "No. Losing the CPU does not release the lock; it stays with its owner and the others wait."),
         ("Kilit bekleyen thread CPU kullanır mı?",
          "Blocking mutex'te hayır: WAITING durumuna geçer ve uyur. Spinlock'ta ise döngüde CPU harcar.",
          "Does a thread waiting for a lock use the CPU?",
          "With a blocking mutex, no: it goes to WAITING and sleeps. With a spinlock it burns CPU in a loop."),
         ("Tek çekirdekte spinlock neden kötü?",
          "Dönen thread RUNNING olduğu için çekirdeği tutuyor; kilidi tutan thread çalışamıyor ve kilidi açamıyor. Dönme ancak dönen thread'in zaman dilimi dolunca bitiyor. Demoda 3 tick boşa gidiyor (15 vs 13).",
          "Why is a spinlock bad on a single core?",
          "The spinning thread is RUNNING, so it holds the core; the lock holder cannot run and cannot release the lock. The spinning only ends when the spinner's time slice runs out. In the demo 3 ticks are wasted (15 vs 13)."),
         ("O zaman spinlock neden var?",
          "Çok çekirdekte kilit sahibi başka çekirdekte çalışmaya devam eder; kritik bölüm kısaysa birkaç tick dönmek, uyuyup uyanmanın (system call + iki context switch) maliyetinden ucuzdur. Kernel içindeki kısa kritik bölümler bu yüzden spinlock kullanır. Gerçek mutex'ler de çoğu zaman önce kısa süre döner, sonra uyur.",
          "Then why do spinlocks exist?",
          "On multicore the lock holder keeps running on another core; if the critical section is short, spinning for a few ticks is cheaper than sleeping and waking up (system call + two context switches). Short critical sections inside the kernel use spinlocks for this reason. Real mutexes often spin briefly first, then sleep."),
         ("Semaphore ve condition variable'da bekleyen thread hangi durumda?",
          "BLOCKED. sem_wait() izin yoksa, pthread_cond_wait() koşul sağlanana kadar thread'i uyutur; hazır kuyruğunda değildir, CPU kullanmaz. Condition variable beklerken mutex'i de bırakır, uyanınca yeniden alır.",
          "In which state is a thread waiting on a semaphore or a condition variable?",
          "BLOCKED. sem_wait() without a permit and pthread_cond_wait() until the condition holds put the thread to sleep; it is not in the ready queue and uses no CPU. A condition variable also releases the mutex while waiting and re-acquires it on wake-up."),
         ("Atomic işlemler kilidin yerini tutar mı?",
          "Tek bir değişkeni tek adımda güncellemek için evet (atomic counter++, compare-and-swap); hiç beklemezler. Birden çok değişkeni birlikte tutarlı tutmak gerektiğinde kilit gerekir. Kilitler de içeride atomic komutlarla yapılır.",
          "Can atomic operations replace a lock?",
          "For updating one variable in one step, yes (atomic counter++, compare-and-swap); they never wait. When several variables must stay consistent together you need a lock. Locks themselves are built from atomic instructions.")],
    14: [("P2 zaman 3'te gelince OS P1'i keser mi?",
          "FCFS: hayır, P2 7 ms bekler. RR q=2: dilim dolunca, zaman 4'te sıra P2'ye geçer, 1 ms bekler. SRTF: hemen keser, P2 hiç beklemez.",
          "When P2 arrives at time 3, does the OS interrupt P1?",
          "FCFS: no, P2 waits 7 ms. RR q=2: when the slice ends at time 4 it is P2's turn, it waits 1 ms. SRTF: immediately, P2 does not wait at all."),
         ("Hangi politikada P2 en az bekler?",
          "SRTF (0 ms), sonra RR (1 ms), en son FCFS (7 ms).",
          "In which policy does P2 wait least?",
          "SRTF (0 ms), then RR (1 ms), then FCFS (7 ms).")],
    15: [("FCFS mi SJF mi daha düşük ortalama bekleme verir?",
          "SJF: 2,67 ms. FCFS: 6,67 ms. Toplam iş aynı, yalnızca sıra değişti.",
          "Which gives the lower average waiting time, FCFS or SJF?",
          "SJF: 2.67 ms. FCFS: 6.67 ms. Same total work, only the order changed."),
         ("Gerçek bir OS neden saf SJF kullanamaz?",
          "Bir işin CPU süresini önceden bilmez; geçmiş davranıştan tahmin eder. Ayrıca kısa işler sürekli gelirse uzun iş aç kalabilir.",
          "Why can't a real OS use pure SJF?",
          "It does not know a job's CPU time in advance; it estimates it from past behavior. Also, a long job can starve if short jobs keep arriving.")],
    16: [("Zaman 1'de P2 neden P1'i keser?",
          "P1'in kalan süresi 7 ms, P2'nin ihtiyacı 4 ms. SRTF kalan süresi en kısa olanı seçer.",
          "Why does P2 interrupt P1 at time 1?",
          "P1 has 7 ms left, P2 needs 4 ms. SRTF picks the shortest remaining time."),
         ("SRTF'nin riski nedir?",
          "Starvation: kısa işler sürekli gelirse uzun iş CPU'yu hiç alamayabilir.",
          "What is the risk of SRTF?",
          "Starvation: if short jobs keep arriving, a long job may never get the CPU.")],
    17: [("P2 ve P3 hangi politikada en erken biter?",
          "SJF: P3 zaman 2'de, P2 zaman 5'te biter. RR q=4'te 9 ve 7, FCFS'te 17 ve 15. Ortalama bekleme: SJF 2,33 · RR 5,33 · FCFS 9,00 ms.",
          "In which policy do P2 and P3 finish earliest?",
          "SJF: P3 at time 2, P2 at time 5. With RR q=4 at 9 and 7, with FCFS at 17 and 15. Average waiting: SJF 2.33 · RR 5.33 · FCFS 9.00 ms."),
         ("P3 yalnızca 2 ms istiyorsa Round Robin neden onu önce çalıştırmıyor?",
          "Çünkü Round Robin kısa işleri öne almaz; sıra almayı (turn-taking) önceler. Kuyruk sırası P1, P2, P3: P1 4 ms, P2 3 ms çalışıyor, P3 ancak 7'de başlıyor. Kısa işi öne alan SJF'dir; RR'nin amacı herkesin kısa sürede sıra almasıdır.",
          "If P3 needs only 2 ms, why doesn't Round Robin run it first?",
          "Because Round Robin does not prioritize short jobs; it prioritizes turn-taking. The queue order is P1, P2, P3: P1 runs 4 ms, P2 3 ms, and P3 starts only at 7. SJF is the policy that puts short jobs first; RR's goal is that everyone gets a turn soon.")],
    18: [("Milyonlarca isteğe yanıt veren bir sunucu için q=1'i seçer miydiniz?",
          "Not necessarily. q=1 bu demoda yanıt ve bekleme süresinde en iyi, ama en çok context switch'i yapıyor. Gerçek bir sunucuda switch maliyeti, CPU overhead, cache davranışı ve throughput da ölçülmeli; karar iş yüküne ve sistemin hedefine göre verilir.",
          "Would you choose q=1 for a server handling millions of requests?",
          "Not necessarily. In this demo q=1 is best for response and waiting time, but it makes the most context switches. A real server must also measure switching cost, CPU overhead, cache behaviour and throughput; the decision depends on the workload and the system's goal."),
         ("Hangi quantum en iyisi?",
          "Hedefe bağlı. En düşük yanıt ve bekleme: q=1; en az switch: q=12 (= FCFS, en yavaş yanıt); dengeli seçim için q=2 ya da 4 aday, ama switch maliyeti ölçülmeden kesin optimum denemez. En iyi yanıt süresi en iyi genel performans değildir.",
          "Which quantum is best?",
          "It depends on the objective. Lowest response and waiting: q=1; fewest switches: q=12 (= FCFS, slowest response); q=2 or 4 are candidates for a balanced choice, but without measuring the switching cost none is a proven optimum. The best response time is not the best overall performance."),
         ("P2'nin bloğu neden 4–8 değil de 4–7?",
          "P2'nin yalnızca 3 ms işi vardı. Quantum bir üst sınır; iş bitince CPU hemen bırakılır.",
          "Why is P2's block 4–7 and not 4–8?",
          "P2 only needed 3 ms. The quantum is an upper limit; the CPU is released as soon as the job ends."),
         ("Quantum çok küçülürse ne olur?",
          "İlk yanıt hızlanır (q=1'de ortalama response 1,00 ms), ama context switch sayısı artar (8) ve her switch'in maliyeti var.",
          "What happens if the quantum becomes very small?",
          "First response gets faster (average response 1.00 ms at q=1), but context switches increase (8) and each switch has a cost."),
         ("Quantum çok büyürse?",
          "Round Robin FCFS'e döner: q=12'de çizelge FCFS ile birebir aynı (ortalama bekleme 9,00 ms).",
          "And if the quantum becomes very large?",
          "Round Robin turns into FCFS: at q=12 the schedule is identical to FCFS (average waiting 9.00 ms).")],
    19: [("Priority ile SJF neden aynı sırayı verdi?",
          "Tesadüf. Öncelik önemi, SJF ise süreyi ölçer; bu örnekte ikisi aynı sırayı üretti.",
          "Why did Priority and SJF give the same order?",
          "Coincidence. Priority measures importance, SJF measures length; in this example they happened to agree."),
         ("Starvation nasıl önlenir?",
          "Aging: bekleyen işin önceliği zamanla artırılır. MLFQ'daki periyodik boost da aynı fikir.",
          "How is starvation prevented?",
          "Aging: a waiting job's priority grows over time. The periodic boost in MLFQ is the same idea."),
         ("MLFQ'da boost hangi sorunu azaltır?",
          "Alt kuyruktaki uzun işlerin hiç CPU alamamasını (starvation) ve davranışı değişen işlerin altta takılı kalmasını.",
          "Which problem does the boost in MLFQ reduce?",
          "Long jobs in the lower queues never getting the CPU (starvation), and jobs whose behavior changed staying stuck at the bottom.")],
    20: [("Alıştırma: FCFS mi SJF mi daha düşük ortalama bekleme verir?",
          "SJF: (0 + 2 + 6) / 3 = 2,67 ms. FCFS: (0 + 6 + 8) / 3 = 4,67 ms.",
          "Practice: which gives the lower average waiting time, FCFS or SJF?",
          "SJF: (0 + 2 + 6) / 3 = 2.67 ms. FCFS: (0 + 6 + 8) / 3 = 4.67 ms."),
         ("FCFS örneğinde P2'nin response, waiting ve turnaround süreleri nedir?",
          "Geliş 0, ilk çalışma 8, bitiş 12: response 8, waiting 8, turnaround 12 ms.",
          "In the FCFS example, what are P2's response, waiting and turnaround times?",
          "Arrival 0, first run 8, completion 12: response 8, waiting 8, turnaround 12 ms.")],
    21: [("İlk resimde yanlış olan ne?",
          "Yük dengesiz: Core 1'de dört iş var, Core 2 boş.",
          "What is wrong in the first picture?",
          "The load is unbalanced: Core 1 has four jobs, Core 2 is idle."),
         ("Banka örneğinde mutex yoksa sonuç ne olabilir?",
          "İkisi de 100'ü okursa: T1 110, T2 80 yazar ve en son yazan kazanır. Sonuç 110 veya 80 olur; doğrusu 90.",
          "In the bank example, without a mutex what can the result be?",
          "If both read 100: T1 writes 110, T2 writes 80, and the last writer wins. The result is 110 or 80; the correct value is 90."),
         ("İki çekirdek her programı iki kat hızlandırır mı?",
          "Hayır. Yalnızca paralel çalışabilen kısım hızlanır; kilitle korunan kısım sırayla çalışır.",
          "Do two cores make every program twice as fast?",
          "No. Only the part that can run in parallel speeds up; the part protected by a lock still runs one at a time.")],
    22: [("Bugünkü sonuçlardan hangisi beklemeden, hangisi scheduling'den, hangisi paylaşılan bellekten kaynaklandı?",
          "Bekleme: Demo 1, I/O sırasında CPU'nun boş kalması (7'ye karşı 11). Scheduling: Demo 3 ve 4, aynı işlerde farklı bekleme süreleri. Paylaşılan bellek: Demo 2, kaybolan güncelleme (7 yerine 6).",
          "Which of today's results came from waiting, which from scheduling, which from shared memory?",
          "Waiting: Demo 1, the CPU idling during I/O (7 vs 11). Scheduling: Demos 3 and 4, different waiting times for the same jobs. Shared memory: Demo 2, the lost update (6 instead of 7).")],
}

OSTEP_LINKS = {
    "tr": "📖 **OSTEP kitabı (ücretsiz):** [pages.cs.wisc.edu/~remzi/OSTEP](https://pages.cs.wisc.edu/~remzi/OSTEP/) · "
          "**Simülatörler:** [github.com/remzi-arpacidusseau/ostep-homework](https://github.com/remzi-arpacidusseau/ostep-homework)",
    "en": "📖 **OSTEP book (free):** [pages.cs.wisc.edu/~remzi/OSTEP](https://pages.cs.wisc.edu/~remzi/OSTEP/) · "
          "**Simulators:** [github.com/remzi-arpacidusseau/ostep-homework](https://github.com/remzi-arpacidusseau/ostep-homework)",
}

UI = {
    "tr": {"panel": "📝 Eğitmen · tahtaya çizilecekler ve anlatım", "say": "Söyleyin", "board": "Tahta",
           "slides": "PPT v3 slayt", "steps": "Çizim ve anlatım sırası", "video": "tahta videosunu göster",
           "qa": "Sorular ve cevaplar", "q": "S", "a": "C"},
    "en": {"panel": "📝 Instructor · board drawing and script", "say": "Say", "board": "Board",
           "slides": "PPT v3 slides", "steps": "Drawing and narration steps", "video": "show the board video",
           "qa": "Questions and answers", "q": "Q", "a": "A"},
}

SLIDES = [
    {
        "kicker": "Slide 1 · What is OSTEP?",
        "title": "OSTEP: the simulation engine behind this website",
        "body": """
        <b>OSTEP</b> = <i>Operating Systems: Three Easy Pieces</i> by Remzi and Andrea Arpaci-Dusseau (UW–Madison),
        a free textbook organised around <b>virtualization, concurrency and persistence</b> (<a href='https://pages.cs.wisc.edu/~remzi/OSTEP/' target='_blank'>pages.cs.wisc.edu/~remzi/OSTEP</a>).
        Its homework folder contains small Python simulators such as <code>process-run.py</code> and <code>x86.py</code>.
        <br><br>
        They <b>model</b> OS behavior step by step. They do <b>not</b> run or change a real kernel.
        Instead of the simulator's code, we will look at <b>application code</b> and <b>OS kernel pseudocode</b>.
        """,
        "flow": "Browser → OS Exercise Lab → OSTEP simulator → output on the projector",
        "say": ["OSTEP ücretsiz bir işletim sistemleri ders kitabı; ödevlerindeki simülatörleri motor olarak kullanıyoruz.",
                "Simülatör gerçek kernel değil, davranışı modelliyor. Simülatörün kodunu göstermeyeceğiz."],
    },
    {
        "kicker": "Slide 2 · Four layers",
        "title": "Every live demo has four layers",
        "body": """
        <b>1 · Application code</b> (user space): what a developer writes — read(), loops, threads, locks.<br>
        <b>2 · OS kernel</b> (kernel space): scheduler, process states, context switch.<br>
        <b>3 · Run on site</b>: the workload and policy we feed to the simulator.<br>
        <b>4 · Observed result</b>: total time, CPU utilization, waiting time, final value.
        <br><br>
        <b>Applications define the work. The operating system manages the execution.</b>
        """,
        "layers": ["app", "os", "run", "res"],
        "say": ["Her demoda bu dört katmanı sırayla gezeceğiz. Üstteki renkli etiketler hangi katmanda olduğumuzu gösterir."],
    },
    {
        "kicker": "Slide 3 · Process states",
        "title": "A process does not continuously own the CPU",
        "body": """
        <b>READY</b>: can run, waits for a core. <b>RUNNING</b>: executes instructions.
        <b>WAITING / BLOCKED</b>: waits for I/O or a lock — not using the CPU and not in the ready queue.
        <br><br>
        When the event completes, the process returns to <b>READY</b>, not directly to RUNNING.
        """,
        "flow": "READY → RUNNING → WAITING → READY   (or → FINISHED)",
        "board": ["V01_1"],
        "say": ["READY: çalışabilir ama CPU bekliyor. WAITING: CPU verseniz de çalışamaz, bir olay bekliyor."],
    },
    {
        "kicker": "Slide 4 · Demo 1 · Layer 1",
        "title": "Meet our two applications",
        "body": """
        P0 reads a file (<b>I/O-bound</b>). P1 only computes (<b>CPU-bound</b>). One CPU core.
        <br>In the simulator: <b>P0 = 1 instruction, 100% I/O</b> · <b>P1 = 4 instructions, 100% CPU</b>.
        <br><br><b>Neither program says WHEN it runs.</b> That decision belongs to the operating system.
        """,
        "layers": ["app"],
        "code": (("app", "P0 · I/O-bound application", APP_P0), ("app", "P1 · CPU-bound application", APP_P1)),
        "say": ["Sorun: P0 I/O başlatıp beklemeye geçince CPU boş kalmak zorunda mı?",
                "Gerçek read() her zaman bloke olmaz; veri önbellekteyse hemen döner. C satır sayısı OSTEP komut sayısına birebir karşılık gelmez."],
    },
    {
        "kicker": "Slide 5 · Demo 1 · Layer 2",
        "title": "SWITCH_ON_IO vs SWITCH_ON_END",
        "body": """
        Two switch policies of the <b>OSTEP simulator</b> — not Linux or Windows scheduler names.
        <br><b>SWITCH_ON_IO</b>: when the running process starts I/O, another READY process may run → CPU–I/O overlap.
        <br><b>SWITCH_ON_END</b>: no switch until the running process finishes → the CPU idles during I/O.
        <br><br><i>The code below is pseudocode that explains the behavior, not real kernel source.</i>
        """,
        "layers": ["os"],
        "code": (("os", "SWITCH_ON_IO · OS pseudocode", OS_SWITCH_IO), ("os", "SWITCH_ON_END · OSTEP policy", OS_SWITCH_END)),
        "say": ["SWITCH_ON_END non-preemptive ile aynı şey değil: non-preemptive bir scheduler bile bloke olan thread'in yerine READY bir thread çalıştırabilir.",
                "SWITCH_ON_IO da preemption sayılmaz: process I/O yüzünden devam edemediği için CPU'yu bırakır."],
    },
    {
        "kicker": "Slide 6 · LIVE DEMO 1 · Layer 3",
        "title": "Run A with SWITCH_ON_IO, then Run B with SWITCH_ON_END",
        "body": """
        Defaults are already set: <b>P0 1 / 0%</b>, <b>P1 4 / 100%</b>, <b>SWITCH_ON_IO</b>.
        <br><b>Predict first:</b> while P0 waits for I/O, who uses the CPU?
        <br>Then change <b>only</b> Switch behavior to <b>SWITCH_ON_END</b> and run again.
        """,
        "layers": ["run"],
        "demo": "process",
        "board": ["V01_2", "V01_3"],
        "say": ["Önce parametreleri anlatın: instructions = programın uzunluğu, CPU probability = hesap mı bekleme mi (100 CPU-bound, 0 I/O-bound), switch behavior = OS ne zaman başka sürece geçer.",
                "Run A: zaman 2–5 arası P0 BLOCKED, ama CPU sütununda 1 var. CPU boş değil, P1'i çalıştırıyor.",
                "Run B: yalnız switch behavior'u değiştirin. Toplam süre 7'den 11'e çıkar."],
    },
    {
        "kicker": "Slide 7 · Demo 1 · Layer 4",
        "board": ["V01_2", "V01_3"],
        "title": "Same work, different switch decision",
        "body": """
        <table style='width:100%;border-collapse:collapse;font-size:1.05rem'>
        <tr style='background:#F1F5F9'><th style='text-align:left;padding:6px'></th><th style='text-align:left'>SWITCH_ON_IO</th><th style='text-align:left'>SWITCH_ON_END</th></tr>
        <tr><td style='padding:6px'><b>Total time</b></td><td>7</td><td>11</td></tr>
        <tr><td style='padding:6px'><b>CPU utilization</b></td><td>85.71%</td><td>54.55%</td></tr></table>
        <br><b>Q1:</b> The running process cannot continue? → It becomes BLOCKED; the OS can run another READY process.
        <br><b>Q2:</b> Several processes are READY? → <b>The CPU scheduler must decide which one runs next.</b>
        """,
        "layers": ["res"],
        "say": ["İki senaryoda aynı iş yapılıyor. İkincisi daha uzun, çünkü I/O beklemesi ile P1'in CPU işi örtüşmüyor.",
                "İkinci soru bugünün konusu: FCFS, SJF, Round Robin, Priority, MLFQ."],
    },
    {
        "kicker": "Slide 10 · Concurrency vs parallelism",
        "title": "Overlapping progress is not the same as simultaneous execution",
        "body": """
        <b>One core:</b> A and B alternate — both make progress, never at the same instant (concurrency).
        <br><b>Two cores:</b> A and B can execute in the same time column (parallelism).
        <br><br>Threads of one process share memory, so even one core can corrupt shared data.
        """,
        "flow": "Concurrency = overlapping progress   ·   Parallelism = same instant",
        "board": ["V02_1"],
        "say": ["Vaka 1–2 üst çizelge, vaka 3–4 alt çizelge. Process mi thread mi olduğu çizelgeyi değiştirmez."],
    },
    {
        "kicker": "Slide 11 · Demo 2 · Layers 1–2",
        "title": "Two threads, one counter — and the timer interrupt",
        "body": """
        <b>counter++</b> is one line of C but three machine steps: <b>LOAD → ADD → STORE</b>.
        The OS timer may switch threads between any two steps. <b>The scheduler does not know about your counter.</b>
        """,
        "layers": ["app", "os"],
        "code": (("app", "Application code · user space", APP_THREADS), ("os", "OS kernel · pseudocode", OS_TIMER)),
        "say": ["Kod tek başına doğru. Sorun, iki thread'in adımları araya girince çıkıyor. Bu tek çekirdekte bile olur."],
    },
    {
        "kicker": "Slide 12 · LIVE DEMO 2 · Layers 3–4",
        "title": "Two threads + one shared variable = possible data race",
        "body": """
        <b>Predict:</b> counter = 5, both threads increment once. Is the result 6 or 7?
        <br>Step 1 · <b>Safe execution</b> → 7. Step 2 · <b>Interleaved race</b> → 6.
        <br>Step 3 · real OSTEP <code>x86.py</code>: interrupt interval <b>1 → 1</b>, <b>2 → 1</b>, <b>3 → 2</b> (expected 2).
        """,
        "layers": ["run", "res"],
        "demo": "thread",
        "board": ["V03_1", "V03_2"],
        "say": ["Program üç komut: oku, artır, yaz. Kesme bu üçünün arasına düşerse güncelleme kaybolur.",
                "Kod hiç değişmedi, sadece kesme zamanı değişti. Doğruluğu zamanlamaya bırakan program bozuktur."],
    },
    {
        "kicker": "Slide 13 · Demo 2 · The fix",
        "terms": ["Mutex", "Spinlock", "Semaphore", "Condition variable", "Atomic"],
        "title": "The fix lives in the application: a mutex",
        "body": """
        The OS puts a thread that cannot get the lock into <b>WAITING</b> and wakes it on unlock.
        <b>Preemption does not release a mutex</b>: a preempted lock holder keeps it, so the result is always 7.
        """,
        "flow": "Scheduler: WHO runs now?   ·   Mutex: WHO may touch the shared data?",
        "sections": [("The five tools from Week 5 — seen by the scheduler", """
| Mechanism | What it is for | If the lock / condition is not available, the thread is… | Uses CPU while waiting? |
| --- | --- | --- | --- |
| **Mutex** | One thread at a time in a critical section | **BLOCKED** (sleeps; woken on unlock) | No |
| **Spinlock** | Same protection, very short critical sections | **RUNNING**, re-checking the lock in a loop | **Yes** |
| **Semaphore** | Up to *N* permits (e.g. 3 workers on a resource) | **BLOCKED** in `wait()` when no permit is left | No |
| **Condition variable** | Wait until a condition becomes true (queue not empty) | **BLOCKED** in `wait()`, releasing its mutex | No |
| **Atomic operation** | One indivisible update (`counter++`, compare-and-swap) | Does not wait: one hardware step | Only that step |

**Scheduler's view:** a BLOCKED thread is not in the ready queue, so the CPU goes to other threads. A spinning thread *is* RUNNING: it occupies a core and uses its time slice without doing useful work.

All five were covered in **Week 5** (atomic and CAS, mutex, spinlock, semaphore, condition variable, producer–consumer). Today we only ask: *what does each do to scheduling?* The live demo below compares the two ways of waiting: spinning vs blocking.
""")],
        "layers": ["app", "os", "res"],
        "code": (("app", "Application code · with a mutex", APP_MUTEX), ("os", "OS kernel · pseudocode", OS_MUTEX)),
        "demo": "spin_vs_mutex",
        "board": ["V19_1"],
        "say": ["Linux'ta kilit bekleyen thread futex ile uyutulur. Scheduling ≠ synchronization.",
                "Açılır bölüm Week 5'in tekrarı: beş aracı yeniden öğretmeyin, yalnızca 'bekleyen thread hangi durumda, CPU harcıyor mu?' sorusunu sorun. Mutex, semaphore ve condition variable bekleyeni BLOCKED yapar; spinlock RUNNING bırakır; atomic işlem hiç beklemez.",
                "Canlı demo: önce 1 çekirdek, kritik bölüm 4. Spinlock satırında T2 3 tick SPINNING: kilidi tutan T1 CPU'yu alamadığı için kilit açılamıyor. Mutex'te T2 uyuyor ve T1 işini bitiriyor: toplam 15 → 13 tick.",
                "Sonra 2 çekirdek: spinlock 9, mutex 10 tick. Kilit sahibi diğer çekirdekte çalışmaya devam ettiği için kısa beklemede dönmek, uyuyup uyanmaktan ucuz. Sonuç: spinlock kısa kritik bölüm + çok çekirdek (kernel içi), mutex uzun ya da belirsiz bekleme.",
                "Kritik bölümü 1 yapın: kimse beklemiyor, iki kilit de aynı. Fark yalnızca çakışma (contention) olduğunda ortaya çıkıyor."],
    },
    {
        "kicker": "Slide 14 · Preemption · all four layers",
        "terms": ["FCFS", "RR", "SRTF", "Preemption", "Quantum"],
        "title": "Same two jobs, three OS policies",
        "body": """
        P1 arrives at 0 (10 ms), P2 arrives at 3 (2 ms). Defaults: <b>2 processes</b>, FCFS.
        Run <b>FCFS</b> (P2 waits 7), then <b>Round Robin, quantum 2</b> (P2 waits 1).
        SRTF is not on the site: P1 0–3, P2 3–5, P1 5–12 (P2 waits 0).
        """,
        "flow": "Preemption is a capability. The algorithm decides WHEN to use it.",
        "layers": ["app", "os", "run", "res"],
        "code": (("app", "Applications (unchanged)", APP_TWO_JOBS), ("os", "OS kernel · three policies (pseudocode)", OS_THREE_POLICIES)),
        "demo": "schedule",
        "demo_args": {"jobs": [("P1", 0, 10), ("P2", 3, 2), ("P3", 20, 1), ("P4", 20, 1)], "n_jobs": 2, "policy": "FCFS", "quantum": 2},
        "board": ["V04_1"],
        "say": ["Geri bağlantı: thread demosunda (LM 9) 'OS her thread'e en fazla 4 tıklık zaman dilimi veriyor' demiştik. O politikanın adı Round Robin, dilimin adı quantum; burada quantum 2.",
                "FCFS: P2 zaman 3'te geldi ama P1 bitene kadar bekliyor.",
                "RR q=2: zaman 2'de P2 henüz yok, P1 devam eder; zaman 4'te sıra P2'ye geçer."],
    },
    {
        "kicker": "Slide 15 · FCFS vs SJF",
        "terms": ["FCFS", "SJF", "Convoy effect"],
        "title": "Same 14 ms of work, different order",
        "body": """
        P1 = 8, P2 = 4, P3 = 2 ms, all at t = 0. <b>FCFS</b>: average wait 6.67 ms (convoy effect).
        <b>SJF</b>: average wait 2.67 ms — but SJF must know burst lengths in advance.
        """,
        "demo": "schedule",
        "demo_args": {"jobs": [("P1", 0, 8), ("P2", 0, 4), ("P3", 0, 2), ("P4", 20, 1)], "n_jobs": 3, "policy": "FCFS", "quantum": 2},
        "board": ["V05_1"],
        "say": ["Toplam iş yine 14 ms. Değişen sadece sıra. Gerçek OS iş süresini bilmez, geçmişten tahmin eder."],
    },
    {
        "kicker": "Slide 16 · SRTF (board only)",
        "terms": ["SRTF", "Starvation"],
        "title": "Shortest Remaining Time First: decide again at every arrival",
        "body": """
        P1 arrives at 0 (8 ms), P2 at 1 (4 ms). At t = 1: P1 has <b>7</b> left, P2 needs <b>4</b> → preempt P1.
        <br>Timeline: P1 0–1 · P2 1–5 · P1 5–12. Waiting: P1 4, P2 0.
        """,
        "flow": "compare remaining times at every arrival",
        "board": ["V06_1"],
        "say": ["SRTF sitede yok; tahtaya çizin. Sürekli kısa iş gelirse uzun iş aç kalabilir."],
    },
    {
        "kicker": "Slide 17 · LIVE DEMO 3 · all four layers",
        "terms": ["FCFS", "SJF", "RR"],
        "title": "One workload, three scheduling policies",
        "flow": "FCFS: Who came first?   ·   SJF: Who has the shortest job?   ·   RR: Who is next in the queue?",
        "body": """
        P1 = 12, P2 = 3, P3 = 2 ms, all at t = 0. <b>Predict:</b> which policy finishes P2 and P3 earliest?
        <br>Expected average waiting: <b>FCFS 9.00</b> · <b>SJF 2.33</b> · <b>RR q=4 5.33</b> ms.
        """,
        "layers": ["app", "os", "run", "res"],
        "code": (("app", "Applications (unchanged)", APP_THREE_JOBS), ("os", "OS kernel · pick_next() (pseudocode)", OS_PICK_NEXT)),
        "demo": "schedule",
        "demo_args": {"jobs": [("P1", 0, 12), ("P2", 0, 3), ("P3", 0, 2), ("P4", 20, 1)], "n_jobs": 3, "policy": "FCFS", "quantum": 4},
        "board": ["V08_1"],
        "say": ["Cevap SJF: P3 zaman 2'de, P2 zaman 5'te biter. Ama SJF iş sürelerini önceden bilmeyi varsayar.",
                "Tahtaya üç soruyu alt alta yazın: FCFS: Who came first? · SJF: Who has the shortest job? · RR: Who is next in the queue? Her politika bu sorulardan birini sorar.",
                "Sorun: P3 yalnızca 2 ms istiyorsa Round Robin neden onu önce çalıştırmıyor? Cevap: RR kısa işleri öne almaz, sıra almayı önceler. RR q=4'te P3 7'ye kadar bekliyor; kısa işi öne alan SJF'dir."],
    },
    {
        "kicker": "Slide 18 · LIVE DEMO 4 · Round Robin",
        "terms": ["RR", "Quantum", "Context switch"],
        "title": "Round Robin: which quantum performs best?",
        "body": """
        Same workload, Round Robin. With quantum 4, P2 runs 4–7 and exits early: a quantum is a <b>limit</b>, not a fixed duration.
        Then try quantum <b>1, 2, 4, 12</b>: average response 1.00 / 2.00 / 3.67 / 9.00 ms;
        real context switches 8 / 5 / 3 / 2. Quantum 12 = FCFS.
        <br><b>Which quantum is best? It depends on the objective.</b>
        Next: the engineering-decision slides in the <i>4 Real-World Systems</i> tab (slides 17–21).
        """,
        "flow": "There is no universally best scheduling policy: the best choice depends on requirements, workload and trade-offs.",
        "sections": [("Which quantum performs best? — decision summary", """
| Performance objective | Best result in this demo | Trade-off |
| --- | --- | --- |
| Minimum average response time | q = 1 | Highest switch count |
| Minimum average waiting time | q = 1 | Highest switch count |
| Minimum context switches | q = 12 | Slowest average response |
| Balanced choice | q = 2 or 4, candidates | Must evaluate switching cost |

q = 2 or q = 4 are **candidates to evaluate**, not a proven optimum: they trade fewer context switches against better response time.

> **Best response time ≠ best overall performance**
> - Small quantum → faster first response, more context switches.
> - Large quantum → fewer context switches, potentially longer response times.
> - Real engineering → measure, compare, optimize.

This simulation does not add the cost of a switch to the total time. A real system must also measure CPU overhead, cache behaviour and throughput.
"""),
                     ("Choosing quantum for different system types", """
| System type | Primary criterion | Quantum selection |
| --- | --- | --- |
| Interactive application | Low response time | Consider a shorter quantum |
| Batch processing | High throughput, low overhead | Consider a longer quantum |
| General-purpose OS | Balance responsiveness and throughput | Workload-adaptive scheduling |
| Real-time system | Deadline compliance, predictability | RR quantum alone may be insufficient |

**Quantum size is an engineering trade-off, not a universal optimization rule.**

Modern Linux and Windows schedulers use more complex policies than classic fixed-quantum Round Robin; real-time systems consider fixed-priority and deadline-based approaches. The q values in this demo are abstract: do not carry them over to real systems.
""")],
        "layers": ["os", "run", "res"],
        "code": (("os", "OS kernel · Round Robin timer tick (pseudocode)", OS_TICK), None),
        "demo": "schedule",
        "demo_args": {"jobs": [("P1", 0, 12), ("P2", 0, 3), ("P3", 0, 2), ("P4", 20, 1)], "n_jobs": 3, "policy": "Round Robin", "quantum": 4},
        "board": ["V07_1", "V08_2"],
        "say": ["Geri bağlantı: LM 14'te adını koyduğumuz Round Robin'i şimdi ayrıntılı inceliyoruz; thread demosundaki (LM 9) 4 tıklık zaman dilimi de bir quantum'du.",
                "9–13 ve 13–17 arasındaki iki P1 kutusu gerçek bir switch değil; kuyrukta başka iş yok.",
                "Küçük quantum: herkes çabuk sıra alır ama switch maliyeti artar. Büyük quantum: RR, FCFS'e döner.",
                "Öğrenciler tabloda q=1'in iki kriterde en iyi sonucu verdiğini görecekler. Ancak context switch sayısı 8. Bunun bir maliyeti var. Bu simülasyonda switch maliyetini toplam zamana eklemedik. Gerçek sistemde CPU overhead, cache davranışı ve throughput da ölçülmeli. Dolayısıyla q=1'in bütün sistemler için en iyi seçim olduğunu söyleyemeyiz.",
                "q=2 veya q=4'ü kesin optimum ilan etmeyin; daha az switch ile daha iyi yanıt süresi arasında değerlendirilecek adaylar. Sorun: 'Would you choose q=1 for a server handling millions of requests?' Beklenen cevap: 'Not necessarily. We must also consider throughput, CPU overhead and workload characteristics.'",
                "İkinci açılır bölüm sistem türüne geçiş: etkileşimli uygulama kısa, batch uzun quantum'u değerlendirir; genel amaçlı OS iş yüküne uyum sağlar; real-time sistemde tek başına RR quantum'u yetmeyebilir. Gerçek sistemler için q=1, 2, 4 gibi kesin değer söylemeyin.",
                "Ana mühendislik mesajı: There is no universally best scheduling policy. Ardından 4. sekmede (Real-World Systems) slayt 17–21'e geçin."],
    },
    {
        "kicker": "Slide 19 · Priority and MLFQ (board only)",
        "terms": ["Priority", "Starvation", "Aging", "MLFQ"],
        "title": "Importance, starvation and adaptive queues",
        "body": """
        <b>Priority</b> (smaller number = higher): P2 0–4, P3 4–6, P1 6–14. Priority means importance, not length.
        <br><b>Starvation</b>: a low-priority task may wait forever → aging / periodic boost.
        <br><b>MLFQ</b>: start in Q0; use a full slice → move down; periodic boost → back to Q0.
        """,
        "board": ["V09_1", "V10_1"],
        "say": ["SJF ile aynı sıra çıkması tesadüf. MLFQ'yu ayrıntı değil strateji olarak anlatın."],
    },
    {
        "kicker": "Slide 20 · Metrics and practice",
        "title": "One task, three clocks",
        "body": """
        <b>Response</b> = first run − arrival · <b>Waiting</b> = time in the ready queue ·
        <b>Turnaround</b> = completion − arrival.
        <br>Practice: P1 = 6, P2 = 2, P3 = 4 at t = 0 → FCFS 4.67 ms, SJF 2.67 ms average wait.
        """,
        "demo": "schedule",
        "demo_args": {"jobs": [("P1", 0, 6), ("P2", 0, 2), ("P3", 0, 4), ("P4", 20, 1)], "n_jobs": 3, "policy": "FCFS", "quantum": 2},
        "board": ["V11_1", "V12_1"],
        "say": ["Öğrencilere 5 dakika verin, kağıda çizsinler; sonra sitede kontrol edin."],
    },
    {
        "kicker": "Slide 21 · Multicore (board only)",
        "title": "Balance the load, but respect cache locality",
        "body": """
        Load balancing moves work to an idle core; <b>affinity</b> keeps a thread where its cache is warm.
        <br>Two cores do not make shared data correct: balance 100, T1 +10, T2 −20 → 90, or 110 / 80 without a lock.
        """,
        "board": ["V13_1"],
        "say": ["Taşımak bedava değil: T3'ün verisi Core 1'in cache'indeydi."],
    },
    {
        "kicker": "Slide 22 · Final mental model",
        "title": "Connect the whole story",
        "body": """
        <b>Programs</b> become processes. A <b>process</b> contains threads.
        The <b>scheduler</b> decides which runnable thread gets CPU time, and where.
        Threads can <b>share memory</b>, so shared state needs <b>synchronization</b>.
        """,
        "flow": "PROGRAM → PROCESS → THREAD(S) → SCHEDULER → CPU CORE(S)",
        "say": ["Çıkış sorusu: bugünkü sonuçlardan hangisi beklemeden, hangisi scheduling'den, hangisi paylaşılan bellekten kaynaklandı?"],
    },
]


# ---------------------------------------------------------------------------
# Demo 1 parameters: what they mean and how we use them in real life
# ---------------------------------------------------------------------------
PARAM_HELP = {
    "len": "How many steps (instructions) the process runs: the length of the program. A CPU instruction takes 1 time unit; an I/O instruction starts an I/O that takes 5 units (OSTEP default).",
    "cpu": "Chance that each instruction is a CPU instruction. 100 = only computing (CPU-bound). 0 = only I/O (I/O-bound). 50 = a mix.",
    "switch": "When the OS switches to another process. SWITCH_ON_IO: as soon as the running process starts I/O (all modern OSes). SWITCH_ON_END: only when it finishes (old single-tasking systems).",
}

PARAM_TABLE = """
| Parameter | What it means | Real-life example |
| --- | --- | --- |
| **P0 / P1** | Two separate processes (two programs) | Two applications open at the same time |
| **Instructions** | Length of the program: how many steps it runs. CPU step = 1 unit, I/O step starts a 5-unit I/O | A short calculation vs. a long video encode |
| **CPU probability 100** | Every step computes: **CPU-bound** | Video encoding, compiling, training an AI model, compression |
| **CPU probability 0** | Every step waits for a device: **I/O-bound** | Copying a file, a database waiting for disk, a web server waiting for the network |
| **CPU probability 50** | A mix of computing and waiting | Web browser, a database query (read, compute, read) |
| **SWITCH_ON_IO** | Switch as soon as the process starts I/O: CPU and I/O overlap | Every modern OS (multiprogramming) |
| **SWITCH_ON_END** | Switch only when the process finishes: the CPU idles during I/O | Old single-tasking systems (e.g. MS-DOS ran one program at a time) |

**In real life we do not set a probability — we measure it:**

- `time ./program` → if **user + sys ≈ real**, the program is CPU-bound. If **real ≫ user + sys**, the program is **waiting** — then find out *where*: I/O is one possible cause; locks, `sleep` or waiting for a CPU are others.
- `top` / `htop` show %CPU per process. `vmstat`'s `wa` (iowait) is **system-wide** idle time spent waiting for I/O, not the I/O wait of one program.
- **Starting points, not formulas:** CPU-bound → about as many active compute threads as cores; I/O-bound → more concurrent work or async I/O helps, but not unlimited threads. Always verify on the real workload.

**The same tools exist on both systems:**

| Goal | Windows | Linux |
| --- | --- | --- |
| Watch CPU usage | Task Manager | `top`, `htop` |
| Inspect threads | Process Explorer | `top -H`, `ps -L` (in htop press `H`) |
| Analyze CPU and I/O waits | Windows Performance Analyzer | `perf`, `iostat`, `pidstat` |
| Measure run time / profile | Visual Studio Profiler | `time`, `perf` |
| Change CPU priority | Task Manager / Windows API | `nice`, `renice` |

**How engineers actually work: 1 Measure → 2 Identify the bottleneck (CPU-bound? I/O-bound? lock contention?) → 3 Optimize (thread count, async I/O, work distribution) → 4 Measure again.**

> In OSTEP *we choose* the CPU probability because we design an experiment. In real software engineering *we measure* the workload, find the bottleneck, design the fix and measure again.
"""


def render_param_explainer(expanded=False):
    with st.expander("ℹ️ What do these parameters mean? Real-life examples", expanded=expanded):
        st.markdown(PARAM_TABLE)


# ---------------------------------------------------------------------------
# Thread-level scheduling demo: one process, two worker threads
# ---------------------------------------------------------------------------
def thread_simulate(cores=1, sleep=3, work=6, quantum=4):
    """main creates T1 (reader: print, sleep, print) and T2 (calculator: print, loop, print),
    then joins both. 1 tick = 1 time unit, global ready queue, Round Robin on each core."""
    progs = {
        "main": [("cpu", 1, "main: create T1 and T2"), ("join", 0, ""), ("cpu", 1, "main: both joined, exit")],
        "T1": [("cpu", 1, "T1: Waiting for I/O..."), ("block", sleep, ""), ("cpu", 1, "T1: Finished waiting!")],
        "T2": [("cpu", 1, "T2: Starting calculation..."), ("cpu", work, ""), ("cpu", 1, "T2: Calculation finished!")],
    }
    st_ = {n: {"pc": 0, "left": progs[n][0][1], "state": "—", "wake": None} for n in progs}
    st_["main"]["state"] = "READY"
    queue, running, used = ["main"], [None] * cores, [0] * cores
    lanes = {n: [] for n in progs}
    core_lanes = [[] for _ in range(cores)]
    output, t, t1_ready_wait = [], 0, 0
    slice_events = []  # (tick, core, thread, "preempted" | "continues")

    def free_core(n):
        for c in range(cores):
            if running[c] == n:
                running[c] = None

    def advance(n):
        s = st_[n]
        s["pc"] += 1
        if s["pc"] >= len(progs[n]):
            s["state"] = "DONE"; free_core(n); return
        op, arg, _ = progs[n][s["pc"]]
        if op == "cpu":
            s["left"] = arg
        elif op == "block":
            s["state"] = "BLOCKED"; s["wake"] = t + 1 + arg; free_core(n)
        elif op == "join":
            if st_["T1"]["state"] == "DONE" and st_["T2"]["state"] == "DONE":
                advance(n)
            else:
                s["state"] = "BLOCKED (join)"; free_core(n)

    while any(s["state"] != "DONE" for s in st_.values()) and t < 200:
        if st_["T1"]["state"] == "BLOCKED" and st_["T1"]["wake"] == t:
            st_["T1"]["state"] = "READY"; queue.append("T1")
            st_["T1"]["pc"] += 1; st_["T1"]["left"] = progs["T1"][st_["T1"]["pc"]][1]
        for c in range(cores):
            r = running[c]
            if r is not None and used[c] >= quantum:
                # preempt only if someone is READY and no core is free for it
                if queue and all(running[x] is not None for x in range(cores)):
                    slice_events.append((t, c, r, "preempted"))
                    st_[r]["state"] = "READY"; queue.append(r); running[c] = None
                elif used[c] == quantum:
                    slice_events.append((t, c, r, "continues"))
        for c in range(cores):
            if running[c] is None and queue:
                r = queue.pop(0); running[c] = r; used[c] = 0; st_[r]["state"] = "RUNNING"
        if st_["T1"]["state"] == "READY" and st_["T1"]["pc"] == 2:
            t1_ready_wait += 1
        for n in progs:
            lanes[n].append(st_[n]["state"])
        for c in range(cores):
            core_lanes[c].append(running[c] or "idle")
        for c in range(cores):
            r = running[c]
            if r is None:
                continue
            s = st_[r]
            s["left"] -= 1; used[c] += 1
            if s["left"] == 0:
                label = progs[r][s["pc"]][2]
                if label:
                    output.append((t + 1, label))
                if r == "main" and s["pc"] == 0:
                    for n in ("T1", "T2"):
                        st_[n]["state"] = "READY"; queue.append(n)
                advance(r)
        if st_["main"]["state"] == "BLOCKED (join)" and st_["T1"]["state"] == "DONE" and st_["T2"]["state"] == "DONE":
            st_["main"]["state"] = "READY"; queue.append("main"); st_["main"]["pc"] = 2; st_["main"]["left"] = 1
        t += 1
    return lanes, core_lanes, output, t, t1_ready_wait, slice_events


STATE_COLORS = {"RUNNING": "#BBF7D0", "READY": "#FEF08A", "BLOCKED": "#BFDBFE", "BLOCKED (join)": "#E9D5FF",
                "DONE": "#F1F5F9", "—": "#FFFFFF"}
STATE_MEANING = [("RUNNING", "Executing CPU instructions", "Yes"),
                 ("READY", "Runnable, waiting for a CPU", "No"),
                 ("BLOCKED", "Waiting for sleep / I/O completion", "No"),
                 ("BLOCKED (join)", "Main waiting for its worker threads", "No"),
                 ("DONE", "Execution completed", "No")]
QUANTUM = 4


def _tname(n):
    return "T0 (main)" if n == "main" else n


def _segments(seq):
    out, a = [], 0
    for i in range(1, len(seq) + 1):
        if i == len(seq) or seq[i] != seq[a]:
            out.append((seq[a], a, i)); a = i
    return out


def thread_events(lanes, core_lanes, sleep, work):
    """Explain every state change of the simulation: list of (start, end, thread, state, why)."""
    total = len(lanes["main"])
    on_core = lambda i: [x for cl in core_lanes for x in [cl[i]] if x != "idle"]
    rows = []
    for n in ("main", "T1", "T2"):
        prev, run_seen, cpu_done = "—", 0, 0
        for state, a, b in _segments(lanes[n]):
            if state in ("—", "DONE"):
                prev = state; continue
            why = ""
            if state == "RUNNING":
                c = next(k for k, cl in enumerate(core_lanes) if cl[a] == n)
                p = core_lanes[c][a - 1] if a > 0 else "idle"
                if p == "idle":
                    cause = f"core {c} was free"
                else:
                    ps = lanes[p][a]
                    cause = {"BLOCKED": f"{_tname(p)} blocked, so core {c} became free",
                             "BLOCKED (join)": f"{_tname(p)} started waiting in pthread_join(), so core {c} became free",
                             "DONE": f"{_tname(p)} finished, so core {c} became free",
                             "READY": f"{_tname(p)}'s {QUANTUM}-tick time slice ended; the scheduler picked {_tname(n)}"}.get(ps, f"core {c} was free")
                if n == "main":
                    why = "Main creates T1 and T2 (pthread_create)" if run_seen == 0 else "pthread_join() completed; main continues and exits"
                elif n == "T1":
                    why = ("Starts its blocking wait (printf, then sleep)" if run_seen == 0 else
                           "Wait is over and it has the CPU: final printf, then T1 finishes")
                else:
                    left = work + 2 - cpu_done
                    why = "Starts calculating" if run_seen == 0 else f"Continues its remaining CPU work ({left} ticks left)"
                if prev == "BLOCKED" and n == "T1":
                    why += f" — {cause}, so no READY wait"
                else:
                    why += f" — {cause}"
                run_seen += 1; cpu_done += b - a
            elif state == "READY":
                busy = ", ".join(_tname(x) for x in on_core(a)) or "—"
                if prev == "—":
                    why = f"Created; waits in the ready queue because every core is busy ({busy})"
                elif prev == "BLOCKED":
                    why = f"Wait finished, but no core is free ({busy} on the CPU) — READY is not RUNNING"
                elif prev == "RUNNING":
                    why = f"Used its {QUANTUM}-tick time slice while another thread was READY → preempted"
                elif prev == "BLOCKED (join)":
                    why = f"T1 and T2 are done; main is runnable but waits for a core ({busy})"
            elif state == "BLOCKED":
                why = f"Blocking wait: sleep({sleep}) for {b - a} ticks — uses no CPU"
            elif state == "BLOCKED (join)":
                why = "Waits in pthread_join() until T1 and T2 finish — uses no CPU"
            rows.append((a, b, _tname(n), state, why))
            prev = state
    rows.sort(key=lambda r: (r[0], r[2]))
    return rows


def _cpu_util(core_lanes):
    total = len(core_lanes[0])
    busy = sum(1 for cl in core_lanes for x in cl if x != "idle")
    return busy / (len(core_lanes) * total) * 100


def render_thread_sched_demo(key, cores=1, sleep=3, work=6):
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        nc = st.radio("Number of CPU Cores", [1, 2], index=[1, 2].index(cores), horizontal=True, key=f"{key}_cores",
                      help="1 core = like running with `taskset -c 0`.")
        st.caption("1 = concurrency · 2 = possible parallelism")
    with c2:
        sl = st.slider("T1 — Blocking Wait Duration", 1, 10, sleep, key=f"{key}_sleep",
                       help="sleep() in the code: a simulated blocking wait.")
        st.caption("T1 remains BLOCKED for the selected number of ticks")
    with c3:
        wk = st.slider("T2 — Calculation Workload", 1, 10, work, key=f"{key}_work",
                       help="The for-loop in calculator(): pure CPU work.")
        st.caption("Total CPU work = 1 tick start + calculation + 1 tick finish")
    with c4:
        st.markdown(f"<div style='font-size:.9rem;font-weight:600;margin-bottom:6px'>Time slice = {QUANTUM} ticks</div>"
                    f"<div style='border:1px solid #CBD5E1;border-radius:8px;padding:6px 10px;font-weight:700'>{QUANTUM} ticks (fixed)</div>",
                    unsafe_allow_html=True)
        st.caption(f"A thread may run for at most {QUANTUM} ticks before a scheduling decision")

    # ---- T2 CPU time calculator
    st.markdown("**T2 — CPU Time Calculator**")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Start (printf)", "1 tick")
    k2.metric("Calculation", f"{wk} ticks")
    k3.metric("Finish (printf)", "1 tick")
    k4.metric("Total CPU Work", f"{wk + 2} ticks")
    st.caption("A tick is an abstract unit of time, not a second. This is the simulator's teaching cost model: "
               "real printf calls do not take a fixed 1 tick. T1 also runs 1 tick before and 1 tick after its wait.")

    lanes, core_lanes, output, total, t1_ready, slices = thread_simulate(nc, sl, wk, QUANTUM)
    events = thread_events(lanes, core_lanes, sl, wk)
    t1 = lanes["T1"]
    wake = next((i for i in range(1, total) if t1[i - 1] == "BLOCKED" and t1[i] != "BLOCKED"), None)
    back = next((i for i in range(wake or 0, total) if t1[i] == "RUNNING"), None)
    preempts = [(tk, r) for tk, c, r, kind in slices if kind == "preempted"]

    # ---- scenario summary
    st.markdown(f"**Current Scenario — {nc} Core{'s' if nc > 1 else ''}, time slice {QUANTUM} ticks**")
    s1, s2, s3, s4 = st.columns(4)
    s1.metric("T1 blocked time", f"{sl} ticks")
    s2.metric("T2 CPU time", f"{wk + 2} ticks")
    s3.metric("Total simulation", f"{total} ticks")
    s4.metric("T1 back on the CPU at", f"t = {back}",
              help="After its wait T1 first becomes READY; it runs only when the scheduler gives it a core.")
    s4.caption(f"BLOCKED t = {t1.index('BLOCKED')}–{wake} ({sl} ticks), then READY {t1_ready} tick(s)")
    st.caption("These values belong to the scenario on the screen and are recalculated when a parameter changes.")

    # ---- key moments
    if wake is not None:
        if t1_ready:
            st.warning(f"**t = {wake}** → T1 wakes up and enters **READY**: its wait is over, but the core is busy.")
        else:
            st.success(f"**t = {wake}** → T1 wakes up and a core is free: it runs immediately (no READY wait).")
    for tk, r in preempts:
        st.warning(f"**t = {tk}** → {_tname(r)}'s {QUANTUM}-tick time slice ends; "
                   f"{', '.join(_tname(x) for cl in core_lanes for x in [cl[tk]] if x not in ('idle', r))} gets the CPU.")

    # ---- timeline with hover explanations
    st.markdown("**Thread states over time** — hover over a block to see *why* it happened (orange outline = key moment)")
    tips = {(e[2], e[0]): f"{e[0]}–{e[1]} · {e[2]} {e[3]}: {e[4]}" for e in events}
    hl = set()
    if wake is not None:
        hl.add(("T1", wake))
    for tk, r in preempts:
        hl.add((_tname(r), tk)); hl.update((_tname(x), tk) for cl in core_lanes for x in [cl[tk]] if x != "idle")
    lane_rows = [(_tname(n), l) for n, l in lanes.items()]
    show_io = st.checkbox("Show External I/O device — optional conceptual example", value=False, key=f"{key}_io",
                          help="Only for explaining real I/O. sleep() does not make a disk work.")
    colors = dict(STATE_COLORS)
    if show_io:
        lane_rows.append(("I/O device (concept)", ["device works" if x == "BLOCKED" else "idle" for x in t1]))
        colors["device works"] = "#FED7AA"
    render_lanes(lane_rows, colors, tips=tips, highlight=hl)
    st.caption("T1: simulated blocking wait (`sleep`). Sleep does not perform disk I/O; it models a thread waiting without consuming CPU."
               + (" The I/O row only illustrates what a real device would do during a read()." if show_io else ""))
    st.markdown("**Which thread is on each core?**")
    render_lanes([(f"Core {c}", [("T0" if x == "main" else x) for x in l]) for c, l in enumerate(core_lanes)],
                 {"T0": "#E5E7EB", "T1": "#BFDBFE", "T2": "#BBF7D0"})

    # ---- state legend
    legend = "".join(f"<tr><td style='padding:4px 8px'><span style='background:{STATE_COLORS[s]};border:1px solid #CBD5E1;"
                     f"border-radius:6px;padding:2px 8px;font-weight:700'>{s}</span></td><td>{m}</td><td style='text-align:center'>{u}</td></tr>"
                     for s, m, u in STATE_MEANING)
    st.markdown("<table style='border-collapse:collapse;font-size:.9rem;margin:6px 0'><tr style='background:#F1F5F9'>"
                "<th style='padding:4px 8px;text-align:left'>State</th><th style='text-align:left'>Meaning</th><th>Uses the CPU?</th></tr>"
                f"{legend}</table>", unsafe_allow_html=True)
    st.caption("**READY consumes no CPU. BLOCKED consumes no CPU.** Only RUNNING does. "
               "main (T0) is the process's first thread: like a parent it creates T1 and T2, then waits in pthread_join.")

    # ---- why table
    with st.expander("❓ Why did this happen? — every state change explained", expanded=True):
        key_ticks = {wake} | {tk for tk, _ in preempts}
        trs = "".join(
            f"<tr style='{'background:#FFF7ED;font-weight:600' if a in key_ticks else ''}'>"
            f"<td style='padding:4px 8px;white-space:nowrap'>{a}–{b}</td><td style='white-space:nowrap'>{th}</td>"
            f"<td style='white-space:nowrap'><span style='background:{STATE_COLORS[s]};border-radius:6px;padding:1px 6px'>{s}</span></td>"
            f"<td style='padding:4px 8px'>{html_mod.escape(w)}</td></tr>" for a, b, th, s, w in events)
        st.markdown("<table style='width:100%;border-collapse:collapse;font-size:.88rem'><tr style='background:#F1F5F9'>"
                    "<th style='padding:4px 8px;text-align:left'>Time</th><th style='text-align:left'>Thread</th>"
                    "<th style='text-align:left'>State</th><th style='text-align:left'>Why?</th></tr>" + trs + "</table>",
                    unsafe_allow_html=True)
        st.caption("Highlighted rows = key moments (T1 wakes up, a time slice ends).")

    with st.expander(f"Tick by tick: every tick numbered, with the {QUANTUM}-tick time slice marked", expanded=False):
        abbr = {"RUNNING": "RUN", "READY": "RDY", "BLOCKED": "BLK", "BLOCKED (join)": "JOIN", "DONE": "·", "—": ""}
        rows = {_tname(n): [abbr[x] for x in l] for n, l in lanes.items()}
        for c, l in enumerate(core_lanes):
            rows[f"Core {c}"] = [("T0" if x == "main" else ("—" if x == "idle" else x)) for x in l]
        why = [""] * total
        for n in ("T1", "T2"):
            seq = lanes[n]
            for i in range(total):
                if seq[i] == "READY":
                    prev = seq[i - 1] if i > 0 else "—"
                    reason = {"—": "new, waits in queue", "BLOCKED": "wait over (woke up)", "RUNNING": "preempted (time slice over)"}.get(prev)
                    if reason:
                        why[i] = (why[i] + " · " if why[i] else "") + f"{n} {reason}"
        rows["Why READY?"] = why
        marks = [""] * total
        for tk, c, r, kind in slices:
            who = "T0" if r == "main" else r
            marks[tk] = (marks[tk] + " " if marks[tk] else "") + (f"⏱ {who} out" if kind == "preempted" else f"⏱ {who} stays")
        rows[f"Time slice ({QUANTUM})"] = marks
        grid = pd.DataFrame(rows, index=[str(i) for i in range(total)]).T
        gcol = {"RUN": "#BBF7D0", "RDY": "#FEF08A", "BLK": "#BFDBFE", "JOIN": "#E9D5FF"}
        st.dataframe(grid.style.map(lambda v: f"background-color: {gcol.get(v, '')}" if v in gcol else ""), width="stretch")
        if slices:
            st.caption("⏱ out = the time slice ended and another thread was READY, so the OS preempted this one. "
                       "⏱ stays = the time slice ended but nobody else was waiting for that core, so the same thread kept the CPU.")
        else:
            st.caption(f"No thread used a full {QUANTUM}-tick time slice in this run.")
    with st.expander(f"What exactly does the scheduler do with a time slice of {QUANTUM} ticks?", expanded=False):
        st.markdown(f"""
1. When a core is free, the scheduler takes the thread at the **head of the ready queue** and runs it.
2. It counts the ticks the thread runs. After **{QUANTUM} ticks** it makes a **scheduling decision**:
   if another thread is READY and no core is free, the running thread is **preempted** (back to the end of the ready queue);
   if nobody is waiting, the same thread simply continues.
3. A thread also gives up the core earlier if it **blocks** (sleep, I/O, join) or **finishes**.

**The time slice limits one scheduling turn, not the total work a thread can do:** T2 needs {wk + 2} ticks of CPU and gets them in turns of at most {QUANTUM}.
A woken thread becomes READY; *when* it runs depends on the ready-queue order and on this decision, not on the time slice alone.

*Later in the course this policy gets its name, Round Robin, and the time slice is called the quantum (LM 14, Demo 4).*
""")
    with st.expander("Who decides each parameter?", expanded=False):
        st.markdown("""
| Parameter | Who decides? | What it really means |
| --- | --- | --- |
| Number of CPU cores | Hardware, and the OS's allocation | How many threads can execute at the same instant |
| Time slice (4 ticks) | **OS** scheduler policy | How long a thread may keep the CPU before the OS can switch |
| T1 blocking wait | **Application** developer: `sleep(3)` | Requested wait; when T1 runs again still depends on the scheduler |
| T2 calculation workload | **Application**'s workload: the loop | Amount of work; how long it takes depends on CPU, load and policy |
| Thread priority | Application **requests**, OS **decides** | e.g. `nice`, `pthread_setschedparam` |

**Application defines the workload. The OS controls CPU allocation. Hardware determines execution capacity.**
""")
    st.markdown("**Program output, in order**")
    st.code("\n".join(f"t={t:>2}  {line}" for t, line in output), language="text")

    # ---- 1 vs 2 cores
    st.markdown("**What changes when we increase CPU cores from 1 to 2 without changing the application workload?**")
    comp = []
    for c_ in (1, 2):
        l_, cl_, _, tot_, rw_, _ = thread_simulate(c_, sl, wk, QUANTUM)
        comp.append({"CPU cores": c_, "Total completion time": f"{tot_} ticks", "CPU utilization": f"{_cpu_util(cl_):.0f}%",
                     "T1 READY wait after waking": f"{rw_} tick(s)", "Selected": "◀ on screen" if c_ == nc else ""})
    st.dataframe(pd.DataFrame(comp), hide_index=True, width="stretch")
    st.caption("CPU utilization = used core-ticks ÷ available core-ticks (cores × total time). "
               "With 2 cores one core is often idle while the other works, so utilization drops even though the program finishes sooner or at the same time.")
    blocked_cpu = sum(1 for i, s in enumerate(t1) if s == "BLOCKED" and any(cl[i] == "T2" for cl in core_lanes))
    st.success(f"T1's wait did not stop T2: T2 ran during {blocked_cpu} of T1's {sl} blocked ticks.")

    st.markdown("""
<div style='border-left:4px solid #0D9488;background:#F0FDFA;padding:10px 14px;border-radius:6px'>
<b>Engineering Lessons — what did we learn?</b><ul style='margin:6px 0 0 0'>
<li>A process can contain multiple independently scheduled threads.</li>
<li>Blocking one thread does not necessarily block the whole process.</li>
<li>CPU time is different from elapsed time.</li>
<li>A completed wait makes a thread READY, not automatically RUNNING.</li>
<li>A time slice limits a scheduling turn, not the total work a thread can perform.</li></ul></div>
""", unsafe_allow_html=True)


APP_THREAD_SCHED = """#include <stdio.h>
#include <pthread.h>
#include <unistd.h>

void *reader(void *arg) {                 // T1
    printf("T1: Waiting for I/O...\\n");
    sleep(3);                             // blocking wait, no CPU
    printf("T1: Finished waiting!\\n");
    return NULL;
}

void *calculator(void *arg) {             // T2
    printf("T2: Starting calculation...\\n");
    volatile unsigned long result = 0;
    for (unsigned long i = 0; i < 100000000UL; i++)
        result += i;                      // CPU work
    printf("T2: Calculation finished!\\n");
    return NULL;
}

int main(void) {                          // main thread (T0): the "parent"
    pthread_t t1, t2;
    pthread_create(&t1, NULL, reader, NULL);      // create child T1
    pthread_create(&t2, NULL, calculator, NULL);  // create child T2
    pthread_join(t1, NULL);                       // wait for T1 (like wait())
    pthread_join(t2, NULL);                       // wait for T2
    return 0;
}"""
OS_THREAD_SCHED = """// Simplified OS scheduling logic
// Teaching pseudocode, not actual Linux code

if (thread_T1.blocks()) {
    thread_T1.state = BLOCKED;
    remove_from_runnable_set(thread_T1);
    Thread *next = choose_ready_thread();   // T2
    context_switch(next);
}

// When T1's wait finishes:
thread_T1.state = READY;                    // not RUNNING yet
add_to_runnable_set(thread_T1);"""
RUN_THREAD_CMDS = """gcc -O0 -pthread thread_demo.c -o thread_demo
./thread_demo                 # all cores: T1 and T2 may run in parallel
taskset -c 0 ./thread_demo    # one logical CPU: concurrency, no parallelism
time ./thread_demo            # real vs user+sys: T1's sleep costs no CPU"""

MEASURE_CMDS = """# GNU time (Debian/Ubuntu: sudo apt install time)
/usr/bin/time -v ./thread_demo

# Fields to read:
#   Elapsed (wall clock) time      about 3 s  <- T1's sleep(3)
#   User time (seconds)            T2's loop: the real CPU work
#   Voluntary context switches     a thread blocked and gave up the CPU
#   Involuntary context switches   the scheduler preempted a thread

# Compare: remove sleep(3) (CPU-bound) or time a large file copy (I/O-bound)
# Measured on this site's Linux server (18 Oct 2026):
#   thread_demo  wall 3.00 s   user 0.13 s   voluntary 3     involuntary 1-329
#   no sleep     wall 0.15 s   user 0.13 s   CPU share 88%
#   dd sync I/O  wall 0.16 s   sys  0.04 s   voluntary 327   involuntary 3
# Try it: the panel below runs the real program on the server."""

THREAD_SLIDES = [
    {
        "kicker": "Slide 8 · Thread-level scheduling · Layers 1–2",
        "title": "One process, two threads: who does the OS schedule?",
        "body": """
        In Week 4 we saw that a process can contain several threads. This week: the OS <b>schedules those threads</b>.
        <table style='width:100%;border-collapse:collapse;margin:10px 0;font-size:1rem'>
        <tr style='background:#F1F5F9'><th style='text-align:left;padding:5px'>Thread</th><th style='text-align:left'>What it does</th><th style='text-align:left'>Does it use the CPU?</th></tr>
        <tr><td style='padding:5px'><b>T0 · main</b></td><td>Creates the threads, waits in <code>pthread_join()</code></td><td>Yes, while creating and when it continues</td></tr>
        <tr><td style='padding:5px'><b>T1 · file reader</b></td><td>Starts I/O, waits, processes the data · <code>RUNNING → BLOCKED (I/O) → READY → RUNNING</code></td><td>Yes, in its RUNNING phases</td></tr>
        <tr><td style='padding:5px'><b>T2 · calculator</b></td><td>Computes</td><td>Yes, in its RUNNING phases</td></tr></table>
        <br><br><b>main (T0)</b> is the process's first thread, the one that runs <code>main()</code>. Like a <i>parent</i>, it creates
        its <i>children</i> T1 and T2 with <code>pthread_create()</code> and then waits for them in <code>pthread_join()</code> —
        just as a parent process waits for its child with <code>wait()</code> after <code>fork()</code> (Week 3).
        <br><br><b>One process ≠ one execution flow · One blocked thread ≠ entire process blocked</b>
        """,
        "flow": "CPU allocation — snapshot at t = 4:  Core 0 → T2 (RUNNING)  ·  T1 → BLOCKED (I/O)  ·  T0 → BLOCKED (join)",
        "sections": [
            ("I/O-bound ≠ CPU-free", """
A file reader must **execute CPU instructions to request I/O**. While the device works it is **BLOCKED** and uses no CPU.
When the I/O completes it becomes **READY**, and then **RUNNING** again to process the data.

`T1: RUNNING (request I/O) → BLOCKED (device works) → READY → RUNNING (process data)`

**Can a thread be both I/O-bound and RUNNING?** Yes. *I/O-bound* describes the workload (it mostly waits),
not the thread's current state. RUNNING is a state of the thread, not of the I/O device.
"""),
            ("Which activities do not execute as CPU threads?", """
| Activity | Does it run as a thread (RUNNING)? | Why |
| --- | --- | --- |
| Disk transferring data | No | Device / controller activity |
| DMA copying into memory | No | The DMA hardware moves the data |
| Network card receiving packets | No | Happens in the NIC hardware |
| SSD internal flash operations | No | The SSD controller does it |
| GPU shader computation | Not as a CPU thread | Separate GPU execution units |
| Hardware timer counting | No | A hardware timer |
| A BLOCKED thread | Not while it waits | It may run later |
| A READY thread | Not at this moment | It waits for a CPU |

Careful: while devices work, the CPU may still run **interrupt handlers and driver code**, so device work is not "free" for the CPU.

> Hardware activities do not have application-thread states. READY, RUNNING and BLOCKED describe software execution contexts.
"""),
            ("Application vs OS vs Hardware in this demo", """
| Application | Operating system | Hardware |
| --- | --- | --- |
| T1: `read(file)` (here `sleep(3)`) | Manages thread states and scheduling | CPU executes instructions |
| T2: `calculate()` | Handles blocking, wake-up and CPU assignment | Storage controller performs the device operation |
| T0: `pthread_join()` | Chooses which READY thread runs, and for how long | DMA transfers the data where supported |

**Application defines the workload. The OS controls CPU allocation. Hardware determines execution capacity.**
"""),
        ],
        "layers": ["app", "os"],
        "terms": ["Thread", "Main thread", "Blocking call", "pthread_join", "DMA"],
        "code": (("app", "Application code · C (POSIX threads)", APP_THREAD_SCHED), ("os", "OS kernel · pseudocode", OS_THREAD_SCHED)),
        "board": ["V18_1"],
        "say": ["Week 4'te bir process'in birden çok thread içerebileceğini gördük. Bu hafta OS'nin bu thread'leri nasıl zamanladığını görüyoruz.",
                "T1 bloke, ama bu bütün uygulamanın durması demek değil: T2 çalışmaya devam edebilir.",
                "sleep(3) gerçek dosya okuma değil; thread'in CPU kullanmadan beklemesini temsil ediyor. Gerçek I/O için read() kullanılabilir.",
                "pthread_create() kullanıcı alanındaki kütüphane arayüzü; Linux'ta thread'i kernel mekanizmaları oluşturur.",
                "main (T0) process'in ilk thread'i. Week 3'teki ebeveyn-çocuk ilişkisini hatırlatın: ebeveyn fork() ile çocuk yaratıp wait() ile bekliyordu; burada main pthread_create() ile T1 ve T2'yi yaratıp pthread_join() ile bekliyor.",
                "Teknik not: POSIX thread'leri eşittir, OS aralarında ebeveyn-çocuk hiyerarşisi tutmaz; herhangi bir thread başka bir thread'i join edebilir. 'Ebeveyn' process'lerden ödünç alınmış bir benzetme.",
                "Altta 'CPU allocation — snapshot at t = 4' yazıyor: Core 0 T2'ye sürekli verilmiş değil, yalnızca o anda T2 çalışıyor.",
                "Üç açılır bölümü sırayla açın: I/O-bound CPU kullanmamak demek değildir; disk, DMA, ağ kartı gibi donanım faaliyetlerinin thread durumu yoktur; uygulama, OS ve donanım ayrı işler yapar."],
        "say_en": ["In Week 4 we learned that a process can contain multiple threads. This week we learn how the OS schedules those threads.",
                   "T1 is blocked, but that does not mean the entire application must stop: T2 can still run.",
                   "sleep(3) is not a real file read; it stands for a thread waiting without using the CPU. For real blocking I/O we could use read().",
                   "pthread_create() is a user-space library interface; on Linux the thread is created by kernel mechanisms.",
                   "main (T0) is the process's first thread. Recall the parent-child relation from Week 3: the parent created a child with fork() and waited with wait(); here main creates T1 and T2 with pthread_create() and waits with pthread_join().",
                   "Technical note: POSIX threads are peers; the OS keeps no parent-child hierarchy between them, and any thread can join another. 'Parent' is an analogy borrowed from processes.",
                   "The flow line says 'CPU allocation — snapshot at t = 4': Core 0 is not permanently given to T2; T2 just happens to run at that moment.",
                   "Open the three sections in order: I/O-bound does not mean CPU-free; hardware activities such as disk, DMA or the network card have no thread states; application, OS and hardware do different jobs."],
        "qa": [("Çizelgedeki main nedir?",
                "Process başlarken OS'nin oluşturduğu ilk thread (main thread, T0); main() fonksiyonunu çalıştırır. Bir ebeveyn gibi T1 ve T2'yi yaratır (zaman 0), sonra pthread_join ile onları bekler (JOIN, CPU kullanmaz) ve ikisi bitince return ile process'i sonlandırır (zaman 11).",
                "What is main in the timeline?",
                "The first thread the OS creates when the process starts (main thread, T0); it runs main(). Like a parent it creates T1 and T2 (time 0), then waits for them in pthread_join (JOIN, no CPU) and ends the process with return once both are done (time 11)."),
               ("I/O-bound bir thread hiç CPU kullanmaz mı?",
                "Kullanır. I/O'yu istemek ve gelen veriyi işlemek CPU komutlarıdır; thread o anlarda RUNNING'dir. Yalnızca cihazın çalıştığı süre boyunca BLOCKED olur ve CPU kullanmaz. I/O-bound iş yükünün özelliğidir, o anki durum değil.",
                "Does an I/O-bound thread use no CPU at all?",
                "It does use the CPU. Requesting the I/O and processing the data are CPU instructions, and the thread is RUNNING then. Only while the device works is it BLOCKED and CPU-free. I/O-bound describes the workload, not the current state."),
               ("Diskin veri aktarması ya da DMA bir thread olarak RUNNING olur mu?",
                "Hayır. Bunlar donanım faaliyetleridir; READY, RUNNING ve BLOCKED yazılım yürütme bağlamlarının durumlarıdır. Ama cihazlar çalışırken CPU'da interrupt handler ve sürücü kodu çalışabilir.",
                "Does the disk's data transfer or DMA run as a thread (RUNNING)?",
                "No. These are hardware activities; READY, RUNNING and BLOCKED are states of software execution contexts. But while devices work, interrupt handlers and driver code may run on the CPU."),
               ("Thread'lerde de process'lerdeki gibi gerçek bir ebeveyn-çocuk ilişkisi var mı?",
                "Hayır, bu bir benzetme. Process'lerde ebeveyn-çocuk ilişkisi OS tarafından tutulur (fork/wait). POSIX thread'leri eşittir: herhangi bir thread başka bir thread'i join edebilir. Ama main'in yaratıp beklemesi, fork() ve wait() ile aynı kalıbı izler.",
                "Do threads have a real parent-child relation like processes?",
                "No, it is an analogy. For processes the OS keeps the parent-child relation (fork/wait). POSIX threads are peers: any thread can join another. But main creating and then waiting follows the same pattern as fork() and wait()."),
               ("Bu programda kaç process ve kaç thread var?",
                "Bir process (P0) ve üç thread: main (T0), T1 ve T2. İki worker thread'in (T1, T2) davranışını inceliyoruz; main ise pthread_join'de bekliyor.",
                "How many processes and threads does this program have?",
                "One process (P0) and three threads: main (T0), T1 and T2. We study the two worker threads (T1, T2); main waits in pthread_join."),
               ("T1 uyurken CPU kullanır mı?",
                "Hayır. sleep(3) sırasında T1 BLOCKED durumundadır ve runnable kümesinde değildir.",
                "Does T1 consume CPU while sleeping?",
                "No. During sleep(3) T1 is BLOCKED and not in the runnable set.")],
    },
    {
        "kicker": "Slide 9 · Thread-level scheduling · LIVE · Layers 3–4",
        "title": "What happens to T1 and T2?",
        "body": """
        <b>Predict:</b> can T2 run while T1 is blocked? Which thread finishes first? Is the order guaranteed?
        <br>Start with <b>1 core</b> (like <code>taskset -c 0</code>), then 2 cores. Change the sleep and calculation lengths.
        <br><i>Illustrative timeline in ticks, not measured time: real order and CPU sharing can vary.</i>
        """,
        "layers": ["run", "res"],
        "code": (("app", "Run it yourself · Linux / WSL", RUN_THREAD_CMDS), ("os", "Measure it yourself · preview of Week 11", MEASURE_CMDS)),
        "demo": "thread_sched",
        "demo2": "real_measure",
        "board": ["V18_1"],
        "say": ["Süre kalırsa ölçün (Week 11 önizlemesi): /usr/bin/time -v ile real yaklaşık 3 s, user çok daha küçük; voluntary context switch'ler bloke olmayı, involuntary olanlar preemption'ı sayar. Sayılar makineye göre değişir, öğrenciler kendi sonuçlarını kaydetsin.",
                "Üç sonucu öğrencilere buldurun: T1'in beklemesi T2'yi engellemez; T1 uyanınca önce READY olur; CPU'ya hangi thread'in alınacağına scheduler karar verir.",
                "Tek çekirdekte T1 uyandığında T2 çalışıyorsa T1 1 tık READY bekliyor. İki çekirdekte hiç beklemiyor.",
                "Hesap süresini 1'e indirin ya da uykuyu 8'e çıkarın: 'Finished' satırlarının sırası değişiyor. Sıra garanti değil.",
                "taskset -c 0, CPU 0'a izin varsa programı tek mantıksal CPU'da çalıştırır; izin yoksa kullanılabilir başka bir CPU seçin.",
                "Round Robin'i henüz anlatmadık; kontrolde genel isim var: 'Time slice = 4 ticks'. Sezgisel söyleyin: 'bir thread en fazla 4 tick çalışır, sonra scheduler karar verir'. Round Robin ve quantum adlarını LM 14'teki preemption demosunda koyup Demo 4'te (LM 18) ayrıntılandırın; ikisinde de bu demoya geri dönün. Tick tablosundaki ⏱ işaretleri dilimin dolduğu anları gösterir.",
                "Anlatım sırası: 1) 1 çekirdek, bekleme 3, hesap 6, zaman dilimi 4. 2) T2 CPU Time Calculator: 6 hesap + 2 printf = 8 tick. 3) T1'in 2–5 arası BLOCKED olduğunu gösterin. 4) Sorun: T1 t=5'te READY, neden RUNNING değil? 5) t=6'da T2'nin zaman dilimi doluyor, T1 seçiliyor (turuncu çerçeveli bloklar, 'Why did this happen?' tablosu). 6) Çekirdeği 2 yapın: aynı thread'ler farklı çekirdeklerde, toplam 12 → 10 tick, kullanım %100 → %60. 7) Bekleme süresini artırın ve toplam süreye etkisini karşılaştırın.",
                "Zaman çizelgesindeki bir bloğun üzerine gelince 'neden?' açıklaması çıkıyor. Öğrencilere renkleri ezberletmeyin; her geçişte scheduler'ın hangi kararı verdiğini sordurun."],
        "say_en": ["If time allows, measure it (preview of Week 11): with /usr/bin/time -v, real is about 3 s and user much smaller; voluntary context switches count blocking, involuntary ones count preemption. Numbers vary by machine; let students record their own.",
                   "Let students find three results: T1's wait does not block T2; when T1 wakes it becomes READY first; the scheduler decides which thread gets the CPU.",
                   "On one core, if T2 is running when T1 wakes, T1 waits 1 tick in READY. On two cores it does not wait at all.",
                   "Set the calculation to 1 or the sleep to 8: the order of the 'Finished' lines changes. The order is not guaranteed.",
                   "taskset -c 0 runs the program on one logical CPU if CPU 0 is allowed; otherwise pick another available CPU.",
                   "We have not taught Round Robin yet; the control uses the general name 'Time slice = 4 ticks'. Say it intuitively: 'a thread runs for at most 4 ticks, then the scheduler decides'. Name Round Robin and the quantum in the preemption demo on LM 14, work it out in Demo 4 (LM 18), and come back to this demo both times. The ⏱ marks in the tick table show when a slice ended.",
                   "Teaching order: 1) 1 core, wait 3, calculation 6, time slice 4. 2) T2 CPU Time Calculator: 6 calculation + 2 printf = 8 ticks. 3) Show T1 BLOCKED from 2 to 5. 4) Ask: T1 is READY at t=5, why not RUNNING? 5) At t=6 T2's time slice ends and T1 is picked (orange-outlined blocks, 'Why did this happen?' table). 6) Set 2 cores: the same threads on different cores, total 12 → 10 ticks, utilization 100% → 60%. 7) Increase the wait and compare its effect on the total time.",
                   "Hovering over a timeline block shows why it happened. Do not let students memorize colors; ask which scheduler decision each change reflects."],
        "qa": [("T1 bloke iken T2 çalışabilir mi?",
                "Evet. Varsayılan ayarlarda T2, T1'in uyuduğu 3 tıkın hepsinde çalışıyor.",
                "Can T2 run while T1 is blocked?",
                "Yes. With the default settings T2 runs during all 3 ticks of T1's sleep."),
               ("Hangi thread önce biter? Sıra garanti mi?",
                "Varsayılanda (uyku 3, hesap 6) T1 önce biter. Hesap 1 veya uyku 8 olunca T2 önce biter. Sıra garanti değil; scheduler ve iş süreleri belirler.",
                "Which thread finishes first? Is the order guaranteed?",
                "With the defaults (sleep 3, calculation 6) T1 finishes first. With calculation 1 or sleep 8, T2 finishes first. The order is not guaranteed; the scheduler and the work lengths decide."),
               ("Simülatörde varsayılan ayarla T1 önce bitiyor, gerçek programda ise T2. Neden?",
                "Simülatörde hesap 6 tık, uyku 3 tık. Gerçek programda 100 milyon adımlık döngü sunucumuzda yaklaşık 0,13 s sürüyor, uyku ise 3 s. Sıra işlerin göreli uzunluğuna ve scheduler'a bağlı; bu yüzden garanti değil.",
                "In the simulator T1 finishes first by default, in the real program T2 does. Why?",
                "In the simulator the calculation is 6 ticks and the sleep 3 ticks. In the real program the 100-million-step loop takes about 0.13 s on our server, the sleep 3 s. The order depends on the relative lengths and the scheduler, so it is not guaranteed."),
               ("Gerçek ölçümde I/O işinde voluntary, CPU işinde CPU payı neden yüksek?",
                "dd her senkron yazmada diski bekleyip bloke oluyor: 327 voluntary context switch. Uykusuz thread_demo neredeyse hiç beklemiyor: CPU payı %88. Involuntary sayısı sunucudaki diğer yüke göre değişiyor.",
                "In the real measurement, why is voluntary high for the I/O job and CPU share high for the CPU job?",
                "dd blocks on every synchronous write while waiting for the disk: 327 voluntary context switches. thread_demo without sleep hardly waits: 88% CPU share. The involuntary count varies with other load on the server."),
               ("T1 uyandığında neden hemen çalışmadı?",
                "Uyanan thread önce READY olur ve hazır kuyruğuna girer. O anda CPU'da T2 çalışıyordu; T2'nin dilimi dolduğunda scheduler kuyruğun başındaki T1'i seçti. Yani belirleyici olan yalnızca quantum değil, hazır kuyruğun sırası ve scheduler'ın kararı.",
                "Why did T1 not run as soon as it woke up?",
                "A thread that wakes up first becomes READY and joins the ready queue. T2 was on the CPU at that moment; when T2's slice ended, the scheduler picked T1 from the head of the queue. So it is not only the quantum but also the ready-queue order and the scheduler's decision."),
               ("Zaman dilimi (quantum) 4 ne demek?",
                "OS bir thread'e CPU'yu en fazla 4 tick kesintisiz verir. Dilim dolduğunda başka READY thread varsa onu keser (⏱ out); yoksa aynı thread devam eder (⏱ stays). Thread daha önce bloke olur ya da biterse dilimin tamamını kullanmaz. Bu, uygulamanın sleep süresi değil, scheduler'ın politikasıdır.",
                "What does the time slice (quantum) of 4 mean?",
                "The OS gives a thread the CPU for at most 4 ticks without interruption. When the slice ends, it preempts the thread if another one is READY (⏱ out); otherwise the same thread continues (⏱ stays). A thread that blocks or finishes earlier does not use the whole slice. This is the scheduler's policy, not the application's sleep time."),
               ("T2'nin hesabı 6 seçili ama T2 8 tick RUNNING görünüyor. Neden?",
                "T2 döngüden önce ve sonra birer printf yapıyor; simülatör her printf'i 1 tick CPU sayıyor: 1 + 6 + 1 = 8. Aynı şekilde T1 de uykudan önce ve sonra 1'er tick çalışıyor.",
                "T2's calculation is set to 6, but T2 is RUNNING for 8 ticks. Why?",
                "T2 prints once before and once after the loop, and the simulator counts each printf as 1 tick of CPU: 1 + 6 + 1 = 8. Likewise T1 runs 1 tick before and 1 tick after its sleep."),
               ("T1 3 tick bloke kalıyor ama neden t=6'da, yani bloke olduktan 4 tick sonra tekrar çalışıyor?",
                "T1 t=2–5 arası BLOCKED (3 tick). t=5'te bekleme bitiyor ve T1 READY oluyor, ama çekirdekte T2 var. T2'nin 4 tick'lik zaman dilimi t=6'da doluyor ve scheduler T1'i seçiyor. Yani 3 tick bekleme + 1 tick READY. İki çekirdekte boş çekirdek olduğu için READY beklemesi 0.",
                "T1 is blocked for 3 ticks, so why does it run again only at t=6, 4 ticks after blocking?",
                "T1 is BLOCKED from t=2 to 5 (3 ticks). At t=5 the wait ends and T1 becomes READY, but T2 is on the core. T2's 4-tick time slice ends at t=6 and the scheduler picks T1. So 3 ticks of waiting + 1 tick READY. With 2 cores a core is free, so the READY wait is 0."),
               ("Çekirdek 2 olunca CPU kullanımı neden %100'den %60'a düşüyor?",
                "Kullanım = kullanılan çekirdek-tick ÷ kullanılabilir çekirdek-tick. Tek çekirdekte 12 tick'in hepsi dolu (12/12). İki çekirdekte program 10 tick'te bitiyor ama 20 çekirdek-tick'in yalnızca 12'si dolu: bir çekirdek çoğu zaman boş. Program hızlandı, ama donanımın tamamı kullanılmadı.",
                "With 2 cores, why does CPU utilization drop from 100% to 60%?",
                "Utilization = used core-ticks ÷ available core-ticks. On one core all 12 ticks are busy (12/12). On two cores the program finishes in 10 ticks, but only 12 of the 20 core-ticks are used: one core is mostly idle. The program got faster, but not all hardware was used."),
               ("Tick nedir?",
                "Simülatörün soyut zaman birimi; mutlaka 1 saniye ya da 1 milisaniye değildir. Gerçek süreleri sitedeki 🔬 gerçek ölçüm gösterir.",
                "What is a tick?",
                "The simulator's abstract unit of time; not necessarily one second or one millisecond. The 🔬 real measurement on the site shows real durations."),
               ("Bu parametrelere kim karar verir?",
                "Çekirdek sayısı donanım ve OS; zaman dilimi OS scheduler; T1'in uyku süresi uygulama (sleep(3)); T2'nin iş miktarı uygulamanın iş yükü; öncelik ise uygulama ister, OS karar verir. Uygulama işi tanımlar, OS CPU'yu dağıtır, donanım kapasiteyi belirler.",
                "Who decides these parameters?",
                "Core count: hardware and the OS; time slice: the OS scheduler; T1's sleep: the application (sleep(3)); T2's amount of work: the application's workload; priority: the application requests, the OS decides. The application defines the workload, the OS allocates the CPU, hardware sets the capacity."),
               ("Bu örnek bir thread pool mu?",
                "Hayır. Burada her iş için pthread_create ile yeni thread yaratılıyor ve iş bitince thread sona eriyor. Thread pool'da sabit sayıda thread baştan yaratılır ve kuyruktan sıradaki işi alarak tekrar tekrar kullanılır (Week 4). Real-World Systems'teki bilet örneğindeki worker pool bir thread pool'dur.",
                "Is this example a thread pool?",
                "No. Here each job gets a new thread from pthread_create, and the thread ends when the job is done. A thread pool creates a fixed set of threads up front and reuses them, each taking the next job from a queue (Week 4). The worker pool in the Real-World ticket example is a thread pool."),
               ("real ≫ user + sys her zaman I/O-bound demek mi?",
                "Hayır. Sadece programın beklediğini gösterir. Bekleme I/O olabilir, ama kilit, sleep veya CPU sırası beklemek de olabilir. Bizim thread_demo %5 CPU payıyla bekliyor, ama sebebi I/O değil sleep(3).",
                "Does real ≫ user + sys always mean I/O-bound?",
                "No. It only shows that the program waits. The wait may be I/O, but also a lock, sleep or waiting for a CPU. Our thread_demo waits with a 5% CPU share, but the reason is sleep(3), not I/O."),
               ("Main thread neden iki thread'i de bekliyor?",
                "pthread_join() olmasaydı main return edip process'i bitirebilir, T1 ve T2'nin işi yarıda kalırdı.",
                "Why does the main thread wait for both threads?",
                "Without pthread_join() main could return and end the process, cutting T1 and T2 off mid-work."),
               ("OS, bir thread bloke iken aynı process'ten başka bir thread çalıştırabilir mi?",
                "Evet.",
                "Can the OS run another thread of the same process while one thread is blocked?",
                "Yes."),
               ("Uygulama T2'nin CPU'yu tam olarak ne zaman alacağına karar verir mi?",
                "Hayır. Uygulama thread oluşturur ve scheduling ile ilgili istekte bulunabilir; CPU zamanlamasını OS kendi politikalarıyla yönetir.",
                "Does the application decide exactly when T2 gets the CPU?",
                "No. The application creates threads and can request scheduling-related behavior, but the OS controls CPU scheduling under its policies."),
               ("time çıktısında real yaklaşık 3 s, user ise çok daha küçük. Bu ne demek?",
                "Programın zamanının çoğu T1'in uykusunu beklemekle geçiyor; CPU'yu az kullanıyor. real ≫ user + sys, beklemenin baskın olduğunu gösterir.",
                "In the time output real is about 3 s but user is much smaller. What does that mean?",
                "Most of the program's time is spent waiting for T1's sleep; it uses little CPU. real ≫ user + sys shows that waiting dominates."),
               ("Voluntary ve involuntary context switch arasındaki fark nedir?",
                "Voluntary: thread bloke olup CPU'yu kendisi bıraktı (sleep, I/O, join). Involuntary: scheduler thread'i kesti (preemption, quantum doldu).",
                "What is the difference between voluntary and involuntary context switches?",
                "Voluntary: the thread blocked and gave up the CPU itself (sleep, I/O, join). Involuntary: the scheduler preempted it (preemption, quantum expired)."),
               ("Daha fazla thread her zaman performansı artırır mı?",
                "Hayır. Çekirdek sayısı, iş yükü türü, context switch maliyeti ve senkronizasyon maliyeti belirler.",
                "Does creating more threads always improve performance?",
                "No. Core count, workload type, context-switch overhead and synchronization costs decide.")],
    },
]

SLIDES[7:7] = THREAD_SLIDES


# ---------------------------------------------------------------------------
# Real measurement on the Linux server (the same counters /usr/bin/time -v reads)
# ---------------------------------------------------------------------------
import time as _time
import platform as _platform

REAL_DIR = BASE_DIR / "real"
BIN_DIR = Path(tempfile.gettempdir()) / "osx_bin"


@st.cache_resource(show_spinner="Compiling thread_demo.c with gcc (first run only)...")
def _compile_thread_demo():
    gcc = shutil.which("gcc") or shutil.which("cc")
    if not gcc:
        raise RuntimeError("gcc is not installed on this server.")
    BIN_DIR.mkdir(exist_ok=True)
    out = BIN_DIR / "thread_demo"
    r = subprocess.run([gcc, "-O0", "-pthread", str(REAL_DIR / "thread_demo.c"), "-o", str(out)],
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip() or "gcc failed")
    return str(out)


def measure_child(cmd, pin_cpu=None, timeout=40):
    """Run cmd and return wall time plus the child's own rusage (os.wait4), so that
    programs started by other users of the site do not leak into the numbers."""
    def pre():
        if pin_cpu is not None:
            os.sched_setaffinity(0, {pin_cpu})
    t0 = _time.perf_counter()
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                         preexec_fn=pre if pin_cpu is not None else None)
    try:
        out, err = p.stdout.read(), p.stderr.read()
    finally:
        p.stdout.close(); p.stderr.close()
    _, status, ru = os.wait4(p.pid, 0)
    wall = _time.perf_counter() - t0
    p.returncode = os.waitstatus_to_exitcode(status)
    return {"wall": wall, "user": ru.ru_utime, "sys": ru.ru_stime, "vol": ru.ru_nvcsw, "invol": ru.ru_nivcsw,
            "out": out, "err": err, "rc": p.returncode}


REAL_WORKLOAD_HELP = {
    "mixed": "The demo program: T1 sleeps 3 s (waits, no CPU), T2 computes. Expect: wall ≈ 3 s, CPU share only a few %, "
             "a few voluntary switches (sleep, join).",
    "cpu": "Same program with sleep 0: only computing. Expect: wall ≈ user + sys, CPU share high, few voluntary switches.",
    "io": "Writes 32 MB to disk and waits for each write. Expect: low CPU share, mostly sys time, hundreds of voluntary switches.",
}
REAL_WORKLOADS = {
    "thread_demo: T1 sleeps 3 s, T2 computes": "mixed",
    "CPU-bound: thread_demo without the sleep": "cpu",
    "I/O-bound: dd writes 32 MB with oflag=sync": "io",
}


def render_real_measure(key):
    st.caption("Runs a real program on the Linux server behind this site and reads the kernel's own counters "
               "for that process (the same numbers `/usr/bin/time -v` prints). Numbers vary from run to run and machine to machine.")
    if _platform.system() != "Linux":
        st.info("Real measurement needs Linux; it works on the deployed site (Streamlit Cloud).")
        return
    c1, c2, c3 = st.columns([2, 1, 1])
    with c1:
        wl = st.radio("Program", list(REAL_WORKLOADS), key=f"{key}_wl")
        st.caption(REAL_WORKLOAD_HELP[REAL_WORKLOADS[wl]])
    kind = REAL_WORKLOADS[wl]
    with c2:
        iters = st.select_slider("T2 loop iterations", options=[10_000_000, 50_000_000, 100_000_000, 300_000_000],
                                 value=100_000_000, key=f"{key}_it", format_func=lambda v: f"{v // 1_000_000} M",
                                 disabled=kind == "io")
        st.caption("Not used by dd." if kind == "io" else
                   "How much work T2's loop does (argv[2]). Like *T2 — Calculation Workload* in the simulator, "
                   "but in real loop steps: more iterations → more user CPU time.")
    with c3:
        try:
            cpus = sorted(os.sched_getaffinity(0))
        except Exception:
            cpus = [0]
        pin = st.toggle(f"Pin to one CPU (like taskset -c {cpus[0]})", key=f"{key}_pin")
        st.caption(f"Restricts the program to one CPU, like *1 core* in the simulator: T1 and T2 must share it "
                   f"(concurrency without parallelism). Off = the OS may use any of the {len(cpus)} CPU(s) this server gives us.")
    if kind == "io":
        shown = "dd if=/dev/zero of=/tmp/osx_io.bin bs=1M count=32 oflag=sync"
        args = ("`if=/dev/zero` read zeros · `of=` the file to write · `bs=1M count=32` 32 blocks of 1 MB = 32 MB · "
                "`oflag=sync` wait until each block is really on the disk, so the process blocks on every write")
    else:
        shown = f"./thread_demo {3 if kind == 'mixed' else 0} {iters}"
        args = (f"argv[1] = **{3 if kind == 'mixed' else 0}**: T1's sleep in seconds (0 = no sleep) · "
                f"argv[2] = **{iters:,}**: T2's loop iterations")
    st.code(("taskset -c %d " % cpus[0] if pin else "") + "/usr/bin/time -v " + shown, language="bash")
    st.caption(("`taskset -c N` run on CPU N only · " if pin else "") +
               "`/usr/bin/time -v` run the program and print the kernel's counters for it · " + args)
    hist_key = f"{key}_history"
    if st.button("▶ Run and measure on the server", type="primary", key=f"{key}_run"):
        try:
            if kind == "io":
                target = Path(tempfile.gettempdir()) / f"osx_io_{os.getpid()}_{_time.time_ns()}.bin"
                cmd = ["dd", "if=/dev/zero", f"of={target}", "bs=1M", "count=32", "oflag=sync"]
            else:
                cmd = [_compile_thread_demo(), "3" if kind == "mixed" else "0", str(iters)]
            with st.spinner("Running..."):
                r = measure_child(cmd, cpus[0] if pin else None)
            if kind == "io":
                try:
                    target.unlink()
                except Exception:
                    pass
        except Exception as e:
            st.error(f"Could not run the measurement: {e}")
            return
        cpu = r["user"] + r["sys"]
        share = cpu / r["wall"] if r["wall"] > 0 else 0
        st.session_state.setdefault(hist_key, []).append({
            "Program": wl.split(":")[0], "Pinned": "yes" if pin else "no",
            "Wall clock (s)": round(r["wall"], 3), "User (s)": round(r["user"], 3), "Sys (s)": round(r["sys"], 3),
            "CPU share": f"{share * 100:.0f}%", "Voluntary cs": r["vol"], "Involuntary cs": r["invol"]})
        m = st.columns(6)
        m[0].metric("Wall clock", f"{r['wall']:.2f} s", help="real: elapsed time from start to finish, including all waiting.")
        m[1].metric("User CPU", f"{r['user']:.2f} s", help="CPU time spent executing the program's own code (summed over its threads).")
        m[2].metric("System CPU", f"{r['sys']:.2f} s", help="CPU time the kernel spent on the program's behalf: system calls, I/O handling, thread management.")
        m[3].metric("CPU share", f"{share * 100:.0f}%", help="(user + sys) / wall clock")
        m[4].metric("Voluntary cs", r["vol"], help="The process blocked and gave up the CPU (sleep, I/O, join).")
        m[5].metric("Involuntary cs", r["invol"], help="The scheduler preempted the process.")
        if share >= 0.8:
            st.success(f"real ≈ user + sys → CPU-bound: the program computed {share * 100:.0f}% of the time.")
        elif share <= 0.3:
            st.warning(f"real ≫ user + sys → the program mostly waited: the CPU was busy only {share * 100:.0f}% of the time. "
                       "Here we know why (sleep or synchronous disk writes); in general, investigate where it waits: I/O, a lock, sleep or the run queue.")
        else:
            st.info(f"A mix of computing and waiting: CPU busy {share * 100:.0f}% of the time.")
        if kind != "io":
            st.markdown("**Real program output, in order** — run it several times: is the order always the same?")
            st.code(r["out"].strip() or "(no output)", language="text")
        elif r["err"].strip():
            st.code(r["err"].strip().splitlines()[-1], language="text")
    with st.expander("How to read the results", expanded=False):
        st.markdown("""
| Counter | Meaning | Simulator equivalent |
| --- | --- | --- |
| Wall clock (real) | Elapsed time, including waiting | Total simulation (ticks) |
| User + Sys | CPU time actually used | RUNNING ticks |
| CPU share = (user + sys) / wall | How much of the time the program computed | — |
| Voluntary context switches | The process gave up the CPU itself: sleep, I/O, join | RUNNING → BLOCKED |
| Involuntary context switches | The scheduler took the CPU away | RUNNING → READY (time slice over) |

**Rule of thumb:** real ≈ user + sys → CPU-bound. real ≫ user + sys → the program waits; find out where (I/O, a lock, sleep or the run queue).
With several threads user + sys can be *larger* than real, because threads run on several CPUs at once.

Reference (this server, 18 Oct 2026): thread_demo 3.00 s wall, 0.13 s CPU, 4–5% · without sleep 0.15 s wall, 88% · dd 0.16 s wall, 27%, 327 voluntary.
""")
    if st.session_state.get(hist_key):
        st.markdown("**Your runs**")
        st.dataframe(pd.DataFrame(st.session_state[hist_key]), hide_index=True, width="stretch")
        if st.button("Clear runs", key=f"{key}_clear"):
            st.session_state[hist_key] = []
            st.rerun()


# ---------------------------------------------------------------------------
# Spinlock vs mutex: the same two threads, two ways of waiting for a lock
# ---------------------------------------------------------------------------
LOCK_COLORS = {"RUNNING": "#BBF7D0", "IN CS": "#4ADE80", "SPINNING": "#FCA5A5", "READY": "#FEF08A",
               "BLOCKED": "#BFDBFE", "DONE": "#F1F5F9", "—": "#FFFFFF"}


def lock_simulate(kind="mutex", cores=1, cs=4, slice_=4):
    """T1 and T2 each run 1 tick of normal work, lock, cs ticks in the critical section, unlock, 1 tick of normal work.
    kind 'spin': a waiting thread stays RUNNING and burns its ticks re-checking the lock.
    kind 'mutex': a waiting thread blocks and is woken (READY) when the lock is released."""
    progs = {n: [("cpu", 1), ("lock", 0), ("cs", cs), ("unlock", 0), ("cpu", 1)] for n in ("T1", "T2")}
    th = {n: {"pc": 0, "left": 1, "state": "READY"} for n in progs}
    queue, running, used = ["T1", "T2"], [None] * cores, [0] * cores
    owner, waiters = None, []
    lanes = {n: [] for n in progs}
    core_lanes = [[] for _ in range(cores)]
    events, t, sleeps = [], 0, 0

    def free(n):
        for c in range(cores):
            if running[c] == n:
                running[c] = None

    def advance(n):
        nonlocal owner
        s = th[n]
        s["pc"] += 1
        while s["pc"] < len(progs[n]) and progs[n][s["pc"]][0] == "unlock":
            owner = None
            events.append((t + 1, f"{n} unlocks"))
            if kind == "mutex" and waiters:
                w = waiters.pop(0)
                th[w]["state"] = "READY"; queue.append(w)
                events.append((t + 1, f"{w} woken up → READY"))
            s["pc"] += 1
        if s["pc"] >= len(progs[n]):
            s["state"] = "DONE"; free(n); events.append((t + 1, f"{n} finishes")); return
        s["left"] = progs[n][s["pc"]][1]

    while any(s["state"] != "DONE" for s in th.values()) and t < 100:
        for c in range(cores):
            r = running[c]
            if r is not None and used[c] >= slice_ and queue and all(running[x] is not None for x in range(cores)):
                th[r]["state"] = "READY"; queue.append(r); running[c] = None
                events.append((t, f"{r}'s time slice ends → READY" + (" (still holds the lock)" if owner == r else "")))
        for c in range(cores):
            if running[c] is None and queue:
                r = queue.pop(0); running[c] = r; used[c] = 0; th[r]["state"] = "RUNNING"
        label = {n: th[n]["state"] for n in th}
        for c in range(cores):
            r = running[c]
            if r is None:
                continue
            s = th[r]
            op = progs[r][s["pc"]][0]
            used[c] += 1
            if op == "lock":
                if owner is None:
                    owner = r; events.append((t, f"{r} gets the lock"))
                    s["pc"] += 1; s["left"] = progs[r][s["pc"]][1]; op = "cs"
                elif kind == "spin":
                    label[r] = "SPINNING"
                    if not events or events[-1][1] != f"{r} spins (lock held by {owner})":
                        events.append((t, f"{r} spins (lock held by {owner})"))
                    continue
                else:
                    label[r] = "RUNNING"; sleeps += 1
                    s["state"] = "BLOCKED"; waiters.append(r); running[c] = None
                    events.append((t, f"{r} finds the lock taken → BLOCKED (sleeps)"))
                    continue
            label[r] = "IN CS" if op == "cs" else "RUNNING"
            s["left"] -= 1
            if s["left"] == 0:
                advance(r)
        for n in th:
            lanes[n].append(label[n])
        for c in range(cores):
            core_lanes[c].append(running[c] or "idle")
        t += 1
    # the core lane shows who used the core during the tick (a thread that blocked this tick still used it)
    for c in range(cores):
        for i in range(t):
            for n in th:
                if lanes[n][i] in ("RUNNING", "IN CS", "SPINNING") and core_lanes[c][i] == "idle" and \
                        all(core_lanes[o][i] != n for o in range(cores)):
                    core_lanes[c][i] = n
    spin = sum(1 for n in lanes for x in lanes[n] if x == "SPINNING")
    busy = sum(1 for cl in core_lanes for x in cl if x != "idle")
    return {"lanes": lanes, "core_lanes": core_lanes, "events": events, "total": t, "spin": spin,
            "sleeps": sleeps, "busy": busy, "useful": busy - spin - sleeps}


def render_spin_vs_mutex_demo(key, cores=1, cs=4):
    c1, c2 = st.columns(2)
    with c1:
        nc = st.radio("Number of CPU Cores", [1, 2], index=[1, 2].index(cores), horizontal=True, key=f"{key}_cores")
        st.caption("1 = the two threads take turns · 2 = they can run at the same time")
    with c2:
        k = st.slider("T1 — Critical Section Length", 1, 8, cs, key=f"{key}_cs",
                      help="How many ticks T1 works while holding the lock.")
        st.caption("Ticks T1 spends inside lock() … unlock(). T2 then needs the same lock.")
    st.caption("Both threads: 1 tick of normal work → lock() → critical section → unlock() → 1 tick of normal work. "
               "T2's critical section is just as long. Each thread may run for at most 4 ticks before the OS can switch "
               "(time slice). A tick is an abstract unit of time.")
    res = {kind: lock_simulate(kind, nc, k) for kind in ("spin", "mutex")}
    for kind, title in (("spin", "Spinlock — the waiting thread keeps the CPU and re-checks the lock"),
                        ("mutex", "Mutex — the waiting thread sleeps (BLOCKED) until unlock wakes it")):
        r = res[kind]
        st.markdown(f"**{title}**")
        render_lanes([(n, l) for n, l in r["lanes"].items()], LOCK_COLORS)
        render_lanes([(f"Core {c}", l) for c, l in enumerate(r["core_lanes"])], {"T1": "#E5E7EB", "T2": "#FDE68A"})
        ab = {"RUNNING": "RUN", "IN CS": "CS", "SPINNING": "SPIN", "READY": "READY", "BLOCKED": "BLOCKED"}
        grid = {n: [ab.get(x, "") for x in l] for n, l in r["lanes"].items()}
        for c, l in enumerate(r["core_lanes"]):
            grid[f"Core {c}"] = ["—" if x == "idle" else x for x in l]
        st.dataframe(pd.DataFrame(grid, index=[str(t) for t in range(r["total"])]).T.style.map(
            lambda v: f"background-color: {TICK_COLORS[v]}" if v in TICK_COLORS else ""), width="stretch")
        st.dataframe(pd.DataFrame([{"Thread": n, "CPU (RUN + CS)": g.count("RUN") + g.count("CS"), "Spinning (wasted CPU)": g.count("SPIN"),
                                    "Waiting in READY": g.count("READY"), "BLOCKED on the lock": g.count("BLOCKED")}
                                   for n, g in grid.items() if n in r["lanes"]]), hide_index=True, width="stretch")
        with st.expander("Events, tick by tick", expanded=False):
            st.dataframe(pd.DataFrame([{"t": tk, "Event": e} for tk, e in r["events"]]), hide_index=True, width="stretch")
    st.caption("Useful share = useful work ticks ÷ available core-ticks (cores × total time). "
               "The mutex's sleep tick stands for the cost of blocking and waking up (system call + context switches).")
    st.caption("IN CS = running inside the critical section (holds the lock) · SPINNING = running, but only re-checking the lock "
               "(wasted CPU) · BLOCKED = sleeping until the lock is released (WAITING on the earlier slides), uses no CPU.")
    s, m = res["spin"], res["mutex"]
    cap = nc * s["total"], nc * m["total"]
    st.dataframe(pd.DataFrame([
        {"": "Total time", "Spinlock": f"{s['total']} ticks", "Mutex": f"{m['total']} ticks"},
        {"": "CPU ticks wasted spinning", "Spinlock": str(s["spin"]), "Mutex": "0"},
        {"": "CPU ticks to try the lock and go to sleep", "Spinlock": "0", "Mutex": str(m["sleeps"])},
        {"": "Useful work ticks", "Spinlock": str(s["useful"]), "Mutex": str(m["useful"])},
        {"": "Useful share of the CPU", "Spinlock": f"{s['useful'] / cap[0] * 100:.0f}%", "Mutex": f"{m['useful'] / cap[1] * 100:.0f}%"},
    ]), hide_index=True, width="stretch")
    if nc == 1 and s["spin"]:
        st.error(f"On 1 core the spinning thread burns {s['spin']} tick(s) of CPU while the lock holder cannot run: "
                 "the lock can only be released when the spinner loses the CPU.")
    elif nc == 2 and s["spin"]:
        st.info(f"On 2 cores the lock holder keeps running on the other core, so the spinner waits only {s['spin']} tick(s) "
                "and needs no sleep / wake-up. With a short critical section spinning can be cheaper than blocking.")
    else:
        st.success("No thread had to wait for the lock in this run.")
    st.markdown("""
<div style='border-left:4px solid #0D9488;background:#F0FDFA;padding:10px 14px;border-radius:6px'>
<b>What does this show?</b><ul style='margin:6px 0 0 0'>
<li>Both locks protect the data equally well; they differ in <b>how a thread waits</b>.</li>
<li>A spinning thread is <b>RUNNING</b> for the scheduler: it uses CPU time but does no useful work.</li>
<li>A blocked thread uses <b>no CPU</b>; the price is a sleep and a wake-up (two context switches).</li>
<li>Spinlocks suit <b>short</b> critical sections on <b>multicore</b> machines (e.g. inside the kernel); a blocking mutex suits long or unknown waits.</li>
<li>Real mutexes often spin briefly first, then block (Week 5).</li></ul></div>
""", unsafe_allow_html=True)


LECTURE_DEMOS = {
    "process": lambda key, **kw: render_process_demo(key, **kw),
    "thread": lambda key, **kw: render_thread_demo(key, backend_open=True),
    "schedule": lambda key, **kw: render_scheduling_demo(key, **kw),
    "thread_sched": lambda key, **kw: render_thread_sched_demo(key, **kw),
    "real_measure": lambda key, **kw: render_real_measure(key),
    "spin_vs_mutex": lambda key, **kw: render_spin_vs_mutex_demo(key, **kw),
}


# ---------------------------------------------------------------------------
# Real-World Systems: four sector examples, each with two dimensions
#   Section 2 · Synchronization (safety)  and  Section 3 · CPU Scheduling (execution)
# ---------------------------------------------------------------------------
def _steps_table(rows, cols):
    st.table(pd.DataFrame(rows, columns=cols).set_index(cols[0]))


def render_lanes(lanes, colors, total=None, tips=None, highlight=None):
    """lanes: list of (label, timeline list of names per ms). Draws one row per lane.
    tips: {(label, start): hover text}; highlight: {(label, start)} drawn with an orange outline."""
    tips, highlight = tips or {}, highlight or set()
    total = total or max(len(tl) for _, tl in lanes)
    html = ""
    for label, tl in lanes:
        segs, start = [], 0
        for i in range(1, len(tl) + 1):
            if i == len(tl) or tl[i] != tl[start]:
                segs.append((tl[start], start, i)); start = i
        html += (f"<div style='display:flex;align-items:center;gap:6px;margin:4px 0'>"
                 f"<div style='width:90px;font-weight:700;font-size:.85rem;color:#334155'>{label}</div>"
                 f"<div style='display:flex;gap:2px;flex:1'>")
        for name, a, b in segs:
            bg = colors.get(name, "#E5E7EB") if name != "idle" else "#FFFFFF"
            shown = {"RUNNING": "RUN", "BLOCKED": "BLK", "BLOCKED (join)": "JOIN", "SPINNING": "SPIN", "IN CS": "CS"}.get(name, name) if (b - a) / total < 0.1 else name
            tip = html_mod.escape(tips.get((label, a), ""), quote=True)
            border = "3px solid #EA580C" if (label, a) in highlight else "1px solid #CBD5E1"
            html += (f"<div title='{tip}' style='width:{(b-a)/total*100}%;background:{bg};border:{border};border-radius:8px;"
                     f"padding:6px 2px;text-align:center;font-weight:700;font-size:.8rem'>{'' if name == 'idle' else shown}"
                     f"<br><span class='small'>{a}-{b}</span></div>")
        html += "</div></div>"
    st.markdown(html, unsafe_allow_html=True)


def periodic_simulate(tasks, policy, horizon, quantum=2):
    """tasks: (name, period or None, cpu ms, priority). One core, 1 ms ticks.
    policy 'priority' = fixed priority, preemptive; 'rr' = Round Robin."""
    jobs, timeline, queue = [], [], []
    current, used = None, 0
    for t in range(horizon):
        for name, period, cpu, prio in tasks:
            if (period and t % period == 0) or (period is None and t == 0):
                job = {"task": name, "release": t, "deadline": (t + period) if period else None,
                       "left": cpu, "prio": prio, "finish": None}
                jobs.append(job); queue.append(job)
        ready = [j for j in queue if j["left"] > 0]
        if policy == "priority":
            current = max(ready, key=lambda j: (j["prio"], -j["release"])) if ready else None
        else:
            if current is not None and (current["left"] == 0 or used >= quantum):
                if current["left"] > 0:
                    queue.remove(current); queue.append(current)
                current, used = None, 0
            if current is None:
                ready = [j for j in queue if j["left"] > 0]
                current, used = (ready[0], 0) if ready else (None, 0)
        if current is None:
            timeline.append("idle"); continue
        timeline.append(current["task"])
        current["left"] -= 1; used += 1
        if current["left"] == 0:
            current["finish"] = t + 1
    return timeline, jobs


def multicore_simulate(jobs, cores, policy="FCFS", quantum=1):
    """jobs: (name, arrival, burst). Global ready queue shared by `cores` cores, 1 ms ticks."""
    state = {n: {"arrival": a, "burst": b, "left": b, "first": None, "finish": None} for n, a, b in jobs}
    queue, running, used, t, seen = [], [None] * cores, [0] * cores, 0, set()
    timeline = [[] for _ in range(cores)]
    while any(s["left"] > 0 for s in state.values()):
        for n, a, b in sorted(jobs, key=lambda j: (j[1], j[0])):
            if a <= t and n not in seen:
                queue.append(n); seen.add(n)
        for c in range(cores):
            r = running[c]
            if r is not None and (state[r]["left"] == 0 or (policy == "RR" and used[c] >= quantum and queue)):
                if state[r]["left"] > 0:
                    queue.append(r)
                running[c] = None
            if running[c] is None and queue:
                running[c] = queue.pop(0); used[c] = 0
        for c in range(cores):
            r = running[c]
            timeline[c].append(r or "idle")
            if r is not None:
                s = state[r]
                if s["first"] is None: s["first"] = t
                s["left"] -= 1; used[c] += 1
                if s["left"] == 0: s["finish"] = t + 1
        t += 1
    return state, timeline


TICK_COLORS = {"RUN": "#BBF7D0", "READY": "#FEF08A", "BLOCKED": "#BFDBFE", "CS": "#4ADE80", "SPIN": "#FCA5A5"}


def render_task_ticks(names, cpu_lanes, pending, blocked=None, unit="ms", title="Tick by tick"):
    """One column per tick: RUN on a core, BLOCKED (waiting for a lock), READY (has work, waits for a CPU), empty otherwise.
    pending(name, t) -> the task has unfinished work at tick t; blocked(name, t) -> it waits for a lock, not for a CPU."""
    total = len(cpu_lanes[0])
    grid, summary = {}, []
    for n in names:
        row = []
        for t in range(total):
            if any(cl[t] == n for cl in cpu_lanes):
                row.append("RUN")
            elif blocked and blocked(n, t):
                row.append("BLOCKED")
            elif pending(n, t):
                row.append("READY")
            else:
                row.append("")
        grid[n] = row
        summary.append({"Task": n, f"CPU ({unit})": row.count("RUN"), f"Waiting in READY ({unit})": row.count("READY")}
                       | ({f"BLOCKED on a lock ({unit})": row.count("BLOCKED")} if blocked else {}))
    for c, cl in enumerate(cpu_lanes):
        grid["CPU" if len(cpu_lanes) == 1 else f"Core {c + 1}"] = ["—" if x == "idle" else x for x in cl]
    st.markdown(f"**{title}** — one column per {unit}")
    df = pd.DataFrame(grid, index=[str(t) for t in range(total)]).T
    st.dataframe(df.style.map(lambda v: f"background-color: {TICK_COLORS[v]}" if v in TICK_COLORS else ""), width="stretch")
    st.dataframe(pd.DataFrame(summary), hide_index=True, width="stretch")
    st.caption("RUN = executing on a core · READY = has work but waits for a CPU (this is the waiting time) · "
               + ("BLOCKED = waits for a lock, not for a CPU · " if blocked else "")
               + "empty = not arrived yet, finished, or waiting for its next period.")


def _deadline_table(jobs, task_names):
    rows = []
    for j in jobs:
        if j["deadline"] is None or j["task"] not in task_names:
            continue
        met = j["finish"] is not None and j["finish"] <= j["deadline"]
        rows.append({"Task": j["task"], "Released (ms)": j["release"], "Deadline (ms)": j["deadline"],
                     "Finished (ms)": str(j["finish"]) if j["finish"] is not None else "not yet",
                     "Deadline met?": "yes" if met else "MISSED"})
    return rows


# --- Banking -------------------------------------------------------------------
def bank_trace(cores, lock, interleaved, last_writer):
    """Return (rows, cols, final) for T1 +10 and T2 −20 on balance 100."""
    if cores == 1:
        cols = ["Time", "CPU (one core)", "balance"]
        if lock:
            rows = [[1, "T1: lock ✓", 100], [2, "T1: READ 100", 100], [3, "— timer → T2: lock → WAITING (T1 holds it)", 100],
                    [4, "T1: ADD → 110", 100], [5, "T1: WRITE 110, unlock → T2 READY", 110],
                    [6, "T2: READ 110", 110], [7, "T2: SUB → 90", 110], [8, "T2: WRITE 90, unlock", 90]]
        elif not interleaved:
            rows = [[1, "T1: READ 100", 100], [2, "T1: ADD → 110", 100], [3, "T1: WRITE 110", 110],
                    [4, "T2: READ 110", 110], [5, "T2: SUB → 90", 110], [6, "T2: WRITE 90", 90]]
        elif last_writer == "T1":
            rows = [[1, "T1: READ 100", 100], [2, "— timer → T2: READ 100", 100], [3, "T2: SUB → 80", 100],
                    [4, "T2: WRITE 80", 80], [5, "— switch → T1: ADD → 110", 80], [6, "T1: WRITE 110", 110]]
        else:
            rows = [[1, "T1: READ 100", 100], [2, "T1: ADD → 110", 100], [3, "— timer → T2: READ 100", 100],
                    [4, "— switch → T1: WRITE 110", 110], [5, "T2: SUB → 80", 110], [6, "T2: WRITE 80", 80]]
    else:
        cols = ["Time", "Core 1", "Core 2", "balance"]
        if lock:
            rows = [[1, "T1: lock ✓", "T2: lock → WAITING", 100], [2, "T1: READ 100", "(waiting)", 100],
                    [3, "T1: ADD → 110", "(waiting)", 100], [4, "T1: WRITE 110, unlock", "T2 wakes up", 110],
                    [5, "", "T2: READ 110", 110], [6, "", "T2: SUB → 90", 110], [7, "", "T2: WRITE 90, unlock", 90]]
        elif not interleaved:
            rows = [[1, "T1: READ 100", "", 100], [2, "T1: ADD → 110", "", 100], [3, "T1: WRITE 110", "", 110],
                    [4, "", "T2: READ 110", 110], [5, "", "T2: SUB → 90", 110], [6, "", "T2: WRITE 90", 90]]
        elif last_writer == "T1":
            rows = [[1, "T1: READ 100", "T2: READ 100", 100], [2, "T1: ADD → 110", "T2: SUB → 80", 100],
                    [3, "", "T2: WRITE 80", 80], [4, "T1: WRITE 110", "", 110]]
        else:
            rows = [[1, "T1: READ 100", "T2: READ 100", 100], [2, "T1: ADD → 110", "T2: SUB → 80", 100],
                    [3, "T1: WRITE 110", "", 110], [4, "", "T2: WRITE 80", 80]]
    return rows, cols, rows[-1][-1]


def render_bank_demo(key):
    c1, c2, c3 = st.columns(3)
    with c1:
        cores = st.radio("CPU cores", [1, 2], horizontal=True, key=f"{key}_cores")
    with c2:
        timing = st.radio("Timing", ["One after the other", "Overlapping"], index=1, key=f"{key}_timing")
    with c3:
        last = st.radio("Who writes last?", ["T2", "T1"], horizontal=True, key=f"{key}_last")
    lock = st.toggle("Protect the balance with a mutex (or a DB transaction)", key=f"{key}_lock")
    rows, cols, final = bank_trace(cores, lock, timing == "Overlapping", last)
    _steps_table(rows, cols)
    m1, m2 = st.columns(2)
    m1.metric("Expected balance", 90)
    m2.metric("Actual balance", final)
    if final == 90:
        st.success("Correct: both updates are kept." + (" The lock made T2 wait (WAITING) instead of reading the old value." if lock else " Here only because the timing was lucky."))
    else:
        st.error(f"Lost update: the {'deposit' if final == 80 else 'withdrawal'} was overwritten. Both threads read 100.")


BANK_COLORS = {"Report": "#E5E7EB", "ATM-A": "#DBEAFE", "Mobile-B": "#DCFCE7", "ATM-C": "#FEF3C7"}


def render_bank_sched_demo(key):
    c1, c2 = st.columns([2, 1])
    with c1:
        pol = st.radio("Scheduling policy", ["FCFS", "SJF", "Round Robin (quantum 2 ms)"], horizontal=True, key=f"{key}_pol")
    with c2:
        rep = st.slider("End-of-day report (ms)", 4, 14, 10, key=f"{key}_rep")
    jobs = [("Report", 0, rep), ("ATM-A", 1, 1), ("Mobile-B", 2, 2), ("ATM-C", 3, 1)]
    if pol == "FCFS": rows, m = gantt_fcfs(jobs)
    elif pol == "SJF": rows, m = gantt_sjf(jobs)
    else: rows, m = gantt_rr(jobs, 2)
    tl = []
    for name, a, b in rows:
        tl += [name] * (b - a)
    render_lanes([("CPU", tl)], BANK_COLORS)
    arr = {n: a for n, a, b in jobs}
    fin = dict(zip(m["Process"], m["Finish"]))
    render_task_ticks([n for n, a, b in jobs], [tl], lambda n, t: arr[n] <= t < fin[n])
    st.dataframe(m, hide_index=True, width="stretch")
    short = m[m["Process"] != "Report"]
    c1, c2 = st.columns(2)
    c1.metric("Avg response of the 3 short requests", f"{short['Response'].mean():.2f} ms")
    c2.metric("Report finishes at", f"{int(m[m['Process'] == 'Report']['Finish'].iloc[0])} ms")
    if short["Response"].mean() > 3:
        st.error("Convoy effect: customers at the ATM wait behind the batch report.")
    else:
        st.success("Short requests get the CPU within a few ms; the report finishes a bit later. That is the trade-off.")


# --- Robotic surgery ------------------------------------------------------------
ROBOT_TASKS = [("Motor", 4, 1, 3), ("Camera", 8, 4, 2), ("Logging", None, 8, 1)]
ROBOT_COLORS = {"Motor": "#FECACA", "Camera": "#DBEAFE", "Logging": "#E5E7EB"}


def render_robot_sched_demo(key):
    c1, c2 = st.columns([2, 1])
    with c1:
        pol = st.radio("Scheduling policy", ["Round Robin (quantum 3 ms)", "Fixed priority, preemptive (SCHED_FIFO-like)"], key=f"{key}_pol")
    with c2:
        log_ms = st.slider("Logging work (ms)", 2, 12, 8, key=f"{key}_log")
    tasks = [(n, p, (log_ms if n == "Logging" else c), pr) for n, p, c, pr in ROBOT_TASKS]
    timeline, jobs = periodic_simulate(tasks, "priority" if pol.startswith("Fixed") else "rr", 16, quantum=3)
    render_lanes([("CPU", timeline)], ROBOT_COLORS)
    render_task_ticks(["Motor", "Camera", "Logging"], [timeline], lambda n, t: any(j["task"] == n and j["release"] <= t and (j["finish"] is None or t < j["finish"]) for j in jobs))
    table = _deadline_table(jobs, {"Motor", "Camera"})
    st.dataframe(pd.DataFrame(table), hide_index=True, width="stretch")
    misses = sum(1 for r in table if r["Task"] == "Motor" and r["Deadline met?"] == "MISSED")
    st.metric("Motor-control deadline misses (0–16 ms)", misses)
    if misses:
        st.error("The motor-control loop missed a deadline: it waited in the Round Robin queue behind camera and logging work.")
    else:
        st.success("Motor control met every deadline: as soon as it is released it preempts lower-priority work.")


def robot_inversion_trace(inherit):
    """Logging (low) holds the state lock; Motor (high) needs it; Camera (medium) does not."""
    if not inherit:
        tl = ["Logging", "Logging*", "Logging*", "Camera", "Camera", "Camera", "Camera", "Camera", "Logging*", "Motor", "Motor"]
        events = [[0, "Logging runs (priority 1)", ""], [1, "Logging locks the shared state", "lock: Logging"],
                  [2, "Motor arrives (priority 3), needs the lock → WAITING", "lock: Logging"],
                  [3, "Camera arrives (priority 2) and preempts Logging", "lock: Logging"],
                  [8, "Camera done; Logging finally continues", "lock: Logging"],
                  [9, "Logging unlocks → Motor runs", "lock: Motor"], [11, "Motor finishes (deadline was 6)", "free"]]
        finish = 11
    else:
        tl = ["Logging", "Logging*", "Logging*", "Logging*", "Motor", "Motor", "Camera", "Camera", "Camera", "Camera", "Camera"]
        events = [[0, "Logging runs (priority 1)", ""], [1, "Logging locks the shared state", "lock: Logging"],
                  [2, "Motor arrives, needs the lock → WAITING; Logging inherits priority 3", "lock: Logging"],
                  [3, "Camera arrives (priority 2) but cannot preempt Logging (now 3)", "lock: Logging"],
                  [4, "Logging unlocks, drops back to priority 1 → Motor runs", "lock: Motor"],
                  [6, "Motor finishes on time → Camera runs", "free"], [11, "Camera finishes", "free"]]
        finish = 6
    return tl, events, finish


def render_robot_inversion_demo(key):
    inherit = st.toggle("Use a priority-inheritance mutex (PTHREAD_PRIO_INHERIT)", key=f"{key}_inherit")
    tl, events, finish = robot_inversion_trace(inherit)
    colors = {"Motor": "#FECACA", "Camera": "#DBEAFE", "Logging": "#E5E7EB", "Logging*": "#FDE68A"}
    render_lanes([("CPU", tl)], colors)
    st.caption("Logging* = Logging inside the critical section (holding the lock).")
    lane = [x.rstrip("*") for x in tl]
    arrive = {"Logging": 0, "Motor": 2, "Camera": 3}
    done = {n: max(i for i, x in enumerate(lane) if x == n) + 1 for n in arrive}
    motor_start = lane.index("Motor")
    render_task_ticks(["Motor", "Camera", "Logging"], [lane], lambda n, t: arrive[n] <= t < done[n],
                      blocked=lambda n, t: n == "Motor" and arrive[n] <= t < motor_start)
    _steps_table(events, ["Time (ms)", "Event", "Lock"])
    c1, c2 = st.columns(2)
    c1.metric("Motor finishes at", f"{finish} ms")
    c2.metric("Motor deadline", "6 ms")
    if finish > 6:
        st.error("Priority inversion: the medium-priority camera delayed the high-priority motor task by keeping the lock holder off the CPU.")
    else:
        st.success("Priority inheritance let Logging finish its critical section quickly; Motor met its deadline.")


# --- Online ticket reservation ------------------------------------------------
def render_ticket_demo(key):
    c1, c2 = st.columns(2)
    with c1:
        mode = st.radio("Booking code", ["Check, then book (SELECT, then UPDATE)", "One atomic conditional UPDATE"], key=f"{key}_mode")
    with c2:
        timing = st.radio("Two users click 'Buy' for the last seat", ["5 ms apart", "At the same moment (2 cores)"], index=1, key=f"{key}_timing")
    safe = mode.startswith("One atomic")
    together = timing.startswith("At the same")
    cols = ["Time", "Worker 1 · User A", "Worker 2 · User B", "Seat A12 owner"]
    if not together:
        rows = [[1, "check: seat free" if not safe else "UPDATE … WHERE owner IS NULL → 1 row", "", "—" if not safe else "A"],
                [2, "book: owner = A" if not safe else "COMMIT", "", "A"],
                [3, "confirm ✓", "", "A"],
                [4, "", "check: seat taken → sold out" if not safe else "UPDATE … → 0 rows → sold out", "A"]]
        confirmed, owner = 1, "A"
    elif not safe:
        rows = [[1, "check: seat free", "check: seat free", "—"],
                [2, "book: owner = A", "book: owner = B", "B (overwrote A)"],
                [3, "confirm ✓", "confirm ✓", "B"]]
        confirmed, owner = 2, "B"
    else:
        rows = [[1, "UPDATE … WHERE owner IS NULL → 1 row", "UPDATE … (waits for the row lock)", "A"],
                [2, "COMMIT", "→ 0 rows changed", "A"],
                [3, "confirm ✓", "sold out", "A"]]
        confirmed, owner = 1, "A"
    _steps_table(rows, cols)
    m1, m2, m3 = st.columns(3)
    m1.metric("Seats available", 1)
    m2.metric("Tickets confirmed", confirmed)
    m3.metric("Seat owner in DB", owner)
    if confirmed > 1:
        st.error("Double booking: both workers checked before either booked. User A holds a confirmation for a seat that belongs to B.")
    else:
        st.success("Exactly one ticket was sold." + (" The database made check-and-book one atomic step." if safe else " Here only because the requests did not overlap."))


def render_ticket_sched_demo(key):
    c1, c2 = st.columns(2)
    with c1:
        cores = st.radio("CPU cores (one worker per core)", [1, 2, 4], horizontal=True, key=f"{key}_cores")
    with c2:
        pol = st.radio("Scheduling policy", ["FCFS", "Round Robin (quantum 1 ms)"], horizontal=True, key=f"{key}_pol")
    reqs = [(f"R{i}", 0, 2) for i in range(1, 9)]
    state, timeline = multicore_simulate(reqs, cores, "RR" if pol.startswith("Round") else "FCFS", 1)
    palette = ["#DBEAFE", "#DCFCE7", "#FEF3C7", "#FCE7F3", "#EDE9FE", "#E0F2FE", "#FFE4E6", "#ECFCCB"]
    colors = {f"R{i}": palette[i - 1] for i in range(1, 9)}
    render_lanes([(f"Core {c+1}", tl) for c, tl in enumerate(timeline)], colors)
    render_task_ticks(list(state), timeline, lambda n, t: state[n]["arrival"] <= t < state[n]["finish"])
    resp = [s["first"] - s["arrival"] for s in state.values()]
    fin = [s["finish"] for s in state.values()]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Avg response", f"{sum(resp)/len(resp):.2f} ms")
    c2.metric("Avg completion", f"{sum(fin)/len(fin):.2f} ms")
    c3.metric("Last request done", f"{max(fin)} ms")
    c4.metric("Requests running at the same instant", cores)
    st.info("More cores finish the burst sooner, but they also let more workers check the same seat at the same instant: "
            "the double-booking race from the previous slide becomes more likely, not less.")


# --- Video streaming --------------------------------------------------------------
def stream_simulate(capacity=4, prebuffer=2, rate=2, slow_rate=0, slow_len=6, slow_start=5, horizon=20):
    level, started, rows, stalls = 0, False, [], 0
    for t in range(horizon):
        r = slow_rate if slow_start <= t < slow_start + slow_len else rate
        add = min(r, capacity - level)
        net_state = "WAITING (buffer full)" if add < r else ("RUNNING (download)" if r else "WAITING (network I/O)")
        level += add
        if not started and level >= prebuffer:
            started = True
        if not started:
            dec = "WAITING (prebuffering)"
        elif level > 0:
            level -= 1; dec = "RUNNING (decode + render)"
        else:
            dec = "WAITING (buffer empty → STALL)"; stalls += 1
        rows.append({"t": t, "Chunks arriving": r, "Buffer level": level, "Network thread": net_state, "Decoder thread": dec})
    return rows, stalls


def render_stream_demo(key):
    c1, c2, c3 = st.columns(3)
    with c1:
        cap = st.slider("Buffer capacity (chunks)", 2, 10, 4, key=f"{key}_cap")
    with c2:
        slow = st.slider("Congestion length (ticks, from t = 5)", 0, 10, 6, key=f"{key}_slow")
    with c3:
        rate = st.slider("Normal network speed (chunks/tick)", 1, 3, 2, key=f"{key}_rate")
    rows, stalls = stream_simulate(capacity=cap, rate=rate, slow_len=slow)
    df = pd.DataFrame(rows)
    st.line_chart(df.set_index("t")[["Buffer level"]], height=180)
    st.dataframe(df, hide_index=True, width="stretch", height=260)
    m1, m2 = st.columns(2)
    m1.metric("Playback stalls (ticks)", stalls)
    m2.metric("Decoder consumes", "1 chunk / tick")
    if stalls:
        st.error("Buffer underrun: the decoder found the buffer empty and slept on the condition variable. The viewer sees a stall.")
    else:
        st.success("No stall: the buffer absorbed the congestion. While the network thread waited for I/O, the decoder kept running.")


def render_stream_sched_demo(key):
    c1, c2 = st.columns([2, 1])
    with c1:
        pol = st.radio("Scheduling policy", ["Fair Round Robin (quantum 2 ms)", "Decoder has higher priority"], key=f"{key}_pol")
    with c2:
        upd = st.slider("Background update work (ms)", 6, 30, 20, key=f"{key}_upd")
    tasks = [("Decoder", 5, 3, 2), ("Update", None, upd, 1)]
    timeline, jobs = periodic_simulate(tasks, "priority" if pol.startswith("Decoder") else "rr", 30, quantum=2)
    render_lanes([("CPU", timeline)], {"Decoder": "#DCFCE7", "Update": "#E5E7EB"})
    render_task_ticks(["Decoder", "Update"], [timeline], lambda n, t: any(j["task"] == n and j["release"] <= t and (j["finish"] is None or t < j["finish"]) for j in jobs))
    table = _deadline_table(jobs, {"Decoder"})
    for r in table:
        r["Frame"] = r.pop("Task")
    st.dataframe(pd.DataFrame(table), hide_index=True, width="stretch")
    dropped = sum(1 for r in table if r["Deadline met?"] == "MISSED")
    st.metric("Dropped frames (0–30 ms, one frame every 5 ms)", dropped)
    if dropped:
        st.error("Frames were late: fair sharing gave the background update the CPU while a frame was due.")
    else:
        st.success("Every frame was ready on time; the update simply used the CPU between frames.")


# --- Video rendering (batch) --------------------------------------------------------
FRAME_SETS = {"Uneven frames (a few heavy ones)": [8, 1, 1, 1, 6, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
              "Equal frames": [2] * 16}


def frame_split_simulate(costs, workers=4, dynamic=True):
    """Each worker has its own core. Static: worker w renders a fixed block of frames.
    Dynamic: a free worker takes the next frame from a shared queue."""
    lanes = [[] for _ in range(workers)]
    if not dynamic:
        block = len(costs) // workers
        for w in range(workers):
            for f in range(w * block, (w + 1) * block):
                lanes[w] += [f"F{f + 1}"] * costs[f]
    else:
        free_at, nxt = [0] * workers, 0
        while nxt < len(costs):
            w = min(range(workers), key=lambda k: (free_at[k], k))
            lanes[w] += ["idle"] * (free_at[w] - len(lanes[w])) + [f"F{nxt + 1}"] * costs[nxt]
            free_at[w] += costs[nxt]
            nxt += 1
    total = max(len(l) for l in lanes)
    for l in lanes:
        l += ["idle"] * (total - len(l))
    return lanes, total


def render_frame_split_demo(key):
    c1, c2 = st.columns(2)
    with c1:
        pattern = st.radio("Frames to render (16)", list(FRAME_SETS), key=f"{key}_pat")
        st.caption("Rendering cost of each frame in ms; real frames differ in cost.")
    with c2:
        mode = st.radio("How workers get frames", ["Static split (fixed block of 4 frames each)", "Shared work queue (take the next frame)"],
                        index=0, key=f"{key}_mode")
        st.caption("4 workers, one per core. The shared queue needs synchronization: an atomic counter or a mutex around pop().")
    costs = FRAME_SETS[pattern]
    lanes, total = frame_split_simulate(costs, 4, mode.startswith("Shared"))
    palette = ["#DBEAFE", "#DCFCE7", "#FEF3C7", "#FCE7F3", "#EDE9FE", "#E0F2FE", "#FFE4E6", "#ECFCCB"]
    colors = {f"F{i + 1}": palette[i % len(palette)] for i in range(len(costs))}
    render_lanes([(f"Core {w + 1} · W{w + 1}", l) for w, l in enumerate(lanes)], colors)
    grid = {f"Core {w + 1}": ["—" if x == "idle" else x for x in l] for w, l in enumerate(lanes)}
    st.markdown("**Tick by tick** — one column per ms (— = core idle, nothing left for this worker)")
    st.dataframe(pd.DataFrame(grid, index=[str(t) for t in range(total)]).T, width="stretch")
    work = sum(costs)
    idle = 4 * total - work
    st.dataframe(pd.DataFrame([{"Worker": f"W{w + 1}", "Busy (ms)": sum(1 for x in l if x != "idle"),
                                "Idle (ms)": sum(1 for x in l if x == "idle")} for w, l in enumerate(lanes)]),
                 hide_index=True, width="stretch")
    m1, m2, m3 = st.columns(3)
    m1.metric("All frames done at", f"{total} ms")
    m2.metric("Idle core time", f"{idle} ms")
    m3.metric("Core utilization", f"{work / (4 * total) * 100:.0f}%")
    if idle > 4:
        st.error("Load imbalance: some workers got the heavy frames, the others finished early and their cores sat idle.")
    else:
        st.success("The work is balanced: no core waits long for the slowest worker.")
    st.caption("Shared work queue = the idea behind work stealing and thread pools. Without synchronization two workers could take "
               "the same frame or skip one: the lost-update race from Section 2.")


def worker_count_simulate(workers, cores=4, frames=16, cost=3, quantum=2, switch_cost=1):
    """Workers pull frames (cost ticks each) from a shared queue and are scheduled Round Robin on `cores` cores.
    Switching a core to a different worker costs `switch_cost` ticks (context switch + cold cache)."""
    queue = list(range(workers))
    running, used, prev, switching = [None] * cores, [0] * cores, [None] * cores, [0] * cores
    left = {w: 0 for w in range(workers)}
    remaining, done, t, switches = frames, set(), 0, 0
    lanes = [[] for _ in range(cores)]
    while (remaining > 0 or any(left[w] > 0 for w in left)) and t < 400:
        for c in range(cores):
            r = running[c]
            if r is not None and switching[c] == 0 and used[c] >= quantum and queue:
                queue.append(r); prev[c] = r; running[c] = None
        for c in range(cores):
            while running[c] is None and queue:
                w = queue.pop(0)
                if left[w] == 0 and remaining == 0:
                    done.add(w); continue
                running[c], used[c] = w, 0
                if prev[c] is not None and prev[c] != w:
                    switching[c] = switch_cost
        for c in range(cores):
            w = running[c]
            if w is None:
                lanes[c].append("idle"); continue
            if switching[c] > 0:
                switching[c] -= 1; switches += 1
                lanes[c].append("switch"); continue
            if left[w] == 0:
                if remaining == 0:
                    done.add(w); running[c] = None; prev[c] = w
                    lanes[c].append("idle"); continue
                remaining -= 1; left[w] = cost
            left[w] -= 1; used[c] += 1
            lanes[c].append(f"W{w + 1}")
            if left[w] == 0 and remaining == 0:
                done.add(w); running[c] = None; prev[c] = w
        t += 1
    while lanes and all(l and l[-1] == "idle" for l in lanes):
        for l in lanes:
            l.pop()
    return lanes, len(lanes[0]), switches


def render_worker_count_demo(key):
    n = st.select_slider("Number of rendering workers (threads or processes)", options=[1, 2, 4, 8, 16, 32], value=8, key=f"{key}_n")
    st.caption("4 cores · 16 frames × 3 ms of CPU work = 48 ms of work · Round Robin with a 2 ms quantum · "
               "switching a core to another worker costs 1 ms (context switch + cold cache).")
    lanes, total, switches = worker_count_simulate(n)
    palette = ["#DBEAFE", "#DCFCE7", "#FEF3C7", "#FCE7F3", "#EDE9FE", "#E0F2FE", "#FFE4E6", "#ECFCCB"]
    colors = {f"W{i + 1}": palette[i % len(palette)] for i in range(32)}
    colors["switch"] = "#FCA5A5"
    render_lanes([(f"Core {c + 1}", l) for c, l in enumerate(lanes)], colors)
    grid = {f"Core {c + 1}": ["—" if x == "idle" else ("⇄" if x == "switch" else x) for x in l] for c, l in enumerate(lanes)}
    st.markdown("**Tick by tick** — one column per ms (⇄ = context switch, — = idle)")
    st.dataframe(pd.DataFrame(grid, index=[str(t) for t in range(total)]).T.style.map(
        lambda v: "background-color: #FCA5A5" if v == "⇄" else ""), width="stretch")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("All frames done at", f"{total} ms")
    m2.metric("Throughput", f"{16 / total * 10:.1f} frames / 10 ms")
    m3.metric("Context switches", switches)
    m4.metric("CPU spent on useful work", f"{48 / (4 * total) * 100:.0f}%")
    rows = []
    for k in (1, 4, 8, 32):
        _, tt, sw = worker_count_simulate(k)
        rows.append({"Workers": k, "Done at (ms)": tt, "Frames / 10 ms": f"{16 / tt * 10:.1f}", "Context switches": sw,
                     "Thread stacks (8 MB each, virtual)": f"{k * 8} MB", "On screen": "◀" if k == n else ""})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    if n < 4:
        st.warning("Fewer workers than cores: some cores stay idle.")
    elif n == 4:
        st.success("One worker per core: all cores busy, no switching overhead.")
    else:
        st.error("More runnable workers than cores: no extra speed, only context switches, cold caches and memory.")
    st.caption("Bounded concurrency: about one CPU-bound worker per usable core, then measure. "
               "In Python, CPU-bound rendering usually needs a process pool (the GIL); native or GPU pipelines differ.")


# --- Application and OS code shown on the slides --------------------------------------
APP_BANK = """void deposit(Account *a, int amount) {      // ATM, +10
    pthread_mutex_lock(&a->lock);
    a->balance = a->balance + amount;       // READ, ADD, WRITE
    pthread_mutex_unlock(&a->lock);
}

-- or, in the database:
BEGIN;
UPDATE accounts SET balance = balance - 20 WHERE id = 42;
COMMIT;"""
OS_BANK = """// two cores: each core runs its own READY thread
core1: run(T1);   core2: run(T2);     // truly parallel

mutex_lock(m):
    if (m->owner != NULL) {
        current->state = WAITING;     // sleeps, uses no CPU
        schedule();
    }
    m->owner = current;"""
APP_BANK_SCHED = """// nightly batch job: long CPU burst
void end_of_day_report(void) {
    setpriority(PRIO_PROCESS, 0, 19);   // ask for LOW priority
    for (each account) add_interest();
}

// request handlers: tiny CPU bursts
void handle_atm(Request *r) {
    check_pin(r);
    update_balance(r);
}"""
OS_BANK_SCHED = """// FCFS: the report keeps the CPU until it finishes
// Round Robin: share the CPU in slices
on_timer_tick():
    if (++current->used == QUANTUM && !ready_empty())
        preempt(current);        // ATM request runs next

on_arrival(req):  ready_push(req);"""
APP_ROBOT_LOCK = """pthread_mutexattr_t attr;
pthread_mutexattr_init(&attr);
pthread_mutexattr_setprotocol(&attr, PTHREAD_PRIO_INHERIT);
pthread_mutex_init(&state_lock, &attr);

// Logging (low):  lock → copy robot state → unlock
// Motor   (high): lock → read robot state → unlock → actuate"""
OS_ROBOT_LOCK = """mutex_lock(m):
    if (m->owner != NULL) {
        if (m->protocol == PRIO_INHERIT &&
            m->owner->prio < current->prio)
            m->owner->prio = current->prio;   // boost holder
        current->state = WAITING;
        schedule();
    }

mutex_unlock(m):
    current->prio = current->base_prio;      // drop boost
    wake_highest_waiter(m);"""
APP_RT = """void *motor_control(void *arg) {           // every 4 ms
    for (;;) {
        read_sensors();
        compute_command();
        send_to_actuator();
        wait_until_next_period(4);
    }
}

struct sched_param p = { .sched_priority = 80 };
pthread_setschedparam(motor, SCHED_FIFO, &p);  // request RT priority"""
OS_RT = """on_release(job):                     // timer: new period
    ready_push(job);
    if (job->prio > current->prio)
        preempt(current);                // urgent work first

pick_next(): return highest_priority(ready_queue);"""
APP_TICKET = """-- UNSAFE: check, then act (two statements)
SELECT owner FROM seats WHERE id = 'A12';     -- NULL: free
UPDATE seats SET owner = :user WHERE id = 'A12';

-- SAFE: one atomic conditional statement
UPDATE seats SET owner = :user
 WHERE id = 'A12' AND owner IS NULL;          -- 0 rows = sold out"""
OS_TICKET = """// two workers on two cores: same instant
core1: run(worker_A);   core2: run(worker_B);

// the database, not the scheduler, serialises the row:
row_lock(seat_A12):
    if (locked) { current->state = WAITING; schedule(); }"""
APP_TICKET_SCHED = """// web server: one worker thread per CPU core
for (int i = 0; i < num_cores; i++)
    pthread_create(&w[i], NULL, worker_loop, NULL);

void *worker_loop(void *arg) {
    for (;;) {
        Request r = next_request();   // burst at sale opening
        book_seat(&r);                // ~2 ms of CPU
        reply(&r);
    }
}"""
OS_TICKET_SCHED = """// global ready queue shared by all cores
on_core_idle(core):
    core->current = ready_pop();     // load balancing

// Round Robin, quantum 1 ms: everyone starts early
on_timer_tick(core):
    if (++core->current->used == 1 && !ready_empty())
        preempt(core->current);"""
APP_STREAM = """void *network(void *a) {                       // producer
    for (;;) {
        Chunk c = download_next();             // I/O: blocks
        lock(&m);
        while (full())  cond_wait(&not_full, &m);
        put(c);  cond_signal(&not_empty);
        unlock(&m);
    }
}
void *decoder(void *a) {                       // consumer
    for (;;) {
        lock(&m);
        while (empty()) cond_wait(&not_empty, &m);
        Chunk c = take();  cond_signal(&not_full);
        unlock(&m);
        decode_and_render(c);                  // CPU work
    }
}"""
OS_STREAM = """cond_wait(cv, m):
    current->state = WAITING;   // off the ready queue
    wait_queue_add(cv, current);
    mutex_unlock(m);
    schedule();                 // CPU runs someone else

cond_signal(cv):
    t = wait_queue_pop(cv);
    t->state = READY;           // scheduler may pick it"""
APP_STREAM_SCHED = """// decoder: 3 ms of CPU for every frame, one frame every 5 ms
struct sched_param p = { .sched_priority = 50 };
pthread_setschedparam(decoder, SCHED_FIFO, &p);

// background app update: 20 ms of CPU, not urgent
setpriority(PRIO_PROCESS, updater_pid, 19);"""
OS_STREAM_SCHED = """on_frame_timer():                  // every 5 ms
    release(decoder_job, deadline = now + 5);

pick_next():
    // fair RR: decoder and update take turns
    // priority: decoder first whenever it is READY
    return policy == RR ? ready_head() : highest_priority();"""

APP_RENDER = """// Shared work queue: each worker takes the next frame
atomic_int next_frame = 0;                      // shared by all workers

void *worker(void *arg) {
    for (;;) {
        int f = atomic_fetch_add(&next_frame, 1);   // one indivisible step
        if (f >= n_frames) break;
        render_frame(f);
    }
    return NULL;
}
// create about one worker per usable core, not 10,000

# Python, CPU-bound: processes, not threads (GIL)
with ProcessPoolExecutor(max_workers=os.cpu_count()) as pool:
    results = list(pool.map(render_frame, frames))"""


def _design_table(rows):
    body = "".join(f"<tr><td style='padding:6px 10px;font-weight:700;vertical-align:top'>{a}</td><td style='padding:6px 10px'>{b}</td></tr>" for a, b in rows)
    return f"<table style='width:100%;border-collapse:collapse;font-size:1.02rem'>{body}</table>"


S2 = "Section 2 · Synchronization"
S3 = "Section 3 · CPU Scheduling"

SECTOR_SLIDES = [
    {
        "kicker": "Real-world systems · Overview",
        "title": "Five systems, two dimensions",
        "sections": [("Before choosing a mechanism: distinguish the layers", """
| Layer | Examples | Role |
| --- | --- | --- |
| **Application** | Request queues, workers, async tasks | Defines the workload |
| **Operating system** | CPU scheduling, preemption, priorities | Allocates the CPU |
| **Data / hardware** | DB transactions, locks, devices | Keeps the state, executes I/O |

The same words appear in different layers: a **database transaction is not an OS scheduler mechanism**, and an application **request queue is not the kernel's READY queue**.

**Scheduling alone does not guarantee correctness or end-to-end latency.** Don't start by choosing an algorithm; start by identifying the engineering problem: *Problem → Requirement → Mechanism → Verification*.
""")],
        "body": """
        Every real system needs <b>both</b> dimensions from this week:
        <br><b>Section 2 · Synchronization (safety):</b> can shared data stay correct?
        <br><b>Section 3 · CPU Scheduling (execution):</b> who runs, when, and on which core?
        <br><br>For each system we ask: <b>What must run? What must be protected? What must be optimized?</b>
        <br><br><b>Banking</b> · <b>Robotic surgery</b> · <b>Online ticket reservation</b> · <b>Video streaming</b> · <b>Video rendering</b>
        """,
        "flow": "Scheduling ≠ synchronization — both affect the same running system",
        "say": ["Ders notlarındaki dört mimariye beşinci olarak video rendering (batch) eklendi. Her birinde iki demo var: biri senkronizasyon (bölüm 2), biri scheduling (bölüm 3).",
                "Açılır bölümle başlayın: aynı terimler farklı katmanlarda geçer. Database transaction bir OS scheduler mekanizması değildir; uygulamanın request queue'su kernel'in READY queue'su değildir. Önce algoritma seçmeyin, önce mühendislik problemini tanımlayın.",
                "Her sistemde üç soruyu soracağız: ne çalışmalı, ne korunmalı, ne optimize edilmeli?"],
        "say_en": ["Video rendering (batch) joins the four architectures from the lecture notes as a fifth. Each has two demos: one for synchronization (section 2) and one for scheduling (section 3).",
                   "Start with the collapsible section: the same terms appear in different layers. A database transaction is not an OS scheduler mechanism; an application request queue is not the kernel's READY queue. Don't start by choosing an algorithm; start by identifying the engineering problem.",
                   "For each system we ask three questions: what must run, what must be protected, what must be optimized?"],
        "qa": [("Scheduling ile synchronization arasındaki fark nedir?",
                "Scheduling kimin, ne zaman ve hangi çekirdekte çalışacağına karar verir. Synchronization paylaşılan verinin doğru kalmasını sağlar. İkisi aynı sistemde birlikte gerekir.",
                "What is the difference between scheduling and synchronization?",
                "Scheduling decides who runs, when and on which core. Synchronization keeps shared data correct. A real system needs both.")],
    },
    # ======================= Banking =======================
    {
        "kicker": f"Banking · {S2}",
        "board": ["V14_1"],
        "title": "Banking: two requests, one account",
        "body": """
        An ATM deposit (<b>+10</b>) and a mobile transfer (<b>−20</b>) hit the same account (balance <b>100</b>) at the same time.
        <br><b>Predict:</b> without a lock, both threads read 100. What can the final balance be?
        Try 1 and 2 cores, change who writes last, then turn the <b>mutex</b> on.
        """,
        "layers": ["app", "os", "run", "res"],
        "terms": ["Mutex", "Transaction", "Lost update"],
        "code": (("app", "Application code · C and SQL", APP_BANK), ("os", "OS kernel · pseudocode", OS_BANK)),
        "demo": "bank",
        "say": ["Bu, Demo 2'nin bankacılık versiyonu. Önce kilitsiz, 'Overlapping' ile çalıştırın: sonuç 80 veya 110. Sonra mutex'i açın: her zaman 90.",
                "Gerçek bankalar bunu çoğunlukla veritabanı transaction'ı ve izolasyonla çözer; mutex aynı fikrin bellek içi hali."],
        "say_en": ["This is the banking version of Demo 2. First run without the lock, 'Overlapping': the result is 80 or 110. Then turn the mutex on: always 90.",
                   "Real banks usually solve this with database transactions and isolation; a mutex is the in-memory form of the same idea."],
        "qa": [("Mutex yoksa sonuç ne olabilir?",
                "İkisi de 100'ü okur. T1 110, T2 80 yazar; en son yazan kazanır. Sonuç 110 veya 80 olur, doğrusu 90.",
                "Without a mutex, what can the result be?",
                "Both read 100. T1 writes 110, T2 writes 80; the last writer wins. The result is 110 or 80; the correct value is 90."),
               ("'One after the other' seçeneğinde kilitsiz sonuç neden doğru?",
                "Çünkü adımlar örtüşmedi. Bu şans; zamanlama değişince hata geri gelir.",
                "Why is the result correct without a lock when requests come one after the other?",
                "Because the steps did not overlap. That is luck; when the timing changes the bug returns.")],
    },
    {
        "kicker": f"Banking · {S3}",
        "board": ["V14_1"],
        "title": "Banking: ATM customers behind a batch report",
        "body": """
        At 0 ms a 10 ms <b>end-of-day report</b> starts. Three short requests arrive at 1, 2 and 3 ms (ATM 1 ms, mobile 2 ms, ATM 1 ms).
        <br><b>Predict:</b> which policy gives the short requests the fastest response?
        """,
        "layers": ["app", "os", "run", "res"],
        "terms": ["FCFS", "SJF", "RR", "Convoy effect"],
        "code": (("app", "Application code · C", APP_BANK_SCHED), ("os", "OS kernel · pseudocode", OS_BANK_SCHED)),
        "demo": "bank_sched",
        "say": ["FCFS'te ATM müşterileri raporun arkasında bekliyor: ortalama yanıt 9,33 ms. Convoy effect.",
                "SJF de yardım etmiyor (9,00 ms): non-preemptive, rapor zaten başlamış. Round Robin'de 2,00 ms; bedeli raporun 10 yerine 14'te bitmesi."],
        "say_en": ["With FCFS the ATM customers wait behind the report: average response 9.33 ms. Convoy effect.",
                   "SJF does not help either (9.00 ms): it is non-preemptive and the report has already started. Round Robin gives 2.00 ms; the price is the report finishing at 14 instead of 10."],
        "qa": [("Kısa isteklere en hızlı yanıtı hangi politika verir?",
                "Round Robin: ortalama 2,00 ms. FCFS 9,33 ms, SJF 9,00 ms.",
                "Which policy gives the short requests the fastest response?",
                "Round Robin: 2.00 ms on average. FCFS 9.33 ms, SJF 9.00 ms."),
               ("SJF burada neden işe yaramıyor?",
                "Bizim SJF'miz non-preemptive. Kısa istekler geldiğinde rapor zaten CPU'da; bitene kadar kesilmiyor.",
                "Why does SJF not help here?",
                "Our SJF is non-preemptive. When the short requests arrive the report is already on the CPU and is not interrupted until it ends."),
               ("Rapor işi kendi önceliğini düşürebilir mi?",
                "Evet: setpriority(…, 19) ile düşük öncelik isteyebilir (Linux'ta nice). Karar yine OS'nin.",
                "Can the report job lower its own priority?",
                "Yes: it can request a low priority with setpriority(…, 19) (nice on Linux). The decision is still the OS's.")],
    },
    {
        "kicker": "Banking · Design decision",
        "board": ["V14_1"],
        "title": "Banking: correct first, then responsive",
        "sections": [("Real mechanisms: problem → mechanism → why", """| Problem | Real mechanism | Why |
| --- | --- | --- |
| Concurrent updates to an account | **DB transaction + row-level locking** | Prevent lost updates |
| Shared in-process balance cache | **Mutex / single-owner message passing** | Protect shared memory |
| Short requests behind a long report | **Preemptive scheduling + request isolation** | Reduce CPU and queue delays |
| Resource-intensive reports | **Background workers + lower priority** | Separate noncritical workload |

**Verify with:** correct balance = 90 · transaction failures · p95 / p99 request latency

A SQL arithmetic UPDATE on one row is protected by the database's locking and transaction semantics; a real money transfer needs more checks.""")],
        "body": _design_table([
            ("What must run?", "Short request handlers (ATM, mobile, web) and long batch jobs"),
            ("What must be protected?", "Account balances: transactions / isolation, no lost update, no double spending"),
            ("What must be optimized?", "Correctness first; then fast response for short requests"),
            ("Section 2 answer", "Mutex or DB transaction around every read-modify-write"),
            ("Section 3 answer", "Preemptive time sharing (RR) or low priority for batch jobs"),
        ]),
        "flow": "More cores = more real parallel races, so correctness never comes from the scheduler",
        "say": ["Scheduler bakiyeyi koruyamaz; doğruluk transaction veya kilitle sağlanır. Scheduler ise müşterinin ne kadar beklediğini belirler."],
        "say_en": ["The scheduler cannot protect the balance; correctness comes from transactions or locks. The scheduler decides how long customers wait."],
        "qa": [("İki çekirdek bankayı daha hızlı yapar mı?",
                "Farklı hesaplara gelen işlemler paralel hızlanır. Aynı hesabı güncelleyenler kilit yüzünden sırayla çalışır.",
                "Do two cores make the bank faster?",
                "Requests for different accounts speed up in parallel. Requests for the same account still take turns because of the lock."),
               ('Round Robin kayıp güncellemeyi (lost update) önleyebilir mi?', 'Hayır. Scheduling ve transaction tutarlılığı farklı problemleri çözer. RR yalnızca kimin ne zaman çalışacağını belirler; doğru bakiyeyi transaction / kilit sağlar.', 'Can Round Robin prevent a lost update?', 'No. Scheduling and transactional consistency solve different problems. RR only decides who runs when; the correct balance comes from transactions and locks.')],
    },
    # ======================= Robotic surgery =======================
    {
        "kicker": f"Robotic surgery · {S2}",
        "board": ["V15_1"],
        "title": "Robotic surgery: priority inversion",
        "body": """
        <b>Logging</b> (priority 1) and <b>motor control</b> (priority 3) share the robot-state lock. <b>Camera</b> (priority 2) does not need it.
        Motor control arrives at 2 ms with a deadline of 6 ms.
        <br><b>Predict:</b> can the medium-priority camera delay the high-priority motor task? Then turn on <b>priority inheritance</b>.
        """,
        "layers": ["app", "os", "run", "res"],
        "terms": ["Priority inversion", "Priority inheritance", "Mutex"],
        "code": (("app", "Application code · C (POSIX)", APP_ROBOT_LOCK), ("os", "OS kernel · pseudocode", OS_ROBOT_LOCK)),
        "demo": "robot_lock",
        "say": ["Kilitsiz değil, kilit var; ama kilit sahibi düşük öncelikli. Kamera onu kesince motor kontrolü dolaylı olarak kamerayı bekliyor: 11'de bitiyor, deadline 6.",
                "Priority inheritance açılınca Logging geçici olarak öncelik 3'e çıkıyor, kritik bölümü 4'te bitiriyor, motor 6'da bitiyor.",
                "Bilinen örnek: 1997'de Mars Pathfinder'daki tekrar eden resetler priority inversion yüzündendi; priority inheritance açılarak düzeltildi."],
        "say_en": ["There is a lock, but its holder has low priority. When the camera preempts it, motor control indirectly waits for the camera: it finishes at 11, deadline 6.",
                   "With priority inheritance, Logging temporarily runs at priority 3, finishes its critical section at 4, and motor control finishes at 6.",
                   "A well-known case: the repeated resets on Mars Pathfinder in 1997 were caused by priority inversion and fixed by enabling priority inheritance."],
        "qa": [("Priority inversion nedir?",
                "Yüksek öncelikli thread, düşük öncelikli thread'in tuttuğu kilidi bekler; bu sırada orta öncelikli thread düşük olanı CPU'dan uzak tutar.",
                "What is priority inversion?",
                "A high-priority thread waits for a lock held by a low-priority thread, while a medium-priority thread keeps the low one off the CPU."),
               ("Priority inheritance olmadan ve onunla motor kontrolü ne zaman bitiyor?",
                "Olmadan 11 ms'de (deadline 6, kaçırıldı). Onunla 6 ms'de (zamanında).",
                "When does motor control finish without and with priority inheritance?",
                "Without it at 11 ms (deadline 6, missed). With it at 6 ms (on time)."),
               ("Bu bir senkronizasyon sorunu mu, scheduling sorunu mu?",
                "İkisinin kesiştiği yer: kilit (senkronizasyon) ile öncelikli scheduling'in etkileşimi. Çözüm de ikisini birleştiriyor.",
                "Is this a synchronization problem or a scheduling problem?",
                "It sits where they meet: a lock (synchronization) interacting with priority scheduling. The fix combines both.")],
    },
    {
        "kicker": f"Robotic surgery · {S3}",
        "board": ["V15_1"],
        "title": "Robotic surgery: Round Robin vs fixed priority",
        "body": """
        Motor control: <b>1 ms</b> every <b>4 ms</b>. Camera: <b>4 ms</b> every <b>8 ms</b>. Logging: background work.
        <br><b>Predict:</b> with fair Round Robin (quantum 3 ms), does motor control meet every 4 ms deadline?
        Then switch to <b>fixed priority, preemptive</b>, and try a short logging job (2 ms).
        """,
        "layers": ["app", "os", "run", "res"],
        "terms": ["Real-time", "SCHED_FIFO", "Deadline", "WCET"],
        "code": (("app", "Application code · C (POSIX)", APP_RT), ("os", "OS kernel · pseudocode", OS_RT)),
        "demo": "robot_sched",
        "say": ["Round Robin adil ama adil olmak burada yanlış hedef: motor kontrolü kamera ve log işinin arkasında bekliyor ve 2 deadline kaçırıyor.",
                "Sabit öncelikte motor kontrolü her periyot başında diğer işleri kesiyor ve hiç deadline kaçırmıyor."],
        "say_en": ["Round Robin is fair, but fairness is the wrong goal here: motor control waits behind camera and logging work and misses 2 deadlines.",
                   "With fixed priority, motor control preempts the others at the start of every period and never misses a deadline."],
        "qa": [("Round Robin'de motor kontrolü neden deadline kaçırıyor?",
                "Kuyrukta kamera ve log işinin arkasında bekliyor. Log 8 ms iken 8. ms'de gelen iş 13'te bitiyor (deadline 12), 12. ms'deki iş hiç bitmiyor. Log 2 ms'ye inince RR de yetişiyor.",
                "Why does motor control miss a deadline with Round Robin?",
                "It waits behind camera and logging work. With 8 ms of logging, the job released at 8 ms finishes at 13 (deadline 12) and the one released at 12 never finishes. With 2 ms of logging RR also makes it."),
               ("Real-time scheduling tek başına güvenliği garanti eder mi?",
                "Hayır. WCET analizi, doğru öncelikler, priority inversion'a karşı önlem ve güvenli tasarım da gerekir.",
                "Does real-time scheduling alone guarantee safety?",
                "No. You also need WCET analysis, correct priorities, protection against priority inversion and a safe design.")],
    },
    {
        "kicker": "Robotic surgery · Design decision",
        "board": ["V15_1"],
        "title": "Robotic surgery: deadlines, not throughput",
        "sections": [("Real mechanisms: problem → mechanism → why", """| Problem | Real mechanism | Why |
| --- | --- | --- |
| Control task risks a deadline miss | **Real-time scheduling (fixed priority / EDF)** | Supports schedulability analysis |
| Low-priority lock holder blocks the critical task | **Priority inheritance / priority ceiling** | Bounds priority inversion |
| Unbounded memory or I/O delay | **Preallocation, memory locking, bounded I/O** | Reduces timing uncertainty |
| Overrun / missed deadline | **Watchdog + deadline monitor** | Detect and respond to faults |
| Unsafe command despite timely CPU | **Independent safety controller / interlocks** | Safety is not delegated to the scheduler |

**Verify with:** deadline misses · worst-case response time · jitter · safety event count

A teaching example, not design or certification advice for a medical device. A hard real-time guarantee never rests on a policy name alone.""")],
        "body": _design_table([
            ("What must run?", "Sensor → control → actuator loop, camera/vision, logging"),
            ("What must be protected?", "Shared robot state and commands, with short, bounded critical sections"),
            ("What must be optimized?", "Verified deadlines (WCET), not throughput or fairness"),
            ("Section 2 answer", "Priority-inheritance mutexes, short critical sections"),
            ("Section 3 answer", "Fixed real-time priorities, admission and deadline analysis; control and vision on separate cores"),
        ]),
        "flow": "A missed deadline is a failure, even if the average is excellent",
        "say": ["Bu sistemde iki boyut iç içe: öncelikli scheduling, kilitlerle birlikte doğru kurulmazsa priority inversion çıkar."],
        "say_en": ["Here the two dimensions are intertwined: priority scheduling combined with locks causes priority inversion unless set up correctly."],
        "qa": [("Bu sistemde neyi optimize ederiz?",
                "Ortalama bekleme süresini değil, son tarihleri. Bir deadline kaçırmak güvenlik hatasıdır.",
                "What do we optimize in this system?",
                "Deadlines, not average waiting time. Missing one deadline is a safety failure."),
               ('RR q=1 güvenli bir ameliyatı garanti eder mi?', 'Hayır. Zamanlama analizi, sistem doğrulaması ve bağımsız güvenlik önlemleri (watchdog, interlock) gerekir. Düşük ortalama yanıt süresi en kötü durumu garanti etmez.', 'Is RR q=1 sufficient to guarantee safe surgery?', 'No. Timing analysis, system validation and independent safeguards (watchdog, interlocks) are needed. A low average response time does not bound the worst case.')],
    },
    # ======================= Ticket reservation =======================
    {
        "kicker": f"Online ticket reservation · {S2}",
        "board": ["V16_1"],
        "title": "Ticket reservation: the last seat",
        "body": """
        Two users try to buy the <b>last seat (A12)</b> at the same moment, served by two workers on two cores.
        <br><b>Predict:</b> how many tickets are confirmed for one seat? Run <b>check, then book</b>, then <b>one atomic conditional UPDATE</b>.
        """,
        "layers": ["app", "os", "run", "res"],
        "terms": ["Race condition", "Atomic"],
        "code": (("app", "Application code · SQL", APP_TICKET), ("os", "OS kernel and database · pseudocode", OS_TICKET)),
        "demo": "ticket",
        "say": ["Önce kontrol et, sonra yaz: iki ayrı adım. Aynı anda tıklayınca iki onay çıkıyor; biri gerçekte koltuğa sahip değil.",
                "Atomik UPDATE'te veritabanı satırı kilitliyor; ikinci istek 0 satır değiştiriyor ve 'tükendi' alıyor."],
        "say_en": ["Check, then write: two separate steps. When both click at the same moment two confirmations appear; one of them does not really own the seat.",
                   "With the atomic UPDATE the database locks the row; the second request changes 0 rows and gets 'sold out'."],
        "qa": [("Aynı anda tıklanınca kaç bilet onaylanıyor?",
                "Kontrol-sonra-yaz kodunda 2 (double booking). Atomik UPDATE ile 1.",
                "How many tickets are confirmed when both click at the same moment?",
                "Two with check-then-book (double booking). One with the atomic UPDATE."),
               ("SELECT sonra UPDATE neden güvensiz?",
                "İki adım arasında başka bir worker da koltuğu boş görebilir; ikisi de satın alır.",
                "Why is SELECT followed by UPDATE unsafe?",
                "Between the two steps another worker can also see the seat as free; both buy it.")],
    },
    {
        "kicker": f"Online ticket reservation · {S3}",
        "board": ["V16_1"],
        "title": "Ticket reservation: the burst at sale opening",
        "body": """
        When sales open, <b>8 requests</b> (2 ms of CPU each) arrive at the same moment. One worker runs per core.
        <br><b>Predict:</b> how does the average response change with 1, 2 and 4 cores? What does Round Robin (quantum 1 ms) change?
        """,
        "layers": ["app", "os", "run", "res"],
        "terms": ["FCFS", "RR", "Quantum", "Thread pool"],
        "code": (("app", "Application code · C", APP_TICKET_SCHED), ("os", "OS kernel · pseudocode", OS_TICKET_SCHED)),
        "demo": "ticket_sched",
        "say": ["FCFS'te ortalama yanıt 1 çekirdekte 7, 2'de 3, 4'te 1 ms. Çekirdek arttıkça patlama daha çabuk eriyor.",
                "Round Robin (q=1) tek çekirdekte ilk yanıtı 7'den 3,5 ms'ye indiriyor ama ortalama bitişi 9'dan 12,5'e çıkarıyor: herkes erken başlıyor, geç bitiyor.",
                "Aynı anda çalışan worker sayısı çekirdek sayısına eşit; bu da önceki slayttaki yarışın ihtimalini artırıyor.",
                "Buradaki worker'lar bir thread pool: Week 4'te gördüğümüz gibi baştan sabit sayıda yaratılıp her istek için yeniden kullanılıyorlar; istekler bir kuyrukta bekliyor (Week 5'teki producer-consumer)."],
        "say_en": ["With FCFS the average response is 7 ms on 1 core, 3 on 2 and 1 on 4. More cores melt the burst faster.",
                   "Round Robin (q=1) on one core lowers the first response from 7 to 3.5 ms but raises the average completion from 9 to 12.5: everyone starts early and finishes late.",
                   "The number of workers running at the same instant equals the number of cores, which makes the race from the previous slide more likely.",
                   "These workers are a thread pool: as in Week 4, a fixed set is created up front and reused for every request; requests wait in a queue (producer-consumer from Week 5)."],
        "qa": [("1, 2 ve 4 çekirdekte ortalama yanıt nedir (FCFS)?",
                "7, 3 ve 1 ms. Son istek 16, 8 ve 4 ms'de bitiyor.",
                "What is the average response on 1, 2 and 4 cores (FCFS)?",
                "7, 3 and 1 ms. The last request finishes at 16, 8 and 4 ms."),
               ("Round Robin tek çekirdekte neyi iyileştirir, neyi kötüleştirir?",
                "Ortalama yanıtı 7'den 3,5 ms'ye iyileştirir; ortalama bitişi 9'dan 12,5 ms'ye kötüleştirir. Son istek yine 16'da biter.",
                "On one core, what does Round Robin improve and what does it make worse?",
                "It improves average response from 7 to 3.5 ms and worsens average completion from 9 to 12.5 ms. The last request still finishes at 16."),
               ("Daha fazla çekirdek double booking hatasını azaltır mı?",
                "Hayır, artırır: daha çok worker gerçekten aynı anda çalışır. Çözüm atomik veritabanı işlemi.",
                "Do more cores reduce the double-booking bug?",
                "No, they increase it: more workers truly run at the same instant. The fix is an atomic database operation.")],
    },
    {
        "kicker": "Online ticket reservation · Design decision",
        "board": ["V16_1"],
        "title": "Ticket reservation: fast AND never sell one seat twice",
        "sections": [("Real mechanisms: problem → mechanism → why", """| Problem | Real mechanism | Why |
| --- | --- | --- |
| Two customers claim the same seat | **DB transaction + unique constraint / atomic update** | Guarantee a single successful claim |
| Payment is slow or fails | **Reservation state + expiry + idempotency** | Avoid indefinite holds and duplicates |
| A burst overloads the application | **Bounded request queue + backpressure** | Protect capacity and tail latency |
| Customer service vs batch analytics | **Worker isolation + appropriate priorities** | Keep online requests responsive |

**Verify with:** oversold seats = 0 · successful claims · p99 reservation latency

Idempotency: retrying the same payment request (same key) must not create a second purchase.""")],
        "body": _design_table([
            ("What must run?", "Many short request handlers in a worker pool"),
            ("What must be protected?", "Each seat: atomic allocation, database constraints"),
            ("What must be optimized?", "Response latency and fairness under burst traffic"),
            ("Section 2 answer", "One atomic conditional UPDATE or a unique constraint per seat"),
            ("Section 3 answer", "More cores and time sharing to melt the burst quickly"),
        ]),
        "flow": "Speed comes from the scheduler and the cores; correctness comes from the database",
        "say": ["Hız ve doğruluk ayrı katmanlarda çözülüyor: hız scheduler'da ve çekirdeklerde, doğruluk veritabanında."],
        "say_en": ["Speed and correctness are solved in different layers: speed in the scheduler and cores, correctness in the database."],
        "qa": [("Bu sistemde scheduler neyi optimize etmeli?",
                "Yanıt süresini ve adaleti: patlama anında her kullanıcı kısa sürede yanıt almalı.",
                "What should the scheduler optimize here?",
                "Response time and fairness: during a burst every user should get a quick answer."),
               ('Tek başına SJF iki alıcının aynı koltuğu almasını engeller mi?', 'Hayır. Atomik veritabanı durum geçişleri gerekir (koşullu UPDATE, unique constraint, transaction). Scheduler yalnızca sırayı değiştirir.', 'Would SJF alone stop two buyers from obtaining the same seat?', 'No. Atomic database state transitions are required (conditional UPDATE, unique constraint, transaction). The scheduler only changes the order.')],
    },
    # ======================= Video streaming =======================
    {
        "kicker": f"Video streaming · {S2}",
        "board": ["V17_1"],
        "title": "Video streaming: producer, consumer and the buffer",
        "body": """
        A <b>network thread</b> downloads chunks into a buffer; a <b>decoder thread</b> takes one chunk per tick.
        <br><b>Predict:</b> the network stops for 6 ticks. With a buffer of 4 chunks, does playback stall? Then try a larger buffer.
        """,
        "layers": ["app", "os", "run", "res"],
        "terms": ["Producer–consumer", "Condition variable", "Underrun"],
        "code": (("app", "Application code · C (pthreads)", APP_STREAM), ("os", "OS kernel · pseudocode", OS_STREAM)),
        "demo": "stream",
        "say": ["Buffer boşsa decoder cond_wait ile uyur ve CPU'yu bırakır; ağ yeni parça getirince uyandırılır.",
                "Varsayılan ayarlarda (buffer 4, tıkanma 6) 3 tık takılma oluyor; buffer 8 olunca 1 tık."],
        "say_en": ["If the buffer is empty, the decoder sleeps in cond_wait and gives up the CPU; it is woken when the network brings a new chunk.",
                   "With the defaults (buffer 4, congestion 6) playback stalls for 3 ticks; with a buffer of 8, for 1 tick."],
        "qa": [("Varsayılan ayarlarda kaç tık takılma oluyor?",
                "3 tık. Buffer tıkanma başladığında 3 parça içeriyor; 3 tıkta boşalıyor ve tıkanmanın kalan 3 tıkında decoder bekliyor.",
                "How many stall ticks happen with the default settings?",
                "3 ticks. The buffer holds 3 chunks when congestion starts; it drains in 3 ticks and the decoder waits for the remaining 3 ticks."),
               ("Neden while (empty()) yazıyoruz, if değil?",
                "Uyandırıldığında koşul hâlâ doğru olmayabilir (başka thread parçayı almış olabilir veya sahte uyanma). Koşul tekrar kontrol edilir.",
                "Why do we write while (empty()) and not if?",
                "When woken, the condition may no longer hold (another thread took the chunk, or a spurious wake-up). The condition is checked again."),
               ("Takılma sırasında decoder CPU kullanır mı?",
                "Hayır. Condition variable üzerinde WAITING durumunda uyur; CPU başka işleri çalıştırabilir.",
                "Does the decoder use the CPU during a stall?",
                "No. It sleeps in the WAITING state on the condition variable; the CPU can run other work.")],
    },
    {
        "kicker": f"Video streaming · {S3}",
        "board": ["V17_1"],
        "title": "Video streaming: frame deadlines vs a background update",
        "body": """
        Every <b>5 ms</b> a frame is due; decoding it takes <b>3 ms</b>. A background app update needs <b>20 ms</b> of CPU.
        <br><b>Predict:</b> with fair Round Robin, are frames dropped? Then give the decoder higher priority.
        """,
        "layers": ["app", "os", "run", "res"],
        "terms": ["RR", "Priority", "Deadline"],
        "code": (("app", "Application code · C (POSIX)", APP_STREAM_SCHED), ("os", "OS kernel · pseudocode", OS_STREAM_SCHED)),
        "demo": "stream_sched",
        "say": ["Adil Round Robin'de güncelleme işi kare zamanı gelmişken CPU'yu alıyor: 30 ms'de 5 kare gecikiyor.",
                "Decoder öncelikli olunca hiç kare düşmüyor; güncelleme kareler arasındaki boşlukta ilerliyor."],
        "say_en": ["With fair Round Robin the update takes the CPU while a frame is due: 5 frames are late in 30 ms.",
                   "With decoder priority no frame is dropped; the update makes progress in the gaps between frames."],
        "qa": [("Adil Round Robin'de kaç kare düşüyor?",
                "Varsayılan ayarlarla 30 ms içinde 5 kare (5, 10, 15, 20 ve 25. ms'de gelen kareler). Decoder öncelikliyken 0.",
                "How many frames are dropped with fair Round Robin?",
                "With the defaults, 5 frames in 30 ms (those released at 5, 10, 15, 20 and 25 ms). With decoder priority, 0."),
               ("Decoder'a öncelik vermek güncelleme işini aç bırakır mı?",
                "Bu örnekte hayır: decoder CPU'nun %60'ını kullanıyor, kalan %40'ta güncelleme ilerliyor. Decoder CPU'nun tamamını isteseydi starvation olurdu.",
                "Does giving the decoder priority starve the update?",
                "Not here: the decoder uses 60% of the CPU and the update progresses in the remaining 40%. If the decoder wanted the whole CPU, the update would starve.")],
    },
    {
        "kicker": "Video streaming · Design decision",
        "board": ["V17_1"],
        "title": "Video streaming: smooth playback",
        "sections": [("Real mechanisms: problem → mechanism → why", """| Problem | Real mechanism | Why |
| --- | --- | --- |
| A network read would block playback | **Asynchronous / nonblocking I/O** | Keep the player responsive |
| Variable packet arrival timing | **Jitter / playback buffer** | Absorb temporary network variation |
| The decoder competes with other tasks | **Worker threads + suitable scheduling** | Run decode independently |
| Shared producer / consumer buffer | **Mutex + condition variable / queues** | Coordinate available data and space |

**Verify with:** rebuffering ratio · dropped frames · playback start-up delay · frame time

Buffering trades start-up latency for resilience. GPU decoding is possible and not modelled here.""")],
        "body": _design_table([
            ("What must run?", "Network (producer, I/O-bound), decoder/renderer (consumer, CPU-bound), background work"),
            ("What must be protected?", "The shared buffer: mutex + condition variables (or semaphores)"),
            ("What must be optimized?", "No stalls and no late frames; low start-up latency"),
            ("Section 2 answer", "Bounded buffer with condition variables, sized to absorb congestion"),
            ("Section 3 answer", "Decoder ahead of background work; decode and render may overlap on distinct cores"),
        ]),
        "flow": "I/O-bound producer + CPU-bound consumer + bounded buffer + the right priority = smooth video",
        "say": ["Dört sistemin ortak dersi: uygulama işi tanımlar, OS yürütür; synchronization doğruluğu, scheduling zamanlamayı korur."],
        "say_en": ["The common lesson of all four systems: the application defines the work, the OS executes it; synchronization protects correctness, scheduling protects timing."],
        "qa": [("Bu dört sistemin hangisinde en önemli hedef deadline, hangisinde doğruluk?",
                "Robotik cerrahi ve videoda deadline (kontrol periyodu, kare zamanı). Banka ve bilette doğruluk (kayıp güncelleme ve çift satış olmamalı); ardından yanıt süresi.",
                "In which systems is the main goal a deadline, and in which correctness?",
                "Robotic surgery and video: deadlines (control period, frame time). Banking and tickets: correctness (no lost update, no double booking), then response time."),
               ("Daha küçük bir CPU quantum'u dengesiz ağ bant genişliğini çözer mi?", 'Hayır. Darboğaz CPU değil ağ; buffering ve asenkron I/O bu farklı darboğazı çözer.', 'Does a smaller CPU quantum solve unstable network bandwidth?', 'No. The bottleneck is the network, not the CPU; buffering and asynchronous I/O address that different bottleneck.')],
    },
    # ======================= Video rendering =======================
    {
        "kicker": f"Video rendering · {S2}",
        "board": ["V20_1"],
        "title": "Video rendering: static split vs a shared work queue",
        "body": """
        Thousands of largely independent, CPU-intensive frames; some frames are much heavier than others.
        <b>Predict:</b> with 4 workers on 4 cores, does giving each worker a fixed block of frames keep every core busy?
        """,
        "code": (("app", "Application code · shared work queue", APP_RENDER), None),
        "demo": "render_split",
        "flow": "Shared work queue = dynamic load balancing; the queue itself needs synchronization (atomic counter or mutex)",
        "say": ["Önce düzensiz kareler + statik bölme: bir worker 8 ms'lik ve 6 ms'lik kareleri aldı, diğerleri erken bitip boş kaldı. Sonra paylaşılan kuyruk: boşta kalan worker sıradaki kareyi alıyor, toplam süre kısalıyor.",
                "Senkronizasyon bağlantısı: kuyruktan kare almak bir read-modify-write; atomic_fetch_add ya da mutex olmazsa iki worker aynı kareyi alabilir ya da bir kare atlanır."],
        "say_en": ["First uneven frames with a static split: one worker got the 8 ms and 6 ms frames, the others finished early and sat idle. Then the shared queue: an idle worker takes the next frame and the total time drops.",
                   "Synchronization link: taking a frame from the queue is a read-modify-write; without atomic_fetch_add or a mutex two workers may take the same frame or skip one."],
        "qa": [("Work stealing nedir?",
                "Her worker'ın kendi kuyruğu vardır; işi biten worker başka bir worker'ın kuyruğundan iş çalar. Amaç, paylaşılan tek kuyruğun kilit çakışması olmadan yükü dengelemektir. Demodaki paylaşılan kuyruk aynı fikrin basit hali.",
                "What is work stealing?",
                "Each worker has its own queue; a worker that runs out of work steals from another worker's queue. The goal is load balance without contention on a single shared queue. The shared queue in the demo is the simple form of the same idea.")],
    },
    {
        "kicker": f"Video rendering · {S3}",
        "board": ["V20_1"],
        "title": "Video rendering: how many workers?",
        "body": """
        4 cores, 16 frames × 3 ms. <b>Predict:</b> does 32 workers finish faster than 4?
        Try 1, 4, 8 and 32 workers and watch the context switches (⇄) in the tick table.
        """,
        "demo": "render_workers",
        "flow": "Bounded concurrency: about one CPU-bound worker per usable core, then measure",
        "say": ["1 worker: üç çekirdek boş, 48 ms. 4 worker: her çekirdekte bir worker, 12 ms, hiç switch yok. 8 ya da 32 worker: hız artmıyor, her quantum sonunda switch (⇄) ve soğuk cache maliyeti geliyor.",
                "Sınıf egzersizindeki '8 çekirdekte 10.000 worker thread' durumu bunun büyük hali: bounded worker pool kullanın, sonra ölçün."],
        "say_en": ["1 worker: three cores idle, 48 ms. 4 workers: one per core, 12 ms, no switches. 8 or 32 workers: no extra speed; every quantum end brings a switch (⇄) and a cold-cache cost.",
                   "The '10,000 worker threads on 8 cores' case in the class exercise is the large version of this: use a bounded worker pool, then measure."],
        "qa": [("Rendering için en küçük RR quantum'u mu kullanmalıyız?",
                "Hayır. Throughput, overhead, bellek ve adalet birlikte önemli. Küçük quantum switch sayısını artırır; batch işte ilk yanıt süresi değil toplam iş önemlidir.",
                "Should a rendering batch always use the smallest RR quantum?",
                "No. Throughput, overhead, memory and fairness all matter. A small quantum increases switches; in a batch job total work matters, not the first response."),
               ("Python'da neden thread pool değil process pool?",
                "CPython'da GIL aynı anda yalnızca bir thread'in Python kodu çalıştırmasına izin verir; CPU-bound işte thread'ler çekirdekleri paralel kullanamaz. Process pool her process'e ayrı yorumlayıcı verir. Native/C++ ya da GPU hattında durum farklıdır.",
                "In Python, why a process pool rather than a thread pool?",
                "In CPython the GIL lets only one thread run Python code at a time, so CPU-bound threads cannot use the cores in parallel. A process pool gives each process its own interpreter. Native/C++ or GPU pipelines differ.")],
    },
    {
        "kicker": "Video rendering · Design decision",
        "board": ["V20_1"],
        "title": "Video rendering: throughput, not first response",
        "body": _design_table([
            ("What must run?", "Thousands of independent CPU-bound frame jobs; output collection"),
            ("What must be protected?", "The shared work queue / frame counter and the result list"),
            ("What must be optimized?", "Useful throughput (frames/s) with controlled overhead and memory"),
            ("Section 2 answer", "Shared work queue with an atomic counter or mutex; work stealing for balance"),
            ("Section 3 answer", "Bounded pool: about one worker per usable core; batch-friendly scheduling, affinity only if measured"),
        ]),
        "sections": [("Real mechanisms: problem → mechanism → why", """| Problem | Real mechanism | Why |
| --- | --- | --- |
| Many parallelizable frames | **Process pool / thread pool** | Exploit the available cores |
| Frames differ in cost | **Dynamic work queue / work stealing** | Reduce imbalance |
| Too many runnable workers | **Bounded concurrency** | Reduce contention and overhead |
| Memory-locality bottleneck | **Affinity / NUMA-aware placement (if measured)** | Preserve locality where useful |

**Verify with:** frames / s · total elapsed time · CPU efficiency · context switches""")],
        "flow": "Throughput system: bounded parallelism + efficient resource use",
        "say": ["Rendering bir throughput sistemi: kimse ilk kareyi beklemiyor, toplam işin verimli bitmesi önemli. Bu yüzden kısa quantum değil, çekirdek sayısına göre sınırlandırılmış worker havuzu ve dengeli iş dağıtımı.",
                "Affinity ve NUMA yerleşimini ancak ölçüm bir bellek darboğazı gösterirse düşünün."],
        "say_en": ["Rendering is a throughput system: nobody waits for the first frame; finishing the total work efficiently matters. So not a short quantum, but a worker pool bounded by the core count and balanced work distribution.",
                   "Consider affinity and NUMA placement only if measurement shows a memory bottleneck."],
    },
    {
        "kicker": "Engineering decisions · 1/5 · PPT slide 88",
        "title": "Real-world scheduling decisions",
        "body": """
        First ask: <b>what are we trying to optimize?</b> Then: which scheduling approach supports it?
        <table style='width:100%;border-collapse:collapse;margin:10px 0;font-size:.98rem'>
        <tr style='background:#F1F5F9'><th style='text-align:left;padding:6px'>Real-world system</th><th style='text-align:left'>Primary engineering criteria</th><th style='text-align:left'>Scheduling approach to consider</th></tr>
        <tr><td style='padding:6px'><b>Interactive desktop / UI</b></td><td>Response time, responsiveness</td><td>Preemptive, latency-aware scheduling; short response delays</td></tr>
        <tr><td style='padding:6px'><b>Banking transaction system</b></td><td>Throughput, tail latency, fairness, consistency</td><td>Fair scheduling + controlled concurrency; priority where justified</td></tr>
        <tr><td style='padding:6px'><b>Video rendering / batch processing</b></td><td>Throughput, CPU utilization, overhead</td><td>Batch-oriented scheduling, parallel workers, efficient CPU allocation</td></tr>
        <tr><td style='padding:6px'><b>Real-time robotic surgery</b></td><td>Deadline compliance, predictability, safety</td><td>Real-time priority / deadline scheduling with bounded worst-case latency</td></tr></table>
        <b>Important:</b> these are not four ready-made scheduler modes to pick in Windows or Linux. OS policies, thread priorities,
        application architecture and resource limits are considered together. The scheduler alone does not guarantee banking
        consistency (transactions and synchronization are needed), and high priority alone does not guarantee a deadline in robotic surgery.
        """,
        "flow": "There is no universally best scheduling policy. The best choice depends on requirements, workload and trade-offs.",
        "sections": [("Cross-case decision matrix: goal → mechanisms → measure", """
| System | Primary goal | Mechanisms | Measure |
| --- | --- | --- | --- |
| Banking | Correctness + latency | Transactions, locks, workers | p99 latency / errors |
| Video streaming | Smooth playback | Async I/O, buffer, decoder workers | Stalls / dropped frames |
| Ticket reservation | No double selling | Atomic claims, idempotency, bounded queue | Oversold seats / p99 |
| Video rendering | High throughput | Bounded pool, work stealing | Frames / s |
| Robotic surgery | Bounded latency + safety | RT scheduling, priority inheritance, watchdog | Missed deadlines / worst case |

**There is no universally best scheduling algorithm or time quantum.** Do not stick one scheduler name on each system: the same OS can host different application mechanisms.
""")],
        "say": ["Öğrencilere doğrudan 'hangi algoritmayı seçiyoruz?' demeyin; önce 'hangi özelliği optimize etmeye çalışıyoruz?' diye sorun.",
                "Bunlar Windows veya Linux'ta seçilecek dört hazır scheduler modu değildir. Gerçek sistemlerde OS politikaları, thread öncelikleri, uygulama mimarisi ve kaynak kısıtları birlikte değerlendirilir.",
                "Bankacılıkta veri tutarlılığını scheduler tek başına garanti etmez; transaction ve senkronizasyon gerekir. Robotik cerrahide yalnızca yüksek öncelik vermek deadline garantisi sağlamaz. Kesin quantum değeri önermeyin."],
        "say_en": ["Do not ask 'which algorithm do we choose?' first; ask 'which property are we trying to optimize?'",
                   "These are not four ready-made scheduler modes in Windows or Linux. Real systems weigh OS policies, thread priorities, application architecture and resource limits together.",
                   "In banking the scheduler alone does not guarantee consistency; transactions and synchronization are needed. In robotic surgery high priority alone does not guarantee a deadline. Do not suggest exact quantum values."],
        "qa": [("Linux'ta bankacılık için 'fair', robot için 'real-time' modu mu seçiyoruz?",
                "Hayır. Linux ve Windows bu dört satırı hazır mod olarak sunmaz. Örneğin Linux'ta normal thread'ler genel amaçlı scheduler'la, kritik thread'ler SCHED_FIFO gibi real-time politikalarla çalışabilir; ama asıl karar uygulama mimarisi, öncelikler, worker sayısı ve kaynak sınırlarıyla birlikte verilir ve ölçülerek doğrulanır.",
                "In Linux, do we pick a 'fair' mode for banking and a 'real-time' mode for the robot?",
                "No. Linux and Windows do not offer these four rows as ready-made modes. On Linux, for example, normal threads run under the general-purpose scheduler and critical threads may use real-time policies such as SCHED_FIFO; but the real decision combines application architecture, priorities, worker count and resource limits, and is verified by measurement.")],
    },
    {
        "kicker": "Engineering decisions · 2/5 · PPT slide 89",
        "title": "How do engineers select a scheduling strategy?",
        "body": """
        <div style='display:flex;gap:10px;flex-wrap:wrap;margin:8px 0'>
        <div style='flex:1;min-width:150px;background:#DBEAFE;border-radius:10px;padding:10px'><b>Interactive UI</b><br>Minimize response latency</div>
        <div style='flex:1;min-width:150px;background:#CCFBF1;border-radius:10px;padding:10px'><b>Banking</b><br>Control tail latency and maintain throughput</div>
        <div style='flex:1;min-width:150px;background:#FFEDD5;border-radius:10px;padding:10px'><b>Video rendering</b><br>Maximize throughput, reduce overhead</div>
        <div style='flex:1;min-width:150px;background:#EDE9FE;border-radius:10px;padding:10px'><b>Robotic surgery</b><br>Meet deadlines predictably</div></div>
        <div style='text-align:center;font-weight:700;font-size:1.1rem;margin:12px 0'>Requirements → Metrics → Scheduling strategy → Measurement ↺</div>
        """,
        "flow": "Optimize the system goal, not a single metric.",
        "sections": [("The engineering principle", """
**An algorithm is not the goal. Reliable system behaviour is the goal.**

- Correctness → synchronization and transaction guarantees
- Responsiveness → suitable scheduling + nonblocking architecture
- Throughput → bounded parallelism + efficient resource use
- Real-time safety → timing analysis + independent safeguards

*Requirements → Mechanisms → Measurement → Refinement* · Week 4 Threads → Week 5 Synchronization → Week 6 CPU Scheduling.
""")],
        "say": ["Dört sistemin de CPU'ya ihtiyacı var. Fakat hepsi aynı problemi çözmüyor. Bir masaüstü uygulamasında kullanıcıya hızlı yanıt vermek önemli. Video işlemede toplam işi verimli bitirmek daha önemli olabilir.",
                "Robotik cerrahide ise bir işlemin hızlı olması tek başına yeterli değil; belirlenen zaman sınırını güvenilir biçimde karşılaması gerekiyor.",
                "Bu yüzden önce sistemin gereksinimlerini belirliyoruz. Ardından bunları ölçülebilir kriterlere dönüştürüp uygun scheduling yaklaşımını değerlendiriyoruz; sonra ölçüp tekrar değerlendiriyoruz."],
        "say_en": ["All four systems need the CPU, but they do not solve the same problem. A desktop application must respond quickly to the user. In video processing, finishing the total work efficiently may matter more.",
                   "In robotic surgery being fast is not enough on its own; the operation must meet its time limit reliably.",
                   "So we first state the system's requirements, turn them into measurable criteria, evaluate a suitable scheduling approach, then measure and evaluate again."],
    },
    {
        "kicker": "Engineering decisions · 3/5 · PPT slide 90 · class exercise",
        "title": "Class exercise — choose the metric",
        "body": """
        For each case, pick the metric the system must optimize. Students answer first; then click an option to check.
        """,
        "demo": "metric_exercise",
        "say": ["Önce öğrencilere sözlü cevap verdirin, sonra seçeneklere tıklayın. Cevaplar: 1 → Minimize response time, 2 → Maximize throughput, 3 → Meet deadlines with bounded latency.",
                "Yanlış seçeneklerin neden yanlış olduğunu da sorun: switch sayısını en aza indirmek tek başına hedef değil; ortalama bekleme süresi deadline garantisi vermez."],
        "say_en": ["Let students answer out loud first, then click the options. Answers: 1 → Minimize response time, 2 → Maximize throughput, 3 → Meet deadlines with bounded latency.",
                   "Also ask why the wrong options are wrong: minimizing switches is not a goal by itself; an average waiting time does not guarantee a deadline."],
    },
    {
        "kicker": "Engineering decisions · 4/5 · class exercise",
        "title": "Class exercise — choose the actual mechanism",
        "body": """
        For each problem: <b>problem → mechanism → evidence (metric)</b>. Discuss in pairs for 2–3 minutes, then click to check.
        """,
        "demo": "mechanism_exercise",
        "say": ["Önce öğrenciler 2–3 dakika tartışsın. Cevaplar: son koltuk → atomik DB transaction / constraint; donan yayın → async I/O ve buffering; 8 çekirdekte 10.000 thread → bounded worker pool; düşük öncelikli görevin kilidini bekleyen kontrolcü → priority inheritance / ceiling; raporun yavaşlattığı bakiye istekleri → arka plan izolasyonu + duyarlı scheduling, p99 ölçümü."],
        "say_en": ["Let students discuss for 2–3 minutes first. Answers: last seat → atomic DB transaction / constraint; frozen stream → async I/O and buffering; 10,000 threads on 8 cores → bounded worker pool; controller waiting on a low-priority lock → priority inheritance / ceiling; report slowing balance requests → background isolation + responsive scheduling, measured with p99."],
    },
    {
        "kicker": "Engineering decisions · 5/5 · PPT slide 91",
        "title": "Who actually makes the scheduling decision?",
        "body": """
        Application developers do not set the Linux or Windows kernel quantum directly.
        <table style='width:100%;border-collapse:collapse;margin:10px 0;font-size:.98rem'>
        <tr style='background:#F1F5F9'><th style='text-align:left;padding:6px'>Decision</th><th style='text-align:left'>Application developer</th><th style='text-align:left'>OS / system administrator</th></tr>
        <tr><td style='padding:6px'><b>Workload design</b></td><td>Primary responsibility</td><td>—</td></tr>
        <tr><td style='padding:6px'><b>Number of application workers</b></td><td>Sets and tunes</td><td>May impose resource limits</td></tr>
        <tr><td style='padding:6px'><b>Thread priority</b></td><td>Can request</td><td>Applies it according to policy</td></tr>
        <tr><td style='padding:6px'><b>CPU affinity</b></td><td>Can request</td><td>Applies and may restrict</td></tr>
        <tr><td style='padding:6px'><b>Scheduling policy</b></td><td>Can request supported options</td><td>Controls</td></tr>
        <tr><td style='padding:6px'><b>Time quantum</b></td><td>Usually does not set directly</td><td>Depends on the scheduler policy</td></tr></table>
        """,
        "flow": "Application developers design the workload. Operating systems schedule execution. Engineers optimize performance by measuring the trade-offs.",
        "say": ["Öğrenciler, uygulama geliştiricisinin Linux veya Windows kernel'inin quantum değerini doğrudan belirlediğini düşünebilir. Geliştirici iş yükünü tasarlar ve worker sayısını belirler; öncelik, CPU affinity ve politika için talepte bulunabilir; OS ve sistem yöneticisi bunları politikaya göre uygular, sınırlar ya da kontrol eder.",
                "Bağlantı: thread demosundaki 'Who decides each parameter?' tablosu ve PPT slayt 53 'Who controls CPU scheduling?'."],
        "say_en": ["Students may think the application developer sets the Linux or Windows kernel quantum directly. The developer designs the workload and sets the number of workers; they can request priority, CPU affinity and a policy; the OS and the administrator apply, limit or control these according to policy.",
                   "Link: the 'Who decides each parameter?' table in the thread demo and PPT slide 53 'Who controls CPU scheduling?'."],
        "qa": [("Uygulamam kendi quantum'unu ayarlayabilir mi?",
                "Genellikle hayır. Uygulama öncelik (nice, pthread_setschedparam), CPU affinity (sched_setaffinity) ya da desteklenen bir politika isteyebilir; zaman dilimi ise OS scheduler'ının politikasına bağlıdır ve çoğu zaman yönetici ayarlarıyla sınırlıdır.",
                "Can my application set its own quantum?",
                "Usually not. An application can request a priority (nice, pthread_setschedparam), CPU affinity (sched_setaffinity) or a supported policy; the time slice depends on the OS scheduler's policy and is often limited by administrator settings.")],
    },
]


METRIC_EXERCISE = [
    ("1. A user clicks a button. The application must react quickly.",
     ["Minimize response time", "Minimize context switches", "Maximize batch throughput"], 0,
     "The user waits for a reaction: response time is what they feel."),
    ("2. A batch renderer must finish thousands of independent frames.",
     ["Guarantee a real-time deadline", "Maximize throughput", "Minimize first-response latency"], 1,
     "Nobody waits for the first frame; finishing the total work efficiently matters."),
    ("3. A surgical control task must complete within a strict deadline.",
     ["Minimize average waiting time", "Minimize switch count", "Meet deadlines with bounded latency"], 2,
     "An average says nothing about the worst case; the deadline must hold every time."),
]


def render_metric_exercise(key):
    keys = [f"{key}_q{i}" for i in range(len(METRIC_EXERCISE))]
    answered = sum(1 for k in keys if st.session_state.get(k) is not None)
    correct = 0
    st.markdown(f"**Class Exercise — Choose the Metric** · {answered}/{len(METRIC_EXERCISE)} answered")
    for k, (q, opts, ans, why) in zip(keys, METRIC_EXERCISE):
        choice = st.radio(q, opts, index=None, key=k)
        if choice is not None:
            if opts.index(choice) == ans:
                correct += 1
                st.success(f"Correct. {why}")
            else:
                st.error(f"Not quite. The goal here is: {opts[ans]}. {why}")
    if answered == len(METRIC_EXERCISE):
        st.info(f"{correct}/{len(METRIC_EXERCISE)} correct. First name the goal, then the metric, then the scheduling approach.")

    def _reset():
        for k in keys:
            st.session_state[k] = None
    st.button("Reset exercise", key=f"{key}_reset", on_click=_reset)


MECHANISM_EXERCISE = [
    ("1. Two users pay for the last available seat at the same time.",
     ["Shorter Round Robin quantum", "Atomic DB transaction / unique constraint", "More CPU cores"], 1, "oversold seats = 0"),
    ("2. A streaming app freezes while waiting for network data.",
     ["Asynchronous I/O + playback buffer", "Higher priority for the decoder only", "Shortest Job First"], 0, "rebuffering ratio, stalls"),
    ("3. A batch renderer creates 10,000 worker threads on 8 cores.",
     ["Smaller time quantum", "Bounded worker pool (about one per core)", "Spinlocks around every frame"], 1, "frames/s, context switches"),
    ("4. A high-priority controller waits on a lock held by a low-priority task.",
     ["Priority inheritance / priority ceiling", "Round Robin with q = 1", "A bigger buffer"], 0, "worst-case response time, missed deadlines"),
    ("5. A banking report makes short balance requests feel slow.",
     ["Remove the database transaction", "Background isolation + responsive (preemptive) scheduling", "FCFS for everything"], 1, "p95 / p99 request latency"),
]


def render_mechanism_exercise(key):
    keys = [f"{key}_m{i}" for i in range(len(MECHANISM_EXERCISE))]
    answered = sum(1 for k in keys if st.session_state.get(k) is not None)
    correct = 0
    st.markdown(f"**Class Exercise — Choose the Actual Mechanism** · {answered}/{len(MECHANISM_EXERCISE)} answered")
    for k, (q, opts, ans, metric) in zip(keys, MECHANISM_EXERCISE):
        choice = st.radio(q, opts, index=None, key=k)
        if choice is not None:
            if opts.index(choice) == ans:
                correct += 1
                st.success(f"Correct. Evidence to measure: {metric}.")
            else:
                st.error(f"Not this one. Mechanism: {opts[ans]} · evidence: {metric}.")
    if answered == len(MECHANISM_EXERCISE):
        st.info(f"{correct}/{len(MECHANISM_EXERCISE)} correct. Don't start by choosing an algorithm; start by identifying the engineering problem.")

    def _reset():
        for k in keys:
            st.session_state[k] = None
    st.button("Reset exercise", key=f"{key}_reset", on_click=_reset)


SECTOR_DEMOS = {
    "bank": render_bank_demo, "bank_sched": render_bank_sched_demo,
    "robot_lock": render_robot_inversion_demo, "robot_sched": render_robot_sched_demo,
    "ticket": render_ticket_demo, "ticket_sched": render_ticket_sched_demo,
    "stream": render_stream_demo, "stream_sched": render_stream_sched_demo,
    "metric_exercise": render_metric_exercise,
    "mechanism_exercise": render_mechanism_exercise,
    "render_split": render_frame_split_demo, "render_workers": render_worker_count_demo,
}


def render_sector_mode():
    st.header("🏭 Real-World Systems")
    st.caption("Lecture Mode for five real-world architectures. Each system has a Section 2 · Synchronization demo, "
               "a Section 3 · CPU Scheduling demo and a design decision. Slides 17–21: engineering decisions (after Demo 4).")
    render_deck("sector", SECTOR_SLIDES, SECTOR_DEMOS)


def render_lecture_mode():
    st.header("🎓 Lecture Mode")
    st.caption("Present one concept at a time. Instructor notes and board drawings are in the collapsed 📝 panel.")
    render_deck("lecture", SLIDES, LECTURE_DEMOS, SAY_EN, QA, links_on_first=True)


def main():
    head, langcol = st.columns([3, 1])
    with head:
        st.title("🧠 OS Exercise Lab")
        st.caption("A no-code teaching interface for OSTEP-style operating-system simulations")
    with langcol:
        st.radio("Instructor notes", ["Türkçe + EN", "English"], key="notes_lang")
    tabs = st.tabs(["🎓 Lecture Mode", "Overview", "1 Process States", "2 Threads & Data Race",
                    "3 CPU Scheduling", "4 Real-World Systems", "💾 Week 11 · Storage & I/O",
                    "Instructor Notes"])

    with tabs[0]:
        render_lecture_mode()

    with tabs[1]:
        st.header("Why this lab? Cut through abstraction.")
        st.markdown("""
        This web interface turns operating-system concepts into observable scenarios.

        **OSTEP** (*Operating Systems: Three Easy Pieces*) provides the simulation scripts.
        **This Streamlit app** provides a classroom-friendly visual interface.
        """)
        col1,col2,col3,col4 = st.columns(4)
        with col4:
            scenario_card("real-world", "Four real systems", "banking, robotic surgery, tickets, video — sync + scheduling")
        with col1:
            scenario_card("cpu-intro", "Process states", "READY, RUNNING, WAITING")
        with col2:
            scenario_card("threads-intro", "Threads", "thread-level scheduling, lost update and data race")
        with col3:
            scenario_card("cpu-sched", "Scheduling policies", "FCFS, SJF, Round Robin")
        st.markdown("""
        <div class='big-card'><b>Teaching pattern:</b> Predict → Run → Observe → Explain</div>
        """, unsafe_allow_html=True)

    with tabs[2]:
        st.header("Scenario 1 — CPU-bound vs I/O-bound processes")
        st.markdown("**Goal:** show that processes move between `RUNNING`, `READY`, and `WAITING`, and that the CPU can run another process while one waits for I/O.")
        render_process_demo("tab_process", show_cmd_open=True)
        st.markdown("**Ask students:** When one process is waiting for I/O, what can the CPU do?")

    with tabs[3]:
        st.header("Scenario 2a — Thread-level scheduling")
        st.markdown("**Goal:** show that one blocked thread does not block the other threads of the same process.")
        render_terms(["Thread", "Main thread", "Blocking call", "pthread_join"])
        with st.expander("Application code (C, POSIX threads) and OS pseudocode"):
            code_pair(("app", "Application code", APP_THREAD_SCHED), ("os", "OS kernel · pseudocode", OS_THREAD_SCHED))
            st.code(RUN_THREAD_CMDS, language="bash")
            st.markdown("**Measure it yourself** (preview of Week 11)")
            st.code(MEASURE_CMDS, language="bash")
        render_thread_sched_demo("tab_tsched")
        st.divider()
        st.header("Scenario 2c — Measure it for real")
        st.markdown("**Goal:** run the real `thread_demo.c` on a Linux server and read the kernel's counters: "
                    "wall clock vs CPU time, voluntary vs involuntary context switches.")
        render_real_measure("tab_real")
        st.divider()
        st.header("Scenario 2b — Two threads, one shared variable")
        st.markdown("**Goal:** show how interleaving creates a lost update.")
        render_thread_demo("tab_thread", backend_open=True)
        st.divider()
        st.header("Scenario 2d — Spinlock vs mutex: two ways to wait")
        st.markdown("**Goal:** see what each way of waiting does to scheduling: a spinning thread stays RUNNING and burns CPU, "
                    "a blocked thread sleeps and frees the CPU.")
        render_terms(["Mutex", "Spinlock"])
        render_spin_vs_mutex_demo("tab_spin")

    with tabs[4]:
        st.header("Scenario 3 — Same jobs, different scheduler")
        st.markdown("**Goal:** show that changing only the scheduling policy changes waiting and turnaround times.")
        render_terms(["FCFS", "SJF", "RR", "Quantum"])
        render_scheduling_demo("tab_sched")
        st.caption("The visualizer computes the classroom Gantt chart directly. OSTEP scheduler.py can be used in parallel for command-line verification.")
        st.markdown("**Ask students:** Did the jobs change, or did only the policy change?")

    with tabs[5]:
        render_sector_mode()

    with tabs[6]:
        render_week11()

    with tabs[7]:
        st.header("Suggested classroom script")
        st.markdown("""
        Every live demo follows **four layers**:

        1. **Application code** — what the developer writes (user space).
        2. **OS kernel** — how the scheduler and process states react (pseudocode, not real kernel source).
        3. **Run on site** — enter the parameters and predict before running.
        4. **Observed result** — total time, CPU utilization, waiting time, final value.

        Recommended order (Week 6, 180 minutes; full script in *Week6_Ders_Senaryosu_v3.docx*):

        - 00–45 · Process states: `READY → RUNNING → WAITING` · SWITCH_ON_IO vs SWITCH_ON_END · thread-level scheduling (main/T0, T1, T2) · optional real measurement
        - 45–70 · Threads: `shared memory + interleaving → data race` · fix with a mutex
        - 70–100 · Real-world systems (synchronization + scheduling) · preemption
        - 110–160 · Scheduling: `same jobs + different policy → different waiting time`
        - 160–180 · Multicore and wrap-up
        """)
        st.markdown("""
        **Important explanation:** Multithreading is not the problem.
        The problem is unsynchronized access to shared state.
        """)

if __name__ == "__main__":
    main()
