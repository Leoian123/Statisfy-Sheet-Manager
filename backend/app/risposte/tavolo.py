"""Il tavolo: tiri, campagna, cose da sistemare."""
from __future__ import annotations

from typing import Literal

from .base import Forma, campo, forse
from .scheda import Character


class Campaign(Forma):
    """La campagna. Le quest non ci sono più (D244, revisione 0060): le missioni sono entità (/api/missioni)."""
    id: int
    name: str
    session: int
    master_name: str


class Issue(Forma):
    id: int
    title: str
    text: str
    sev: Literal["bad", "warn"]
    resolved: bool
    decision: str | None


# ---------- Tavolo: tiri d100 e richieste del Master (/api/table) ---------- «Abilità» = un'abilità del catalogo
# che il PG conosce, allegata con l'id della sua istanza (un nodo, D10). «Skill» e «Skill attiva» restano solo nei
# tiri fatti prima del catalogo: non si allegano più.
type RollModKind = Literal["Abilità", "Titolo", "Talento", "Fortuna", "Oggetto", "Derivata", "Skill", "Skill attiva"]


class RollMod(Forma):
    """Allegato a un tiro: modificatore intero tra −999 e 999. Un'abilità si indica con `istanza_id` (il nome lo mette
    il server quando mostra il tiro, con il grado del nodo); un titolo con `titolo_id`, un titolo del catalogo che
    il PG possiede (passo 9); un talento con `talento_id`, allo stesso modo (passo 10). Solo il Bonus Fortuna, che è
    un valore derivato e non un'entità, si indica con `name`. D499: un oggetto con `istanza_id` (la copia
    posseduta), un valore derivato della scheda con `key`."""
    kind: RollModKind
    name: str
    mod: int
    text: str
    istanza_id: int = forse()
    grado: int = forse()
    titolo_id: int = forse()
    talento_id: int = forse()
    oggetto_id: int = forse()
    key: str = forse()
    abilita_id: int = forse()


# Dichiarazione prima del tiro: "sopra" (critico 91–99, supercritico 100) o "sotto" (critico 2–9, supercritico 1).
type RollCall = Literal["sopra", "sotto"]

# Critico calcolato dal server sul naturale e sulla dichiarazione; null = nessun critico.
type RollCrit = Literal["critico", "supercritico"] | None


class RollRettifica(Forma):
    """D499: la rettifica del Master su un tiro: un bonus o malus e/o una soglia nuova, con il motivo."""
    id: int
    mod: int
    soglia: int | None
    motivo: str
    at: str


class RollEsito(Forma):
    """D499: l'esito calcolato con una soglia: riuscito se il totale è ≥ soglia (sopra) o ≤ soglia (sotto)."""
    riuscito: bool
    margine: int


class Roll(Forma):
    """Tiro d100 generato dal server: decine 0–9 (00–90), unità 0–9, naturale 1–100 (00 + 0 = 100)."""
    id: int
    char_id: int | None
    char_name: str
    by: Literal["giocatore", "master"]
    author_id: int
    author_name: str
    reason: str
    tens: int
    units: int
    natural: int
    mods: list[RollMod]
    total: int
    call: RollCall | None = campo("null solo per i tiri del Master senza dichiarazione (e per i tiri di prima dei "
                                  "critici).")
    crit: RollCrit
    secret: bool
    request_id: int | None
    created_at: str
    ora_gioco: int | None = forse("D504: l'ora del mondo del tiro (il presente del PG); null per i tiri di prima")
    soglia: int | None = campo("D499: la soglia chiesta dal Master (null = tiro libero, decide il Master)")
    rettifiche: list[RollRettifica]
    totale_finale: int
    soglia_finale: int | None
    esito: RollEsito | None


class Campagna(Forma):
    """D504, D516: la campagna come la manda `GET /api/table/campagna`"""
    nome: str
    mondo: str | None


type RollRequestStatus = Literal["aperta", "risolta"]


class RollRequest(Forma):
    id: int
    char_id: int
    char_name: str
    what: str
    note: str
    status: RollRequestStatus
    roll_id: int | None
    roll_total: int | None
    roll_natural: int | None
    roll_crit: RollCrit
    soglia: int | None
    call: RollCall | None
    roll_esito: RollEsito | None
    created_at: str


class RientroInfo(Forma):
    username: str
    display_name: str
    scade_at: str


class AnteprimaExp(Forma):
    quanta: int
    livello_prima: int
    exp_pct_prima: int
    livello_dopo: int
    exp_pct_dopo: int
    livelli_guadagnati: int


class EsitoExp(AnteprimaExp):
    riga: str = campo("la riga del registro della plancia («Nome: +N% EXP · LEVEL UP → Lv X»)")
    scheda: Character


class FasciaVita(Forma):
    """Una fascia vale sopra la sua soglia (in % della vita massima); quella a 100 a vita piena; a 0 HP si è «A terra»."""
    id: int = forse()
    nome: str
    soglia: float
