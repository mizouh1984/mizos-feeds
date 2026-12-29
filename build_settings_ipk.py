#!/usr/bin/env python3
import io, os, sys, tarfile, time

if len(sys.argv) < 4:
    print("Usage: build_settings_ipk.py <slug> <description> <src_dir>")
    sys.exit(1)

slug, desc, src_dir = sys.argv[1], sys.argv[2], sys.argv[3]
ver = time.strftime("%Y%m%d")
pkg = f"enigma2-plugin-settings-mizos-{slug}"
out_ipk = os.path.expanduser(f"~/mizos-feeds/settings/{pkg}_{ver}_all.ipk")

def add_bytes(tf, name, data, mode=0o644):
    ti = tarfile.TarInfo(name)
    ti.size = len(data)
    ti.mode = mode
    ti.mtime = int(time.time())
    tf.addfile(ti, io.BytesIO(data))

# Build data.tar.gz
data_buf = io.BytesIO()
count = 0
with tarfile.open(fileobj=data_buf, mode="w:gz") as dtf:
    for fn in sorted(os.listdir(src_dir)):
        fp = os.path.join(src_dir, fn)
        if not os.path.isfile(fp):
            continue
        if fn == "satellites.xml":
            dest = f"./etc/tuxbox/{fn}"
        elif fn in ("lamedb", "lamedb5", "bouquets.tv", "bouquets.radio") or fn.startswith("userbouquet."):
            dest = f"./etc/enigma2/{fn}"
        else:
            continue
        with open(fp, "rb") as f:
            add_bytes(dtf, dest, f.read())
            count += 1

if count == 0:
    print("ERROR: No Enigma2 settings files found in", src_dir)
    sys.exit(1)

# Build control.tar.gz
control = (
    f"Package: {pkg}\n"
    f"Version: {ver}\n"
    f"Description: {desc}\n"
    f"Section: settings\n"
    f"Priority: optional\n"
    f"Maintainer: mizou1984\n"
    f"Architecture: all\n"
    f"Source: https://github.com/mizouh1984/mizos-feeds\n"
).encode()

postinst = (
    "#!/bin/sh\n"
    "wget -qO- 'http://127.0.0.1/web/servicelistreload?mode=0' >/dev/null 2>&1 || true\n"
    "exit 0\n"
).encode()

ctrl_buf = io.BytesIO()
with tarfile.open(fileobj=ctrl_buf, mode="w:gz") as ctf:
    add_bytes(ctf, "./control", control, 0o644)
    add_bytes(ctf, "./postinst", postinst, 0o755)

# Combine into ipk (tar.gz format supported by opkg and build_feed_index.py)
os.makedirs(os.path.dirname(out_ipk), exist_ok=True)
with tarfile.open(out_ipk, mode="w:gz") as itf:
    add_bytes(itf, "./debian-binary", b"2.0\n")
    add_bytes(itf, "./control.tar.gz", ctrl_buf.getvalue())
    add_bytes(itf, "./data.tar.gz", data_buf.getvalue())

print(f"OK: {out_ipk} ({count} files, {os.path.getsize(out_ipk)} bytes)")
