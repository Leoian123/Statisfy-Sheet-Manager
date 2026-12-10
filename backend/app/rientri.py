"""I link di rientro (D505, revisione 0119): chi non riesce più a entrare rientra con un link che il Master genera.

- Come l'invito di D487: il segreto è casuale (`secrets.token_urlsafe`, 32 byte) e se ne conserva solo l'impronta
  SHA-256 (app/inviti.py spiega perché basta); il link intero si dà una volta sola, a chi lo crea.
- Un link vale per un account esistente, una volta sola e per `config.RIENTRO_ORE` (24 ore). Un link nuovo per lo
  stesso account ritira quello ancora aperto. Sconosciuto, usato, ritirato, scaduto o per un account disattivato: per
  chi lo apre è sempre «Link di rientro non valido o scaduto».
- Chi lo apre sceglie una password nuova (le regole di app/accounts.py) ed entra; le altre sessioni dell'account si
  chiudono (`accounts.set_password` cambia la `token_version`). Nessuna password si detta in chat.
- Ogni operazione va nel registro dell'amministrazione (mai il segreto, mai la password)."""
import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import accounts, config
from .models import Rientro, User

SEGRETO_MAX = 100
NON_VALIDO = "Link di rientro non valido o scaduto."
PERCORSO = "/rientro/"


class RientroNonValido(ValueError):
    """Sconosciuto, usato, ritirato, scaduto o per un account disattivato: la stessa risposta per tutti."""


def impronta(segreto: str) -> str:
    return hashlib.sha256(segreto.encode("utf-8")).hexdigest()


def _ora() -> datetime:
    return datetime.now(timezone.utc)


def stato(r: Rientro, adesso: datetime | None = None) -> str:
    """«usato», «ritirato», «scaduto» o «aperto»."""
    if r.usato_at:
        return "usato"
    if r.ritirato_at:
        return "ritirato"
    if datetime.fromisoformat(r.scade_at) <= (adesso or _ora()):
        return "scaduto"
    return "aperto"


def aperto_di(db: Session, account_id: int) -> Rientro | None:
    """Il link ancora aperto dell'account, se c'è (al più uno)."""
    for r in db.scalars(select(Rientro).where(Rientro.account_id == account_id, Rientro.usato_at.is_(None),
                                              Rientro.ritirato_at.is_(None)).order_by(Rientro.id.desc())):
        if stato(r) == "aperto":
            return r
    return None


def crea(db: Session, master: User, account: User) -> tuple[Rientro, str]:
    """Un link nuovo per l'account e il suo segreto (che non si conserva). Ritira quello ancora aperto."""
    if not account.active:
        raise accounts.AccountError("L'account è disattivato: riattivalo prima di dare un link di rientro.")
    adesso = _ora()
    vecchi = [r for r in db.scalars(select(Rientro).where(
        Rientro.account_id == account.id, Rientro.usato_at.is_(None), Rientro.ritirato_at.is_(None)))]
    for r in vecchi:
        r.ritirato_at = accounts.now_iso()
    segreto = secrets.token_urlsafe(32)
    r = Rientro(segreto_hash=impronta(segreto), account_id=account.id, creato_da=master.id,
                creato_at=adesso.isoformat(timespec="seconds"),
                scade_at=(adesso + timedelta(hours=config.RIENTRO_ORE)).isoformat(timespec="seconds"))
    db.add(r)
    db.flush()
    dettaglio = f"link di rientro #{r.id}, vale {config.RIENTRO_ORE} ore"
    if vecchi:
        dettaglio += ", il precedente ritirato"
    accounts.log(db, master, "rientro", account.username, dettaglio)
    return r, segreto


def aperto(db: Session, segreto: str) -> Rientro:
    """Il link aperto con questo segreto, per un account attivo, oppure `RientroNonValido`."""
    if not segreto or len(segreto) > SEGRETO_MAX:
        raise RientroNonValido(NON_VALIDO)
    r = db.scalar(select(Rientro).where(Rientro.segreto_hash == impronta(segreto)))
    if r is None or stato(r) != "aperto":
        raise RientroNonValido(NON_VALIDO)
    u = db.get(User, r.account_id)
    if u is None or not u.active:
        raise RientroNonValido(NON_VALIDO)
    return r


def usa(db: Session, segreto: str, password: str) -> User:
    """La password nuova vale, le altre sessioni si chiudono e il link si chiude. Va chiamata sotto `accounts.LOCK`:
    due richieste con lo stesso link non lo usano due volte."""
    r = aperto(db, segreto)
    u = db.get(User, r.account_id)
    accounts.set_password(u, password, must_change=False)  # cambia la token_version: le altre sessioni cadono
    adesso = accounts.now_iso()
    u.last_login_at = adesso
    r.usato_at = adesso
    accounts.log(db, u, "rientra", u.username, f"password nuova dal link di rientro #{r.id}, altre sessioni chiuse")
    return u


def per_master(r: Rientro | None) -> dict | None:
    """Il link aperto come lo vede il Master: mai il segreto né la sua impronta."""
    if r is None:
        return None
    return {"id": r.id, "creato_at": r.creato_at, "scade_at": r.scade_at}
