#!/usr/bin/env python3
import io, os, sys, tarfile, time

if len(sys.argv) < 3:
    print("Usage: build_oscam_ipk.py <version> <mips32el_binary_path>")
    sys.exit(1)

ver, bin_path = sys.argv[1], sys.argv[2]
arm_ipk = os.path.expanduser(
    "~/mizos-feeds/softcam/enigma2-plugin-softcams-oscam-mizos-arm_11964-803-r1_cortexa15hf-neon-vfpv4.ipk"
)
out_ipk = os.path.expanduser(
    f"~/mizos-feeds/softcam/enigma2-plugin-softcams-oscam-mizos-mips_{ver}_mips32el.ipk"
)

def add_bytes(tf, name, data, mode=0o644):
    ti = tarfile.TarInfo(name)
    ti.size = len(data)
    ti.mode = mode
    ti.mtime = int(time.time())
    tf.addfile(ti, io.BytesIO(data))

# Extract clean init script and postinst from existing ARM IPK
init_script = None
postinst = None
with tarfile.open(arm_ipk, mode="r:*") as tf:
    for m in tf.getmembers():
        if "control.tar" in m.name:
            with tarfile.open(fileobj=io.BytesIO(tf.extractfile(m).read()), mode="r:*") as cf:
                for cm in cf.getmembers():
                    if cm.name.endswith("postinst"):
                        postinst = cf.extractfile(cm).read()
        elif "data.tar" in m.name:
            with tarfile.open(fileobj=io.BytesIO(tf.extractfile(m).read()), mode="r:*") as df:
                for dm in df.getmembers():
                    if "init.d/softcam." in dm.name:
                        init_script = df.extractfile(dm).read()

if not init_script or not postinst:
    print("ERROR: Could not extract init script or postinst from ARM IPK")
    sys.exit(1)

with open(bin_path, "rb") as f:
    mips_bin = f.read()

data_buf = io.BytesIO()
with tarfile.open(fileobj=data_buf, mode="w:gz") as dtf:
    add_bytes(dtf, "./usr/bin/OSCam_11964-803", mips_bin, 0o755)
    add_bytes(dtf, "./etc/init.d/softcam.OSCam_11964-803", init_script, 0o755)
    ti = tarfile.TarInfo("./etc/tuxbox/config")
    ti.type = tarfile.DIRTYPE
    ti.mode = 0o755
    ti.mtime = int(time.time())
    dtf.addfile(ti)

control = (
    "Package: enigma2-plugin-softcams-oscam-mizos-mips\n"
    f"Version: {ver}\n"
    "Section: softcam\n"
    "Priority: optional\n"
    "Architecture: mips32el\n"
    "Maintainer: mizou1984\n"
    f"Description: Clean OSCam {ver} (MIPS32EL OpenSSL 3) binary and init script for MizOS 1.0\n"
).encode()

ctrl_buf = io.BytesIO()
with tarfile.open(fileobj=ctrl_buf, mode="w:gz") as ctf:
    add_bytes(ctf, "./control", control, 0o644)
    add_bytes(ctf, "./postinst", postinst, 0o755)

with tarfile.open(out_ipk, mode="w:gz") as itf:
    add_bytes(itf, "./debian-binary", b"2.0\n")
    add_bytes(itf, "./control.tar.gz", ctrl_buf.getvalue())
    add_bytes(itf, "./data.tar.gz", data_buf.getvalue())

print(f"OK: {out_ipk} ({os.path.getsize(out_ipk)} bytes)")
