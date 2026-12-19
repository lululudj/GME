"""Build the portable research ZIP from an explicit list of public files."""
from hashlib import sha256
from pathlib import Path
import re
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
FILES = """
gme.py VERSION LICENSE THIRD_PARTY.md README.md README.zh-CN.md
CONTRIBUTING.md RESEARCH.md CHANGELOG.md Dockerfile .dockerignore
benchmarks/CHALLENGE.md benchmarks/CHALLENGE.en.md benchmarks/capacity.csv
benchmarks/gain.svg benchmarks/helix_pilot.py benchmarks/embedding.json
benchmarks/embedding.py src/ds.cpp src/reader.h src/embedding.py
tests/test_gme.py tests/test_cli.py
tools/build_runtime.py tools/smoke.py patches/expert-observer.patch
""".split()


def bundle():
    version = (ROOT / "VERSION").read_text().strip()
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("Unexpected release version")
    name = "gme-" + version
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    path = dist / (name + ".zip")
    with ZipFile(path, "w") as archive:
        for rel in sorted(FILES):
            data = (ROOT / rel).read_text(encoding="utf-8").encode("utf-8")
            item = ZipInfo(name + "/" + rel)
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            archive.writestr(item, data, compress_type=ZIP_DEFLATED)
    print(sha256(path.read_bytes()).hexdigest(), path.name)


if __name__ == "__main__":
    bundle()
