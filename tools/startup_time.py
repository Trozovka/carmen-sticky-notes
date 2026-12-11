"""Measures how fast the built program opens. Windows only.

    python tools\\startup_time.py "<path to the exe>" [runs]

Time is taken from the start of the process to its first window on the screen.
The program runs with a temporary LOCALAPPDATA holding made-up notes, so the
user's own notes are never read. Only the copy started here is stopped again.
"""
import ctypes
import ctypes.wintypes as wt
import json
import os
import statistics
import subprocess
import sys
import tempfile
import time

u = ctypes.windll.user32
k = ctypes.windll.kernel32
ENUM = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)


class PROCESSENTRY32(ctypes.Structure):
    _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("th32ProcessID", wt.DWORD),
                ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)), ("th32ModuleID", wt.DWORD),
                ("cntThreads", wt.DWORD), ("th32ParentProcessID", wt.DWORD), ("pcPriClassBase", ctypes.c_long),
                ("dwFlags", wt.DWORD), ("szExeFile", ctypes.c_char * 260)]


def family(pid):
    """The process and the processes it started (a one-file exe starts itself a second time)."""
    k.CreateToolhelp32Snapshot.restype = wt.HANDLE
    snap = k.CreateToolhelp32Snapshot(2, 0)
    entry = PROCESSENTRY32()
    entry.dwSize = ctypes.sizeof(entry)
    parents = {}
    ok = k.Process32First(wt.HANDLE(snap), ctypes.byref(entry))
    while ok:
        parents[entry.th32ProcessID] = entry.th32ParentProcessID
        ok = k.Process32Next(wt.HANDLE(snap), ctypes.byref(entry))
    k.CloseHandle(wt.HANDLE(snap))
    found = {pid}
    grew = True
    while grew:
        grew = False
        for child, parent in parents.items():
            if parent in found and child not in found:
                found.add(child)
                grew = True
    return found


def first_window(pids):
    hit = []

    def each(hwnd, _):
        owner = wt.DWORD()
        u.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value in pids and u.IsWindowVisible(hwnd):
            rect = wt.RECT()
            u.GetWindowRect(hwnd, ctypes.byref(rect))
            if rect.right - rect.left > 40 and rect.bottom - rect.top > 40:
                hit.append(hwnd)
                return False
        return True

    u.EnumWindows(ENUM(each), 0)
    return bool(hit)


def made_up_notes(count=30):
    now = time.time()
    notes = []
    for i in range(count):
        notes.append({
            "id": f"timing-{i}", "html": f"<p>Note {i}: pilot on board 06{i:02d}</p><p>Two tugs, starboard side.</p>",
            "color": ["yellow", "green", "pink", "purple", "blue", "gray", "charcoal"][i % 7],
            "x": 80 + 12 * i, "y": 80 + 8 * i, "width": 300, "height": 240, "font_size": 14, "font_v": 2,
            "always_on_top": False, "updated_at": now - 3600 * i,
        })
    return {"notes": notes, "last_active_id": "timing-0", "settings": {}}


def show_steps(path, began):
    """Prints the steps the program wrote down itself (2.1.0 and later), in ms after the start."""
    if not os.path.isfile(path):
        return
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            stamp, _, step = line.strip().partition(" ")
            print(f"      {(float(stamp) - began) * 1000:6.0f} ms  {step}")
    os.remove(path)


def one_run(exe, env, limit=60.0):
    start = time.perf_counter()
    proc = subprocess.Popen([exe], env=env)
    seen = None
    while time.perf_counter() - start < limit:
        pids = family(proc.pid) if os.path.getsize(exe) > 20_000_000 else {proc.pid}
        if first_window(pids):
            seen = time.perf_counter() - start
            break
        time.sleep(0.002)
    return proc, seen


def stop(proc):
    subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
    time.sleep(0.8)


def main():
    exe = os.path.abspath(sys.argv[1])
    runs = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    root = tempfile.mkdtemp(prefix="mn-timing-")
    os.makedirs(os.path.join(root, "Carmen Sticky Notes"))
    with open(os.path.join(root, "Carmen Sticky Notes", "notes_data.json"), "w", encoding="utf-8") as fh:
        json.dump(made_up_notes(), fh)
    steps = os.path.join(root, "steps.txt")
    env = dict(os.environ, LOCALAPPDATA=root, CARMEN_STICKY_NOTES_TIMING=steps)
    times = []
    for i in range(runs):
        if os.path.isfile(steps):
            os.remove(steps)  # late lines of the run before
        began = time.time()
        proc, seen = one_run(exe, env)
        print(f"run {i + 1}: {'no window' if seen is None else f'{seen * 1000:.0f} ms'}", flush=True)
        if seen is not None:
            times.append(seen)
        if i in (0, runs - 1):
            time.sleep(1.0)
            show_steps(steps, began)
        if i == runs - 1 and seen is not None:
            # A second start while the first copy runs: how long until it has handed over and left.
            time.sleep(1.5)
            if os.path.isfile(steps):
                os.remove(steps)
            again = time.perf_counter()
            began = time.time()
            second = subprocess.Popen([exe], env=env)
            try:
                second.wait(timeout=30)
                print(f"second start, handed over and left: {(time.perf_counter() - again) * 1000:.0f} ms")
                show_steps(steps, began)
            except subprocess.TimeoutExpired:
                print("second start did not leave (a second copy is running)")
                stop(second)
        stop(proc)
    if times:
        print(f"first run: {times[0] * 1000:.0f} ms")
    if len(times) > 1:
        rest = times[1:]
        print(f"later runs: median {statistics.median(rest) * 1000:.0f} ms, "
              f"best {min(rest) * 1000:.0f} ms, worst {max(rest) * 1000:.0f} ms")


if __name__ == "__main__":
    main()
