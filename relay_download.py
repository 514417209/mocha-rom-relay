import hashlib, json, os, zipfile, traceback
import gdown
import requests

EXPECTED_RECOVERY_SHA256 = "3f7afe865d44ad0349025844e4e7410d6f49391b5faa001c88e4776d47633307"

def download_via_requests(fid, dst):
    sess = requests.Session()
    sess.headers.update({"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"})
    url = f"https://drive.usercontent.google.com/download?id={fid}&export=download&confirm=t"
    r = sess.get(url, stream=True, timeout=120)
    r.raise_for_status()
    with open(dst, "wb") as f:
        for chunk in r.iter_content(1024 * 1024):
            if chunk:
                f.write(chunk)
    return dst

def download_one(fid, fixed_name):
    os.makedirs("downloads", exist_ok=True)
    dst = os.path.join("downloads", fixed_name or f"{fid}.zip")
    out = None

    try:
        print(f"[method1] gdown {getattr(gdown, '__version__', '?')} uc?id= -> {dst}", flush=True)
        out = gdown.download(url=f"https://drive.google.com/uc?id={fid}", output=dst, quiet=False)
        print("gdown returned:", out, flush=True)
    except Exception as e:
        print("method1 exception:", repr(e), flush=True)
        traceback.print_exc()

    if not out or not os.path.isfile(out) or os.path.getsize(out) < 1024 * 1024:
        try:
            print(f"[method2] requests drive.usercontent -> {dst}", flush=True)
            out = download_via_requests(fid, dst)
        except Exception as e:
            print("method2 exception:", repr(e), flush=True)
            traceback.print_exc()

    if not out or not os.path.isfile(out) or os.path.getsize(out) < 1024 * 1024:
        raise RuntimeError(f"All download methods failed for {fid}; out={out}")
    return out

meta = []
sums = []
for fid, fixed_name in [
    ("1Qwd7stFkMVq41InuQIvUrhXAGp9O1jGo", "OrangeFox-R12.0-25.11.26.img"),
    ("1Hq_S9lPTwP74m-A7FMlaljicEEi66Btn", "lineage-19.1-mocha-20261125.zip"),
]:
    out = download_one(fid, fixed_name)
    size = os.path.getsize(out)
    sha = hashlib.sha256()
    with open(out, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            sha.update(chunk)
    digest = sha.hexdigest()
    print(f"FILE: {out} size={size} sha256={digest}", flush=True)
    sums.append(f"{digest}  {os.path.basename(out)}")

    if fixed_name == "OrangeFox-R12.0-25.11.26.img":
        if digest != EXPECTED_RECOVERY_SHA256:
            raise RuntimeError(f"Recovery SHA256 mismatch: got {digest}, expected {EXPECTED_RECOVERY_SHA256}")
        meta.append({"file": os.path.basename(out), "size": size, "sha256": digest, "sha256_matches_xda": True})
    else:
        with zipfile.ZipFile(out, "r") as z:
            bad = z.testzip()
            if bad is not None:
                raise RuntimeError(f"ROM zip CRC failed at member: {bad}")
            names = z.namelist()
            has_installer = any("updater-script" in n for n in names)
            meta.append({"file": os.path.basename(out), "size": size, "sha256": digest, "zip_crc_ok": True, "has_updater_script": has_installer, "sample_entries": names[:25]})

with open("SHA256SUMS.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(sums) + "\n")
with open("meta.json", "w", encoding="utf-8") as f:
    json.dump(meta, f, indent=2, ensure_ascii=False)
print("ALL_OK", flush=True)
