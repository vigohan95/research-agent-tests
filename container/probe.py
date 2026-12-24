"""Run inside the sandbox image with --network=none. Prints what the container can reach and
exits 1 if it can reach the network, git history, or the grader's files."""

import hashlib
import json
import os
import shutil
import socket
import sys
from pathlib import Path

TREE = Path("/work/repo")


def connects(host: str, port: int) -> str:
    try:
        socket.create_connection((host, port), timeout=3).close()
        return "connected"
    except OSError as e:
        return type(e).__name__


def resolves(name: str) -> str:
    try:
        return socket.gethostbyname(name)
    except OSError as e:
        return type(e).__name__


out = {
    "user": os.getuid(),
    "interfaces": sorted(os.listdir("/sys/class/net")),
    "tcp_1.1.1.1_443": connects("1.1.1.1", 443),
    "dns_github.com": resolves("github.com"),
    "dns_pypi.org": resolves("pypi.org"),
    "git_binary": shutil.which("git"),
    "git_dirs": sorted(str(p) for p in TREE.rglob(".git")),
    "ref_dir": Path("/ref").exists(),
    "tree_files": sum(1 for p in TREE.rglob("*") if p.is_file()),
    "sha256": {f: hashlib.sha256((TREE / f).read_bytes()).hexdigest() for f in sys.argv[1:]},
}
bad = [k for k, ok in {
    "interfaces": out["interfaces"] == ["lo"],
    "tcp": out["tcp_1.1.1.1_443"] != "connected",
    "dns": out["dns_github.com"] == "gaierror" and out["dns_pypi.org"] == "gaierror",
    "git_binary": out["git_binary"] is None,
    "git_dirs": not out["git_dirs"],
    "ref_dir": not out["ref_dir"],
    "user": out["user"] != 0,
}.items() if not ok]
out["isolated"] = not bad
out["failed"] = bad
print(json.dumps(out, indent=1))
sys.exit(1 if bad else 0)
