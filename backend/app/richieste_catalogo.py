"""La richiesta di decisione `voce_catalogo` (passo 11 della migrazione a entità; pacchetto B; D6, D13).

«Solo il Master crea; i giocatori scelgono o propongono» (D6); non una razza, che si cambia solo in gioco (D538). Un giocatore, per un suo personaggio, **sceglie** una voce
che il catalogo ha già (`voce_id`) oppure ne **propone** una nuova (`nome`, con la descrizione). Il Master la approva (la
voce nasce, e il personaggio la riceve se la voce si dà a un personaggio), **la collega a una voce esistente** (accetta
«con modifiche» indicando `voce_id` al posto del nome) oppure la rifiuta. Finché non decide non esiste nulla e il gioco
non è bloccato.

**Ogni voce del catalogo, senza casi per tipo** (pacchetto B, scelta 3380). Il flusso è uno solo: cerca la voce fra nomi
e altri nomi, crea, dà. Ogni tipo di voce si registra qui con i pezzi che ha (`TipoVoce`): come si crea con nome e
descrizione, come si dà a un personaggio (se si dà), se ha una madre, se chiede un codice, se si ottiene a un livello.
Il flusso guarda i pezzi, mai il nome del tipo. Non si registrano le voci che hanno già la loro richiesta o che non
nascono da sole: le abilità (evoluzione, miracolo, incantesimo, specializzazione, variante: app/richieste_abilita.py),
il dio (non esiste senza il nome del suo dominio, D158) e il dominio (nasce con il suo dio, D152).

**Che cosa nel contenuto è un id e che cosa no.** Sono id: la voce del catalogo (`voce_id`), la madre (`parent_id`), il
personaggio (`pg_id`). `tipo` è una chiave del vocabolario chiuso dei tipi di voce. Sono **testo** il nome, la
descrizione e il codice della voce da creare: sono ciò che la richiesta propone, non indicano nessuna entità. Un nome
che è già quello (o un altro nome) di una voce del catalogo è rifiutato quando si propone: quella voce si sceglie per id.

Questo modulo non scrive tabelle di altri: ogni voce passa dal suo modulo; la richiesta (`tickets`) la scrive
app/decisioni.py. L'esito passa da `POST /api/tickets/{id}/decisione`.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy.orm import Session

from . import registro, catalogo, decisioni
from .models import Character, Ticket, User, Voce

TIPO = "voce_catalogo"


class RichiestaNonValida(decisioni.DecisioneNonValida):
    """La richiesta non si può proporre o eseguire: il messaggio dice perché."""


class NonPermesso(Exception):
    """Chi chiede non può proporre questa richiesta per questo personaggio."""


@dataclass(frozen=True)
class TipoVoce:
    """I pezzi di un tipo di voce che si può proporre.
    - `nome`: come si chiama, da mostrare («Classe»); `femminile`: per le frasi («la classe», «il titolo»);
    - `crea(db, nome, descrizione, *, parent_id, codice, creata_da, stato)` → la voce nata (l'oggetto del suo modulo,
      con `voce_id`);
    - `dai(db, pg, voce_id, *, livello, applicata_da)` → le note; vuoto = la voce non si dà a un personaggio;
    - `possiede(db, pg, voce_id)` → il personaggio la ha già? vuoto = non si chiede;
    - `madre`: la voce nuova può avere una madre dello stesso tipo; `codice`: la voce nuova chiede un codice (una
      statistica, una risorsa, una sfera: è la chiave con cui il motore le scrive); `livello`: si ottiene a un livello
      (una classe);
    - `quantita`: si dà in più copie (un oggetto): `dai` accetta allora anche `quantita`;
    - `durata`: ciò che si dà dura un tempo (uno status, D272): `dai` accetta allora anche `durata_s`; senza, vale la
      durata suggerita dalla voce del catalogo (mai perenne d'ufficio);
    - `durata_da_chiedere(db, voce_id)` → il motivo per cui chi la dà come ricompensa deve scrivere la durata (D284:
      uno status che dura «finché l'origine lo mantiene», e una ricompensa non ha chi lo mantenga); vuoto = no;
    - `togli(db, pg, voce_id, *, applicata_da)` → le note: la voce si toglie a un personaggio (D342: una missione che
      toglie uno status, e con lui i suoi derivati); vuoto = una ricompensa non la toglie;
    - `la_chiede_il_giocatore`: falso = la propone solo il Master (D538: una razza si ottiene solo in gioco)."""
    nome: str
    femminile: bool
    crea: Callable
    dai: Callable | None = None
    possiede: Callable | None = None
    madre: bool = False
    codice: bool = False
    livello: bool = False
    quantita: bool = False
    durata: bool = False
    durata_da_chiedere: Callable | None = None
    togli: Callable | None = None
    la_chiede_il_giocatore: bool = True


TIPI_VOCE: dict[str, TipoVoce] = {}
# Le voci che si danno a un personaggio ma che non si propongono da qui, perché hanno la loro richiesta (le abilità,
# app/richieste_abilita.py): {tipo: dai(db, pg, voce_id, *, applicata_da) -> note}. Servono a `dai_voce`.
SOLO_DAI: dict[str, Callable] = {}


def registra(tipo: str, t: TipoVoce) -> None:
    if tipo not in catalogo.TIPI:
        raise ValueError(f"Tipo di voce sconosciuto: {tipo}.")
    TIPI_VOCE[tipo] = t


def si_da(tipo: str) -> bool:
    """Una voce di quel tipo si dà a un personaggio? (D262)"""
    return tipo in SOLO_DAI or (tipo in TIPI_VOCE and TIPI_VOCE[tipo].dai is not None)


def a_quantita(tipo: str) -> bool:
    """Una voce di quel tipo si dà in più copie? (un oggetto)"""
    return tipo in TIPI_VOCE and TIPI_VOCE[tipo].quantita


def a_durata(tipo: str) -> bool:
    """Ciò che una voce di quel tipo dà dura un tempo? (uno status, D272)"""
    return tipo in TIPI_VOCE and TIPI_VOCE[tipo].durata


def durata_da_chiedere(db: Session, v: Voce) -> str:
    """D284: perché una voce data come ricompensa vuole una durata scritta (lo dice il suo tipo); vuoto = non la vuole
    (vale la durata suggerita, D272)."""
    t = TIPI_VOCE.get(v.tipo)
    if t is None or not t.durata or t.durata_da_chiedere is None:
        return ""
    return t.durata_da_chiedere(db, v.id) or ""


def dai_voce(db: Session, pg: Character, voce_id: int, *, quantita: int = 1, durata_s: int | None = None,
             applicata_da: int | None = None) -> list[str]:
    """**Dà a un personaggio una voce del catalogo per id, qualunque sia il suo tipo** (D262: le ricompense vere di una
    missione). È la stessa strada della richiesta accettata: il `dai` del modulo di quel tipo, senza casi per tipo.
    `quantita` solo per un tipo che si dà in più copie; `durata_s` solo per un tipo che dura (D272: senza, la durata
    suggerita dalla voce). Ritorna le note; un tipo che non si dà è un errore."""
    v = db.get(Voce, voce_id)
    if v is None:
        raise RichiestaNonValida(f"La voce {voce_id} non c'è nel catalogo.")
    if v.tipo in SOLO_DAI:
        return list(SOLO_DAI[v.tipo](db, pg, v.id, applicata_da=applicata_da) or [])
    t = TIPI_VOCE.get(v.tipo)
    if t is None or t.dai is None:
        raise RichiestaNonValida(f"«{v.nome}» non si dà a un personaggio.")
    extra = {"quantita": quantita} if t.quantita else {}
    if t.durata:
        extra["durata_s"] = durata_s
    return list(t.dai(db, pg, v.id, livello=None, applicata_da=applicata_da, **extra) or [])


def si_toglie(tipo: str) -> bool:
    """Una voce di quel tipo si toglie a un personaggio con una ricompensa? (D342: uno status)"""
    return tipo in TIPI_VOCE and TIPI_VOCE[tipo].togli is not None


def togli_voce(db: Session, pg: Character, voce_id: int, *, applicata_da: int | None = None) -> list[str]:
    """**Toglie a un personaggio una voce del catalogo per id** (D342: la ricompensa di una missione che toglie), con il
    `togli` del suo tipo, senza casi per tipo. Ritorna le note; un tipo che non si toglie è un errore."""
    v = db.get(Voce, voce_id)
    t = TIPI_VOCE.get(v.tipo) if v is not None else None
    if t is None or t.togli is None:
        raise RichiestaNonValida(f"«{v.nome if v else voce_id}» non si toglie a un personaggio.")
    return list(t.togli(db, pg, v.id, applicata_da=applicata_da) or [])


def _articolo(t: TipoVoce) -> str:
    return "la" if t.femminile else "il"


class ContenutoVoceCatalogo(BaseModel):
    """`tipo` = il tipo di voce (uno di quelli registrati); `voce_id` = una voce che il catalogo ha già (scelta, o
    collegata dal Master); altrimenti `nome` (e `descrizione`, e `codice` se il tipo lo chiede) = la voce da creare se
    la richiesta è accettata. `parent_id` = per un tipo con una madre, la voce di cui è il ramo. `pg_id` = il
    personaggio che la riceve; `livello` = per un tipo che si ottiene a un livello, quello a cui l'ha ottenuta (senza:
    quello che ha quando la richiesta viene accettata)."""
    model_config = ConfigDict(extra="forbid")
    tipo: str = Field(min_length=1, max_length=30)
    voce_id: int | None = None
    nome: str | None = Field(None, min_length=1, max_length=120)
    descrizione: str = Field("", max_length=4000)
    codice: str | None = Field(None, min_length=1, max_length=10)
    parent_id: int | None = None
    pg_id: int | None = None
    livello: int | None = Field(None, ge=1, le=1_000_000)

    @model_validator(mode="after")
    def _coerente(self):
        t = TIPI_VOCE.get(self.tipo)
        if t is None:
            raise ValueError(f"tipo di voce che non si propone: {self.tipo}")
        if (self.voce_id is None) == (self.nome is None or not self.nome.strip()):
            raise ValueError("indica una voce del catalogo con il suo id oppure il nome di una voce nuova, non tutti e due")
        if self.voce_id is not None and (self.descrizione.strip() or self.parent_id is not None or self.codice):
            raise ValueError("descrizione, codice e madre valgono solo per una voce nuova")
        if not t.madre and self.parent_id is not None:
            raise ValueError(f"una voce di tipo «{t.nome}» non ha una madre")
        if not t.codice and self.codice:
            raise ValueError(f"una voce di tipo «{t.nome}» non ha un codice")
        if t.codice and self.voce_id is None and not (self.codice or "").strip():
            raise ValueError(f"una voce nuova di tipo «{t.nome}» ha bisogno del suo codice")
        if not t.livello and self.livello is not None:
            raise ValueError(f"una voce di tipo «{t.nome}» non si ottiene a un livello")
        if t.dai is None and self.pg_id is not None:
            raise ValueError(f"una voce di tipo «{t.nome}» non si dà a un personaggio: proponila per il catalogo")
        if self.voce_id is not None and self.pg_id is None:
            raise ValueError("scegliendo una voce che esiste già va indicato il personaggio che la riceve")
        return self


def _valida(contenuto: dict) -> ContenutoVoceCatalogo:
    return decisioni._valida(decisioni._tipo(TIPO), contenuto)  # type: ignore[return-value]


def _voce(db: Session, tipo: str, voce_id: int | None) -> Voce | None:
    v = db.get(Voce, voce_id) if isinstance(voce_id, int) and not isinstance(voce_id, bool) else None
    return v if v is not None and v.tipo == tipo else None


def _controlla(db: Session, c: ContenutoVoceCatalogo) -> tuple[Voce | None, Character | None]:
    """Ciò che deve valere per proporre e per eseguire: la voce scelta esiste ed è di quel tipo e non è archiviata; un
    nome nuovo non è già nel catalogo (fra nomi e altri nomi); la madre esiste; il personaggio esiste e non ha già
    quella voce. Ritorna (la voce scelta o None, il personaggio o None)."""
    t = TIPI_VOCE[c.tipo]
    cosa = f"{_articolo(t)} {t.nome.lower()}"
    pg = db.get(Character, c.pg_id) if c.pg_id is not None else None
    if c.pg_id is not None and pg is None:
        raise RichiestaNonValida("Il personaggio non c'è più: rifiuta la richiesta.")
    voce = None
    if c.voce_id is not None:
        voce = _voce(db, c.tipo, c.voce_id)
        if voce is None:
            raise RichiestaNonValida(f"{cosa[0].upper() + cosa[1:]} indicat{'a' if t.femminile else 'o'} non è nel catalogo.")
        if voce.stato == "archiviata":
            raise RichiestaNonValida(f"«{voce.nome}» è archiviata: non si dà più.")
    else:
        gia = catalogo.trova(db, c.tipo, c.nome)
        if gia is not None:
            raise RichiestaNonValida(f"Nel catalogo c'è già {cosa} «{gia.nome}»: va scelta, non creata di nuovo.")
        if c.parent_id is not None and _voce(db, c.tipo, c.parent_id) is None:
            raise RichiestaNonValida(f"La madre indicata non è nel catalogo fra le voci di tipo «{t.nome}».")
    if pg is not None and voce is not None and t.possiede is not None and t.possiede(db, pg, voce.id):
        raise RichiestaNonValida(f"{pg.name} ha già {cosa} «{voce.nome}».")
    return voce, pg


def proponi(db: Session, user: User, contenuto: dict, motivazione: str = "") -> Ticket:
    """Un giocatore per un suo personaggio, oppure il Master, propone una voce del catalogo: una che c'è già da dare
    al personaggio, o una nuova da creare. Il nome di una voce nuova si controlla qui contro il catalogo."""
    if user.role != "master" and not (contenuto or {}).get("pg_id") and (contenuto or {}).get("tipo") in TIPI_VOCE \
            and TIPI_VOCE[contenuto["tipo"]].dai is not None:
        raise RichiestaNonValida("Indica per quale dei tuoi personaggi la proponi.")
    c = _valida(contenuto)
    if user.role != "master" and not TIPI_VOCE[c.tipo].la_chiede_il_giocatore:
        nome_tipo = TIPI_VOCE[c.tipo].nome.lower()
        raise RichiestaNonValida(f"Un{'a' if TIPI_VOCE[c.tipo].femminile else ''} {nome_tipo} non si chiede: si ottiene in gioco.")
    if c.nome is not None:
        c.nome = " ".join(c.nome.split())
    if c.codice is not None:
        c.codice = c.codice.strip()
    if user.role != "master" and c.pg_id is not None:  # di un personaggio non suo non deve sapere nulla
        suo = db.get(Character, c.pg_id)
        if suo is None or suo.owner_id != user.id:
            raise NonPermesso()
    voce, pg = _controlla(db, c)
    t = TIPI_VOCE[c.tipo]
    autore = "master" if user.role == "master" else "giocatore"
    nome = voce.nome if voce is not None else c.nome
    madre = _voce(db, c.tipo, c.parent_id) if c.parent_id is not None else None
    cosa = f"{_articolo(t)} {t.nome.lower()}"
    testo = ((f"{pg.name} chiede {cosa} «{nome}»" if pg else f"{t.nome} proposta: «{nome}»")
             + (", che è già nel catalogo." if voce is not None else ", che nel catalogo non c'è ancora.")
             + (f"\nCodice: {c.codice}." if c.codice else "")
             + (f"\nDeriva da «{madre.nome}»." if madre is not None else "")
             + (f"\n{c.descrizione.strip()}" if c.descrizione.strip() else "")
             + (f"\n\nMotivazione: {motivazione.strip()}" if motivazione.strip() else "")
             + ("\n\nSe accetti" + ("" if voce is not None else " la voce nasce nel catalogo e")
                + (f" {pg.name} la riceve." if pg else " resta nel catalogo.")
                + ("" if voce is not None else " Se esiste già con un altro nome, accetta «con modifiche» e collegala.")))
    return decisioni.proponi(db, TIPO, c.model_dump(mode="json"), autore_tipo=autore, autore_id=user.id,
                             titolo=f"{t.nome}: {nome}" + (f" ({pg.name})" if pg else ""), testo=testo[:5000],
                             char_id=pg.id if pg else None,
                             destinatario_id=pg.owner_id if pg is not None and autore == "master" else None)


def _esegui(db: Session, tk: Ticket, c: ContenutoVoceCatalogo) -> dict:
    """Accettata: la voce nuova nasce nel catalogo (creata da chi l'ha proposta), oppure vale quella indicata; se c'è
    un personaggio la riceve, come la riceve dal suo modulo (una classe in fondo all'elenco, una razza al posto di
    quella che aveva, un titolo, un talento, una statistica, uno status, un oggetto…)."""
    voce, pg = _controlla(db, c)
    t = TIPI_VOCE[c.tipo]
    creata = voce is None
    try:
        if voce is None:
            stato = "definita" if c.descrizione.strip() else "abbozzo"
            nata = t.crea(db, c.nome, c.descrizione, parent_id=c.parent_id, codice=c.codice, creata_da=tk.author_id,
                          stato=stato)
            voce = db.get(Voce, nata.voce_id)
        note: list[str] = []
        if pg is not None and t.dai is not None:
            with registro.per(db, registro.Causa("richiesta", ticket_id=tk.id, autore_id=tk.deciso_da)):
                note = list(t.dai(db, pg, voce.id, livello=c.livello, applicata_da=tk.deciso_da) or [])
    except decisioni.DecisioneNonValida:
        raise
    except ValueError as ex:  # ogni modulo rifiuta con la sua eccezione, che è un ValueError
        raise RichiestaNonValida(str(ex)) from None
    return {"tipo": c.tipo, "voce_id": voce.id, "nome": voce.nome, "creata": creata,
            "pg_id": pg.id if pg else None, "pg": pg.name if pg else None, "note": note}


decisioni.registra(TIPO, ContenutoVoceCatalogo, _esegui)


def tipi(user: User) -> list[dict]:
    """I tipi di voce che `user` può proporre, con i loro pezzi: [{tipo, nome, si_da, madre, codice, livello}]."""
    return [{"tipo": k, "nome": t.nome, "si_da": t.dai is not None, "madre": t.madre, "codice": t.codice,
             "livello": t.livello} for k, t in TIPI_VOCE.items() if user.role == "master" or t.la_chiede_il_giocatore]


def contesto(db: Session, tk: Ticket) -> dict:
    """**Tutto ciò che serve per decidere senza guardare lo schermo** (D13), con i nomi accanto agli id:
    {tipo (di voce), nome_tipo, pezzi ({si_da, madre, codice, livello}), righe [[etichetta, valore]…], avviso (""
     oppure perché oggi non si potrebbe eseguire), voci [{id, nome}] (quelle del catalogo di quel tipo, a cui
     collegare la proposta), madri [{id, nome}] (le madri possibili, se il tipo ne ha; `classi` è lo stesso elenco,
     per chi lo legge con il nome di prima)}. Il contenuto vero resta `ticket.contenuto`: questo lo spiega."""
    if tk.decisione_tipo != TIPO:
        raise RichiestaNonValida("Non è una richiesta di voce del catalogo.")
    try:  # di una richiesta accettata con modifiche si spiega il contenuto finale, quello eseguito
        c = ContenutoVoceCatalogo.model_validate((tk.esito or {}).get("contenuto") or tk.contenuto or {})
    except ValueError:
        return {"tipo": None, "nome_tipo": None, "pezzi": None, "righe": [], "voci": [], "madri": [], "classi": [],
                "avviso": "Il contenuto non rispetta più lo schema: rifiuta la richiesta."}
    t = TIPI_VOCE[c.tipo]
    righe: list[list[str]] = [["Tipo", t.nome]]
    if c.voce_id is not None:
        v = _voce(db, c.tipo, c.voce_id)
        righe.append(["Voce", f"{v.nome} (già nel catalogo)" if v is not None else "una voce che non c'è più"])
    else:
        righe.append(["Voce", f"{c.nome} (nuova)"])
        if c.codice:
            righe.append(["Codice", c.codice])
        if c.descrizione.strip():
            righe.append(["Descrizione", c.descrizione.strip()])
        if c.parent_id is not None:
            m = _voce(db, c.tipo, c.parent_id)
            righe.append(["Deriva da", m.nome if m is not None else "una voce che non c'è più"])
    pg = db.get(Character, c.pg_id) if c.pg_id is not None else None
    if c.pg_id is not None:
        righe.append(["Per", (pg.name if pg else "un personaggio che non c'è più")
                      + (f" (ottenuta al livello {c.livello})" if c.livello else "")])
    else:
        righe.append(["Per", "solo il catalogo"])
    avviso = ""
    if tk.status in decisioni.APERTE:
        try:
            _controlla(db, c)
        except RichiestaNonValida as ex:
            avviso = str(ex)
    from sqlalchemy import select
    elenco = [{"id": v.id, "nome": v.nome} for v in db.scalars(select(Voce).where(Voce.tipo == c.tipo,
                                                                                 Voce.stato != "archiviata")
                                                             .order_by(Voce.nome_norm))]
    madri = elenco if t.madre else []
    return {"tipo": c.tipo, "nome_tipo": t.nome,
            "pezzi": {"si_da": t.dai is not None, "madre": t.madre, "codice": t.codice, "livello": t.livello},
            "righe": righe, "avviso": avviso, "voci": elenco, "madri": madri, "classi": madri}


# ---------------------------------------------------------------- i tipi di voce, con i loro pezzi

def _registra_tipi() -> None:
    """Ogni tipo di voce che nasce con nome e descrizione, con i pezzi del suo modulo. Gli import sono locali: i moduli
    delle voci usano le richieste (e il catalogo), non il contrario."""
    from . import abilita as AB, classi, creature, oggetti, razze, risorse, sfere, statistiche, status, talenti, titoli
    from . import status_istanze as SI

    def descr(d: str) -> str | None:
        return d.strip() or None

    def _dai_oggetto(db, pg, vid, *, livello, applicata_da, quantita=1):
        note: list[str] = []
        # D609: la causa è quella di chi sta dando (una richiesta, una missione, un'offerta), dichiarata con
        # `registro.per`. Senza, `oggetti.dai` rifiuta: nessun ripiego, o una via nuova finirebbe segnata «master».
        oggetti.dai(db, pg, vid, quantita, note=note, causa=registro.in_corso(db))
        return note

    def _dai_abilita(db, pg, vid, *, applicata_da):  # D262: un'abilità del catalogo, al grado I (app/pg_abilita.py)
        from . import pg_abilita as PA
        r = PA.dai(db, pg, vid)
        return [f"{pg.name} riceve «{db.get(Voce, vid).nome}» al grado {r.grado}."]

    SOLO_DAI["abilita"] = _dai_abilita

    def _dai_status(db, pg, vid, *, livello, applicata_da, durata_s=None):
        """D272: uno status dato (una richiesta accettata, una ricompensa di missione) dura quanto dice chi lo dà
        (`durata_s`) o, senza, quanto suggerisce lo status del catalogo; perenne solo se lo status non suggerisce una
        durata. «Finché l'origine lo mantiene» (D124) qui non ha un'origine che lo mantenga: resta perenne, e la nota
        lo dice (scelta 3905)."""
        from . import applicazione as AP
        d = status.definizione(status.per_scontro(db), vid)
        secondi, mantenuto = AP.durata({"durata_s": durata_s}, d.get("durata_suggerita_s"))
        if durata_s is None and d.get("durata_suggerita_origine"):
            secondi, mantenuto = None, True
        SI.applica_con_regole(db, pg, vid, durata_s=secondi, applicata_da=applicata_da)
        nome = db.get(Voce, vid).nome
        if mantenuto:
            return [f"«{nome}» dura finché l'origine lo mantiene, ma qui nessuno lo mantiene: resta addosso a "
                    f"{pg.name} finché il Master non lo toglie."]
        return [f"«{nome}» su {pg.name} " + (f"per {secondi} secondi." if secondi else "senza scadenza.")]

    def _durata_status(db, vid) -> str:
        """D284: uno status la cui durata suggerita è «finché l'origine lo mantiene» non ha, come ricompensa, chi lo
        mantenga: chi lo dà scrive per quanto dura."""
        d = next((x for x in status.definizioni(db) if x["id"] == vid), {})
        if not d.get("durata_suggerita_origine"):
            return ""
        return "la sua durata suggerita è «finché l'origine lo mantiene», e qui nessuno lo mantiene."

    def _togli_status(db, pg, vid, *, applicata_da):
        """D342: lo status e i suoi derivati se ne vanno (la Purificazione toglie ogni maledizione del ramo)."""
        nome = db.get(Voce, vid).nome
        tolti = SI.togli_ramo(db, pg, vid)
        if not tolti:
            return [f"{pg.name} non aveva addosso «{nome}»: niente da togliere."]
        return [f"Tolto a {pg.name}: " + ", ".join(f"«{n}»" for n in tolti) + "."]

    registra("classe", TipoVoce(
        "Classe", True,
        lambda db, n, d, *, parent_id, codice, creata_da, stato: classi.crea(
            db, n, descrizione=descr(d), parent_id=parent_id, creata_da=creata_da, stato=stato),
        dai=lambda db, pg, vid, *, livello, applicata_da: classi.dai(db, pg, vid, livello=livello,
                                                                    applicata_da=applicata_da)[1],
        possiede=lambda db, pg, vid: classi.possiede(db, pg, vid) is not None, madre=True, livello=True))
    registra("razza", TipoVoce(
        "Razza", True,
        lambda db, n, d, *, parent_id, codice, creata_da, stato: razze.crea(
            db, n, descrizione=descr(d), creata_da=creata_da, stato=stato),
        dai=lambda db, pg, vid, *, livello, applicata_da: razze.assegna(db, pg, vid, applicata_da=applicata_da),
        possiede=lambda db, pg, vid: pg.razza_id == vid, la_chiede_il_giocatore=False))
    registra("titolo", TipoVoce(
        "Titolo", False,
        lambda db, n, d, *, parent_id, codice, creata_da, stato: titoli.crea(db, n, descrizione=descr(d),
                                                                             creata_da=creata_da),
        dai=lambda db, pg, vid, *, livello, applicata_da: titoli.dai(db, pg, vid, applicata_da=applicata_da)[1],
        possiede=lambda db, pg, vid: titoli.possiede(db, pg, vid) is not None))
    registra("talento", TipoVoce(
        "Talento", False,
        lambda db, n, d, *, parent_id, codice, creata_da, stato: talenti.crea(db, n, descrizione=descr(d),
                                                                              creata_da=creata_da),
        dai=lambda db, pg, vid, *, livello, applicata_da: talenti.dai(db, pg, vid, applicata_da=applicata_da)[1],
        possiede=lambda db, pg, vid: talenti.possiede(db, pg, vid) is not None))
    registra("statistica", TipoVoce(
        "Statistica", True,
        lambda db, n, d, *, parent_id, codice, creata_da, stato: statistiche.crea(db, codice, n, descrizione=descr(d),
                                                                                  creata_da=creata_da),
        dai=lambda db, pg, vid, *, livello, applicata_da: [] if statistiche.assegna(db, pg, vid) else [],
        possiede=lambda db, pg, vid: any(r.get("stat_id") == vid for r in statistiche.righe(pg)),
        codice=True))
    registra("risorsa", TipoVoce(
        "Risorsa", True,
        lambda db, n, d, *, parent_id, codice, creata_da, stato: risorse.crea(db, codice, n, descrizione=descr(d),
                                                                              creata_da=creata_da),
        dai=lambda db, pg, vid, *, livello, applicata_da: (risorse.assegna(db, pg, vid), [])[1],
        codice=True))
    registra("status", TipoVoce(
        "Status", False,
        lambda db, n, d, *, parent_id, codice, creata_da, stato: status.crea(db, n, descrizione=descr(d),
                                                                             parent_id=parent_id, creata_da=creata_da),
        dai=_dai_status, madre=True, durata=True, durata_da_chiedere=_durata_status, togli=_togli_status))
    registra("oggetto", TipoVoce(
        "Oggetto", False,
        lambda db, n, d, *, parent_id, codice, creata_da, stato: oggetti.crea(db, n, descrizione=descr(d),
                                                                              creata_da=creata_da),
        dai=_dai_oggetto, quantita=True))
    registra("creatura", TipoVoce(
        "Creatura", True,
        lambda db, n, d, *, parent_id, codice, creata_da, stato: creature.crea(db, n, descrizione=descr(d),
                                                                               creata_da=creata_da)))
    registra("sfera", TipoVoce(
        "Sfera", True,
        lambda db, n, d, *, parent_id, codice, creata_da, stato: sfere.crea(db, codice, nome=n, campo=descr(d),
                                                                            creata_da=creata_da),
        codice=True))
    registra("contesto", TipoVoce(
        "Contesto", False,
        lambda db, n, d, *, parent_id, codice, creata_da, stato: risorse.crea_contesto(db, n, descrizione=descr(d),
                                                                                       creata_da=creata_da)))
    registra("categoria_skill", TipoVoce(
        "Categoria di skill", True,
        lambda db, n, d, *, parent_id, codice, creata_da, stato: AB.crea_categoria(db, n, descrizione=descr(d),
                                                                                   creata_da=creata_da)))
    registra("categoria_oggetto", TipoVoce(
        "Categoria di oggetti", True,
        lambda db, n, d, *, parent_id, codice, creata_da, stato: oggetti.crea_categoria(
            db, n, descrizione=descr(d), genitori=[parent_id] if parent_id is not None else [], creata_da=creata_da),
        madre=True))


_registra_tipi()
