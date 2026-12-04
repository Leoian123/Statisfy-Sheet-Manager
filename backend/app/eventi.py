"""**Gli eventi del calendario** (D383; studio del calendario, passo 3). Un evento è un innesco con l'azione «evento»
(app/inneschi.py): un testo, quando (una volta o ogni tanto), una durata facoltativa; di un PG, di
un'organizzazione o **del mondo** (senza proprietario). Quando l'orologio ci passa sopra non succede niente: è solo
una voce del calendario (genere «evento»), salvo che il Master chieda di essere avvisato (`avvisa`: allora scattato è
un avviso, e registrato va nella storia dei regni se è di un'organizzazione). Chi lo sa lo dice la visione (D382): il
PG i suoi eventi, tutti quelli pubblici (`pubblico`), il resto finché il Master non lo rivela.

- **Il Master** crea e cambia gli eventi da `/api/inneschi` (azione «evento», proprietario anche `{tipo: mondo}`).
- **Il giocatore** scrive gli eventi personali dei suoi PG (`crea_personale`, `modifica_personale`,
  `elimina_personale`): eventi del PG, che non avvisano il Master.
- **La richiesta di un evento** (`proponi`, decisione «evento», D13): il giocatore propone un evento del mondo; se il
  Master lo accetta nasce del mondo e il PG che l'ha proposto lo sa (`_esegui_proposta`).
Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy.orm import Session

from . import accesso, decisioni
from . import inneschi as IN
from .models import Character, Innesco, Ticket, User

AZIONE = "evento"
TIPO_DECISIONE = "evento"
DURATA_MAX = 100 * 360 * 86400  # cento anni di gioco


# ---------------------------------------------------------------- l'azione «evento»

def _valida(db: Session, i: Innesco) -> None:
    if i.durata_s is not None and i.durata_s > DURATA_MAX:
        raise IN.InnescoNonValido("Un evento dura al massimo cento anni di gioco.")


def _avviso(db: Session, i: Innesco, n: int) -> str:
    pt, pid = IN.proprietario(i)
    return f"{IN.nome_entita(db, pt, pid)}: {i.testo or 'un evento'}{IN.volte(n)}."


def _registra(db: Session, i: Innesco, n: int, nota: str) -> dict:
    """Registrato (solo se avvisa), va nella storia dei regni se è di un'organizzazione (D301), come un avviso."""
    if i.regno_id is not None or i.vassallaggio_id is not None:
        from . import regni  # import locale: i regni usano gli inneschi
        regni.storia_innesco(db, i, n, nota, None)
    return {}


IN.nuova_azione(IN.Azione(AZIONE, ("mondo", "organizzazione", "pg"), ("durata_s",), _valida, _avviso, _registra,
                          avvisa=False, genere="evento"))


# ---------------------------------------------------------------- gli eventi personali del giocatore

class NonPermesso(Exception):
    """Il PG o l'evento non è di chi chiede (404)."""


def crea_personale(db: Session, pg: Character, *, testo: str, prossima_ora=None, tra_s=None, ogni_s=None,
                   durata_s=None) -> Innesco:
    """Un evento personale del PG: suo, non avvisa il Master, non pubblico."""
    if not " ".join(str(testo or "").split()):
        raise IN.InnescoNonValido("Un evento ha un testo.")
    return IN.crea(db, azione=AZIONE, proprietario={"tipo": "pg", "id": pg.id}, testo=testo, prossima_ora=prossima_ora,
                   tra_s=tra_s, ogni_s=ogni_s, durata_s=durata_s, avvisa=False, pubblico=False)


def personale(db: Session, user: User, iid) -> Innesco:
    """Un evento di un PG di chi chiede (il Master: di un PG qualunque); altrimenti `NonPermesso`."""
    i = accesso.per_id(db, Innesco, iid)
    pg = db.get(Character, i.pg_id) if i is not None and i.pg_id is not None else None
    if i is None or i.azione != AZIONE or pg is None or not accesso.vede(user, pg):
        raise NonPermesso()
    return i


def modifica_personale(db: Session, user: User, iid, **campi) -> Innesco:
    """Il testo, quando, ogni quanto, quanto dura (i campi inviati). Chi lo possiede, se avvisa e se è pubblico no."""
    i = personale(db, user, iid)
    if "testo" in campi and not " ".join(str(campi["testo"] or "").split()):
        raise IN.InnescoNonValido("Un evento ha un testo.")
    ammessi = {k: v for k, v in campi.items() if k in ("testo", "prossima_ora", "ogni_s", "durata_s")}
    return IN.modifica(db, i.id, **ammessi)


def elimina_personale(db: Session, user: User, iid) -> None:
    IN.elimina(db, personale(db, user, iid).id)


def miei(db: Session, user: User) -> list[Innesco]:
    """Gli eventi dei PG di chi chiede."""
    ids = {c.id for c in accesso.suoi_pg(db, user)}
    return [i for i in IN.elenco(db, azione=AZIONE) if i.pg_id in ids]


# ---------------------------------------------------------------- la richiesta di un evento del mondo (D13, D383)

class ContenutoEvento(BaseModel):
    """L'evento del mondo che un giocatore propone con un suo PG: il testo, quando (un'ora dell'orologio), ogni quanto,
    quanto dura, se è pubblico. Il Master lo accetta (anche ritoccato) o lo rifiuta."""
    model_config = ConfigDict(extra="forbid")
    pg_id: int
    testo: str = Field(min_length=1, max_length=IN.TESTO_MAX)
    prossima_ora: int = Field(ge=0)
    ogni_s: int | None = Field(None, ge=1)
    durata_s: int | None = Field(None, ge=1, le=DURATA_MAX)
    pubblico: bool = False


def proponi(db: Session, user: User, contenuto: dict, motivazione: str = "") -> Ticket:
    """Una richiesta di decisione «evento». `contenuto` può dire `tra_s` invece di `prossima_ora`: fra quanti secondi
    da adesso (si fissa qui, non quando il Master decide)."""
    contenuto = dict(contenuto)
    tra = contenuto.pop("tra_s", None)
    if contenuto.get("prossima_ora") is None:
        if tra is None:
            raise decisioni.DecisioneNonValida("Quando: un'ora dell'orologio o fra quanti secondi.")
        if isinstance(tra, bool) or not isinstance(tra, int) or tra < 0:
            raise decisioni.DecisioneNonValida("Fra quanti secondi: un intero non negativo.")
        contenuto["prossima_ora"] = IN._adesso(db) + tra
    try:
        c = ContenutoEvento.model_validate(contenuto)
    except ValidationError as e:
        dove = "; ".join(f"{'.'.join(map(str, x['loc'])) or 'contenuto'}: {x['msg']}" for x in e.errors()[:5])
        raise decisioni.DecisioneNonValida(f"Contenuto non valido: {dove}.") from None
    pg = db.get(Character, c.pg_id)
    if pg is None or not accesso.vede(user, pg):
        raise NonPermesso()
    testo_evento = " ".join(c.testo.split())
    if not testo_evento:
        raise decisioni.DecisioneNonValida("Un evento ha un testo.")
    from . import calendari
    quando = calendari.leggi(db, c.prossima_ora)["testo"]
    testo = (f"{pg.name} propone un evento del mondo: «{testo_evento}», {quando}."
             + (f"\n\nMotivazione: {motivazione.strip()}" if motivazione.strip() else "")
             + "\n\nSe accetti l'evento nasce del mondo e " + pg.name + " lo sa"
             + (" (pubblico: lo sanno tutti)." if c.pubblico else "; gli altri finché non lo riveli."))
    return decisioni.proponi(db, TIPO_DECISIONE, {**c.model_dump(mode="json"), "testo": testo_evento},
                             autore_tipo="master" if user.role == "master" else "giocatore", autore_id=user.id,
                             titolo=f"Evento: {testo_evento} ({pg.name})", testo=testo[:5000], char_id=pg.id,
                             destinatario_id=pg.owner_id if user.role == "master" else None)


def _esegui_proposta(db: Session, _tk: Ticket, c: ContenutoEvento) -> dict:
    from . import visione as V  # import locale: la visione legge gli inneschi
    try:
        i = IN.crea(db, azione=AZIONE, proprietario={"tipo": IN.MONDO}, testo=c.testo, prossima_ora=c.prossima_ora,
                    ogni_s=c.ogni_s, durata_s=c.durata_s, pubblico=c.pubblico, avvisa=False)
    except IN.InnescoNonValido as e:
        raise decisioni.DecisioneNonValida(str(e)) from None
    pg = db.get(Character, c.pg_id)
    if pg is not None:
        V.rivela(db, pg, i, "", V.ESATTO, nota="Ha proposto l'evento (D383).")
    return {"innesco_id": i.id, "testo": i.testo, "pg_id": c.pg_id}


decisioni.registra(TIPO_DECISIONE, ContenutoEvento, _esegui_proposta)
