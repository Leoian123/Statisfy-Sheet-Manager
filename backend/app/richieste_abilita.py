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
- `specializzazione` (D2, D32): alla chiusura di un ciclo la definisce il Master. La richiesta nasce da sola quando
  un'abilità arriva al grado X (`alla_chiusura`), senza contenuto: il Master la accetta «con modifiche» scrivendo che
  cosa aggiunge. La meccanica aggiunge e basta (il validatore è `pg_abilita.aggiunta_valida`).
- `miracolo` (D16): chi compone un miracolo manda la bozza, il dio per id e la motivazione; il miracolo esiste solo
  quando il Master accetta, anche modificato. Accettando nasce la definizione nel catalogo e, se chiesto, l'istanza.

Il contenuto si rende **canonico** due volte: quando la richiesta nasce e quando viene eseguita. Una meccanica può
arrivare dall'editor con i nomi: diventa riferimenti nei punti che lo fanno (`abilita.mech_da_nomi`,
`pg_abilita.aggiunta_valida`) prima di essere salvata, così il contenuto salvato non porta nomi usati come riferimenti.

Chi può proporre lo dice `autore_di`: il Master sempre, il giocatore solo per i suoi PG e solo dove il tipo lo
ammette. Le rotte sono in app/routers/richieste_abilita.py; l'esito passa da `POST /api/tickets/{id}/decisione`.
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import abilita as AB
from . import decisioni, dei, libreria_forgia, rules
from . import mech as MECH
from . import modificatori as MOD
from . import pg_abilita as PA
from .models import Abilita, Character, Dio, Npc, PgAbilita, Ticket, User  # Abilita, Dio, PgAbilita, Npc: solo come tipi

EVOLUZIONE, VARIANTE, SPECIALIZZAZIONE, MIRACOLO = "evoluzione", "variante", "specializzazione", "miracolo"
TIPI = (EVOLUZIONE, VARIANTE, SPECIALIZZAZIONE, MIRACOLO)
NOMI = {EVOLUZIONE: "Evoluzione", VARIANTE: "Variante", SPECIALIZZAZIONE: "Specializzazione", MIRACOLO: "Miracolo"}
PCT_MIRACOLO = 1.0  # come dalla Forgia: un miracolo assegnato nasce al grado I, 1% (scelta tecnica 225)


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
    """`mech` = ciò che la variante aggiunge: solo effetti, interazioni, rider ed etichette."""
    istanza_id: int
    mech: dict[str, Any]
    contesto_dio: str | None = Field(None, max_length=PA.MAX_CONTESTO)


class ContenutoSpecializzazione(_C):
    """`mech` vuoto = da definire: è il Master a scriverla, accettando la richiesta «con modifiche» (D2).
    `modificatori` (D33, passo 8) = ciò che la specializzazione cambia a statistiche, derivate, massimi e potenza:
    righe con il bersaglio per id, come nel catalogo. Basta una delle due parti."""
    istanza_id: int
    mech: dict[str, Any] | None = None
    contesto_dio: str | None = Field(None, max_length=PA.MAX_CONTESTO)
    modificatori: list[MOD.RigaIn] | None = Field(None, max_length=MOD.MAX_RIGHE)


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


SCHEMI = {EVOLUZIONE: ContenutoEvoluzione, VARIANTE: ContenutoVariante, SPECIALIZZAZIONE: ContenutoSpecializzazione,
          MIRACOLO: ContenutoMiracolo}


# ---------------------------------------------------------------- chi propone, su che cosa

def _istanza(db: Session, istanza_id: int) -> tuple[PgAbilita, PA.Portatore, Abilita]:
    r = PA.istanza(db, istanza_id)
    p = PA.portatore_di(db, r) if r is not None else None
    if r is None or p is None:
        raise RichiestaNonValida("Il personaggio non conosce più questa abilità: rifiuta la richiesta.")
    return r, p, AB.per_id(db, r.abilita_id)


def autore_di(user: User, p: PA.Portatore | None) -> str:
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


def _chi(p: PA.Portatore) -> str:
    return p.name


def _char_id(p: PA.Portatore | None) -> int | None:
    return p.id if isinstance(p, Character) else None


def _proponi(db: Session, tipo: str, contenuto: BaseModel, *, user: User, autore: str, titolo: str, testo: str,
             p: PA.Portatore | None, destinatario: int | None = None) -> Ticket:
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


def _controlla_evoluzione(db: Session, c: ContenutoEvoluzione) -> tuple[PgAbilita, PA.Portatore, Abilita]:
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

def _controlla_variante(db: Session, c: ContenutoVariante, autore: str) -> tuple[PgAbilita, PA.Portatore, Abilita]:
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
        c.mech = PA.aggiunta_valida(db, a, c.mech, "variante")
    except PA.IstanzaNonValida as ex:
        raise _errore(ex) from None
    return r, p, a


def proponi_variante(db: Session, user: User, contenuto: dict, motivazione: str = "") -> Ticket:
    """Incantesimo: il giocatore propone ciò che l'uso gli ha fatto scoprire, oppure il Master. Miracolo: solo il
    Master. Skill: nessuna."""
    c = _valida(VARIANTE, contenuto)
    r, p, a = _istanza(db, c.istanza_id)
    autore = autore_di(user, p)
    _controlla_variante(db, c, autore)
    aggiunge = PA.testo_aggiunta(AB.tabella(db), c.mech)
    testo = (f"{_chi(p)} propone una variante di «{a.voce.nome}» (grado {r.grado}): {aggiunge or 'vedi il contenuto'}"
             + (f"\n\nMotivazione: {motivazione.strip()}" if motivazione.strip() else "")
             + "\n\nAccettando, la variante si aggiunge a come questo personaggio usa l'abilità: la base non cambia.")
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
        part = PA.aggiungi_variante(db, r, c.mech, concessa_da=chi, contesto_dio=c.contesto_dio, ticket_id=tk.id)
    except PA.IstanzaNonValida as ex:
        raise _errore(ex) from None
    c.mech = part.mech
    return {**PA.chiave_di(p), "istanza_id": r.id, "particolarita_id": part.id}


# ---------------------------------------------------------------- specializzazione (D2, D32)

def _controlla_specializzazione(db: Session, c: ContenutoSpecializzazione, *, completa: bool) -> tuple[PgAbilita, PA.Portatore, Abilita]:
    r, p, a = _istanza(db, c.istanza_id)
    if a.sottotipo not in PA.CON_SPECIALIZZAZIONI:
        raise RichiestaNonValida("Solo incantesimi, miracoli e skill hanno cicli e specializzazioni.")
    x = PA.x_di(a)
    if r.grado < x:
        raise RichiestaNonValida(f"Una specializzazione nasce solo alla chiusura di un ciclo: «{a.voce.nome}» è al grado "
                                 f"{r.grado}, il ciclo si chiude al grado {x}.")
    if PA.ciclo_chiuso(db, r):
        raise RichiestaNonValida(f"Questa istanza di «{a.voce.nome}» ha già chiuso il suo ciclo e ha la sua passiva "
                                 "(D62). Per un nuovo ciclo il personaggio torna ai fondamentali: una nuova istanza.")
    if c.contesto_dio and c.contesto_dio.strip() and a.sottotipo != "miracolo":
        raise RichiestaNonValida("Il rapporto con il dio si annota solo sui miracoli.")
    try:
        if c.modificatori:
            c.modificatori = [MOD.RigaIn(**v) for v in
                              PA.modificatori_validi(db, r, [m.model_dump() for m in c.modificatori])]
        if c.mech is not None:
            c.mech = PA.aggiunta_valida(db, a, c.mech, "specializzazione", anche_vuota=bool(c.modificatori))
        elif completa and not c.modificatori:
            raise RichiestaNonValida("La specializzazione è ancora da definire: accettala «con modifiche» indicando che "
                                     "cosa aggiunge (la definisce il Master, D2).")
    except PA.IstanzaNonValida as ex:
        raise _errore(ex) from None
    return r, p, a


def _testo_chiusura(p: PA.Portatore, a: Abilita, r: PgAbilita) -> str:
    return (f"{_chi(p)} ha portato «{a.voce.nome}» al grado {r.grado}: il ciclo {r.cicli_chiusi + 1} si può chiudere.\n"
            "Definisci la specializzazione, il bonus sempre attivo di questo ciclo, in base a come l'abilità è stata "
            "usata: accetta la richiesta «con modifiche» scrivendo che cosa aggiunge. Accettando, il ciclo si chiude e "
            f"l'abilità resta al grado {r.grado}, padroneggiata per sempre: per un nuovo ciclo il personaggio torna ai "
            "fondamentali, con una nuova istanza (D62)."
            + ("\nIl giocatore può proporre dalla scheda la skill successiva (l'evoluzione): arriva come richiesta a parte."
               if a.sottotipo == "skill" else "")
            + "\nIl giocatore può scrivere qui, nei messaggi, come vorrebbe la specializzazione.")


def proponi_specializzazione(db: Session, user: User, contenuto: dict, motivazione: str = "", *,
                             sistema: bool = False) -> Ticket:
    """La apre il Master, oppure il programma quando un ciclo si chiude (`alla_chiusura`). Il giocatore non la
    propone: la specializzazione non la sceglie lui (D2). La vede e può scrivere nei messaggi."""
    c = _valida(SPECIALIZZAZIONE, contenuto)
    r, p, a = _controlla_specializzazione(db, c, completa=False)
    if not sistema and autore_di(user, p) != "master":
        raise RichiestaNonValida("La specializzazione la definisce il Master alla chiusura del ciclo (D2): il giocatore "
                                 "non la propone. Scrivi nei messaggi della richiesta come la vorresti.")
    if _aperta(db, SPECIALIZZAZIONE, r.id) is not None:
        raise RichiestaNonValida(f"C'è già una specializzazione in attesa per «{a.voce.nome}» di {_chi(p)}.")
    testo = _testo_chiusura(p, a, r) + (f"\n\nNota: {motivazione.strip()}" if motivazione.strip() else "")
    return _proponi(db, SPECIALIZZAZIONE, c, user=user, autore="sistema" if sistema else "master", p=p, testo=testo,
                    titolo=f"Specializzazione: {a.voce.nome}, ciclo {r.cicli_chiusi + 1} ({_chi(p)})",
                    destinatario=p.owner_id if isinstance(p, Character) else None)


def alla_chiusura(db: Session, r: PgAbilita, user: User | None = None) -> Ticket | None:
    """**Da chiamare ogni volta che un'istanza cambia grado** (correzione del Master, abilità data, e dal passo 7c la
    crescita con l'uso). Se l'abilità è arrivata al grado X e nessuno sta già decidendo, apre la richiesta di
    specializzazione per il Master (autore `sistema`), visibile anche al proprietario del PG. Non blocca nulla e non
    fa niente se non è il momento. `user` = chi ha causato il cambio; la richiesta è comunque intestata a un Master."""
    a = AB.per_id(db, r.abilita_id)
    if a is None or a.sottotipo not in PA.CON_SPECIALIZZAZIONI or r.grado < PA.x_di(a) or r.cicli_chiusi >= PA.CICLI_MAX:
        return None
    if r.concessione_id is not None:  # D89: un livello concesso non chiude cicli; lo chiude l'istanza personale a X
        return None
    if PA.ciclo_chiuso(db, r):  # D62: resta a X con il ciclo già chiuso: non c'è un'altra specializzazione da definire
        return None
    if _aperta(db, SPECIALIZZAZIONE, r.id) is not None:
        return None
    master = user if user is not None and user.role == "master" else \
        db.scalar(select(User).where(User.role == "master").order_by(User.id))
    if master is None:  # nessuno a cui chiedere
        return None
    return proponi_specializzazione(db, master, {"istanza_id": r.id}, sistema=True)


def _esegui_specializzazione(db: Session, tk: Ticket, c: ContenutoSpecializzazione) -> dict:
    """Accettata: nasce la specializzazione e il ciclo si chiude (`pg_abilita.specializza`)."""
    r, p, _a = _controlla_specializzazione(db, c, completa=True)
    try:
        part = PA.specializza(db, r, c.mech, concessa_da=_decisore(db, tk), contesto_dio=c.contesto_dio, ticket_id=tk.id,
                              modificatori=[m.model_dump() for m in c.modificatori or []])
    except PA.IstanzaNonValida as ex:
        raise _errore(ex) from None
    c.mech = part.mech
    return {**PA.chiave_di(p), "istanza_id": r.id, "particolarita_id": part.id, "ciclo": part.ciclo}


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
    except AB.AbilitaNonValida as ex:
        raise _errore(ex) from None
    c.mech = AB.mech_di_miracolo(mech, g.dominio_id)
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
        r = PA.dai(db, pg, a.voce_id, pct=PCT_MIRACOLO) if pg is not None else None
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


# ---------------------------------------------------------------- contratto comune

def _valida(tipo: str, contenuto: dict) -> BaseModel:
    return decisioni._valida(decisioni._tipo(tipo), contenuto)


decisioni.registra(EVOLUZIONE, ContenutoEvoluzione, _esegui_evoluzione)
decisioni.registra(VARIANTE, ContenutoVariante, _esegui_variante)
decisioni.registra(SPECIALIZZAZIONE, ContenutoSpecializzazione, _esegui_specializzazione)
decisioni.registra(MIRACOLO, ContenutoMiracolo, _esegui_miracolo)


# ---------------------------------------------------------------- ciò che serve per proporre e per decidere

def _rami(db: Session, p: PA.Portatore, a: Abilita) -> list[dict]:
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
        if autore != "master":
            raise RichiestaNonValida("La definisce il Master alla chiusura del ciclo.")
        _controlla_specializzazione(db, ContenutoSpecializzazione(istanza_id=r.id), completa=False)
        if spec is not None:
            raise RichiestaNonValida("C'è già una specializzazione in attesa.")
    m_evo, m_var, m_spec = _prova(evoluzione), _prova(variante), _prova(specializzazione)
    return {"istanza_id": r.id, "nome": a.voce.nome, "tipo": a.sottotipo,
            "evoluzione": {"puo": not m_evo, "motivo": m_evo, "in_attesa": evo.id if evo else None,
                           "rami": _rami(db, p, a) if a.sottotipo == "skill" else []},
            "variante": {"puo": not m_var, "motivo": m_var},
            "specializzazione": {"puo": not m_spec, "motivo": m_spec, "in_attesa": spec.id if spec else None}}


def contesto(db: Session, tk: Ticket, *, master: bool = False) -> dict:
    """**Tutto ciò che serve per decidere senza guardare lo schermo** (D13), con i nomi accanto agli id:
    {tipo, righe [[etichetta, valore]…] da leggere, avviso ("" oppure perché oggi non si potrebbe eseguire),
     mech_nomi (la meccanica del contenuto con i nomi, per l'editor), mech_testo,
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
    out: dict = {"tipo": tipo, "righe": [], "avviso": "", "mech_nomi": None, "mech_testo": "", "mech_nelle_righe": False}
    righe: list[list[str]] = out["righe"]
    chiusa = tk.status not in decisioni.APERTE  # a decisione presa non si chiede più se oggi si potrebbe eseguire
    prova = (lambda fn: "") if chiusa else _prova
    if tipo == MIRACOLO:
        g = dei.per_id(db, c.dio_id)
        pg = db.get(Character, c.pg_id) if c.pg_id is not None else None
        righe.append(["Miracolo", c.nome])
        righe.append(["Dio", g.voce.nome if g else "—"])
        if c.potenza_a is not None and c.potenza_b is not None:
            pc = rules.POTENZA_C if c.potenza_c is None else c.potenza_c
            righe.append(["Potenza", f"{rules.fmt_dec(c.potenza_a)} + {rules.fmt_dec(c.potenza_b)} × Fede"
                          + (f", × (1 + {rules.fmt_dec(pc)} × (grado − 1))" if pc else " (il grado non conta)")])
            fede = PA.fede_di(db, pg) if pg is not None else None
            if fede is not None:  # al grado I, dove nasce; e al grado X, per vedere quanto cresce (D67)
                righe.append([f"Con la Fede di {pg.name}", f"Fede {rules.fmt_dec(fede)} → "
                              f"{rules.fmt_dec(rules.potenza_miracolo(c.potenza_a, c.potenza_b, fede))} al grado I"
                              + (f", {rules.fmt_dec(rules.potenza_miracolo(c.potenza_a, c.potenza_b, fede, c=pc, grado=c.x_ciclo or AB.X_PREDEFINITO))}"
                                 f" al grado {c.x_ciclo or AB.X_PREDEFINITO}" if pc else "")])
        righe.append(["Per", pg.name if pg else "solo il catalogo"])
        if c.forgia is not None:
            if c.forgia.voti:
                righe.append(["Voti e tabù", " · ".join(c.forgia.voti)])
            righe.append(["Livello", str(c.forgia.livello)])
        out.update(mech_nomi=AB.mech_con_nomi(tab, c.mech), mech_testo=AB.descrivi(tab, c.mech), miracolo=True,
                   dei=[{"id": d["id"], "nome": d["name"], "dominio": d["domain"]} for d in dei.definizioni(db)
                        if not d["archiviata"] or d["id"] == c.dio_id],
                   personaggi=[{"id": x.id, "nome": x.name} for x in db.scalars(select(Character).order_by(Character.name))]
                   if master else ([{"id": pg.id, "nome": pg.name}] if pg else []))
        out["avviso"] = prova(lambda: _controlla_miracolo(db, c.model_copy(deep=True)))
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
            out.update(mech_nomi=AB.mech_con_nomi(tab, c.nuova.mech), mech_testo=AB.descrivi(tab, c.nuova.mech))
        out["avviso"] = prova(lambda: _controlla_evoluzione(db, c.model_copy(deep=True)))
        return out
    mods = [m.model_dump() for m in getattr(c, "modificatori", None) or []]
    if c.mech is not None:
        out.update(mech_nomi=AB.mech_con_nomi(tab, c.mech), mech_testo=PA.testo_aggiunta(tab, c.mech))
        if out["mech_testo"] or not mods:
            righe.append(["Aggiunge", out["mech_testo"] or "—"])
            out["mech_nelle_righe"] = True
    elif not mods:
        righe.append(["Aggiunge", "da definire: scrivila tu e accetta «con modifiche»"])
    if mods:  # ciò che la specializzazione cambia ai numeri del personaggio (D33), con i nomi del catalogo
        righe.append(["Modifica", " · ".join(MOD.testi(db, mods))])
    if tipo == SPECIALIZZAZIONE:
        out["modificatori"] = mods
    if c.contesto_dio:
        righe.append(["Il rapporto con il dio", c.contesto_dio])
    if tipo == VARIANTE:
        out["avviso"] = prova(lambda: _controlla_variante(db, c.model_copy(deep=True), "master"))
    else:
        out["avviso"] = prova(lambda: _controlla_specializzazione(db, c.model_copy(deep=True), completa=False))
    return out
