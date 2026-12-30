import os, re, io, gzip, tarfile, hashlib, subprocess, tempfile

ROOT = os.path.dirname(os.path.abspath(__file__))
DIRS = ["all", "softcam", "settings", "picons", "cortexa15hf-neon-vfpv4"]

def read_control(ipk_path):
    with open(ipk_path, "rb") as f:
        magic = f.read(2)
    if magic == b"\x1f\x8b":
        with tarfile.open(ipk_path, "r:gz") as tf:
            cn = "./control.tar.gz" if "./control.tar.gz" in tf.getnames() else "control.tar.gz"
            cbytes = tf.extractfile(cn).read()
        mode = "r:gz"
    elif magic == b"!<":
        out = subprocess.check_output(["ar", "t", ipk_path], text=True).splitlines()
        cname = next(x for x in out if x.startswith("control.tar"))
        cbytes = subprocess.check_output(["ar", "p", ipk_path, cname])
        mode = "r:xz" if cname.endswith(".xz") else ("r:gz" if cname.endswith(".gz") else "r:*")
    else:
        raise ValueError(f"Unknown IPK format: {ipk_path} ({magic!r})")
    with tarfile.open(fileobj=io.BytesIO(cbytes), mode=mode) as cf:
        cn = "./control" if "./control" in cf.getnames() else "control"
        return cf.extractfile(cn).read().decode("utf-8", errors="ignore").strip()

for sub in DIRS:
    d = os.path.join(ROOT, sub)
    if not os.path.isdir(d):
        continue
    ipks = sorted(f for f in os.listdir(d) if f.endswith(".ipk"))
    if not ipks:
        print(f"[{sub}] (empty)")
        continue
    blocks = []
    for fn in ipks:
        fp = os.path.join(d, fn)
        try:
            ctrl = read_control(fp)
            sz = os.path.getsize(fp)
            h = hashlib.sha256(open(fp, "rb").read()).hexdigest()
            blocks.append(f"{ctrl}\nFilename: {fn}\nSize: {sz}\nSHA256sum: {h}")
        except Exception as e:
            print(f"  SKIP {sub}/{fn}: {e}")
    txt = "\n\n".join(blocks) + "\n"
    pp = os.path.join(d, "Packages")
    open(pp, "w", encoding="utf-8").write(txt)
    with gzip.open(pp + ".gz", "wb") as gz:
        gz.write(txt.encode("utf-8"))
    print(f"[{sub}] indexed {len(blocks)} / {len(ipks)} ipk(s) -> Packages & Packages.gz")
