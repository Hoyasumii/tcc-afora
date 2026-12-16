#!/usr/bin/env python3
"""Guarda a linha de base pareada (execução 49538538236 do GitHub Actions), cujos artefatos expiram em 14/01/2027.

Uso: python3 -I baixar.py <pasta de destino>   (precisa do gh autenticado)
Grava só run.json, app e transcript das 30 execuções de 2026-12-15T12-*, e as linhas do log com início, fim e resultado.
"""
import hashlib, io, json, pathlib, re, subprocess, sys, zipfile

REPO = "afora-framework/core"
DEST = pathlib.Path(sys.argv[1]).resolve()
ARTEFATOS = {"runs b2": 16878947267, "runs b3": 16879936168, "transcripts b2": 16878667424, "transcripts b3": 16879182489}
LOGS = {"afora-beta5": 49455377711, "base-pareada": 49538538236, "rc1-lean": 49619497076, "rc1-full": 49619503684, "rc1-code": 49619513978}
NOME = re.compile(r"(?:^|/)(2026-12-15T12-21-\d\d-claude-sonnet-5-5-b[23]-memory-\d+)/((?:[\w.-]+/)*[\w.-]+)$")

def gh(*a):
    return subprocess.run(["gh", *a], capture_output=True, check=True).stdout

for i in ARTEFATOS.values():
    z = zipfile.ZipFile(io.BytesIO(gh("api", f"repos/{REPO}/actions/artifacts/{i}/zip")))
    for n in z.namelist():
        m = NOME.search(n)
        if not m or ".." in n or "node_modules" in n:
            continue
        alvo = (DEST / "runs" / m[1] / m[2]).resolve()
        assert alvo.is_relative_to(DEST)
        alvo.parent.mkdir(parents=True, exist_ok=True)
        alvo.write_bytes(z.read(n))
for r in sorted((DEST / "runs").iterdir()):
    sha = hashlib.sha256((r / "transcript.jsonl").read_bytes()).hexdigest()
    assert sha == json.loads((r / "run.json").read_text())["transcriptSha256"], r.name
for nome, i in LOGS.items():
    linhas = [l.split("\t")[-1] for l in gh("run", "view", str(i), "-R", REPO, "--log").decode().splitlines()]
    bons = [l for l in linhas if re.search(r"Z (\[\d+/\d+\] )?(baseline/)?runs/\S+: ", l) or (nome == "base-pareada" and re.search(r"\| baseline \| 2026-12-15T12|\| claude-sonnet-5-5 \| high \| 2 \| \d \| memory \| baseline", l))]
    (DEST / f"log-{nome}.txt").write_text("\n".join(bons) + "\n")
print("execuções:", len(list((DEST / "runs").iterdir())), "com SHA-256 do transcript conferido")
