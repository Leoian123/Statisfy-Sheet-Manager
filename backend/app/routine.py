"""**Le routine, passo R-1** (D381, D390; studio delle routine): il modello, l'approvazione, quando si fa.

- **Il modello** (`Routine`, `RoutinePasso`, revisione 0094): un PG, un nome, un contesto (che cosa fa in quel tempo,
  D15), un ciclo di passi (un gesto, D224: l'abilità, la preda con il suo livello, la fonte, la durata) e le condizioni
  di stop. Tutto per id.
- **L'approvazione** (D381): un modello scritto dal giocatore nasce `proposta`, con una richiesta di decisione
  «routine» (D13); il Master la accetta (anche ritoccata) e il modello diventa `approvata`; rifiutata, la routine
  resta ferma (`stato` la dice `rifiutata`). Il Master scrive modelli già approvati. **Cambiare ciò che rende**
  (contesto, passi, stop) rimette in approvazione e ritira la richiesta di prima; il nome, l'orario, la ricorrenza e
  la durata del blocco si cambiano liberi (D390).
- **Quando si fa** (D358): un innesco con l'azione «routine», del PG, con la durata del blocco: una volta (una macro)
  o ricorrente. Non avvisa: quando l'orologio ci passa sopra la routine si risolve (passi R-2, R-4).
- **I blocchi che si sovrappongono** (D390): pianificare un blocco che si sovrappone a un'altra routine dello stesso
  PG è rifiutato con l'elenco dei conflitti (`RoutineInConflitto`), finché chi pianifica non sceglie quale prevale
  (`prevale`: «questa» o «altre»). La scelta è un ordine fra le routine del PG (`priorita`): in ogni blocco
  sovrapposto vale la più alta, l'altra salta solo lì. Una una tantum che prevale toglie quindi un solo blocco
  all'altra; una ricorrente che prevale vince su ogni istanza che si sovrappone (lo dice l'avviso del conflitto).
- **I pet e i compagni** (D711): un passo di caccia dice quali pet il PG porta, in ordine, e la routine quando si ferma per loro
  (`pet_giu`, `pet_sotto_pct`). I compagni (`RoutineCompagno`) sono del suo gruppo: un PNG c'è e basta, un altro PG se il suo
  giocatore accetta (`rispondi`); se la routine cambia in ciò che rende, glielo si chiede di nuovo.
- **L'agenda** (`agenda`): i blocchi di un PG in una finestra, con quelli superati da un'altra routine. Il calendario
  mostra i blocchi come voci «routine» (la fonte degli inneschi), con lo stato «superata».

Chi vede una routine: il giocatore le routine dei suoi PG, il Master tutte; nel calendario un altro PG la conosce solo
se la visione gliela dà (partenza nulla, D381). Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import accesso, catalogo, creature, decisioni
from . import inneschi as IN
from . import oggetto_insegna as OI
from .models import (Abilita, Character, Contesto, CreaturaIstanza, Innesco, Npc, Oggetto, OggettoIstanza, Possedimento, Progetto, Routine,
                     RoutineCompagno, RoutineEsito,
                     RoutinePasso, RoutinePassoPet, TerrenoCaccia, Ticket, User)

AZIONE = "routine"
TIPO_DECISIONE = "routine"
NOME_MAX = 120
PASSI_MAX = 20
STOP_MAX = 10
PET_MAX = 20
COMPAGNI_MAX = 10
GIORNO = 86400
BLOCCO_MAX = 30 * GIORNO      # un blocco dura al più un mese di gioco
ORIZZONTE = 360 * GIORNO      # quanto avanti si cercano i conflitti di un blocco ricorrente (un anno di gioco)
PREVALE = ("questa", "altre")


class RoutineNonValida(ValueError):
    pass


class NonPermesso(Exception):
    """Il PG o la routine non è di chi chiede (404)."""


class RoutineInConflitto(RoutineNonValida):
    """Il blocco si sovrappone ad altre routine del PG: chi pianifica sceglie quale prevale (409)."""

    def __init__(self, messaggio: str, conflitti: list[dict]):
        super().__init__(messaggio)
        self.conflitti = conflitti


# ---------------------------------------------------------------- il modello

@dataclass(frozen=True)
class Scelte:
    """Che cosa chi scrive può mettere in una routine: i terreni che il PG conosce (D707; None = tutti, il Master), i suoi pet e,
    per portatore, chi è nel suo gruppo (D711). Lo dice chi chiama, perché questo modulo sta nel ciclo degli import."""
    terreni: frozenset[int] | None = frozenset()
    pet: frozenset[int] = frozenset()
    compagni: frozenset[int] = frozenset()
    luoghi: frozenset[int] | None = frozenset()  # dove può raccogliere (D716; None = ovunque, il Master)
    raccolte: frozenset[int] = frozenset()  # le ricette del PG in cui non entra niente (D716)


class PassoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    abilita_id: int | None = None
    terreno_id: int | None = None
    specie_id: int | None = None
    oggetto_id: int | None = None
    copia_id: int | None = None  # D714: quale delle sue copie studia; vuota = una non sua
    progetto_id: int | None = None  # D716: la ricetta con cui raccoglie
    possedimento_id: int | None = None  # e dove
    durata_s: int | None = Field(None, ge=1, le=BLOCCO_MAX)
    pet: list[int] = Field(default_factory=list, max_length=PET_MAX)


class StopIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    risorsa_id: int
    sotto_pct: int = Field(ge=1, le=99)


class ContenutoRoutine(BaseModel):
    """Il modello che il Master approva (D381): la routine, il nome, il contesto, i passi, gli stop, i compagni (per portatore:
    D711). Accettato ritoccato, il contenuto finale diventa il modello."""
    model_config = ConfigDict(extra="forbid")
    routine_id: int
    nome: str = Field(min_length=1, max_length=NOME_MAX)
    contesto_id: int
    passi: list[PassoIn] = Field(min_length=1, max_length=PASSI_MAX)
    stop: list[StopIn] = Field(default_factory=list, max_length=STOP_MAX)
    pet_giu: int | None = Field(None, ge=1, le=PET_MAX)
    pet_sotto_pct: int | None = Field(None, ge=1, le=99)
    compagni: list[int] = Field(default_factory=list, max_length=COMPAGNI_MAX)


def _ora_reale() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _nome(nome) -> str:
    n = " ".join(str(nome or "").split())
    if not n:
        raise RoutineNonValida("Una routine ha un nome.")
    if len(n) > NOME_MAX:
        raise RoutineNonValida(f"Il nome di una routine è lungo al più {NOME_MAX} caratteri.")
    return n


def _passi(db: Session, pg: Character, passi, puo: Scelte | None = None) -> list[PassoIn]:
    """I passi validati. `puo`: che cosa può mettere chi li scrive; None = il Master che approva, e basta che le cose ci siano."""
    terreni = puo.terreni if puo is not None else None
    try:
        ps = [p if isinstance(p, PassoIn) else PassoIn.model_validate(p) for p in passi or []]
    except ValidationError as e:
        x = e.errors()[0]
        raise RoutineNonValida(f"Passo non valido: {'.'.join(map(str, x['loc']))}: {x['msg']}.") from None
    if not ps:
        raise RoutineNonValida("Una routine ha almeno un passo.")
    if len(ps) > PASSI_MAX:
        raise RoutineNonValida(f"Una routine ha al più {PASSI_MAX} passi.")
    for n, p in enumerate(ps, 1):
        if (p.specie_id is None) != (p.terreno_id is None):
            raise RoutineNonValida(f"Passo {n}: una preda è una specie in un terreno di caccia.")
        if p.durata_s is None and p.specie_id is None:
            raise RoutineNonValida(f"Passo {n}: senza una preda serve quanto dura.")
        if p.abilita_id is not None and db.get(Abilita, p.abilita_id) is None:
            raise RoutineNonValida(f"Passo {n}: abilità non trovata.")
        if (p.progetto_id is None) != (p.possedimento_id is None):
            raise RoutineNonValida(f"Passo {n}: per raccogliere servono una ricetta e un luogo.")
        if p.progetto_id is not None:
            if p.abilita_id is not None or p.specie_id is not None or p.oggetto_id is not None:
                raise RoutineNonValida(f"Passo {n}: chi raccoglie fa solo quello. Il resto va in un altro passo.")
            if db.get(Progetto, p.progetto_id) is None or puo is not None and p.progetto_id not in puo.raccolte:
                raise RoutineNonValida(f"Passo {n}: {pg.name} non ha questa ricetta per raccogliere.")
            if db.get(Possedimento, p.possedimento_id) is None or puo is not None and puo.luoghi is not None \
                    and p.possedimento_id not in puo.luoghi:
                raise RoutineNonValida(f"Passo {n}: luogo non trovato.")
        if p.terreno_id is not None:
            t = accesso.per_id(db, TerrenoCaccia, p.terreno_id)
            if t is None or terreni is not None and t.id not in terreni:
                raise RoutineNonValida(f"Passo {n}: terreno di caccia non trovato.")
            if t.riga(p.specie_id) is None:
                raise RoutineNonValida(f"Passo {n}: quella specie non nasce in «{t.nome}».")
        if p.oggetto_id is not None and db.get(Oggetto, p.oggetto_id) is None:
            raise RoutineNonValida(f"Passo {n}: oggetto non trovato.")
        if p.copia_id is not None:
            c = db.get(OggettoIstanza, p.copia_id)
            if c is None or c.portatore_id != pg.portatore_id or c.oggetto_id != p.oggetto_id:
                raise RoutineNonValida(f"Passo {n}: {pg.name} non ha quella copia.")
        if p.pet and p.specie_id is None:
            raise RoutineNonValida(f"Passo {n}: i pet si portano a caccia, e qui non c'è una preda.")
        if len(set(p.pet)) != len(p.pet):
            raise RoutineNonValida(f"Passo {n}: un pet compare due volte.")
        for e in p.pet:
            if db.get(CreaturaIstanza, e) is None or puo is not None and e not in puo.pet:
                raise RoutineNonValida(f"Passo {n}: pet non trovato.")
    return ps


def _pet_stop(giu, sotto_pct) -> tuple[int | None, int | None]:
    """Quando la routine si ferma per i pet (D711): quanti a terra, sotto quale percentuale di vita. Vuoto = mai."""
    for v, massimo, cosa in ((giu, PET_MAX, "Quanti pet a terra la fermano"), (sotto_pct, 99, "La vita di un pet sotto cui si ferma")):
        if v is not None and (isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= massimo):
            raise RoutineNonValida(f"{cosa}: da 1 a {massimo}.")
    return giu, sotto_pct


def _giocatore_dice_si(db: Session, r: Routine, p: Character | Npc) -> bool:
    """Chi non ha bisogno di rispondere a un invito: un PNG, o un PG dello stesso giocatore."""
    return isinstance(p, Npc) or p.owner_id is not None and p.owner_id == db.get(Character, r.pg_id).owner_id


def compagno(db: Session, c: RoutineCompagno) -> Character | Npc | None:
    """Il PG o il PNG che la riga indica."""
    return db.get(Character, c.pg_id) if c.pg_id is not None else db.get(Npc, c.npc_id) if c.npc_id is not None else None


def _scrivi_compagni(db: Session, r: Routine, ids, puo: Scelte | None) -> None:
    ids = list(ids or [])
    if len(ids) > COMPAGNI_MAX or len(set(ids)) != len(ids):
        raise RoutineNonValida(f"I compagni sono al più {COMPAGNI_MAX}, ognuno una volta sola.")
    ci_sono = {c.portatore_id: c for c in r.compagni}
    for c in [c for k, c in ci_sono.items() if k not in ids]:
        r.compagni.remove(c)
    for pid in ids:
        if pid in ci_sono:
            continue
        c = RoutineCompagno(portatore_id=pid)
        with db.no_autoflush:
            r.compagni.append(c)
            p = compagno(db, c)
        if p is None or puo is not None and pid not in puo.compagni:
            raise RoutineNonValida("Un compagno è un personaggio o un PNG dello stesso gruppo.")
        c.risposta = "accettato" if _giocatore_dice_si(db, r, p) else "invitato"


def _controlla(r: Routine) -> None:
    if r.compagni and all(p.specie_id is None for p in r.passi):
        raise RoutineNonValida("I compagni servono a caccia: aggiungi un passo con una preda, o toglili.")


def _richiedi_ai_compagni(db: Session, r: Routine, prima: dict, dopo: dict) -> None:
    """Ciò che un compagno ha accettato è cambiato: glielo si chiede di nuovo."""
    if any(prima[k] != dopo[k] for k in ("contesto_id", "passi", "stop", "pet_giu", "pet_sotto_pct")):
        for c in r.compagni:
            if not _giocatore_dice_si(db, r, compagno(db, c)):
                c.risposta = "invitato"


def _stop(db: Session, stop) -> list[dict]:
    from . import risorse
    try:
        ss = [s if isinstance(s, StopIn) else StopIn.model_validate(s) for s in stop or []]
    except ValidationError as e:
        x = e.errors()[0]
        raise RoutineNonValida(f"Condizione di stop non valida: {'.'.join(map(str, x['loc']))}: {x['msg']}.") \
            from None
    if len(ss) > STOP_MAX:
        raise RoutineNonValida(f"Una routine ha al più {STOP_MAX} condizioni di stop.")
    ids = {d["id"] for d in risorse.definizioni(db)}
    visti = set()
    for s in ss:
        if s.risorsa_id not in ids:
            raise RoutineNonValida("Condizione di stop: risorsa non trovata.")
        if s.risorsa_id in visti:
            raise RoutineNonValida("Condizione di stop: una sola per risorsa.")
        visti.add(s.risorsa_id)
    return [s.model_dump() for s in ss]


def _contesto(db: Session, cid) -> int:
    if cid is None or isinstance(cid, bool) or not isinstance(cid, int) or db.get(Contesto, cid) is None:
        raise RoutineNonValida("Contesto non trovato.")
    return cid


def _scrivi_passi(db: Session, r: Routine, passi: list[PassoIn]) -> None:
    r.passi.clear()
    db.flush()  # i passi di prima si tolgono prima dei nuovi (l'ordine è unico per routine)
    r.passi.extend(RoutinePasso(ordine=n, sua_copia=p.copia_id is not None, **p.model_dump(exclude={"pet"}),
                                pet=[RoutinePassoPet(esemplare_id=e, ordine=k) for k, e in enumerate(p.pet)])
                   for n, p in enumerate(passi))


def _contenuto(r: Routine) -> dict:
    return {"routine_id": r.id, "nome": r.nome, "contesto_id": r.contesto_id,
            "passi": [{"abilita_id": p.abilita_id, "terreno_id": p.terreno_id, "specie_id": p.specie_id,
                       "oggetto_id": p.oggetto_id, "copia_id": p.copia_id, "progetto_id": p.progetto_id,
                       "possedimento_id": p.possedimento_id, "durata_s": p.durata_s, "pet": [x.esemplare_id for x in p.pet]}
                      for p in r.passi],
            "stop": list(r.stop or []), "pet_giu": r.pet_giu, "pet_sotto_pct": r.pet_sotto_pct,
            "compagni": sorted(c.portatore_id for c in r.compagni)}


def _richiedi(db: Session, user: User, r: Routine, pg: Character, motivazione: str = "") -> None:
    """Il modello va in approvazione: una richiesta nuova; quella di prima, se aperta, si ritira."""
    vecchia = db.get(Ticket, r.ticket_id) if r.ticket_id is not None else None
    if vecchia is not None and vecchia.status in decisioni.APERTE:
        decisioni.ritira(db, vecchia, "Superata: la routine è cambiata e c'è una richiesta nuova.")
    passi = "; ".join(_testo_passo(db, p) for p in r.passi)
    con = ", ".join(compagno(db, c).name for c in r.compagni)
    testo = (f"{pg.name} propone la routine «{r.nome}» ({catalogo.nome(db, r.contesto_id) or 'contesto'}): {passi}."
             + (f"\n\nCon chi: {con}." if con else "")
             + (f"\n\nMotivazione: {motivazione.strip()}" if motivazione.strip() else "")
             + "\n\nApprovata una volta, si ripete da sola: tempo, risorse, usi, esperienza e bottino si applicano; "
               "il progresso delle abilità resta una proposta (D381).")
    tk = decisioni.proponi(db, TIPO_DECISIONE, _contenuto(r),
                           autore_tipo="master" if user.role == "master" else "giocatore", autore_id=user.id,
                           titolo=f"Routine: {r.nome} ({pg.name})", testo=testo[:5000], char_id=pg.id)
    r.stato = "proposta"
    r.ticket_id = tk.id


def _testo_passo(db: Session, p: RoutinePasso) -> str:
    parti = []
    if p.abilita_id is not None:
        parti.append(catalogo.nome(db, p.abilita_id) or "un'abilità")
    if p.specie_id is not None:
        t = db.get(TerrenoCaccia, p.terreno_id)
        parti.append(f"a caccia di {catalogo.nome(db, p.specie_id) or 'una specie'} in «{t.nome if t is not None else '?'}»")
    if p.oggetto_id is not None:
        parti.append(f"con {catalogo.nome(db, p.oggetto_id) or 'un oggetto'}" + (" (la sua copia)" if p.sua_copia else ""))
    if p.progetto_id is not None:
        dove = db.get(Possedimento, p.possedimento_id) if p.possedimento_id is not None else None
        parti.append(f"{catalogo.nome(db, p.progetto_id)} ({dove.nome if dove is not None else 'un luogo che non c’è più'})")
    if p.pet:
        nomi = [creature.nome_di(e) for x in p.pet if (e := db.get(CreaturaIstanza, x.esemplare_id)) is not None]
        parti.append("con " + ", poi ".join(nomi))
    if p.durata_s is not None:
        parti.append(f"per {durata_testo(p.durata_s)}")
    return " ".join(parti) or "il tempo che passa"


def copia_persa(db: Session, pg: Character, p: RoutinePasso) -> str | None:
    """Perché il passo non si può più fare con la copia scelta (D714), o None: il PG non ce l'ha più, o è diventata un'altra
    cosa."""
    if not p.sua_copia:
        return None
    c = db.get(OggettoIstanza, p.copia_id) if p.copia_id is not None else None
    if c is not None and c.portatore_id == pg.portatore_id and c.oggetto_id == p.oggetto_id:
        return None
    return f"{pg.name} non ha più la copia di «{catalogo.nome(db, p.oggetto_id)}» che studiava"


def durata_testo(s: int) -> str:
    g, r = divmod(int(s), GIORNO)
    h, r = divmod(r, 3600)
    m, sec = divmod(r, 60)
    pezzi = [f"{g} g"] * bool(g) + [f"{h} h"] * bool(h) + [f"{m} min"] * bool(m) + [f"{sec} s"] * bool(sec)
    return " ".join(pezzi) or "0 s"


def crea(db: Session, user: User, pg: Character, *, nome, contesto_id, passi, stop=None, pet_giu=None, pet_sotto_pct=None,
         compagni=(), motivazione: str = "", puo: Scelte = Scelte()) -> Routine:
    """Un modello nuovo per il PG: del Master già approvato, del giocatore in approvazione (D381)."""
    r = Routine(pg_id=pg.id, nome=_nome(nome), contesto_id=_contesto(db, contesto_id), stop=_stop(db, stop) or None,
                stato="approvata" if user.role == "master" else "proposta", priorita=0, creato_at=_ora_reale())
    r.pet_giu, r.pet_sotto_pct = _pet_stop(pet_giu, pet_sotto_pct)
    ps = _passi(db, pg, passi, puo)
    db.add(r)
    db.flush()
    _scrivi_passi(db, r, ps)
    _scrivi_compagni(db, r, compagni, puo)
    _controlla(r)
    db.flush()
    if user.role != "master":
        _richiedi(db, user, r, pg, motivazione)
    db.flush()
    return r


RENDE = ("contesto_id", "passi", "stop", "pet_giu", "pet_sotto_pct", "compagni")  # cambiati, si riapprova (D390)


def routine(db: Session, user: User, rid) -> Routine:
    """Una routine di un PG di chi chiede (il Master: di un PG qualunque); altrimenti `NonPermesso`."""
    r = accesso.per_id(db, Routine, rid)
    pg = db.get(Character, r.pg_id) if r is not None else None
    if r is None or pg is None or not accesso.vede(user, pg):
        raise NonPermesso()
    return r


def modifica(db: Session, user: User, rid, *, motivazione: str = "", puo: Scelte = Scelte(), **campi) -> Routine:
    """Cambia i campi inviati. Il nome è libero; contesto, passi, stop e compagni sono ciò che rende (D390): cambiati da un
    giocatore rimettono il modello in approvazione (il Master li cambia e resta approvato)."""
    r = routine(db, user, rid)
    if "nome" in campi:
        r.nome = _nome(campi["nome"])
        if r.innesco_id is not None:
            IN.modifica(db, r.innesco_id, testo=r.nome)
    prima = _contenuto(r)
    if "contesto_id" in campi:
        r.contesto_id = _contesto(db, campi["contesto_id"])
    if "stop" in campi:
        r.stop = _stop(db, campi["stop"]) or None
    if "passi" in campi:
        _scrivi_passi(db, r, _passi(db, db.get(Character, r.pg_id), campi["passi"], puo))
    if "pet_giu" in campi or "pet_sotto_pct" in campi:
        r.pet_giu, r.pet_sotto_pct = _pet_stop(campi.get("pet_giu", r.pet_giu), campi.get("pet_sotto_pct", r.pet_sotto_pct))
    if "compagni" in campi:
        _scrivi_compagni(db, r, campi["compagni"], puo)
    _controlla(r)
    db.flush()
    dopo = _contenuto(r)
    rende = any(prima[k] != dopo[k] for k in RENDE)
    _richiedi_ai_compagni(db, r, prima, dopo)
    if rende and user.role != "master":
        _richiedi(db, user, r, db.get(Character, r.pg_id), motivazione)
    elif rende and r.stato != "approvata":
        # il Master cambia il modello di una routine in attesa: lo approva così com'è (la richiesta si ritira)
        tk = db.get(Ticket, r.ticket_id) if r.ticket_id is not None else None
        if tk is not None and tk.status in decisioni.APERTE:
            decisioni.ritira(db, tk, "Il Master ha cambiato e approvato la routine.")
        r.stato = "approvata"
    db.flush()
    return r


def elimina(db: Session, user: User, rid) -> None:
    r = routine(db, user, rid)
    tk = db.get(Ticket, r.ticket_id) if r.ticket_id is not None else None
    if tk is not None and tk.status in decisioni.APERTE:
        decisioni.ritira(db, tk, "La routine è stata tolta.")
    _smetti(db, r)
    db.delete(r)
    db.flush()


def stato(db: Session, r: Routine) -> str:
    """`approvata`, `proposta` (in attesa del Master) o `rifiutata` (la sua richiesta è stata respinta)."""
    if r.stato == "proposta" and r.ticket_id is not None:
        tk = db.get(Ticket, r.ticket_id)
        if tk is not None and tk.status == "respinta":
            return "rifiutata"
    return r.stato


def di_pg(db: Session, pg: Character) -> list[Routine]:
    return list(db.scalars(select(Routine).where(Routine.pg_id == pg.id).order_by(Routine.id)))


def _esegui(db: Session, tk: Ticket, c: ContenutoRoutine) -> dict:
    """Accettata (anche ritoccata): il contenuto diventa il modello, approvato. Solo l'ultima richiesta della
    routine vale."""
    r = db.get(Routine, c.routine_id)
    if r is None:
        raise decisioni.DecisioneNonValida("La routine non c'è più.")
    if r.ticket_id != tk.id:
        raise decisioni.DecisioneNonValida("La routine è cambiata dopo questa richiesta: decide l'ultima.")
    prima = _contenuto(r)
    try:
        r.nome = _nome(c.nome)
        r.contesto_id = _contesto(db, c.contesto_id)
        r.stop = _stop(db, c.stop) or None
        r.pet_giu, r.pet_sotto_pct = _pet_stop(c.pet_giu, c.pet_sotto_pct)
        _scrivi_passi(db, r, _passi(db, db.get(Character, r.pg_id), c.passi))
        _scrivi_compagni(db, r, c.compagni, None)
        _controlla(r)
        db.flush()
        _richiedi_ai_compagni(db, r, prima, _contenuto(r))
    except RoutineNonValida as e:
        raise decisioni.DecisioneNonValida(str(e)) from None
    r.stato = "approvata"
    if r.innesco_id is not None:
        IN.modifica(db, r.innesco_id, testo=r.nome)
    db.flush()
    return {"routine_id": r.id, "nome": r.nome}


decisioni.registra(TIPO_DECISIONE, ContenutoRoutine, _esegui)


# ---------------------------------------------------------------- gli inviti dei compagni (D711)

def _invito(r: Routine, pg: Character) -> RoutineCompagno | None:
    return next((c for c in r.compagni if c.portatore_id == pg.portatore_id), None)


def inviti(db: Session, pg: Character) -> list[dict]:
    """Le routine di altri PG in cui questo è un compagno, con la sua risposta."""
    out = []
    for r in db.scalars(select(Routine).join(RoutineCompagno).where(RoutineCompagno.portatore_id == pg.portatore_id)
                        .order_by(Routine.id)):
        c, i = _invito(r, pg), db.get(Innesco, r.innesco_id) if r.innesco_id is not None else None
        out.append({"routine_id": r.id, "nome": r.nome, "di": {"id": r.pg_id, "nome": db.get(Character, r.pg_id).name},
                    "stato": stato(db, r), "passi": [_testo_passo(db, p) for p in r.passi],
                    "quando": IN.api(db, i) if i is not None else None, "risposta": c.risposta, "abilita_id": c.abilita_id})
    return out


def rispondi(db: Session, pg: Character, rid, *, accetta: bool, abilita_id: int | None = None) -> None:
    """Il giocatore del compagno accetta o rifiuta, e può cambiare idea quando vuole. `abilita_id` = con che cosa combatte
    (vuoto: l'attacco base); quali può scegliere lo controlla chi chiama."""
    r = accesso.per_id(db, Routine, rid)
    c = _invito(r, pg) if r is not None else None
    if c is None:
        raise NonPermesso()
    c.risposta = "accettato" if accetta else "rifiutato"
    c.abilita_id = abilita_id if accetta else None
    db.flush()


# ---------------------------------------------------------------- quando si fa: l'innesco «routine» (D358)

def _valida_innesco(db: Session, i: Innesco) -> None:
    if i.durata_s is None:
        raise IN.InnescoNonValido("Il blocco di una routine ha una durata.")
    if i.durata_s > BLOCCO_MAX:
        raise IN.InnescoNonValido("Il blocco di una routine dura al più un mese di gioco.")
    if i.ogni_s is not None and i.ogni_s < i.durata_s:
        raise IN.InnescoNonValido("Un blocco ricorrente non può durare più di quanto passa fra una volta e l'altra.")


def _avviso(db: Session, i: Innesco, n: int) -> str:
    pt, pid = IN.proprietario(i)
    return f"{IN.nome_entita(db, pt, pid)}: routine «{i.testo}»{IN.volte(n)}."


def _registra(db: Session, i: Innesco, n: int, nota: str) -> dict:
    return {}


def _di_innesco(db: Session, i: Innesco) -> Routine | None:
    return db.scalar(select(Routine).where(Routine.innesco_id == i.id))


def _stato_voce(db: Session, i: Innesco, ora: int) -> str:
    """La voce del calendario di un blocco: «superata» se in quel blocco prevale un'altra routine del PG."""
    r = _di_innesco(db, i)
    if r is None:
        return ""
    return "superata" if _superata_da(db, r, ora, ora + int(i.durata_s or 0)) is not None else ""


def e_suo(lettore, pg_id: int) -> bool:
    """Chi guarda sa tutto degli esiti di quel PG (D695)? Il Master e il PG stesso, con il suo giocatore."""
    oss = getattr(lettore, "oss", None)
    return bool(getattr(lettore, "master", False)) or (isinstance(oss, Character) and oss.id == pg_id)


def _vissuti(db: Session, i: Innesco, f, lettore) -> list[tuple[int, int]]:
    """Gli intervalli che un esito racconta già a chi guarda (D695): lì il calendario mostra l'esito, non il blocco in
    programma. Un PG ancora più indietro di quel blocco lo vede in programma (D472); il Master e il suo giocatore no."""
    return [(a, b) for a, b, pg_id in db.execute(select(RoutineEsito.inizio, RoutineEsito.fine, RoutineEsito.pg_id).where(
        RoutineEsito.innesco_id == i.id, RoutineEsito.inizio <= f.a, RoutineEsito.fine >= f.da))
        if b <= f.adesso or e_suo(lettore, pg_id)]


def _smetti(db: Session, r: Routine) -> None:
    """La routine esce dal programma. Se ha già degli esiti il suo innesco resta, spento: su di lui sta ciò che gli altri
    ne sanno (D695), e toglierla dal programma non glielo fa dimenticare."""
    iid, r.innesco_id = r.innesco_id, None
    db.flush()
    if iid is None:
        return
    if db.scalar(select(RoutineEsito.id).where(RoutineEsito.innesco_id == iid).limit(1)) is not None:
        IN.modifica(db, iid, attivo=False)
    else:
        IN.elimina(db, iid)


IN.nuova_azione(IN.Azione(AZIONE, ("pg",), ("durata_s",), _valida_innesco, _avviso, _registra, avvisa=False,
                          genere="routine", stato=_stato_voce, vissuti=_vissuti))


def _sovrapposto(inizio: int, fine: int, prossima: int, ogni: int | None, durata: int) -> int | None:
    """La prima ora di un blocco (alle `prossima` e ogni `ogni`, di `durata`) che si sovrappone a [inizio, fine);
    None se nessuno."""
    if ogni:
        k = max(0, (inizio - durata - prossima) // ogni + 1)
        ora = prossima + k * ogni
    else:
        ora = prossima
    return ora if ora < fine and ora + durata > inizio else None


def _pianificate(db: Session, pg_id: int) -> list[tuple[Routine, Innesco]]:
    out = []
    for r in db.scalars(select(Routine).where(Routine.pg_id == pg_id, Routine.innesco_id.is_not(None))
                        .order_by(Routine.id)):
        i = db.get(Innesco, r.innesco_id)
        if i is not None and i.attivo and i.durata_s:
            out.append((r, i))
    return out


def _sopra(a: Routine, b: Routine) -> bool:
    """`a` prevale su `b`: priorità più alta; a parità la più recente."""
    return (a.priorita, a.id) > (b.priorita, b.id)


def _superata_da(db: Session, r: Routine, inizio: int, fine: int) -> Routine | None:
    """La routine del PG che prevale su `r` nel blocco [inizio, fine), se c'è."""
    for o, i in _pianificate(db, r.pg_id):
        if o.id != r.id and _sopra(o, r) and _sovrapposto(inizio, fine, i.prossima_ora, i.ogni_s,
                                                          int(i.durata_s)) is not None:
            return o
    return None


def _conflitti(db: Session, r: Routine, prossima: int, ogni: int | None, durata: int) -> list[dict]:
    """Le altre routine pianificate del PG con almeno un blocco che si sovrappone a uno di questa, entro
    l'orizzonte (un anno di gioco da quando comincia, o da adesso)."""
    from . import calendario as CAL
    da = max(prossima, IN._adesso(db))
    f = CAL.Finestra(da - durata, da + ORIZZONTE, IN._adesso(db))
    mie = CAL.ricorrenze(prossima, ogni, f)
    out = []
    for o, i in _pianificate(db, r.pg_id):
        if o.id == r.id:
            continue
        volte, prima = 0, None
        for ora in mie:
            x = _sovrapposto(ora, ora + durata, i.prossima_ora, i.ogni_s, int(i.durata_s))
            if x is not None:
                volte += 1
                prima = ora if prima is None else prima
        if volte:
            out.append({"routine_id": o.id, "nome": o.nome, "ricorrente": bool(i.ogni_s), "volte": volte,
                        "prima_ora": prima, "priorita": o.priorita})
    return out


def pianifica(db: Session, user: User, rid, *, prossima_ora=None, tra_s=None, ogni_s=None, durata_s=None,
              prevale: str | None = None) -> Routine:
    """Quando si fa la routine: un blocco di `durata_s` a `prossima_ora` (o fra `tra_s` secondi), una volta o ogni
    `ogni_s`. Se si sovrappone ad altre routine del PG serve `prevale` (D390): «questa» la mette sopra a tutte quelle
    in conflitto, «altre» sotto."""
    r = routine(db, user, rid)
    if durata_s is None:
        raise RoutineNonValida("Quanto dura il blocco della routine.")
    if prevale is not None and prevale not in PREVALE:
        raise RoutineNonValida("Prevale «questa» o «altre».")
    if prossima_ora is None:
        if tra_s is None:
            raise RoutineNonValida("Quando: un'ora dell'orologio o fra quanti secondi.")
        if isinstance(tra_s, bool) or not isinstance(tra_s, int) or tra_s < 0:
            raise RoutineNonValida("Fra quanti secondi: un intero non negativo.")
        prossima_ora = IN._adesso(db) + tra_s
    for v, cosa in ((prossima_ora, "L'ora"), (durata_s, "La durata")):
        if isinstance(v, bool) or not isinstance(v, int) or v < 0:
            raise RoutineNonValida(f"{cosa} è un numero intero di secondi di gioco.")
    if durata_s < 1 or durata_s > BLOCCO_MAX:
        raise RoutineNonValida("Il blocco di una routine dura da un secondo a un mese di gioco.")
    if ogni_s is not None and (isinstance(ogni_s, bool) or not isinstance(ogni_s, int) or ogni_s < durata_s):
        raise RoutineNonValida("Un blocco ricorrente non può durare più di quanto passa fra una volta e l'altra.")
    conflitti = _conflitti(db, r, prossima_ora, ogni_s, durata_s)
    if conflitti and prevale is None:
        nomi = ", ".join(f"«{c['nome']}»" for c in conflitti)
        if ogni_s:
            msg = (f"Il blocco si sovrappone a {nomi}. Scegli quale prevale: questa routine è ricorrente, se prevale "
                   f"vince su ogni istanza che si sovrappone, non solo sulla prima.")
        else:
            msg = (f"Il blocco si sovrappone a {nomi}. Scegli quale prevale: questa è una tantum, se prevale "
                   f"l'altra salta solo in questo blocco.")
        raise RoutineInConflitto(msg, conflitti)
    if conflitti:
        pr = [c["priorita"] for c in conflitti]
        r.priorita = max(pr) + 1 if prevale == "questa" else min(pr) - 1
    campi = {"testo": r.nome, "prossima_ora": prossima_ora, "ogni_s": ogni_s, "durata_s": durata_s}
    try:
        if r.innesco_id is not None and db.get(Innesco, r.innesco_id) is not None:
            IN.modifica(db, r.innesco_id, **campi, attivo=True)
        else:
            i = IN.crea(db, azione=AZIONE, proprietario={"tipo": "pg", "id": r.pg_id}, avvisa=False, pubblico=False,
                        **campi)
            r.innesco_id = i.id
    except IN.InnescoNonValido as e:
        raise RoutineNonValida(str(e)) from None
    db.flush()
    return r


def togli_pianificazione(db: Session, user: User, rid) -> Routine:
    """La routine non si fa più (il modello resta)."""
    r = routine(db, user, rid)
    _smetti(db, r)
    db.flush()
    return r


def agenda(db: Session, pg: Character, da: int, a: int) -> list[dict]:
    """I blocchi delle routine del PG che toccano [da, a], in ordine: {routine_id, nome, inizio, fine, stato
    (della routine), superata_da: {id, nome} | None}."""
    from . import calendario as CAL
    out = []
    for r, i in _pianificate(db, pg.id):
        dur = int(i.durata_s)
        for ora in CAL.ricorrenze(i.prossima_ora, i.ogni_s, CAL.Finestra(max(0, da - dur), a, IN._adesso(db))):
            if ora + dur <= da:
                continue
            sopra = _superata_da(db, r, ora, ora + dur)
            out.append({"routine_id": r.id, "nome": r.nome, "inizio": ora, "fine": ora + dur,
                        "stato": stato(db, r),
                        "superata_da": {"id": sopra.id, "nome": sopra.nome} if sopra is not None else None})
    out.sort(key=lambda x: (x["inizio"], x["routine_id"]))
    return out


# ---------------------------------------------------------------- la risposta delle rotte

def api(db: Session, r: Routine) -> dict:
    i = db.get(Innesco, r.innesco_id) if r.innesco_id is not None else None
    pg = db.get(Character, r.pg_id)
    return {
        "id": r.id, "pg_id": r.pg_id, "nome": r.nome, "stato": stato(db, r), "priorita": r.priorita,
        "contesto": {"id": r.contesto_id, "nome": catalogo.nome(db, r.contesto_id) or ""},
        "passi": [{"ordine": p.ordine, "abilita_id": p.abilita_id,
                   "abilita": catalogo.nome(db, p.abilita_id) if p.abilita_id is not None else None,
                   "specie_id": p.specie_id,
                   "specie": catalogo.nome(db, p.specie_id) if p.specie_id is not None else None,
                   "terreno_id": p.terreno_id,
                   "terreno": db.get(TerrenoCaccia, p.terreno_id).nome if p.terreno_id is not None else None,
                   "cerca_s": s.ogni_s if p.terreno_id is not None
                   and (s := db.get(TerrenoCaccia, p.terreno_id).riga(p.specie_id)) is not None else None,
                   "oggetto_id": p.oggetto_id,
                   "oggetto": catalogo.nome(db, p.oggetto_id) if p.oggetto_id is not None else None,
                   "copia_id": p.copia_id, "copia_persa": copia_persa(db, pg, p),
                   "progetto_id": p.progetto_id,
                   "progetto": catalogo.nome(db, p.progetto_id) if p.progetto_id is not None else None,
                   "possedimento_id": p.possedimento_id,
                   "luogo": db.get(Possedimento, p.possedimento_id).nome if p.possedimento_id is not None else None,
                   "durata_s": p.durata_s,
                   "pet": [{"id": x.esemplare_id, "nome": creature.nome_di(db.get(CreaturaIstanza, x.esemplare_id))} for x in p.pet],
                   "testo": _testo_passo(db, p),
                   "finito": (OI.finito(db, pg, p.oggetto_id, p.abilita_id) or {}).get("testo")} for p in r.passi],
        "stop": list(r.stop or []), "pet_giu": r.pet_giu, "pet_sotto_pct": r.pet_sotto_pct,
        "compagni": [{"portatore_id": c.portatore_id, "nome": compagno(db, c).name, "png": c.npc_id is not None, "risposta": c.risposta}
                     for c in r.compagni],
        "quando": IN.api(db, i) if i is not None else None,
        "richiesta_id": r.ticket_id,
    }
