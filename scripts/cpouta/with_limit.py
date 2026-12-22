"""with_limit.py LIMIT_MIN COMMAND — run COMMAND (a bash string) with a hard wall-clock limit (per-job watchdog).
The command runs in its own process group; at the limit the whole group gets SIGTERM, then SIGKILL 30 s later,
and the exit status is 124 (as GNU timeout). Otherwise returns the command's own exit status. Stdlib only."""
import os, signal, subprocess, sys, time

limit_s = float(sys.argv[1]) * 60
p = subprocess.Popen(["bash", "-c", sys.argv[2]], start_new_session=True)
try:
    sys.exit(p.wait(timeout=limit_s))
except subprocess.TimeoutExpired:
    print(f"{time.strftime('%H:%M:%S')} with_limit: job exceeded {sys.argv[1]} min -> SIGTERM", flush=True)
    os.killpg(p.pid, signal.SIGTERM)
    try:
        p.wait(timeout=30)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL); p.wait()
    sys.exit(124)
