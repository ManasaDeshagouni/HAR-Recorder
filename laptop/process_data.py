#!/usr/bin/env python3
"""
Turns the binary chunk files from the watch and/or phone into normal tables, one per
sensor per day, plus reports about gaps, off-wrist time and the labeled activities.
Every table has a "device" and "device_kind" column (watch or phone), so recordings
from several devices are kept apart.

Usage:
    python3 process_data.py                    # uses ~/HAR_Recorder/data
    python3 process_data.py --data <folder>
    python3 process_data.py --trim 0           # keep the edges of every activity

Reads:   <data>/raw/<device>/chunk_*.bin  (+ .sha256)
         <data>/events/*.log              the watch's diary (also has the activity labels)
Writes:  <data>/processed/<YYYY-MM-DD>/<sensor>.csv   with device, device_kind, activity, label_id,
                                                      participant and placement columns
         <data>/reports/daily_summary.csv
         <data>/reports/gaps.csv            every gap, with the reason from the watch's diary
         <data>/reports/off_wrist.csv
         <data>/reports/labels.csv          one row per labeled activity, with quality checks
         <data>/reports/problems.txt
"""
import argparse
import hashlib
import re
import struct
from pathlib import Path

import numpy as np
import pandas as pd

# ---------- the file format (must match ChunkWriter.kt) ----------

HEADER = struct.Struct(">4siqiqqi")   # magic, version, seq, boot, startElapsedNs, startWallMs, periodUs
RECORD = np.dtype([("code", ">i1"), ("t_ns", ">i8"), ("x", ">f4"), ("y", ">f4"), ("z", ">f4")])

# code: (name, value columns, expected milliseconds between readings or None for on-change)
SENSORS = {
    1: ("accelerometer",       ["x", "y", "z"],    20.0),
    2: ("gyroscope",           ["x", "y", "z"],    20.0),
    3: ("magnetometer",        ["x", "y", "z"],    20.0),
    4: ("barometer",           ["pressure_hpa"],  200.0),
    5: ("offbody",             ["on_wrist"],       None),
    6: ("gravity",             ["x", "y", "z"],    20.0),
    7: ("linear_acceleration", ["x", "y", "z"],    20.0),
    8: ("proximity",           ["distance_cm"],    None),     # phone only: small = covered (pocket, bag)
}
GAP_FACTOR = 5   # a pause longer than 5 expected intervals counts as a gap
DEFAULT_TRIM_S = 2.0   # seconds cut from the start and end of every activity (pressing buttons)


def sha256_of_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read_chunk(path):
    """Returns (header dict, numpy records). Ignores a half-written last record."""
    data = Path(path).read_bytes()
    magic, version, seq, boot, start_el_ns, start_wall_ms, _ = HEADER.unpack_from(data, 0)
    if magic != b"HARC" or version != 1:
        raise ValueError("not a HAR chunk file")
    pos = HEADER.size
    (id_len,) = struct.unpack_from(">H", data, pos)
    device = data[pos + 2: pos + 2 + id_len].decode()
    body = data[pos + 2 + id_len:]
    n = len(body) // RECORD.itemsize
    records = np.frombuffer(body[: n * RECORD.itemsize], dtype=RECORD)
    header = dict(seq=seq, boot=boot, start_el_ns=start_el_ns, start_wall_ms=start_wall_ms,
                  device=device, torn_bytes=len(body) - n * RECORD.itemsize)
    return header, records


def local_timezone():
    try:
        import tzlocal
        return str(tzlocal.get_localzone())
    except Exception:
        return "UTC"


# ---------- step 1: load every verified chunk ----------

def load_all(raw_dir, problems):
    frames, seqs = [], {}
    for path in sorted(raw_dir.glob("*/*.bin")):
        sidecar = path.with_name(path.name + ".sha256")
        if not sidecar.exists() or sha256_of_file(path) != sidecar.read_text().split()[0].lower():
            problems.append(f"CHECKSUM FAILED: {path.name} (skipped)")
            continue
        try:
            h, rec = read_chunk(path)
        except Exception as e:
            problems.append(f"UNREADABLE: {path.name}: {e}")
            continue
        seqs.setdefault(h["device"], []).append(h["seq"])
        if h["torn_bytes"]:
            problems.append(f"TORN TAIL: {path.name} lost its last partial reading (normal after a crash)")
        if len(rec) == 0:
            continue
        df = pd.DataFrame({
            "code": rec["code"].astype(np.int8),
            "t_ns": rec["t_ns"].astype(np.int64),
            "x": rec["x"].astype(np.float32),
            "y": rec["y"].astype(np.float32),
            "z": rec["z"].astype(np.float32),
        })
        df["device"] = h["device"]
        df["boot"] = h["boot"]
        df["seq"] = h["seq"]
        # The header's clock pair converts "ns since boot" into real time
        df["wall_ms"] = h["start_wall_ms"] + (df["t_ns"] - h["start_el_ns"]) // 1_000_000
        frames.append(df)

    for device, s in seqs.items():
        s = sorted(set(s))
        missing = sorted(set(range(s[0], s[-1] + 1)) - set(s))
        if missing:
            problems.append(f"MISSING FILES: device {device} file numbers {missing} are not on this computer")

    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


# ---------- step 2: the watch's diary ----------

DIARY_NAME = re.compile(r"^([A-Za-z0-9_-]+?)_events\.log$")      # <device>_events.log (live)


def load_diary(data_dir):
    """All diary lines (from adb pulls and live streaming), merged, sorted by time.
    Columns: wall_ms, elapsed_ns (the sensor clock), boot, event, detail, device."""
    lines = {}                                        # line -> device (None if the file name doesn't say)
    for path in (data_dir / "events").glob("*.log"):
        m = DIARY_NAME.match(path.name)
        device = m.group(1) if m else None
        for line in path.read_text(errors="replace").splitlines():
            if line.count(",") >= 4 and lines.get(line) is None:
                lines[line] = device                  # the same line from two files is kept once
    rows = []
    for line, device in lines.items():
        wall, elapsed, boot, event, detail = line.split(",", 4)
        try:
            rows.append((int(wall), int(elapsed), int(boot), event, detail, device))
        except ValueError:
            continue                                  # a half-written line, skip it
    diary = pd.DataFrame(rows, columns=["wall_ms", "elapsed_ns", "boot", "event", "detail", "device"])
    return diary.sort_values("wall_ms", kind="stable").reset_index(drop=True)


def explain_gap(diary, start_ms, end_ms, reboot):
    """Returns (reason, planned). planned = True means it was not data loss."""
    if diary.empty:
        return "unknown (no diary)", False
    margin = 5_000                                    # diary and data clocks can differ slightly
    during = diary[(diary["wall_ms"] >= start_ms - margin) & (diary["wall_ms"] <= end_ms + margin)]
    user_stop = (during["event"] == "SERVICE_STOP") & during["detail"].str.contains("user_requested=true")
    if user_stop.any():
        return "stopped by user", True
    if reboot:
        before = diary[diary["wall_ms"] <= start_ms + margin]["detail"]
        levels = before.str.extract(r"battery=(\d+)")[0].dropna()
        if len(levels) and int(levels.iloc[-1]) <= 5:
            return "battery ran out", False
        return "watch rebooted", False
    if (during["event"] == "SERVICE_START").any():
        return "app restarted (reinstall or crash)", False
    if (during["event"] == "SERVICE_STOP").any():
        return "stopped by the system", False
    return "unknown", False


# ---------- step 3: find gaps ----------

def find_gaps(df, diary):
    rows = []
    for (device, code), g in df.groupby(["device", "code"]):
        name, _, period_ms = SENSORS.get(code, (f"sensor{code}", [], None))
        if period_ms is None:
            continue                          # on-change sensors have no regular rhythm
        g = g.sort_values(["wall_ms", "t_ns"])
        new_boot = g["boot"].ne(g["boot"].shift()).to_numpy()
        # Within one boot use the precise sensor clock; across a reboot only wall time works
        dt = np.where(new_boot, g["wall_ms"].diff().to_numpy(), g["t_ns"].diff().to_numpy() / 1e6)
        for i in np.where(dt > GAP_FACTOR * period_ms)[0]:
            reason, planned = explain_gap(diary, int(g["wall_ms"].iloc[i - 1]),
                                          int(g["wall_ms"].iloc[i]), bool(new_boot[i]))
            rows.append(dict(device=device, sensor=name,
                             gap_start=g["local_time"].iloc[i - 1],
                             gap_end=g["local_time"].iloc[i],
                             gap_seconds=round(float(dt[i]) / 1000, 3),
                             reboot=bool(new_boot[i]),
                             reason=reason, planned=planned))
    return pd.DataFrame(rows, columns=["device", "sensor", "gap_start", "gap_end",
                                       "gap_seconds", "reboot", "reason", "planned"])


def find_off_wrist(df):
    """When each watch was taken off. (Phones have no wrist sensor.)"""
    rows = []
    for device, ob in df[df["code"] == 5].sort_values("wall_ms").groupby("device"):
        off_since = None
        for _, r in ob.iterrows():
            on = r["x"] > 0.5
            if not on and off_since is None:
                off_since = r["local_time"]
            elif on and off_since is not None:
                rows.append(dict(device=device, off_from=off_since, back_on=r["local_time"],
                                 minutes=round((r["local_time"] - off_since).total_seconds() / 60, 1)))
                off_since = None
        if off_since is not None:
            rows.append(dict(device=device, off_from=off_since, back_on=None, minutes=None))
    return pd.DataFrame(rows, columns=["device", "off_from", "back_on", "minutes"])


def device_kinds(diary, devices):
    """watch or phone, for every device. The phone app writes kind=phone when it starts;
    the watch app doesn't write a kind, so anything else is a watch."""
    kinds = {d: "watch" for d in devices}
    if len(diary):
        for r in diary[diary["event"] == "SERVICE_START"].itertuples(index=False):
            kv = dict(KEY_VALUE.findall(r.detail))
            device = kv.get("device") or r.device
            if device in kinds and kv.get("kind"):
                kinds[device] = kv["kind"]
    return kinds


def placement_of(kv):
    """Where the device was worn: "left_wrist" for a watch, "front_pocket", "hand"… for a phone."""
    if kv.get("placement"):
        return kv["placement"]
    return f"{kv['wrist']}_wrist" if kv.get("wrist") else ""


# ---------- step 4: activity labels ----------

KEY_VALUE = re.compile(r"(\w+)=(\S+)")       # "id=12 activity=walking" -> {"id": "12", "activity": "walking"}
LABEL_COLUMNS = ["device", "label_id", "participant", "placement", "activity", "status", "end_reason",
                 "start_wall_ms", "start_boot", "start_ns", "end_wall_ms", "end_boot", "end_ns"]


def find_labels(diary):
    """Pairs LABEL_START with its LABEL_END (and LABEL_DISCARD) from the diary.
    status: kept, discarded, or running (no LABEL_END yet)."""
    ev = diary[diary["event"].isin(["LABEL_START", "LABEL_END", "LABEL_DISCARD"])] if len(diary) else diary
    rows, open_labels = [], {}
    for r in ev.itertuples(index=False):
        kv = dict(KEY_VALUE.findall(r.detail))
        if "id" not in kv:
            continue
        key = (r.device, kv["id"])
        if r.event == "LABEL_START":
            row = dict(device=r.device, label_id=int(kv["id"]), participant=kv.get("participant", "unknown"),
                       placement=placement_of(kv), activity=kv.get("activity", "unknown"),
                       status="running", end_reason=None,
                       start_wall_ms=r.wall_ms, start_boot=r.boot, start_ns=r.elapsed_ns,
                       end_wall_ms=None, end_boot=None, end_ns=None)
            open_labels[key] = row
            rows.append(row)
        elif r.event == "LABEL_END" and key in open_labels:
            row = open_labels.pop(key)
            row.update(status="kept", end_reason=kv.get("reason", "user"),
                       end_wall_ms=r.wall_ms, end_boot=r.boot, end_ns=r.elapsed_ns)
        elif r.event == "LABEL_DISCARD":
            # the most recent finished label with this number (numbers restart after an uninstall)
            for row in reversed(rows):
                if (row["device"], str(row["label_id"])) == key and row["status"] == "kept":
                    row["status"] = "discarded"
                    break
    labels = pd.DataFrame(rows, columns=LABEL_COLUMNS)
    for c in ("label_id", "start_wall_ms", "start_boot", "start_ns", "end_wall_ms", "end_boot", "end_ns"):
        labels[c] = labels[c].astype("Int64")          # whole numbers; nanoseconds must stay exact
    return labels


def label_mask(df, lab, trim_s):
    """True for the readings that belong to one label (without its trimmed edges)."""
    trim_ns, trim_ms = int(trim_s * 1e9), int(trim_s * 1000)
    mask = np.ones(len(df), dtype=bool)
    if pd.notna(lab["device"]):                       # empty = diary without a watch name: any watch
        mask &= (df["device"] == lab["device"]).to_numpy()
    running = lab["status"] == "running"
    if running or lab["end_boot"] == lab["start_boot"]:
        # Same boot: the precise sensor clock, to the nanosecond
        same = (df["boot"] == lab["start_boot"]).to_numpy() & (df["t_ns"] >= lab["start_ns"] + trim_ns).to_numpy()
        if not running:
            same &= (df["t_ns"] < lab["end_ns"] - trim_ns).to_numpy()
        else:
            # still running and the watch restarted since: later boots count by real time
            same |= (df["boot"] != lab["start_boot"]).to_numpy() & \
                    (df["wall_ms"] >= lab["start_wall_ms"] + trim_ms).to_numpy()
        return mask & same
    # The watch restarted during the activity: only real time can bridge the two boots
    return mask & (df["wall_ms"] >= lab["start_wall_ms"] + trim_ms).to_numpy() \
                & (df["wall_ms"] < lab["end_wall_ms"] - trim_ms).to_numpy()


def apply_labels(df, labels, trim_s):
    """Adds activity, label_id, participant and placement to every reading. Empty = no activity labeled."""
    activity = np.full(len(df), "", dtype=object)
    label_id = np.full(len(df), -1, dtype=np.int64)
    participant = np.full(len(df), "", dtype=object)
    placement = np.full(len(df), "", dtype=object)
    for _, lab in labels.iterrows():
        if lab["status"] == "discarded":
            continue                                  # a mistake: its readings stay unlabeled
        m = label_mask(df, lab, trim_s)
        activity[m], label_id[m], participant[m] = lab["activity"], lab["label_id"], lab["participant"]
        placement[m] = lab["placement"]
    df["activity"] = activity
    df["label_id"] = pd.Series(label_id, index=df.index).where(label_id >= 0).astype("Int64")   # empty when unlabeled
    df["participant"] = participant
    df["placement"] = placement
    return df


def label_quality(df, labels, tz, trim_s, kinds):
    """One row per label for reports/labels.csv: times, duration and whether the data is complete."""
    acc = df[df["code"] == 1]
    off = df[df["code"] == 5].sort_values("wall_ms")
    rate = {}                                             # measured readings per second, per device
    for device, a in acc.groupby("device"):
        dts = a.sort_values(["boot", "t_ns"]).groupby("boot")["t_ns"].diff().dropna()
        dts = dts[dts < GAP_FACTOR * 20e6]
        rate[device] = 1e9 / dts.median() if len(dts) else 50.0
    newest_ms = int(df["wall_ms"].max()) if len(df) else None

    rows = []
    for _, lab in labels.iterrows():
        end_ms = lab["end_wall_ms"] if lab["status"] != "running" else newest_ms
        duration = max(0.0, (end_ms - lab["start_wall_ms"]) / 1000) if end_ms is not None else 0.0
        edges = 1 if lab["status"] == "running" else 2  # a running activity has no end edge yet
        used = max(0.0, duration - edges * trim_s)       # what's left after trimming the edges
        readings = int(label_mask(acc, lab, trim_s).sum()) if lab["status"] != "discarded" else 0
        hz = rate.get(lab["device"], np.median(list(rate.values())) if rate else 50.0)
        coverage = round(100 * readings / (used * hz), 1) if used > 0 and lab["status"] != "discarded" else None

        # off the wrist at any moment during the activity?
        o = off if pd.isna(lab["device"]) else off[off["device"] == lab["device"]]
        before = o[o["wall_ms"] <= lab["start_wall_ms"]]
        during = o[(o["wall_ms"] > lab["start_wall_ms"]) & (o["wall_ms"] < (end_ms or lab["start_wall_ms"]))]
        off_wrist = bool((len(before) and before["x"].iloc[-1] < 0.5) or (during["x"] < 0.5).any())

        start = pd.Timestamp(lab["start_wall_ms"], unit="ms", tz="UTC").tz_convert(tz)
        end = pd.Timestamp(end_ms, unit="ms", tz="UTC").tz_convert(tz) if end_ms is not None else None
        note = []
        if lab["status"] == "running":
            note.append("still running")
        if used <= 0 and lab["status"] != "discarded":
            note.append(f"shorter than {2 * trim_s:g} s: no readings kept")
        elif coverage is not None and coverage < 95:
            note.append("data missing during this activity (see gaps)")
        if off_wrist:
            note.append("watch was off the wrist")
        if lab["status"] == "kept" and lab["start_boot"] != lab["end_boot"]:
            note.append("watch restarted during this activity")
        rows.append(dict(
            day=start.strftime("%Y-%m-%d"), device=lab["device"],
            device_kind=kinds.get(lab["device"], "watch") if pd.notna(lab["device"]) else "watch",
            label_id=lab["label_id"], participant=lab["participant"], placement=lab["placement"],
            activity=lab["activity"],
            status=lab["status"], start=start, end=end, duration_s=round(duration, 1),
            readings_kept=readings, coverage_pct=coverage, off_wrist=off_wrist,
            end_reason=lab["end_reason"], note="; ".join(note)))
    return pd.DataFrame(rows, columns=["day", "device", "device_kind", "label_id", "participant", "placement", "activity",
                                       "status", "start", "end", "duration_s", "readings_kept",
                                       "coverage_pct", "off_wrist", "end_reason", "note"])


def summary_row(day, device, kind, name, period_ms, s, gaps):
    """One line of daily_summary.csv: one sensor of one device on one day."""
    row = dict(day=day, device=device, device_kind=kind, sensor=name, readings=len(s),
               first=s["local_time"].iloc[0].strftime("%H:%M:%S"),
               last=s["local_time"].iloc[-1].strftime("%H:%M:%S"),
               labeled_pct=round(100 * (s["activity"] != "").mean(), 1))
    if period_ms is not None:
        dts = s.groupby("boot")["t_ns"].diff().dropna() / 1e6
        normal = dts[dts <= GAP_FACTOR * period_ms]
        row["measured_hz"] = round(1000 / normal.mean(), 2) if len(normal) else None
        day_gaps = gaps[(gaps["sensor"] == name) & (gaps["device"] == device) &
                        (gaps["gap_start"].astype(str).str[:10] == day)] if len(gaps) else gaps
        lost = day_gaps[~day_gaps["planned"].astype(bool)] if len(day_gaps) else day_gaps
        row["gaps"] = len(lost)                        # planned stops are not counted as gaps
        row["gap_minutes"] = round(lost["gap_seconds"].sum() / 60, 1) if len(lost) else 0.0
    return row


# ---------- main ----------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="~/HAR_Recorder/data")
    parser.add_argument("--tz", default=local_timezone(), help="time zone, e.g. America/Los_Angeles")
    parser.add_argument("--trim", type=float, default=DEFAULT_TRIM_S,
                        help="seconds to cut from the start and end of every activity (0 = keep all)")
    args = parser.parse_args()

    data = Path(args.data).expanduser()
    reports = data / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    problems = []

    print("Reading files...")
    df = load_all(data / "raw", problems)
    if df.empty:
        print("No data found in", data / "raw")
        return

    before = len(df)
    df = df.drop_duplicates(["device", "boot", "code", "t_ns"]).reset_index(drop=True)
    if len(df) < before:
        problems.append(f"DUPLICATES: removed {before - len(df)} repeated readings")

    df["local_time"] = pd.to_datetime(df["wall_ms"], unit="ms", utc=True).dt.tz_convert(args.tz)
    df["day"] = df["local_time"].dt.strftime("%Y-%m-%d")

    diary = load_diary(data)
    kinds = device_kinds(diary, df["device"].unique())
    df["device_kind"] = df["device"].map(kinds)
    gaps = find_gaps(df, diary)
    gaps.to_csv(reports / "gaps.csv", index=False)
    off_wrist = find_off_wrist(df)
    off_wrist.to_csv(reports / "off_wrist.csv", index=False)

    labels = find_labels(diary)
    df = apply_labels(df, labels, args.trim)
    label_report = label_quality(df, labels, args.tz, args.trim, kinds)
    label_report.to_csv(reports / "labels.csv", index=False)

    print("Writing tables...")
    summary = []
    for (day, code), s in df.groupby(["day", "code"]):
        name, value_cols, period_ms = SENSORS.get(code, (f"sensor{code}", ["x", "y", "z"], None))
        s = s.sort_values(["device", "wall_ms", "t_ns"])

        table = pd.DataFrame({"local_time": s["local_time"], "t_ns": s["t_ns"]})
        for col, src in zip(value_cols, ["x", "y", "z"]):
            table[col] = s[src].to_numpy()
        table["boot"] = s["boot"].to_numpy()
        table["file"] = s["seq"].to_numpy()
        table["device"] = s["device"].to_numpy()
        table["device_kind"] = s["device_kind"].to_numpy()
        table["activity"] = s["activity"].to_numpy()
        table["label_id"] = s["label_id"].to_numpy()
        table["participant"] = s["participant"].to_numpy()
        table["placement"] = s["placement"].to_numpy()

        out_dir = data / "processed" / day
        out_dir.mkdir(parents=True, exist_ok=True)
        table.to_csv(out_dir / f"{name}.csv", index=False)

        for device, sd in s.groupby("device"):         # the summary counts each device separately
            summary.append(summary_row(day, device, kinds[device], name, period_ms, sd, gaps))

    summary = pd.DataFrame(summary)
    if "gaps" in summary:
        summary["gaps"] = summary["gaps"].astype("Int64")
    summary.to_csv(reports / "daily_summary.csv", index=False)
    (reports / "problems.txt").write_text("\n".join(problems) + "\n" if problems else "No problems found\n")

    pd.set_option("display.width", 200)
    print("\n=== Summary ===")
    print(summary.to_string(index=False))
    acc_gaps = gaps[gaps["sensor"] == "accelerometer"]
    if len(acc_gaps):
        print("\n=== Gaps (accelerometer; other sensors match) ===")
        for _, g in acc_gaps.iterrows():
            print(f"  {kinds.get(g['device'], 'watch'):<5} {g['device']}", end="")
            minutes = g["gap_seconds"] / 60
            length = f"{minutes:8.1f} min" if minutes >= 1 else f"{g['gap_seconds']:8.1f} s  "
            flag = "  (planned)" if g["planned"] else ""
            print(f"  {g['gap_start']:%Y-%m-%d %H:%M:%S} → {g['gap_end']:%m-%d %H:%M:%S}"
                  f"  {length}  {g['reason']}{flag}")
    else:
        print("\nNo gaps")
    print("(full list: reports/gaps.csv)")

    if len(label_report):
        print(f"\n=== Activities (edges trimmed: {args.trim:g} s each side) ===")
        for _, l in label_report.iterrows():
            cov = f"{l['coverage_pct']:5.1f}% data" if pd.notna(l["coverage_pct"]) else "          "
            print(f"  {l['start']:%Y-%m-%d %H:%M:%S}  {l['device_kind']:<5} {l['participant']:>4}  {l['activity']:<16}"
                  f" {l['duration_s']:7.1f} s  {l['status']:<9}  {cov}  {l['note']}")
        kept = label_report[label_report["status"] != "discarded"]
        if len(kept):
            totals = kept.groupby(["participant", "device_kind", "activity"])["duration_s"].sum().div(60).round(1)
            print("\n  Minutes per participant, device and activity:")
            for (p, k, a), minutes in totals.items():
                print(f"    {p:>4}  {k:<5}  {a:<16} {minutes:6.1f} min")
    else:
        print("\nNo activities labeled yet (tap 'Start activity' on the watch)")
    print("(full list: reports/labels.csv)")
    if len(off_wrist):
        print("\nOff wrist:")
        print(off_wrist.to_string(index=False))
    print("\nProblems:" if problems else "\nNo problems found")
    for p in problems:
        print("  " + p)
    print(f"\nTables in: {data / 'processed'}")


if __name__ == "__main__":
    main()