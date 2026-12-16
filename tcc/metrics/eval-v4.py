#!/usr/bin/env python3
"""Números da avaliação com agentes citados na versão 4 do artigo.

Uso: python3 -I metrics/eval-v4.py > metrics/eval-v4.out.json   (a partir de tcc/)
Fontes: run.json, usage.json e RESULTS.md do commit b3c6854 do afora-framework/core (lidos com git archive) e
metrics/eval-pareada/ (execução 49538538236, ver baixar.py).
"""
import collections, io, json, math, pathlib, re, statistics as st, subprocess, tarfile
from datetime import datetime

AQUI = pathlib.Path(__file__).resolve().parent
REPO, REF, EX = AQUI.parent.parent, "b3c6854", "examples/agent-built"
PRECO = {"input": 2e-6, "output": 10e-6, "write": 2.5e-6, "read": 0.1e-6}  # scripts/prices.ts, 03/11/2026
INV = ["sensivel", "chaves", "erros", "unicas", "posse", "capacidade"]
git = lambda *a: subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, check=True).stdout

def wilson(k, n, z=1.959964):
    p, d = k / n, 1 + z * z / n
    c, h = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round(100 * (c - h) / d, 1), round(100 * (c + h) / d, 1)]

def fisher(a, na, c, nc):
    n, s = na + nc, a + c
    pr = lambda x: math.comb(na, x) * math.comb(nc, s - x) / math.comb(n, s)
    return float(f"{sum(pr(x) for x in range(max(0, s - nc), min(na, s) + 1) if pr(x) <= pr(a) * (1 + 1e-9)):.3g}")

# --- rodadas versionadas
dados = collections.defaultdict(dict)
tar = tarfile.open(fileobj=io.BytesIO(git("archive", REF, f"{EX}/runs", f"{EX}/baseline/runs")))
for m in tar.getmembers():
    pasta, _, arq = m.name.rpartition("/")
    if arq in ("run.json", "usage.json"):
        dados[pasta.split(EX + "/")[1]][arq] = json.load(tar.extractfile(m))
passou = {}
for l in git("show", f"{REF}:{EX}/eval/RESULTS.md").decode().splitlines():
    c = [x.strip() for x in l.strip().strip("|").split("|")]
    if len(c) > 18 and c[0] in ("afora", "baseline") and c[2] == "yes":
        passou[("baseline/" if c[0] == "baseline" else "") + "runs/" + c[1]] = [x.startswith("pass") for x in c[12:18]]
grupos = collections.defaultdict(list)
for d, v in dados.items():
    r = v["run.json"]
    if not r.get("scripted"):
        continue
    ctx = "base" if d.startswith("baseline") else r.get("context") or "full"
    dur = (datetime.fromisoformat(r["finishedAt"].replace("Z", "+00:00")) - datetime.fromisoformat(r["startedAt"].replace("Z", "+00:00"))).total_seconds() if r.get("finishedAt") else None
    grupos[f"{r['aforaVersion'][7:]} {ctx} b{r['brief']}"].append(dict(ok=passou[d], custo=r["costUsd"], uso=v["usage.json"]["usage"], chamadas=v["usage.json"]["calls"], dur=dur))

# --- linha de base pareada com a beta 5
log = (AQUI / "eval-pareada/log-base-pareada.txt").read_text()
for l in log.splitlines():
    c = [x.strip() for x in l.split("Z | ")[-1].split("|")]
    if c[0] != "baseline":
        continue
    uso = collections.Counter()
    for t in (AQUI / "eval-pareada/runs" / c[1] / "transcript.jsonl").read_text().splitlines():
        u = json.loads(t).get("usage") or {}
        uso["inputTokens"] += u.get("input_tokens") or 0; uso["outputTokens"] += u.get("output_tokens") or 0
        uso["cacheWrite5mTokens"] += u.get("cache_creation_input_tokens") or 0; uso["cacheReadTokens"] += u.get("cache_read_input_tokens") or 0
    ok = [x.startswith("pass") for x in c[8:14]]
    grupos[f"beta.5 base b{c[6]}"].append(dict(ok=ok, uso=uso, chamadas=[], dur=None, custo=uso["inputTokens"] * PRECO["input"] + uso["outputTokens"] * PRECO["output"] + uso["cacheWrite5mTokens"] * PRECO["write"] + uso["cacheReadTokens"] * PRECO["read"]))

def dur_log(nome):
    ini, g = {}, collections.defaultdict(list)
    for l in (AQUI / f"eval-pareada/log-{nome}.txt").read_text().splitlines():
        m = re.match(r"(\S{26})\S*Z (?:\[\d+/\d+\] )?(?:baseline/)?runs/(\S+-b(\d)-memory-\d+): (.*)", l)
        if not m: continue
        t, k, b, x = m.groups(); t = datetime.fromisoformat(t)
        if x.startswith("started"): ini[k] = t
        elif k in ini: g["b" + b].append((t - ini.pop(k)).total_seconds())
    return {b: {"n": len(v), "mediana": round(st.median(v)), "min": round(min(v)), "max": round(max(v))} for b, v in sorted(g.items())}

def celula(l):
    n, todas, tot = len(l), sum(all(x["ok"]) for x in l), sum(x["custo"] for x in l)
    r = {"n": n, **{k: sum(x["ok"][i] for x in l) for i, k in enumerate(INV)}, "todas": todas, "todas_wilson": wilson(todas, n),
         "custo_mediano": round(st.median(x["custo"] for x in l), 4), "custo_total": round(tot, 3), "custo_por_correta": round(tot / todas, 3) if todas else None}
    d = [x["dur"] for x in l if x["dur"]]
    if d: r["duracao_mediana_s"] = round(st.median(d), 1)
    return r

def composicao(l):
    tot = sum(x["custo"] for x in l)
    s = lambda k, p: round(100 * sum(x["uso"][k] for x in l) * p / tot)
    ch = [c for x in l for c in x["chamadas"]]
    docs = sum(c["costUsd"] for c in ch if c["tool"] == "afora_docs")
    return {"n": len(l), "total": round(tot, 2), "escrita_%": s("cacheWrite5mTokens", PRECO["write"]), "leitura_%": s("cacheReadTokens", PRECO["read"]), "saida_%": s("outputTokens", PRECO["output"]),
            "fora_das_ferramentas_%": round(100 * (1 - sum(c["costUsd"] for c in ch) / tot)), "resultados_%": round(100 * sum(c["costUsd"] - c["outputTokens"] * PRECO["output"] for c in ch) / tot),
            "docs_%": round(100 * docs / tot), "docs_por_execucao": round(docs / len(l), 3), "fora_por_execucao": round((tot - sum(c["costUsd"] for c in ch)) / len(l), 3)}

junta = lambda *ks: [x for k in ks for x in grupos[k]]
med = lambda k: st.median(x["custo"] for x in grupos[k])
rc = lambda c: junta(f"rc.1 {c} b2", f"rc.1 {c} b3")
out = {
    "celulas": {k: celula(grupos[k]) for k in sorted(grupos)},
    "conjuntos_wilson": {"rc1 58/60": wilson(sum(all(x["ok"]) for x in rc("lean") + rc("full") + rc("code")), 60), "rc1 lean+full 40/40": wilson(sum(all(x["ok"]) for x in rc("lean") + rc("full")), 40)},
    "fisher": {"pareada b2 14/15 x 15/15": fisher(14, 15, 15, 15), "pareada b3 14/15 x 0/15": fisher(14, 15, 0, 15), "rc1 lean+full 40/40 x beta5 28/30": fisher(40, 40, 28, 30), "rc1 b2 code 8/10 x lean+full 20/20": fisher(8, 10, 20, 20),
               "beta4 chaves b3": fisher(15, 15, 0, 15), "beta4 capacidade b3": fisher(8, 15, 15, 15), "beta4 capacidade b2": fisher(10, 15, 15, 15)},
    "composicao": {"beta.4 afora": composicao(junta("beta.4 full b2", "beta.4 full b3")), "beta.5 afora": composicao(junta("beta.5 full b2", "beta.5 full b3")), "rc.1 lean+full": composicao(rc("lean") + rc("full")), **{f"rc.1 {c}": composicao(rc(c)) for c in ("full", "lean", "code")}},
    "razoes": {"beta5 afora/base b2": round(med("beta.5 full b2") / med("beta.5 base b2"), 1), "beta5 afora/base b3": round(med("beta.5 full b3") / med("beta.5 base b3"), 1),
               **{f"rc1 {c}/base beta5 {b}": round(med(f"rc.1 {c} {b}") / med(f"beta.5 base {b}"), 1) for c in ("full", "lean", "code") for b in ("b2", "b3")},
               **{f"code abaixo do {c} % {b}": round(100 * (1 - med(f"rc.1 code {b}") / med(f"rc.1 {c} {b}"))) for c in ("full", "lean") for b in ("b2", "b3")}},
    "beta4 b2 repontuado 10/15, custo por correta": round(sum(x["custo"] for x in grupos["beta.4 full b2"]) / 10, 2),
    "totais": {"beta4": round(sum(x["custo"] for k, l in grupos.items() if k.startswith("beta.4") for x in l), 2), "beta5 afora": round(sum(x["custo"] for x in junta("beta.5 full b2", "beta.5 full b3")), 2), "pareada base": round(sum(x["custo"] for x in junta("beta.5 base b2", "beta.5 base b3")), 2), "rc1": round(sum(x["custo"] for c in ("lean", "full", "code") for x in rc(c)), 2)},
    "duracao_pelos_logs_s": {n: dur_log(n) for n in ("afora-beta5", "base-pareada", "rc1-lean", "rc1-full", "rc1-code")},
}
print(json.dumps(out, ensure_ascii=False, indent=1))
