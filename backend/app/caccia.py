"""**Le prede delle routine** (D706, D707, D710, D711; revisioni 0172 e 0174): il combattimento che una routine risolve da sola.

Un passo con una preda la cerca nel suo terreno di caccia (`terreni`), che dice ogni quanto se ne trova una e con chi si
presenta (`terreni.branco`, D710); poi si combatte **con lo stesso motore dello scontro al tavolo** (`engine`, D224): lo stato
si costruisce come lo apre il tavolo, e i dadi li tira il server. Perciò uno scontro interrotto si può aprire al tavolo com'era.

- **Dalla parte del PG** (D711): lui, i compagni che hanno accettato, e i suoi pet, che chiama nell'ordine del passo con l'azione
  bonus, tanti insieme quanti ne può tenere in campo; quando uno va giù entra il successivo.
- **Un PG** usa l'abilità del suo passo (un compagno quella che ha scelto); se non è pronta o non la può pagare, l'attacco base.
- **Prede, pet e PNG** usano la mossa con la priorità più alta (`creature.mosse_di`, `mosse_esemplare`) fra quelle pronte che
  possono pagare; a parità, quella che per la stima toglie più vita; se nessuna è pronta, l'attacco base.
- **Su chi**: la parte del PG va sulla preda a cui resta meno vita; una preda su chi, per la stima, perde la parte più grande di
  quella che gli resta; un aiuto va a chi è messo peggio.
- Se la specie dice sotto quanta vita scappa, quella preda al suo turno se ne va: niente EXP e niente bottino (D506).
- **Chi vince** prende l'EXP (`ricompense.righe_exp`, con il suo Bonus EXP), intera o divisa come dice il party (D711); ciò che
  le prede portavano va al PG della routine.
- **Lo scontro si gioca al tavolo** se una condizione di stop scatta a metà, del PG o dei pet, o se appare una preda migliore: una
  rarità in più, tanto più probabile quante più ne ha già vinte lì (`terreni.probabilita_migliore`).
- Dopo `caccia_round_max` round senza un vincitore le prede rimaste se ne vanno, come se fuggissero.

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

import random
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import (catalogo, creature, famigli, incontrati, incontri, oggetti, presenti, registro, regole, risorse, rules, serialize,
               sessioni, status, tempo, viste)
from . import engine as E
from . import gesto as G
from . import portatore as PT
from . import portatore_motore as PM
from . import ricompense as RIC
from . import status_istanze as SI
from . import terreni as T
from . import uso as USO
from .models import Character, Creatura, CreaturaIstanza, Npc, Rarita, RoutinePasso, Scontro, TerrenoCaccia, User

CASO: random.Random = random.SystemRandom()  # i dadi del server; una prova lo sostituisce con un `Random` col suo seme
VINTA, FUGGITA, PERSA, AL_TAVOLO = "vinta", "fuggita", "persa", "al_tavolo"
TRATTIENE = "trattiene"  # D703: il flag dello status che non lascia smettere

Sotto = Callable[[dict[int, dict]], dict | None]  # le risorse del PG -> la condizione di stop che scatta


@dataclass
class Caccia:
    """Com'è andato un passo con una preda. `prede` = {(specie, livello, rarità, finale): [quante, EXP]}. `altri` = ciò che è
    solo di un PG compagno, per id: i suoi usi, le sue spese, la sua EXP, la sua caduta."""
    vissuti: int = 0
    fermata: dict | None = None
    caduta: dict | None = None
    scontro: Scontro | None = None
    prede: dict[tuple, list] = field(default_factory=dict)
    bottino: Counter = field(default_factory=Counter)
    usi: Counter = field(default_factory=Counter)
    spese: Counter = field(default_factory=Counter)
    avvisi: list[str] = field(default_factory=list)
    altri: dict[int, Caccia] = field(default_factory=dict)

    def avvisa(self, testo: str) -> None:
        if testo not in self.avvisi:
            self.avvisi.append(testo)

    def segna(self, chi: tuple, quante: int, exp: float) -> None:
        n = self.prede.setdefault(chi, [0, 0.0])
        n[0] += quante
        n[1] += exp


def vita_di(p) -> tuple[float, float]:
    """(quanta vita ha adesso, il massimo) di un portatore."""
    ri = serialize.bearer_input(p)
    return rules.num(rules.resource_values(ri).get("hp")), rules.num(rules.resource_maxes(ri).get("hp"))


@dataclass
class Compagnia:
    """**Chi va a caccia con il PG in un blocco** (D711): i compagni con l'abilità che hanno scelto (vuota = l'attacco base), i pet
    della routine, come il party divide l'EXP, e quando la routine si ferma per i pet."""
    compagni: list[tuple[Character | Npc, int | None]] = field(default_factory=list)
    pet: list[CreaturaIstanza] = field(default_factory=list)
    modo: str = rules.EXP_MODES[0]
    pet_giu: int | None = None
    pet_sotto_pct: int | None = None
    gia_giu: set[int] = field(init=False)

    def __post_init__(self) -> None:
        self.gia_giu = {e.id for e in self.pet if vita_di(e)[0] <= 0}  # chi parte a terra non ferma niente: non combatte

    @property
    def pgs(self) -> list[Character]:
        return [p for p, _ in self.compagni if isinstance(p, Character)]

    @property
    def al_seguito(self) -> list[Npc | CreaturaIstanza]:
        """Chi vive il tempo accanto al PG senza un presente suo: i PNG e i pet."""
        return [p for p, _ in self.compagni if not isinstance(p, Character)] + [e for e in self.pet if e.viva]

    def fermano_i_pet(self, vita: Callable[[CreaturaIstanza], tuple[float, float] | None] = vita_di) -> dict | None:
        """La condizione di stop dei pet che scatta adesso: {testo}. `vita` = quella nello scontro, dentro uno scontro."""
        if self.pet_giu is None and self.pet_sotto_pct is None:
            return None
        ora = [(e, v) for e in self.pet if e.id not in self.gia_giu and (v := vita(e)) is not None]
        giu = [creature.nome_di(e) for e, (hp, _) in ora if hp <= 0]
        if self.pet_giu is not None and len(giu) >= self.pet_giu:
            return {"testo": f"{giu[0]} è a terra" if len(giu) == 1 else f"{', '.join(giu)} sono a terra"}
        if self.pet_sotto_pct is not None:
            for e, (hp, massimo) in ora:
                if hp * 100 < massimo * self.pet_sotto_pct:
                    return {"testo": f"{creature.nome_di(e)} ha meno del {self.pet_sotto_pct}% della vita"}
        return None


@dataclass
class _Lotta:
    """Uno scontro in corso: lo stato del motore e, per id di combattente, chi c'è. `amici` = i portatori dalla parte del PG, lui
    per primo; `prede` = gli esemplari nati per lo scontro, per prima quella cercata; `finali` = le prede già uscite."""
    db: Session
    user: User
    pg: Character
    con: Compagnia
    state: dict
    caricati: list[PM.Caricato]
    amici: dict[str, Character | Npc | CreaturaIstanza]
    prede: dict[str, CreaturaIstanza]
    scelte: dict[str, int | None]
    pet: list[CreaturaIstanza]
    conto: Caccia
    priorita: dict[str, dict[int, int]] = field(default_factory=dict)
    finali: dict[str, str] = field(default_factory=dict)
    paradigmi: dict[tuple[str, str], tuple] = field(default_factory=dict)

    @property
    def io(self) -> str:
        return next(iter(self.amici))

    @property
    def lei(self) -> str:
        return next(iter(self.prede))

    @property
    def pgs(self) -> dict[str, Character]:
        return {k: p for k, p in self.amici.items() if isinstance(p, Character)}

    def cb(self, cid: str) -> dict:
        return self.state["combattenti"][cid]

    def in_piedi(self, cid: str) -> bool:
        cb = self.cb(cid)
        return bool(cb.get("vivo", True)) and not cb.get("uscito")

    def conto_di(self, p: Character) -> Caccia:
        return self.conto if p.id == self.pg.id else self.conto.altri.setdefault(p.id, Caccia())


# ---------------------------------------------------------------- lo scontro si prepara come al tavolo

def _incontra(db: Session, user: User, pg: Character, chi: list[tuple[Creatura, int]], conto: Caccia, *, rarita: str | None = None,
              abilita_id: int | None = None, con: Compagnia | None = None, pet: list[CreaturaIstanza] = ()) -> _Lotta:
    """Nascono le prede `chi` (per prima quella cercata), e tutti entrano nello stato del motore. `rarita` = quella della prima,
    se non è quella della sua specie. I `pet` li chiama il PG quando tocca a lui."""
    con = con or Compagnia()
    nasce, nati = creature.fabbrica(db, user.id)
    righe = []
    for n, (c, livello) in enumerate(chi):
        riga = creature.riga_incontro(db, {"creatura_id": c.voce_id, "level": livello, "rarity": rarita if n == 0 else None, "count": 1})
        riga["rarity"], riga["size"] = riga.get("rarity") or rules.rarita_chiavi()[0], riga.get("size") or "Normale"
        righe.append(riga)
    cbs = PM.creature_da_righe(righe, "routine", esemplare=nasce)
    prede = {cb["id"]: creature.esemplare(db, i) for cb, i in zip(cbs, nati, strict=True)}
    if rarita is not None:
        prede[cbs[0]["id"]].rarita_id = db.scalar(select(Rarita.voce_id).where(Rarita.chiave == rarita))
        db.flush()
    nomi = Counter(cb["nome"] for cb in cbs)
    lettere: Counter = Counter()
    for cb in cbs:  # due della stessa specie si distinguono, come nelle righe di un incontro
        nome = cb["nome"]
        if nomi[nome] > 1:
            cb["nome"], lettere[nome] = f"{nome} {chr(65 + lettere[nome] % 26)}", lettere[nome] + 1
    amici = {PM.cid_di(p): p for p in (pg, *(p for p, _ in con.compagni))}
    state = E.new_state([*(PM.carica(db, p, cid=k)[0] for k, p in amici.items()), *cbs], risorse.codici(db), status.per_scontro(db))
    caricati = PM.caricati_di(db, state)
    for x in caricati:
        PM.rileggi(db, state, x)
    E.start(state, CASO)
    state.pop("combinazioni", None)  # una combinazione si propone al tavolo, non in una routine
    scelte = {PM.cid_di(p): a for p, a in ((pg, abilita_id), *con.compagni) if isinstance(p, Character)}
    l = _Lotta(db, user, pg, con, state, caricati, amici, prede, scelte, [e for e in pet if e.viva], conto)
    mosse = creature.mosse_di(db, {e.creatura_id for e in prede.values()})
    l.priorita.update({k: mosse.get(e.creatura_id, {}) for k, e in prede.items()})
    return l


def _chiama_i_pet(l: _Lotta) -> None:
    """**Il PG chiama il pet che viene dopo** (D375, D711), con l'azione bonus, finché in campo ce ne stanno."""
    if not l.pet or not l.in_piedi(l.io):
        return
    limite = famigli.in_campo(famigli._ri(l.pg))
    for e in l.pet:
        cid = f"{famigli.PREFISSO_PET}{e.id}"
        if cid in l.amici:
            continue
        if sum(l.in_piedi(k) for k, p in l.amici.items() if isinstance(p, CreaturaIstanza)) >= limite:
            return
        cb, c = PM.carica(l.db, e, cid=cid, lato=l.cb(l.io)["lato"], tab=l.state.get("catalogo_status"))
        if not cb.get("vivo", True):
            continue
        cb["creatura_id"] = e.id
        try:
            E.chiama_pet(l.state, l.io, cb)
        except E.EngineError:  # non ha più l'azione bonus: al prossimo turno
            return
        PM.foto_tabelle(l.db, l.state, c)
        l.caricati.append(c)
        l.amici[cid] = e
        l.priorita[cid] = creature.mosse_esemplare(l.db, e)


# ---------------------------------------------------------------- un turno

def _paradigma(l: _Lotta, cb: dict, ab: dict) -> tuple:
    """L'istanza e il paradigma di un'abilità del catalogo, una volta per scontro; (None, None) per l'attacco base e gli oggetti."""
    k = E.kid(ab)
    if (cb["id"], k) not in l.paradigmi:
        l.paradigmi[cb["id"], k] = G.paradigma(l.db, SI.portatore(l.db, status.portatore_di(cb)), cb, k, [])
    return l.paradigmi[cb["id"], k]


def _pronta(l: _Lotta, cb: dict, ab: dict) -> bool:
    """Adesso la può usare: non è passiva, è pronta, la può pagare; di un oggetto ce n'è ancora, con una carica."""
    iid = oggetti.istanza_di_chiave(E.kid(ab))
    if iid is not None:
        try:
            if oggetti.istanza(l.db, iid) is None:
                return False
            oggetti.puo_usare(l.db, iid)
        except oggetti.OggettoNonValido:
            return False
    return E.can_use(l.state, cb, ab, E.mech_of(ab), False, False) is None


def _di_base(ab: dict) -> bool:
    """L'attacco base, o quello dell'arma che ha in mano (D165)."""
    return bool(ab.get("base")) or (oggetti.istanza_di_chiave(E.kid(ab)) is not None
                                    and E.mech_of(ab).tipo == oggetti.CON_ATTACCO)


def _quota(cb: dict) -> float:
    return rules.num(cb["hp"]) / max(1.0, rules.num(cb["hp_max"]))


def _su_chi(l: _Lotta, cb: dict, ab: dict) -> list[str]:
    """**I bersagli** fra quelli che il motore ammette (`engine.bersagli_possibili`), per ogni effetto che ne sceglie: dei nemici
    quello a cui resta meno vita, degli alleati chi è messo peggio; tanti quanti l'effetto ne raggiunge."""
    out: list[str] = []
    for eff in E.mech_of(ab).effetti:
        b = eff.bersaglio
        if b.lato == "se":
            continue
        possibili = E.bersagli_possibili(l.state, cb, eff)
        if b.lato == "qualsiasi" or E.ostile(cb, eff):
            possibili = sorted((x for x in possibili if x["lato"] != cb["lato"]), key=lambda x: rules.num(x["hp"]))
        else:
            possibili = sorted(possibili, key=_quota)
        quanti = 1 if b.forma == "singolo" else b.n if b.n > 1 else len(possibili)
        out += [x["id"] for x in possibili[:quanti] if x["id"] not in out]
    return out


def _azione(l: _Lotta, cb: dict, su: list[str], ab: dict) -> dict:
    _, par = _paradigma(l, cb, ab)
    return {"attore": cb["id"], "abilita": E.kid(ab), "bersagli": su, **({"uso": par["_uso"]} if par else {})}


def _attesa(l: _Lotta, cb: dict, su: list[str], ab: dict) -> dict[str, float]:
    """Quanta vita toglierebbe a ogni nemico fra `su`, per la stima; vuoto se non si può usare."""
    try:
        az = _azione(l, cb, su, ab)
        p = E.preview(l.state, az)
        atteso = E.atteso(l.state, az, p["richieste"])
    except (E.EngineError, G.GestoNonValido):
        return {}
    return {k: atteso.get(k, {}).get("danno", 0.0) * p["colpire"].get(k, 100.0) / 100 for k in su if l.cb(k)["lato"] != cb["lato"]}


def _di_una_preda(l: _Lotta, cb: dict, ab: dict, su: list[str]) -> list[str]:
    """Una preda colpisce chi, per la stima, perde la parte più grande della vita che gli resta."""
    if len(su) != 1 or l.cb(su[0])["lato"] == cb["lato"]:
        return su
    eff = next(e for e in E.mech_of(ab).effetti if e.bersaglio.lato != "se")
    nemici = [x for x in E.bersagli_possibili(l.state, cb, eff) if x["lato"] != cb["lato"]]
    if len(nemici) < 2:
        return su
    parte = lambda x: _attesa(l, cb, [x["id"]], ab).get(x["id"], -1.0) / max(1.0, rules.num(x["hp"]))  # noqa: E731
    return [max(nemici, key=parte)["id"]]


def _serve(l: _Lotta, cb: dict, ab: dict) -> bool:
    """Chi sceglie da sé non spreca una mossa: ha un bersaglio, e se cura soltanto c'è qualcuno da curare."""
    effetti = E.mech_of(ab).effetti
    if any(e.bersaglio.lato != "se" and not E.bersagli_possibili(l.state, cb, e) for e in effetti):
        return False
    if not effetti or any(e.azione.op != "cura" for e in effetti):
        return True
    return any(_quota(x) < 1 for e in effetti for x in E.bersagli_possibili(l.state, cb, e))


def _usa(l: _Lotta, cb: dict, su: list[str], ab: dict) -> bool:
    """Usa l'abilità, con i dadi del server; falso se all'ultimo non si può. L'uso di un'abilità di chi sta con il PG si conta
    (D66); quello di un PG entra nel suo progresso."""
    nomi = [l.cb(k)["nome"] for k in su]
    try:
        r, par = _paradigma(l, cb, ab)
        res = E.act(l.state, _azione(l, cb, su, ab), CASO, reactions=False)
    except (E.EngineError, G.GestoNonValido):
        return False
    iid = oggetti.istanza_di_chiave(E.kid(ab))
    if iid is not None:
        oggetti.consuma(l.db, iid, autore_id=l.user.id)
    if cb["id"] in l.amici and par is not None:
        u = USO.registra(l.db, r, par, turno=int(l.state.get("round") or 1), bersagli=[{"nome": n} for n in nomi],
                         esito=" ".join(E.testi(res.get("eventi") or [], False)), usata_da=l.user.id,
                         backlash=E.backlash_di(res, cb["id"]))
        if cb["id"] in l.pgs:
            l.conto_di(l.pgs[cb["id"]]).usi[u.istanza_id] += 1
    return True


def _turno(l: _Lotta, cb: dict) -> None:
    """Chi ha il turno agisce una volta."""
    mosse = [a for a in cb.get("abilita") or [] if not _di_base(a) and oggetti.istanza_di_chiave(E.kid(a)) is None]
    if cb["id"] in l.scelte:
        abilita_id, pg = l.scelte[cb["id"]], l.amici[cb["id"]]
        scelte = [a for a in mosse if a.get("abilita_id") == abilita_id and abilita_id is not None][:1]
        if abilita_id is not None and not scelte:
            l.conto.avvisa(f"{pg.name} non può usare «{catalogo.nome(l.db, abilita_id) or 'l’abilità'}» in combattimento: "
                           "attacca e basta")
        scelte = [a for a in scelte if _pronta(l, cb, a)]
    else:
        pronte = [a for a in mosse if _pronta(l, cb, a) and _serve(l, cb, a)]
        peso = lambda a: l.priorita.get(cb["id"], {}).get(a.get("abilita_id"), 0)  # noqa: E731
        su = max(map(peso, pronte), default=0)
        scelte = [a for a in pronte if peso(a) == su]
        if len(scelte) > 1:
            scelte.sort(key=lambda a: -sum(_attesa(l, cb, _su_chi(l, cb, a), a).values()))
    for ab in [*scelte, *(a for a in cb.get("abilita") or [] if _di_base(a) and _pronta(l, cb, a))]:
        su = _su_chi(l, cb, ab)
        if _usa(l, cb, _di_una_preda(l, cb, ab, su) if cb["id"] in l.prede else su, ab):
            return


def _scappa(l: _Lotta, cid: str) -> bool:
    soglia, cb = l.prede[cid].creatura.fugge_sotto_pct, l.cb(cid)
    return bool(soglia) and not E.has(cb, "salta_turno") and rules.num(cb["hp"]) * 100 < rules.num(cb["hp_max"]) * soglia


def _finito(l: _Lotta) -> bool:
    """Una delle due parti non ha più nessuno in piedi. Se cade il PG, chi è con lui finisce lo scontro (D711)."""
    return not any(map(l.in_piedi, l.amici)) or not any(map(l.in_piedi, l.prede))


def _risorse(l: _Lotta, nomi: dict[int, str]) -> dict[int, dict]:
    att, top = PM.valori_cb(l.state, l.cb(l.io))
    return {k: {"value": v, "max": top.get(k), "name": nomi.get(k, "")} for k, v in att.items()}


def _vita_in_campo(l: _Lotta, e: CreaturaIstanza) -> tuple[float, float] | None:
    cid = f"{famigli.PREFISSO_PET}{e.id}"
    if cid not in l.amici:
        return vita_di(e)
    cb = l.cb(cid)
    return (rules.num(cb["hp"]) if cb.get("vivo", True) else 0.0), rules.num(cb["hp_max"])


def _combatti(l: _Lotta, sotto: Sotto) -> dict | None:
    """I turni, uno dopo l'altro, finché una parte resta sola. Ritorna la condizione di stop che l'ha interrotto, se c'è: allora
    si continua al tavolo. Chi scappa si segna in `finali`."""
    nomi = {d["id"]: d["name"] for d in risorse.definizioni(l.db)}
    massimo = regole.valore(l.db, "caccia_round_max")
    while not _finito(l):
        cb = E.current(l.state)
        cid = cb["id"]
        fugge = cid in l.prede and _scappa(l, cid)
        if cid == l.io:
            _chiama_i_pet(l)
        if not fugge:
            prima, _ = PM.valori_cb(l.state, cb) if cid in l.pgs else ({}, {})
            _turno(l, cb)
            if cid in l.pgs:
                dopo, _ = PM.valori_cb(l.state, cb)
                for k, v in dopo.items():
                    l.conto_di(l.pgs[cid]).spese[k] += max(0.0, prima.get(k, v) - v)
        if _finito(l):
            break
        E.next_turn(l.state, CASO)
        l.state.pop("combinazioni", None)
        if fugge and l.in_piedi(cid):
            E.esce(l.state, cid)
            l.finali[cid] = FUGGITA
        if _finito(l):
            break
        if int(l.state["round"]) > massimo:
            for k in filter(l.in_piedi, list(l.prede)):
                E.esce(l.state, k)
                l.finali[k] = FUGGITA
            break
        if l.in_piedi(l.io) and not E.has(l.cb(l.io), TRATTIENE):
            fermo = sotto(_risorse(l, nomi)) or l.con.fermano_i_pet(lambda e: _vita_in_campo(l, e))
            if fermo is not None:
                return fermo
    return None


# ---------------------------------------------------------------- com'è finita

def _salva(l: _Lotta, *, resta: bool) -> None:
    """Riporta sulle tabelle ciò che lo scontro ha cambiato, e fa passare a chi c'era il tempo dei turni. `resta` = lo scontro
    continua al tavolo: gli status che valgono solo fra i combattenti non finiscono."""
    round_ = int(l.state.get("round") or 1)
    if not resta:  # chi è venuto a caccia insieme resta insieme (D126)
        E.fine_scontro(l.state, lambda c, st: c["id"] in l.amici and (E.origine_cb(l.state, st) or {}).get("id") in l.amici)
    PM.salva(l.db, l.state, l.caricati if resta else [c for c in l.caricati if c.cid in l.amici], utente=l.user.id)
    secondi = (round_ - 1 if resta else round_) * rules.turno_secondi()
    if secondi:
        for p in l.amici.values():
            oggetti.passa_cariche(l.db, p, secondi)
        fermi = presenti.fermi(l.db)
        pgs = [p for p in l.pgs.values() if p.id not in fermi]
        for p in pgs:
            tempo.vissuto_altrove(l.db, p, secondi)
        presenti.avanza(l.db, pgs, secondi)
        ora = presenti.presente(l.db, l.pg)
        for p in l.con.al_seguito:
            tempo.vissuto_altrove(l.db, p, secondi, accanto=ora)
        tempo.leggi_al(l.db, ora)
        presenti.controlla_scarto(l.db)
    l.conto.vissuti += secondi


def _nome(prede: list[CreaturaIstanza]) -> str:
    """«Goblin di livello 5», «Goblin di livello 5 e altre 2»."""
    base = f"{creature.nome_di(prede[0])} di livello {prede[0].livello}"
    n = len(prede) - 1
    return base + (f" e {'un’altra' if n == 1 else f'altre {n}'}" if n else "")


def _exp(l: _Lotta, cid: str, finale: str, quante: int) -> dict[int, float]:
    """L'EXP di `quante` prede uguali a `cid`, per ogni PG che ha partecipato: intera o divisa come dice il party (D711)."""
    pgs, e = list(l.pgs.values()), l.prede[cid]
    if finale != VINTA:
        return {p.id: 0.0 for p in pgs}
    righe = RIC.righe_exp(l.db, pgs, [{"nome": creature.nome_di(e), "livello": e.livello, "rarita": l.cb(cid).get("rarita"),
                                       "inerme": False, "esito": "abbattuto"}] * quante, l.con.modo)
    for p, x in zip(pgs, righe, strict=True):
        if x["pct"]:
            RIC.dai_exp(l.db, p, x["pct"], None)
    return {x["pg_id"]: float(x["pct"]) for x in righe}


def _bottino(l: _Lotta, e: CreaturaIstanza) -> None:
    causa = registro.Causa("ricompensa", autore_id=l.user.id)  # D609
    for o in oggetti.di(l.db, e):
        try:
            oggetti.sposta(l.db, o["id"], l.pg, causa=causa)
            l.conto.bottino[o["oggetto_id"]] += o["quantita"]
        except oggetti.OggettoNonValido as x:
            l.conto.avvisa(f"«{o['nome']}» resta a terra: {x}")


def _apri(l: _Lotta, t: TerrenoCaccia) -> Scontro:
    """**Lo scontro passa al tavolo com'è** (D706): vita, status e ricariche di tutti. Se al tavolo ce n'è già uno,
    aspetta che finisca (`scontri/{id}/riprendi`)."""
    viste.segna(l.db, l.state)  # D588
    chi = ", ".join(PT.volto(p).name for p in l.amici.values() if not isinstance(p, CreaturaIstanza))
    s = Scontro(name=f"{chi} contro {_nome(list(l.prede.values()))} ({t.nome})"[:120], state=rules.tidy(l.state), history=[],
                active=incontri.scontro_attivo(l.db) is None, created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                sessione_id=sessioni.id_di(l.db, sessioni.corrente(l.db)), ora_inizio=presenti.presente(l.db, l.pg))
    l.db.add(s)
    l.db.flush()
    incontrati.nello_scontro(l.db, [c.portatore for c in l.caricati])  # D586
    creature.entra_in_scontro(l.db, [e.id for e in l.prede.values()], s.id)
    return s


def _finisci(l: _Lotta, t: TerrenoCaccia, *, al_tavolo: bool) -> None:
    in_piedi = {k for k in l.amici if l.in_piedi(k)}
    a_terra = [p for k, p in l.amici.items() if k not in in_piedi and not isinstance(p, CreaturaIstanza)]
    finali = {k: l.finali.get(k) or (AL_TAVOLO if al_tavolo else PERSA if l.in_piedi(k) else VINTA) for k in l.prede}
    _salva(l, resta=al_tavolo)
    uguali: dict[tuple, list[str]] = {}
    for cid, finale in finali.items():
        e = l.prede[cid]
        uguali.setdefault((e.creatura_id, e.livello, e.rarita_id or e.creatura.rarita_id, finale), []).append(cid)
    for chi, cids in uguali.items():
        for pid, exp in _exp(l, cids[0], chi[3], len(cids)).items():
            l.conto_di(l.db.get(Character, pid)).segna(chi, len(cids), exp)
    for cid, finale in finali.items():
        e = l.prede[cid]
        if finale == VINTA:
            T.segna_vinta(l.db, l.pg, t.riga(e.creatura_id))
            if in_piedi:
                _bottino(l, e)
    if al_tavolo:
        l.conto.scontro = _apri(l, t)
        return
    contro = _nome([e for k, e in l.prede.items() if finali[k] == PERSA] or list(l.prede.values()))
    for p in a_terra:
        testo = f"{PT.volto(p).name} resta a terra contro {contro}, in «{t.nome}»"
        caduta = {"status_id": None, "oggetto_id": None, "testo": testo, "per_il_master": testo}
        if p is l.pg:
            l.conto.caduta = caduta
        else:  # un compagno a terra ferma la routine (D711)
            if isinstance(p, Character):
                l.conto_di(p).caduta = caduta
            l.conto.fermata = l.conto.fermata or {"testo": f"{PT.volto(p).name} è a terra"}
    for e in l.prede.values():
        l.db.delete(e)  # nate per questo scontro: restano nell'esito, non fra gli esemplari
    l.db.flush()


def in_sospeso(db: Session, p: Character | Npc) -> Scontro | None:
    """Lo scontro di `p` che aspetta di essere giocato, o che si sta giocando: finché c'è un PG non salta avanti nel tempo."""
    for s in db.scalars(select(Scontro).where(Scontro.closed_at.is_(None)).order_by(Scontro.id)):
        if SI.in_scontro(s.state, p) is not None:
            return s
    return None


# ---------------------------------------------------------------- il passo

def vivi_passo(db: Session, user: User, pg: Character, p: RoutinePasso, restano: int, *, sotto: Sotto,
               passa: Callable[[int], tuple[int, dict | None, dict | None]], con: Compagnia | None = None) -> Caccia | None:
    """**Un passo con una preda.** Senza durata: un incontro solo. Con una durata: incontri finché, cercandone un altro, ci si sta
    ancora dentro. `passa` fa vivere al PG, e a chi è con lui (`con`), il tempo in cui cerca. None: il passo non entra nel tempo
    che resta. Uno scontro cominciato si finisce, anche se va oltre di qualche turno."""
    conto, con = Caccia(), con or Compagnia()
    t = db.get(TerrenoCaccia, p.terreno_id)
    riga = t.riga(p.specie_id) if t is not None else None
    nome = catalogo.nome(db, p.specie_id) or "la preda"
    quanto = int(p.durata_s or (riga.ogni_s if riga is not None else 0))
    if quanto > restano:
        return None
    per_id = {e.id: e for e in con.pet}
    pet = [per_id[x.esemplare_id] for x in p.pet if x.esemplare_id in per_id]

    def cerca(secondi: int) -> bool:
        if secondi > 0:
            v, conto.fermata, conto.caduta = passa(secondi)
            conto.vissuti += v
        return conto.fermata is None and conto.caduta is None
    if riga is None:
        conto.avvisa(f"In «{t.nome}» «{nome}» non si trova più")
    elif quanto < riga.ogni_s:
        conto.avvisa(f"In «{t.nome}» {pg.name} non incontra nessuno: per trovare «{nome}» serve più tempo")
    while riga is not None and riga.ogni_s <= quanto - conto.vissuti and pg.id not in presenti.fermi(db):
        if not cerca(riga.ogni_s):
            return conto
        chi = T.branco(db, t, p.specie_id, CASO)
        migliore = None
        if CASO.random() * 100 < T.probabilita_migliore(db, pg, riga):
            scala = rules.rarita_chiavi()
            i = rules.rarita_grado(creature.rarita_della_specie(*chi[0]) or scala[0])  # il grado conta da 1: è già la successiva
            migliore = scala[i] if i < len(scala) else None
        l = _incontra(db, user, pg, chi, conto, rarita=migliore, abilita_id=p.abilita_id, con=con, pet=pet)
        if migliore is not None:
            T.azzera(db, pg, riga)
        else:
            conto.fermata = _combatti(l, sotto)
        _finisci(l, t, al_tavolo=migliore is not None or conto.fermata is not None)
        if conto.scontro is None and conto.caduta is None and not SI.con_flag_addosso(db, pg, TRATTIENE):
            conto.fermata = conto.fermata or con.fermano_i_pet()
        if conto.scontro is not None or conto.caduta is not None or conto.fermata is not None or p.durata_s is None:
            return conto
    cerca(quanto - conto.vissuti if p.durata_s is not None else 0)
    return conto
