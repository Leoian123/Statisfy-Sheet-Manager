"""**Le prede delle routine** (D706, D707; D706-T; revisione 0172): il combattimento che una routine risolve da sola.

Un passo con una preda la cerca nel suo terreno di caccia (`terreni`), che dice il livello e ogni quanto se ne trova una; poi il
PG ci combatte **con lo stesso motore dello scontro al tavolo** (`engine`, D224): lo stato si costruisce come lo apre il
tavolo, e i dadi li tira il server. Perciò uno scontro interrotto si può aprire al tavolo com'era.

- **Il PG** usa l'abilità del passo; se non è pronta o non la può pagare, l'attacco base.
- **La preda** usa la mossa con la priorità più alta (`creature.mosse_di`) fra quelle pronte che può pagare; a parità, quella
  che per la stima toglie più vita; se nessuna è pronta, l'attacco base. Se la specie dice sotto quanta vita scappa, al suo
  turno se ne va: niente EXP e niente bottino (D506).
- **Chi vince** prende l'EXP (`ricompense.righe_exp`, con il suo Bonus EXP) e ciò che la preda portava.
- **Lo scontro si gioca al tavolo** se una condizione di stop scatta a metà, o se appare una preda migliore: una rarità in
  più, tanto più probabile quante più ne ha già vinte lì (`terreni.probabilita_migliore`).
- Dopo `caccia_round_max` round senza un vincitore la preda se ne va, come se fuggisse.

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

from . import catalogo, creature, incontrati, incontri, oggetti, presenti, registro, regole, risorse, rules, sessioni, status, tempo, viste
from . import engine as E
from . import gesto as G
from . import portatore_motore as PM
from . import ricompense as RIC
from . import status_istanze as SI
from . import terreni as T
from . import uso as USO
from .models import Character, Creatura, CreaturaIstanza, Rarita, RoutinePasso, Scontro, TerrenoCaccia, User

CASO: random.Random = random.SystemRandom()  # i dadi del server; una prova lo sostituisce con un `Random` col suo seme
VINTA, FUGGITA, PERSA, AL_TAVOLO = "vinta", "fuggita", "persa", "al_tavolo"
TRATTIENE = "trattiene"  # D703: il flag dello status che non lascia smettere

Sotto = Callable[[dict[int, dict]], dict | None]  # le risorse del PG -> la condizione di stop che scatta


@dataclass
class Caccia:
    """Com'è andato un passo con una preda. `prede` = {(specie, livello, rarità, finale): [quante, EXP]}."""
    vissuti: int = 0
    fermata: dict | None = None
    caduta: dict | None = None
    scontro: Scontro | None = None
    prede: dict[tuple, list] = field(default_factory=dict)
    bottino: Counter = field(default_factory=Counter)
    usi: Counter = field(default_factory=Counter)
    spese: Counter = field(default_factory=Counter)
    avvisi: list[str] = field(default_factory=list)

    def avvisa(self, testo: str) -> None:
        if testo not in self.avvisi:
            self.avvisi.append(testo)


@dataclass
class _Lotta:
    """Uno scontro in corso: chi, contro chi, lo stato del motore e che cosa il PG ha usato."""
    db: Session
    user: User
    pg: Character
    preda: CreaturaIstanza
    state: dict
    caricati: list[PM.Caricato]
    io: str
    lei: str
    mosse: dict[int, int]
    conto: Caccia
    paradigmi: dict[str, tuple] = field(default_factory=dict)

    def cb(self, cid: str) -> dict:
        return self.state["combattenti"][cid]


# ---------------------------------------------------------------- lo scontro si prepara come al tavolo

def _incontra(db: Session, user: User, pg: Character, c: Creatura, livello: int, rarita: str | None, conto: Caccia) -> _Lotta:
    """Nasce la preda, e i due entrano nello stato del motore. `rarita` = la sua, se non è quella della specie."""
    riga = creature.riga_incontro(db, {"creatura_id": c.voce_id, "level": livello, "rarity": rarita, "count": 1})
    riga["rarity"], riga["size"] = riga.get("rarity") or rules.rarita_chiavi()[0], riga.get("size") or "Normale"
    nasce, nati = creature.fabbrica(db, user.id)
    cbs = PM.creature_da_righe([riga], "routine", esemplare=nasce)
    preda = creature.esemplare(db, nati[0])
    if rarita is not None:
        preda.rarita_id = db.scalar(select(Rarita.voce_id).where(Rarita.chiave == rarita))
        db.flush()
    io = PM.cid_di(pg)
    me, _ = PM.carica(db, pg, cid=io)
    state = E.new_state([me, *cbs], risorse.codici(db), status.per_scontro(db))
    caricati = PM.caricati_di(db, state)
    for x in caricati:
        PM.rileggi(db, state, x)
    E.start(state, CASO)
    state.pop("combinazioni", None)  # una combinazione si propone al tavolo, non in una routine
    return _Lotta(db, user, pg, preda, state, caricati, io, cbs[0]["id"], creature.mosse_di(db, [c.voce_id]).get(c.voce_id, {}),
                  conto)


# ---------------------------------------------------------------- un turno

def _paradigma(l: _Lotta, cb: dict, ab: dict) -> tuple:
    """L'istanza e il paradigma di un'abilità del catalogo, una volta per scontro; (None, None) per l'attacco base e gli oggetti."""
    k = E.kid(ab)
    if k not in l.paradigmi:
        l.paradigmi[k] = G.paradigma(l.db, SI.portatore(l.db, status.portatore_di(cb)), cb, k, [])
    return l.paradigmi[k]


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


def _azione(l: _Lotta, cb: dict, altro: str, ab: dict) -> dict:
    lato = G._lato_abilita(ab)
    su = [altro] if lato in ("nemico", "qualsiasi") else [] if lato == "se" else [cb["id"]]
    _, par = _paradigma(l, cb, ab)
    return {"attore": cb["id"], "abilita": E.kid(ab), "bersagli": su, **({"uso": par["_uso"]} if par else {})}


def _attesa(l: _Lotta, cb: dict, altro: str, ab: dict) -> float:
    """Quanta vita toglierebbe a `altro`, per la stima."""
    try:
        az = _azione(l, cb, altro, ab)
        p = E.preview(l.state, az)
        danno = E.atteso(l.state, az, p["richieste"]).get(altro, {}).get("danno", 0.0)
    except (E.EngineError, G.GestoNonValido):
        return -1.0
    return danno * p["colpire"].get(altro, 100.0) / 100


def _usa(l: _Lotta, cb: dict, altro: str, ab: dict) -> bool:
    """Usa l'abilità, con i dadi del server; falso se all'ultimo non si può. L'uso di un'abilità del PG si conta (D66)."""
    try:
        r, par = _paradigma(l, cb, ab)
        res = E.act(l.state, _azione(l, cb, altro, ab), CASO, reactions=False)
    except (E.EngineError, G.GestoNonValido):
        return False
    iid = oggetti.istanza_di_chiave(E.kid(ab))
    if iid is not None:
        oggetti.consuma(l.db, iid, autore_id=l.user.id)
    if cb["id"] == l.io and par is not None:
        u = USO.registra(l.db, r, par, turno=int(l.state.get("round") or 1), bersagli=[{"nome": l.cb(l.lei)["nome"]}],
                         esito=" ".join(E.testi(res.get("eventi") or [], False)), usata_da=l.user.id,
                         backlash=E.backlash_di(res, l.io))
        l.conto.usi[u.istanza_id] += 1
    return True


def _turno(l: _Lotta, cb: dict, abilita_id: int | None) -> None:
    """Chi ha il turno agisce una volta."""
    altro = l.lei if cb["lato"] == "alleati" else l.io
    mosse = [a for a in cb.get("abilita") or [] if not _di_base(a) and oggetti.istanza_di_chiave(E.kid(a)) is None]
    if cb["id"] == l.io:
        scelte = [a for a in mosse if a.get("abilita_id") == abilita_id and abilita_id is not None][:1]
        if abilita_id is not None and not scelte:
            l.conto.avvisa(f"{l.pg.name} non può usare «{catalogo.nome(l.db, abilita_id) or 'l’abilità'}» in combattimento: "
                           "attacca e basta")
        scelte = [a for a in scelte if _pronta(l, cb, a)]
    else:
        pronte = [a for a in mosse if _pronta(l, cb, a)]
        peso = lambda a: l.mosse.get(a.get("abilita_id"), 0) if cb["id"] == l.lei else 0  # noqa: E731
        su = max(map(peso, pronte), default=0)
        scelte = [a for a in pronte if peso(a) == su]
        if len(scelte) > 1:
            scelte.sort(key=lambda a: -_attesa(l, cb, altro, a))
    for ab in [*scelte, *(a for a in cb.get("abilita") or [] if _di_base(a) and _pronta(l, cb, a))]:
        if _usa(l, cb, altro, ab):
            return


def _scappa(l: _Lotta) -> bool:
    soglia, cb = l.preda.creatura.fugge_sotto_pct, l.cb(l.lei)
    return bool(soglia) and not E.has(cb, "salta_turno") and rules.num(cb["hp"]) * 100 < rules.num(cb["hp_max"]) * soglia


def _finito(l: _Lotta) -> str | None:
    if not l.cb(l.io).get("vivo", True):
        return PERSA
    return VINTA if not l.cb(l.lei).get("vivo", True) else None


def _risorse(l: _Lotta, nomi: dict[int, str]) -> dict[int, dict]:
    att, top = PM.valori_cb(l.state, l.cb(l.io))
    return {k: {"value": v, "max": top.get(k), "name": nomi.get(k, "")} for k, v in att.items()}


def _combatti(l: _Lotta, abilita_id: int | None, sotto: Sotto) -> tuple[str, dict | None]:
    """I turni, uno dopo l'altro: (com'è finita, la condizione di stop che l'ha interrotta)."""
    nomi = {d["id"]: d["name"] for d in risorse.definizioni(l.db)}
    massimo = regole.valore(l.db, "caccia_round_max")
    while (fine := _finito(l)) is None:
        cb = E.current(l.state)
        if cb["id"] == l.lei and _scappa(l):
            E.esce(l.state, l.lei)
            return FUGGITA, None
        prima, _ = PM.valori_cb(l.state, l.cb(l.io))
        _turno(l, cb, abilita_id)
        if cb["id"] == l.io:
            dopo, _ = PM.valori_cb(l.state, l.cb(l.io))
            for k, v in dopo.items():
                l.conto.spese[k] += max(0.0, prima.get(k, v) - v)
        if _finito(l) is not None:
            continue
        E.next_turn(l.state, CASO)
        l.state.pop("combinazioni", None)
        if _finito(l) is not None:
            continue
        if int(l.state["round"]) > massimo:
            E.esce(l.state, l.lei)
            return FUGGITA, None
        fermo = None if E.has(l.cb(l.io), TRATTIENE) else sotto(_risorse(l, nomi))
        if fermo is not None:
            return AL_TAVOLO, fermo
    return fine, None


# ---------------------------------------------------------------- com'è finita

def _salva(l: _Lotta, *, resta: bool) -> None:
    """Riporta sulle tabelle ciò che lo scontro ha cambiato, e fa passare al PG il tempo dei turni. `resta` = lo scontro
    continua al tavolo: gli status che valgono solo fra i due non finiscono."""
    round_ = int(l.state.get("round") or 1)
    if not resta:
        E.fine_scontro(l.state)
    PM.salva(l.db, l.state, l.caricati if resta else [c for c in l.caricati if c.cid == l.io], utente=l.user.id)
    secondi = (round_ - 1 if resta else round_) * rules.turno_secondi()
    if secondi:
        oggetti.passa_cariche(l.db, l.pg, secondi)
        if l.pg.id not in presenti.fermi(l.db):
            tempo.vissuto_altrove(l.db, l.pg, secondi)
            presenti.avanza(l.db, [l.pg], secondi)
            presenti.controlla_scarto(l.db)
    l.conto.vissuti += secondi


def _nome(l: _Lotta) -> str:
    return f"{creature.nome_di(l.preda)} di livello {l.preda.livello}"


def _premi(l: _Lotta) -> float:
    """L'EXP e ciò che la preda portava. Ritorna l'EXP presa."""
    liv, rar = l.preda.livello, l.cb(l.lei).get("rarita")
    (x,) = RIC.righe_exp(l.db, [l.pg], [{"nome": creature.nome_di(l.preda), "livello": liv, "rarita": rar, "inerme": False,
                                         "esito": "abbattuto"}], "intera")
    if x["pct"]:
        RIC.dai_exp(l.db, l.pg, x["pct"], None)
    causa = registro.Causa("ricompensa", autore_id=l.user.id)  # D609
    for o in oggetti.di(l.db, l.preda):
        try:
            oggetti.sposta(l.db, o["id"], l.pg, causa=causa)
            l.conto.bottino[o["oggetto_id"]] += o["quantita"]
        except oggetti.OggettoNonValido as e:
            l.conto.avvisa(f"«{o['nome']}» resta a terra: {e}")
    return float(x["pct"])


def _apri(l: _Lotta, t: TerrenoCaccia) -> Scontro:
    """**Lo scontro passa al tavolo com'è** (D706): vita, status e ricariche di tutti e due. Se al tavolo ce n'è già uno,
    aspetta che finisca (`scontri/{id}/riprendi`)."""
    viste.segna(l.db, l.state)  # D588
    s = Scontro(name=f"{l.pg.name} contro {_nome(l)} ({t.nome})"[:120], state=rules.tidy(l.state), history=[],
                active=incontri.scontro_attivo(l.db) is None, created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                sessione_id=sessioni.id_di(l.db, sessioni.corrente(l.db)), ora_inizio=presenti.presente(l.db, l.pg))
    l.db.add(s)
    l.db.flush()
    incontrati.nello_scontro(l.db, [c.portatore for c in l.caricati])  # D586
    creature.entra_in_scontro(l.db, [l.preda.id], s.id)
    return s


def _finisci(l: _Lotta, t: TerrenoCaccia, riga, finale: str) -> None:
    exp = 0.0
    chi = (l.preda.creatura_id, l.preda.livello, l.preda.rarita_id or l.preda.creatura.rarita_id, finale)
    _salva(l, resta=finale == AL_TAVOLO)
    if finale == AL_TAVOLO:
        l.conto.scontro = _apri(l, t)
    else:
        if finale == VINTA:
            exp = _premi(l)
            T.segna_vinta(l.db, l.pg, riga)
        elif finale == PERSA:
            testo = f"{l.pg.name} resta a terra contro {_nome(l)}, in «{t.nome}»"
            l.conto.caduta = {"status_id": None, "oggetto_id": None, "testo": testo, "per_il_master": testo}
        l.db.delete(l.preda)  # nata per questo scontro: resta nell'esito, non fra gli esemplari
        l.db.flush()
    n = l.conto.prede.setdefault(chi, [0, 0.0])
    n[0] += 1
    n[1] += exp


def in_sospeso(db: Session, pg: Character) -> Scontro | None:
    """Lo scontro del PG che aspetta di essere giocato, o che si sta giocando: finché c'è non salta avanti nel tempo."""
    for s in db.scalars(select(Scontro).where(Scontro.closed_at.is_(None)).order_by(Scontro.id)):
        if SI.in_scontro(s.state, pg) is not None:
            return s
    return None


# ---------------------------------------------------------------- il passo

def vivi_passo(db: Session, user: User, pg: Character, p: RoutinePasso, restano: int, *, sotto: Sotto,
               passa: Callable[[int], tuple[int, dict | None, dict | None]]) -> Caccia | None:
    """**Un passo con una preda.** Senza durata: una preda sola. Con una durata: prede finché, cercandone un'altra, ci si sta
    ancora dentro. `passa` fa vivere al PG il tempo in cui cerca. None: il passo non entra nel tempo che resta. Uno scontro
    cominciato si finisce, anche se va oltre di qualche turno."""
    conto = Caccia()
    t = db.get(TerrenoCaccia, p.terreno_id)
    riga = t.riga(p.specie_id) if t is not None else None
    nome = catalogo.nome(db, p.specie_id) or "la preda"
    quanto = int(p.durata_s or (riga.ogni_s if riga is not None else 0))
    if quanto > restano:
        return None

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
        c = db.get(Creatura, p.specie_id)
        livello = CASO.randint(riga.livello_da, riga.livello_a)
        migliore = None
        if CASO.random() * 100 < T.probabilita_migliore(db, pg, riga):
            scala = rules.rarita_chiavi()
            i = rules.rarita_grado(creature.rarita_della_specie(c, livello) or scala[0])  # il grado conta da 1: è già la successiva
            migliore = scala[i] if i < len(scala) else None
        l = _incontra(db, user, pg, c, livello, migliore, conto)
        if migliore is not None:
            T.azzera(db, pg, riga)
            finale = AL_TAVOLO
        else:
            finale, conto.fermata = _combatti(l, p.abilita_id, sotto)
        _finisci(l, t, riga, finale)
        if conto.scontro is not None or conto.caduta is not None or p.durata_s is None:
            return conto
    cerca(quanto - conto.vissuti if p.durata_s is not None else 0)
    return conto
