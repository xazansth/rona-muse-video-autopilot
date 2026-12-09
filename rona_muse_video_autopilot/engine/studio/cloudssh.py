# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""How the PC talks to a rented Cloud render box (studio/cloud.py): one ctl command at a time + resumable file transfers.

  Ssh(host, port, run)      the real box: OpenSSH's own ssh / sftp (Windows 10+ and macOS ship them - no paramiko). Every call:
                            -F none (never the member's own ssh config: no agent / env / other keys reach the box)
                            -i <per-run key> -o IdentitiesOnly=yes -o UserKnownHostsFile=<per-run known_hosts>
                            -o StrictHostKeyChecking=yes (the box's host key is one WE made for this run and handed to the box in its
                            create call: a man in the middle cannot answer for it) -o BatchMode=yes -o ServerAliveInterval=15
                            -o ConnectTimeout=20. Transfers: `sftp -b` with `put -a` / `get -a` for a file already partly there (byte-
                            wise resume - an interrupted upload never starts again from 0), two sftp sessions at once.
  LocalTransport(work)      the fake provider's box (a local folder): the same API, the same box agent, file copies with the same
                            resume rule - and the faults a test planted (a dropped transfer, a full disk, a corrupted download).
Both: ctl(cmd, data) -> dict (ONE json line from `ronabox.py ctl`), put([(local, sha)], partial) -> bytes sent,
get(remote, local) -> bytes received, share() -> the box's real CPU share (SHARE_SH's key=value lines - read on any image, the
published one too), part_workers(work) -> each rendered part's Chrome workers and its start on the box (workers_sh's lines).
Raise TransportError.

THE KEYS of a run (keypair()): a fresh ed25519 client key AND host key made with `cryptography` for each run, in
%LOCALAPPDATA%\\rona\\cloud\\runs\\<run>\\ (macOS ~/Library/Application Support/rona/cloud, Linux ~/.local/share/rona/cloud) - NOT in the
tool folder: it may sit in OneDrive, and the add-on / bug-report zips must never catch a key. Owner-only (icacls on Windows: OpenSSH
refuses a key file others can read), deleted when the run ends (forget()). No key of the member's provider account is ever touched
(never RunPod's PUT /account/ssh-keys). Every child gets cloudkeys.child_env(): no provider key in its environment."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import base64, json, os, re, shutil, subprocess, sys, tempfile, threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RONABOX = os.path.join(ROOT, "cloudbox", "ronabox.py")
REMOTE_AGENT = "/opt/ronabox/ronabox.py"

# THE BOX'S REAL CPU SHARE, read over ssh (studio/cloud.py Run.read_share - 2026-11-28): the reads of tools/cloud_cpu_probe.py's
# SHARE_CMD, which gave the right figures on two real GPU pods (2026-11-23), so it works with the PUBLISHED image too (its agent
# reports none of it). key=value lines (cloud.parse_share); every read fails soft (2>/dev/null: an empty value). /proc/1/environ
# holds the box's keys (the pod-scoped RUNPOD_API_KEY, the run's host key): ONLY its RUNPOD_CPU_COUNT entry's DIGITS ever leave the
# box - the cut is made ON the box, nothing else of that file is printed. Sent on stdin to `sh -s` (no quoting through Windows'
# command line; bytes - never a CR the box's sh would read)
SHARE_SH = "\n".join([
    "echo nproc=$(nproc 2>/dev/null)",
    "echo affinity=$(python3 -c 'import os; print(len(os.sched_getaffinity(0)))' 2>/dev/null)",
    "echo cpu.max=$(cat /sys/fs/cgroup/cpu.max 2>/dev/null)",
    "echo cfs_quota_us=$(cat /sys/fs/cgroup/cpu/cpu.cfs_quota_us /sys/fs/cgroup/cpu,cpuacct/cpu.cfs_quota_us 2>/dev/null | head -n 1)",
    "echo cfs_period_us=$(cat /sys/fs/cgroup/cpu/cpu.cfs_period_us /sys/fs/cgroup/cpu,cpuacct/cpu.cfs_period_us 2>/dev/null | head -n 1)",
    "echo runpod_cpu_count=$(tr '\\0' '\\n' < /proc/1/environ 2>/dev/null | sed -n 's/^RUNPOD_CPU_COUNT=\\([0-9][0-9]*\\)$/\\1/p' | head -n 1)",
    "echo memory.max=$(cat /sys/fs/cgroup/memory.max /sys/fs/cgroup/memory/memory.limit_in_bytes 2>/dev/null | head -n 1)",
    "echo cpu_model=$(grep -m 1 'model name' /proc/cpuinfo 2>/dev/null | cut -d: -f2-)", ""])
_WORK_RE = re.compile(r"/[A-Za-z0-9_./-]{0,200}")


def workers_sh(work="/work"):
    """the Chrome workers each part REALLY rendered with on the box (studio/cloud.py Run.read_workers - the learned speed): the last
    '--- render part K <--gpu|cpu> workers N' line of each part's render.log (the published image writes it) + that part's done.json
    sha -> 'W <sha> <that line>' lines; and when that render started on the box (its job.json "started", the box's own clock - the
    published image writes it at the render's start, the release check read it on its pod) -> 'S <sha> <seconds>' lines (only its
    digits leave the box). work: the box's WORK (its hello) - only a plain path, else /work"""
    w = work if isinstance(work, str) and _WORK_RE.fullmatch(work) and ".." not in work else "/work"
    return "\n".join([
        f"for d in {w.rstrip('/')}/parts/*/; do",
        "  l=$(grep -h '^--- render part ' ${d}render.log 2>/dev/null | tail -n 1)",
        "  s=$(grep -o '\"sha\": *\"[0-9a-f]*\"' ${d}done.json 2>/dev/null | head -n 1 | grep -o '[0-9a-f]\\{64\\}')",
        "  t=$(grep -o '\"started\": *[0-9][0-9.]*' ${d}job.json 2>/dev/null | head -n 1 | grep -o '[0-9][0-9.]*$')",
        "  [ -n \"$l\" ] && echo \"W $s $l\"",
        "  [ -n \"$l\" ] && [ -n \"$s\" ] && [ -n \"$t\" ] && echo \"S $s $t\"",
        "done", "exit 0", ""])


class TransportError(RuntimeError):
    pass


def home():
    """this PC's cloud folder (outside the tool folder - see the header); RONA_CLOUD_HOME moves it (selftests)"""
    d = os.environ.get("RONA_CLOUD_HOME")
    if not d:
        if os.name == "nt":
            d = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "rona", "cloud")
        elif sys.platform == "darwin":
            d = os.path.expanduser("~/Library/Application Support/rona/cloud")
        else:
            d = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "rona", "cloud")
    os.makedirs(d, exist_ok=True)
    return d


def run_dir(runid):
    return os.path.join(home(), "runs", runid)


def _owner_only(path):
    if os.name == "nt":
        user = os.environ.get("USERNAME") or ""
        if user:
            subprocess.run(["icacls", path, "/inheritance:r", "/grant:r", f"{user}:F"], capture_output=True)
    else:
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass


def keypair(runid):
    """the run's client key + host key (made once per run, kept while the run lives so a resume can reconnect) ->
    {"auth_b64": the client's public key line, base64, "host_b64": the host's PRIVATE key for the box, base64,
     "host_pub": the host's public key line (pinned in known_hosts once the box's address is known)}"""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    d = run_dir(runid)
    os.makedirs(d, exist_ok=True)
    cli, host = os.path.join(d, "id_ed25519"), os.path.join(d, "host_ed25519")
    for path in (cli, host):
        if not os.path.isfile(path):
            k = Ed25519PrivateKey.generate()
            priv = k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.OpenSSH, serialization.NoEncryption())
            pub = k.public_key().public_bytes(serialization.Encoding.OpenSSH, serialization.PublicFormat.OpenSSH)
            with open(path, "wb") as f:
                f.write(priv)
            _owner_only(path)
            with open(path + ".pub", "wb") as f:
                f.write(pub + f" ronacloud-{runid}\n".encode())
    host_priv = open(host, "rb").read()
    return {"auth_b64": base64.b64encode(open(cli + ".pub", "rb").read().strip()).decode(),
            "host_b64": base64.b64encode(host_priv).decode(), "host_pub": open(host + ".pub", encoding="utf-8").read().split()[:2]}


def forget(runid):
    """the run's keys go (the run is over: no box can use them any more)"""
    shutil.rmtree(run_dir(runid), ignore_errors=True)


def _exe(name):
    """Windows' own OpenSSH first (C:\\Windows\\System32\\OpenSSH - not Git's, whose ssh reads a different home), else PATH"""
    if os.name == "nt":
        p = os.path.join(os.environ.get("SystemRoot") or r"C:\Windows", "System32", "OpenSSH", f"{name}.exe")
        if os.path.isfile(p):
            return p
    return shutil.which(name)


def tools_found():
    """(ok, missing names) - ssh and sftp, needed for a real box (Windows: Settings -> Optional features -> OpenSSH Client)"""
    miss = [n for n in ("ssh", "sftp") if not _exe(n)]
    return not miss, miss


def _parse(out):
    for line in reversed((out or "").strip().splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                return json.loads(line)
            except ValueError:
                break
    raise TransportError("the box answered nothing readable")


def _cfg_path(p):
    """a path as ONE ssh_config value (2026-11-18, bug mwmhvm03): ssh reads UserKnownHostsFile as a space-separated LIST of files,
    so the Mac cloud folder ~/Library/Application Support/... (or a Windows user name with a space) became two files, the pinned
    known_hosts was never read, and every box failed 'Host key verification failed' (rented, deleted, the run stopped). Double
    quotes keep it one file (OpenSSH 9.5 Windows + 10.2 checked with ssh -G); '%' is a token there, so it is doubled."""
    if '"' in p:
        raise TransportError(f"the cloud folder's path holds a double quote ssh cannot read: {p}")
    return '"' + p.replace("%", "%%") + '"'


class Ssh:
    def __init__(self, host, port, runid):
        self.host, self.port, self.runid = str(host), int(port), runid
        self.dir = run_dir(runid)
        self.key = os.path.join(self.dir, "id_ed25519")
        self.kh = os.path.join(self.dir, "known_hosts")
        pub = open(os.path.join(self.dir, "host_ed25519.pub"), encoding="utf-8").read().split()[:2]
        host_id = self.host if self.port == 22 else f"[{self.host}]:{self.port}"
        with open(self.kh, "w", encoding="utf-8") as f:         # the box's host key is pinned BEFORE the first connection
            f.write(f"{host_id} {pub[0]} {pub[1]}\n")
        self.sent = 0

    def _opts(self):
        # -F none: NEVER the member's own ~/.ssh/config or the system ssh_config - a developer's 'Host *' with ForwardAgent yes /
        # SendEnv / SetEnv / extra IdentityFile / forwardings would reach a box on a stranger's machine (Vast: the host has root
        # there and controls that sshd, so the box's own 'AllowAgentForwarding no' protects nothing): their agent could log in to
        # GitHub as them, their other public keys could name them. The explicit -o's below hold even if -F none were dropped.
        return ["-F", "none", "-i", self.key, "-o", "IdentitiesOnly=yes", "-o", "IdentityAgent=none", "-o", "ForwardAgent=no",
                "-o", "ForwardX11=no", "-o", "ClearAllForwardings=yes", "-o", "PermitLocalCommand=no",
                "-o", f"UserKnownHostsFile={_cfg_path(self.kh)}", "-o", "GlobalKnownHostsFile=none",
                "-o", "StrictHostKeyChecking=yes", "-o", "BatchMode=yes", "-o", "ServerAliveInterval=15", "-o", "ServerAliveCountMax=4",
                "-o", "ConnectTimeout=20", "-o", "LogLevel=ERROR"]

    def argv_ctl(self, cmd):
        return [_exe("ssh"), *self._opts(), "-p", str(self.port), f"root@{self.host}", "python3", "-I", REMOTE_AGENT, "ctl", cmd]

    def ctl(self, cmd, data=None, timeout=120):
        from studio import cloudkeys
        try:
            r = subprocess.run(self.argv_ctl(cmd), input=json.dumps(data or {}), capture_output=True, text=True, timeout=timeout,
                               env=cloudkeys.child_env())
        except (OSError, subprocess.SubprocessError) as e:
            raise TransportError(f"ssh: {type(e).__name__}") from None
        if r.returncode != 0:
            raise TransportError(f"ssh exit {r.returncode}: {cloudkeys.scrub((r.stderr or '').strip()[-200:])}")
        return _parse(r.stdout)

    def argv_sh(self):
        return [_exe("ssh"), *self._opts(), "-p", str(self.port), f"root@{self.host}", "sh", "-s"]

    def sh(self, script, timeout=60, limit=1 << 16):
        """one FIXED POSIX sh script of this module on the box (`sh -s`, the script on stdin as bytes) -> its stdout as text (at most
        `limit` characters). Raises TransportError - every caller fails soft (a nicety: never a reason to end a paid run)"""
        from studio import cloudkeys
        try:
            r = subprocess.run(self.argv_sh(), input=script.encode("utf-8"), capture_output=True, timeout=timeout,
                               env=cloudkeys.child_env())
        except (OSError, subprocess.SubprocessError) as e:
            raise TransportError(f"ssh: {type(e).__name__}") from None
        out = (r.stdout or b"").decode("utf-8", "replace")
        if r.returncode != 0 and not out.strip():
            raise TransportError(f"ssh exit {r.returncode}: {cloudkeys.scrub((r.stderr or b'').decode('utf-8', 'replace').strip()[-200:])}")
        return out[:limit]

    def share(self, timeout=60):
        """the box's real CPU share as SHARE_SH prints it (key=value lines)"""
        return self.sh(SHARE_SH, timeout)

    def part_workers(self, work="/work", timeout=60):
        """each rendered part's Chrome workers as workers_sh prints them ('W <sha> --- render part K ... workers N' lines)"""
        return self.sh(workers_sh(work), timeout)

    def _sftp(self, lines, timeout):
        from studio import cloudkeys
        fd, batch = tempfile.mkstemp(prefix="rona_sftp_", suffix=".txt", dir=self.dir)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        try:
            r = subprocess.run([_exe("sftp"), *self._opts(), "-P", str(self.port), "-b", batch, f"root@{self.host}"],
                               capture_output=True, text=True, timeout=timeout, env=cloudkeys.child_env())
        except (OSError, subprocess.SubprocessError) as e:
            raise TransportError(f"sftp: {type(e).__name__}") from None
        finally:
            try:
                os.remove(batch)
            except OSError:
                pass
        if r.returncode != 0:
            raise TransportError(f"sftp exit {r.returncode}: {cloudkeys.scrub((r.stderr or '').strip()[-200:])}")

    @staticmethod
    def _q(p):
        return '"' + p.replace("\\", "/").replace('"', '\\"') + '"'

    def put(self, pairs, partial=None, work="/work", timeout=7200):
        """[(local file, sha)] -> <work>/blobs/.in/<sha>, two sftp sessions at once; a file partly there resumes (put -a)"""
        partial = partial or {}
        jobs = [[], []]
        total = 0
        for i, (local, sha) in enumerate(sorted(pairs, key=lambda x: -os.path.getsize(x[0]))):
            size = os.path.getsize(local)
            have = int(partial.get(sha) or 0)
            if have == size:
                continue                                    # all there already (not sealed yet): the seal checks its sha
            total += max(0, size - have)
            jobs[i % 2].append(f"put {'-a ' if 0 < have < size else ''}{self._q(local)} {self._q(f'{work}/blobs/.in/{sha}')}")
        errs = []

        def go(lines):
            try:
                if lines:
                    self._sftp(lines, timeout)
            except TransportError as e:
                errs.append(e)
        ts = [threading.Thread(target=go, args=(j,)) for j in jobs]
        [t.start() for t in ts]
        [t.join() for t in ts]
        if errs:
            raise errs[0]
        self.sent += total
        return total

    def get(self, remote, local, work="/work", timeout=3600):
        have = os.path.getsize(local) if os.path.isfile(local) else 0
        self._sftp([f"get {'-a ' if have else ''}{self._q(f'{work}/{remote}')} {self._q(local)}"], timeout)
        return os.path.getsize(local) - have


class LocalTransport:
    """the fake provider's box: the same API on a local folder (and the planted transport faults - studio/cloudprov/fake.py)"""

    def __init__(self, work):
        self.work = work
        self.sent = 0
        self.got = 0

    def _fault(self, name):
        from studio.cloudprov import fake
        return fake.fault_take(f"transport.{name}")

    def _boot_fault(self):
        from studio.cloudprov import fake
        for b in fake.registry()["boxes"].values():
            if b.get("work") == self.work:
                return b.get("boot_fault")
        return None

    def ctl(self, cmd, data=None, timeout=120):
        from studio import cloudkeys
        bf = self._boot_fault()
        if bf == "nossh":
            raise TransportError("ssh: Connection refused (fake)")
        if bf == "hostkey":
            raise TransportError("ssh exit 255: Host key verification failed. (fake)")
        if self._fault("ctl_fail"):
            raise TransportError("ssh exit 255: Connection reset (fake)")
        env = cloudkeys.child_env(dict(os.environ, WORK=self.work))
        env = {k: v for k, v in env.items() if not k.startswith("BOX_")}
        try:
            r = subprocess.run([sys.executable, "-I", RONABOX, "ctl", cmd], input=json.dumps(data or {}), capture_output=True,
                               text=True, timeout=timeout, env=env)
        except (OSError, subprocess.SubprocessError) as e:
            raise TransportError(f"ctl: {type(e).__name__}") from None
        if r.returncode != 0:
            raise TransportError(f"ctl exit {r.returncode}: {(r.stderr or '')[-200:]}")
        return _parse(r.stdout)

    def _host_read(self, *rels):
        """the first of these planted /sys or /proc files of the fake box (fake.plant_host: WORK/host/...) as its first line - ""
        when none is there (a real box's `cat ... 2>/dev/null`)"""
        for rel in rels:
            try:
                with open(os.path.join(self.work, "host", *rel.split("/")), encoding="utf-8", errors="replace") as f:
                    return (f.read().splitlines() or [""])[0].strip()
            except (OSError, ValueError):
                continue
        return ""

    def share(self, timeout=None):
        """the fake box's share as SHARE_SH would print it on a real box (key=value lines), from the files a test planted under its
        WORK/host/ (fake.plant_host - the copies cloudbox/ronabox.py reads on a fake box); RUNPOD_CPU_COUNT cut out of its
        /proc/1/environ the way the box's sed does it: ONLY that entry's digits. Its fault: transport.share_fail (ssh fails)"""
        if self._fault("share_fail"):
            raise TransportError("ssh exit 255: Connection reset (fake)")
        rcc = ""
        try:
            with open(os.path.join(self.work, "host", "proc", "1", "environ"), "rb") as f:
                for e in f.read(1 << 20).split(b"\0"):
                    m = re.fullmatch(rb"RUNPOD_CPU_COUNT=([0-9]+)", e)
                    if m:
                        rcc = m.group(1).decode("ascii")
                        break
        except (OSError, ValueError):
            pass
        cpuinfo = ""
        try:
            with open(os.path.join(self.work, "host", "proc", "cpuinfo"), encoding="utf-8", errors="replace") as f:
                m = re.search(r"(?m)^model name\s*:(.*)$", f.read())
                cpuinfo = " ".join(m.group(1).split()) if m else ""
        except OSError:
            pass
        aff = self._host_read("affinity")
        return "\n".join([f"nproc={aff}", f"affinity={aff}", f"cpu.max={' '.join(self._host_read('sys/fs/cgroup/cpu.max').split())}",
                          f"cfs_quota_us={self._host_read('sys/fs/cgroup/cpu/cpu.cfs_quota_us', 'sys/fs/cgroup/cpu,cpuacct/cpu.cfs_quota_us')}",
                          f"cfs_period_us={self._host_read('sys/fs/cgroup/cpu/cpu.cfs_period_us', 'sys/fs/cgroup/cpu,cpuacct/cpu.cfs_period_us')}",
                          f"runpod_cpu_count={rcc}",
                          f"memory.max={self._host_read('sys/fs/cgroup/memory.max', 'sys/fs/cgroup/memory/memory.limit_in_bytes')}",
                          f"cpu_model={cpuinfo}", ""])

    def part_workers(self, work=None, timeout=None):
        """the fake box's parts as workers_sh would print them: 'W <done.json sha> <the last "--- render part" line>' each, and
        'S <that sha> <its job.json "started">' when both are there"""
        if self._fault("workers_fail"):
            raise TransportError("ssh exit 255: Connection reset (fake)")
        out = []
        root = os.path.join(self.work, "parts")
        for key in sorted(os.listdir(root)) if os.path.isdir(root) else []:
            try:
                with open(os.path.join(root, key, "render.log"), encoding="utf-8", errors="replace") as f:
                    lines = [ln.rstrip("\r\n") for ln in f if ln.startswith("--- render part ")]
            except OSError:
                continue
            if not lines:
                continue
            try:
                with open(os.path.join(root, key, "done.json"), encoding="utf-8") as f:
                    sha = str((json.load(f) or {}).get("sha") or "")
            except (OSError, ValueError, AttributeError):
                sha = ""
            try:
                with open(os.path.join(root, key, "job.json"), encoding="utf-8", errors="replace") as f:
                    st = re.search(r'"started": *([0-9][0-9.]*)', f.read())
            except OSError:
                st = None
            sha = sha if re.fullmatch(r"[0-9a-f]{64}", sha) else ""
            out.append(f"W {sha} {lines[-1]}")
            if sha and st:
                out.append(f"S {sha} {st.group(1)}")
        return "\n".join(out + [""])

    def put(self, pairs, partial=None, work=None, timeout=None):
        total = 0
        for local, sha in pairs:
            dst = os.path.join(self.work, "blobs", ".in", sha)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if self._fault("put_full"):
                raise TransportError("sftp: write failed: No space left on device (fake)")
            size = os.path.getsize(local)
            have = os.path.getsize(dst) if os.path.isfile(dst) else 0
            if have > size:
                os.remove(dst)
                have = 0
            drop = size > 1024 and self._fault("put_drop")
            with open(local, "rb") as src, open(dst, "ab") as out:
                src.seek(have)
                todo = size - have
                if drop:
                    todo = max(1, todo // 2)
                while todo > 0:
                    b = src.read(min(todo, 1 << 20))
                    if not b:
                        break
                    if self._fault("put_corrupt"):
                        b = bytes(len(b))
                    out.write(b)
                    todo -= len(b)
                    total += len(b)
                    self.sent += len(b)
            if drop:
                raise TransportError("sftp: Connection reset by peer (fake, mid-upload)")
        return total

    def get(self, remote, local, work=None, timeout=None):
        src = os.path.join(self.work, *remote.split("/"))
        if not os.path.isfile(src):
            raise TransportError(f"sftp: {remote}: No such file")
        if self._fault("get_full"):
            raise OSError(28, "No space left on device (fake)")
        have = os.path.getsize(local) if os.path.isfile(local) else 0
        size = os.path.getsize(src)
        drop = self._fault("get_drop")
        bad = self._fault("get_bad")
        n = 0
        with open(src, "rb") as s, open(local, "ab") as out:
            s.seek(have)
            todo = size - have if not drop else max(1, (size - have) // 2)
            while todo > 0:
                b = s.read(min(todo, 1 << 20))
                if not b:
                    break
                if bad:
                    b = bytes(len(b))
                    bad = False
                out.write(b)
                todo -= len(b)
                n += len(b)
        self.got += n
        if drop:
            raise TransportError("sftp: Connection reset by peer (fake, mid-download)")
        return n


def transport(box, runid):
    """the transport for a box: LocalTransport for the fake provider's ("local", folder), else Ssh"""
    ssh = box.get("ssh") if isinstance(box, dict) else box
    if ssh and ssh[0] == "local":
        return LocalTransport(ssh[1])
    return Ssh(ssh[0], ssh[1], runid)
