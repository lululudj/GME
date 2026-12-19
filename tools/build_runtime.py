"""Run from the repo root in a Windows x64 MSVC Native Tools prompt."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PIN = "a2924f4af3d1e822cfc8ded194cc087c5f1b4e01"
URL = "https://github.com/Helldez/llama.cpp.git"


def run(*args):
    subprocess.run(args, cwd=ROOT, check=True)


def build():
    work = ROOT / "runtime"
    if work.exists():
        raise SystemExit("Use a fresh checkout or move runtime/ aside first.")
    src, out = work / "src", work / "build"
    dll = out / "bin"
    git = ["git", "-C", src, "-c", "core.autocrlf=false"]
    run("git", "init", "-q", src)
    run(*git, "fetch", "--depth=1", URL, PIN)
    run(*git, "checkout", "--detach", PIN)
    patch = ROOT / "patches/expert-observer.patch"
    run(*git, "apply", "--check", patch)
    run(*git, "apply", patch)
    run("cmake", "-S", src, "-B", out, "-G", "Ninja",
        "-DCMAKE_BUILD_TYPE=Release", "-DBUILD_SHARED_LIBS=ON",
        "-DGGML_BACKEND_DL=ON", "-DGGML_NATIVE=OFF", "-DGGML_CUDA=OFF",
        "-DGGML_OPENMP=OFF", "-DLLAMA_BUILD_COMMON=OFF", "-DLLAMA_BUILD_TESTS=OFF",
        "-DLLAMA_BUILD_EXAMPLES=OFF", "-DLLAMA_BUILD_TOOLS=OFF", "-DLLAMA_BUILD_SERVER=OFF")
    run("cmake", "--build", out, "--target", "ggml-cpu", "llama", "--parallel", "6")
    run("cl", "/nologo", "/O2", "/EHsc", "/std:c++17", "/utf-8", "/DNOMINMAX",
        "/I" + str(src / "include"), "/I" + str(src / "ggml/include"),
        "src/ds.cpp", "/Fo" + str(out / "ds.obj"), "/Fe:" + str(dll / "gme.exe"))
    run(sys.executable, "tools/smoke.py", dll)


if __name__ == "__main__":
    build()
