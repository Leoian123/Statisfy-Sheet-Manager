"""**Il calendario** (D379, D380, D382; studio del calendario, passo 2): una **lettura** di ciò che è datato
sull'orologio della campagna, raccolta da chi lo possiede, mostrata a chi lo può vedere. Nessun dato copiato: ogni
sistema registra una **fonte** (`registra_fonte(nome, fn)`), una funzione `fn(db, finestra, lettore) -> [voce]` che
legge le sue tabelle nella finestra e chiede alla visione (`lettore.conosce`, D382) che cosa chi guarda sa. Le fonti
di oggi: missioni (partecipazioni e scadenze), inneschi ed eventi (D383), regni (mandati, vassallaggi, relazioni, storia, posizioni),
reputazione. Un sistema nuovo aggiunge una fonte e compare nel calendario senza toccarlo.

**Una voce** ha sempre la stessa forma (`voce`): {chiave, ora, fine, genere, dato: {tipo, id} (il dato della visione,
quello che il Master rivela), testo, entita: [{tipo, id, nome}], stato, quando, data, data_fine}. `ora` e `fine` sono
secondi dell'orologio; `data` la loro lettura nei calendari (app/calendari.py). `quando`: passato, in_corso o futuro
rispetto all'adesso; `stato` lo dice la fonte (scaduto, scattato, chiuso…). Una voce con `fine` è un intervallo (un
vassallaggio, una relazione): entra nella finestra se la tocca.

La lettura (`leggi`) prende una finestra [da, a] (al massimo `SPAN_MAX`), chi guarda (un `visione.Lettore`: il
Master vede tutto) e filtri facoltativi (generi, entità). Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from sqlalchemy.orm import Session

from .mech import CD_SECONDI

GIORNO = CD_SECONDI["giorni"]  # D524: le unità di tempo stanno in app/mech.py
ANNO = CD_SECONDI["anni"]
SPAN_MAX = 50 * ANNO          # la finestra più lunga che si legge in una volta
RICORRENZE_MAX = 1000         # le volte di un innesco ricorrente dentro una finestra
VOCI_MAX = 3000               # oltre, la lettura si tronca (`troncato`)
PRIMA_S = 30 * GIORNO         # la finestra di partenza: un mese prima dell'adesso…
DOPO_S = 90 * GIORNO          # …e tre mesi dopo

GENERI = ("missione", "scadenza", "obiettivo", "innesco", "evento", "mandato", "vassallaggio", "relazione",
          "storia", "reputazione", "posizione", "sessione", "routine")
MISURE = ("reputazione", "possedimenti")  # i delta che le fonti conoscono (D387)


class CalendarioNonValido(ValueError):
    """Una lettura chiesta male (finestra, filtri)."""


@dataclass(frozen=True)
class Finestra:
    da: int
    a: int
    adesso: int

    def tocca(self, ora: int, fine: int | None = None, *, aperta: bool = False) -> bool:
        """Un istante (`fine` None e non `aperta`) o un intervallo [ora, fine] (`aperta`: senza fine) dentro la
        finestra."""
        if ora > self.a:
            return False
        if aperta and fine is None:
            return True
        return (fine if fine is not None else ora) >= self.da


FONTI: list[tuple[str, Callable]] = []


def registra_fonte(nome: str, fn: Callable) -> None:
    """Una fonte del calendario: `fn(db, finestra, lettore) -> [voce]`. Registrare due volte lo stesso nome non fa
    nulla (i moduli si possono ricaricare)."""
    if not any(n == nome for n, _ in FONTI):
        FONTI.append((nome, fn))


def voce(db: Session, ora: int, genere: str, *, dato: tuple[str, int], testo: str, fine: int | None = None,
         entita: list[dict] | None = None, stato: str = "", delta: list[dict] | None = None) -> dict:
    """La forma unica di una voce (vedi il modulo). Le entità senza nome lo prendono da qui. `delta` (D387): ciò che
    la voce cambia e la fonte conosce, [{entita: {tipo, id, nome}, misura, verso: {tipo, id, nome} | None, valore}]
    (la reputazione di un PG verso qualcuno, un possedimento che passa di mano): lo somma il confronto delle
    porzioni (app/porzioni.py)."""
    if genere not in GENERI:
        raise CalendarioNonValido(f"Genere sconosciuto: {genere}.")
    from . import inneschi  # import locale: inneschi registra una fonte qui
    ents = []
    for e in entita or []:
        if e.get("id") is None:
            continue
        ents.append({"tipo": e["tipo"], "id": e["id"],
                     "nome": e.get("nome") or inneschi.nome_entita(db, _tipo_innesco(e["tipo"]), e["id"])})
    return {"chiave": f"{dato[0]}:{dato[1]}:{int(ora)}", "ora": int(ora), "fine": None if fine is None else int(fine),
            "genere": genere, "dato": {"tipo": dato[0], "id": dato[1]}, "testo": testo, "entita": ents,
            "stato": stato, "delta": [d for d in delta or [] if d.get("entita") and d["misura"] in MISURE]}


def _tipo_innesco(tipo: str) -> str:
    """inneschi.nome_entita chiama «organizzazione» ciò che qui si chiama «regno» (come le rotte dei regni)."""
    return "organizzazione" if tipo == "regno" else tipo


def adesso_del_lettore(db: Session, lettore: Any) -> int:
    """D472: l'adesso di chi guarda. Un PG (o il Master che guarda come un PG) legge al presente del PG
    (app/presenti.py); il Master all'orologio della campagna."""
    from . import tempo
    from .models import Character
    oss = getattr(lettore, "oss", None)
    if isinstance(oss, Character):
        from . import presenti
        return presenti.presente(db, oss)
    return tempo.ora_di_gioco(db)


def finestra(db: Session, da: int | None, a: int | None, adesso: int | None = None) -> Finestra:
    from . import tempo
    adesso = tempo.ora_di_gioco(db) if adesso is None else int(adesso)
    da = adesso - PRIMA_S if da is None else int(da)
    a = adesso + DOPO_S if a is None else int(a)
    da = max(0, da)
    if a < da:
        raise CalendarioNonValido("La finestra finisce prima di cominciare.")
    if a - da > SPAN_MAX:
        raise CalendarioNonValido(f"Una finestra lunga al massimo {SPAN_MAX // ANNO} anni di gioco.")
    return Finestra(da, a, adesso)


def _quando(v: dict, adesso: int) -> str:
    if v["ora"] > adesso:
        return "futuro"
    if v["fine"] is None:
        return "in_corso" if v.get("aperta") else "passato"
    return "in_corso" if v["fine"] > adesso else "passato"


def leggi(db: Session, lettore: Any, *, da: int | None = None, a: int | None = None,
          generi: list[str] | None = None, entita: list[tuple[str, int]] | None = None) -> dict:
    """**La lettura unica** (D382): {adesso, da, a, voci, troncato}. Le voci in ordine di ora; ognuna con la data
    letta nei calendari. `generi` e `entita` filtrano (una voce passa se tocca una delle entità)."""
    from . import calendari
    from . import eventi, inneschi, missioni, regni, reputazione, sessioni  # noqa: F401 (le fonti si registrano)
    f = finestra(db, da, a, adesso_del_lettore(db, lettore))  # D472: il presente di chi guarda
    for g in generi or []:
        if g not in GENERI:
            raise CalendarioNonValido(f"Genere sconosciuto: {g} (oggi: {', '.join(GENERI)}).")
    voci: list[dict] = []
    for nome, fn in FONTI:
        voci += fn(db, f, lettore)
    if not getattr(lettore, "master", False):
        # D489: i regni nascosti che chi guarda non conosce sono «????» (entità, testi, ciò che una voce cambia),
        # prima del filtro per entità: non si cerca un regno che non si conosce
        voci = regni.maschera(voci, lettore.regni_ignoti())
    if generi:
        voci = [v for v in voci if v["genere"] in generi]
    if entita:
        cerca = set(entita)
        voci = [v for v in voci if any((e["tipo"], e["id"]) in cerca for e in v["entita"])]
    voci.sort(key=lambda v: (v["ora"], v["genere"], v["chiave"]))
    troncato = len(voci) > VOCI_MAX
    voci = voci[:VOCI_MAX]
    for v in voci:
        v["quando"] = _quando(v, f.adesso)
        v.pop("aperta", None)
        v["data"] = calendari.leggi(db, v["ora"])
        v["data_fine"] = calendari.leggi(db, v["fine"]) if v["fine"] is not None else None
    return {"adesso": calendari.leggi(db, f.adesso), "da": f.da, "a": f.a, "voci": voci, "troncato": troncato}


def intervallo(v: dict, fine: int | None) -> dict:
    """Una voce che dura ancora (senza fine): resta «in corso» finché la fine non c'è."""
    if fine is None:
        v["aperta"] = True
    return v


def ricorrenze(prima: int, ogni: int | None, f: Finestra) -> list[int]:
    """Le ore di qualcosa che accade a `prima` e poi ogni `ogni` secondi, dentro la finestra (al massimo
    `RICORRENZE_MAX`)."""
    if ogni is None or ogni <= 0:
        return [prima] if f.da <= prima <= f.a else []
    k = 0 if prima >= f.da else -(-(f.da - prima) // ogni)
    out = []
    ora = prima + k * ogni
    while ora <= f.a and len(out) < RICORRENZE_MAX:
        out.append(ora)
        ora += ogni
    return out
