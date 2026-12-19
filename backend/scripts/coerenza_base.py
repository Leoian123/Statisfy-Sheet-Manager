"""Controllo di coerenza della base di progetto: decisioni, scelte tecniche, rimandi, link, budget del CLAUDE.md.

È il controllo che usa la skill `/rime` (`.claude/skills/rime/SKILL.md`). Non cambia nessun file. Dalla cartella
backend:

    .venv\\Scripts\\python -m scripts.coerenza_base            # riepilogo
    .venv\\Scripts\\python -m scripts.coerenza_base --tutto    # ogni riga trovata
    .venv\\Scripts\\python -m scripts.coerenza_base --json     # per confrontare due giri (prima e dopo)

Due livelli:
- **rotto**: un rimando che non porta a nulla (una decisione, una scelta, un file, una riga di codice che non
  esistono), un numero usato due volte, l'indice che non coincide con le intestazioni, due documenti vivi con lo
  stesso nome, uno studio o una spec che il registro delle domande non collega. `tests/test_coerenza_base.py`
  li vuole a zero, tranne quelli che stanno nei documenti di storia (archivio, artefatti, sessioni, report).
- **avviso**: ciò che regge ma costa: un CLAUDE.md oltre il budget, una scelta tecnica lunga più di un paragrafo.

Le categorie e i budget sono descritti nella skill; questo file è la sola fonte delle espressioni che li riconoscono.
"""
from __future__ import annotations

import argparse
import json
import urllib.parse
import pathlib
import re
import sys
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass

RADICE = pathlib.Path(__file__).resolve().parents[2]
MIGRAZIONE = RADICE / "docs" / "migrazione"
GD = MIGRAZIONE / "DECISIONI_GAME_DESIGN.md"
TEC = MIGRAZIONE / "DECISIONI_TECNICHE.md"
INDICE = MIGRAZIONE / "DECISIONI.md"
SCELTE_DIR = MIGRAZIONE / "scelte"          # le scelte tecniche, un file per blocco (dopo /rime)
CLAUDE_MD = RADICE / "CLAUDE.md"
GUIDA = MIGRAZIONE / "GUIDA_PER_LE_CONVERSAZIONI.md"
DOMANDE = MIGRAZIONE / "DOMANDE_IN_SOSPESO.md"    # il registro delle domande, studi e spec compresi (D460)
# Testi che non si riscrivono (CLAUDE.md §3): un percorso di codice che non c'è più, lì, è storia.
IMMUTABILI = (GD, TEC, MIGRAZIONE / "INVENTARI.md")

# Budget (seme provvisorio: si cambiano qui). Fonte: le pratiche di Anthropic sul CLAUDE.md (corto, solo ciò che vale
# per ogni sessione, il resto per rimando) e la regola della guida stessa (§7: non oltre 100 righe).
BUDGET_CLAUDE_MD_RIGHE = 200
BUDGET_GUIDA_RIGHE = 100
BUDGET_SCELTA_CARATTERI = 600

# Documenti di storia: i loro rimandi rotti sono voluti (D263: ciò che è chiuso resta come storia).
STORIA = ("docs/migrazione/archivio/", "docs/artefatti/", "docs/sessioni/", "reports/", "research_notes/",
          "docs/proposte/", "statisfy/", "mockup/", ".claude/worktrees/",
          "docs/migrazione/RIME.md")   # il registro dei giri cita di proposito i rimandi che ha corretto
# La skill che usa questo controllo cita di proposito esempi di rimandi rotti.
ESCLUSI = (".claude/skills/rime/",)

RE_TITOLO_D = re.compile(r"^#{2,3} (D\d+(?:-[TP])?)\b", re.M)
RE_INDICE_D = re.compile(r"^\| (D\d+) \|", re.M)
RE_CITA_D = re.compile(r"(?<![\w/#-])D(\d{1,4})(-[TP])?(?![\w])")
RE_SCELTA = re.compile(r"^(\d{1,4})\. ", re.M)
RE_SCELTA_ARCHIVIO = re.compile(r"^\*\*(\d{3,4}) — ", re.M)   # il formato dei file di passo in archivio/
RE_SEGUENTI = re.compile(r"D\d+ e seguent")
RE_CITA_SCELTA = re.compile(r"[Ss]celt[ae](?: tecnic[ah]e)? ((?:\d{1,4}(?:[–-]\d{1,4})?)(?:(?:, | e |,)\d{1,4}(?:[–-]\d{1,4})?)*)")
RE_LINK = re.compile(r"\]\(([^)#\s]+?)(?:#[^)]*)?\)")
RE_CODICE = re.compile(r"`((?:backend/)?app/[\w/]+\.py)(?::(\d+))?")
RE_PERCORSO = re.compile(r"`((?:docs|backend|frontend|\.claude)/[^`*?<>…{}]+\.(?:md|py|ts|tsx|json|html))`")

RE_STUDIO = re.compile(r"^(?:SPEC|STUDIO)_.+\.md$")
RE_TITOLO_DOMANDE = re.compile(r"^#{2,3} .*\bdomande per l'autore\b", re.M | re.I)


@dataclass
class Riga:
    livello: str      # rotto | avviso
    categoria: str
    dove: str         # file:riga
    cosa: str


def _rel(p: pathlib.Path) -> str:
    return p.relative_to(RADICE).as_posix()


def _storia(rel: str) -> bool:
    return rel.startswith(STORIA)


def _immutabile(p: pathlib.Path) -> bool:
    return p in IMMUTABILI or (p.parent == SCELTE_DIR and p.name != "INDICE.md")


def _riga(testo: str, pos: int) -> int:
    return testo.count("\n", 0, pos) + 1


def _leggi(p: pathlib.Path) -> str:
    return p.read_text(encoding="utf-8", errors="replace")


def file_della_base() -> list[pathlib.Path]:
    """I testi che la base contiene: markdown, codice, test, regole e skill di Claude."""
    out = []
    for pat in ("**/*.md", "backend/app/**/*.py", "backend/tests/**/*.py", "backend/scripts/**/*.py",
                "frontend/src/**/*.ts", "frontend/src/**/*.tsx"):
        for p in RADICE.glob(pat):
            rel = _rel(p)
            if any(x in rel for x in ("node_modules/", ".venv/", "/dist/", ".git/")) or rel.startswith(ESCLUSI):
                continue
            out.append(p)
    return sorted(set(out))


def scelte_registrate() -> dict[int, list[str]]:
    """Numero di scelta → dove è scritta (più di un posto = numero doppio)."""
    dove: dict[int, list[str]] = defaultdict(list)
    fonti = []
    testo = _leggi(TEC)
    i = testo.find("\n## Scelte tecniche")
    if i >= 0:
        j = testo.find("\n## ", i + 5)
        fonti.append((TEC, testo, i, j if j >= 0 else len(testo)))
    if SCELTE_DIR.is_dir():
        for p in sorted(SCELTE_DIR.glob("*.md")):
            t = _leggi(p)
            fonti.append((p, t, 0, len(t)))
    for p, t, a, b in fonti:
        for m in RE_SCELTA.finditer(t, a, b):
            dove[int(m.group(1))].append(f"{_rel(p)}:{_riga(t, m.start())}")
    # I file di passo (archivio/) hanno la versione lunga delle scelte. Valgono come registro solo per i numeri che il
    # registro non ha; due file di passo che usano lo stesso numero per due scelte diverse sono un numero riusato.
    in_archivio: dict[int, list[tuple[str, str]]] = defaultdict(list)
    for p in sorted((MIGRAZIONE / "archivio").glob("*.md")):
        t = _leggi(p)
        for m in RE_SCELTA_ARCHIVIO.finditer(t):
            titolo = t[m.end():t.find("\n", m.end())][:60]
            in_archivio[int(m.group(1))].append((f"{_rel(p)}:{_riga(t, m.start())}", titolo))
    for n, voci in in_archivio.items():
        if n in dove:
            continue
        dove[n].append(voci[0][0])
        if len({v[1] for v in voci}) > 1:
            RIUSATI[n] = [v[0] for v in voci]
    return dove


RIUSATI: dict[int, list[str]] = {}   # numero → i file di passo che lo usano per scelte diverse


def testo_delle_scelte() -> list[tuple[str, int, str]]:
    """(dove, numero, testo) di ogni scelta, per misurarne la lunghezza."""
    out = []
    fonti = []
    t = _leggi(TEC)
    i = t.find("\n## Scelte tecniche")
    if i >= 0:
        j = t.find("\n## ", i + 5)
        fonti.append((TEC, t[i:j if j >= 0 else len(t)], _riga(t, i)))
    if SCELTE_DIR.is_dir():
        for p in sorted(SCELTE_DIR.glob("*.md")):
            fonti.append((p, _leggi(p), 1))
    for p, blocco, base in fonti:
        ms = list(RE_SCELTA.finditer(blocco))
        for k, m in enumerate(ms):
            fine = ms[k + 1].start() if k + 1 < len(ms) else len(blocco)
            pezzo = blocco[m.start():fine]
            pezzo = re.split(r"\n(?=#|---|\n[^\s\d])", pezzo)[0]
            out.append((f"{_rel(p)}:{base + _riga(blocco, m.start()) - 1}", int(m.group(1)), pezzo.strip()))
    return out


def documenti_vivi() -> list[pathlib.Path]:
    """I markdown di docs/ che non sono storia."""
    return [p for p in sorted((RADICE / "docs").glob("**/*.md")) if not _storia(_rel(p))]


def omonimi(documenti: list[pathlib.Path]) -> list[Riga]:
    """Due documenti vivi con lo stesso nome: citati per nome, non si sa quale dei due."""
    per_nome: dict[str, list[pathlib.Path]] = defaultdict(list)
    for p in documenti:
        per_nome[p.name.lower()].append(p)
    return [Riga("rotto", "documento_omonimo", p.as_posix(), f"stesso nome di {ps[0].as_posix()}")
            for ps in per_nome.values() for p in ps[1:]]


def fuori_registro(documenti: dict[pathlib.Path, str], registro: pathlib.Path, testo: str) -> list[Riga]:
    """Gli studi, le spec e i documenti con «Domande per l'autore» che il registro delle domande non collega."""
    collegati = {(registro.parent / urllib.parse.unquote(m.group(1))).resolve() for m in RE_LINK.finditer(testo)}
    return [Riga("rotto", "domande_fuori_registro", p.as_posix(), f"manca in {registro.name}")
            for p, t in documenti.items()
            if p != registro and (RE_STUDIO.match(p.name) or RE_TITOLO_DOMANDE.search(t))
            and p.resolve() not in collegati]


def controlla() -> list[Riga]:
    righe: list[Riga] = []
    gd, tec, ind = _leggi(GD), _leggi(TEC), _leggi(INDICE)

    # 1. Le decisioni: intestazioni, doppioni, indice.
    titoli: dict[str, list[str]] = defaultdict(list)
    i = tec.find("\n## Scelte tecniche")
    j = tec.find("\n## ", i + 5) if i >= 0 else -1
    tec_titoli = tec[:i] + "\n" * tec.count("\n", i, j) + tec[j:] if i >= 0 and j >= 0 else tec
    for p, t in ((GD, gd), (TEC, tec_titoli)):
        for m in RE_TITOLO_D.finditer(t):
            titoli[m.group(1)].append(f"{_rel(p)}:{_riga(t, m.start())}")
    for d, dove in titoli.items():
        per_file = Counter(x.split(":")[0] for x in dove)
        for f, n in per_file.items():
            if n > 1:
                righe.append(Riga("rotto", "decisione_doppia", f, f"{d} ha {n} intestazioni"))
    base = {re.sub(r"-[TP]$", "", d) for d in titoli}
    indice = {m.group(1): _riga(ind, m.start()) for m in RE_INDICE_D.finditer(ind)}
    for d, r in indice.items():
        if d not in base:
            righe.append(Riga("rotto", "indice_senza_decisione", f"{_rel(INDICE)}:{r}", d))
    for d in sorted(base - set(indice), key=lambda x: int(x[1:])):
        righe.append(Riga("rotto", "decisione_fuori_indice", titoli.get(d, titoli.get(d + "-T", ["?"]))[0], d))
    massimo = max(int(d[1:]) for d in base)

    scelte = scelte_registrate()
    for n, dove in scelte.items():
        if len(dove) > 1:
            righe.append(Riga("rotto", "scelta_doppia", dove[1], f"scelta {n} anche in {dove[0]}"))
    noti = set()
    if (SCELTE_DIR / "INDICE.md").exists():
        t = _leggi(SCELTE_DIR / "INDICE.md")
        k = t.find("\n## Numeri riusati")
        if k >= 0:
            noti = {int(x) for x in re.findall(r"(?m)^\| (\d{1,4}) \|", t[k:])}
    for n, dove in sorted(RIUSATI.items()):
        if n in noti:
            continue      # documentato nell'indice delle scelte: i rimandi dicono di quale blocco parlano
        righe.append(Riga("rotto", "numero_riusato", dove[1], f"scelta {n} anche in {dove[0]}, con un altro testo"))

    # 2. I rimandi, in ogni testo della base.
    for p in file_della_base():
        rel = _rel(p)
        t = _leggi(p)
        storia = _storia(rel)
        livello = "avviso" if storia else "rotto"
        for m in RE_CITA_D.finditer(t):
            if RE_SEGUENTI.match(t, m.start()):
                # «D569 e seguenti»: il posto per decisioni future. Rotto se quel numero è già stato preso.
                if int(m.group(1)) <= massimo:
                    righe.append(Riga(livello, "prenotazione_occupata", f"{rel}:{_riga(t, m.start())}",
                                      f"D{m.group(1)} e seguenti, ma D{massimo} esiste già"))
                continue
            n, suff = int(m.group(1)), m.group(2) or ""
            d = f"D{n}"
            if n == 0 or n > massimo + 0:
                if n > massimo:
                    righe.append(Riga(livello, "decisione_inesistente", f"{rel}:{_riga(t, m.start())}", d + suff))
            elif suff and (d + suff) not in titoli and d in base:
                righe.append(Riga(livello, "parte_inesistente", f"{rel}:{_riga(t, m.start())}", d + suff))
            elif d not in base:
                righe.append(Riga(livello, "decisione_inesistente", f"{rel}:{_riga(t, m.start())}", d))
        if scelte:
            for m in RE_CITA_SCELTA.finditer(t):
                for pezzo in re.split(r", | e |,", m.group(1)):
                    a, _, b = pezzo.replace("–", "-").partition("-")
                    lo, hi = int(a), int(b or a)
                    if hi < lo:
                        continue
                    if not any(lo <= k <= hi for k in scelte):
                        righe.append(Riga(livello, "scelta_inesistente", f"{rel}:{_riga(t, m.start())}",
                                          f"scelta {pezzo}"))
        if p.suffix == ".md":
            for m in RE_LINK.finditer(t):
                dest = urllib.parse.unquote(m.group(1))
                if re.match(r"^[a-z]+:", dest) or dest.startswith("/"):
                    continue
                if not (p.parent / dest).exists():
                    righe.append(Riga(livello, "link_rotto", f"{rel}:{_riga(t, m.start())}", dest))
            liv_codice = "avviso" if _immutabile(p) or storia else "rotto"
            for m in RE_CODICE.finditer(t):
                cam = m.group(1)
                f = RADICE / (cam if cam.startswith("backend/") else "backend/" + cam)
                if not f.exists():
                    righe.append(Riga(liv_codice, "codice_inesistente", f"{rel}:{_riga(t, m.start())}", cam))
                elif m.group(2) and int(m.group(2)) > _leggi(f).count("\n") + 1:
                    righe.append(Riga(liv_codice, "riga_inesistente", f"{rel}:{_riga(t, m.start())}",
                                      f"{cam}:{m.group(2)}"))

        if p.suffix in (".md", ".py", ".ts", ".tsx"):
            for m in RE_PERCORSO.finditer(t):
                if not (RADICE / m.group(1)).exists():
                    liv = "avviso" if _immutabile(p) or storia else "rotto"
                    righe.append(Riga(liv, "percorso_inesistente", f"{rel}:{_riga(t, m.start())}", m.group(1)))

    # 3. I documenti vivi: un nome solo, e le loro domande nel registro.
    vivi = documenti_vivi()
    for x in omonimi(vivi) + fuori_registro({p: _leggi(p) for p in vivi}, DOMANDE, _leggi(DOMANDE)):
        x.dove = _rel(pathlib.Path(x.dove))
        x.cosa = x.cosa.replace(RADICE.as_posix() + "/", "")
        righe.append(x)

    # 4. I budget.
    n = _leggi(CLAUDE_MD).count("\n")
    if n > BUDGET_CLAUDE_MD_RIGHE:
        righe.append(Riga("avviso", "budget_claude_md", "CLAUDE.md", f"{n} righe (budget {BUDGET_CLAUDE_MD_RIGHE})"))
    n = _leggi(GUIDA).count("\n")
    if n > BUDGET_GUIDA_RIGHE:
        righe.append(Riga("avviso", "budget_guida", _rel(GUIDA), f"{n} righe (budget {BUDGET_GUIDA_RIGHE})"))
    for dove, num, testo in testo_delle_scelte():
        if len(testo) > BUDGET_SCELTA_CARATTERI:
            righe.append(Riga("avviso", "scelta_lunga", dove, f"scelta {num}: {len(testo)} caratteri"))
    return righe


def riepilogo(righe: list[Riga]) -> dict:
    c = Counter((r.livello, r.categoria) for r in righe)
    return {f"{l}/{k}": n for (l, k), n in sorted(c.items())}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tutto", action="store_true", help="ogni riga trovata")
    ap.add_argument("--json", action="store_true", help="righe e riepilogo in JSON")
    ap.add_argument("--categoria", help="solo questa categoria")
    a = ap.parse_args(argv)
    righe = controlla()
    if a.categoria:
        righe = [r for r in righe if r.categoria == a.categoria]
    if a.json:
        json.dump({"riepilogo": riepilogo(righe), "righe": [asdict(r) for r in righe]}, sys.stdout,
                  ensure_ascii=False, indent=1)
        return 0
    for k, n in riepilogo(righe).items():
        print(f"{n:6d}  {k}")
    if a.tutto:
        for r in righe:
            print(f"{r.livello:6s} {r.categoria:24s} {r.dove}  {r.cosa}")
    return 1 if any(r.livello == "rotto" for r in righe) else 0


if __name__ == "__main__":
    raise SystemExit(main())
