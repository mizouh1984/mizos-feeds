import json, os, urllib.request

USER = "mizouh1984"
OUT = os.path.expanduser("~/mizos-feeds/all")
SKIP = {"mizos-enigma2", "mizos-feeds"}
HDR = {"User-Agent": "MizOS-Feed-Updater"}

def get_json(url):
    req = urllib.request.Request(url, headers=HDR)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())

os.makedirs(OUT, exist_ok=True)
repos = get_json(f"https://api.github.com/users/{USER}/repos?per_page=100")
count = 0

for repo in repos:
    name = repo["name"]
    if name in SKIP or repo.get("fork"):
        continue
    try:
        rel = get_json(f"https://api.github.com/repos/{USER}/{name}/releases/latest")
    except Exception:
        continue
    for a in rel.get("assets", []):
        fn = a["name"]
        if not fn.endswith(".ipk") or "mips" in fn.lower():
            continue
        dst = os.path.join(OUT, fn)
        print(f"Downloading: {fn}  ({name})")
        req = urllib.request.Request(a["browser_download_url"], headers=HDR)
        with urllib.request.urlopen(req, timeout=60) as r, open(dst, "wb") as f:
            f.write(r.read())
        count += 1

print(f"Done! Downloaded {count} IPK file(s).")
