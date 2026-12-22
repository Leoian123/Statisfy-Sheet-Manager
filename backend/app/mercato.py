"""**Il mercato che si muove da solo** (D607, D608, D605-T; tappe 6 e 8 del motore economico, D613; A011).

Nessuno commercia per conto suo: gli attori che non si vedono sono una cosa sola, **il giro d'affari del luogo**.

- **La taglia** di un luogo (`taglia`) è la somma delle sue misure con il flag `taglia_mercato`, ciascuna per il peso
  scritto nel flag (vuoto = 1). Quali misure contano lo dicono i dati, non il loro nome (D112). Un luogo senza
  nessuna di quelle misure non ha una taglia; allora **il mercato è quello del primo dei suoi contenitori che ne ha
  una** (`luogo_di_mercato`, come il regno in `prezzi.regno_del_luogo`): la bottega fa mercato con la sua città.
- **Una categoria di mercato** è una categoria di oggetti con il flag `giro`: il valore è quanta merce al giorno,
  **in valore** (la moneta di conto), ne scambia da solo un luogo della taglia di riferimento (la regola
  `mercato_taglia_riferimento`). Un oggetto sta nel
  mercato della categoria più vicina, salendo dalle sue, che ha un giro; a pari distanza vale quella con il giro più
  piccolo, il mercato più stretto (`categoria_di_mercato`). Senza, l'oggetto non ha mercato (D6).
- **Il giro** (`giro`, valore al giorno) = taglia × giro della categoria ÷ taglia di riferimento. **Si calcola qui e
  in nessun altro punto, e non si salva mai**: ciò che un giorno lo cambierà a tempo (una stagione, chi amministra)
  entrerà in `giro` e in `tratti`, senza toccare i dati. **La scorta** = giro × `mercato_scorta_giorni`.
- **La pressione** (tabella `pressione`), in valore, per (luogo di mercato, categoria): ogni copia che chi agisce
  compra lì la alza, e ogni copia che vende la abbassa, **di quanto vale prima del mercato** (il passo «valore» del
  prezzo, D637). Così una copia preme quanto pesa nel prezzo, e un giro di compere fra merci diverse della stessa
  categoria non torna in guadagno: contata in copie, venti cose da poco alzavano il prezzo di una cara. Contano solo
  gli scambi con un prezzo calcolato eseguiti in un luogo; le monete non hanno un mercato (valgono il cambio).
  **Lo spostamento del prezzo** è pressione ÷ scorta, fra −tetto e +tetto (la regola `mercato_tetto`).
- **Un ordine paga la media lungo la pendenza** (`media`): l'integrale del moltiplicatore fra la pressione di prima
  e quella di dopo, diviso la distanza. Così dieci copie insieme costano come dieci comprate una alla volta, anche al
  tetto e al pavimento, che sono dentro l'integrale.
- **Il riassorbimento** (`riassorbi`) è lineare, al ritmo del giro, e si calcola alla lettura dal tempo trascorso
  sull'orologio del mondo (D566), mai a ogni passo del tempo. Il tempo trascorso è **una lista di tratti**
  (`tratti`: quanti secondi, a quale giro): oggi è sempre uno solo. La somma dei tratti non supera mai il tempo
  trascorso (l'ultimo si taglia), ciò che non coprono usa il giro di base, e la pressione arrivata a zero si ferma.
  Se l'orologio è tornato indietro non si riassorbe nulla.
- **Il mercato piccolo segue quello grande** (`riferimento`, D608, D639): un luogo di mercato legato da una distanza a uno
  di taglia maggiore ne segue i prezzi. Il valore di una merce lì non si scosta da quello del grande più di quanto
  costa il viaggio (`Riferimento.fascia`; la regola `mercato_costo_viaggio`). La fascia entra nel calcolo del valore
  (`prezzi._segue`), prima della pressione del luogo. Senza una distanza scritta il luogo fa mercato da solo.
- **La pressione è una memoria**: `calcolata` la rifà dal registro (gli scambi nell'ordine di scrittura, con l'ora
  del mondo di ciascuno) e dai ritocchi del Master (`pressione_ritocco`), `ricostruisci` la riscrive. Annullare uno
  scambio la ricostruisce senza di lui. **Limite**: i tratti passati usano il giro di oggi; se il Master ha cambiato
  le misure del luogo nel frattempo, la ricostruzione può differire da ciò che si è vissuto.

Solo questo modulo scrive `pressione` e `pressione_ritocco`. I conti sono frazioni esatte; nella tabella la pressione
è un numero con la virgola, arrotondato a sei cifre.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import adesso, catalogo, eventi_luoghi, inneschi, memo, oggetti, regole, registro, viaggi
from .mech import CD_SECONDI
from .models import (CategoriaOggetto, OggettoCategoria, Possedimento, PossedimentoMisura, Pressione,
                     PressioneRitocco, Scambio, User, Voce, VoceFlag)
from .valute import frazione

FLAG_TAGLIA = "taglia_mercato"  # su una misura: conta per la taglia del luogo; il valore è il peso (`catalogo.FLAGS`)
FLAG_GIRO = "giro"  # su una categoria di oggetti: valore al giorno per un luogo della taglia di riferimento
GIORNO = CD_SECONDI["giorni"]
MOTIVO_MAX = 200
VALORE_MAX = 1_000_000_000
_CIFRE = 6


class MercatoNonValido(ValueError):
    pass


class MercatoNonTrovato(MercatoNonValido):
    pass


@dataclass(frozen=True)
class Mercato:
    """Il mercato di una categoria in un luogo, adesso. `luogo` è il luogo di mercato (può essere un contenitore di
    quello dello scambio); `giro`, `scorta` e `pressione` in valore; `tetto` è una frazione (un mezzo = 50%);
    `pressione` è quella di adesso, già riassorbita fino all'ora del mondo."""
    luogo: Possedimento
    categoria_id: int
    categoria: str
    taglia: Fraction
    giro: Fraction
    scorta: Fraction
    tetto: Fraction
    pressione: Fraction

    @property
    def chiave(self) -> tuple[int, int]:
        return (self.luogo.id, self.categoria_id)

    def spostamento(self, pressione: Fraction | None = None) -> Fraction:
        """Di quanto si sposta il prezzo a quella pressione (quella di adesso, se vuota): fra −tetto e +tetto."""
        p = self.pressione if pressione is None else pressione
        return max(-self.tetto, min(self.tetto, p / self.scorta))

    @property
    def torna_in(self) -> int | None:
        """Fra quanti secondi la pressione di adesso è riassorbita, al giro di adesso. Vuoto = non c'è pressione."""
        if self.pressione == 0:
            return None
        return math.ceil(abs(self.pressione) / self.giro * GIORNO)


def _regola(db: Session, chiave: str) -> Fraction:
    """Una regola del mercato, letta una volta per sessione finché nessuno scrive (app/memo.py)."""
    return memo.di_sessione(db, ("mercato_regola", chiave), lambda: frazione(regole.valore(db, chiave)), copia=False)


def _positivo(v) -> Fraction | None:
    """Il valore di un flag come numero maggiore di zero; altrimenti vuoto."""
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0:
        return None
    return frazione(v)


def _flag(db: Session, tipo: str, flag: str) -> dict[int, object]:
    """{id della voce: il valore del flag} per le voci di quel tipo che lo portano. Letto una volta per sessione
    finché nessuno scrive (app/memo.py); chi chiama non lo modifica (`pesi` e `giri` ne fanno un dizionario loro)."""
    return memo.di_sessione(db, ("mercato_flag", tipo, flag), lambda: dict(db.execute(
        select(VoceFlag.voce_id, VoceFlag.valore).join(Voce, Voce.id == VoceFlag.voce_id)
        .where(VoceFlag.flag == flag, Voce.tipo == tipo).order_by(VoceFlag.voce_id)).all()), copia=False)


# ---------------------------------------------------------------- strato 1: la taglia e il giro

def pesi(db: Session) -> dict[int, Fraction]:
    """Le misure che fanno la taglia di un luogo, con il loro peso (un flag senza valore pesa 1)."""
    return {mid: (_positivo(v) or Fraction(1)) for mid, v in _flag(db, "misura", FLAG_TAGLIA).items()}


def giri(db: Session) -> dict[int, Fraction]:
    """Le categorie di mercato: {categoria: valore al giorno per un luogo della taglia di riferimento}. Una categoria
    con il flag ma senza un numero maggiore di zero non è di mercato."""
    return {cid: g for cid, v in _flag(db, "categoria_oggetto", FLAG_GIRO).items() if (g := _positivo(v)) is not None}


def taglia(db: Session, luogo: Possedimento | None, ora: int | None = None) -> Fraction | None:
    """**La taglia di un luogo**: la somma delle sue misure che contano, ciascuna per il suo peso. Vuota se il luogo
    non ha nessuna di quelle misure, o se la somma non è più di zero (D6: non ha un mercato suo). Le misure sono
    quelle di `ora` (vuota = adesso, sull'orologio del mondo), con ciò che gli eventi che durano fanno loro (D641).
    Calcolata una volta per sessione, luogo e ora finché nessuno scrive (app/memo.py): la vista Mondo la chiede per
    ogni categoria di ogni luogo."""
    if luogo is None:
        return None
    ora = adesso.ora_di_gioco(db) if ora is None else int(ora)
    return memo.di_sessione(db, ("mercato_taglia", luogo.id, ora), lambda: _taglia(db, luogo, ora), copia=False)


def _taglia(db: Session, luogo: Possedimento, ora: int) -> Fraction | None:
    p = pesi(db)
    if not p:
        return None
    righe = list(db.execute(select(PossedimentoMisura.misura_id, PossedimentoMisura.valore)
                            .where(PossedimentoMisura.possedimento_id == luogo.id,
                                   PossedimentoMisura.misura_id.in_(p))))
    if not righe:
        return None
    valori = eventi_luoghi.misure_modificate(db, luogo, {mid: frazione(v) for mid, v in righe}, ora)
    t = sum((v * p[mid] for mid, v in valori.items()), Fraction(0))
    return t if t > 0 else None


def luogo_di_mercato(db: Session, luogo: Possedimento | None) -> Possedimento | None:
    """Dove fa mercato chi scambia in `luogo`: il luogo stesso se ha una taglia, altrimenti il primo dei suoi
    contenitori che ne ha una. Vuoto se la risalita non ne trova (allora non c'è un mercato, D6)."""
    visti: set[int] = set()
    c = luogo
    while c is not None and c.id not in visti:
        if taglia(db, c) is not None:
            return c
        visti.add(c.id)
        c = db.get(Possedimento, c.contenitore_id) if c.contenitore_id else None
    return None


@dataclass(frozen=True)
class Riferimento:
    """Il mercato più grande che un luogo segue (D608). `ore` = il viaggio da lì a qui, `ritorno` = da qui a lì;
    `sopra` e `sotto` = quanto costa portare la merce in ognuno dei due versi, come frazione del valore."""
    luogo: Possedimento
    ore: Fraction
    ritorno: Fraction
    sopra: Fraction
    sotto: Fraction

    def fascia(self, valore: Fraction) -> tuple[Fraction, Fraction]:
        """Fra quali valori sta qui ciò che lì vale `valore`: oltre, a qualcuno converrebbe portare la merce (D639)."""
        return valore * max(Fraction(0), 1 - self.sotto), valore * (1 + self.sopra)


def riferimento(db: Session, luogo: Possedimento | None) -> Riferimento | None:
    """**Il mercato di riferimento di un luogo di mercato, e quanto dista** (D608): fra i luoghi a cui una distanza lo
    lega, quello di taglia maggiore, se è più grande di lui; a pari taglia il più vicino. **Il solo punto che lo dice**:
    oggi legge le distanze scritte (`viaggi`), domani la mappa. Vuoto = il luogo fa mercato da solo."""
    mia = taglia(db, luogo)
    if mia is None:
        return None
    trovati = []
    for pid in viaggi.collegati(db, luogo.id):
        altro = db.get(Possedimento, pid)
        t = taglia(db, altro)
        if t is not None and t > mia:
            trovati.append((-t, viaggi.ore_minime(db, pid, luogo.id), pid, altro))
    if not trovati:
        return None
    _, ore, pid, altro = min(trovati, key=lambda x: x[:3])
    andata, ritorno = frazione(ore), frazione(viaggi.ore_minime(db, luogo.id, pid))
    costo = _regola(db, "mercato_costo_viaggio") / 100
    return Riferimento(altro, andata, ritorno, andata * costo, ritorno * costo)


def categoria_di_mercato(db: Session, oggetto_id: int, _giri: dict[int, Fraction] | None = None,
                         _genitori: dict[int, set[int]] | None = None) -> int | None:
    """**La categoria di mercato di un oggetto**: la più vicina, salendo dalle sue, che ha un giro; a pari distanza
    quella con il giro più piccolo (poi l'id più piccolo). Vuota = l'oggetto non ha un mercato (D6)."""
    g = giri(db) if _giri is None else _giri
    if not g:
        return None
    genitori = oggetti._genitori_di(db) if _genitori is None else _genitori
    livello = set(db.scalars(select(OggettoCategoria.categoria_id).where(OggettoCategoria.oggetto_id == oggetto_id)))
    visti: set[int] = set()
    while livello:
        trovate = sorted((c for c in livello if c in g), key=lambda c: (g[c], c))
        if trovate:
            return trovate[0]
        visti |= livello
        livello = {p for c in livello for p in genitori.get(c, ())} - visti
    return None


def giro(db: Session, luogo: Possedimento | None, categoria_id: int | None, ora: int | None = None
         ) -> Fraction | None:
    """**Il giro d'affari** di una categoria in un luogo di mercato, in valore al giorno: taglia × giro della categoria
    ÷ taglia di riferimento. **Il solo punto che lo calcola**; non si salva. Vuoto = lì non c'è quel mercato. `ora`:
    a quale ora del mondo (vuota = adesso): la taglia cambia mentre dura un evento che cambia le sue misure (D641)."""
    if luogo is None or categoria_id is None:
        return None
    t, g = taglia(db, luogo, ora), giri(db).get(categoria_id)
    if t is None or g is None:
        return None
    return t * g / _regola(db, "mercato_taglia_riferimento")


def tratti(db: Session, luogo: Possedimento, categoria_id: int, da_ora: int, a_ora: int) -> list[tuple[int, Fraction]]:
    """**I tratti di tempo** fra due ore del mondo, ciascuno con il giro che valeva: [(secondi, valore al giorno)].
    Si taglia dove un evento che cambia la taglia del luogo comincia o finisce (D641, `eventi_luoghi.confini`), e
    ogni tratto ha il giro della sua ora; un tratto in cui il mercato non c'è non riassorbe nulla. Senza eventi il
    tratto è uno solo, al giro di adesso (D630: pesi e giri cambiati dal Master valgono anche per il tempo passato).
    Vuota se il tempo non è passato (o l'orologio è tornato indietro)."""
    if a_ora <= da_ora:
        return []
    tagli = eventi_luoghi.confini(db, luogo, set(pesi(db)), da_ora, a_ora)
    if not tagli:  # nessun cambio dentro l'intervallo, o troppi per contarli: il giro di adesso
        g = giro(db, luogo, categoria_id, da_ora if tagli is not None else None)
        return [(a_ora - da_ora, g if g is not None else Fraction(0))]
    ore = [da_ora, *tagli, a_ora]
    return [(dopo - prima, giro(db, luogo, categoria_id, prima) or Fraction(0)) for prima, dopo in zip(ore, ore[1:])]


def riassorbi(pressione: Fraction, pezzi: list[tuple[int, Fraction]], trascorso: int,
              giro_base: Fraction | None = None) -> Fraction:
    """**La pressione dopo `trascorso` secondi**: torna verso zero di quanto il giro ne muove, tratto per
    tratto. I tratti non contano oltre il tempo trascorso (quello che sfora si taglia); il tempo che non coprono usa
    `giro_base`; arrivata a zero la pressione si ferma e non passa dall'altra parte."""
    if trascorso <= 0 or pressione == 0:
        return pressione
    resta = trascorso
    conto = [*pezzi]
    for i in range(len(conto) + 1):
        if resta <= 0 or pressione == 0:
            break
        if i < len(conto):
            secondi, g = conto[i]
            secondi = min(max(0, int(secondi)), resta)
        else:  # ciò che i tratti non coprono
            secondi, g = resta, giro_base
        resta -= secondi
        if g is None or g <= 0 or secondi <= 0:
            continue
        smaltita = g * secondi / GIORNO
        pressione = max(Fraction(0), pressione - smaltita) if pressione > 0 else min(Fraction(0), pressione + smaltita)
    return pressione


# ---------------------------------------------------------------- la pendenza

def moltiplicatore(pressione: Fraction, scorta: Fraction, basso: Fraction, alto: Fraction) -> Fraction:
    """Per quanto si moltiplica il valore a quella pressione: 1 + pressione ÷ scorta, fra `basso` e `alto`."""
    return max(basso, min(alto, 1 + pressione / scorta))


def media(da: Fraction, a: Fraction, scorta: Fraction, basso: Fraction, alto: Fraction) -> Fraction:
    """**Il moltiplicatore medio di un ordine** che porta la pressione da `da` ad `a`: l'integrale di
    `moltiplicatore` fra le due, diviso la distanza. È esatto anche dove la pendenza è ferma al tetto o al
    pavimento, quindi un ordine spezzato in due paga la somma delle due parti."""
    if da == a:
        return moltiplicatore(da, scorta, basso, alto)
    x0, x1 = min(da, a), max(da, a)
    xb, xa = (basso - 1) * scorta, (alto - 1) * scorta  # sotto xb vale `basso`, sopra xa vale `alto`
    sotto = max(Fraction(0), min(x1, xb) - x0)
    sopra = max(Fraction(0), x1 - max(x0, xa))
    m0, m1 = max(x0, xb), min(x1, xa)
    mezzo = (m1 - m0) + (m1 * m1 - m0 * m0) / (2 * scorta) if m1 > m0 else Fraction(0)
    return (basso * sotto + mezzo + alto * sopra) / (x1 - x0)


# ---------------------------------------------------------------- la pressione

def _letta(db: Session, luogo: Possedimento, categoria_id: int, ora: int, g: Fraction | None) -> Fraction:
    """La pressione scritta, riassorbita fino a `ora`."""
    riga = db.get(Pressione, (luogo.id, categoria_id))
    if riga is None:
        return Fraction(0)
    return riassorbi(frazione(riga.valore), tratti(db, luogo, categoria_id, riga.ora, ora), ora - riga.ora, g)


def _scrivi(db: Session, luogo_id: int, categoria_id: int, pressione: Fraction, ora: int) -> None:
    riga = db.get(Pressione, (luogo_id, categoria_id))
    valore = round(float(pressione), _CIFRE)
    if riga is None:
        db.add(Pressione(possedimento_id=luogo_id, categoria_id=categoria_id, valore=valore, ora=int(ora)))
    else:
        riga.valore, riga.ora = valore, int(ora)
    db.flush()


def del_luogo(db: Session, luogo: Possedimento | None, categoria_id: int | None) -> Mercato | None:
    """Il mercato di una categoria in un luogo di mercato, adesso (sull'orologio del mondo). Vuoto se non c'è."""
    g = giro(db, luogo, categoria_id)
    if g is None or g <= 0:
        return None
    return Mercato(luogo, categoria_id, catalogo.nome(db, categoria_id), taglia(db, luogo), g,
                   g * _regola(db, "mercato_scorta_giorni"), _regola(db, "mercato_tetto") / 100,
                   _letta(db, luogo, categoria_id, adesso.ora_di_gioco(db), g))


def di(db: Session, luogo: Possedimento | None, oggetto_id: int) -> Mercato | None:
    """**Il mercato di un oggetto nel luogo di uno scambio**: quello della sua categoria di mercato, nel luogo di
    mercato. Vuoto se manca l'uno o l'altro: allora la riga del mercato non c'è (D6)."""
    m = luogo_di_mercato(db, luogo)
    if m is None:
        return None
    return del_luogo(db, m, categoria_di_mercato(db, oggetto_id))


def _conta(s: Scambio) -> bool:
    """Uno scambio muove il mercato se ha un prezzo calcolato, un luogo e l'ora del mondo, e non è un annullamento
    (D607: i doni, i bottini, i pagamenti e le offerte con il prezzo scritto dalle parti no)."""
    return (s.prezzo is not None and s.possedimento_id is not None and s.ora_mondo is not None
            and s.annulla_scambio_id is None)


class _Letture:
    """Ciò che serve a contare molti scambi, letto una volta: le categorie di mercato, i genitori, le monete, e il
    luogo di mercato e la categoria già trovati."""

    def __init__(self, db: Session):
        self.db = db
        self.giri = giri(db)
        self.genitori = oggetti._genitori_di(db)
        self.monete = {o.voce_id for o in oggetti.oggetti_valuta(db)}
        self._luoghi: dict[int, Possedimento | None] = {}
        self._categorie: dict[int, int | None] = {}
        self._giro: dict[tuple[int, int], Fraction | None] = {}

    def luogo(self, pid: int) -> Possedimento | None:
        if pid not in self._luoghi:
            self._luoghi[pid] = luogo_di_mercato(self.db, self.db.get(Possedimento, pid))
        return self._luoghi[pid]

    def categoria(self, oggetto_id: int) -> int | None:
        if oggetto_id not in self._categorie:
            self._categorie[oggetto_id] = None if oggetto_id in self.monete else categoria_di_mercato(
                self.db, oggetto_id, self.giri, self.genitori)
        return self._categorie[oggetto_id]

    def giro(self, luogo: Possedimento, categoria_id: int) -> Fraction | None:
        k = (luogo.id, categoria_id)
        if k not in self._giro:
            self._giro[k] = giro(self.db, luogo, categoria_id)
        return self._giro[k]


def _valori(db: Session, s: Scambio) -> dict[int, Fraction]:
    """Quanto valeva, prima del mercato, una copia di ogni oggetto dello scambio: {oggetto: valore}. È l'ultimo totale
    del passo «valore» nelle righe del prezzo che il registro conserva (`scambio_riga`), lo stesso numero su cui
    l'anteprima ha contato la pendenza (`prezzi._mercato`)."""
    return {r.oggetto_id: frazione(r.totale) for r in registro.righe_di(db, s.id)
            if r.passo == "valore" and r.oggetto_id is not None and r.totale is not None}


def _delta(db: Session, s: Scambio, L: _Letture) -> tuple[Possedimento | None, dict[int, Fraction]]:
    """**Quanto uno scambio preme**, dai suoi movimenti nel registro: il luogo di mercato e {categoria: valore}. Una
    copia che arriva a chi ha agito è comprata (+ il suo valore), una che arriva alla controparte è venduta (−). Le
    monete e ciò che non ha una categoria di mercato non contano."""
    luogo = L.luogo(s.possedimento_id)
    out: dict[int, Fraction] = {}
    if luogo is None:
        return None, out
    vale = _valori(db, s)
    for m in registro.movimenti_di(db, s.id):
        cat = L.categoria(m.oggetto_id)
        if cat is None or L.giro(luogo, cat) is None or m.oggetto_id not in vale:
            continue
        preme = vale[m.oggetto_id] * m.quantita
        if m.a_portatore_id is not None and m.a_portatore_id == s.agisce_portatore_id:
            out[cat] = out.get(cat, Fraction(0)) + preme
        elif m.a_portatore_id is not None and m.a_portatore_id == s.controparte_portatore_id:
            out[cat] = out.get(cat, Fraction(0)) - preme
    return luogo, {c: n for c, n in out.items() if n}


def conta(db: Session, s: Scambio) -> None:
    """**Uno scambio appena eseguito preme sul mercato**: per ogni categoria, la pressione scritta si riassorbe fino
    all'ora del mondo dello scambio, poi prende il valore di ciò che si è mosso. Chi esegue lo chiama dopo aver
    mosso gli oggetti."""
    if not _conta(s):
        return
    L = _Letture(db)
    luogo, delta = _delta(db, s, L)
    for cat, n in delta.items():
        prima = _letta(db, luogo, cat, s.ora_mondo, L.giro(luogo, cat))
        _scrivi(db, luogo.id, cat, prima + n, s.ora_mondo)


def calcolata(db: Session, luogo_id: int | None = None) -> dict[tuple[int, int], tuple[Fraction, int]]:
    """**La pressione rifatta dal registro**: {(luogo di mercato, categoria): (valore, a quale ora del mondo)}. I fatti
    si leggono nell'ordine di scrittura (l'id dello scambio; un ritocco del Master sta dopo lo scambio che dice), mai
    nell'ordine dell'ora (D269). Gli scambi annullati e i loro annullamenti non contano. `luogo_id` = solo quel luogo
    di mercato. Non scrive nulla."""
    L = _Letture(db)
    stato: dict[tuple[int, int], tuple[Fraction, int]] = {}
    for f in _in_ordine(db, luogo_id):
        if isinstance(f, PressioneRitocco):
            stato[(f.possedimento_id, f.categoria_id)] = (frazione(f.valore), int(f.ora_gioco or 0))
            continue
        luogo, delta = _delta(db, f, L)
        if luogo is None or (luogo_id is not None and luogo.id != luogo_id):
            continue
        for cat, n in delta.items():
            p, ora = stato.get((luogo.id, cat), (Fraction(0), f.ora_mondo))
            p = riassorbi(p, tratti(db, luogo, cat, ora, f.ora_mondo), f.ora_mondo - ora, L.giro(luogo, cat))
            stato[(luogo.id, cat)] = (p + n, f.ora_mondo)
    return stato


def _in_ordine(db: Session, luogo_id: int | None = None) -> list:
    """Gli scambi che contano e i ritocchi del Master, nell'ordine di scrittura (vedi `calcolata`)."""
    fuori = registro.fuori_conto(db)
    fatti: list[tuple[tuple, object]] = []
    for s in db.scalars(select(Scambio).where(Scambio.prezzo.is_not(None), Scambio.possedimento_id.is_not(None),
                                              Scambio.ora_mondo.is_not(None), Scambio.annulla_scambio_id.is_(None))
                        .order_by(Scambio.id)):
        if s.id not in fuori:
            fatti.append(((s.id, 0, 0), s))
    q = select(PressioneRitocco).order_by(PressioneRitocco.id)
    if luogo_id is not None:
        q = q.where(PressioneRitocco.possedimento_id == luogo_id)
    for r in db.scalars(q):
        fatti.append(((r.dopo_scambio_id or 0, 1, r.id), r))
    return [f for _, f in sorted(fatti, key=lambda x: x[0])]


def mosse(db: Session, luogo_id: int, categoria_id: int, limite: int = 50) -> tuple[list[dict], int]:
    """**Che cosa ha mosso un mercato** (A011: «ogni riga apre gli scambi che l'hanno mossa»): gli scambi che hanno
    premuto su quella categoria in quel luogo, con il valore di cui hanno premuto, e le correzioni del Master, dal più
    recente; e quanti ne restano fuori oltre `limite`. Sono gli stessi fatti di `calcolata`. Non scrive nulla."""
    luogo = _luogo(db, luogo_id)
    L = _Letture(db)
    out: list[dict] = []
    for f in _in_ordine(db, luogo.id):
        if isinstance(f, PressioneRitocco):
            if f.categoria_id == categoria_id:
                out.append({"scambio": None, "ritocco": f, "preme": None})
            continue
        dove, delta = _delta(db, f, L)
        if dove is not None and dove.id == luogo.id and categoria_id in delta:
            out.append({"scambio": f, "ritocco": None, "preme": delta[categoria_id]})
    out.reverse()
    return out[:limite], max(0, len(out) - limite)


def ricostruisci(db: Session, luogo_id: int | None = None) -> int:
    """**Riscrive la memoria dal registro** (di un luogo di mercato, o di tutti): le righe di `pressione` diventano
    quelle di `calcolata`. Ritorna quante righe restano."""
    nuove = {k: v for k, v in calcolata(db, luogo_id).items() if v[0] != 0}
    q = select(Pressione)
    if luogo_id is not None:
        q = q.where(Pressione.possedimento_id == luogo_id)
    for riga in list(db.scalars(q)):
        nuova = nuove.pop((riga.possedimento_id, riga.categoria_id), None)
        if nuova is None:
            db.delete(riga)
        else:
            riga.valore, riga.ora = round(float(nuova[0]), _CIFRE), int(nuova[1])
    db.flush()
    for (pid, cat), (p, ora) in sorted(nuove.items()):
        db.add(Pressione(possedimento_id=pid, categoria_id=cat, valore=round(float(p), _CIFRE), ora=int(ora)))
    db.flush()
    return db.scalar(select(func.count()).select_from(q.subquery()))


def _evento_cambia(db: Session, i) -> object:
    """Prima che un innesco cambi o sparisca (`inneschi.al_cambio`): se è un evento che cambia la taglia di un luogo
    (D641), dopo la pressione si rifà dal registro, perché il giro di ogni tratto di tempo passato è cambiato."""
    return ricostruisci if eventi_luoghi.cambia(db, i, set(pesi(db))) else None


inneschi.al_cambio(_evento_cambia)


def evento_ai_luoghi(db: Session, iid, dati: eventi_luoghi.LuoghiIn):
    """**Il Master scrive ciò che un evento concede ai luoghi** (D641, `eventi_luoghi.imposta`); se prima o dopo
    l'evento cambia la taglia di un luogo, la pressione si rifà dal registro."""
    prima = eventi_luoghi.cambia(db, inneschi.innesco(db, iid), set(pesi(db)))
    i = eventi_luoghi.imposta(db, iid, dati)
    if prima or eventi_luoghi.cambia(db, i, set(pesi(db))):
        ricostruisci(db)
    return i


def ricostruisci_per(db: Session, s: Scambio) -> None:
    """Dopo l'annullamento di `s`: la pressione del suo luogo di mercato si rifà dal registro, senza di lui."""
    if s.possedimento_id is None:
        return
    luogo = luogo_di_mercato(db, db.get(Possedimento, s.possedimento_id))
    if luogo is not None:
        ricostruisci(db, luogo.id)


def differenze(db: Session, tolleranza: float = 1e-4) -> list[dict]:
    """Dove la memoria e il registro non dicono la stessa pressione **adesso** (tutte e due riassorbite fino all'ora
    del mondo): [{possedimento_id, categoria_id, memoria, registro}]. Vuoto = coincidono."""
    ora = adesso.ora_di_gioco(db)
    rifatta = calcolata(db)
    scritta = {(r.possedimento_id, r.categoria_id): (frazione(r.valore), r.ora) for r in db.scalars(select(Pressione))}
    out = []
    for pid, cat in sorted(set(rifatta) | set(scritta)):
        luogo = db.get(Possedimento, pid)
        g = giro(db, luogo, cat)
        valori = []
        for fonte in (scritta, rifatta):
            p, da = fonte.get((pid, cat), (Fraction(0), ora))
            valori.append(riassorbi(p, tratti(db, luogo, cat, da, ora), ora - da, g))
        if abs(valori[0] - valori[1]) > tolleranza:
            out.append({"possedimento_id": pid, "categoria_id": cat, "memoria": float(valori[0]),
                        "registro": float(valori[1])})
    return out


# ---------------------------------------------------------------- il Master

def _luogo(db: Session, luogo_id) -> Possedimento:
    p = db.get(Possedimento, luogo_id) if isinstance(luogo_id, int) and not isinstance(luogo_id, bool) else None
    if p is None:
        raise MercatoNonTrovato("Luogo non trovato.")
    return p


def ritocca(db: Session, user: User, luogo_id: int, categoria_id: int, valore, motivo: str) -> Mercato:
    """**Il Master scrive la pressione di un mercato** (0 = la azzera), con il suo motivo (D607). La correzione resta
    scritta (`pressione_ritocco`, solo aggiunte): la ricostruzione la ritrova."""
    luogo = _luogo(db, luogo_id)
    m = del_luogo(db, luogo, categoria_id)
    if m is None:
        raise MercatoNonValido(f"{luogo.nome} non ha un mercato di quella categoria: servono una misura che fa la "
                               "taglia e il giro della categoria.")
    if isinstance(valore, bool) or not isinstance(valore, (int, float)) or not math.isfinite(valore) \
            or abs(valore) > VALORE_MAX:
        raise MercatoNonValido("La pressione è un valore, nella moneta di conto.")
    motivo = str(motivo or "").strip()
    if not motivo:
        raise MercatoNonValido("Una correzione dice il suo motivo.")
    if len(motivo) > MOTIVO_MAX:
        raise MercatoNonValido(f"Il motivo ha al massimo {MOTIVO_MAX} caratteri.")
    ora = adesso.ora_di_gioco(db)
    db.add(PressioneRitocco(possedimento_id=luogo.id, categoria_id=categoria_id, valore=round(float(valore), _CIFRE),
                            motivo=motivo, autore_id=user.id, dopo_scambio_id=db.scalar(select(func.max(Scambio.id))),
                            **adesso.quando(db, ora)))
    _scrivi(db, luogo.id, categoria_id, frazione(round(float(valore), _CIFRE)), ora)
    return del_luogo(db, luogo, categoria_id)


def _voce(db: Session, voce_id, tipo: str, cosa: str) -> Voce:
    v = db.get(Voce, voce_id) if isinstance(voce_id, int) and not isinstance(voce_id, bool) else None
    if v is None or v.tipo != tipo:
        raise MercatoNonTrovato(f"{cosa} non trovata.")
    return v


def _numero_o_vuoto(valore, cosa: str) -> float | None:
    if valore is None:
        return None
    if isinstance(valore, bool) or not isinstance(valore, (int, float)) or not math.isfinite(valore) or valore <= 0 \
            or valore > VALORE_MAX:
        raise MercatoNonValido(f"{cosa} è un numero maggiore di zero, o vuoto.")
    return float(valore)


def imposta_giro(db: Session, categoria_id: int, valore) -> None:
    """Il giro di una categoria di oggetti (valore al giorno per un luogo della taglia di riferimento); vuoto = non è
    più una categoria di mercato. Le pressioni già scritte su di lei restano, e tornano a valere se il giro torna."""
    v = _voce(db, categoria_id, "categoria_oggetto", "Categoria")
    n = _numero_o_vuoto(valore, "Il giro")
    try:
        catalogo.togli_flag(db, v, FLAG_GIRO) if n is None else catalogo.imposta_flag(db, v, FLAG_GIRO, n)
    except catalogo.VoceNonValida as e:
        raise MercatoNonValido(str(e)) from None


def imposta_peso(db: Session, misura_id: int, valore) -> None:
    """Il peso di una misura nella taglia dei luoghi; vuoto = la misura non conta più."""
    v = _voce(db, misura_id, "misura", "Misura")
    n = _numero_o_vuoto(valore, "Il peso")
    try:
        catalogo.togli_flag(db, v, FLAG_TAGLIA) if n is None else catalogo.imposta_flag(db, v, FLAG_TAGLIA, n)
    except catalogo.VoceNonValida as e:
        raise MercatoNonValido(str(e)) from None


def mondo(db: Session) -> dict:
    """**La vista Mondo del Master** (A011): per ogni luogo con una taglia e ogni categoria di mercato, il giro, la
    scorta, la pressione di adesso, lo spostamento del prezzo fra quanto si riassorbe e il mercato più grande che segue;
    più ciò che il Master scrive per farla (i pesi delle misure, i giri delle categorie) e le regole."""
    g, p = giri(db), pesi(db)
    nomi = {v.id: v.nome for v in db.scalars(select(Voce).where(Voce.tipo.in_(("misura", "categoria_oggetto"))))}
    ultimo: dict[tuple[int, int], PressioneRitocco] = {}
    for r in db.scalars(select(PressioneRitocco).order_by(PressioneRitocco.id)):
        ultimo[(r.possedimento_id, r.categoria_id)] = r
    righe = []
    for luogo in db.scalars(select(Possedimento).order_by(Possedimento.nome, Possedimento.id)):
        if taglia(db, luogo) is None:
            continue
        rif = riferimento(db, luogo)
        segue = {"luogo": {"id": rif.luogo.id, "nome": rif.luogo.nome}, "ore": float(rif.ore),
                 "ritorno": float(rif.ritorno), "sopra": float(rif.sopra * 100),
                 "sotto": float(rif.sotto * 100)} if rif is not None else None
        for cat in sorted(g, key=lambda c: (nomi.get(c, "").lower(), c)):
            m = del_luogo(db, luogo, cat)
            if m is None:
                continue
            r = ultimo.get(m.chiave)
            righe.append({"luogo": {"id": luogo.id, "nome": luogo.nome},
                          "categoria": {"id": cat, "nome": m.categoria}, "taglia": float(m.taglia),
                          "giro": float(m.giro), "scorta": float(m.scorta),
                          "pressione": round(float(m.pressione), _CIFRE),
                          "spostamento": round(float(m.spostamento() * 100), 4), "torna_in": m.torna_in,
                          "segue": segue,
                          "ritocco": {"motivo": r.motivo, "valore": r.valore, "ora_gioco": r.ora_gioco, "at": r.at}
                          if r is not None else None})
    return {"ora": adesso.ora_di_gioco(db), "righe": righe,
            "misure": [{"id": i, "nome": n, "peso": float(p[i]) if i in p else None}
                       for i, n in sorted(((v.id, v.nome) for v in db.scalars(select(Voce).where(
                           Voce.tipo == "misura", Voce.stato != "archiviata"))), key=lambda x: x[1].lower())],
            "categorie": [{"id": c.voce_id, "nome": c.voce.nome, "giro": float(g[c.voce_id]) if c.voce_id in g else None}
                          for c in sorted(db.scalars(select(CategoriaOggetto)), key=lambda c: c.voce.nome.lower())
                          if c.voce.stato != "archiviata" or c.voce_id in g],
            "regole": {k: float(_regola(db, k)) for k in ("mercato_scorta_giorni", "mercato_tetto",
                                                         "mercato_taglia_riferimento", "mercato_costo_viaggio")}}
