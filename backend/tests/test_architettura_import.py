"""**Il grafo degli import di `app/`** (scelte tecniche 5800–5802): un cricchetto, non una regola del gioco.

Il nucleo è ciò che tutti leggono: i modelli, il quadro delle regole, il catalogo, le meccaniche, la memoria per
sessione. Il dominio sta sopra: status, risorse, tempo, sessioni, scontro, missioni. Il nucleo **non importa il
dominio**, nemmeno con un import dentro una funzione: se lo fa, il ciclo che parte dai modelli torna a comprendere
quasi tutta l'applicazione (83 moduli prima di app/adesso.py e app/catena.py).

Il test legge i file con `ast`, senza importarli, e conta anche gli import dentro le funzioni (che nascondono un ciclo
senza toglierlo). Tre controlli:
- il nucleo è chiuso: nessun suo modulo importa un modulo fuori da `NUCLEO`;
- il ciclo più grande fra i moduli non supera `CICLO_MAX`;
- gli import dentro le funzioni non superano `DIFFERITI_MAX`.

Le due soglie sono un cricchetto: si abbassano quando un lavoro le migliora, non si alzano per far passare un
cambiamento. Chi deve aggiungere un modulo al nucleo lo aggiunge a `NUCLEO` dicendo perché nel commit.
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "app"

# I moduli del nucleo (nomi relativi ad `app`). Un modulo qui può importare solo moduli qui.
NUCLEO = frozenset({
    "adesso", "applicazione", "attori", "calcolo", "catalogo", "catena", "config", "db", "derivabili", "derivate",
    "errors", "estremi", "mech", "memo", "models", "png.dati", "quadro", "quando", "rarita", "regole", "rules",
    "tipi_danno", "tipi_voce",
})
CICLO_MAX = 55
DIFFERITI_MAX = 392


def _moduli() -> dict[str, Path]:
    out = {}
    for p in APP.rglob("*.py"):
        if "__pycache__" in p.parts:
            continue
        nome = ".".join(p.relative_to(APP).with_suffix("").parts)
        if nome.endswith("__init__"):
            nome = nome[: -len("__init__")].rstrip(".")
        out[nome] = p
    return out


def _import(mods: dict[str, Path]) -> tuple[dict[str, set[str]], int]:
    """{modulo: moduli di `app` che importa, in cima o dentro una funzione} e il numero degli import dentro le
    funzioni che indicano un modulo di `app`."""
    archi: dict[str, set[str]] = {}
    differiti = 0
    for nome, p in mods.items():
        albero = ast.parse(p.read_text(encoding="utf8"))
        pacchetto = nome if p.name == "__init__.py" else nome.rpartition(".")[0]
        in_cima = {id(n) for n in albero.body}
        archi[nome] = set()
        for n in ast.walk(albero):
            bersagli = []
            if isinstance(n, ast.ImportFrom):
                if n.level:
                    parti = pacchetto.split(".") if pacchetto else []
                    base = parti[: len(parti) - n.level + 1]
                    radice = ".".join(base + ([n.module] if n.module else []))
                elif n.module and (n.module == "app" or n.module.startswith("app.")):
                    radice = n.module[4:]
                else:
                    continue
                for a in n.names:
                    pieno = f"{radice}.{a.name}" if radice else a.name
                    bersagli.append(pieno if pieno in mods else radice)
            elif isinstance(n, ast.Import):
                bersagli = [a.name[4:] for a in n.names if a.name.startswith("app.")]
            bersagli = [b for b in bersagli if b in mods and b != nome]
            if bersagli and id(n) not in in_cima:
                differiti += 1
            archi[nome].update(bersagli)
    return archi, differiti


def _ciclo_piu_grande(archi: dict[str, set[str]]) -> set[str]:
    """La componente fortemente connessa più grande (Tarjan)."""
    sys.setrecursionlimit(max(sys.getrecursionlimit(), 10_000))
    indice: dict[str, int] = {}
    basso: dict[str, int] = {}
    pila: list[str] = []
    in_pila: set[str] = set()
    migliore: set[str] = set()

    def visita(v: str) -> None:
        nonlocal migliore
        indice[v] = basso[v] = len(indice)
        pila.append(v)
        in_pila.add(v)
        for w in archi[v]:
            if w not in indice:
                visita(w)
                basso[v] = min(basso[v], basso[w])
            elif w in in_pila:
                basso[v] = min(basso[v], indice[w])
        if basso[v] == indice[v]:
            comp = set()
            while True:
                w = pila.pop()
                in_pila.discard(w)
                comp.add(w)
                if w == v:
                    break
            if len(comp) > len(migliore):
                migliore = comp

    for v in archi:
        if v not in indice:
            visita(v)
    return migliore


def test_il_nucleo_non_importa_il_dominio():
    mods = _moduli()
    archi, _ = _import(mods)
    assert NUCLEO <= set(mods), f"Moduli del nucleo che non esistono più: {sorted(NUCLEO - set(mods))}"
    fuori = sorted(f"app/{a.replace('.', '/')}.py importa app.{b}" for a in NUCLEO for b in archi[a] if b not in NUCLEO)
    assert not fuori, "Il nucleo importa il dominio:\n" + "\n".join(fuori)


def test_il_ciclo_piu_grande_non_cresce():
    archi, _ = _import(_moduli())
    ciclo = _ciclo_piu_grande(archi)
    assert len(ciclo) <= CICLO_MAX, (f"Il ciclo più grande degli import ha {len(ciclo)} moduli (massimo {CICLO_MAX}): "
                                     f"{sorted(ciclo)}")
    assert not ciclo & NUCLEO, f"Il nucleo è finito nel ciclo grande: {sorted(ciclo & NUCLEO)}"


def test_gli_import_dentro_le_funzioni_non_crescono():
    _, differiti = _import(_moduli())
    assert differiti <= DIFFERITI_MAX, (f"{differiti} import dentro una funzione (massimo {DIFFERITI_MAX}): un import "
                                        f"locale nasconde un ciclo senza toglierlo. Se il nuovo modulo sta sopra, "
                                        f"importalo in cima.")
