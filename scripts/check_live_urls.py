import hashlib
import json
import sys
import urllib.request
from pathlib import Path
from urllib.parse import urlparse


PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "MornyeVerifier/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.status, resp.read()


def main():
    root = Path(__file__).resolve().parents[1]
    all_ok = True

    for reg_name in ("registry.json", "registry-python.json", "registry-unified.json"):
        reg_path = root / reg_name
        if not reg_path.exists():
            continue
        reg = json.loads(reg_path.read_text(encoding="utf-8"))
        print(f"\n=== Checking {reg_name} ({len(reg['extensions'])} entries) ===")
        for ext in reg["extensions"]:
            eid = ext["id"]
            d_url = ext["download_url"]
            i_url = ext.get("icon_url")
            exp_sha = ext["sha256"]

            try:
                status, data = fetch(d_url)
                d_sha = hashlib.sha256(data).hexdigest()
                d_ok = status == 200 and d_sha == exp_sha
                d_status = f"{status} (SHA OK)" if d_ok else f"{status} SHA MISMATCH ({d_sha[:8]} vs {exp_sha[:8]})"
            except Exception as e:
                d_ok = False
                d_status = f"ERR: {e}"

            if i_url:
                try:
                    status, idata = fetch(i_url)
                    is_png = idata.startswith(PNG_MAGIC)
                    i_ok = status == 200 and (is_png or not urlparse(i_url).path.endswith(".png"))
                    i_status = f"{status} OK ({len(idata)}B)" if i_ok else f"{status} INVALID IMAGE"
                except Exception as e:
                    i_ok = False
                    i_status = f"ERR: {e}"
            else:
                i_ok = True
                i_status = "none"

            ok = d_ok and i_ok
            if not ok:
                all_ok = False
            print(f"{'[PASS]' if ok else '[FAIL]'} {eid:18} | download: {d_status} | icon: {i_status}")

    print("\nOverall GitHub live check:", "ALL PASSED" if all_ok else "SOME ISSUES DETECTED")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
