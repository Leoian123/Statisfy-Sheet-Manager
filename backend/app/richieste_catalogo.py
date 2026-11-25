"""La richiesta di decisione `voce_catalogo` (passo 11 della migrazione a entità; D6, D13).

«Solo il Master crea; i giocatori scelgono o propongono» (D6). Un giocatore, per un suo personaggio, **sceglie** una
classe o una razza che il catalogo ha già (`voce_id`) oppure ne **propone** una nuova (`nome`, con la descrizione).
Il Master la approva (la voce nasce, e il personaggio la riceve), **la collega a una voce esistente** (accetta «con
modifiche» indicando `voce_id` al posto del nome) oppure la rifiuta. Finché non decide non esiste nulla e il gioco
non è bloccato.

**Che cosa nel contenuto è un id e che cosa no.** Sono id: la voce del catalogo (`voce_id`), la classe madre
(`parent_id`), il personaggio (`pg_id`). `tipo` è una chiave del vocabolario chiuso dei tipi di voce. Sono **testo**
il nome e la descrizione della voce da creare: sono ciò che la richiesta propone, non indicano nessuna entità. Un
nome che è già quello (o un altro nome) di una voce del catalogo è rifiutato quando si propone: quella voce si
sceglie per id.

Questo modulo non scrive tabelle di altri: classi e razze passano da app/classi.py e app/razze.py; la richiesta
(`tickets`) la scrive app/decisioni.py. L'esito passa da `POST /api/tickets/{id}/decisione`.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy.orm import Session

from . import classi, decisioni, razze
from .models import Character, Ticket, User

TIPO = "voce_catalogo"
# I tipi di voce che si possono proporre: quelli che un giocatore sceglie per il suo personaggio. Le skill nuove
# passano dalla richiesta di evoluzione, i miracoli dalla loro; titoli, status e il resto li crea il Master.
TIPI_VOCE = ("classe", "razza")
NOMI = {"classe": "Classe", "razza": "Razza"}


class RichiestaNonValida(decisioni.DecisioneNonValida):
    """La richiesta non si può proporre o eseguire: il messaggio dice perché."""


class NonPermesso(Exception):
    """Chi chiede non può proporre questa richiesta per questo personaggio."""


class ContenutoVoceCatalogo(BaseModel):
    """`voce_id` = una voce che il catalogo ha già (scelta, o collegata dal Master); altrimenti `nome` (e
    `descrizione`) = la voce da creare se la richiesta è accettata. `parent_id` = per una classe nuova, la classe di
    cui è la specializzazione. `pg_id` = il personaggio che la riceve; `livello` = per una classe, il livello a cui
    l'ha ottenuta (senza: quello che ha quando la richiesta viene accettata)."""
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["classe", "razza"]
    voce_id: int | None = None
    nome: str | None = Field(None, min_length=1, max_length=120)
    descrizione: str = Field("", max_length=4000)
    parent_id: int | None = None
    pg_id: int | None = None
    livello: int | None = Field(None, ge=1, le=1_000_000)

    @model_validator(mode="after")
    def _coerente(self):
        if (self.voce_id is None) == (self.nome is None or not self.nome.strip()):
            raise ValueError("indica una voce del catalogo con il suo id oppure il nome di una voce nuova, non tutti e due")
        if self.voce_id is not None and (self.descrizione.strip() or self.parent_id is not None):
            raise ValueError("descrizione e classe madre valgono solo per una voce nuova")
        if self.tipo != "classe" and (self.parent_id is not None or self.livello is not None):
            raise ValueError("classe madre e livello valgono solo per una classe")
        if self.voce_id is not None and self.pg_id is None:
            raise ValueError("scegliendo una voce che esiste già va indicato il personaggio che la riceve")
        return self


def _valida(contenuto: dict) -> ContenutoVoceCatalogo:
    return decisioni._valida(decisioni._tipo(TIPO), contenuto)  # type: ignore[return-value]


def _voce(db: Session, tipo: str, voce_id: int):
    v = classi.per_id(db, voce_id) if tipo == "classe" else razze.per_id(db, voce_id)
    if v is None:
        raise RichiestaNonValida(f"La {NOMI[tipo].lower()} indicata non è nel catalogo.")
    return v


def _per_nome(db: Session, tipo: str, nome: str):
    return classi.per_nome(db, nome) if tipo == "classe" else razze.per_nome(db, nome)


def _controlla(db: Session, c: ContenutoVoceCatalogo) -> tuple[object | None, Character | None]:
    """Ciò che deve valere per proporre e per eseguire: la voce scelta esiste e non è archiviata; un nome nuovo non è
    già nel catalogo; la madre esiste; il personaggio esiste e non ha già quella classe o quella razza.
    Ritorna (la voce scelta o None, il personaggio o None)."""
    cosa = NOMI[c.tipo].lower()
    pg = db.get(Character, c.pg_id) if c.pg_id is not None else None
    if c.pg_id is not None and pg is None:
        raise RichiestaNonValida("Il personaggio non c'è più: rifiuta la richiesta.")
    voce = None
    if c.voce_id is not None:
        voce = _voce(db, c.tipo, c.voce_id)
        if voce.voce.stato == "archiviata":
            raise RichiestaNonValida(f"«{voce.voce.nome}» è archiviata: non si dà più.")
    else:
        gia = _per_nome(db, c.tipo, c.nome)
        if gia is not None:
            raise RichiestaNonValida(f"Nel catalogo c'è già la {cosa} «{gia.voce.nome}»: va scelta, non creata di nuovo.")
        if c.parent_id is not None and classi.per_id(db, c.parent_id) is None:
            raise RichiestaNonValida("La classe madre indicata non è nel catalogo.")
    if pg is not None and voce is not None:
        if c.tipo == "classe" and classi.possiede(db, pg, voce.voce_id) is not None:
            raise RichiestaNonValida(f"{pg.name} ha già la classe «{voce.voce.nome}».")
        if c.tipo == "razza" and pg.razza_id == voce.voce_id:
            raise RichiestaNonValida(f"{pg.name} è già di razza «{voce.voce.nome}».")
    return voce, pg


def proponi(db: Session, user: User, contenuto: dict, motivazione: str = "") -> Ticket:
    """Un giocatore per un suo personaggio, oppure il Master, propone una classe o una razza: una del catalogo da
    dare al personaggio, o una nuova da creare. Il nome di una voce nuova si controlla qui contro il catalogo."""
    c = _valida(contenuto)
    if c.nome is not None:
        c.nome = " ".join(c.nome.split())
    if user.role != "master":  # prima di ogni altro controllo: di un personaggio non suo non deve sapere nulla
        if c.pg_id is None:
            raise RichiestaNonValida("Indica per quale dei tuoi personaggi la proponi.")
        suo = db.get(Character, c.pg_id)
        if suo is None or suo.owner_id != user.id:
            raise NonPermesso()
    voce, pg = _controlla(db, c)
    autore = "master" if user.role == "master" else "giocatore"
    cosa = NOMI[c.tipo]
    nome = voce.voce.nome if voce is not None else c.nome
    madre = classi.per_id(db, c.parent_id) if c.parent_id is not None else None
    testo = ((f"{pg.name} chiede la {cosa.lower()} «{nome}»" if pg else f"{cosa} proposta: «{nome}»")
             + (", che è già nel catalogo." if voce is not None else ", che nel catalogo non c'è ancora.")
             + (f"\nSpecializzazione di «{madre.voce.nome}»." if madre is not None else "")
             + (f"\n{c.descrizione.strip()}" if c.descrizione.strip() else "")
             + (f"\n\nMotivazione: {motivazione.strip()}" if motivazione.strip() else "")
             + ("\n\nSe accetti" + ("" if voce is not None else " la voce nasce nel catalogo e")
                + (f" {pg.name} la riceve." if pg else " resta nel catalogo.")
                + ("" if voce is not None else " Se esiste già con un altro nome, accetta «con modifiche» e collegala.")))
    return decisioni.proponi(db, TIPO, c.model_dump(mode="json"), autore_tipo=autore, autore_id=user.id,
                             titolo=f"{cosa}: {nome}" + (f" ({pg.name})" if pg else ""), testo=testo[:5000],
                             char_id=pg.id if pg else None,
                             destinatario_id=pg.owner_id if pg is not None and autore == "master" else None)


def _esegui(db: Session, tk: Ticket, c: ContenutoVoceCatalogo) -> dict:
    """Accettata: la voce nuova nasce nel catalogo (creata da chi l'ha proposta), oppure vale quella indicata; se c'è
    un personaggio la riceve — la classe in fondo al suo elenco, la razza al posto di quella che aveva."""
    voce, pg = _controlla(db, c)
    creata = voce is None
    try:
        if voce is None:
            stato = "definita" if c.descrizione.strip() else "abbozzo"
            if c.tipo == "classe":
                voce = classi.crea(db, c.nome, descrizione=c.descrizione, parent_id=c.parent_id,
                                   creata_da=tk.author_id, stato=stato)
            else:
                voce = razze.crea(db, c.nome, descrizione=c.descrizione, creata_da=tk.author_id, stato=stato)
        note: list[str] = []
        if pg is not None:
            if c.tipo == "classe":
                _, note = classi.dai(db, pg, voce.voce_id, livello=c.livello, applicata_da=tk.deciso_da)
            else:
                note = razze.assegna(db, pg, voce.voce_id, applicata_da=tk.deciso_da)
    except (classi.ClasseNonValida, razze.RazzaNonValida) as ex:
        raise RichiestaNonValida(str(ex)) from None
    return {"tipo": c.tipo, "voce_id": voce.voce_id, "nome": voce.voce.nome, "creata": creata,
            "pg_id": pg.id if pg else None, "pg": pg.name if pg else None, "note": note}


decisioni.registra(TIPO, ContenutoVoceCatalogo, _esegui)


def contesto(db: Session, tk: Ticket) -> dict:
    """**Tutto ciò che serve per decidere senza guardare lo schermo** (D13), con i nomi accanto agli id:
    {tipo (di voce), righe [[etichetta, valore]…], avviso ("" oppure perché oggi non si potrebbe eseguire),
     voci [{id, nome}] (quelle del catalogo a cui collegare la proposta), classi [{id, nome}] (le madri possibili)}.
    Il contenuto vero resta `ticket.contenuto`: questo lo spiega."""
    if tk.decisione_tipo != TIPO:
        raise RichiestaNonValida("Non è una richiesta di voce del catalogo.")
    try:  # di una richiesta accettata con modifiche si spiega il contenuto finale, quello eseguito
        c = ContenutoVoceCatalogo.model_validate((tk.esito or {}).get("contenuto") or tk.contenuto or {})
    except ValueError:
        return {"tipo": None, "righe": [], "voci": [], "classi": [],
                "avviso": "Il contenuto non rispetta più lo schema: rifiuta la richiesta."}
    righe: list[list[str]] = [["Tipo", NOMI[c.tipo]]]
    if c.voce_id is not None:
        v = classi.per_id(db, c.voce_id) if c.tipo == "classe" else razze.per_id(db, c.voce_id)
        righe.append(["Voce", f"{v.voce.nome} (già nel catalogo)" if v is not None else "una voce che non c'è più"])
    else:
        righe.append(["Voce", f"{c.nome} (nuova)"])
        if c.descrizione.strip():
            righe.append(["Descrizione", c.descrizione.strip()])
        if c.parent_id is not None:
            m = classi.per_id(db, c.parent_id)
            righe.append(["Specializzazione di", m.voce.nome if m is not None else "una classe che non c'è più"])
    pg = db.get(Character, c.pg_id) if c.pg_id is not None else None
    if c.pg_id is not None:
        righe.append(["Per", (pg.name if pg else "un personaggio che non c'è più")
                      + (f" (ottenuta al livello {c.livello})" if c.livello else "")])
        if pg is not None:
            righe.append(["Adesso", f"classe: {classi.nome_attuale(db, pg) or 'nessuna'} · razza: {razze.nome_di(db, pg) or 'nessuna'}"])
    else:
        righe.append(["Per", "solo il catalogo"])
    avviso = ""
    if tk.status in decisioni.APERTE:
        try:
            _controlla(db, c)
        except RichiestaNonValida as ex:
            avviso = str(ex)
    elenco = classi.definizioni(db) if c.tipo == "classe" else razze.definizioni(db)
    return {"tipo": c.tipo, "righe": righe, "avviso": avviso,
            "voci": [{"id": d["id"], "nome": d["nome"]} for d in elenco if not d["archiviata"]],
            "classi": [{"id": d["id"], "nome": d["nome"]} for d in classi.definizioni(db) if not d["archiviata"]]
            if c.tipo == "classe" else []}
