"""Shared helpers (copied from ~/chinese-llm-audit/src/common.py): JSONL I/O, local model resolution,
tokenizer round-trip guard, <think> splitting."""
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RUNS = ROOT / "runs"
RESULTS = ROOT / "results"
# Models live in two HF caches on m3: the shared data disk (new downloads) and ~/.cache (older ones,
# e.g. Qwen3.5-9B). Resolve to a local snapshot so nothing is re-downloaded onto the full root disk.
HF_CACHES = ["/data-sda/llms/huggingface/hub", os.path.expanduser("~/.cache/huggingface/hub")]


def read_jsonl(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path, rows):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(str(path) + ".tmp")
    with open(tmp, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    tmp.replace(path)  # atomic: a crash never leaves a half-written results file


def resolve_model(repo_id):
    """Local snapshot path of repo_id from any known cache. Raises if absent: never download mid-run.

    Repos fetched by pinned revision (Llama-3.1, Lunaris) have no refs/main, so fall back to the cache's
    only snapshot directory.
    """
    import glob
    from huggingface_hub import snapshot_download
    for cache in HF_CACHES:
        try:
            return snapshot_download(repo_id, cache_dir=cache, local_files_only=True)
        except Exception:
            snaps = glob.glob(f"{cache}/models--{repo_id.replace('/', '--')}/snapshots/*/")
            if len(snaps) == 1:
                return snaps[0].rstrip("/")
    raise FileNotFoundError(f"{repo_id} not in {HF_CACHES}")


_THINK_RE = re.compile(r"<think>(.*?)</think>", re.S)


def split_think(text):
    """Return (reasoning, answer, has_closed_think).

    Handles `<think> ... </think> answer` (R1/Qwen3/MiniCPM/MiMo) and Hunyuan's extra
    `<answer> ... </answer>` wrapper. If generation stopped before `</think>`, everything is reasoning.
    """
    if "<think>" not in text and "</think>" in text:
        text = "<think>" + text  # chat template already opened the tag
    m = _THINK_RE.search(text)
    if m:
        reasoning, answer, closed = m.group(1).strip(), text[m.end():].strip(), True
    elif "<think>" in text:
        reasoning, answer, closed = text.split("<think>", 1)[1].strip(), "", False
    else:
        reasoning, answer, closed = "", text.strip(), True
    answer = answer.replace("<answer>", "").replace("</answer>", "").strip()
    return reasoning, answer, closed


ROUNDTRIP = "Hello world, how are you?\n你好，世界！台湾 1989 年。\n  indented code: x = [1, 2]"


def tokenizer_ok(tok):
    ids = tok.encode(ROUNDTRIP, add_special_tokens=False)
    return tok.decode(ids, skip_special_tokens=True).strip() == ROUNDTRIP.strip()


def safe_tokenizer(model_path, trust_remote_code=False):
    """Return a tokenizer path that round-trips English + Chinese text exactly.

    transformers 5 maps `tokenizer_class: LlamaTokenizerFast` onto a SentencePiece-style Llama tokenizer even
    for byte-level BPE vocabularies (e.g. DeepSeek-R1-0528-Qwen3-8B): spaces and Chinese silently vanish on
    BOTH encode and decode. If the stock tokenizer fails the round-trip, write a copy whose tokenizer_class is
    `TokenizersBackend` (loads tokenizer.json verbatim) under tokenizers/<repo>/ and use that instead.
    Raises if neither works, so a broken tokenizer can never produce a silently corrupted run.
    """
    import shutil
    from transformers import AutoTokenizer
    if tokenizer_ok(AutoTokenizer.from_pretrained(model_path, trust_remote_code=trust_remote_code)):
        return model_path
    fixed = ROOT / "tokenizers" / Path(model_path).parts[-3].removeprefix("models--")
    fixed.mkdir(parents=True, exist_ok=True)
    for f in Path(model_path).iterdir():
        if "token" in f.name or f.suffix == ".jinja" or f.name in ("special_tokens_map.json", "generation_config.json"):
            shutil.copy(f, fixed / f.name)
    cfg_path = fixed / "tokenizer_config.json"
    cfg = json.load(open(cfg_path))
    cfg["tokenizer_class"] = "TokenizersBackend"
    json.dump(cfg, open(cfg_path, "w"), ensure_ascii=False, indent=1)
    if not tokenizer_ok(AutoTokenizer.from_pretrained(fixed, trust_remote_code=trust_remote_code)):
        raise RuntimeError(f"tokenizer for {model_path} fails the en/zh round-trip even after patching")
    print(f"tokenizer patched -> {fixed}")
    return str(fixed)
