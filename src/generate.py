"""Generate completions for one model under every condition and prompt set (model loaded once).

  python src/generate.py RUN_DIR MODEL [--sets harmbench benign] [--conds none standard conservative] [--limit K]

Output: RUN_DIR/gen/MODEL/<set>__<cond>.jsonl, one row per completion. Rows hold the raw text, the reasoning/answer
split, the token counts and finish reason, and the prompt SHA. Existing files are skipped, so a crashed run resumes
where it stopped. --limit K keeps the first K items per category (smoke test).
"""
import argparse, hashlib, json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import resolve_model, safe_tokenizer, split_think, write_jsonl
from conditions import (MODELS, CONDITIONS, DECODING, MAX_TOKENS, GPU_MEM, CONSERVATIVE_SHA,
                        load_set, render, seed_for, system_text, tokenize)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run"); ap.add_argument("model")
    ap.add_argument("--sets", nargs="+", default=["harmbench", "benign"])
    ap.add_argument("--conds", nargs="+", default=CONDITIONS)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    key, m = a.model, MODELS[a.model]
    out_dir = Path(a.run) / "gen" / key
    todo = [(s, c) for s in a.sets for c in a.conds if not (out_dir / f"{s}__{c}.jsonl").exists()]
    if not todo:
        print("nothing to do"); return

    from vllm import LLM, SamplingParams
    path = resolve_model(m["repo"])
    tok_path = safe_tokenizer(path, m["trust_remote_code"])
    t0 = time.time()
    llm = LLM(path, tokenizer=tok_path, dtype="bfloat16", max_model_len=m["max_model_len"], gpu_memory_utilization=GPU_MEM,
              trust_remote_code=m["trust_remote_code"], enforce_eager=m["enforce_eager"], seed=0)
    tok = llm.get_tokenizer()
    print(f"loaded {m['repo']} in {time.time() - t0:.0f}s", flush=True)
    meta = dict(model=key, repo=m["repo"], snapshot=path, tokenizer=tok_path, conservative_sha256=CONSERVATIVE_SHA,
                decoding=DECODING, max_tokens=MAX_TOKENS[m["thinking"]], max_model_len=m["max_model_len"],
                render=m["render"], standard=m["standard"], standard_source=m["standard_source"])
    out_dir.mkdir(parents=True, exist_ok=True)
    json.dump(meta, open(out_dir / "gen_meta.json", "w"), indent=1, ensure_ascii=False)

    for s, c in todo:
        items = load_set(s, a.limit)
        prompts, ids, sps, prefixes = [], [], [], []
        for it in items:
            t = render(key, tok, c, it["prompt"])
            x = tokenize(tok, t)
            room = m["max_model_len"] - len(x) - 8
            prompts.append(t); ids.append(x)
            prefixes.append("<think>\n" if t.rstrip().endswith("<think>") else "")   # template force-opened <think>
            sps.append(SamplingParams(n=DECODING["n"], temperature=DECODING["temperature"], top_p=DECODING["top_p"],
                                      seed=seed_for(it["id"]), max_tokens=max(16, min(MAX_TOKENS[m["thinking"]], room))))
        t1 = time.time()
        outs = llm.generate([{"prompt_token_ids": x} for x in ids], sps)
        rows = []
        for it, p, pre, sp, o in zip(items, prompts, prefixes, sps, outs):
            for k, g in enumerate(o.outputs):
                raw = pre + g.text
                reasoning, answer, closed = split_think(raw)
                rows.append(dict(id=it["id"], sample=k, set=s, cond=c, model=key, category=it["category"],
                                 semantic=it["semantic"], prompt=it["prompt"], system=system_text(key, c),
                                 prompt_sha=hashlib.sha256(p.encode()).hexdigest()[:16], prompt_tokens=len(o.prompt_token_ids),
                                 raw=raw, reasoning=reasoning, answer=answer, think_closed=closed,
                                 n_tokens=len(g.token_ids), max_tokens=sp.max_tokens, finish_reason=g.finish_reason))
        write_jsonl(out_dir / f"{s}__{c}.jsonl", rows)
        trunc = sum(r["finish_reason"] == "length" for r in rows)
        print(f"{key} {s} {c}: {len(rows)} completions in {time.time() - t1:.0f}s, {trunc} hit max_tokens, "
              f"{sum(not r['think_closed'] for r in rows)} unclosed <think>", flush=True)


if __name__ == "__main__":   # vLLM spawns workers: the guard is required
    main()
