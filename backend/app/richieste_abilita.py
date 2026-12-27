"""Le richieste di decisione sulle abilità (passo 7d della migrazione a entità; D2, D13, D16, D32, D59).

Quattro tipi, registrati in app/decisioni.py: ognuno ha lo schema del suo contenuto e l'esecutore che ne applica l'esito **nella transazione della
decisione**, chiamando le funzioni che già scrivono le tabelle (app/pg_abilita.py, app/abilita.py) con la richiesta
da cui tutto nasce (`ticket_id`). Nessun'altra via applica l'effetto di una richiesta.

**Che cosa nel contenuto è un id e che cosa no.** Sono id, e solo id: l'istanza del personaggio (`istanza_id`),
l'abilità del catalogo (`abilita_id`), il dio (`dio_id`), il PG (`pg_id`), la categoria (`categoria_id`). Dentro
una meccanica (`mech`) ogni entità è un riferimento (`voce:<id>`, o un tipo di danno di sistema). Sono **testo**,
perché sono ciò che la richiesta propone di creare o racconta e non indicano nessuna entità: il nome e la descrizione
della skill o del miracolo da creare, il rapporto con il dio (`contesto_dio`), i voti e la nota del wizard. Sono
**chiavi di elenchi chiusi delle regole**, non entità del catalogo: la natura del miracolo e «contro la volontà del
dio» (`forgia.natura`, `forgia.contro`).

Questo modulo non legge e non scrive tabelle di altri: le abilità e i rami da app/abilita.py, gli dei da app/dei.py,
le istanze da app/pg_abilita.py, la libreria della Forgia da app/libreria_forgia.py; la richiesta (`tickets`) la
scrive app/decisioni.py. Qui si leggono solo le richieste aperte e i personaggi.

- `evoluzione` (solo skill, D2): alla chiusura di un ciclo il giocatore propone la skill successiva — un ramo che il
  catalogo ha già (`abilita_id`) oppure una definizione nuova che deriva dalla sua (`nuova`: nasce nel catalogo solo
  quando il Master accetta). Accettando nasce l'istanza del ramo sotto la skill madre. **Un ramo per ciclo**: per
  aprirne un secondo la skill madre ricomincia il ciclo e lo chiude di nuovo.
- `variante` (D1, D32): incantesimi, la propone il giocatore dall'uso e il Master approva; miracoli, solo il Master
  (è il dio a donarla); skill, nessuna.
- `specializzazione` (D2, D32, D112): alla chiusura di un ciclo la definisce il Master. La richiesta nasce da sola
  quando un'abilità arriva al grado X (`alla_chiusura`), senza contenuto: il Master la accetta «con modifiche»
  indicando **l'abilità del catalogo che la specializzazione concede**, passiva o attiva (`abilita_id`), oppure
  l'abilità da creare adesso (`nuova`: nasce nel catalogo solo quando il Master accetta, con i suoi effetti, i suoi
  modificatori e la sua condizione d'uso). La specializzazione non ha effetti né modificatori propri.
  **D396**: può concedere anche **un nodo dell'albero** dell'abilità del ciclo, in una richiesta sola: una skill che
  deriva da lei (del catalogo, o `nuova` con tipo `skill`), che nasce sotto l'istanza al grado I con i suoi gradi. È la
  teoria magica di una sfera al Grado X (D392, «Aqua: Flusso»).
- `miracolo` (D16): chi compone un miracolo manda la bozza, il dio per id e la motivazione; il miracolo esiste solo
  quando il Master accetta, anche modificato. Accettando nasce la definizione nel catalogo e, se chiesto, l'istanza.

Il contenuto si rende **canonico** due volte: quando la richiesta nasce e quando viene eseguita. Una meccanica può
arrivare dall'editor con i nomi: diventa riferimenti nei punti che lo fanno (`abilita.mech_da_nomi`,
`pg_abilita.aggiunta_valida`) prima di essere salvata, così il contenuto salvato non porta nomi usati come riferimenti.

Chi può proporre lo dice `autore_di`: il Master sempre, il giocatore solo per i suoi PG e solo dove il tipo lo
ammette. Le rotte sono in app/routers/richieste_abilita.py; l'esito passa da `POST /api/tickets/{id}/decisione`.
"""
from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from .portatore import Portatore
from . import abilita as AB
from . import decisioni, dei, libreria_forgia, rules
from . import mech as MECH
from . import modificatori as MOD
from . import pg_abilita as PA
from . import regole
from .models import Abilita, Character, Dio, PgAbilita, Ticket, User  # Abilita, Dio, PgAbilita, Npc: solo come tipi

EVOLUZIONE, VARIANTE, SPECIALIZZAZIONE, MIRACOLO = "evoluzione", "variante", "specializzazione", "miracolo"
INCANTESIMO = "incantesimo"  # D6, D13 (scelta 3370): la proposta di un incantesimo, nel canale unico
TIPI = (EVOLUZIONE, VARIANTE, SPECIALIZZAZIONE, MIRACOLO, INCANTESIMO)
NOMI = {EVOLUZIONE: "Evoluzione", VARIANTE: "Variante", SPECIALIZZAZIONE: "Specializzazione", MIRACOLO: "Miracolo",
        INCANTESIMO: "Incantesimo"}


class RichiestaNonValida(decisioni.DecisioneNonValida):
    """La richiesta non si può proporre o eseguire: il messaggio dice perché."""


class NonPermesso(Exception):
    """Chi chiede non può proporre questa richiesta per questo personaggio."""


# ---------------------------------------------------------------- schemi del contenuto (le entità: solo id)

class _C(BaseModel):
    model_config = ConfigDict(extra="forbid")


class NuovaSkill(_C):
    """La definizione di un ramo che il catalogo non ha ancora. Deriva dalla skill dell'istanza: non lo indica chi
    propone. Nasce nel catalogo solo se la richiesta è accettata."""
    nome: str = Field(min_length=2, max_length=120)
    descrizione: str = Field("", max_length=4000)
    categoria_id: int | None = None  # vuoto = la categoria della skill madre
    mech: dict[str, Any] | None = None
    x_ciclo: int | None = Field(None, ge=1, le=99)


class ContenutoEvoluzione(_C):
    """`istanza_id` = la skill del personaggio che evolve. Poi una sola fra `abilita_id` (un ramo del catalogo che
    deriva dalla sua) e `nuova` (una definizione da creare)."""
    istanza_id: int
    abilita_id: int | None = None
    nuova: NuovaSkill | None = None

    @model_validator(mode="after")
    def _una_sola(self):
        if (self.abilita_id is None) == (self.nuova is None):
            raise ValueError("indica il ramo del catalogo (abilita_id) oppure la skill nuova (nuova), non entrambi")
        return self


class ContenutoVariante(_C):
    """La variante è una fonte (D113): concede un'abilità del catalogo. Una sola fra `abilita_id` (un'abilità passiva o
    attiva del catalogo), `nuova` (quella da creare, come per la specializzazione) e `mech` (ciò che la variante
    aggiunge alla base: solo effetti, interazioni, rider ed etichette; accettando nasce l'abilità passiva `nome`, che
    vale usando l'abilità della variante)."""
    istanza_id: int
    mech: dict[str, Any] | None = None
    nome: str | None = Field(None, max_length=120)
    abilita_id: int | None = None
    nuova: NuovaAbilita | None = None
    contesto_dio: str | None = Field(None, max_length=PA.MAX_CONTESTO)

    @model_validator(mode="after")
    def _una_sola(self):
        if sum(x is not None for x in (self.mech, self.abilita_id, self.nuova)) != 1:
            raise ValueError("indica l'abilità del catalogo (abilita_id), quella da creare (nuova) oppure ciò che la "
                             "variante aggiunge (mech): una sola")
        return self


class NuovaAbilita(BaseModel):
    """L'abilità che il catalogo non ha ancora e che una specializzazione concederà (D112, «crea e concedi»): nasce
    solo se la richiesta è accettata. **È il corpo con cui si crea un'abilità dal catalogo** (`POST /api/abilita`):
    `tipo` = `passiva` o `attiva` (D396: o `skill`, un nodo dell'albero dell'abilità del ciclo, che deriva da lei);
    `modificatori` = le righe di un'abilità passiva, con il bersaglio per id;
    `vale_usando_id` = la sua condizione d'uso («usando quell'abilità o un suo discendente»): l'interfaccia la
    propone già impostata sull'abilità del ciclo che si chiude, ma è un dato come gli altri, e può essere vuota
    («sempre») o indicare un'altra abilità. I campi di quel corpo che sono di altri tipi di abilità (dio, sfere,
    potenza…) si ignorano."""
    model_config = ConfigDict(extra="ignore")
    nome: str = Field(min_length=2, max_length=120)
    descrizione: str | None = Field("", max_length=4000)
    tipo: str = Field("passiva", max_length=20)
    mech: dict[str, Any] | None = None
    modificatori: list[MOD.RigaIn] | None = Field(None, max_length=MOD.MAX_RIGHE)
    vale_usando_id: int | None = None
    flags: list[str] | None = Field(None, max_length=10)
    alias: list[str] | None = Field(None, max_length=20)
    efficacia: int | None = Field(None, ge=1, le=999)
    rarita_id: int | None = None
    dona_id: int | None = None
    dono_possibilita: float | None = Field(None, gt=0, le=100, allow_inf_nan=False)  # D723
    dono_volte: int | None = Field(None, ge=1, le=10_000)
    dono_statistica_id: int | None = None
    dono_minimo: float | None = Field(None, gt=0, le=1e9, allow_inf_nan=False)
    # D121: il dato dei comportamenti che lo chiedono; D120, D122: effetti aggiunti ed eccezioni (solo una passiva)
    dati: dict[str, list[dict[str, Any]]] | None = None
    aggiunte: list[dict[str, Any]] | None = Field(None, max_length=20)
    eccezioni: list[dict[str, Any]] | None = Field(None, max_length=20)


class ContenutoSpecializzazione(_C):
    """Che cosa la specializzazione concede (D112): `abilita_id` = un'abilità passiva o attiva del catalogo, oppure
    `nuova` = quella da creare. Tutti e due vuoti = da definire: è il Master a indicarla, accettando la richiesta
    «con modifiche» (D2). Mai tutti e due insieme.
    Una richiesta scritta prima di D112 portava `mech` e `modificatori`, gli effetti propri della specializzazione:
    quei due campi si ignorano."""
    istanza_id: int
    abilita_id: int | None = None
    nuova: NuovaAbilita | None = None
    contesto_dio: str | None = Field(None, max_length=PA.MAX_CONTESTO)
    # D448: la specializzazione che il giocatore propone, a parole; il Master la contestualizza in un'abilità
    proposta: str | None = Field(None, max_length=4000)

    @model_validator(mode="before")
    @classmethod
    def _senza_i_campi_di_prima(cls, dati):
        if isinstance(dati, dict) and ("mech" in dati or "modificatori" in dati):
            return {k: v for k, v in dati.items() if k not in ("mech", "modificatori")}
        return dati

    @model_validator(mode="after")
    def _una_sola(self):
        if self.abilita_id is not None and self.nuova is not None:
            raise ValueError("indica l'abilità del catalogo (abilita_id) oppure quella da creare (nuova), non entrambe")
        return self


class ForgiaMiracolo(_C):
    """Ciò che il wizard della Forgia raccoglie oltre alla definizione: testi e scelte da elenchi chiusi delle regole
    (`natura`, `contro`: chiavi di rules.MIRACLE_NATURES e MIRACLE_AGAINST), nessun riferimento a un'entità. Finisce
    nella voce della libreria della Forgia, che indica la definizione per id."""
    natura: str = Field("", max_length=40)
    livello: int = Field(1, ge=1, le=10)
    costo: int = Field(0, ge=0, le=10 ** 7)
    ricarica: int = Field(0, ge=0, le=999)
    voti: list[str] = Field(default_factory=list, max_length=20)
    contro: str = Field("", max_length=40)
    contro_nota: str = Field("", max_length=400)


class ContenutoMiracolo(_C):
    """La bozza di un miracolo: la definizione da creare (`dio_id` = il dio che lo concede; `potenza_a`, `potenza_b`,
    `potenza_c` = `(1 + c × (grado − 1)) × (a + b × Fede)`, D67; `c` vuoto vale 1) e, se indicato, il PG che lo
    riceve (`pg_id`)."""
    nome: str = Field(min_length=2, max_length=120)
    descrizione: str = Field("", max_length=4000)
    dio_id: int
    potenza_a: float | None = Field(None, ge=-1e9, le=1e9, allow_inf_nan=False)
    potenza_b: float | None = Field(None, ge=-1e9, le=1e9, allow_inf_nan=False)
    potenza_c: float | None = Field(None, ge=0, le=1e6, allow_inf_nan=False)
    mech: dict[str, Any] | None = None
    x_ciclo: int | None = Field(None, ge=1, le=99)
    pg_id: int | None = None
    forgia: ForgiaMiracolo | None = None


LIVELLO_TECNICO = 10_000  # solo un tetto tecnico: il livello di lancio lo limita la regola (D410)


class SferaIncantesimo(_C):
    """Una sfera dell'incantesimo, per id, con il ruolo e il traverso scritti nel wizard (testi del wizard)."""
    sfera_id: int
    ruolo: str = Field("", max_length=120)
    traverso: bool = False


class ForgiaIncantesimo(_C):
    """Ciò che il wizard della Forgia raccoglie oltre alla definizione, per la voce della libreria: testi, numeri e
    chiavi di elenchi chiusi delle regole (origine, ambiente, metamagia per nome di regola), nessun riferimento a
    un'entità del catalogo."""
    origine: str = Field("", max_length=40)
    combo: bool = False
    livello: int = Field(1, ge=1, le=LIVELLO_TECNICO)  # il tetto vero è la regola (B2 del 05/12): `_livello_ammesso`
    metamagia: list[str] = Field(default_factory=list, max_length=20)
    ambiente: dict[str, Any] = Field(default_factory=dict)
    costo: int = Field(0, ge=0, le=10 ** 7)
    turni: int = Field(0, ge=0, le=999)
    ricarica: int = Field(0, ge=0, le=999)
    backlash: dict[str, Any] = Field(default_factory=dict)


class ContenutoIncantesimo(_C):
    """La bozza di un incantesimo (D6, D13): la definizione da creare, con le sfere per id, e il PG che la riceve.
    Se il catalogo ha già un incantesimo con quel nome e le stesse sfere e gli stessi effetti, il PG riceve quello (D1:
    la definizione è una sola); **con sfere o effetti diversi nasce una variante collegata** (D405: l'imitazione di
    un incantesimo visto non sostituisce e non è sostituita). `uso_id` (D404) = l'uso improvvisato da cui nasce la
    proposta («consolidare con la pratica»).
    **D447 (l'origine «grimorio»)**: `oggetto_istanza_id` = la copia del grimorio del PG in cui l'incantesimo occuperà
    uno slot. Il giocatore può mandare solo le parole (`descrizione`, senza sfere né meccanica): il Master lo
    contestualizza accettando «con modifiche» (sfere, meccanica, livello). Accettata, il PG lo conosce al Grado I, 1%,
    e lo slot si riempie."""
    nome: str = Field(min_length=2, max_length=120)
    descrizione: str = Field("", max_length=4000)
    # quante si vuole, distinte (2026-12-04: nessun limite); almeno una, salvo la proposta del grimorio (D447)
    sfere: list[SferaIncantesimo] = Field(default_factory=list)
    # il livello massimo è la regola `magia_livello_massimo` (D410), non un numero dello schema (prova «Regole» del
    # 05/12, B2): `_livello_ammesso`
    livello_lancio: int | None = Field(None, ge=1, le=LIVELLO_TECNICO)
    efficacia: int | None = Field(None, ge=1, le=999)
    mech: dict[str, Any] | None = None
    x_ciclo: int | None = Field(None, ge=1, le=99)
    pg_id: int | None = None
    forgia: ForgiaIncantesimo | None = None
    uso_id: int | None = None
    oggetto_istanza_id: int | None = None  # D447: il grimorio (la copia) dove l'incantesimo occupa uno slot

    @model_validator(mode="after")
    def _sfere(self):
        if not self.sfere and self.oggetto_istanza_id is None:
            raise ValueError("indica almeno una sfera")
        return self

    @model_validator(mode="after")
    def _livello_ammesso(self):
        for v in (self.livello_lancio, self.forgia.livello if self.forgia is not None else None):
            if v is not None and v > rules.spell_max_level():
                raise ValueError(f"il livello di lancio va da 1 a {rules.spell_max_level()} (la regola «Magia: "
                                 "livello di lancio massimo»)")
        return self


SCHEMI = {EVOLUZIONE: ContenutoEvoluzione, VARIANTE: ContenutoVariante, SPECIALIZZAZIONE: ContenutoSpecializzazione,
          MIRACOLO: ContenutoMiracolo, INCANTESIMO: ContenutoIncantesimo}


# ---------------------------------------------------------------- chi propone, su che cosa

def _istanza(db: Session, istanza_id: int) -> tuple[PgAbilita, Portatore, Abilita]:
    r = PA.istanza(db, istanza_id)
    p = PA.portatore_di(db, r) if r is not None else None
    if r is None or p is None:
        raise RichiestaNonValida("Il personaggio non conosce più questa abilità: rifiuta la richiesta.")
    return r, p, AB.per_id(db, r.abilita_id)


def autore_di(user: User, p: Portatore | None) -> str:
    """Con che ruolo `user` propone per quel portatore: `master`, oppure `giocatore` se il PG è suo. Chiunque altro
    non propone (`NonPermesso`)."""
    if user.role == "master":
        return "master"
    if isinstance(p, Character) and p.owner_id == user.id:
        return "giocatore"
    raise NonPermesso()


def _aperta(db: Session, tipo: str, istanza_id: int) -> Ticket | None:
    """La richiesta di quel tipo ancora in attesa per quell'istanza, se c'è."""
    for t in db.scalars(select(Ticket).where(Ticket.decisione_tipo == tipo, Ticket.status.in_(decisioni.APERTE))
                        .order_by(Ticket.id)):
        if (t.contenuto or {}).get("istanza_id") == istanza_id:
            return t
    return None


def _errore(ex: Exception) -> RichiestaNonValida:
    return RichiestaNonValida(str(ex))


def _chi(p: Portatore) -> str:
    return p.name


def _char_id(p: Portatore | None) -> int | None:
    return p.id if isinstance(p, Character) else None


def _proponi(db: Session, tipo: str, contenuto: BaseModel, *, user: User, autore: str, titolo: str, testo: str,
             p: Portatore | None, destinatario: int | None = None) -> Ticket:
    return decisioni.proponi(db, tipo, contenuto.model_dump(mode="json"), autore_tipo=autore, autore_id=user.id,
                             titolo=titolo, testo=testo, char_id=_char_id(p), destinatario_id=destinatario)


# ---------------------------------------------------------------- evoluzione (solo skill, D2)

def _ramo_libero(db: Session, r: PgAbilita, a: Abilita) -> None:
    """D2: un ramo si apre alla chiusura di un ciclo, uno per ciclo."""
    x = PA.x_di(a)
    rami = len(PA.figli(db, r))
    if PA.rami_liberi(r, x, rami) > 0:
        return
    nome = a.voce.nome
    if rami and max(r.cicli_chiusi, 1 if r.grado >= x else 0) > 0:
        raise RichiestaNonValida(
            f"Questa istanza di «{nome}» ha già aperto il suo ramo ({rami}): un ramo per ciclo. Per aprirne un altro "
            f"il personaggio torna ai fondamentali (una nuova istanza di «{nome}») e ne chiude il ciclo (grado {x}).")
    raise RichiestaNonValida(f"Un'evoluzione si propone alla chiusura di un ciclo: «{nome}» è al grado {r.grado}, "
                             f"il ciclo si chiude al grado {x}.")


def _controlla_evoluzione(db: Session, c: ContenutoEvoluzione) -> tuple[PgAbilita, Portatore, Abilita]:
    """Le regole di un'evoluzione sullo stato di adesso; rende canonica la meccanica della skill nuova."""
    r, p, a = _istanza(db, c.istanza_id)
    if a.sottotipo != "skill":
        raise RichiestaNonValida("Solo le skill evolvono in un ramo (D2): incantesimi e miracoli hanno varianti e "
                                 "specializzazioni.")
    _ramo_libero(db, r, a)
    if c.abilita_id is not None:
        ramo = AB.per_id(db, c.abilita_id)
        if ramo is None or ramo.sottotipo != "skill" or ramo.deriva_da_id != a.voce_id:
            raise RichiestaNonValida(f"L'abilità indicata non è un ramo di «{a.voce.nome}» nel catalogo.")
        if ramo.voce.stato == "archiviata":
            raise RichiestaNonValida(f"«{ramo.voce.nome}» è archiviata nel catalogo.")
        if PA.conosce(db, p, ramo.voce_id) is not None:
            raise RichiestaNonValida(f"{_chi(p)} conosce già «{ramo.voce.nome}».")
    else:
        n = c.nuova
        if AB.per_nome(db, "skill", n.nome) is not None:
            raise RichiestaNonValida(f"Nel catalogo c'è già una skill «{n.nome.strip()}»: se è il ramo giusto sceglila "
                                     "dall'elenco, altrimenti cambia nome.")
        if n.categoria_id is not None and not any(k["id"] == n.categoria_id for k in AB.categorie(db)):
            raise RichiestaNonValida("La categoria indicata non è nel catalogo.")
        try:
            n.mech = AB.mech_da_nomi(db, n.mech, "skill")
        except AB.AbilitaNonValida as ex:
            raise _errore(ex) from None
    return r, p, a


def _nome_ramo(db: Session, c: ContenutoEvoluzione) -> str:
    return AB.per_id(db, c.abilita_id).voce.nome if c.abilita_id is not None else c.nuova.nome.strip()


def proponi_evoluzione(db: Session, user: User, contenuto: dict, motivazione: str = "") -> Ticket:
    """Il giocatore (per un suo PG) o il Master propone la skill successiva di una skill che chiude un ciclo."""
    c = _valida(EVOLUZIONE, contenuto)
    r, p, a = _controlla_evoluzione(db, c)
    autore = autore_di(user, p)
    if _aperta(db, EVOLUZIONE, r.id) is not None:
        raise RichiestaNonValida(f"C'è già una proposta di evoluzione in attesa per «{a.voce.nome}» di {_chi(p)}.")
    ramo = _nome_ramo(db, c)
    testo = (f"{_chi(p)} chiude un ciclo di «{a.voce.nome}» (grado {r.grado}, {r.cicli_chiusi} "
             f"cicl{'o chiuso' if r.cicli_chiusi == 1 else 'i chiusi'}) e propone la skill successiva: «{ramo}»"
             + (", già nel catalogo." if c.abilita_id is not None else ", da creare nel catalogo come suo ramo.")
             + (f"\n\n{c.nuova.descrizione.strip()}" if c.nuova is not None and c.nuova.descrizione.strip() else "")
             + (f"\n\nMotivazione: {motivazione.strip()}" if motivazione.strip() else "")
             + "\n\nAccettando, il ramo nasce sotto la skill madre al grado I.")
    return _proponi(db, EVOLUZIONE, c, user=user, autore=autore, p=p, testo=testo,
                    titolo=f"Evoluzione: {a.voce.nome} → {ramo} ({_chi(p)})")


def _esegui_evoluzione(db: Session, tk: Ticket, c: ContenutoEvoluzione) -> dict:
    """Accettata: se serve nasce la definizione del ramo (deriva dalla skill madre), poi l'istanza sotto la madre."""
    r, p, a = _controlla_evoluzione(db, c)
    creata = c.nuova is not None
    try:
        if creata:
            n = c.nuova
            ramo = AB.crea(db, "skill", n.nome, descrizione=n.descrizione, mech=n.mech, deriva_da_id=a.voce_id,
                           categoria_id=n.categoria_id if n.categoria_id is not None else a.categoria_id,
                           x_ciclo=n.x_ciclo, creata_da=tk.author_id)
        else:
            ramo = AB.per_id(db, c.abilita_id)
        figlia = PA.dai(db, p, ramo.voce_id, madre_id=r.id)  # D62: sotto l'istanza che ha chiuso il ciclo
    except (AB.AbilitaNonValida, PA.IstanzaNonValida) as ex:
        raise _errore(ex) from None
    return {**PA.chiave_di(p), "istanza_id": figlia.id, "parent_id": r.id, "abilita_id": ramo.voce_id,
            "definizione_creata": creata}


# ---------------------------------------------------------------- variante (incantesimi e miracoli, D1, D32)

def _controlla_variante(db: Session, c: ContenutoVariante, autore: str) -> tuple[PgAbilita, Portatore, Abilita]:
    r, p, a = _istanza(db, c.istanza_id)
    if a.sottotipo == "skill":
        raise RichiestaNonValida("Una skill non ha varianti: sotto il grado X è uguale per tutti (D1). Si distingue con "
                                 "i rami e con le specializzazioni.")
    if a.sottotipo not in PA.CON_VARIANTI:
        raise RichiestaNonValida("Solo incantesimi e miracoli hanno varianti.")
    if a.sottotipo == "miracolo" and autore != "master":
        raise RichiestaNonValida("La variante di un miracolo la dona il dio: la propone e la concede solo il Master.")
    if c.contesto_dio and c.contesto_dio.strip() and a.sottotipo != "miracolo":
        raise RichiestaNonValida("Il rapporto con il dio si annota solo sui miracoli.")
    try:
        if c.abilita_id is not None:
            PA.concedibile(db, c.abilita_id)
        elif c.nuova is not None:
            c.nuova = NuovaAbilita(**PA.nuova_valida(db, c.nuova.model_dump()))
        else:
            c.mech = PA.aggiunta_valida(db, a, c.mech, "variante")
            if c.nome and c.nome.strip() and AB.per_nome(db, "passiva", c.nome) is not None:
                raise RichiestaNonValida(f"Nel catalogo c'è già l'abilità passiva «{c.nome.strip()}»: scegli un altro "
                                         "nome, oppure concedi quella.")
    except PA.IstanzaNonValida as ex:
        raise _errore(ex) from None
    return r, p, a


def _testo_variante(db: Session, c: ContenutoVariante) -> str:
    """Che cosa la variante concede, da leggere."""
    if c.abilita_id is not None:
        g = AB.definizione(db, c.abilita_id)
        return f"concede «{g['nome']}»" + (f": {g['mech_testo']}" if g and g["mech_testo"] else "") if g else ""
    if c.nuova is not None:
        return f"concede «{c.nuova.nome}», da creare: {AB.descrivi(AB.tabella(db), c.nuova.mech) or 'vedi il contenuto'}"
    return PA.testo_aggiunta(AB.tabella(db), c.mech)


def proponi_variante(db: Session, user: User, contenuto: dict, motivazione: str = "") -> Ticket:
    """Incantesimo: il giocatore propone ciò che l'uso gli ha fatto scoprire, oppure il Master. Miracolo: solo il
    Master. Skill: nessuna."""
    c = _valida(VARIANTE, contenuto)
    r, p, a = _istanza(db, c.istanza_id)
    autore = autore_di(user, p)
    _controlla_variante(db, c, autore)
    aggiunge = _testo_variante(db, c)
    testo = (f"{_chi(p)} propone una variante di «{a.voce.nome}» (grado {r.grado}): {aggiunge or 'vedi il contenuto'}"
             + (f"\n\nMotivazione: {motivazione.strip()}" if motivazione.strip() else "")
             + "\n\nAccettando, la variante concede al personaggio un'abilità del catalogo (D113), che vale usando "
               "questa abilità: la base non cambia.")
    return _proponi(db, VARIANTE, c, user=user, autore=autore, p=p, testo=testo,
                    titolo=f"Variante: {a.voce.nome} ({_chi(p)})")


def _decisore(db: Session, tk: Ticket) -> User:
    u = db.get(User, tk.deciso_da) if tk.deciso_da is not None else None
    if u is None:
        raise RichiestaNonValida("Manca chi decide.")
    return u


def _esegui_variante(db: Session, tk: Ticket, c: ContenutoVariante) -> dict:
    """Accettata: la concede chi decide (D1: per un miracolo solo un Master, lo verifica `aggiungi_variante`)."""
    chi = _decisore(db, tk)
    r, p, _a = _controlla_variante(db, c, "master" if chi.role == "master" else "giocatore")
    try:
        part = PA.aggiungi_variante(db, r, c.mech, concessa_da=chi, contesto_dio=c.contesto_dio, ticket_id=tk.id,
                                    abilita_id=c.abilita_id, nuova=c.nuova.model_dump() if c.nuova else None,
                                    nome=c.nome)
    except PA.IstanzaNonValida as ex:
        raise _errore(ex) from None
    return {**PA.chiave_di(p), "istanza_id": r.id, "particolarita_id": part.id, "abilita_id": part.abilita_id,
            "definizione_creata": c.abilita_id is None and part.abilita_id is not None}


# ---------------------------------------------------------------- specializzazione (D2, D32)

def _controlla_specializzazione(db: Session, c: ContenutoSpecializzazione, *, completa: bool) -> tuple[PgAbilita,
                                                                                                       Portatore, Abilita]:
    r, p, a = _istanza(db, c.istanza_id)
    if a.sottotipo not in PA.CON_SPECIALIZZAZIONI:
        raise RichiestaNonValida("Solo incantesimi, miracoli e skill hanno cicli e specializzazioni.")
    x = PA.x_di(a)
    if r.grado < x:
        raise RichiestaNonValida(f"Una specializzazione nasce solo alla chiusura di un ciclo: «{a.voce.nome}» è al grado "
                                 f"{r.grado}, il ciclo si chiude al grado {x}.")
    if PA.ciclo_chiuso(db, r):
        raise RichiestaNonValida(f"Questa istanza di «{a.voce.nome}» ha già chiuso il suo ciclo e ha la sua "
                                 "specializzazione (D62). Per un nuovo ciclo il personaggio torna ai fondamentali: una "
                                 "nuova istanza.")
    if c.contesto_dio and c.contesto_dio.strip() and a.sottotipo != "miracolo":
        raise RichiestaNonValida("Il rapporto con il dio si annota solo sui miracoli.")
    try:
        if c.abilita_id is not None:
            PA.concedibile(db, c.abilita_id, ramo_di=a)  # D396: anche un nodo del suo albero (una teoria, D392)
        elif c.nuova is not None:  # canonica: la meccanica con i riferimenti, le righe controllate
            c.nuova = NuovaAbilita(**PA.nuova_valida(db, c.nuova.model_dump(), ramo_di=a))
        elif completa:
            raise RichiestaNonValida("La specializzazione è ancora da definire: accettala «con modifiche» indicando "
                                     "l'abilità che concede, del catalogo oppure da creare (la definisce il Master, "
                                     "D2).")
    except PA.IstanzaNonValida as ex:
        raise _errore(ex) from None
    return r, p, a


def _testo_chiusura(db: Session, p: Portatore, a: Abilita, r: PgAbilita) -> str:
    if (pezzo := AB.promessa_di(db, a.voce_id)) is not None:  # D698
        return (f"{_chi(p)} ha portato la maestria in «{pezzo.voce.nome}» al grado {r.grado}: il ciclo {r.cicli_chiusi + 1} si "
                "può chiudere.\nDefinisci ciò che solo i suoi oggetti hanno: scegli dal catalogo, o crea adesso, l'abilità che "
                f"passa a ogni oggetto in cui mette «{pezzo.voce.nome}». Il personaggio riceve la sua firma, che la dà.\n"
                "Il giocatore può scrivere qui, nei messaggi, che cosa vorrebbe.")
    return (f"{_chi(p)} ha portato «{a.voce.nome}» al grado {r.grado}: il ciclo {r.cicli_chiusi + 1} si può chiudere.\n"
            "Definisci la specializzazione di questo ciclo in base a come l'abilità è stata usata: è l'abilità, "
            "passiva o attiva, che il personaggio riceve. Accetta la richiesta «con modifiche» scegliendola dal "
            "catalogo oppure creandola adesso. Accettando, il ciclo si chiude e "
            f"l'abilità resta al grado {r.grado}, padroneggiata per sempre: per un nuovo ciclo il personaggio torna ai "
            "fondamentali, con una nuova istanza (D62)."
            + ("\nIl giocatore può proporre dalla scheda la skill successiva (l'evoluzione): arriva come richiesta a parte."
               if a.sottotipo == "skill" else "")
            + "\nIl giocatore può scrivere qui, nei messaggi, come vorrebbe la specializzazione.")


def proponi_specializzazione(db: Session, user: User, contenuto: dict, motivazione: str = "", *,
                             sistema: bool = False) -> Ticket:
    """La apre il Master, oppure il programma quando un ciclo si chiude (`alla_chiusura`). **D448 (l'autore, 05/12)**:
    la propone anche il giocatore, per un suo PG al X, a parole (`proposta`): ciò che vale davvero del X è la sua
    concessione unica o passiva, e il Master la contestualizza in un'abilità del catalogo (o in un nodo dell'albero,
    D396) accettando «con modifiche». Se una richiesta è già aperta per quell'istanza (quella nata da sola al X), la
    proposta del giocatore entra in lei invece di aprirne un'altra (`_proposta_del_giocatore`)."""
    c = _valida(SPECIALIZZAZIONE, contenuto)
    if not sistema and user.role != "master" and (c.abilita_id is not None or c.nuova is not None):
        raise RichiestaNonValida("Il giocatore descrive la specializzazione a parole: l'abilità che la concede la "
                                 "sceglie o la crea il Master (D448).")
    r, p, a = _controlla_specializzazione(db, c, completa=False)
    if not sistema and autore_di(user, p) != "master":
        return _proposta_del_giocatore(db, user, c, r, p, a, motivazione)
    if _aperta(db, SPECIALIZZAZIONE, r.id) is not None:
        raise RichiestaNonValida(f"C'è già una specializzazione in attesa per «{a.voce.nome}» di {_chi(p)}.")
    testo = _testo_chiusura(db, p, a, r) + (f"\n\nNota: {motivazione.strip()}" if motivazione.strip() else "")
    return _proponi(db, SPECIALIZZAZIONE, c, user=user, autore="sistema" if sistema else "master", p=p, testo=testo,
                    titolo=f"Specializzazione: {a.voce.nome}, ciclo {r.cicli_chiusi + 1} ({_chi(p)})",
                    destinatario=p.owner_id if isinstance(p, Character) else None)


def _proposta_del_giocatore(db: Session, user: User, c: ContenutoSpecializzazione, r: PgAbilita, p, a: Abilita,
                            motivazione: str) -> Ticket:
    """D448: il giocatore descrive la specializzazione che vorrebbe; non sceglie l'abilità (la contestualizza il
    Master). Con una richiesta già aperta per l'istanza, la proposta si scrive in lei (il contenuto e un messaggio);
    altrimenti ne nasce una, con il giocatore come autore."""
    from datetime import datetime, timezone
    from sqlalchemy.orm.attributes import flag_modified
    parole = (c.proposta or "").strip()
    if len(parole) < 3:
        raise RichiestaNonValida("Descrivi a parole la specializzazione che vorresti.")
    t = _aperta(db, SPECIALIZZAZIONE, r.id)
    if t is None:
        testo = (f"{_chi(p)} ha portato «{a.voce.nome}» al grado {r.grado} e propone la sua specializzazione:\n{parole}"
                 + (f"\n\nMotivazione: {motivazione.strip()}" if motivazione.strip() else "")
                 + "\n\nContestualizzala: accetta «con modifiche» scegliendo o creando l'abilità che la "
                   "specializzazione concede (o un ramo dell'albero, D396). Accettando, il ciclo si chiude.")
        return _proponi(db, SPECIALIZZAZIONE, c.model_copy(update={"proposta": parole}), user=user, autore="giocatore",
                        p=p, testo=testo[:5000],
                        titolo=f"Specializzazione proposta: {a.voce.nome}, ciclo {r.cicli_chiusi + 1} ({_chi(p)})")
    ora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    t.contenuto = {**(t.contenuto or {}), "proposta": parole}
    flag_modified(t, "contenuto")
    msgs = list(t.messages or [])
    msgs.append({"by": user.id, "by_name": user.display_name, "role": user.role, "at": ora,
                 "text": f"Propongo la specializzazione: {parole}"
                         + (f"\nMotivazione: {motivazione.strip()}" if motivazione.strip() else "")})
    t.messages = msgs
    flag_modified(t, "messages")
    t.updated_at = ora
    t.seen_by_author = user.id == t.author_id
    db.flush()
    return t


def alla_chiusura(db: Session, r: PgAbilita, master_id: int | None = None) -> Ticket | None:
    """**La chiama app/pg_abilita.py dopo ogni scrittura del grado** di un'istanza del personaggio che la lascia a X
    (D139: il Master, un insight, una salita, il progresso oltre X; `quando_arriva_a_x`), e la chiama l'uso se un
    giorno farà salire il grado. Se l'abilità è arrivata al grado X e nessuno sta già decidendo (D149: una richiesta
    alla volta per istanza), apre la richiesta di specializzazione per il Master (autore `sistema`), visibile anche al
    proprietario del PG. Non blocca nulla e non fa niente se non è il momento.
    D151: `master_id` = il Master che ha agito, se c'è: la richiesta è intestata a lui. Mancando (o se non è un
    Master), al primo Master per id."""
    a = AB.per_id(db, r.abilita_id)
    if a is None or a.sottotipo not in PA.CON_SPECIALIZZAZIONI or r.grado < PA.x_di(a) or r.cicli_chiusi >= PA.CICLI_MAX:
        return None
    if r.concessione_id is not None:  # D89: un livello concesso non chiude cicli; lo chiude l'istanza personale a X
        return None
    if PA.ciclo_chiuso(db, r):  # D62: resta a X con il ciclo già chiuso: non c'è un'altra specializzazione da definire
        return None
    if _aperta(db, SPECIALIZZAZIONE, r.id) is not None:
        return None
    master = db.get(User, master_id) if master_id is not None else None
    if master is None or master.role != "master":
        master = db.scalar(select(User).where(User.role == "master").order_by(User.id))
    if master is None:  # nessuno a cui chiedere
        return None
    return proponi_specializzazione(db, master, {"istanza_id": r.id}, sistema=True)


# D139: qualunque via porti un'istanza del personaggio al grado X (il Master, un insight, una salita, il progresso
# oltre X), app/pg_abilita.py chiama `alla_chiusura` dopo la scrittura del grado. È il solo punto che apre la richiesta.
# D151: la rotta che l'ha causata ha scritto nella sessione il Master che agisce (app/auth.py, `decisioni.agisce`).
PA.quando_arriva_a_x(lambda db, r: alla_chiusura(db, r, master_id=decisioni.master_che_agisce(db)))


def al_ritorno_sotto_x(db: Session, r: PgAbilita) -> Ticket | None:
    """D150, D154: una scrittura del grado (un insight tolto, il Master che lo abbassa a mano, qualunque altra via) ha
    lasciato l'istanza sotto X. La richiesta di specializzazione in attesa per lei non ha più motivo e si chiude da
    sola come `ritirata` (D153, `decisioni.ritira`). Se l'istanza tornerà a X se ne aprirà una nuova (D149)."""
    t = _aperta(db, SPECIALIZZAZIONE, r.id)
    if t is None:
        return None
    a = AB.per_id(db, r.abilita_id)
    return decisioni.ritira(db, t, f"Chiusa da sola: «{a.voce.nome}» è tornata al grado {r.grado}, sotto il grado X, "
                                   "e la specializzazione non ha più motivo. Se tornerà a X se ne aprirà una nuova "
                                   "(D150, D154).")


PA.quando_torna_sotto_x(al_ritorno_sotto_x)


def specializzazione_in_attesa(db: Session, r: PgAbilita) -> Ticket | None:
    """La richiesta di specializzazione ancora in attesa per quell'istanza, se c'è (le rotte dicono quale è nata)."""
    return _aperta(db, SPECIALIZZAZIONE, r.id)


def _esegui_specializzazione(db: Session, tk: Ticket, c: ContenutoSpecializzazione) -> dict:
    """Accettata: se serve nasce nel catalogo l'abilità da concedere, poi nasce la specializzazione che la concede e
    il ciclo si chiude (`pg_abilita.specializza`, `specializza_con_nuova`). Il risultato dice l'abilità concessa,
    per id, e se è nata adesso."""
    r, p, _a = _controlla_specializzazione(db, c, completa=True)
    creata = c.nuova is not None
    try:
        if creata:
            part = PA.specializza_con_nuova(db, r, c.nuova.model_dump(), concessa_da=_decisore(db, tk),
                                            contesto_dio=c.contesto_dio, ticket_id=tk.id)
        else:
            part = PA.specializza(db, r, c.abilita_id, concessa_da=_decisore(db, tk), contesto_dio=c.contesto_dio,
                                  ticket_id=tk.id)
    except PA.IstanzaNonValida as ex:
        raise _errore(ex) from None
    return {**PA.chiave_di(p), "istanza_id": r.id, "particolarita_id": part.id, "ciclo": part.ciclo,
            "abilita_id": part.abilita_id, "definizione_creata": creata}


# ---------------------------------------------------------------- miracolo (D16)

def _controlla_miracolo(db: Session, c: ContenutoMiracolo) -> tuple[Dio, Character | None]:
    """Le regole della bozza sullo stato di adesso; rende canonica la meccanica (riferimenti, e il tipo di danno del
    dominio del dio, D41)."""
    g = dei.per_id(db, c.dio_id)
    if g is None:
        raise RichiestaNonValida("Il dio indicato non è nel catalogo.")
    if g.voce.stato == "archiviata":
        raise RichiestaNonValida(f"{g.voce.nome} è archiviato nel catalogo: non concede miracoli nuovi.")
    if AB.per_nome(db, "miracolo", c.nome) is not None:
        raise RichiestaNonValida(f"Nel catalogo c'è già un miracolo «{c.nome.strip()}»: scegli un altro nome.")
    try:
        mech = AB.mech_da_nomi(db, c.mech, "miracolo")
        c.mech = AB.mech_di_miracolo_da_salvare(mech, g.dominio_id, AB.status.tipi_danno(db))
    except AB.AbilitaNonValida as ex:
        raise _errore(ex) from None
    if MECH.usa_potenza(c.mech) and (c.potenza_a is None or c.potenza_b is None):
        raise RichiestaNonValida("La meccanica usa la potenza del miracolo: indica i due numeri, quanto fa senza Fede (a) "
                                 "e quanto aggiunge ogni punto di Fede (b).")
    pg = None
    if c.pg_id is not None:
        pg = db.get(Character, c.pg_id)
        if pg is None:
            raise RichiestaNonValida("Il personaggio che dovrebbe riceverlo non esiste più.")
    return g, pg


def proponi_miracolo(db: Session, user: User, contenuto: dict, motivazione: str = "") -> Ticket:
    """Chi compone un miracolo (un giocatore per un suo PG, o il Master) manda la bozza: il miracolo non esiste finché
    il Master non accetta. Nessun requisito di Fede, di classe o di favore (D16): giudica chi decide."""
    c = _valida(MIRACOLO, contenuto)
    g, pg = _controlla_miracolo(db, c)
    if user.role != "master":
        if pg is None:
            raise RichiestaNonValida("Indica quale dei tuoi personaggi chiede il miracolo.")
        autore_di(user, pg)
    autore = "master" if user.role == "master" else "giocatore"
    pot = (f"Potenza {rules.fmt_dec(c.potenza_a)} + {rules.fmt_dec(c.potenza_b)} × Fede. "
           if c.potenza_a is not None and c.potenza_b is not None else "")
    mech_testo = AB.descrivi(AB.tabella(db), c.mech)
    testo = (f"{(pg.name + ' chiede a ') if pg else 'Miracolo di '}{g.voce.nome}: «{c.nome.strip()}».\n"
             + (c.descrizione.strip() + "\n" if c.descrizione.strip() else "")
             + pot + (f"Meccanica: {mech_testo}" if mech_testo else "")
             + (f"\n\nMotivazione: {motivazione.strip()}" if motivazione.strip() else "")
             + "\n\nIl miracolo esiste solo se lo accetti, anche modificato: nasce nel catalogo"
             + (f" e {pg.name} lo riceve al grado I." if pg else "."))
    return _proponi(db, MIRACOLO, c, user=user, autore=autore, p=pg, testo=testo[:5000],
                    titolo=f"Miracolo: {c.nome.strip()}" + (f" ({pg.name})" if pg else ""))


def _esegui_miracolo(db: Session, tk: Ticket, c: ContenutoMiracolo) -> dict:
    """Accettato: nasce la definizione nel catalogo (creata da chi l'ha proposta, decisa dal Master) e, se la bozza
    indica un PG, la sua istanza. Se la bozza viene dal wizard della Forgia nasce anche la voce della libreria."""
    g, pg = _controlla_miracolo(db, c)
    try:
        a = AB.crea(db, "miracolo", c.nome, descrizione=c.descrizione, mech=c.mech, dio_id=g.voce_id,
                    potenza_a=c.potenza_a, potenza_b=c.potenza_b, potenza_c=c.potenza_c, x_ciclo=c.x_ciclo,
                    creata_da=tk.author_id)
        r = PA.dai(db, pg, a.voce_id, pct=regole.valore(db, "miracolo_progresso_iniziale")) if pg is not None else None
    except (AB.AbilitaNonValida, PA.IstanzaNonValida) as ex:
        raise _errore(ex) from None
    voce = None
    if c.forgia is not None:
        # la voce della libreria indica la definizione per id: il dio, il dominio, la potenza, l'effetto e la meccanica
        # sono della definizione e non si copiano (app/libreria_forgia.py li legge dal catalogo quando la mostra)
        f = c.forgia
        try:
            voce = libreria_forgia.crea(db, "miracles", {
                "name": a.voce.nome, "type": "Miracolo", "nature": f.natura, "level": f.livello, "cost": f.costo,
                "cd": f.ricarica, "vows": list(f.voti), "against": f.contro, "againstNote": f.contro_nota,
                "assignedTo": pg.id if pg is not None else None, "forced": False, "ticket_id": tk.id,
            }, abilita_id=a.voce_id, assegnata_a=pg,
                messaggi=[f"Miracolo: «{a.voce.nome}» accettato dalla richiesta #{tk.id}."]).id
        except libreria_forgia.VoceNonValida as ex:
            raise _errore(ex) from None
    return {"abilita_id": a.voce_id, **({"pg_id": pg.id, "istanza_id": r.id} if r is not None else {}),
            **({"voce_forgia_id": voce} if voce is not None else {})}


# ---------------------------------------------------------------- incantesimo (D6, D13)

IMPROVVISATO = "improvvisato"  # l'origine della Forgia che non diventa una skill (canone; D401)


def _effetti(mech: dict | None) -> str:
    return json.dumps((mech or {}).get("effetti") or [], sort_keys=True)


def diversa(gia: Abilita, sfere: list[int], mech: dict | None) -> bool:
    """**La proposta è un'altra idea con lo stesso nome?** (D405) Sì se le sfere non sono le stesse o se gli effetti
    della meccanica (già canonica) sono diversi; costi, ricarica ed etichette non contano (li calcola il wizard dal
    livello). Una proposta senza meccanica si confronta solo sulle sfere."""
    if {r.sfera_id for r in gia.sfere} != set(sfere):
        return True
    return mech is not None and _effetti(mech) != _effetti(gia.mech)


def nome_variante(db: Session, nome: str, pg: Character | None) -> str:
    """Il nome di una variante collegata (D405): i nomi del catalogo sono unici, quindi «Nome (PG)», poi «Nome (PG) 2»…
    Il Master lo cambia accettando con modifiche."""
    base = f"{nome.strip()} ({pg.name})" if pg is not None else f"{nome.strip()} (variante)"
    base = base[:110]
    n, out = 1, base
    while AB.per_nome(db, "incantesimo", out) is not None:
        n += 1
        out = f"{base} {n}"
    return out


def _variante(db: Session, gia: Abilita | None, c: ContenutoIncantesimo) -> bool:
    return gia is not None and diversa(gia, [s.sfera_id for s in c.sfere], c.mech)


def _improvvisato(c: ContenutoIncantesimo) -> bool:
    return c.forgia is not None and c.forgia.origine == IMPROVVISATO


def _grimorio(c: ContenutoIncantesimo) -> bool:
    return c.oggetto_istanza_id is not None


def in_attesa_sul_grimorio(db: Session, oggetto_istanza_id: int, *, salvo: int | None = None) -> int:
    """D447: quante richieste dal grimorio sono in attesa su quella copia (ognuna tiene uno slot mentre si decide)."""
    n = 0
    for t in db.scalars(select(Ticket).where(Ticket.decisione_tipo == INCANTESIMO, Ticket.status.in_(decisioni.APERTE))):
        if t.id != salvo and (t.contenuto or {}).get("oggetto_istanza_id") == oggetto_istanza_id:
            n += 1
    return n


def _controlla_grimorio(db: Session, c: ContenutoIncantesimo, pg: Character | None, *, completa: bool,
                        ticket_id: int | None = None):
    """D447: la copia del grimorio è del PG e ha uno slot: proponendo, libero anche dalle richieste in attesa;
    eseguendo, libero davvero. Eseguendo serve la definizione che il Master ha scritto: sfere, meccanica, livello."""
    from .models import OggettoIstanza, SlotGrimorio
    from sqlalchemy import func
    if pg is None:
        raise RichiestaNonValida("Il grimorio insegna a un personaggio: indica chi lo scrive.")
    ist = db.get(OggettoIstanza, c.oggetto_istanza_id)
    if ist is None or ist.pg_id != pg.id:
        raise RichiestaNonValida(f"{pg.name} non ha questa copia del grimorio.")
    n = int(ist.oggetto.slot_incantesimi or 0)
    if n <= 0:
        raise RichiestaNonValida(f"«{ist.oggetto.voce.nome}» non ha slot per gli incantesimi.")
    pieni = db.scalar(select(func.count()).select_from(SlotGrimorio).where(SlotGrimorio.oggetto_istanza_id == ist.id)) or 0
    attesa = 0 if completa else in_attesa_sul_grimorio(db, ist.id, salvo=ticket_id)
    if pieni + attesa >= n:
        raise RichiestaNonValida(f"«{ist.oggetto.voce.nome}» non ha più slot liberi ({pieni} su {n} scritti"
                                 + (f", {attesa} in attesa" if attesa else "") + ").")
    if completa:
        if not c.sfere or c.livello_lancio is None or not (c.mech or {}).get("effetti"):
            raise RichiestaNonValida("Il grimorio chiede la definizione: accetta «con modifiche» scrivendo le sfere, "
                                     "la meccanica (almeno un effetto) e il livello richiesto (D447).")
    return ist


def _controlla_incantesimo(db: Session, c: ContenutoIncantesimo, *, completa: bool = False,
                           ticket_id: int | None = None) -> tuple[Abilita | None, Character | None]:
    """Le regole della bozza sullo stato di adesso: le sfere sono del catalogo, la meccanica è canonica (riferimenti),
    il PG esiste e non conosce già quell'incantesimo (se la proposta vale quello del catalogo: una variante
    collegata è un'altra definizione, D405). Ritorna (l'incantesimo del catalogo con quel nome, se c'è; il PG o
    None)."""
    from . import sfere as SF
    for s in c.sfere:
        if SF.per_id(db, s.sfera_id) is None:
            raise RichiestaNonValida("Una sfera dell'incantesimo non è nel catalogo.")
    if len({s.sfera_id for s in c.sfere}) != len(c.sfere):
        raise RichiestaNonValida("Ogni sfera una sola volta.")
    try:
        c.mech = AB.mech_da_nomi(db, c.mech, "incantesimo")
    except AB.AbilitaNonValida as ex:
        raise _errore(ex) from None
    gia = AB.per_nome(db, "incantesimo", c.nome)
    pg = None
    if c.pg_id is not None:
        pg = db.get(Character, c.pg_id)
        if pg is None:
            raise RichiestaNonValida("Il personaggio che dovrebbe impararlo non esiste più.")
        if gia is not None and not _variante(db, gia, c) and PA.conosce(db, pg, gia.voce_id) is not None:
            raise RichiestaNonValida(f"{pg.name} conosce già «{gia.voce.nome}».")
    if _grimorio(c):
        _controlla_grimorio(db, c, pg, completa=completa, ticket_id=ticket_id)
    return gia, pg


def proponi_incantesimo(db: Session, user: User, contenuto: dict, motivazione: str = "") -> Ticket:
    """Chi compone un incantesimo (un giocatore per un suo PG, o il Master) manda la bozza: l'incantesimo non esiste
    finché il Master non accetta, anche modificato (D6, D13). Come il miracolo."""
    c = _valida(INCANTESIMO, contenuto)
    if _improvvisato(c):  # canone, D401: un improvvisato non diventa una skill (prova «Magia», B3)
        raise RichiestaNonValida("Un incantesimo improvvisato non diventa una skill: lancialo con «Improvvisa» nello "
                                 "scontro o nel gesto; per tenerlo proponilo con l'origine Grimorio o Pratica.")
    gia, pg = _controlla_incantesimo(db, c)
    if user.role != "master":
        if pg is None:
            raise RichiestaNonValida("Indica quale dei tuoi personaggi impara l'incantesimo.")
        autore_di(user, pg)
    autore = "master" if user.role == "master" else "giocatore"
    mech_testo = AB.descrivi(AB.tabella(db), c.mech)
    if _grimorio(c) and not c.sfere:  # D447: solo le parole del giocatore; la definizione la scrive il Master
        testo = (f"{pg.name} scrive nel grimorio un incantesimo nuovo, «{c.nome.strip()}», con le sue parole:\n"
                 f"{c.descrizione.strip() or '(nessuna descrizione)'}"
                 + (f"\n\nMotivazione: {motivazione.strip()}" if motivazione.strip() else "")
                 + "\n\nContestualizzalo: accetta «con modifiche» scrivendo le sfere, la meccanica e il livello "
                   "richiesto, cercando di accontentarlo. Accettato, nasce nel catalogo, "
                   f"{pg.name} lo conosce al grado I e occupa uno slot del grimorio.")
        return _proponi(db, INCANTESIMO, c, user=user, autore=autore, p=pg, testo=testo[:5000],
                        titolo=f"Grimorio: {c.nome.strip()} ({pg.name})")
    testo = (f"{(pg.name + ' propone') if pg else 'Proposto'} l'incantesimo «{c.nome.strip()}».\n"
             + (c.descrizione.strip() + "\n" if c.descrizione.strip() else "")
             + (f"Meccanica: {mech_testo}" if mech_testo else "")
             + (_testo_gia(db, gia, c, pg) if gia else "")
             + (f"\n\nMotivazione: {motivazione.strip()}" if motivazione.strip() else "")
             + "\n\nL'incantesimo esiste solo se lo accetti, anche modificato: nasce nel catalogo"
             + (f" e {pg.name} lo impara al grado I." if pg else ".")
             + (" Lo scrive in uno slot del grimorio." if _grimorio(c) else ""))
    return _proponi(db, INCANTESIMO, c, user=user, autore=autore, p=pg, testo=testo[:5000],
                    titolo=("Grimorio: " if _grimorio(c) else "Incantesimo: ") + c.nome.strip()
                    + (f" ({pg.name})" if pg else ""))


def _testo_gia(db: Session, gia: Abilita, c: ContenutoIncantesimo, pg: Character | None) -> str:
    if _variante(db, gia, c):  # D405: non sostituisce e non è sostituita
        return (f"\n\nNel catalogo c'è già «{gia.voce.nome}» con sfere o effetti diversi: accettando nasce una "
                f"variante collegata, «{nome_variante(db, c.nome, pg)}».")
    return f"\n\nNel catalogo c'è già «{gia.voce.nome}», uguale: accettando, vale quella definizione."


def _costo_lancio(mech: dict | None) -> float | None:
    """Il valore del primo costo al lancio della meccanica (quello che il wizard riempie con il Mana), o None."""
    k = next((k for k in (mech or {}).get("costi") or [] if isinstance(k, dict) and k.get("per", "lancio") == "lancio"),
             None)
    return rules.num(k.get("valore")) if k is not None else None


def _ricarica(mech: dict | None) -> float | None:
    v = ((mech or {}).get("cooldown") or {}).get("valore")
    return rules.num(v) if v is not None else None


def _al_livello_deciso(db: Session, tk: Ticket, c: ContenutoIncantesimo, pg: Character | None) -> None:
    """Accettata con modifiche che cambiano il livello di lancio (prova «Magia», B1): costo Mana, tempo di lancio,
    ricarica e stima del backlash si rifanno dal livello deciso con le stesse funzioni della proposta (la Forgia:
    `rules.spell_cost`, `cast_turns`, `spell_cd`, `backlash_fattori`, `backlash_esito`). Il costo o la ricarica che il
    Master ha cambiato lui (nella meccanica o nei numeri della Forgia) restano i suoi. La stima rifatta non porta i
    fattori situazionali ipotetici della bozza (la richiesta non li conserva): sono le condizioni del lancio, non
    dell'incantesimo."""
    prima = tk.contenuto or {}
    f0 = prima.get("forgia")
    if c.forgia is None or not isinstance(f0, dict) or c.livello_lancio is None \
            or c.livello_lancio == prima.get("livello_lancio"):
        return
    from . import backlash as BL
    from . import sfere as SF
    from . import status as ST
    from . import uso as U
    f, L, m0 = c.forgia, c.livello_lancio, prima.get("mech")
    costo_master = (f.costo != f0.get("costo") or _costo_lancio(c.mech) != _costo_lancio(m0))
    ricarica_master = (f.ricarica != f0.get("ricarica") or _ricarica(c.mech) != _ricarica(m0))
    if not costo_master:
        nuovo = rules.spell_cost(L, f.combo)
        if c.mech is not None:  # la voce del costo che il wizard aveva riempito (vale il costo della proposta)
            for k in c.mech.get("costi") or []:
                if isinstance(k, dict) and k.get("per", "lancio") == "lancio" \
                        and rules.num(k.get("valore")) == rules.num(f0.get("costo")):
                    k["valore"] = nuovo
                    break
        f.costo = nuovo
    elif _costo_lancio(c.mech) != _costo_lancio(m0) and f.costo == f0.get("costo"):
        f.costo = int(_costo_lancio(c.mech) or 0)  # il Master l'ha scritto nella meccanica: la libreria lo segue
    if not ricarica_master:
        nuova = rules.spell_cd(L)
        if c.mech is not None and (c.mech.get("cooldown") or {}).get("valore") is not None \
                and rules.num(c.mech["cooldown"]["valore"]) == rules.num(f0.get("ricarica")):
            c.mech["cooldown"]["valore"] = nuova
        f.ricarica = nuova
    elif _ricarica(c.mech) != _ricarica(m0) and f.ricarica == f0.get("ricarica"):
        f.ricarica = int(_ricarica(c.mech) or 0)
    f.turni = rules.cast_turns(L, f.combo)
    defs = SF.definizioni(db)
    codici = {d["id"]: d["key"] for d in defs}
    spheres = [{"s": codici.get(s.sfera_id)} for s in c.sfere]
    gradi = None
    if pg is not None:  # come la Forgia: il grado di oggi nella radice di ogni sfera; senza PG lo scarto si vede al lancio
        gradi = {r["s"]: r["has"] for r in rules.sphere_reqs(spheres, L, U.gradi_sfere(db, pg))}
    regole_bl = BL.regole_di(db, ST.per_scontro(db))
    esito = rules.backlash_esito(rules.backlash_fattori(spheres, L, gradi, defs, regole_bl), regole_bl, [],
                                 (c.mech or {}).get("rischio"))
    f.backlash = {"punti": esito["punti"], "probabilita": esito["probabilita"], "gravita": esito["gravita"],
                  "fascia": esito["fascia"]}


def _esegui_incantesimo(db: Session, tk: Ticket, c: ContenutoIncantesimo) -> dict:
    """Accettato: nasce la definizione nel catalogo (creata da chi l'ha proposta) o vale quella che c'è già con quel
    nome; se la bozza indica un PG, lo impara al grado I, 1%. Se la bozza viene dal wizard della Forgia nasce anche la
    voce della libreria, che indica la definizione per id. Se il Master ha cambiato il livello di lancio, i numeri che
    ne dipendono si rifanno da quello (`_al_livello_deciso`)."""
    if _grimorio(c) and c.forgia is None and c.mech:  # D447, D427: costo e ricarica non scritti dal Master
        # vengono dalla regola (sulla meccanica com'è scritta, prima che diventi canonica)
        c.mech, _ = AB.regole_alla_nascita(db, "incantesimo", c.mech, c.livello_lancio, len(c.sfere))
    gia, pg = _controlla_incantesimo(db, c, completa=True, ticket_id=tk.id)
    variante = _variante(db, gia, c)  # D405: stesso nome, altra idea → una variante collegata
    if gia is None or variante:
        _al_livello_deciso(db, tk, c, pg)
    try:
        a = gia if gia is not None and not variante else AB.crea(
            db, "incantesimo", nome_variante(db, c.nome, pg) if variante else c.nome, descrizione=c.descrizione,
            mech=c.mech, sfere=[s.sfera_id for s in c.sfere], livello_lancio=c.livello_lancio, efficacia=c.efficacia,
            x_ciclo=c.x_ciclo, creata_da=tk.author_id, variante_di_id=gia.voce_id if variante else None)
        # canone, D401: un incantesimo improvvisato non diventa una skill (una richiesta scritta prima di D401)
        pct = regole.valore(db, "incantesimo_progresso_iniziale")  # D528
        r = PA.dai(db, pg, a.voce_id, pct=pct) if pg is not None and not _improvvisato(c) else None
    except (AB.AbilitaNonValida, PA.IstanzaNonValida) as ex:
        raise _errore(ex) from None
    if _grimorio(c) and r is not None:  # D447: l'incantesimo occupa uno slot della copia, per id
        from datetime import datetime, timezone
        from .models import SlotGrimorio
        db.add(SlotGrimorio(oggetto_istanza_id=c.oggetto_istanza_id, abilita_id=a.voce_id, uso_id=c.uso_id,
                            scritto_at=datetime.now(timezone.utc).isoformat(timespec="seconds")))
        db.flush()
    voce = None
    if c.forgia is not None:
        f = c.forgia
        try:
            voce = libreria_forgia.crea(db, "spells", {
                "name": a.voce.nome, "type": "Incantesimo", "effect": c.descrizione, "origin": f.origine,
                "spheres": [{"sfera_id": s.sfera_id, "role": s.ruolo, "traverso": s.traverso} for s in c.sfere],
                "combo": f.combo, "level": f.livello, "castLevel": c.livello_lancio, "efficacy": c.efficacia,
                "metamagic": list(f.metamagia), "env": dict(f.ambiente), "cost": f.costo, "castTurns": f.turni,
                "cd": f.ricarica, "backlash": dict(f.backlash), "assignedTo": pg.id if pg is not None else None,
                "ticket_id": tk.id,
            }, abilita_id=a.voce_id, assegnata_a=pg,
                messaggi=[f"Incantesimo: «{a.voce.nome}» accettato dalla richiesta #{tk.id}."]).id
        except libreria_forgia.VoceNonValida as ex:
            raise _errore(ex) from None
    return {"abilita_id": a.voce_id, "definizione_creata": gia is None or variante,
            **({"variante_di_id": gia.voce_id} if variante else {}),
            **({"pg_id": pg.id, "istanza_id": r.id} if r is not None else {}),
            **({"grimorio": c.oggetto_istanza_id} if _grimorio(c) and r is not None else {}),
            **({"voce_forgia_id": voce} if voce is not None else {})}


# ---------------------------------------------------------------- contratto comune

def _valida(tipo: str, contenuto: dict) -> BaseModel:
    return decisioni._valida(decisioni._tipo(tipo), contenuto)


decisioni.registra(EVOLUZIONE, ContenutoEvoluzione, _esegui_evoluzione)
decisioni.registra(VARIANTE, ContenutoVariante, _esegui_variante)
decisioni.registra(SPECIALIZZAZIONE, ContenutoSpecializzazione, _esegui_specializzazione)
decisioni.registra(MIRACOLO, ContenutoMiracolo, _esegui_miracolo)
decisioni.registra(INCANTESIMO, ContenutoIncantesimo, _esegui_incantesimo)


# ---------------------------------------------------------------- ciò che serve per proporre e per decidere

def _rami(db: Session, p: Portatore, a: Abilita) -> list[dict]:
    """I rami che il catalogo ha già per quella skill e che il portatore non conosce: [{id, nome, descrizione}]."""
    return [{"id": d.voce_id, "nome": d.voce.nome, "descrizione": d.voce.descrizione or ""}
            for d in AB.rami_di(db, a.voce_id) if PA.conosce(db, p, d.voce_id) is None]


def _prova(fn) -> str:
    """"" se la regola passa, altrimenti il motivo."""
    try:
        fn()
    except decisioni.DecisioneNonValida as ex:
        return str(ex)
    return ""


def opzioni(db: Session, user: User, istanza_id: int) -> dict:
    """Che cosa `user` può proporre per quell'abilità di un personaggio, e perché no:
    {istanza_id, nome, tipo, evoluzione: {puo, motivo, in_attesa, rami[]}, variante: {puo, motivo},
     specializzazione: {puo, motivo, in_attesa}}. `in_attesa` = l'id della richiesta già aperta."""
    r, p, a = _istanza(db, istanza_id)
    autore = autore_di(user, p)
    evo = _aperta(db, EVOLUZIONE, r.id)
    spec = _aperta(db, SPECIALIZZAZIONE, r.id)

    def evoluzione():
        if a.sottotipo != "skill":
            raise RichiestaNonValida("Solo le skill evolvono in un ramo.")
        _ramo_libero(db, r, a)
        if evo is not None:
            raise RichiestaNonValida("C'è già una proposta di evoluzione in attesa.")

    def variante():
        if a.sottotipo == "skill":
            raise RichiestaNonValida("Una skill non ha varianti.")
        if a.sottotipo not in PA.CON_VARIANTI:
            raise RichiestaNonValida("Solo incantesimi e miracoli hanno varianti.")
        if a.sottotipo == "miracolo" and autore != "master":
            raise RichiestaNonValida("La variante di un miracolo la dona il dio: la concede solo il Master.")

    def specializzazione():
        _controlla_specializzazione(db, ContenutoSpecializzazione(istanza_id=r.id), completa=False)
        if spec is not None and autore == "master":
            raise RichiestaNonValida("C'è già una specializzazione in attesa.")
        # D448: il giocatore la propone a parole, anche dentro la richiesta nata da sola al X
    m_evo, m_var, m_spec = _prova(evoluzione), _prova(variante), _prova(specializzazione)
    return {"istanza_id": r.id, "nome": a.voce.nome, "tipo": a.sottotipo,
            "evoluzione": {"puo": not m_evo, "motivo": m_evo, "in_attesa": evo.id if evo else None,
                           "rami": _rami(db, p, a) if a.sottotipo == "skill" else []},
            "variante": {"puo": not m_var, "motivo": m_var},
            "specializzazione": {"puo": not m_spec, "motivo": m_spec, "in_attesa": spec.id if spec else None,
                                 "proposta": ((spec.contenuto or {}).get("proposta") or "") if spec else ""}}


def contesto(db: Session, tk: Ticket, *, master: bool = False) -> dict:
    """**Tutto ciò che serve per decidere senza guardare lo schermo** (D13), con i nomi accanto agli id:
    {tipo, righe [[etichetta, valore]…] da leggere, avviso ("" oppure perché oggi non si potrebbe eseguire),
     mech (la meccanica del contenuto, per l'editor), mech_testo,
     mech_nelle_righe (il testo della meccanica è già una delle righe: chi mostra non lo ripete; lo dice il server,
     non l'etichetta della riga),
     rami / categorie (evoluzione), dei / personaggi (miracolo), miracolo (l'abilità è un miracolo: c'è la nota sul dio),
     base_testo (la meccanica di base dell'abilità)}.
    Il contenuto vero resta `ticket.contenuto`: questo lo spiega."""
    tipo = tk.decisione_tipo
    if tipo not in TIPI:
        raise RichiestaNonValida("Non è una richiesta sulle abilità.")
    tab = AB.tabella(db)  # con i nomi di risorse, abilità citate, statistiche e creature (passo 7c)
    try:  # di una richiesta accettata con modifiche si spiega il contenuto finale, quello eseguito
        c = SCHEMI[tipo].model_validate((tk.esito or {}).get("contenuto") or tk.contenuto or {})
    except ValueError:
        return {"tipo": tipo, "righe": [], "avviso": "Il contenuto non rispetta più lo schema: rifiuta la richiesta."}
    out: dict = {"tipo": tipo, "righe": [], "avviso": "", "mech": None, "mech_testo": "", "mech_nelle_righe": False}
    righe: list[list[str]] = out["righe"]
    chiusa = tk.status not in decisioni.APERTE  # a decisione presa non si chiede più se oggi si potrebbe eseguire
    prova = (lambda fn: "") if chiusa else _prova
    if tipo == MIRACOLO:
        g = dei.per_id(db, c.dio_id)
        pg = db.get(Character, c.pg_id) if c.pg_id is not None else None
        righe.append(["Miracolo", c.nome])
        righe.append(["Dio", g.voce.nome if g else "—"])
        if c.potenza_a is not None and c.potenza_b is not None:
            pc = rules.potenza_c() if c.potenza_c is None else c.potenza_c
            righe.append(["Potenza", f"{rules.fmt_dec(c.potenza_a)} + {rules.fmt_dec(c.potenza_b)} × Fede"
                          + (f", × (1 + {rules.fmt_dec(pc)} × (grado − 1))" if pc else " (il grado non conta)")])
            fede = PA.fede_di(db, pg) if pg is not None else None
            if fede is not None:  # al grado I, dove nasce; e al grado X, per vedere quanto cresce (D67)
                righe.append([f"Con la Fede di {pg.name}", f"Fede {rules.fmt_dec(fede)} → "
                              f"{rules.fmt_dec(rules.potenza_miracolo(c.potenza_a, c.potenza_b, fede))} al grado I"
                              + (f", {rules.fmt_dec(rules.potenza_miracolo(c.potenza_a, c.potenza_b, fede, c=pc, grado=c.x_ciclo or AB.x_predefinito()))}"
                                 f" al grado {c.x_ciclo or AB.x_predefinito()}" if pc else "")])
        righe.append(["Per", pg.name if pg else "solo il catalogo"])
        if c.forgia is not None:
            if c.forgia.voti:
                righe.append(["Voti e tabù", " · ".join(c.forgia.voti)])
            righe.append(["Livello", str(c.forgia.livello)])
        out.update(mech=AB.mech_con_nomi(tab, c.mech, per_id=True), mech_testo=AB.descrivi(tab, c.mech), miracolo=True,
                   dei=[{"id": d["id"], "nome": d["name"], "dominio": d["domain"]} for d in dei.definizioni(db)
                        if not d["archiviata"] or d["id"] == c.dio_id],
                   personaggi=[{"id": x.id, "nome": x.name} for x in db.scalars(select(Character).order_by(Character.name))]
                   if master else ([{"id": pg.id, "nome": pg.name}] if pg else []))
        out["avviso"] = prova(lambda: _controlla_miracolo(db, c.model_copy(deep=True)))
        return out
    if tipo == INCANTESIMO:
        from . import sfere as SF
        pg = db.get(Character, c.pg_id) if c.pg_id is not None else None
        righe.append(["Incantesimo", c.nome])
        righe.append(["Sfere", ", ".join(f"{(SF.per_id(db, s.sfera_id).voce.nome if SF.per_id(db, s.sfera_id) else 'una sfera che non c\'è più')}"
                                          + (f" ({s.ruolo})" if s.ruolo else "") for s in c.sfere)])
        if c.livello_lancio:
            righe.append(["Livello di lancio", str(c.livello_lancio)])
        if c.forgia is not None:
            righe.append(["Costo e ricarica", f"{c.forgia.costo} MP · ricarica {c.forgia.ricarica} turni"])
        righe.append(["Per", pg.name if pg else "solo il catalogo"])
        gia = AB.per_nome(db, "incantesimo", c.nome)
        if gia is not None and not chiusa:
            try:
                c_can = c.model_copy(deep=True)
                c_can.mech = AB.mech_da_nomi(db, c_can.mech, "incantesimo")
            except AB.AbilitaNonValida:
                c_can = c
            variante = _variante(db, gia, c_can)
            righe.append(["Nel catalogo", f"c'è già «{gia.voce.nome}» con sfere o effetti diversi: accettando nasce la "
                          f"variante collegata «{nome_variante(db, c.nome, pg)}»" if variante
                          else f"c'è già «{gia.voce.nome}», uguale: accettando vale quella definizione"])
            # D405: il Master vede l'originale accanto alla proposta
            g = AB.definizione(db, gia.voce_id) or {}
            nome_sfera = lambda i: (SF.per_id(db, i).voce.nome if SF.per_id(db, i) else "?")
            out["confronto"] = {
                "esito": "variante" if variante else "stessa",
                "originale": {"id": gia.voce_id, "nome": gia.voce.nome,
                              "sfere": [nome_sfera(r.sfera_id) for r in gia.sfere],
                              "livello_lancio": gia.livello_lancio, "mech_testo": g.get("mech_testo") or ""},
                "proposta": {"nome": c.nome, "sfere": [nome_sfera(s.sfera_id) for s in c.sfere],
                             "livello_lancio": c.livello_lancio, "mech_testo": AB.descrivi(tab, c.mech)}}
        if c.uso_id is not None:
            righe.append(["Dall'uso improvvisato", f"#{c.uso_id}"])
        if _grimorio(c):  # D447: la proposta dal grimorio; il Master scrive la definizione (sfere, livello, meccanica)
            from .models import OggettoIstanza
            ist = db.get(OggettoIstanza, c.oggetto_istanza_id)
            righe.append(["Grimorio", ist.oggetto.voce.nome if ist is not None else "una copia che non c'è più"])
            prima = tk.contenuto or {}
            if prima.get("descrizione"):
                righe.append(["Le parole del giocatore", str(prima["descrizione"])])
            out["grimorio"] = True
            out["sfere"] = [{"id": d["id"], "nome": d["name"]} for d in SF.definizioni(db)
                            if not d["archiviata"] or any(s.sfera_id == d["id"] for s in c.sfere)]
        out.update(mech=AB.mech_con_nomi(tab, c.mech, per_id=True), mech_testo=AB.descrivi(tab, c.mech),
                   personaggi=[{"id": x.id, "nome": x.name} for x in db.scalars(select(Character).order_by(Character.name))]
                   if master else ([{"id": pg.id, "nome": pg.name}] if pg else []))
        out["avviso"] = prova(lambda: _controlla_incantesimo(db, c.model_copy(deep=True), ticket_id=tk.id))
        return out
    r = PA.istanza(db, c.istanza_id)
    p = PA.portatore_di(db, r) if r is not None else None
    if r is None or p is None:
        out["avviso"] = "Il personaggio non conosce più questa abilità: rifiuta la richiesta."
        return out
    a = AB.per_id(db, r.abilita_id)
    d = AB.definizione(db, a.voce_id)
    x = PA.x_di(a)
    righe.append(["Personaggio", _chi(p)])
    righe.append(["Abilità", f"{a.voce.nome} ({AB.NOMI_TIPI[a.sottotipo]})"])
    righe.append(["Adesso", f"grado {r.grado} di {x} · {rules.fmt_dec(r.pct, 2)}% · {r.cicli_chiusi} cicl"
                            f"{'o chiuso' if r.cicli_chiusi == 1 else 'i chiusi'} · usata {r.usi} volt{'a' if r.usi == 1 else 'e'}"])
    out["base_testo"] = d["mech_testo"]
    out["miracolo"] = a.sottotipo == "miracolo"
    if tipo == EVOLUZIONE:
        out["rami"] = _rami(db, p, a)
        out["categorie"] = [{"id": k["id"], "nome": k["nome"]} for k in AB.categorie(db) if not k["archiviata"]]
        out["categoria_madre_id"] = a.categoria_id
        gia = [AB.per_id(db, f.abilita_id).voce.nome for f in PA.figli(db, r)]
        righe.append(["Rami già aperti", ", ".join(gia) or "nessuno"])
        if c.abilita_id is not None:
            ramo = AB.per_id(db, c.abilita_id)
            righe.append(["Ramo", f"{ramo.voce.nome} (già nel catalogo)" if ramo else "un ramo che non c'è più"])
        else:
            righe.append(["Ramo", f"{c.nuova.nome} (skill nuova, ramo di {a.voce.nome})"])
            out.update(mech=AB.mech_con_nomi(tab, c.nuova.mech, per_id=True), mech_testo=AB.descrivi(tab, c.nuova.mech))
        out["avviso"] = prova(lambda: _controlla_evoluzione(db, c.model_copy(deep=True)))
        return out
    if tipo == VARIANTE:
        concessa = ((tk.esito or {}).get("risultato") or {}).get("abilita_id") if isinstance(tk.esito, dict) else None
        if c.mech is not None and concessa is None:
            out.update(mech=AB.mech_con_nomi(tab, c.mech, per_id=True), mech_testo=PA.testo_aggiunta(tab, c.mech))
            righe.append(["Aggiunge", out["mech_testo"] or "—"])
            righe.append(["Concede", f"«{c.nome.strip()}» (abilità passiva nuova, vale usando {a.voce.nome})"
                          if c.nome and c.nome.strip() else f"un'abilità passiva nuova, che vale usando {a.voce.nome}"])
        else:
            out["mech_testo"] = _testo_variante(db, c.model_copy(update={"abilita_id": concessa, "mech": None,
                                                                       "nuova": None}) if concessa else c)
            righe.append(["Concede", out["mech_testo"] or "—"])
        out["mech_nelle_righe"] = True
        if c.contesto_dio:
            righe.append(["Il rapporto con il dio", c.contesto_dio])
        out["avviso"] = prova(lambda: _controlla_variante(db, c.model_copy(deep=True), "master"))
        return out
    # D112: la specializzazione concede un'abilità. `abilita` = quella del catalogo, letta adesso ({id, nome, tipo,
    # testo, descrizione, archiviata, mech_testo, vale_usando_id, vale_usando, modificatori}); `nuova` = quella da
    # creare, com'è nella richiesta, con `mech`, `mech_testo` e i testi delle sue righe (`modificatori_testi`).
    # `abilita_proposta` = {id (vuoto se è da creare), nome, tipo, testo}: l'una o l'altra, in una forma sola;
    # `nodo_abilita_id` = l'abilità del ciclo che si chiude (ciò che l'interfaccia propone come «Vale usando»)
    out["abilita"], out["nuova"], out["abilita_proposta"], out["nodo_abilita_id"] = None, None, None, a.voce_id
    concessa = ((tk.esito or {}).get("risultato") or {}).get("abilita_id") if isinstance(tk.esito, dict) else None
    if concessa is not None:  # decisa: l'abilità ora è nel catalogo, anche se la richiesta la portava «da creare»
        c = c.model_copy(update={"abilita_id": concessa, "nuova": None})
    if c.abilita_id is not None:
        g = AB.definizione(db, c.abilita_id)
        if g is None:
            righe.append(["Concede", "un'abilità che non c'è più"])
        else:
            out["abilita"] = {**{k: g[k] for k in ("id", "nome", "tipo", "descrizione", "archiviata", "mech_testo",
                                                   "vale_usando_id", "vale_usando")},
                              "testo": g["mech_testo"], "modificatori": MOD.di_voci(db, [g["id"]]).get(g["id"], [])}
            out["abilita_proposta"] = {k: out["abilita"][k] for k in ("id", "nome", "tipo", "testo")}
            _righe_concessa(righe, g["nome"] + f" ({AB.NOMI_TIPI[g['tipo']]}, già nel catalogo)", g["mech_testo"],
                            [m["testo"] for m in out["abilita"]["modificatori"]], (g["vale_usando"] or {}).get("nome"))
            out.update(mech_testo=g["mech_testo"])
    elif c.nuova is not None:
        n = c.nuova
        mods = [m.model_dump() for m in n.modificatori or []]
        usando = AB.per_id(db, n.vale_usando_id) if n.vale_usando_id is not None else None
        out["nuova"] = {**n.model_dump(mode="json"), "mech": AB.mech_con_nomi(tab, n.mech, per_id=True),
                        "mech_testo": AB.descrivi(tab, n.mech), "modificatori_testi": MOD.testi(db, mods),
                        "vale_usando": ({"id": usando.voce_id, "nome": usando.voce.nome} if usando is not None else None)}
        out["abilita_proposta"] = {"id": None, "nome": n.nome, "tipo": n.tipo, "testo": out["nuova"]["mech_testo"]}
        _righe_concessa(righe, f"{n.nome} ({AB.NOMI_TIPI.get(n.tipo, n.tipo)}, da creare nel catalogo)",
                        out["nuova"]["mech_testo"], out["nuova"]["modificatori_testi"],
                        usando.voce.nome if usando is not None else None)
        out.update(mech=out["nuova"]["mech"], mech_testo=out["nuova"]["mech_testo"])
    else:
        righe.append(["Concede", "da definire: scegli l'abilità, o creala, e accetta «con modifiche»"])
    if c.contesto_dio:
        righe.append(["Il rapporto con il dio", c.contesto_dio])
    proposta = c.proposta or (tk.contenuto or {}).get("proposta")
    if proposta:  # D448: le parole del giocatore, che il Master contestualizza
        righe.insert(3, ["La proposta del giocatore", str(proposta)])
    out["avviso"] = prova(lambda: _controlla_specializzazione(db, c.model_copy(deep=True), completa=False))
    return out


def _righe_concessa(righe: list, nome: str, testo: str | None, mods: list[str], usando: str | None) -> None:
    """Le righe che descrivono l'abilità concessa da una specializzazione: nome, effetti, modificatori, condizione."""
    righe.append(["Concede", nome])
    if testo:
        righe.append(["Effetti", testo])
    if mods:
        righe.append(["Modifica", " · ".join(mods)])
    righe.append(["Vale", f"usando «{usando}» o un suo discendente" if usando else "sempre"])
