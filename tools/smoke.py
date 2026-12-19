"""Generate a tiny deterministic GGUF and exercise both modes with real CPU decode."""
import math
from pathlib import Path
import random
import re
import struct
import subprocess
import sys
import tempfile


def string(s):
    b = s.encode()
    return struct.pack("<Q", len(b)) + b


def fixture(path):
    # GGUF v3, one Llama MoE block, F32 tensors with 32-byte aligned sizes.
    tokens = ["<unk>", "<s>", "</s>"] + [f"<0x{i:02X}>" for i in range(256)] + ["▁"]
    vocab = len(tokens)
    meta = {
        "general.architecture": (8, string("llama")),
        "tokenizer.ggml.model": (8, string("llama")),
        "tokenizer.ggml.tokens": (9, struct.pack("<IQ", 8, vocab) + b"".join(map(string, tokens))),
        "tokenizer.ggml.scores": (9, struct.pack("<IQ", 6, vocab) + bytes(4 * vocab)),
        "tokenizer.ggml.token_type": (9, struct.pack("<IQ260i", 5, vocab, 2, 3, 3, *([6]*256), 1)),
        "llama.attention.layer_norm_rms_epsilon": (6, struct.pack("<f", 1e-5)),
    }
    for key, value in {
        "context_length": 2048, "embedding_length": 32, "block_count": 1,
        "feed_forward_length": 32, "attention.head_count": 1,
        "expert_count": 256, "expert_used_count": 6,
    }.items():
        meta["llama." + key] = (4, struct.pack("<I", value))
    shapes = {"token_embd": (32, vocab), "output_norm": (32,), "output": (32, vocab),
              "blk.0.attn_norm": (32,), "blk.0.ffn_norm": (32,), "blk.0.ffn_gate_inp": (32, 256)}
    for op in ("q", "k", "v", "output"):
        shapes["blk.0.attn_" + op] = (32, 32)
    for op in ("gate", "up", "down"):
        shapes["blk.0.ffn_" + op + "_exps"] = (32, 32, 256)
    header = bytearray(struct.pack("<4sIQQ", b"GGUF", 3, len(shapes), len(meta)))
    for k, (kind, data) in meta.items():
        header += string(k) + struct.pack("<I", kind) + data
    rng = random.Random(42)
    body = bytearray()
    for name, shape in shapes.items():
        header += string(name + ".weight") + struct.pack("<I", len(shape))
        header += struct.pack("<" + "Q"*len(shape) + "IQ", *shape, 0, len(body))
        n = math.prod(shape)
        values = [1.0]*n if len(shape) == 1 else [rng.uniform(-0.1, 0.1) for _ in range(n)]
        body += struct.pack(f"<{n}f", *values)
    path.write_bytes(header + bytes(-len(header) % 32) + body)


def check(runtime, model):
    outputs = []
    for mode in ("0", "1"):
        p = subprocess.run([runtime / "gme.exe", runtime, model, mode], input=b"Hello GME\n",
                           capture_output=True, timeout=120)
        stats = re.search(rb"VISITS (\d+) (\d+) PREFETCH (\d+) ERR (\d+)", p.stderr)
        if p.returncode or not stats:
            sys.stderr.buffer.write(p.stderr)
            raise SystemExit(f"mode {mode} failed, exit {p.returncode}")
        visits, _, calls, errors = map(int, stats.groups())
        pieces = [line for line in p.stdout.splitlines() if line.startswith(b"P ")]
        print(f"mode {mode}: {stats[0].decode()} pieces={len(pieces)}")
        if visits < 2 or errors or bool(calls) != (mode == "1") or not pieces or b"DONE" not in p.stdout:
            raise SystemExit("missing decode, route or successful prefetch control")
        outputs.append((visits, pieces))
    if outputs[0] != outputs[1]:
        raise SystemExit("route counts or emitted bytes differ")
    print("PASS: matching output and active prefetch")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        model = Path(tmp) / "tiny.gguf"
        fixture(model)
        check(Path(sys.argv[1]).resolve(), model)
