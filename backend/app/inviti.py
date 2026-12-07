"""I link d'invito (D487, revisione 0111): un giocatore nuovo entra con un link che il Master genera.

- Il segreto del link è casuale (`secrets.token_urlsafe`, 32 byte: ~256 bit). Se ne conserva solo l'impronta SHA-256:
  un segreto così lungo non si indovina, quindi non serve il costo di bcrypt (che invece protegge le password, scelte
  da persone); l'impronta si cerca con l'indice. Il link intero si dà una volta sola, a chi crea l'invito.
- Un invito vale una volta sola e fino alla scadenza (predefinito 7 giorni, da 1 a 30). Sconosciuto, già usato,
  ritirato o scaduto: per chi lo apre è sempre la stessa cosa, «Invito non valido o scaduto».
- L'account che nasce è un giocatore, con le regole di nome utente e password di app/accounts.py, senza obbligo di
  cambiare la password (l'ha scelta lui).
- Ogni operazione va nel registro dell'amministrazione (mai il segreto, mai la password)."""
import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import accounts
from .models import Invito, User

GIORNI_PREDEFINITI = 7
GIORNI_MIN, GIORNI_MAX = 1, 30
SEGRETO_MAX = 100  # un segreto vero è lungo 43 caratteri: oltre non si calcola nemmeno l'impronta
NON_VALIDO = "Invito non valido o scaduto."
PERCORSO = "/invito/"


class InvitoNonValido(ValueError):
    """Sconosciuto, usato, ritirato o scaduto: la stessa risposta per tutti."""


def impronta(segreto: str) -> str:
    return hashlib.sha256(segreto.encode("utf-8")).hexdigest()


def _ora() -> datetime:
    return datetime.now(timezone.utc)


def _iso(t: datetime) -> str:
    return t.isoformat(timespec="seconds")


def stato(i: Invito, adesso: datetime | None = None) -> str:
    """«usato», «ritirato», «scaduto» o «aperto»."""
    if i.usato_at:
        return "usato"
    if i.ritirato_at:
        return "ritirato"
    if datetime.fromisoformat(i.scade_at) <= (adesso or _ora()):
        return "scaduto"
    return "aperto"


def crea(db: Session, master: User, giorni: int = GIORNI_PREDEFINITI, nome_suggerito: str = "") -> tuple[Invito, str]:
    """Un invito nuovo e il suo segreto (che non si conserva)."""
    if not GIORNI_MIN <= giorni <= GIORNI_MAX:
        raise accounts.AccountError(f"La scadenza va da {GIORNI_MIN} a {GIORNI_MAX} giorni.")
    segreto = secrets.token_urlsafe(32)
    adesso = _ora()
    i = Invito(segreto_hash=impronta(segreto), nome_suggerito=nome_suggerito[:100], creato_da=master.id,
               creato_at=_iso(adesso), scade_at=_iso(adesso + timedelta(days=giorni)))
    db.add(i)
    db.flush()
    dettaglio = f"scade il {i.scade_at[:10]} ({giorni} g)"
    if i.nome_suggerito:
        dettaglio += f", nome suggerito «{i.nome_suggerito}»"
    accounts.log(db, master, "invita", f"invito #{i.id}", dettaglio)
    return i, segreto


def aperto(db: Session, segreto: str) -> Invito:
    """L'invito aperto con questo segreto, oppure `InvitoNonValido`."""
    if not segreto or len(segreto) > SEGRETO_MAX:
        raise InvitoNonValido(NON_VALIDO)
    i = db.scalar(select(Invito).where(Invito.segreto_hash == impronta(segreto)))
    if i is None or stato(i) != "aperto":
        raise InvitoNonValido(NON_VALIDO)
    return i


def usa(db: Session, segreto: str, username: str, password: str, display_name: str = "") -> User:
    """L'account nasce dall'invito (giocatore, password scelta da lui) e l'invito si chiude. Va chiamata sotto
    `accounts.LOCK`: due richieste con lo stesso link non creano due account."""
    i = aperto(db, segreto)
    nome = display_name or i.nome_suggerito
    u = accounts.create(db, username, password, "player", nome, must_change=False)
    adesso = accounts.now_iso()
    u.last_login_at = adesso
    i.usato_at, i.account_id = adesso, u.id
    autore = db.get(User, i.creato_da) if i.creato_da else None
    accounts.log(db, u, "iscrive", u.username, f"Giocatore, nome visibile «{u.display_name}», dall'invito #{i.id}"
                 + (f" di {autore.username}" if autore else ""))
    return u


def ritira(db: Session, master: User, invito_id: int) -> Invito | None:
    """Ritira un invito ancora aperto (o scaduto). None se non esiste; `AccountError` se è già usato o ritirato."""
    i = db.get(Invito, invito_id)
    if i is None:
        return None
    st = stato(i)
    if st in ("usato", "ritirato"):
        raise accounts.AccountError(f"L'invito #{i.id} è già {st}.")
    i.ritirato_at = accounts.now_iso()
    accounts.log(db, master, "ritira", f"invito #{i.id}", "invito ritirato prima dell'uso" if st == "aperto"
                 else "invito già scaduto")
    return i


def del_account(db: Session, user_id: int) -> Invito | None:
    return db.scalar(select(Invito).where(Invito.account_id == user_id))


def per_master(db: Session, i: Invito, utenti: dict[int, User] | None = None) -> dict:
    """Un invito per il Master, senza il segreto né la sua impronta."""
    def chi(uid: int | None) -> dict | None:
        if uid is None:
            return None
        u = utenti.get(uid) if utenti is not None else db.get(User, uid)
        return {"id": u.id, "username": u.username, "display_name": u.display_name} if u else None
    return {"id": i.id, "stato": stato(i), "nome_suggerito": i.nome_suggerito, "creato_da": chi(i.creato_da),
            "creato_at": i.creato_at, "scade_at": i.scade_at, "usato_at": i.usato_at or "",
            "ritirato_at": i.ritirato_at or "", "account": chi(i.account_id)}
