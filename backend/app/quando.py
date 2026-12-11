"""**Il «quando»** (T7 della mappa A001; D523, D533): come il programma scrive un istante vero e quando è successa una
cosa al tavolo. Un posto solo.

- **`Istante`**: il tipo di ogni colonna che è un momento vero (`creato_at`, `at`…). Nel database è una data
  (`DATETIME`, in UTC, vuota se non si sa); nel codice e nelle risposte resta il testo ISO di sempre
  («2026-12-11T10:00:00+00:00»), così nessun JSON cambia. `istante()` è una colonna il cui vuoto si legge `""`,
  `istante_o_nulla()` una il cui vuoto si legge `None`.
- **`Quando`**: la forma di ogni registro del tavolo (un tiro, un uso, una ricompensa, un evento…): la **sessione**
  (per id), l'**ora di gioco** (i secondi dell'orologio, o del presente di chi agisce) e l'**ora vera** (`at`). Chi
  scrive una riga la riempie con `sessioni.quando(db)`.
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy import DateTime, ForeignKey, Integer
from sqlalchemy.orm import Mapped, declared_attr, mapped_column, relationship
from sqlalchemy.types import TypeDecorator


def testo(d: datetime) -> str:
    """L'istante come testo ISO in UTC; i microsecondi solo se ci sono."""
    return d.replace(tzinfo=timezone.utc).isoformat(timespec="microseconds" if d.microsecond else "seconds")


def data(v: str | datetime) -> datetime:
    """L'istante come data UTC senza fuso; un testo senza fuso è già UTC."""
    d = v if isinstance(v, datetime) else datetime.fromisoformat(v)
    return d.astimezone(timezone.utc).replace(tzinfo=None) if d.tzinfo is not None else d


def adesso() -> str:
    """L'ora vera, come la scrivono i registri."""
    return testo(datetime.now(timezone.utc).replace(microsecond=0))


def diverso_da(prima: str) -> str:
    """Adesso, o un microsecondo dopo `prima` se è lo stesso secondo: un segno che cambia ogni volta."""
    ora = adesso()
    return ora if not prima or data(prima).replace(microsecond=0) != data(ora) \
        else testo(data(prima) + timedelta(microseconds=1))


class Istante(TypeDecorator):
    """Un momento vero: data nel database, testo ISO nel codice. `vuoto` = come si legge una data che non c'è."""
    impl = DateTime
    cache_ok = True

    def __init__(self, vuoto: str | None = None):
        super().__init__()
        self.vuoto = vuoto

    def process_bind_param(self, value, dialect):
        return data(value) if value else None

    def process_result_value(self, value, dialect):
        return testo(value) if value is not None else self.vuoto


def istante(**kw):
    """Una colonna «quando»; "" se non si sa."""
    return mapped_column(Istante(""), nullable=True, default="", **kw)


def istante_o_nulla(**kw):
    """Una colonna «quando» che può non esserci ancora (chiuso, usato, deciso…): None."""
    return mapped_column(Istante(), nullable=True, default=None, **kw)


class ConSessione:
    """Una riga che dice in quale **sessione del tavolo** è successa, per id. `sessione` ne legge il numero."""
    sessione_id: Mapped[int | None] = mapped_column(ForeignKey("sessione_tavolo.id", ondelete="SET NULL"),
                                                    nullable=True, default=None, index=True)

    @declared_attr
    def riga_sessione(cls):
        return relationship("SessioneTavolo", viewonly=True)

    @property
    def sessione(self) -> int | None:
        return self.riga_sessione.numero if self.riga_sessione is not None else None


class Quando(ConSessione):
    """La forma di un registro del tavolo: la sessione, l'ora di gioco, l'ora vera. Vuoti = non si sa (le righe di
    prima della revisione 0133 non dicevano tutto)."""
    ora_gioco: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    at: Mapped[str] = istante()
