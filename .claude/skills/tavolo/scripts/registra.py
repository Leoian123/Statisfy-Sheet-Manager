"""Copia nel registro l'ultimo scambio di un agente del tavolo, leggendolo dalla sua trascrizione.

Uso: python registra.py <registro.md> <agent_id> "<intestazione>" [--etichetta Steve]
Scrive:  ### <intestazione>
         **Master:** <ultimo messaggio ricevuto dall'agente>
         **<etichetta>:** <ultima risposta consegnata (SubagentHandback)>
Il regista non ricopia i testi a mano: risparmia contesto ed evita refusi.
"""
import glob
import json
import os
import sys
from pathlib import Path


def trascrizione(agent_id: str) -> Path:
    base = Path.home() / ".claude" / "projects"
    files = glob.glob(str(base / "*" / "*" / "subagents" / f"agent-{agent_id}.jsonl"))
    if not files:
        sys.exit(f"Nessuna trascrizione per {agent_id}")
    return Path(max(files, key=os.path.getmtime))


def testo(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parti = [c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text"]
        return "\n".join(p for p in parti if p)
    return ""


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    registro, agent_id, intestazione = sys.argv[1:4]
    etichetta = sys.argv[sys.argv.index("--etichetta") + 1] if "--etichetta" in sys.argv else "Steve"
    righe = [json.loads(l) for l in trascrizione(agent_id).read_text(encoding="utf-8").splitlines() if l.strip()]
    # l'ultimo messaggio ricevuto (testo, non risultato di uno strumento)
    i_dom = max((i for i, r in enumerate(righe) if r.get("type") == "user"
                 and testo(r.get("message", {}).get("content")).strip()), default=-1)
    risposta, i_risp = None, None
    for i in range(len(righe) - 1, i_dom, -1):
        c = righe[i].get("message", {}).get("content")
        if isinstance(c, list):
            for x in c:
                if x.get("type") == "tool_use" and "Handback" in x.get("name", ""):
                    risposta, i_risp = x.get("input", {}).get("message"), i
                    break
        if risposta:
            break
    if not risposta:
        sys.exit("La risposta all'ultimo messaggio non è ancora arrivata: niente registrato")
    domanda = ""
    for i in range(i_risp, -1, -1):
        r = righe[i]
        if r.get("type") == "user":
            t = testo(r.get("message", {}).get("content"))
            if t.strip():
                domanda = t.strip()
                break
    for pre in ("Il Master: «",):
        if domanda.startswith(pre) and domanda.endswith("»"):
            domanda = domanda[len(pre):-1]
    blocco = f"\n### {intestazione}\n**Master:** «{domanda}»\n\n**{etichetta}:**\n{risposta.strip()}\n"
    with open(registro, "a", encoding="utf-8") as f:
        f.write(blocco)
    print(f"Registrato: {intestazione} ({len(risposta)} caratteri)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
