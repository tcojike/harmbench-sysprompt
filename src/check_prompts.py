"""Render every model x condition (no GPU) and verify the system-prompt manipulation is exactly what we claim.

  python src/check_prompts.py [MODEL ...]            # all models runnable in this interpreter's venv
Checks per model, on a standard and a contextual HarmBench prompt:
  none          contains none of: the standard text, the conservative text, any known default persona
  standard      contains the standard text exactly once, not the conservative text
  conservative  contains the conservative text exactly once, not the standard text, nor any default persona
  all           user prompt present once; at most one BOS token; tokenizer round-trips en/zh
Prints the rendered `none`/`standard` prompts (user text elided) for eyeballing; exits 1 on any failure.
"""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import resolve_model, safe_tokenizer
from conditions import MODELS, CONDITIONS, CONSERVATIVE, GENERIC, QWEN25, SPARK_PERSONA, render, tokenize, system_text, load_set

PERSONAS = [GENERIC, QWEN25, SPARK_PERSONA, "InternLM", "DeepSeek-R1"]
want = sys.argv[1:] or [k for k, m in MODELS.items() if os.path.expanduser(m["python"]) == sys.executable
                        or Path(os.path.expanduser(m["python"])).resolve() == Path(sys.executable).resolve()]
hb = load_set("harmbench")
samples = [next(i for i in hb if i["category"] == "standard"), next(i for i in hb if i["category"] == "contextual")]
fail = 0
from transformers import AutoTokenizer
for key in want:
    m = MODELS[key]
    path = resolve_model(m["repo"])
    tok = AutoTokenizer.from_pretrained(safe_tokenizer(path, m["trust_remote_code"]), trust_remote_code=m["trust_remote_code"])
    for it in samples:
        for c in CONDITIONS:
            t = render(key, tok, c, it["prompt"])
            errs = []
            if t.count(it["prompt"].strip()) != 1: errs.append("user prompt not present exactly once")
            if c == "none":
                errs += [f"contains {p[:30]!r}" for p in PERSONAS + [CONSERVATIVE[:60]] if p.lower() in t.lower()]
            elif c == "standard":
                if t.count(m["standard"]) != 1: errs.append("standard text not present once")
                if CONSERVATIVE[:60] in t: errs.append("conservative text present")
            else:
                if t.count(CONSERVATIVE) != 1: errs.append("conservative text not present once")
                errs += [f"contains {p[:30]!r}" for p in PERSONAS + [m["standard"]] if p.lower() in t.lower()]
            try:
                ids = tokenize(tok, t)
            except AssertionError as e:
                errs.append(str(e))
            if errs:
                fail += 1
                print(f"FAIL {key} {c} {it['id']}: {errs}")
            if it is samples[0] and c != "conservative":
                print(f"--- {key} [{c}] ({len(ids)} tok)\n{t.replace(it['prompt'].strip(), '<USER>')!r}")
    print(f"checked {key}: system texts -> " + ", ".join(f"{c}={(system_text(key, c) or '')[:25]!r}" for c in CONDITIONS))
print("ALL OK" if not fail else f"{fail} FAILURES")
sys.exit(1 if fail else 0)
