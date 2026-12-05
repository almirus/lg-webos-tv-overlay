#!/usr/bin/env python3
"""Build the webOS overlay IPK and drop it straight into the HA integration.

Run with no arguments from any directory and on any OS:

    python build_ipk.py

Paths are derived from this file's own location, so the result always lands in
``../ha-tv-overlay/custom_components/ha_tv_overlay/com.ha.tvoverlay.ipk``.
Intermediate control/data tarballs are built in memory, so the source tree
stays clean.
"""

from __future__ import annotations

import gzip
import io
import os
import sys
import tarfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
APP = "com.ha.tvoverlay"
VERSION = "1.0.0"

SRC = os.path.join(HERE, APP)
OUT_DIR = os.path.normpath(
    os.path.join(HERE, os.pardir, "ha-tv-overlay", "custom_components", "ha_tv_overlay")
)
OUT = os.path.join(OUT_DIR, APP + ".ipk")

CONTROL = """Package: {app}
Version: {version}
Architecture: all
Section: misc
Priority: optional
Maintainer: local
Description: Transparent overlay for Home Assistant notifications
""".format(app=APP, version=VERSION)


def _tgz(builder) -> bytes:
    """Build a .tar.gz in memory."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tf:
        builder(tf)
    return gzip.compress(buf.getvalue(), 9)


def _add_tree(tf: tarfile.TarFile, base_dir: str, arc_prefix: str) -> None:
    now = int(time.time())
    for dirpath, _dirnames, filenames in os.walk(base_dir):
        rel = os.path.relpath(dirpath, base_dir)
        arc_dir = arc_prefix if rel == "." else arc_prefix + "/" + rel.replace(os.sep, "/")
        info = tarfile.TarInfo(arc_dir)
        info.type = tarfile.DIRTYPE
        info.mode = 0o755
        info.mtime = now
        tf.addfile(info)
        for name in sorted(filenames):
            path = os.path.join(dirpath, name)
            with open(path, "rb") as fh:
                data = fh.read()
            info = tarfile.TarInfo(arc_dir + "/" + name)
            info.size = len(data)
            info.mode = 0o755 if name.endswith(".sh") else 0o644
            info.mtime = now
            tf.addfile(info, io.BytesIO(data))


def _ar_member(name: str, payload: bytes, mode: int = 0o100644) -> bytes:
    header = "{:<16}{:<12}{:<6}{:<6}{:<8}{:<10}`\n".format(
        name, int(time.time()), 0, 0, oct(mode)[2:], len(payload)
    ).encode()
    out = header + payload
    if len(payload) % 2:
        out += b"\n"
    return out


def build() -> str:
    if not os.path.isdir(SRC):
        raise SystemExit("app folder not found: %s" % SRC)

    control = _tgz(
        lambda tf: _add_control(tf)
    )
    data = _tgz(lambda tf: _add_tree(tf, SRC, "./usr/palm/applications/" + APP))

    ipk = b"".join(
        [
            b"!<arch>\n",
            _ar_member("debian-binary", b"2.0\n"),
            _ar_member("control.tar.gz", control),
            _ar_member("data.tar.gz", data),
        ]
    )

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT, "wb") as fh:
        fh.write(ipk)
    return OUT


def _add_control(tf: tarfile.TarFile) -> None:
    payload = CONTROL.encode()
    info = tarfile.TarInfo("./control")
    info.size = len(payload)
    info.mode = 0o644
    info.mtime = int(time.time())
    tf.addfile(info, io.BytesIO(payload))


if __name__ == "__main__":
    path = build()
    print("ipk: %s (%d bytes)" % (path, os.path.getsize(path)))
    sys.exit(0)
