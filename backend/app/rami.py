"""**Il ramo d'abilità proposto per una fonte** (D515, blocco 2: P-7 dello studio dei preset; risposta 9; D6, D13, D20).

Un'abilità di contesto che il catalogo non ha ancora («Forgia: Tempra nel gelo», per chi vive a Frostland) è un
**ramo** di una skill che c'è (`deriva_da`, D20) concesso da una fonte (app/concessioni.py, app/fonti_mondo.py). Non
nasce mai da sola: il catalogo non si riempie di abbozzi a ogni PNG generato.

- **Solo su richiesta del Master** («Proponi un ramo»): `bozza` scrive l'abbozzo (un nome proposto, la concessione
  come la propone il tipo di fonte), senza toccare nulla. Il Master lo ritocca e lo propone.
- **Una richiesta di decisione** (D13, tipo `ramo`): `proponi` la apre; accettarla (anche modificata) è l'unica via
  per cui il ramo entra nel catalogo e la fonte comincia a concederlo (`_esegui`). Rifiutata, non resta nulla.
- **Il contratto per un assistente o un LLM** (D496): la stessa richiesta, strutturata, per più rami insieme, **tutto
  o niente**, con `prova` (si controlla e si mostra, poi si annulla) e il vocabolario (`vocabolario`: le skill da cui
  derivare, i tipi di fonte e le fonti che concedono, i modi). Ogni riferimento è un id; nome e descrizione sono ciò
  che la richiesta propone. Nessun LLM nel programma: c'è il contratto (D14).

Questo modulo non scrive tabelle di altri: l'abilità nasce da app/abilita.py, la concessione da app/concessioni.py, la
richiesta da app/decisioni.py.
"""
from __future__ import annotations


from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import abilita as AB
from . import concessioni as CN
from . import decisioni
from .models import Abilita, Ticket, User, Voce

TIPO = "ramo"
MAX_RAMI = 20


class RamoNonValido(decisioni.DecisioneNonValida):
    """Il ramo non si può proporre o eseguire: il messaggio dice perché."""


class _C(BaseModel):
    model_config = ConfigDict(extra="forbid")


class FonteRif(_C):
    """La fonte in modo generico (risposta 8): il tipo registrato e l'id (`concessioni.fonte_per`)."""
    tipo: str = Field(min_length=1, max_length=30)
    id: int


class ConcessioneRamo(_C):
    """Come la fonte concede il ramo: `vincolata` (vuota = la proposta del tipo di fonte, risposta 1), il grado di
    partenza (vuoto = I), quando vale per una fonte con stati (`vale_se`: vuoto = il primo), il limite di consegne."""
    vincolata: bool | None = None
    grado: int | None = Field(None, ge=1, le=CN.GRADO_MAX)
    vale_se: str | None = Field(None, max_length=20)
    limite_consegne: int | None = Field(None, ge=1, le=CN.LIMITE_MAX)


class ContenutoRamo(_C):
    """Il ramo proposto: nome e descrizione (testo: ciò che si propone), la skill da cui deriva (per id), la
    categoria (vuota = quella della madre), la fonte che lo concede e come."""
    nome: str = Field(min_length=2, max_length=120)
    descrizione: str = Field("", max_length=4000)
    deriva_da_id: int
    categoria_id: int | None = None
    fonte: FonteRif
    concessione: ConcessioneRamo = Field(default_factory=ConcessioneRamo)


def _madre(db: Session, aid: int) -> Abilita:
    a = AB.per_id(db, aid)
    if a is None or a.sottotipo != "skill":
        raise RamoNonValido(f"deriva_da_id {aid}: non è una skill del catalogo (un ramo deriva da una skill, D20).")
    if a.voce.stato == "archiviata":
        raise RamoNonValido(f"«{a.voce.nome}» è archiviata nel catalogo.")
    return a


def _fonte(db: Session, f: FonteRif) -> Voce | CN.FonteEsterna:
    try:
        return CN.fonte_per(db, f.tipo, f.id)
    except CN.ConcessioneNonValida as e:
        raise RamoNonValido(str(e)) from None


def _controlla(db: Session, c: ContenutoRamo) -> tuple[Abilita, Voce | CN.FonteEsterna]:
    """Le regole del ramo sullo stato di adesso: la madre, il nome libero, la categoria, la fonte, la concessione."""
    madre = _madre(db, c.deriva_da_id)
    if AB.per_nome(db, "skill", c.nome) is not None:
        raise RamoNonValido(f"Nel catalogo c'è già una skill «{c.nome.strip()}»: se è il ramo giusto concedila dalla "
                            "fonte, altrimenti cambia nome.")
    if c.categoria_id is not None and not any(k["id"] == c.categoria_id for k in AB.categorie(db)):
        raise RamoNonValido(f"categoria_id {c.categoria_id}: non è una categoria delle skill.")
    fonte = _fonte(db, c.fonte)
    try:
        CN.vale_se_di(fonte, c.concessione.vale_se, CN.ConcessioneNonValida)
    except CN.ConcessioneNonValida as e:
        raise RamoNonValido(str(e)) from None
    if c.concessione.grado is not None and c.concessione.grado > CN.PA.x_di(madre):
        raise RamoNonValido(f"Il grado di partenza non supera il grado che chiude il ciclo ({CN.PA.x_di(madre)}).")
    if len(CN.di_fonte(db, fonte)) >= CN.MAX_RIGHE:
        raise RamoNonValido(f"«{fonte.nome}» concede già {CN.MAX_RIGHE} cose: il massimo per fonte.")
    return madre, fonte


def _nome_libero(db: Session, base: str, presi: set[str] = frozenset()) -> str:
    base = base[:CN.NOME_MAX - 6].rstrip()
    nome, n = base, 1
    while AB.per_nome(db, "skill", nome) is not None or nome.casefold() in presi:
        n += 1
        nome = f"{base} ({n})"
    return nome


def bozza(db: Session, fonte: dict, deriva_da_id: int) -> dict:
    """**L'abbozzo del ramo** («Proponi un ramo», solo su richiesta): il nome proposto («Forgia: Frostland»), la
    descrizione vuota da scrivere, la categoria della madre, la concessione come la propone il tipo di fonte
    (vincolata o no, il primo stato). Non scrive nulla: è il contenuto da ritoccare e poi proporre."""
    f = FonteRif.model_validate(fonte)
    madre = _madre(db, deriva_da_id)
    v = _fonte(db, f)
    stati = CN.stati_di(f.tipo)
    return ContenutoRamo(nome=_nome_libero(db, f"{madre.voce.nome}: {v.nome}"), descrizione="",
                         deriva_da_id=madre.voce_id, categoria_id=madre.categoria_id, fonte=f,
                         concessione=ConcessioneRamo(vincolata=CN.vincolata_proposta(f.tipo),
                                                     vale_se=stati[0] if stati else None)).model_dump(mode="json")


def _testo(madre: Abilita, fonte: Voce | CN.FonteEsterna, c: ContenutoRamo) -> str:
    k = c.concessione
    vincolata = k.vincolata if k.vincolata is not None else CN.vincolata_proposta(c.fonte.tipo)
    righe = [f"Un ramo di «{madre.voce.nome}» (D20) che «{fonte.nome}» ({c.fonte.tipo}) concede: «{c.nome.strip()}»."]
    if c.descrizione.strip():
        righe.append(c.descrizione.strip())
    righe.append("Come: " + ", ".join(x for x in (
        f"al grado {k.grado}" if k.grado else "al grado I", CN.NOMI_STATO.get(k.vale_se or "", ""),
        CN.NOMI_VINCOLO[bool(vincolata)],
        f"al massimo {k.limite_consegne} volte per personaggio" if k.limite_consegne else "") if x) + ".")
    righe.append("Accettando, il ramo nasce nel catalogo e la fonte comincia a concederlo a chi la detiene.")
    return "\n\n".join(righe)


def _valida(contenuto: dict) -> ContenutoRamo:
    return decisioni._valida(decisioni._tipo(TIPO), contenuto)  # noqa: SLF001  lo stesso controllo di `proponi`


def proponi(db: Session, user: User, rami: list[dict], *, autore: str = "master") -> list[Ticket]:
    """**Propone i rami, tutto o niente** (D496): ogni ramo si controlla sullo stato di adesso (e con gli altri della
    stessa richiesta: due rami non hanno lo stesso nome); uno rifiutato ferma tutti, e il messaggio dice quale. Per
    ognuno nasce una richiesta di decisione in attesa. `autore` = `master`, o `modello` per un LLM che lavora per lui.
    Chi chiama annulla la transazione se una riga è rifiutata o se è una prova."""
    if autore not in ("master", "modello"):
        raise RamoNonValido("Un ramo lo propone il Master, o un modello che lavora per lui.")
    if not rami:
        raise RamoNonValido("Nessun ramo da proporre.")
    if len(rami) > MAX_RAMI:
        raise RamoNonValido(f"Al massimo {MAX_RAMI} rami per volta.")
    presi: set[str] = set()
    out: list[Ticket] = []
    for i, grezzo in enumerate(rami, 1):
        dove = f"Ramo {i} di {len(rami)}: " if len(rami) > 1 else ""
        try:
            c = _valida(grezzo)
            madre, fonte = _controlla(db, c)
            if c.nome.strip().casefold() in presi:
                raise RamoNonValido(f"«{c.nome.strip()}» compare due volte nella richiesta.")
        except decisioni.DecisioneNonValida as e:
            raise RamoNonValido(dove + str(e)) from None
        presi.add(c.nome.strip().casefold())
        out.append(decisioni.proponi(db, TIPO, c.model_dump(mode="json"), autore_tipo=autore, autore_id=user.id,
                                     titolo=f"Ramo: {madre.voce.nome} → {c.nome.strip()} ({fonte.nome})",
                                     testo=_testo(madre, fonte, c)))
    return out


def _esegui(db: Session, tk: Ticket, c: ContenutoRamo) -> dict:
    """Accettata (anche modificata): nasce il ramo nel catalogo (deriva dalla madre; un abbozzo se non ha descrizione)
    e la fonte lo concede, con le sue concessioni di prima intatte; chi la detiene lo riceve (`concessioni.imposta`)."""
    madre, fonte = _controlla(db, c)
    try:
        ramo = AB.crea(db, "skill", c.nome.strip(), descrizione=c.descrizione.strip() or None,
                       deriva_da_id=madre.voce_id,
                       categoria_id=c.categoria_id if c.categoria_id is not None else madre.categoria_id,
                       creata_da=tk.author_id, abbozzo=not c.descrizione.strip())
        k = c.concessione
        righe = [{k2: r[k2] for k2 in ("id", "oggetto_id", "vincolata", "parametri", "limite_consegne", "vale_se")}
                 for r in CN.di_fonte(db, fonte)]
        righe.append({"oggetto_id": ramo.voce_id, "vincolata": k.vincolata,
                      "parametri": {"grado": k.grado} if k.grado else None,
                      "limite_consegne": k.limite_consegne, "vale_se": k.vale_se})
        note = CN.imposta(db, fonte, righe, applicata_da=tk.author_id)
    except (AB.AbilitaNonValida, CN.ConcessioneNonValida) as e:
        raise RamoNonValido(str(e)) from None
    nuova = next((r["id"] for r in CN.di_fonte(db, fonte) if r["oggetto_id"] == ramo.voce_id), None)
    return {"abilita_id": ramo.voce_id, "nome": ramo.voce.nome, "deriva_da_id": madre.voce_id,
            "fonte": {"tipo": c.fonte.tipo, "id": c.fonte.id, "nome": fonte.nome}, "concessione_id": nuova,
            "note": note}


def vocabolario(db: Session) -> dict:
    """**Il vocabolario del contratto** (D496): in una chiamata i valori che `POST /api/fonti/rami` accetta. Le skill
    da cui un ramo deriva (con i rami che hanno già), le categorie, i tipi di fonte (con gli stati e la proposta di
    `vincolata`) e le fonti di ogni tipo con ciò che concedono già, per id."""
    from . import fonti_mondo as FM
    skill = list(db.scalars(select(Abilita).join(Voce, Voce.id == Abilita.voce_id)
                            .where(Abilita.sottotipo == "skill", Voce.stato != "archiviata").order_by(Voce.nome_norm)))
    figli: dict[int, list[str]] = {}
    for s in skill:
        if s.deriva_da_id is not None:
            figli.setdefault(s.deriva_da_id, []).append(s.voce.nome)
    return {
        "skill": [{"deriva_da_id": s.voce_id, "nome": s.voce.nome, "categoria_id": s.categoria_id,
                   "x": CN.PA.x_di(s), "rami": figli.get(s.voce_id, [])} for s in skill],
        "categorie": [{"categoria_id": k["id"], "nome": k["nome"]} for k in AB.categorie(db) if not k["archiviata"]],
        "tipi_fonte": [{"tipo": t, "nome": FM.NOMI.get(t, t), "stati": [{"vale_se": s, "nome": CN.NOMI_STATO[s]}
                                                                        for s in CN.stati_di(t)],
                        "vincolata_proposta": CN.vincolata_proposta(t)} for t in CN.tipi_con_editor()],
        "fonti": fonti_del_mondo(db),
        "regole": ["tutto o niente: un ramo rifiutato ferma la richiesta", "prova: si controlla, poi si annulla",
                   "un ramo nasce solo quando il Master accetta la richiesta (D13)", "ogni riferimento è un id"],
    }


def fonti_del_mondo(db: Session) -> list[dict]:
    """Le fonti dei tipi del mondo, per id: [{tipo, id, nome, concede: [nome…]}]."""
    from .models import Possedimento, Rango
    out: list[dict] = []
    for tipo in ("regno", "tipo_possedimento", "contesto", "dotazione"):
        for v in db.scalars(select(Voce).where(Voce.tipo == tipo, Voce.stato != "archiviata").order_by(Voce.nome_norm)):
            out.append({"tipo": tipo, "id": v.id, "nome": v.nome})
    for x in db.scalars(select(Rango).order_by(Rango.regno_id, Rango.ordine.desc(), Rango.id)):
        out.append({"tipo": "rango", "id": x.id, "nome": CN.fonte_esterna(db, "rango", x.id).nome})
    for p in db.scalars(select(Possedimento).order_by(Possedimento.nome)):
        out.append({"tipo": "possedimento", "id": p.id, "nome": p.nome})
    per_voce = CN.di_fonti(db, [f["id"] for f in out if f["tipo"] not in ("rango", "possedimento")])
    for f in out:
        righe = per_voce.get(f["id"], []) if f["tipo"] not in ("rango", "possedimento") else \
            CN.di_esterna(db, CN.fonte_esterna(db, f["tipo"], f["id"]))
        f["concede"] = [r["testo"] for r in righe]
    return out


decisioni.registra(TIPO, ContenutoRamo, _esegui)
