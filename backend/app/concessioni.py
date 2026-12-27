"""Le concessioni (docs/migrazione/SCHEMA.md §3.7b; D6, D9, D18, **D80, D81, D82, D88, D90, D91, D95**, scelta 1000).

È **il solo modulo che legge e scrive `concessione`**: un unico meccanismo per «una fonte concede un'entità», ed è
**tutto** ciò che una fonte dà (D82: una fonte non porta modificatori diretti; un bonus è un'abilità passiva che
porta il modificatore, concessa da qui). Le fonti sono i titoli, i talenti, le classi, le razze, **gli dei** (D137: chi
è devoto di un dio riceve ciò che il dio concede, app/devozione.py) e **gli status** (D81: uno status concede per la
sua durata), ognuna registrandosi con `registra_fonte`.

Una concessione è `{fonte_id, oggetto_id, vincolata, parametri}`, tutti id del catalogo. **Un solo campo** dice
come arriva (D80, scelta 1000):
- **vincolata**: vale solo finché il personaggio ha la fonte. Si **calcola in lettura** e segue la definizione della
  fonte: una concessione aggiunta arriva a chi la fonte la ha, una tolta sparisce. Per una classe «avere la fonte»
  vuol dire che la classe **attuale** è quella o una sua specializzazione: lasciato l'albero la concessione smette di
  valere (non si cancella), e torna se il personaggio torna a quella classe.
- **non vincolata** (predefinito): si **consegna** al personaggio quando riceve la fonte, e da lì è sua. Una
  concessione non vincolata aggiunta dopo viene consegnata anche a chi la fonte la ha già; tolta dalla fonte, ciò che
  è stato consegnato resta. Persa la fonte, resta.

Che cosa si può concedere, e come si realizza:

| Oggetto | vincolata | non vincolata | `parametri` |
|---|---|---|---|
| un'**abilità** | il personaggio ne ha l'istanza (`pg_abilita`, segnata con `concessione_id`) finché la concessione vale: `allinea` la crea e la toglie. È il **livello concesso** (D81) | `pg_abilita.dai`, una volta, se non la conosce già di suo: un'istanza sua, senza `concessione_id` | `grado`: il livello concesso, o il grado di partenza |
| uno **status** | lo ha addosso finché la concessione vale, **senza una riga** e senza durata: si legge da qui (`status_vincolati`) | `status_istanze.applica_con_regole`, una volta, origine `sistema`, con la durata scritta (vuota = perenne): le regole di ogni applicazione e tutte le passive del portatore (D202) | `stack`, `valore`; `durata_s` solo se non vincolata |
| un **oggetto** (D170) | mai: un oggetto concesso è del portatore | `oggetti.dai`, una volta, nella borsa | `quantita` (vuota = 1); D458: `quantita_max` (una quantità a caso fra le due), `probabilita` (in %, vuota = 100: un drop raro) |

**Le fonti con stati (D164).** Un oggetto si detiene posseduto o, in più, indossato: ogni sua concessione dice in
quale stato vale (`vale_se`), e `_concesse` la conta solo se il portatore detiene la fonte così.

**Perché un'abilità vincolata ha un'istanza.** Un'abilità si usa con la sua istanza: l'id serve alle ricariche, allo
storico d'uso, al paradigma, al diario (passo 7c). La verità resta il calcolo (`_concesse`): l'istanza è la riga che
serve a usarla, tenuta allineata in un punto solo (`allinea`), chiamato ogni volta che il possesso o le concessioni
cambiano. Non ha né nome né meccanica.

**Livello concesso e progresso personale (D81).** L'istanza vincolata è il livello concesso: il suo grado è quello
scritto nella concessione (`allinea` lo tiene uguale) e il personaggio la ha anche se conosce già l'abilità di suo.
Il progresso è un'altra riga, l'istanza personale, che nasce allo 0% al primo uso (app/uso.py) e raccoglie lo
storico. `allinea` è l'unico a sapere quando una concessione vincolata comincia e smette di valere: quando smette
toglie il livello concesso e **nulla di personale**, tranne l'istanza nata al primo uso che è ancora senza progresso
(`pg_abilita.chiudi_provvisorie`). Se la concessione torna a valere il livello concesso rinasce, e l'istanza
personale è rimasta com'era.

**Lo status come fonte (D81).** Chi ha addosso uno status (una riga di `status_istanza`: lo dice
app/status_istanze.py, che avvisa qui quando uno status arriva e quando se ne va) ha ciò che lo status concede:
- **vincolata** = finché lo status è addosso. Vale anche per uno status che il portatore ha senza riga, perché
  un'altra fonte glielo concede in modo vincolato (`vincolanti` segue la catena);
- **non vincolata** = consegnata una volta, quando lo status arriva (non a ogni stack), e resta dopo che è finito.
Solo PG e PNG. **L'esemplare di una creatura (D386)** riceve ciò che concedono le fonti che lo dicono suo (oggi gli
eventi, D385): status vincolati, abilità vincolate (istanze con `creatura_id`), la prima volta e l'insight come un PG.

**Da dove viene un'abilità (`provenienza`).** Si calcola in lettura, senza altre colonne (D80: «nessun'altra
modifica allo schema»): un'istanza vincolata viene dalla sua concessione; un'istanza del personaggio viene dalla
fonte **che detiene adesso** e che la concede in modo non vincolato. Persa la fonte, l'abilità resta ed è solo sua.
È ciò che la spiegazione di un numero mostra sotto il nome della passiva (D82), che decide la colonna «Titoli»
(D21) e che dice se un tetto viene da un talento (D69).

**Ricevere e contare (D88, D90, D95).** Una concessione viene **ricevuta**:
- quando una **non vincolata** viene consegnata (`_consegna`). Ogni consegna si conta, per personaggio e per
  concessione (app/consegne.py). Chi crea la fonte può dichiarare sulla singola concessione un numero massimo di
  consegne (`limite_consegne`; vuoto = senza limite, non zero): raggiunto il limite, le consegne dopo non danno
  nulla, nemmeno un insight. Uno status che arriva su chi non lo aveva è una consegna nuova ogni volta (D90);
- **la prima volta che una vincolata vale per il personaggio** (`allinea`, il solo che sa quando una concessione
  vincolata comincia a valere): l'arrivo della fonte, oppure il momento in cui il Master aggiunge la concessione a
  una fonte che il personaggio ha già. **Una volta sola per personaggio e per concessione (D95)**: se smette di
  valere e poi riprende (classe lasciata e ripresa, titolo tolto e ridato, status riapplicato) è la stessa relazione
  che continua, non un evento nuovo. Il programma lo ricorda con la riga di `consegna` di quella concessione.
**Nessuna ricompensa va sprecata (D88, D91).** Ricevere un'abilità che il personaggio ha già di suo non la abbassa
mai: vale il grado più alto fra il suo e quello ricevuto, e il più basso dei due diventa avanzamento su quel grado
(app/insight.py). Se la ha a un grado non inferiore resta dov'è e riceve un insight; se la ha **più in basso** e la
concessione non è vincolata **sale al grado consegnato** e il suo percorso diventa insight (D91). Una vincolata più
alta è un prestito (D89), non un insight. L'insight resta anche se la fonte si perde.

Chi sa **chi possiede che cosa** si registra con `registra_fonte`: questo modulo non conosce le tabelle di possesso
(`pg_titolo`, `pg_talento`, `pg_classe`, `razza_id`, `devozione`).

**Le fonti fuori dal catalogo (D264).** Una fonte è di solito una voce del catalogo (`concessione.fonte_id`). Un tipo
di fonte può però registrarsi con la sua **colonna** (`registra_fonte(..., colonna=...)`): le sue concessioni
indicano la fonte lì e non in `fonte_id` (il vincolo `fonte` della tabella ne vuole esattamente una). Oggi è la
missione (`missione_id`, D253: concede finché una sua partecipazione è aperta, app/missioni.py) e una sola sua
partecipazione (`partecipazione_id`, D273: concede ai suoi titolari finché è aperta); domani un dungeon o
un evento con la loro colonna, senza toccare il motore. Il motore non chiede quale fonte sia: una fonte detenuta
fuori dal catalogo è `{voce_id: None, esterna: (colonna, id), tipo, nome, acquisito_at}`, e tutto il resto passa da
`_chiave` (la fonte) e `_chiave_riga` (la fonte di una concessione). Un tipo può dichiarare `solo_vincolate`: le sue
concessioni valgono solo finché la fonte le mantiene (D124), e non si consegnano.

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

import math
import random
from typing import Any, Callable, Iterable, Mapping, NamedTuple

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import event, false, inspect, or_, select
from sqlalchemy.orm import Session

from .portatore import e_portatore, Portatore
from . import abilita as AB
from . import anello_commercio
from . import catalogo
from . import consegne as CG
from . import insight as INS
from . import memo
from . import registro
from . import segreti_influssi
from . import modificatori as MOD
from . import pg_abilita as PA
from . import portatore as PT
from . import rules
from . import status as ST
from . import status_copia as SC
from . import status_istanze as SI
from . import tipi_danno as TD
from . import statistiche_fonte as SF
from .models import Abilita, Character, Concessione, CreaturaIstanza, Npc, PgAbilita, Status, Voce

# I tipi di voce che si possono concedere oggi: ognuno ha la sua realizzazione qui sotto. Aggiungerne uno è scrivere
# quella realizzazione (un titolo che concede un altro titolo…). D170: un **oggetto** del catalogo si consegna una
# volta, con la quantità (app/oggetti.py `dai`).
OGGETTI = ("abilita", "status", "oggetto")
MAX_RIGHE = 50
MAX_BONUS = 20
GRADO_MAX = 99
LIMITE_MAX = 999
# D703: la condizione sul grado di chi riceve, come le colonne di `concessione`
CAMPI_CONDIZIONE = ("se_abilita_id", "se_grado_da", "se_grado_sotto")
# ciò che di una concessione si copia o si riscrive da un'altra (la sua riga, senza l'id)
CAMPI_RIGA = ("oggetto_id", "vincolata", "parametri", "limite_consegne", "vale_se", *CAMPI_CONDIZIONE)
NOME_MAX = 120
QUANTITA_MAX = 10 ** 6
_PARAMETRI = {"abilita": ("grado", "valore"), "status": ("stack", "valore", "durata_s"),
              "oggetto": ("quantita", "quantita_max", "probabilita")}  # D458: monete a caso, drop rari
# D458: il caso delle consegne di oggetti (quantità fra due numeri, drop raro). Un oggetto solo del modulo, che una
# prova può sostituire con un `random.Random` con il suo seme.
CASO = random.Random()
NOMI_VINCOLO = {True: "finché ha la fonte", False: "una volta, e resta"}
# D164: come si legge lo stato in cui una concessione vale, per una fonte che ne ha (un oggetto)
NOMI_STATO = SF.NOMI_STATO  # D524: una fonte, app/statistiche_fonte.py
# D164: «posseduto» è una scelta esplicita, e l'editor avvisa che vale anche dalla borsa
AVVISO_POSSEDUTO = "Vale mentre è posseduto: anche se l'oggetto resta nella borsa, senza indossarlo."
# Nessuna fonte di concessioni ha modificatori propri (D82). Uno status sì: agisce anche in proprio (D113).
SENZA_MODIFICATORI = (f"Una fonte ({', '.join(SF.TIPI_FONTE)}) non porta modificatori diretti: un bonus è un'abilità "
                      "passiva concessa. Scrivilo in «bonus»: nasce la passiva e la concessione che la dà.")


class ConcessioneNonValida(ValueError):
    """Concessione rifiutata: fonte, oggetto o parametri non ammessi."""


class RigaIn(BaseModel):
    """Una concessione come la manda un editor. `id` = la riga che si sta correggendo; senza, è nuova.
    `vincolata`: vera = vale solo finché il personaggio ha la fonte; falsa = consegnata, e resta. Non indicata: la
    proposta del tipo di fonte (`registra_fonte`, `vincolata_proposta`): falsa per ogni fonte (D80), vera per le
    abilità e gli status di un oggetto (D172); un oggetto concesso mai (D170).
    `limite_consegne` (D90): quante volte al massimo uno stesso personaggio la riceve; vuoto = senza limite."""
    model_config = ConfigDict(extra="forbid")
    id: int | None = None
    oggetto_id: int
    vincolata: bool | None = None
    parametri: dict[str, Any] | None = None
    limite_consegne: int | None = Field(None, ge=1, le=LIMITE_MAX)
    # D164: per una fonte che ha stati (un oggetto) quando la concessione vale; vuoto = il primo dichiarato
    # («indossato»). Per le altre fonti resta vuoto
    vale_se: str | None = Field(None, max_length=20)
    # D703: vale solo per chi in quell'abilità ha un grado da `se_grado_da` in su e/o sotto `se_grado_sotto`
    se_abilita_id: int | None = None
    se_grado_da: int | None = Field(None, ge=1, le=GRADO_MAX)
    se_grado_sotto: int | None = Field(None, ge=1, le=GRADO_MAX)


class BonusIn(BaseModel):
    """**Un bonus scritto nell'editor di una fonte** (D82, «+5 Forza»): con un solo gesto nasce l'abilità passiva che
    porta quei modificatori e la concessione che la dà. `nome` = il nome della passiva (senza, lo propone il
    programma dal nome della fonte e dal bonus); `descrizione` = quella della passiva (senza: «Bonus di …»);
    `modificatori` come nell'editor di una passiva. `vincolata` non indicata: la proposta del tipo di fonte, falsa
    per ogni fonte (D82) tranne un oggetto (D172: la passiva è un'abilità che l'oggetto concede)."""
    model_config = ConfigDict(extra="forbid")
    nome: str | None = Field(None, min_length=1, max_length=NOME_MAX)
    descrizione: str | None = Field(None, max_length=4000)
    vincolata: bool | None = None
    modificatori: list[MOD.RigaIn] = Field(default_factory=list, max_length=20)
    vale_se: str | None = Field(None, max_length=20)  # D164, come per `RigaIn`
    resistenza: "ResistenzaIn | None" = None  # D549: la passiva resiste anche a questi tipi di danno


class ResistenzaIn(BaseModel):
    """**Una resistenza scritta nell'editor di una fonte** (D549, «Subisce −20% da Fuoco»): la passiva del bonus ha il
    comportamento «resistenza» con questi tipi di danno come dato (D121), e la percentuale è l'intensità della
    concessione che la dà (`parametri.valore`, D112)."""
    model_config = ConfigDict(extra="forbid")
    tipi_danno: list[str] = Field(min_length=1, max_length=30)  # riferimenti a un tipo di danno (app/tipi_danno.py)
    valore: float = Field(gt=0, le=100)


BonusIn.model_rebuild()


def righe_di(dati: Iterable[RigaIn] | None) -> list[dict] | None:
    return None if dati is None else [r.model_dump() for r in dati]


def bonus_di(dati: Iterable[BonusIn] | None) -> list[dict] | None:
    return None if dati is None else [b.model_dump() for b in dati]


# ---------------------------------------------------------------- chi possiede le fonti

class _Fonte(NamedTuple):
    detenute: Callable[[Session, Any], list[dict]]    # (db, portatore) -> le fonti di quel tipo che **detiene**
    detentori: Callable[[Session, int], list]         # (db, voce_id)   -> chi detiene quella fonte
    vincolanti: Callable[[Session, Any], list[dict]]  # (db, portatore) -> le fonti le cui concessioni vincolate valgono adesso
    vincolati: Callable[[Session, int], list]         # (db, voce_id)   -> per chi valgono le sue concessioni vincolate
    stati: tuple[str, ...] = ()                       # D164: gli stati in cui la fonte si detiene (un oggetto)
    detentori_in: Callable[[Session, int, str], list] | None = None  # (db, voce_id, stato) -> chi la detiene così
    vincolata_proposta: bool = False                  # D172: come nasce una concessione di abilità o status non indicata
    una_consegna: bool = False                        # D173: una non vincolata si consegna una volta per personaggio
    colonna: str = "fonte_id"                         # D264: dove una concessione indica una fonte di questo tipo
    nome: Callable[[Session, int], str] | None = None  # D264: il nome di una fonte fuori dal catalogo
    solo_vincolate: bool = False                      # D264, D124: concede solo finché la fonte lo mantiene
    editor: bool = False                              # D515: le sue concessioni si scrivono dalla rotta di ogni fonte
    stati_facoltativi: bool = False                   # D714: `vale_se` vuoto vuol dire qualcosa (uno status: addosso)


# {tipo di fonte: _Fonte}. Ogni fonte è {voce_id, tipo, nome, acquisito_at}; una fonte con stati porta in più `stati`,
# quelli in cui il portatore la detiene adesso. Una fonte fuori dal catalogo (D264) ha `voce_id` vuoto e
# `esterna` = (colonna, id).
_FONTI: dict[str, _Fonte] = {}


class FonteEsterna(NamedTuple):
    """Una fonte fuori dal catalogo (D264), come la usano le funzioni che scrivono le concessioni al posto di una
    `Voce`: il tipo registrato, l'id nella sua tabella, il nome, la colonna di `concessione`."""
    tipo: str
    id: int
    nome: str
    colonna: str


def _chiave(f: Mapping) -> tuple[str, int]:
    """La fonte detenuta come la indica una concessione: (colonna, id). Una voce del catalogo è («fonte_id», id)."""
    e = f.get("esterna")
    return (e[0], e[1]) if e else ("fonte_id", f["voce_id"])


def _colonna(v: Any) -> str:
    return v.colonna if isinstance(v, FonteEsterna) else "fonte_id"


def _colonne_esterne() -> list[str]:
    return [f.colonna for f in _fonti_registrate().values() if f.colonna != "fonte_id"]


def _chiave_riga(c: Concessione) -> tuple[str, int]:
    """La fonte di una concessione: (colonna, id)."""
    if c.fonte_id is not None:
        return ("fonte_id", c.fonte_id)
    for col in _colonne_esterne():
        if getattr(c, col) is not None:
            return (col, getattr(c, col))
    raise ConcessioneNonValida(f"La concessione {c.id} non ha una fonte.")  # pragma: no cover: il vincolo `fonte`


def _dove(chiavi: Iterable[tuple[str, int]]):
    """La condizione «la concessione viene da una di queste fonti» (D264: ognuna nella sua colonna)."""
    per_col: dict[str, set[int]] = {}
    for col, i in chiavi:
        per_col.setdefault(col, set()).add(i)
    return or_(*(getattr(Concessione, col).in_(ids) for col, ids in per_col.items())) if per_col else false()


def _righe_di(db: Session, chiavi: Iterable[tuple[str, int]], *, vincolata: bool, tipo: str) -> list[Concessione]:
    """Le concessioni (vincolate o no) di quelle fonti il cui oggetto è di quel tipo, per id. Lette una volta per
    sessione finché nessuno scrive il catalogo (app/memo.py, scelta 4452): le chiedono di nuovo, con le stesse fonti,
    le vincolanti e gli status vincolati di ogni portatore. Chi le riceve non le modifica."""
    chiavi = frozenset(chiavi)
    return memo.di_catalogo(db, ("concessioni.righe", chiavi, vincolata, tipo), lambda: list(db.scalars(
        select(Concessione).join(Voce, Voce.id == Concessione.oggetto_id)
        .where(_dove(chiavi), Concessione.vincolata.is_(vincolata), Voce.tipo == tipo)
        .order_by(Concessione.id))), copia=False)


def _tipo_di_colonna(col: str) -> tuple[str, _Fonte] | None:
    return next(((t, f) for t, f in _fonti_registrate().items() if f.colonna == col), None)


def esterne_che_concedono(db: Session, tipo: str) -> set[int]:
    """Gli id delle fonti fuori dal catalogo di quel tipo che concedono qualcosa (D264): chi le detiene chiede di
    calcolare solo queste."""
    col = getattr(Concessione, _fonti_registrate()[tipo].colonna)
    return memo.di_catalogo(db, ("concessioni.esterne", tipo),
                            lambda: set(db.scalars(select(col).distinct().where(col.is_not(None)))))


def voci_che_concedono(db: Session, tipo: str) -> frozenset[int]:
    """Gli id delle voci di quel tipo che concedono qualcosa (D515): chi le detiene chiede di calcolare solo queste,
    come `esterne_che_concedono` per le fonti fuori dal catalogo."""
    return memo.di_catalogo(db, ("concessioni.voci_che_concedono", tipo), lambda: frozenset(db.scalars(
        select(Concessione.fonte_id).join(Voce, Voce.id == Concessione.fonte_id).where(Voce.tipo == tipo).distinct())))


def fonti_nello_stato(db: Session, stato: str) -> frozenset[int]:
    """Gli id delle voci che concedono qualcosa in quello stato (D703): chi vi entra e non c'è non calcola niente."""
    return memo.di_catalogo(db, ("concessioni.nello_stato", stato), lambda: frozenset(db.scalars(
        select(Concessione.fonte_id).where(Concessione.vale_se == stato, Concessione.fonte_id.is_not(None)).distinct())))


def da_una_copia(db: Session, status_id: int) -> bool:
    """Quello status, o uno da cui deriva, concede qualcosa a chi ha, indossa o studia la copia su cui è messo (D714)?"""
    return db.scalar(select(Concessione.id).where(Concessione.fonte_id.in_(ST.catena_di(ST.genitori(db), status_id)),
                                                  Concessione.vale_se.is_not(None)).limit(1)) is not None


def voci_che_danno(db: Session, abilita_ids: Iterable[int]) -> set[int]:
    """Gli id delle voci del catalogo che concedono una di quelle abilità (D721)."""
    return set(db.scalars(select(Concessione.fonte_id).where(Concessione.fonte_id.is_not(None),
                                                             Concessione.oggetto_id.in_(list(abilita_ids)))))


def finche_ha(db: Session, p: Portatore, oggetto_ids: Iterable[int]) -> list[tuple[int, str | None]]:
    """Le voci del catalogo che danno una di quelle cose a chi le ha, finché le ha: [(la voce, in quale stato)]. Conta la
    condizione sul grado del portatore (D703, D722)."""
    return [(c.fonte_id, c.vale_se) for c in db.scalars(select(Concessione).where(
        Concessione.fonte_id.is_not(None), Concessione.vincolata, Concessione.oggetto_id.in_(list(oggetto_ids))))
        if vale_per_grado(db, p, c)]


def fonte_esterna(db: Session, tipo: str, eid: int) -> FonteEsterna:
    """La fonte fuori dal catalogo di quel tipo e con quell'id (D264), per `imposta` e `aggiungi_bonus`."""
    f = _fonti_registrate().get(tipo)
    if f is None or f.colonna == "fonte_id":
        raise ConcessioneNonValida(f"«{tipo}» non è una fonte fuori dal catalogo.")
    return FonteEsterna(tipo, eid, f.nome(db, eid) if f.nome is not None else f"{tipo} {eid}", f.colonna)


def fonte_per(db: Session, tipo: str, fid: int, *, solo_editor: bool = True) -> Voce | FonteEsterna:
    """**Una fonte indicata in modo generico** (D515, risposta 8): il tipo registrato e l'id. Una voce del catalogo è
    la voce con quell'id e di quel tipo; una fonte fuori dal catalogo è la riga della sua tabella (quella a cui punta
    la sua colonna di `concessione`). `solo_editor`: solo i tipi che lo dichiarano (`registra_fonte(editor=True)`):
    gli altri hanno il loro editor, con le loro regole."""
    f = _fonti_registrate().get(tipo)
    if f is None or (solo_editor and not f.editor):
        raise ConcessioneNonValida(f"«{tipo}» non è un tipo di fonte che si scrive da qui.")
    if f.colonna == "fonte_id":
        v = db.get(Voce, fid)
        if v is None or v.tipo != tipo:
            raise ConcessioneNonValida(f"Non c'è una fonte di tipo «{tipo}» con id {fid}.")
        return v
    dest = next(iter(Concessione.__table__.c[f.colonna].foreign_keys)).column.table
    if db.execute(select(dest.c.id).where(dest.c.id == fid)).first() is None:
        raise ConcessioneNonValida(f"Non c'è una fonte di tipo «{tipo}» con id {fid}.")
    return fonte_esterna(db, tipo, fid)


def tipi_con_editor() -> list[str]:
    """I tipi di fonte le cui concessioni si scrivono dalla rotta di ogni fonte (D515)."""
    return [t for t, f in _fonti_registrate().items() if f.editor]


def di_fonte(db: Session, fonte: Voce | FonteEsterna) -> list[dict]:
    """Le concessioni di una fonte qualunque, come `di_fonti` le dà per una voce (D515)."""
    return di_esterna(db, fonte) if isinstance(fonte, FonteEsterna) else di_fonti(db, [fonte.id]).get(fonte.id, [])


def registra_fonte(tipo: str, detenute: Callable[[Session, Any], list[dict]], detentori: Callable[[Session, int], list],
                   *, vincolanti: Callable[[Session, Any], list[dict]] | None = None,
                   vincolati: Callable[[Session, int], list] | None = None, stati: tuple[str, ...] = (),
                   detentori_in: Callable[[Session, int, str], list] | None = None,
                   vincolata_proposta: bool = False, una_consegna: bool = False, colonna: str = "fonte_id",
                   nome: Callable[[Session, int], str] | None = None, solo_vincolate: bool = False,
                   editor: bool = False, stati_facoltativi: bool = False) -> None:
    """`detenute` / `detentori`: chi **ha ricevuto** la fonte (a loro si consegnano le concessioni non vincolate).
    `vincolanti` / `vincolati`: per chi le concessioni **vincolate** valgono adesso. Sono la stessa cosa per titoli,
    talenti e razza; per le classi no (D80): si detengono tutte le classi acquisite, ma vincolano solo l'attuale e
    le sue madri.
    **Gli stati (D164)**: una fonte può detenersi in più modi (un oggetto: posseduto, e in più indossato). Li dichiara
    `stati` (il primo è quello che un editor propone); ogni fonte detenuta porta allora `stati`, quelli in cui il
    portatore la detiene adesso, e ogni concessione e ogni riga di statistica di quella fonte dice in quale stato
    vale (`vale_se`). `detentori_in` = chi la detiene in quello stato. Il motore non chiede da dove viene.
    **Uno stato facoltativo (D714)**: con `stati_facoltativi` un `vale_se` vuoto resta vuoto, e la concessione vale per chi
    detiene la fonte in proprio: uno status concede a chi lo ha addosso, oppure a chi ha, indossa o studia la copia su cui è
    messo. Una fonte così porta `addosso`, falso quando il portatore ne ha solo una copia.
    **La proposta (D172)**: `vincolata_proposta` = come nasce una concessione di abilità o di status che non dice se
    è vincolata (un oggetto: vincolata; le altre fonti: no, D80). Un oggetto concesso non è mai vincolato (D170).
    **Una consegna sola (D173)**: con `una_consegna` ogni concessione non vincolata (e ogni riga di statistica non
    vincolata) della fonte si consegna una volta per personaggio: la prima volta che la riceve, in qualunque stato e
    con qualunque copia. È il limite di consegne di D90 che vale 1 quando la concessione non ne dichiara uno.
    **Fuori dal catalogo (D264)**: `colonna` = la colonna di `concessione` che indica una fonte di questo tipo (una
    colonna con la sua foreign key, nel vincolo `fonte`); `nome(db, id)` = come si chiama; `solo_vincolate` = le sue
    concessioni valgono solo finché la fonte le mantiene (D124) e non si consegnano. `detentori` e `vincolati`
    ricevono allora l'id nella sua tabella, e le fonti detenute sono {voce_id: None, esterna: (colonna, id), …}.
    **La rotta di ogni fonte (D515)**: con `editor` le concessioni del tipo si leggono e si scrivono da
    `/api/fonti/{tipo}/{id}/concessioni` (`fonte_per`), senza un editor scritto per lui."""
    _FONTI[tipo] = _Fonte(detenute, detentori, vincolanti or detenute, vincolati or detentori, tuple(stati),
                          detentori_in, vincolata_proposta, una_consegna, colonna, nome, solo_vincolate, editor, stati_facoltativi)


def _fonti_registrate() -> dict[str, _Fonte]:
    from . import classi, devozione, eventi, famigli, fonti_mondo, missioni, oggetti, razze, talenti, titoli  # noqa: F401  import locale: caricandosi si registrano come fonti
    return _FONTI


def stati_di(tipo: str) -> tuple[str, ...]:
    """Gli stati in cui una fonte di quel tipo si detiene (D164); vuoto per le fonti che non ne hanno."""
    f = _fonti_registrate().get(tipo)
    return f.stati if f is not None else ()


def stati_facoltativi(tipo: str) -> bool:
    """Per quel tipo di fonte «quando vale» può restare vuoto, e vuol dire «per chi la ha in proprio» (D714)?"""
    f = _fonti_registrate().get(tipo)
    return f.stati_facoltativi if f is not None else False


def vincolata_proposta(tipo: str) -> bool:
    """Come nasce una concessione di abilità o di status di quel tipo di fonte che non dice se è vincolata (D172)."""
    f = _fonti_registrate().get(tipo)
    return f.vincolata_proposta if f is not None else False


def una_consegna(tipo: str) -> bool:
    """Le non vincolate di quel tipo di fonte si consegnano una volta per personaggio (D173)?"""
    f = _fonti_registrate().get(tipo)
    return f.una_consegna if f is not None else False


def limite_di(db: Session, c: Concessione) -> int | None:
    """**Il limite di consegne che vale per la concessione** (D90, D173): quello che dichiara; senza, 1 per una fonte
    che consegna una volta sola (un oggetto), altrimenti nessuno."""
    if c.limite_consegne is not None:
        return c.limite_consegne
    if c.fonte_id is None:  # D264: una fonte fuori dal catalogo; D515: un possedimento, un rango consegnano
        t = _tipo_di_colonna(_chiave_riga(c)[0])
        return 1 if t is not None and t[1].una_consegna else None
    v = db.get(Voce, c.fonte_id)
    return 1 if v is not None and una_consegna(v.tipo) else None


def vale_nello_stato(fonte: Mapping, vale_se: str | None) -> bool:
    """Una concessione (o una riga di statistica) con quel `vale_se` vale per la fonte detenuta `fonte`? Senza
    `vale_se` sì, se la detiene in proprio (D714: non uno status che sta solo su una sua copia); con, se il portatore detiene
    la fonte in quello stato (D164)."""
    return fonte.get("addosso", True) if vale_se is None else vale_se in (fonte.get("stati") or ())


def vale_per_grado(db: Session, p: Any, c: Concessione | Mapping) -> bool:
    """**La condizione sul grado di chi riceve** (D703): il grado che ha di suo in quell'abilità, 0 se non la ha. Ciò
    che una fonte gli presta non conta: una concessione non decide da sé se vale. Senza un portatore (`date_da` di una
    fonte che nessuno ha) una condizione non si può dire vera."""
    aid, da, sotto = ((c.get(k) if isinstance(c, Mapping) else getattr(c, k)) for k in CAMPI_CONDIZIONE)
    if aid is None:
        return True
    if p is None or not e_portatore(p):
        return False
    g = PA.grado_proprio(db, p, aid)
    return (da is None or g >= da) and (sotto is None or g < sotto)


def _condizione(db: Session, g: Mapping) -> dict:
    """La condizione sul grado di una riga, controllata: {se_abilita_id, se_grado_da, se_grado_sotto}."""
    aid, da, sotto = (g.get(k) for k in CAMPI_CONDIZIONE)
    if aid is None:
        if da is not None or sotto is not None:
            raise ConcessioneNonValida("Concessione: la condizione sul grado vuole l'abilità da guardare.")
        return dict.fromkeys(CAMPI_CONDIZIONE)
    a = db.get(Abilita, aid) if isinstance(aid, int) and not isinstance(aid, bool) else None
    if a is None:
        raise ConcessioneNonValida("Concessione: l'abilità della condizione sul grado non è nel catalogo.")
    if da is None and sotto is None:
        raise ConcessioneNonValida(f"Concessione: la condizione su «{a.voce.nome}» vuole un grado («da» o «sotto»).")
    da = None if da is None else _intero(da, "il grado «da» della condizione", 1, GRADO_MAX)
    sotto = None if sotto is None else _intero(sotto, "il grado «sotto» della condizione", 1, GRADO_MAX)
    if da is not None and sotto is not None and da >= sotto:
        raise ConcessioneNonValida("Concessione: nella condizione sul grado «da» è più basso di «sotto».")
    return {"se_abilita_id": aid, "se_grado_da": da, "se_grado_sotto": sotto}


def testo_condizione(nome: str | None, da: int | None, sotto: int | None) -> str:
    """«solo con «Conoscenza di Anima» sotto il grado V»."""
    rom = lambda g: rules.ROMAN[g] if g < len(rules.ROMAN) else str(g)  # noqa: E731
    quanto = " e ".join(x for x in (f"dal grado {rom(da)}" if da is not None else "",
                                    f"sotto il grado {rom(sotto)}" if sotto is not None else "") if x)
    return f"solo con «{nome or 'abilità'}» {quanto}"


def detentori_nello_stato(db: Session, fonte: Voce, vale_se: str | None) -> list:
    """Chi detiene la fonte nello stato in cui una sua concessione vale: tutti i detentori, se non ce n'è uno."""
    f = _fonti_registrate()[fonte.tipo]
    if vale_se is not None and f.detentori_in is not None:
        return list(f.detentori_in(db, fonte.id, vale_se))
    return list(f.detentori(db, fonte.id))


def vale_se_di(fonte: Voce, grezzo: Any, errore: type[Exception], *, fra: Iterable[str] | None = None) -> str | None:
    """Il `vale_se` di una riga della fonte, controllato (D164): per una fonte con stati uno di loro (vuoto = il
    primo, «indossato», quello che l'editor propone; vuoto resta vuoto dove lo stato è facoltativo, D714); per le altre vuoto. `fra` = solo questi stati (una riga di
    statistica non vale «mentre lo si studia», D703)."""
    stati = tuple(s for s in stati_di(fonte.tipo) if fra is None or s in fra)
    if not stati:
        if grezzo not in (None, ""):
            raise errore(f"«Quando vale» si dice solo per una fonte che lo dichiara (un oggetto), non per «{fonte.tipo}».")
        return None
    if grezzo in (None, ""):
        return None if stati_facoltativi(fonte.tipo) else stati[0]
    if grezzo not in stati:
        raise errore(f"«Quando vale»: uno fra {', '.join(stati)}.")
    return grezzo


def _ordinate(fonti: Iterable[dict]) -> list[dict]:
    return sorted(fonti, key=lambda v: (str(v.get("acquisito_at") or ""), *_chiave(v)))


def detenute(db: Session, p: Portatore) -> list[dict]:
    """Tutte le fonti che il portatore detiene, di ogni tipo registrato, dalla più vecchia."""
    return _ordinate(v for f in _fonti_registrate().values() for v in f.detenute(db, p))


def vincolanti(db: Session, p: Portatore) -> list[dict]:
    """Le fonti le cui concessioni vincolate valgono adesso per il portatore, dalla più vecchia. **Uno status che il
    portatore ha per una concessione vincolata** (senza riga: `status_vincolati`) è a sua volta una fonte (D81), con
    gli status da cui deriva: la catena si segue finché aggiunge qualcosa, una volta per status.
    Calcolate una volta per sessione finché nessuno scrive (app/memo.py, scelta 3950): chi chiama riceve una sua copia."""
    if getattr(p, "id", None) is None:
        return _vincolanti(db, p)
    return memo.di_sessione(db, ("concessioni.vincolanti", type(p).__name__, p.id), lambda: _vincolanti(db, p))


def _vincolanti(db: Session, p: Portatore, *, tranne: str | None = None) -> list[dict]:
    return _con_catena(db, [v for t, f in _fonti_registrate().items() if t != tranne for v in f.vincolanti(db, p)], p)


def _con_catena(db: Session, fonti: list[dict], p: Any = None) -> list[dict]:
    """Quelle fonti e gli status che concedono in modo vincolato, a loro volta fonti (D81), dalla più vecchia."""
    visti = {_chiave(f): f for f in fonti}
    nuove = list(fonti)
    genitori: dict | None = None
    while nuove:
        da = {_chiave(f): f for f in nuove}
        righe = _righe_di(db, da, vincolata=True, tipo="status")
        nuove, ancora = [], []
        for c in righe:
            fonte = da[_chiave_riga(c)]
            # D164: la fonte non è detenuta in quello stato; D703: il grado di chi riceve non è quello chiesto
            if not vale_nello_stato(fonte, c.vale_se) or not vale_per_grado(db, p, c):
                continue
            if genitori is None:
                genitori = ST.genitori(db)
            for a in ST.catena_di(genitori, c.oggetto_id):
                gia = visti.get(("fonte_id", a))
                if gia is None:
                    f = {"voce_id": a, "tipo": "status", "nome": "", "acquisito_at": fonte.get("acquisito_at") or ""}
                    visti[("fonte_id", a)] = f
                    nuove.append(f)
                elif not gia.get("addosso", True):  # D714: stava solo su una sua copia, ora lo ha anche addosso
                    gia["addosso"] = True
                    ancora.append(gia)
        if nuove:
            nomi = _nomi(db, {f["voce_id"] for f in nuove})
            for f in nuove:
                f["nome"] = nomi[f["voce_id"]].nome if f["voce_id"] in nomi else f"status {f['voce_id']}"
            fonti += nuove
        nuove += ancora
    return _ordinate(fonti)


def _per_chi_vincola(db: Session, v: Voce, visti: set[int] | None = None) -> list:
    """Tutti quelli per cui le concessioni vincolate di quella fonte valgono adesso. Per uno status: chi lo ha
    addosso e chi lo ha perché un'altra fonte glielo concede in modo vincolato (lui o uno status che ne deriva)."""
    visti = set() if visti is None else visti
    if (_colonna(v), v.id) in visti:
        return []
    visti.add((_colonna(v), v.id))
    out = list(_fonti_registrate()[v.tipo].vincolati(db, v.id))
    if v.tipo == "status":
        genitori = ST.genitori(db)
        ids = [i for i in genitori if v.id in ST.catena_di(genitori, i)]
        q = (select(Voce).join(Concessione, Concessione.fonte_id == Voce.id)
             .where(Concessione.oggetto_id.in_(ids), Concessione.vincolata.is_(True)).order_by(Voce.id))
        for fonte in db.scalars(q).unique():
            if fonte.tipo in _FONTI:
                out += _per_chi_vincola(db, fonte, visti)
        # D264: anche le fonti fuori dal catalogo che concedono lo status (una missione aperta)
        for col in _colonne_esterne():
            tipo, f = _tipo_di_colonna(col)
            for eid in db.scalars(select(getattr(Concessione, col)).distinct().where(
                    getattr(Concessione, col).is_not(None), Concessione.oggetto_id.in_(ids),
                    Concessione.vincolata.is_(True))):
                if (col, eid) not in visti:
                    visti.add((col, eid))
                    out += list(f.vincolati(db, eid))
    return out


def ci_sono_fonti(db: Session, tipo: str) -> bool:
    """Almeno una voce di quel tipo concede qualcosa? (Lo chiede app/status_istanze.py prima di seguire uno status
    come fonte: quasi sempre la risposta è no, e costa una lettura.)"""
    return db.scalar(select(Concessione.id).join(Voce, Voce.id == Concessione.fonte_id).where(Voce.tipo == tipo)
                     .limit(1)) is not None


# ---------------------------------------------------------------- validazione

def _intero(v, cosa: str, minimo: int, massimo: int) -> int:
    if isinstance(v, bool) or not isinstance(v, int) or not minimo <= v <= massimo:
        raise ConcessioneNonValida(f"Concessione: {cosa} è un numero intero da {minimo} a {massimo}.")
    return v


def _parametri(tipo: str, vincolata: bool, grezzi: Any, a: Abilita | None) -> dict | None:
    """I parametri validati per quel tipo di oggetto: solo le chiavi previste, con valori sensati. Vuoti = None."""
    if grezzi is None or grezzi == {}:
        return None
    if not isinstance(grezzi, Mapping):
        raise ConcessioneNonValida("Concessione: i parametri sono un oggetto.")
    ammessi = _PARAMETRI[tipo]
    fuori = sorted(k for k in grezzi if k not in ammessi)
    if fuori:
        raise ConcessioneNonValida(f"Concessione: parametro non previsto ({', '.join(map(str, fuori))}). "
                                   f"Per questo tipo valgono: {', '.join(ammessi)}.")
    out: dict = {}
    if tipo == "abilita":
        if grezzi.get("grado") is not None:
            out["grado"] = _intero(grezzi["grado"], "il grado di partenza", 1, GRADO_MAX)
            if a is not None and out["grado"] > PA.x_di(a):
                raise ConcessioneNonValida(f"Concessione: il grado di partenza non supera il grado che chiude il ciclo "
                                           f"di «{a.voce.nome}» ({PA.x_di(a)}).")
        if grezzi.get("valore") is not None:
            # D112: l'intensità con cui la fonte concede l'abilità. La leggono le righe di modificatore della passiva
            # che non hanno un valore proprio (`modificatori._da_abilita`). Uno status non la scrive qui: la sua
            # intensità è quella dell'istanza addosso al portatore.
            v = grezzi["valore"]
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or abs(v) > 1e9:
                raise ConcessioneNonValida("Concessione: l'intensità dell'abilità concessa è un numero.")
            out["valore"] = float(v)
    elif tipo == "oggetto":  # D170: quante copie si consegnano; vuoto = 1
        if grezzi.get("quantita") is not None:
            out["quantita"] = _intero(grezzi["quantita"], "la quantità", 1, QUANTITA_MAX)
        if grezzi.get("quantita_max") is not None:  # D458: una quantità a caso fra `quantita` (vuota = 1) e questa
            out["quantita_max"] = _intero(grezzi["quantita_max"], "la quantità massima", 1, QUANTITA_MAX)
            if out["quantita_max"] < out.get("quantita", 1):
                raise ConcessioneNonValida("Concessione: la quantità massima è almeno la quantità.")
        if grezzi.get("probabilita") is not None:  # D458: un drop raro, in %; vuota = sempre
            v = grezzi["probabilita"]
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not 0 < v <= 100:
                raise ConcessioneNonValida("Concessione: la probabilità è un numero maggiore di 0 e al più 100 (%).")
            out["probabilita"] = float(v)
    else:
        if grezzi.get("stack") is not None:
            out["stack"] = _intero(grezzi["stack"], "gli stack", 1, SI.STACK_MAX)
        if grezzi.get("valore") is not None:
            v = grezzi["valore"]
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or abs(v) > 1e9:
                raise ConcessioneNonValida("Concessione: l'intensità dello status è un numero.")
            out["valore"] = float(v)
        if grezzi.get("durata_s") is not None:
            if vincolata:
                raise ConcessioneNonValida("Concessione: uno status vincolato non ha una durata: resta finché il "
                                           "personaggio ha la fonte.")
            out["durata_s"] = _intero(grezzi["durata_s"], "la durata in secondi", 1, SI.MAX_SECONDI)
    return out or None


def _fonte(db: Session, fonte: Voce | int | FonteEsterna) -> Voce | FonteEsterna:
    if isinstance(fonte, FonteEsterna):  # D264: una fonte fuori dal catalogo, già trovata da `fonte_esterna`
        return fonte
    v = fonte if isinstance(fonte, Voce) else db.get(Voce, fonte) if isinstance(fonte, int) else None
    if v is None:
        raise ConcessioneNonValida("La voce che concede non esiste.")
    if v.tipo not in _fonti_registrate():
        raise ConcessioneNonValida(f"Una voce di tipo «{v.tipo}» non concede nulla (oggi: {', '.join(_FONTI)}).")
    return v


def valide(db: Session, fonte: Voce | FonteEsterna, righe: Any) -> list[dict]:
    if righe is None:
        return []
    solo_vincolate = _fonti_registrate()[fonte.tipo].solo_vincolate
    if isinstance(righe, (str, bytes, Mapping)) or not isinstance(righe, Iterable):
        raise ConcessioneNonValida("Concessioni: un elenco.")
    righe = list(righe)
    if len(righe) > MAX_RIGHE:
        raise ConcessioneNonValida(f"Concessioni: al massimo {MAX_RIGHE} per fonte.")
    out, visti = [], set()
    for g in righe:
        if not isinstance(g, Mapping):
            raise ConcessioneNonValida("Concessione: un oggetto con ciò che si concede e come.")
        oid, vincolata = g.get("oggetto_id"), g.get("vincolata")
        if isinstance(oid, bool) or not isinstance(oid, int):
            raise ConcessioneNonValida("Concessione: ciò che si concede si indica con il suo id.")
        if "modo" in g:
            raise ConcessioneNonValida("Concessione: «tratto» e «dotazione» non ci sono più. Indica «vincolata»: "
                                       "vera o falsa.")
        ogg = db.get(Voce, oid)
        if ogg is None or ogg.tipo not in OGGETTI:
            raise ConcessioneNonValida("Concessione: si concede un'abilità, uno status o un oggetto del catalogo.")
        if vincolata is None:  # D172: la proposta del tipo di fonte; un oggetto concesso mai (D170)
            vincolata = ogg.tipo != "oggetto" and vincolata_proposta(fonte.tipo)
        if not isinstance(vincolata, bool):
            raise ConcessioneNonValida("Concessione: «vincolata» è vero o falso.")
        if isinstance(fonte, Voce) and ogg.id == fonte.id:
            raise ConcessioneNonValida("Concessione: una voce non concede se stessa.")
        if solo_vincolate and not vincolata:  # D264, D124: vale finché la fonte la mantiene
            raise ConcessioneNonValida(f"Concessione: una fonte di tipo «{fonte.tipo}» concede solo finché la "
                                       f"mantiene («vincolata»); «{ogg.nome}» non può essere consegnata.")
        if oid in visti:
            raise ConcessioneNonValida(f"Concessioni: «{ogg.nome}» compare due volte. Tienine una sola.")
        if isinstance(fonte, Voce) and catalogo.e_opera(ogg) and not catalogo.e_opera(fonte):
            raise ConcessioneNonValida(f"Concessione: «{ogg.nome}» è un'opera, un oggetto del tavolo: una voce del "
                                       "catalogo non la concede (D682).")
        visti.add(oid)
        if ogg.tipo == "abilita" and db.get(Abilita, oid) is None or ogg.tipo == "status" and db.get(Status, oid) is None:
            raise ConcessioneNonValida("Concessione: la voce indicata non è completa nel catalogo.")
        if ogg.tipo == "oggetto" and vincolata:  # D170: un oggetto concesso si consegna una volta, ed è del portatore
            raise ConcessioneNonValida(f"Concessione: «{ogg.nome}» è un oggetto: si consegna una volta, con la "
                                       "quantità, e resta al portatore. Non può essere vincolata (D170).")
        vale_se = vale_se_di(fonte, g.get("vale_se"), ConcessioneNonValida)
        a = db.get(Abilita, oid) if ogg.tipo == "abilita" else None
        rid = g.get("id")
        limite = g.get("limite_consegne")
        if limite is not None:  # vuoto = senza limite, non zero (D90)
            limite = _intero(limite, "il limite di consegne", 1, LIMITE_MAX)
        out.append({"id": rid if isinstance(rid, int) and not isinstance(rid, bool) else None, "oggetto_id": oid,
                    "vincolata": vincolata, "parametri": _parametri(ogg.tipo, vincolata, g.get("parametri"), a),
                    "limite_consegne": limite, "vale_se": vale_se, **_condizione(db, g)})
    return out


# ---------------------------------------------------------------- lettura

def _nomi(db: Session, ids: Iterable[int]) -> dict[int, Voce]:
    ids = set(ids)
    return {v.id: v for v in db.scalars(select(Voce).where(Voce.id.in_(ids)))} if ids else {}


def testo(r: Mapping) -> str:
    """Una concessione da leggere: «All In (attiva) · finché ha la fonte», «Spada (skill) al grado 3 · una volta, e
    resta»."""
    tipo = r.get("oggetto_sottotipo") or r.get("oggetto_tipo") or ""
    par = r.get("parametri") or {}
    extra = []
    if par.get("grado"):
        extra.append(f"al grado {par['grado']}")
    if par.get("stack"):
        extra.append(f"{par['stack']} stack")
    if par.get("valore") is not None:
        extra.append(f"intensità {_n(par['valore'])}")
    if par.get("durata_s"):
        extra.append(f"per {par['durata_s']} s")
    if r.get("oggetto_tipo") == "oggetto":
        extra.append(f"× {par.get('quantita') or 1}" + (f"–{par['quantita_max']}" if par.get("quantita_max") else ""))
        if par.get("probabilita") is not None:
            extra.append(f"probabilità {_n(par['probabilita'])}%")
    limite = r.get("limite_consegne")
    return f"{r.get('oggetto') or 'voce'} ({tipo})" + (" " + ", ".join(extra) if extra else "") \
        + (f" · {NOMI_STATO[r['vale_se']]}" if r.get("vale_se") in NOMI_STATO else "") \
        + f" · {NOMI_VINCOLO[bool(r.get('vincolata'))]}" \
        + (f" · al massimo {limite} volt{'a' if limite == 1 else 'e'} per personaggio" if limite else "") \
        + (f" · {testo_condizione(r.get('se_abilita'), r.get('se_grado_da'), r.get('se_grado_sotto'))}"
           if r.get("se_abilita_id") is not None else "")


def _n(x: float) -> str:
    return str(int(x)) if float(x).is_integer() else str(x).replace(".", ",")


AVVISO_SENZA_LIMITE = ("Senza un limite di consegne: ogni volta che lo status viene riapplicato a chi non lo ha, "
                       "l'abilità viene consegnata di nuovo, e chi la ha già riceve un insight.")


def _out(c: Concessione, voci: Mapping[int, Voce], mods: Mapping[int, list[dict]]) -> dict:
    o = voci.get(c.oggetto_id)
    fonte = voci.get(c.fonte_id)
    r = {"id": c.id, "fonte_id": c.fonte_id, "oggetto_id": c.oggetto_id, "oggetto": o.nome if o else None,
         "oggetto_tipo": o.tipo if o else None, "oggetto_sottotipo": (o.sottotipo or None) if o else None,
         "archiviato": bool(o and o.stato == "archiviata"), "vincolata": bool(c.vincolata),
         "parametri": c.parametri or None, "limite_consegne": c.limite_consegne, "vale_se": c.vale_se,
         **{k: getattr(c, k) for k in CAMPI_CONDIZIONE},
         "se_abilita": voci[c.se_abilita_id].nome if c.se_abilita_id in voci else None,
         # ciò che la passiva concessa cambia ai numeri (D82): il bonus si legge qui, sotto la fonte che lo dà
         "modificatori": mods.get(c.oggetto_id, []),
         # D90: uno status che consegna un'abilità senza limite viene segnalato a chi lo scrive. D164: ciò che un
         # oggetto concede «mentre è posseduto» vale anche dalla borsa. Avvisi, non blocchi
         "avviso": AVVISO_SENZA_LIMITE if (fonte is not None and fonte.tipo == "status" and o is not None
                                           and o.tipo == "abilita" and not c.vincolata
                                           and c.limite_consegne is None)
         else AVVISO_POSSEDUTO if c.vale_se == "posseduto" and not (fonte is not None and fonte.tipo == "status") else None}
    return {**r, "testo": testo(r)}


def di_fonti(db: Session, fonte_ids: Iterable[int] | None = None) -> dict[int, list[dict]]:
    """{id della fonte: [concessioni con i nomi]}: {id, fonte_id, oggetto_id, oggetto (nome), oggetto_tipo,
    oggetto_sottotipo, archiviato, vincolata, parametri, limite_consegne (D90; vuoto = senza limite), modificatori
    (le righe che la passiva concessa porta, con i nomi: vuote per tutto il resto), avviso (D90: uno status che
    consegna un'abilità senza limite di consegne; vuoto se non c'è nulla da segnalare), testo}. Senza indicare le
    fonti: tutte."""
    q = select(Concessione).order_by(Concessione.id)
    if fonte_ids is not None:
        ids = list(fonte_ids)
        if not ids:
            return {}
        q = q.where(Concessione.fonte_id.in_(ids))
    righe = list(db.scalars(q))
    voci = _nomi(db, {i for c in righe for i in (c.oggetto_id, c.fonte_id, c.se_abilita_id) if i is not None})
    passive = [i for i, v in voci.items() if v.tipo == "abilita" and v.sottotipo == MOD.ABILITA_CON_MODIFICATORI]
    mods = MOD.di_voci(db, passive)
    out: dict[int, list[dict]] = {}
    for c in righe:
        out.setdefault(c.fonte_id, []).append(_out(c, voci, mods))
    return out


def di_esterna(db: Session, fonte: FonteEsterna) -> list[dict]:
    """Le concessioni di una fonte fuori dal catalogo (D264), come `di_fonti` le dà per una voce."""
    righe = _delle_esterne(db, fonte.colonna).get(fonte.id)
    if not righe:
        return []
    voci = _nomi(db, {i for c in righe for i in (c.oggetto_id, c.se_abilita_id) if i is not None})
    passive = [i for i, v in voci.items() if v.tipo == "abilita" and v.sottotipo == MOD.ABILITA_CON_MODIFICATORI]
    mods = MOD.di_voci(db, passive)
    return [_out(c, voci, mods) for c in righe]


def _delle_esterne(db: Session, colonna: str) -> dict[int, list[Concessione]]:
    """Le concessioni delle fonti fuori dal catalogo che usano quella colonna, {id della fonte: [le sue, in ordine]}:
    una lettura sola per sessione finché nessuno scrive (app/memo.py), invece di una per fonte (l'elenco degli eventi
    la chiede per ognuno). Chi chiama non modifica gli elenchi."""
    def leggi() -> dict[int, list[Concessione]]:
        col = getattr(Concessione, colonna)
        out: dict[int, list[Concessione]] = {}
        for c in db.scalars(select(Concessione).where(col.is_not(None)).order_by(Concessione.id)):
            out.setdefault(getattr(c, colonna), []).append(c)
        return out
    return memo.di_sessione(db, ("concessioni_esterne", colonna), leggi, copia=False)


def bonus_fissi(righe: Iterable[Mapping] | None, statistiche: Iterable[Mapping] | None = None) -> dict[str, float]:
    """{codice della statistica: bonus fisso} che una fonte dà in tutto: le righe della sua lista di statistiche
    (`statistiche`, come le dà `statistiche_fonte.di_fonti`; D113 §3) più i soli `somma` sulle statistiche delle
    passive concesse da quelle righe (come le dà `di_fonti`). Serve a chi mostra «il bonus di un titolo» in una riga
    (la Forgia)."""
    out: dict[str, float] = dict(SF.bonus_fissi(statistiche))
    for r in righe or []:
        for m in r.get("modificatori") or []:
            if m.get("bersaglio_tipo") == "statistica" and m.get("tipo") == "somma" and m.get("statistica"):
                out[m["statistica"]] = rules.clean(out.get(m["statistica"], 0) + (m.get("valore") or 0))
    return out


def fonti_di(db: Session, concessione_ids: Iterable[int]) -> dict[int, dict]:
    """{id della concessione: {concessione_id, fonte_id, fonte (nome), fonte_tipo, vincolata}}: da dove viene."""
    ids = [i for i in concessione_ids if i is not None]
    if not ids:
        return {}
    righe = list(db.scalars(select(Concessione).where(Concessione.id.in_(ids))))
    voci = _nomi(db, {c.fonte_id for c in righe if c.fonte_id is not None})
    out = {c.id: {"concessione_id": c.id, "fonte_id": c.fonte_id, "fonte": voci[c.fonte_id].nome,
                  "fonte_tipo": voci[c.fonte_id].tipo, "vincolata": bool(c.vincolata)}
           for c in righe if c.fonte_id in voci}
    for c in righe:  # D264: una fonte fuori dal catalogo, con il suo nome e il suo tipo (`fonte_id` vuoto)
        if c.fonte_id is None:
            col, eid = _chiave_riga(c)
            tipo, f = _tipo_di_colonna(col)
            out[c.id] = {"concessione_id": c.id, "fonte_id": None,
                         "fonte": f.nome(db, eid) if f.nome is not None else tipo, "fonte_tipo": tipo,
                         "vincolata": bool(c.vincolata), "fonte_esterna": {"tipo": tipo, "id": eid}}
    return out


def intensita_di(db: Session, concessione_ids: Iterable[int], p: Any = None) -> dict[int, float]:
    """{id della concessione: l'intensità con cui concede la sua abilità} (D112, D113). È una regola sola, per ogni
    fonte: vale `parametri.valore` della concessione; se la concessione non lo indica e la fonte che il portatore `p`
    detiene ha un'intensità sua, vale quella. Oggi ce l'ha l'istanza di uno status (`valore`; con più istanze dello
    stesso status, o di suoi derivati, la più alta), anche uno status avuto come tratto. Chi non ha un'intensità non
    compare. Lo chiedono chi valuta una riga di modificatore senza valore (app/modificatori.py) e chi dà al motore i
    comportamenti di una passiva (app/uso.py)."""
    ids = [i for i in concessione_ids if i is not None]
    if not ids:
        return {}
    righe = list(db.scalars(select(Concessione).where(Concessione.id.in_(ids))))
    out = {c.id: float(c.parametri["valore"]) for c in righe if (c.parametri or {}).get("valore") is not None}
    senza = [c for c in righe if c.id not in out]
    if senza and p is not None:
        propria = _intensita_delle_fonti(db, p, {c.fonte_id for c in senza})
        out.update({c.id: propria[c.fonte_id] for c in senza if c.fonte_id in propria})
    return out


def _intensita_delle_fonti(db: Session, p: Any, fonte_ids: set[int]) -> dict[int, float]:
    """{id della fonte: la sua intensità per il portatore}, per le fonti fra `fonte_ids` che ne hanno una: uno status
    che ha addosso (lui o un suo derivato: la più alta fra le istanze) o che ha come tratto."""
    from .models import StatusIstanza  # import locale: solo qui
    if not e_portatore(p):
        return {}
    genitori = ST.genitori(db)
    out: dict[int, float] = {}

    def segna(status_id: int, valore) -> None:
        for a in ST.catena_di(genitori, status_id):
            if a in fonte_ids:
                out[a] = max(out.get(a, float("-inf")), float(valore or 0))
    for sid, valore in db.execute(select(StatusIstanza.status_id, StatusIstanza.valore)
                                  .where(StatusIstanza.portatore_id == p.portatore_id)):
        segna(sid, valore)
    for t in status_vincolati(db, p):
        segna(t["status_id"], t["valore"])
    return out


def per_editor(db: Session) -> dict:
    """Da dove un editor sceglie che cosa concedere: dal catalogo, le abilità e gli status, per id.
    {abilita: [{id, nome, tipo, x, archiviata}], status: [{id, nome, archiviata}]}"""
    ab = [{"id": v.id, "nome": v.nome, "tipo": v.sottotipo, "x": v.x_ciclo or AB.x_predefinito(), "archiviata": v.stato == "archiviata"}
          for v in db.scalars(select(Voce).join(Abilita, Abilita.voce_id == Voce.id).order_by(Voce.nome_norm))]
    st = [{"id": v.id, "nome": v.nome, "archiviata": v.stato == "archiviata"}
          for v in db.scalars(select(Voce).join(Status, Status.voce_id == Voce.id).order_by(Voce.nome_norm))]
    # D170: anche gli oggetti del catalogo, che si consegnano una volta con la quantità
    og = [{"id": v.id, "nome": v.nome, "archiviata": v.stato == "archiviata"}
          for v in db.scalars(select(Voce).where(Voce.tipo == "oggetto",
                                                   Voce.nome_norm.not_like(f"%{catalogo.SEGNO_OPERA}%")).order_by(Voce.nome_norm))]
    return {"abilita": ab, "status": st, "oggetti": og}


def _concesse(db: Session, p: Portatore, tipo: str, *, vincolata: bool, fonti: list[dict] | None = None) -> list[dict]:
    """Le concessioni (vincolate, oppure non vincolate) il cui oggetto è di quel tipo, dalle fonti che per il
    portatore contano: per le vincolate quelle che **vincolano adesso**, per le altre quelle che **detiene**.
    [{concessione_id, fonte_id, fonte, fonte_tipo, acquisito_at, oggetto_id, parametri, vincolata}], dalla fonte più
    vecchia. È il calcolo in lettura di D80: nessuna riga dice che una concessione vincolata vale."""
    if fonti is None:
        fonti = vincolanti(db, p) if vincolata else detenute(db, p)
    if not fonti:
        return []
    per_id = {_chiave(f): f for f in fonti}
    ordine = {_chiave(f): i for i, f in enumerate(fonti)}
    # D164: una concessione di una fonte con stati vale solo se il portatore la detiene in quello stato
    righe = sorted(((c, per_id[_chiave_riga(c)]) for c in _righe_di(db, per_id, vincolata=vincolata, tipo=tipo)
                    if vale_nello_stato(per_id[_chiave_riga(c)], c.vale_se) and vale_per_grado(db, p, c)),
                   key=lambda x: (ordine[_chiave(x[1])], x[0].id))
    return [{"concessione_id": c.id, "fonte_id": c.fonte_id, "fonte": f["nome"], "fonte_tipo": f["tipo"],
             "acquisito_at": f.get("acquisito_at") or "", "oggetto_id": c.oggetto_id, "parametri": c.parametri or {},
             "vincolata": vincolata} for c, f in righe]


def vincolate_senza(db: Session, p: Portatore, tipo: str) -> set[int]:
    """Le abilità e gli status che il portatore ha per una concessione vincolata **anche senza le fonti di quel tipo**:
    {id}. D177, D649: ciò che dà solo un oggetto vale per i requisiti di quell'oggetto, non degli altri."""
    fonti = _vincolanti(db, p, tranne=tipo)
    return {t["oggetto_id"] for che in ("abilita", "status") for t in _concesse(db, p, che, vincolata=True, fonti=fonti)}


def date_da(db: Session, voce: Voce, p: Any = None) -> dict[str, list[dict]]:
    """**Ciò che una fonte dà in modo vincolato, in qualunque stato la si detenga** e anche se nessuno la detiene:
    {"abilita": […], "status": […]}, nella forma di `_concesse`, con ciò che danno gli status che concede (D81).
    D649: un'arma che toglie i suoi requisiti lo fa prima di essere indossata. `p` = per chi: una condizione sul grado
    (D703) si guarda su di lui."""
    fonti = _con_catena(db, [{"voce_id": voce.id, "tipo": voce.tipo, "nome": voce.nome, "acquisito_at": "",
                              "stati": stati_di(voce.tipo)}], p)
    return {che: _concesse(db, p, che, vincolata=True, fonti=fonti) for che in ("abilita", "status")}


def status_vincolati(db: Session, p: Any) -> list[dict]:
    """**Gli status che il portatore ha per una concessione vincolata**, calcolati adesso: nessuna riga li
    rappresenta e non hanno durata. Uno stesso status concesso da due fonti compare una volta, dalla più vecchia.
    [{concessione_id, fonte_id, fonte, fonte_tipo, acquisito_at, status_id, stack, valore}]
    Calcolati una volta per sessione finché nessuno scrive (app/memo.py, scelta 3950)."""
    if not isinstance(p, (Character, Npc, CreaturaIstanza)):
        return []
    if p.id is None:
        return _status_vincolati(db, p)
    return memo.di_sessione(db, ("concessioni.status_vincolati", type(p).__name__, p.id), lambda: _status_vincolati(db, p))


def _status_vincolati(db: Session, p: Any) -> list[dict]:
    out, visti = [], set()
    for t in _concesse(db, p, "status", vincolata=True):
        if t["oggetto_id"] in visti:
            continue
        visti.add(t["oggetto_id"])
        par = t["parametri"]
        out.append({**{k: t[k] for k in ("concessione_id", "fonte_id", "fonte", "fonte_tipo", "acquisito_at")},
                    "status_id": t["oggetto_id"], "stack": int(par.get("stack") or 1),
                    "valore": float(par.get("valore") or 0)})
    return out


def provenienza(db: Session, p: Any, istanze: Iterable[Any]) -> dict[int, dict]:
    """**Da quale fonte viene ogni istanza di abilità del portatore**, calcolato adesso:
    {id dell'istanza: {concessione_id, fonte_id, fonte, fonte_tipo, vincolata}}. `istanze` = righe di `pg_abilita`
    (servono `id`, `abilita_id`, `concessione_id`, `particolarita_id`).
    - Un'istanza vincolata (`concessione_id`) viene dalla sua concessione.
    - Un'istanza concessa da una **specializzazione** (`particolarita_id`, D112) viene da lei: `fonte_tipo` è
      `specializzazione`, `fonte` dice di quale abilità e di quale ciclo («specializzazione di Dardo Arcano, ciclo
      1»), `vincolata` è vero (tolta la specializzazione l'istanza sparisce). Non è una voce del catalogo: `fonte_id`
      e `concessione_id` sono vuoti, e in più ci sono `particolarita_id`, `nodo_abilita_id` (l'abilità di cui è la
      specializzazione), `nodo_istanza_id` e `ciclo`.
    - Un'istanza del personaggio viene dalla fonte che **detiene adesso** e che concede quell'abilità in modo non
      vincolato (la più vecchia, se sono più d'una). Se non c'è, l'abilità è solo sua e qui non compare: chi ha perso
      il titolo tiene la passiva che il titolo gli aveva consegnato, ma non è più «del titolo»."""
    istanze = list(istanze)
    if not istanze or not isinstance(p, (Character, Npc, CreaturaIstanza)):
        return {}
    out: dict[int, dict] = {}
    vinc = fonti_di(db, {r.concessione_id for r in istanze if r.concessione_id is not None})
    libere: dict[int, dict] = {}
    if any(r.concessione_id is None and getattr(r, "particolarita_id", None) is None for r in istanze):
        for t in _concesse(db, p, "abilita", vincolata=False):
            libere.setdefault(t["oggetto_id"], {k: t[k] for k in ("concessione_id", "fonte_id", "fonte", "fonte_tipo",
                                                                  "vincolata")})
    spec = PA.fonti_specializzazione(db, {r.particolarita_id for r in istanze
                                          if getattr(r, "particolarita_id", None) is not None})
    for r in istanze:
        if getattr(r, "particolarita_id", None) is not None:
            da = spec.get(r.particolarita_id)
        else:
            da = vinc.get(r.concessione_id) if r.concessione_id is not None else libere.get(r.abilita_id)
        if da is not None:
            out[r.id] = da
    return out


# ---------------------------------------------------------------- scrittura

def imposta(db: Session, fonte: Voce | int | FonteEsterna, righe: Any, *, applicata_da: int | None = None) -> list[str]:
    """Le concessioni di una fonte diventano esattamente `righe`: [{id?, oggetto_id, vincolata, parametri,
    limite_consegne}]. Una riga
    indicata con il suo `id` resta quella e cambia; una senza nasce; quelle non più indicate spariscono.
    Poi (scelta 1000):
    - le **vincolate** si riallineano per tutti quelli per cui valgono: ricevono le abilità nuove e perdono quelle
      tolte;
    - una **non vincolata nuova** (o che prima era vincolata) viene consegnata a chi detiene la fonte; una tolta
      lascia ciò che è già stato consegnato.
    Ritorna ciò che il Master è bene sappia. `fonte` può essere una fonte fuori dal catalogo (D264, `fonte_esterna`)."""
    v = _fonte(db, fonte)
    col = _colonna(v)
    volute = valide(db, v, righe)
    attuali = {c.id: c for c in db.scalars(select(Concessione).where(getattr(Concessione, col) == v.id)
                                           .order_by(Concessione.id))}
    tenute: set[int] = set()
    da_consegnare: list[Concessione] = []
    for r in volute:
        c = attuali.get(r["id"]) if r["id"] is not None and r["id"] not in tenute else None
        if c is None:
            c = Concessione(**{col: v.id})
            db.add(c)
            nuova = True
        else:
            tenute.add(c.id)
            # la stessa riga che cambia oggetto o smette di essere vincolata è, per chi detiene la fonte, una consegna nuova
            nuova = c.oggetto_id != r["oggetto_id"] or bool(c.vincolata)
            if c.oggetto_id != r["oggetto_id"]:  # la riga ora concede un'altra cosa: per tutti è una concessione nuova (D90, D95)
                CG.dimentica(db, c.id)
        # D164: la riga che ora vale in un altro stato è, per chi detiene la fonte in quello stato, una consegna nuova
        nuova = nuova or c.vale_se != r["vale_se"]
        # D703: cambiare la condizione sul grado cambia a chi spetta: chi adesso la soddisfa la riceve
        nuova = nuova or any(getattr(c, k) != r[k] for k in CAMPI_CONDIZIONE)
        for k in CAMPI_CONDIZIONE:
            setattr(c, k, r[k])
        c.oggetto_id, c.vincolata, c.parametri = r["oggetto_id"], r["vincolata"], r["parametri"]
        c.limite_consegne, c.vale_se = r["limite_consegne"], r["vale_se"]
        if nuova and not c.vincolata:
            da_consegnare.append(c)
    db.flush()
    via = [c for i, c in attuali.items() if i not in tenute]
    return _propaga(db, v, da_consegnare, via, applicata_da=applicata_da)


def _propaga(db: Session, v: Voce | FonteEsterna, da_consegnare: list[Concessione], via: list[Concessione], *,
             applicata_da: int | None = None) -> list[str]:
    """Dopo che le concessioni di una fonte sono cambiate: riallinea le vincolate per chi ne è vincolato, consegna le
    non vincolate nuove a chi detiene la fonte, poi cancella le righe tolte."""
    f = _fonti_registrate()[v.tipo]
    note: list[str] = []
    senza = {c.id for c in via}
    visti: set[tuple] = set()
    detentori = f.detentori(db, v.id)
    # una concessione che smette di essere vincolata è già una consegna per chi ne aveva il livello concesso: quella
    # riga diventa sua (`allinea`). Non è «riceverla di nuovo»: si conta, ma non dà insight (D88). Il verso opposto
    # (una non vincolata già consegnata che diventa vincolata) è la stessa relazione che continua: nessun insight (D95)
    diventate = {(c.id, type(p).__name__, p.id) for c in da_consegnare for p in detentori
                 if any(r.concessione_id == c.id for r in PA.di_tratto(db, p))}
    # prima le istanze vincolate alle righe che spariscono passano a un'altra concessione che vale, o si tolgono: la
    # riga non si cancella finché un'istanza la indica (il CASCADE del database resta la rete di sicurezza)
    for p in [*_per_chi_vincola(db, v), *detentori]:
        chiave = (type(p).__name__, p.id)
        if chiave not in visti:
            visti.add(chiave)
            note += allinea(db, p, senza=senza)
    for c in da_consegnare:
        # D164: chi detiene la fonte nello stato in cui la concessione vale (un oggetto indossato, o posseduto)
        for p in (detentori if c.vale_se is None else detentori_nello_stato(db, v, c.vale_se)):
            if (c.id, type(p).__name__, p.id) in diventate:
                if not CG.esaurita(db, p, c.id, limite_di(db, c)):
                    CG.segna(db, p, c.id)
                continue
            note += _consegna(db, p, c, v.nome, applicata_da=applicata_da, zitta=True)
    for c in via:
        db.delete(c)
    db.flush()
    return note


def aggiungi_bonus(db: Session, fonte: Voce | int | FonteEsterna, bonus: Any, *,
                   creata_da: int | None = None) -> list[str]:
    """**Il bonus scritto nell'editor di una fonte** (D82): per ogni voce di `bonus` = [{nome?, descrizione?,
    vincolata?, modificatori}] nasce un'abilità passiva che porta quei modificatori (app/abilita.py,
    app/modificatori.py) e la concessione che la dà, nella stessa transazione. È una comodità: nel modello esiste
    solo la passiva, che dopo si modifica da Mondo → Abilità come ogni altra. Ritorna le note.
    Se `vincolata` non è indicata la concessione nasce come propone il tipo di fonte: non vincolata per ogni fonte
    (D82, D113), vincolata per un oggetto (D172)."""
    from . import abilita as AB  # import locale: le abilità non conoscono le concessioni
    v = _fonte(db, fonte)
    if bonus is None:
        return []
    if isinstance(bonus, (str, bytes, Mapping)) or not isinstance(bonus, Iterable):
        raise ConcessioneNonValida("Bonus: un elenco.")
    bonus = list(bonus)
    if len(bonus) > MAX_BONUS:
        raise ConcessioneNonValida(f"Bonus: al massimo {MAX_BONUS} per volta.")
    nuove: list[Concessione] = []
    col = _colonna(v)
    for b in bonus:
        res = b.get("resistenza") if isinstance(b, Mapping) else None
        if not isinstance(b, Mapping) or not (b.get("modificatori") or res):
            raise ConcessioneNonValida("Bonus: indica almeno un modificatore o una resistenza.")
        vincolata = b.get("vincolata")
        if vincolata is None:  # D82: falsa per ogni fonte; D172: un oggetto propone «vincolata»
            vincolata = vincolata_proposta(v.tipo)
        if not isinstance(vincolata, bool):
            raise ConcessioneNonValida("Bonus: «vincolata» è vero o falso.")
        if _fonti_registrate()[v.tipo].solo_vincolate and not vincolata:  # D264, D124
            raise ConcessioneNonValida(f"Bonus: una fonte di tipo «{v.tipo}» concede solo finché lo mantiene "
                                       "(«vincolata»).")
        vale_se = vale_se_di(v, b.get("vale_se"), ConcessioneNonValida)  # D164
        if db.scalar(select(Concessione.id).where(getattr(Concessione, col) == v.id).limit(1)
                     .offset(MAX_RIGHE - 1)) is not None:
            raise ConcessioneNonValida(f"Concessioni: al massimo {MAX_RIGHE} per fonte.")
        try:
            mods = list(b.get("modificatori") or [])
            testi = MOD.testi(db, mods) if mods else []
            parametri = None
            extra: dict = {}
            if res:  # D549: il comportamento «resistenza» con i suoi tipi; la percentuale sulla concessione
                if not isinstance(res, Mapping) or not res.get("tipi_danno") or not isinstance(res.get("valore"), (int, float)) \
                        or not 0 < res["valore"] <= 100:
                    raise ConcessioneNonValida("Resistenza: uno o più tipi di danno e una percentuale fra 0 e 100.")
                extra = {"flags": ["resistenza"], "dati": {"resistenza": [{"tipo_danno": t} for t in res["tipi_danno"]]}}
                parametri = {"valore": float(res["valore"])}
                tab = ST.tipi_danno(db)
                testi = testi + [f"resistenza {float(res['valore']):g}% a {', '.join(TD.nome(tab, t) for t in res['tipi_danno'])}"]
            # D549: una resistenza si legge nel nome («Umano: resistenza 20% a Ignis»), non solo nel nome della fonte
            nome = str(b.get("nome") or "").strip() or _nome_bonus(db, v, testi, breve=not res)
            a = AB.crea(db, MOD.ABILITA_CON_MODIFICATORI, nome,
                        descrizione=str(b.get("descrizione") or "").strip() or f"Bonus di «{v.nome}».",
                        creata_da=creata_da, **extra)
            if mods:
                MOD.imposta_di_voce(db, a.voce, mods)
        except (AB.AbilitaNonValida, MOD.ModificatoreNonValido) as e:
            raise ConcessioneNonValida(str(e)) from None
        c = Concessione(**{col: v.id}, oggetto_id=a.voce_id, vincolata=vincolata, parametri=parametri, vale_se=vale_se)
        db.add(c)
        nuove.append(c)
    db.flush()
    return _propaga(db, v, [c for c in nuove if not c.vincolata], [], applicata_da=creata_da)


def _nome_bonus(db: Session, fonte: Voce, testi: list[str], *, breve: bool = True) -> str:
    """Il nome proposto per la passiva di un bonus: quello della fonte («Amici dei Draghi», come la passiva «Re dei
    Giochi» del titolo omonimo); se è già di un'altra passiva, con il bonus («Amici dei Draghi: STR +5»), e poi con
    un numero in coda. Il Master lo cambia quando vuole da Mondo → Abilità. La revisione 0021 propone gli stessi."""
    from . import abilita as AB
    lungo = (f"{fonte.nome}: {', '.join(testi)}" if testi else fonte.nome)[:NOME_MAX - 6].rstrip()
    candidati = [fonte.nome[:NOME_MAX], lungo] if breve else [lungo]
    n = 1
    while True:
        for nome in candidati:
            if AB.per_nome(db, MOD.ABILITA_CON_MODIFICATORI, nome) is None:
                return nome
        n += 1
        candidati = [f"{lungo} ({n})"]


def allinea(db: Session, p: Portatore, *, senza: Iterable[int] = ()) -> list[str]:
    """**Il solo punto che crea e toglie le istanze vincolate** (`pg_abilita.concessione_id`): il **livello concesso**
    (D81). Porta le abilità che il portatore ha per una concessione vincolata a ciò che vale adesso (`_concesse`, il
    calcolo di D80):
    - un'abilità concessa nasce come istanza vincolata, al grado indicato dai parametri (I se non c'è), **anche se
      il personaggio la conosce già di suo**: livello concesso e progresso personale sono due righe distinte, e le
      sue istanze non si toccano. Solo per le abilità che maturano progresso (`pg_abilita.matura_progresso`:
      incantesimi, miracoli, skill): un'attiva o una passiva che conosce già di suo resta sua e non nasce una
      seconda volta (una passiva contata due volte darebbe due volte il suo bonus);
    - il grado dell'istanza vincolata resta quello della concessione che vale;
    - un'istanza la cui concessione **non è più vincolata** diventa del personaggio (gli è stata consegnata);
    - un'istanza la cui concessione non vale più passa a un'altra concessione vincolata che vale per la stessa
      abilità, se c'è; altrimenti **l'accesso finisce** e si toglie, con le sue particolarità
      (`pg_abilita.togli_concessa`: i rami del personaggio aperti sotto di lei passano sotto la sua istanza
      personale). La concessione resta: se torna a valere (il personaggio riprende il titolo, torna a quella classe,
      riceve di nuovo lo status) il livello concesso rinasce;
    - **nulla di personale si cancella**, con una sola eccezione (`pg_abilita.chiudi_provvisorie`): l'istanza nata al
      primo uso che è ancora senza progresso se ne va con il suo storico; con un qualsiasi progresso dato dal Master resta, ed è sua (D89).
    - una concessione vincolata che **vale per la prima volta** per il portatore dà il suo insight, una volta sola
      (`_prima_volta`, D95).
    `senza` = concessioni che stanno per sparire: non contano più. Si chiama quando una fonte viene acquisita o
    persa (uno status che arriva o finisce compreso), quando la classe attuale cambia e quando le concessioni di una
    fonte cambiano. Ritorna le note."""
    senza = set(senza)
    volute: dict[int, dict] = {}
    valgono = [t for t in _concesse(db, p, "abilita", vincolata=True) if t["concessione_id"] not in senza]
    for t in valgono:
        volute.setdefault(t["oggetto_id"], t)  # due fonti, stessa abilità: vale la più vecchia
    note: list[str] = []
    for r in PA.di_tratto(db, p):
        if PA.istanza(db, r.id) is None:  # già tolta insieme alla skill da cui deriva
            continue
        t = volute.get(r.abilita_id)
        if t is not None:
            if r.concessione_id != t["concessione_id"]:
                PA.lega_concessione(db, r, t["concessione_id"])
            PA.livello_concesso(db, r, int(t["parametri"].get("grado") or 1))
            continue
        c = db.get(Concessione, r.concessione_id)
        if c is not None and not c.vincolata and c.id not in senza:
            PA.lega_concessione(db, r, None)  # la concessione non è più vincolata: ciò che aveva gli resta
        else:
            PA.togli_concessa(db, r)  # l'accesso finisce: il progresso del personaggio resta (D81)
    restano = dict(volute)
    while restano:  # una skill prima dei suoi rami: si ripete finché qualcosa nasce
        nate = 0
        for oid, t in list(restano.items()):
            if PA.concessa(db, p, oid) is not None or (
                    PA.conosce(db, p, oid) is not None and not PA.matura_progresso(db.get(Abilita, oid))):
                del restano[oid]
                continue
            try:
                PA.dai(db, p, oid, grado=int(t["parametri"].get("grado") or 1), concessione_id=t["concessione_id"])
            except PA.IstanzaNonValida:
                continue
            del restano[oid]
            nate += 1
        if not nate:
            break
    for oid, t in restano.items():
        try:  # il motivo, com'è scritto da chi dà le abilità
            PA.dai(db, p, oid, grado=int(t["parametri"].get("grado") or 1), concessione_id=t["concessione_id"])
        except PA.IstanzaNonValida as e:
            note.append(f"{p.name} non riceve l'abilità concessa da «{t['fonte']}»: {e}")
    PA.chiudi_provvisorie(db, p)
    note += _prima_volta(db, p, valgono)
    note += SF.assicura_righe(db, p)  # le statistiche che le fonti gli danno adesso: la riga serve perché contino
    for fn in _SEGUACI:  # D386: chi dipende dalle abilità del portatore (i pet di chi estende loro gli eventi)
        for x in fn(db, p):
            if x is not p:
                note += allinea(db, x, senza=senza)
    return note


# D386: **i seguaci**, chi si riallinea dopo un portatore perché ciò che riceve dipende dalle abilità di lui (i pet di
# un PG con la passiva «estende ai pet»). `fn(db, p) -> [portatore]`; registrato da chi lo sa (app/eventi.py).
_SEGUACI: list[Callable[[Session, Any], list]] = []


def registra_seguaci(fn: Callable[[Session, Any], list]) -> None:
    if fn not in _SEGUACI:
        _SEGUACI.append(fn)


def _prima_volta(db: Session, p: Portatore, valgono: list[dict]) -> list[str]:
    """**Una concessione vincolata dà l'insight una volta sola, la prima volta che vale** (D95). `valgono` = le
    concessioni vincolate di abilità che valgono adesso per il portatore (`_concesse`). Quelle che per lui non erano
    mai valse si segnano come valse (la riga di `consegna`: è ciò che il programma ricorda, per personaggio e per
    concessione) e, se concedono un'abilità che ha già di suo a un grado non inferiore, danno l'insight (D88).
    Succede all'arrivo della fonte e quando il Master aggiunge la concessione a una fonte che il personaggio ha già
    («una voce completata dopo vale come se fosse sempre esistita»). Quelle già valse non danno più nulla: lasciare la
    fonte e riprenderla è la stessa relazione che continua. L'accesso concesso non dipende da questo: si calcola in
    lettura e c'è sempre (`allinea`)."""
    if not valgono:
        return []
    gia = CG.di_concessioni(db, p, {t["concessione_id"] for t in valgono})
    note: list[str] = []
    for t in valgono:
        if t["concessione_id"] in gia:
            continue
        gia[t["concessione_id"]] = CG.segna(db, p, t["concessione_id"])
        note += INS.ricevuta(db, p, concessione_id=t["concessione_id"], abilita_id=t["oggetto_id"],
                             grado=int(t["parametri"].get("grado") or 1), fonte=t["fonte"])
    return note


def _consegna(db: Session, p: Portatore, c: Concessione, fonte: str, *, applicata_da: int | None = None,
              zitta: bool = False) -> list[str]:
    """**Consegna** al portatore ciò che una concessione non vincolata dà: da qui è suo (scelta 1000). Un'abilità che
    conosce già **di suo** resta com'è; se la ha solo perché un'altra fonte gliela concede in modo vincolato la
    riceve lo stesso, come istanza sua (D81: l'istanza nata al primo uso viene confermata). `zitta` = non dire ciò
    che è andato come previsto (una consegna a molti).
    **Il limite (D90)**: se la concessione dichiara un numero massimo di consegne e il portatore le ha già ricevute
    tutte, non succede nulla: nessuna consegna e nessun insight. Ogni consegna riuscita si conta.
    **Un'abilità che ha già di suo (D88, D91)** non nasce una seconda volta e non scende: vale il grado più alto fra
    il suo e quello consegnato, e il più basso diventa avanzamento (app/insight.py). Più in alto o alla pari →
    insight; più in basso → sale al grado consegnato, e il suo percorso diventa insight. Vale anche per ciò che ha
    maturato sull'istanza nata da un prestito, che la consegna conferma.
    **La condizione sul grado (D703)** si guarda adesso: a chi non la soddisfa non si consegna nulla."""
    if not vale_per_grado(db, p, c):
        return []
    o = db.get(Voce, c.oggetto_id)
    par = c.parametri or {}
    limite = limite_di(db, c)  # D90; D173: una volta sola per una fonte che lo dichiara (un oggetto)
    if CG.esaurita(db, p, c.id, limite):
        # D173: rimettere un oggetto non è una consegna mancata, non c'è nulla da dire
        return [] if zitta or c.limite_consegne is None else [f"«{o.nome}» ({fonte}): {p.name} l'ha già ricevuta {limite} "
                                 f"volt{'a' if limite == 1 else 'e'}, il limite: nessuna consegna."]
    if o.tipo == "abilita":
        zitta = zitta or o.id in segreti_influssi.segreti(db)  # D723: chi la riceve non deve saperlo
        grado = int(par.get("grado") or 1)
        sue = PA.tenute(db, p, o.id)
        if sue:
            try:
                if all(r.provvisoria for r in sue):  # maturata in un prestito: la consegna la conferma (D81)
                    PA.dai(db, p, o.id)
            except PA.IstanzaNonValida as e:
                return [f"«{o.nome}» ({fonte}) non è stata data a {p.name}: {e}"]
            CG.segna(db, p, c.id)
            note = INS.ricevuta(db, p, concessione_id=c.id, abilita_id=o.id, grado=grado, fonte=fonte, consegnata=True)
            return note or ([] if zitta else [f"«{o.nome}» ({fonte}): {p.name} la conosce già, resta com'è."])
        era = PA.concessa(db, p, o.id)
        try:
            r = PA.dai(db, p, o.id, grado=grado)
            CG.segna(db, p, c.id)
            if era is not None and r.id == era.id:  # un'attiva o una passiva che aveva solo per una concessione
                return [] if zitta else [f"«{o.nome}» ({fonte}): {p.name} la aveva per una concessione, ora è sua."]
            return [] if o.id in segreti_influssi.segreti(db) else [f"{p.name} riceve «{o.nome}» al grado {r.grado} ({fonte})."]
        except PA.IstanzaNonValida as e:
            return [f"«{o.nome}» ({fonte}) non è stata data a {p.name}: {e}"]
    if o.tipo == "oggetto":  # D170: le copie dell'oggetto, nella borsa, una volta; da lì sono del portatore
        from . import oggetti as OG  # import locale: gli oggetti usano questo modulo come fonte
        q = quantita_della_consegna(par)
        if q == 0:  # D458: il drop raro non è uscito; la concessione è consegnata lo stesso (il tiro c'è stato)
            CG.segna(db, p, c.id)
            return []
        note: list[str] = []
        try:
            OG.dai(db, p, o.id, q, note=note, causa=registro.Causa(
                "concessione", voce_id=c.fonte_id, missione_id=c.missione_id, autore_id=applicata_da))
        except OG.OggettoNonValido as e:
            return [f"«{o.nome}» ({fonte}) non è stato dato a {p.name}: {e}"]
        CG.segna(db, p, c.id)
        return [f"{p.name} riceve «{o.nome}»" + (f" × {q}" if q > 1 else "") + f" ({fonte})."] + note
    # uno status: applicato una volta, con la durata scritta nella concessione (vuota = perenne). D202: con lo stesso
    # percorso di uno scontro e del Master (`applica_con_regole`), quindi agiscono tutte le passive del portatore
    # (l'immunità, «rivelato»…) e le regole degli status (stack che si sommano, regola di ramo, soglia, combinazioni)
    try:
        esito = SI.applica_con_regole(db, p, o.id, durata_s=par.get("durata_s"), stack=int(par.get("stack") or 1),
                                      valore=float(par.get("valore") or 0), applicata_da=applicata_da,
                                      veicolo="sistema", origine_voce_id=c.fonte_id)
    except SI.IstanzaNonValida as e:
        return [f"Lo status «{o.nome}» ({fonte}) non è stato applicato a {p.name}: {e}"]
    if not esito["applicato"]:
        return [f"Lo status «{o.nome}» ({fonte}) non è stato applicato a {p.name}: "
                + " ".join(esito["registro"] or ["non si unisce a ciò che ha già addosso."])]
    CG.segna(db, p, c.id)
    return [f"{p.name} riceve lo status «{o.nome}» ({fonte})."]


def quantita_della_consegna(par: Mapping | None, caso: random.Random | None = None) -> int:
    """D458: quante copie di un oggetto si consegnano: `quantita` (vuota = 1), oppure un numero a caso fra
    `quantita` e `quantita_max` (monete casuali); con `probabilita` (in %), 0 se il tiro non riesce (un drop raro)."""
    par, caso = par or {}, caso or CASO
    q = int(par.get("quantita") or 1)
    if par.get("quantita_max"):
        q = caso.randint(q, max(q, int(par["quantita_max"])))
    p = par.get("probabilita")
    if p is not None and caso.random() * 100 >= float(p):
        return 0
    return q


def acquisita(db: Session, p: Portatore, fonte_id: int | FonteEsterna, *, applicata_da: int | None = None,
              stato: str | None = None) -> list[str]:
    """Il portatore ha appena ricevuto la fonte: gli si **consegnano** le sue concessioni non vincolate (solo le sue:
    una specializzazione non consegna quelle della madre, D80) e le vincolate che adesso valgono si allineano. Se
    una vincolata che vale per lui per la prima volta concede un'abilità che ha già di suo a un grado non inferiore,
    riceve un insight, una volta sola (`allinea`, D88 e D95). Ritorna ciò che è successo, da leggere.
    `stato` (D164): per una fonte con stati, lo stato in cui il portatore l'ha appena ricevuta (un oggetto arrivato
    nella borsa: `posseduto`; indossato: `indossato`): si consegnano solo le righe che valgono in quello stato.
    D515: `fonte_id` può essere una fonte fuori dal catalogo (`FonteEsterna`: un possedimento, un rango)."""
    note = _consegne(db, p, fonte_id, applicata_da=applicata_da, stato=stato)
    return note + allinea(db, p)


def _consegne(db: Session, p: Portatore, fonte_id: int | FonteEsterna, *, applicata_da: int | None = None,
              stato: str | None = None) -> list[str]:
    """Le consegne di `acquisita`, senza allineare: le concessioni non vincolate della fonte che valgono in quello
    stato (e, per una voce, le sue statistiche non vincolate)."""
    note: list[str] = []
    if isinstance(fonte_id, FonteEsterna):
        q = select(Concessione).where(getattr(Concessione, fonte_id.colonna) == fonte_id.id,
                                      Concessione.vincolata.is_(False))
        q = q.where(Concessione.vale_se.is_(None) if stato is None else Concessione.vale_se == stato)
        for c in db.scalars(q.order_by(Concessione.id)):
            note += _consegna(db, p, c, fonte_id.nome, applicata_da=applicata_da)
        return note
    voci = _nomi(db, {fonte_id})
    fonte = voci[fonte_id].nome if fonte_id in voci else "la fonte"
    q = select(Concessione).where(Concessione.fonte_id == fonte_id, Concessione.vincolata.is_(False))
    q = q.where(Concessione.vale_se.is_(None) if stato is None else Concessione.vale_se == stato)
    for c in db.scalars(q.order_by(Concessione.id)):
        note += _consegna(db, p, c, fonte, applicata_da=applicata_da)
    # D113 §3: le statistiche non vincolate della fonte diventano doni, e restano
    note += SF.consegna(db, p, fonte_id, stato=stato)
    return note


def _stati(f: Mapping) -> tuple[str | None, ...]:
    """Gli stati in cui una fonte detenuta consegna: i suoi, oppure None (in proprio) per una fonte che non ne ha e per uno
    status addosso (D714)."""
    stati = tuple(f.get("stati") or ())
    return (*stati, None) if f.get("addosso", not stati) else stati


def istantanea(db: Session, p: Portatore) -> dict[tuple[str, int], tuple[str | None, ...]]:
    """**Le fonti che il portatore detiene adesso** (D515), {(colonna, id): stati}, da confrontare dopo un cambio con
    `dopo_il_cambio`. Letta adesso, senza la memoria della sessione."""
    return {_chiave(f): _stati(f) for f in
            (v for t in _fonti_registrate().values() for v in t.detenute(db, p))}


def dopo_il_cambio(db: Session, p: Portatore, prima: Mapping[tuple[str, int], tuple[str | None, ...]], *,
                   applicata_da: int | None = None) -> list[str]:
    """**Una via sola per ogni fonte** (D515, risposta 8): il portatore ha cambiato ciò che detiene (è entrato in
    un'organizzazione, ha un rango nuovo, vive o si trova altrove, comincia un'attività). Le fonti (e gli stati) che
    prima non aveva gli consegnano le loro concessioni non vincolate, come `acquisita`; poi `allinea` porta le
    vincolate a ciò che vale adesso (anche per le fonti perse). `prima` = `istantanea` di prima del cambio. Nessuna
    fonte chiede codice qui: lo stesso confronto vale per ogni tipo registrato."""
    memo.dimentica(db)
    note: list[str] = []
    per_chiave = {_chiave(f): f for t in _fonti_registrate().values() for f in t.detenute(db, p)}
    for k, f in per_chiave.items():
        vecchi = prima.get(k) or ()
        nuovi = [s for s in _stati(f) if s not in vecchi]
        if not nuovi:
            continue
        fonte = f["voce_id"] if f.get("voce_id") is not None else fonte_esterna(db, f["tipo"], k[1])
        for s in nuovi:
            note += _consegne(db, p, fonte, applicata_da=applicata_da, stato=s)
    return note + allinea(db, p)


def persa(db: Session, p: Portatore) -> list[str]:
    """Il portatore ha appena perso una fonte: le concessioni vincolate che venivano solo da lei smettono di valere.
    Ciò che gli era stato consegnato resta."""
    return allinea(db, p)


# Gli status addosso sono fonti di concessioni (D81): chi li ha lo sa app/status_istanze.py, che questo modulo usa già
# per applicare gli status concessi. Titoli, talenti, classi e razze si registrano dai loro moduli.
# D714: anche uno status messo su una copia è una fonte, per chi ha, indossa o studia quella copia
def _status_di(db: Session, p: Any) -> list[dict]:
    return SC.unite(SI.fonti_addosso(db, p), SC.fonti(db, p))


def _con_lo_status(db: Session, status_id: int) -> list:
    """Chi ha quello status addosso o su una sua copia: per lui le concessioni vincolate si riallineano."""
    return [*SI.portatori_con(db, status_id), *SC.detentori_in(db, status_id)]


registra_fonte("status", _status_di, SI.portatori_con, vincolati=_con_lo_status, stati=SC.STATI, detentori_in=SC.detentori_in,
               stati_facoltativi=True)


# ---------------------------------------------------------------- D703: il grado di chi riceve è cambiato

_CHIAVE_GRADI = "statisfy_gradi_cambiati"  # i portatori da riallineare


@event.listens_for(Session, "after_flush")
def _segna_gradi(session: Session, _ctx) -> None:
    """**Il solo punto in cui si osserva che un grado è cambiato** (D703): se una concessione vincolata lo guarda, il
    portatore si riallinea prima del commit. Senza condizioni sul grado nel catalogo non legge altro."""
    cambiati = {(o.portatore_id, o.abilita_id) for o in session.new if isinstance(o, PgAbilita)}
    cambiati |= {(o.portatore_id, o.abilita_id) for o in session.dirty
                 if isinstance(o, PgAbilita) and inspect(o).attrs.grado.history.has_changes()}
    cambiati |= {(o.portatore_id, o.abilita_id) for o in session.deleted if isinstance(o, PgAbilita)}
    if cambiati:
        session.info.setdefault(_CHIAVE_GRADI, set()).update(cambiati)


@event.listens_for(Session, "before_commit")
def _riallinea_gradi(session: Session) -> None:
    if session.new or session.dirty or session.deleted:
        session.flush()
    for _ in range(5):  # ciò che una concessione dà può cambiare un altro grado che un'altra guarda
        cambiati = session.info.pop(_CHIAVE_GRADI, None)
        if not cambiati:
            return
        guardate = memo.di_catalogo(session, "concessioni.gradi_guardati", lambda: frozenset(session.scalars(
            select(Concessione.se_abilita_id).where(Concessione.se_abilita_id.is_not(None),
                                                    Concessione.vincolata.is_(True)).distinct())))
        for pid in sorted({p for p, a in cambiati if a in guardate}):
            p = PT.entita(session, pid)
            if p is not None:
                allinea(session, p)
        session.flush()
    session.info.pop(_CHIAVE_GRADI, None)


# D611: i legami che app/anello_commercio.py segue
anello_commercio.registra("concessioni", lambda db: [tuple(r) for r in db.execute(
    select(Concessione.fonte_id, Concessione.oggetto_id).where(Concessione.fonte_id.is_not(None)))])
