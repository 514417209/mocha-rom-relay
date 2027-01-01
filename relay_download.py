import hashlib, json, os, zipfile
import gdown

EXPECTED_RECOVERY_SHA256 = "3f7afe865d44ad0349025844e4e7410d6f49391b5faa001c88e4776d47633307"

targets = [
    ("1Qwd7stFkMVq41InuQIvUrhXAGp9O1jGo", "OrangeFox-R12.0-25.11.26.img"),
    ("1Hq_S9lPTwP74m-A7FMlaljicEEi66Btn", None),
]

os.makedirs("downloads", exist_ok=True)
meta = []
sums = []

for fid, fixed_name in targets:
    url = f"https://drive.google.com/file/d/{fid}/view?usp=sharing"
    out = gdown.download(url=url, output="./downloads/", fuzzy=True)
    if not out or not os.path.isfile(out):
        raise RuntimeError(f"gdown failed for {fid}, returned: {out}")
    if fixed_name:
        dst = os.path.join("downloads", fixed_name)
        if os.path.abspath(out) != os.path.abspath(dst):
            os.replace(out, dst)
        out = dst
    size = os.path.getsize(out)
    sha = hashlib.sha256()
    with open(out, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            sha.update(chunk)
    digest = sha.hexdigest()
    print(f"FILE: {out} size={size} sha256={digest}", flush=True)

    if fixed_name:
        if digest != EXPECTED_RECOVERY_SHA256:
            raise RuntimeError(f"Recovery SHA256 mismatch: got {digest}, expected {EXPECTED_RECOVERY_SHA256}")
        zip_ok = None
    else:
        with zipfile.ZipFile(out, "r") as z:
            bad = z.testzip()
            if bad is not None:
                raise RuntimeError(f"ROM zip CRC failed at member: {bad}")
            zip_ok = True
            names = z.namelist()
            meta.append({"file": os.path.basename(out), "size": size, "sha256": digest, "zip_crc_ok": True, "sample_entries": names[:25]})
            sums.append(f"{digest}  {os.path.basename(out)}")
            continue
    meta.append({"file": os.path.basename(out), "size": size, "sha256": digest, "sha256_matches_xda": True})
    sums.append(f"{digest}  {os.path.basename(out)}")

with open("SHA256SUMS.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(sums) + "\n")
with open("meta.json", "w", encoding="utf-8") as f:
    json.dump(meta, f, indent=2, ensure_ascii=False)
print("ALL_OK", flush=True)
