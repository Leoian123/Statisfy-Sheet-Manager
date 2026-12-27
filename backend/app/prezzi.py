"""**Il prezzo, con il suo perché** (D605 passi 1–3, D606, D605-T; tappa 3 del motore economico, D613).

Non esiste un listino: il prezzo di un oggetto si calcola quando serve, e ogni passo è una riga che si legge.

1. **Il valore di mercato** (`valore_di_mercato`). La base è il valore dell'oggetto, scritto o della sua rarità
   (`oggetti.derivati`, D457). Poi il calcolo di sempre (`calcolo.calcola`, D17, D395) con una riga per ogni dato che
   c'è: il luogo, o il suo regno, produce o cerca l'oggetto o una sua categoria (`_elenco`, D299, D724), il livello dei
   prezzi del luogo (una misura con il flag `prezzi`, D618), ciò che un evento che dura fa cercare, produrre o
   cambiare in quel luogo (D641, app/eventi_luoghi.py), il ritocco del Master con il suo motivo. **Se manca un dato, la riga non c'è** (D6); senza la base non c'è un valore (`None`), e lo
   scambio va al prezzo scritto dalle parti.
2. **Il mercato** (D607, tappa 6; app/mercato.py) è un fattore a parte, dopo il calcolo (`_mercato`): quanto il
   prezzo è salito o sceso per ciò che in quel luogo si è comprato e venduto. Chi chiede il prezzo di un ordine
   (`quantita`, `compra`) paga **la media lungo la pendenza**, dalla pressione di prima a quella di dopo. Il
   risultato **non scende mai sotto il pavimento** (la regola `prezzo_pavimento`, una percentuale della base): con
   il mercato il pavimento sta dentro la media, senza resta un guscio come `calcolo.costo`. **«Produce» e «cerca»
   (strato 2) stanno nel passo 1**: sono il valore a cui il prezzo torna, e la pressione si muove attorno a quello.
3. **Lo scarto** (`scarto`, D606): il margine della controparte meno la bravura di chi agisce, mai sotto il minimo; la
   forma del divisore della magia (`rules.magic_divisor`). Margine e bravura sono la statistica con il flag
   `commercio` (`catalogo.FLAGS`), con i suoi modificatori; una controparte che non la ha ha il margine di base, chi
   agisce senza averla non toglie nulla. Chi compra paga il valore × (1 + scarto), chi vende incassa il valore ×
   (1 − scarto).

**Il luogo** (`luogo_di`) è quello della controparte: per un PNG dove si trova, altrimenti dove vive. Il regno del
luogo si trova risalendo il contenitore (`regno_del_luogo`), come in `regni.parte_del_regno`.

**Le monete** (D605, tappa 4) sono oggetti come gli altri, con una differenza sola: il loro valore non è una merce
del luogo ma **il cambio del regno del luogo** (`cambio_del_luogo`, da `RegnoCambio`), altrimenti il valore della
definizione. Non prendono le righe di «produce», «cerca», del livello dei prezzi e del ritocco: sono anche il mezzo
con cui si paga, e una moneta che valesse di più come merce che come pagamento darebbe guadagno senza muoversi.
Quando una moneta è la merce di uno scambio (il cambio di valuta) lo scarto vale anche per lei; quando è il
pagamento no (app/scambi.py).

Qui non si scrive nulla. I conti del prezzo sono frazioni esatte, come in app/valute.py: 47,50 × 1,10 fa 52,25.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable
from fractions import Fraction

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import calcolo, catalogo, eventi_luoghi, mercato, oggetti, regole, rules
from . import portatore as PT
from .models import (_PASSI_PREZZO, Campaign, CategoriaOggetto, Npc, Oggetto, OggettoCategoria, Possedimento,
                     PossedimentoMercato, PossedimentoMisura, RegnoCambio, RegnoMercato, Voce)
from .valute import frazione, testo

FLAG_COMMERCIO = "commercio"  # D606: la statistica del Commercio (`catalogo.FLAGS`)
FLAG_PREZZI = "prezzi"  # D618: la misura del livello dei prezzi di un luogo (`catalogo.FLAGS`)
PRODUCE, CERCA = "produce", "cerca"
# la regola di ogni verso e il suo segno: «produce» è uno sconto, «cerca» un rincaro (le regole non sono negative)
_REGOLA_DEL_VERSO = {PRODUCE: ("prezzo_produce", -1), CERCA: ("prezzo_cerca", 1)}
MOTIVO_MAX = 200
# i passi del prezzo, nell'ordine in cui si leggono (D605): l'elenco chiuso è definito una volta in app/models.py,
# per il vincolo di `scambio_riga`
PASSI: tuple[str, ...] = _PASSI_PREZZO
VALORE, MERCATO, SCARTO, PAGAMENTO = PASSI
# che cosa dice ogni passo, per chi legge le righe del prezzo
NOMI_PASSI: dict[str, str] = {VALORE: "Valore di mercato", MERCATO: "Mercato", SCARTO: "Scarto",
                              PAGAMENTO: "Pagamento"}
assert set(NOMI_PASSI) == set(PASSI)
_CIFRE = 6  # il calcolo di sempre lavora con la virgola: il suo esito torna una frazione a sei cifre


class PrezzoNonValido(ValueError):
    pass


@dataclass(frozen=True)
class Ritocco:
    """**Il ritocco del Master** (D605): una riga in più nel calcolo del valore di mercato, con il suo motivo.
    `tipo` è uno di `calcolo.TIPI` (di solito `aumenta`, una percentuale)."""
    tipo: str
    valore: float
    motivo: str

    def __post_init__(self) -> None:
        if self.tipo not in calcolo.TIPI:
            raise PrezzoNonValido(f"Il ritocco è uno fra {', '.join(calcolo.TIPI)}.")
        if isinstance(self.valore, bool) or not isinstance(self.valore, (int, float)):
            raise PrezzoNonValido("Il ritocco è un numero.")
        if not str(self.motivo or "").strip():
            raise PrezzoNonValido("Un ritocco dice il suo motivo.")
        if len(self.motivo) > MOTIVO_MAX:
            raise PrezzoNonValido(f"Il motivo ha al massimo {MOTIVO_MAX} caratteri.")


@dataclass(frozen=True)
class Riga:
    """Una riga del prezzo: a quale `passo` appartiene, che cosa dice (`nome`), che cosa fa (`effetto`: «−20%»,
    «+10») e il totale dopo di lei, se lo cambia da sola."""
    passo: str
    nome: str
    effetto: str = ""
    totale: Fraction | None = None


@dataclass(frozen=True)
class Stima:
    """Il valore di mercato di una copia di un oggetto in un luogo. `righe` dice il perché; `valuta` = è una moneta,
    che vale quanto la sua definizione e non ha scarto."""
    oggetto_id: int
    base: Fraction
    valore: Fraction
    pavimento: Fraction | None = None
    al_pavimento: bool = False
    valuta: bool = False
    righe: tuple[Riga, ...] = field(default_factory=tuple)
    spostamento: Fraction | None = None  # D607: di quanto il mercato ha spostato il valore, in percentuale


@dataclass(frozen=True)
class Scarto:
    """Lo scarto fra le due parti, in punti percentuali (D606). `margine_di_base` = la controparte non ha il
    Commercio; `bravura` vuota = chi agisce non lo ha."""
    margine: Fraction
    margine_di_base: bool
    bravura: Fraction | None
    minimo: Fraction
    valore: Fraction
    al_minimo: bool
    righe: tuple[Riga, ...] = field(default_factory=tuple)

    def compra(self, valore: Fraction) -> Fraction:
        """Quanto paga chi agisce per ciò che vale `valore`."""
        return valore * (100 + self.valore) / 100

    def vende(self, valore: Fraction) -> Fraction:
        """Quanto incassa chi agisce per ciò che vale `valore`."""
        return valore * (100 - self.valore) / 100


def _regola(db: Session, chiave: str) -> Fraction:
    return frazione(regole.valore(db, chiave))


def _perc(v: Fraction) -> str:
    return ("+" if v >= 0 else "−") + testo(abs(v)) + "%"


# ---------------------------------------------------------------- il luogo

def luogo_di(db: Session, p: PT.Portatore | None) -> Possedimento | None:
    """**Il luogo di una controparte** (D605): per un PNG dove si trova adesso (D508), altrimenti dove vive (D496).
    Chi non ha un luogo scritto non ne ha uno: lo dice il Master."""
    c = PT.corpo(p) if p is not None else None
    if not isinstance(c, Npc):
        return None
    pid = c.si_trova_id or c.possedimento_id
    return db.get(Possedimento, pid) if pid is not None else None


def regno_del_luogo(db: Session, luogo: Possedimento | None) -> int | None:
    """Il regno di un luogo: quello che lo tiene, o che tiene il primo dei suoi contenitori che ne ha uno. Vuoto se la
    risalita non porta a nessun regno."""
    visti: set[int] = set()
    c = luogo
    while c is not None and c.id not in visti:
        if c.regno_id is not None:
            return c.regno_id
        visti.add(c.id)
        c = db.get(Possedimento, c.contenitore_id) if c.contenitore_id else None
    return None


# ---------------------------------------------------------------- il cambio

def _cambi(db: Session, luogo: Possedimento | None) -> dict[int, tuple[Fraction, RegnoCambio]]:
    """Per ogni moneta di cui il regno del luogo pratica un cambio: (quanto vale nella moneta di conto, la riga).
    «Una moneta vale `tasso` di un'altra»: il suo valore è il tasso per il valore della definizione dell'altra. Se il
    regno ha più cambi della stessa moneta vale quello espresso nella moneta di conto, altrimenti il primo scritto; un
    cambio verso una moneta senza valore non dice nulla (D6)."""
    rid = regno_del_luogo(db, luogo)
    if rid is None:
        return {}
    conto = db.scalar(select(Campaign.moneta_conto_id).order_by(Campaign.id))
    out: dict[int, tuple[Fraction, RegnoCambio]] = {}
    for c in db.scalars(select(RegnoCambio).where(RegnoCambio.regno_id == rid).order_by(RegnoCambio.id)):
        altra = db.get(Oggetto, c.in_moneta_id)
        v = oggetti.derivati(altra)["valori"]["valore"] if altra is not None else None
        if v is None or frazione(v) <= 0:
            continue
        if c.moneta_id not in out or (c.in_moneta_id == conto and out[c.moneta_id][1].in_moneta_id != conto):
            out[c.moneta_id] = (frazione(c.tasso) * frazione(v), c)
    return out


def cambio_del_luogo(db: Session, luogo: Possedimento | None) -> dict[int, Fraction]:
    """**Quanto vale ogni moneta nel luogo di uno scambio** (D605): {oggetto_id: valore nella moneta di conto}, per le
    sole monete di cui il regno del luogo pratica un cambio. Le altre valgono quanto dice la loro definizione. Vale
    per tutte le monete di quello scambio, pagate o cambiate: così due regni con cambi diversi non danno guadagno a
    chi non si sposta."""
    return {k: v for k, (v, _) in _cambi(db, luogo).items()}


# ---------------------------------------------------------------- il valore di mercato

def _categorie(db: Session, o: Oggetto) -> set[int]:
    """Le categorie dell'oggetto e tutte quelle sopra (D160)."""
    mie = set(db.scalars(select(OggettoCategoria.categoria_id).where(OggettoCategoria.oggetto_id == o.voce_id)))
    out = set(mie)
    for c in mie:
        out |= oggetti.antenati(db, c)
    return out


@dataclass(frozen=True)
class _Elenco:
    """Ciò che si produce o si cerca in un luogo, e chi lo dice: il luogo stesso, uno che lo contiene, o il regno."""
    tipo: str
    id: int
    nome: str
    righe: tuple[RegnoMercato | PossedimentoMercato, ...]


def _elenco(db: Session, luogo: Possedimento | None, verso: str) -> _Elenco | None:
    """**In un verso vale l'elenco del luogo più vicino che ne ha uno** (D724): il luogo, poi quelli che lo contengono finché non
    si passa a un altro regno; se nessuno ne ha uno, quello del regno (D299)."""
    visti: set[int] = set()
    c, rid = luogo, None
    while c is not None and c.id not in visti:
        if c.regno_id is not None and rid is not None and c.regno_id != rid:
            break
        rid = rid if rid is not None else c.regno_id
        righe = tuple(db.scalars(select(PossedimentoMercato).where(PossedimentoMercato.possedimento_id == c.id, PossedimentoMercato.verso == verso)
                                 .order_by(PossedimentoMercato.id)))
        if righe:
            return _Elenco("possedimento", c.id, c.nome, righe)
        visti.add(c.id)
        c = db.get(Possedimento, c.contenitore_id) if c.contenitore_id else None
    if rid is None:
        return None
    return _Elenco("regno", rid, catalogo.nome(db, rid), tuple(db.scalars(
        select(RegnoMercato).where(RegnoMercato.regno_id == rid, RegnoMercato.verso == verso).order_by(RegnoMercato.id))))


def _riga(e: _Elenco | None, o: Oggetto, cat: set[int]) -> RegnoMercato | PossedimentoMercato | None:
    """La riga dell'oggetto se l'elenco lo nomina, altrimenti di una sua categoria."""
    righe = e.righe if e is not None else ()
    return next((r for r in righe if r.oggetto_id == o.voce_id), None) or next((r for r in righe if r.categoria_id in cat), None)


def produce(db: Session, luogo: Possedimento | None, o: Oggetto) -> bool:
    """In quel luogo si produce l'oggetto, o una sua categoria (D299, D724): lì si può raccogliere (D716)."""
    return _riga(_elenco(db, luogo, PRODUCE), o, _categorie(db, o)) is not None


def prodotti(db: Session, luoghi: Iterable[Possedimento]) -> dict[int, list[int]]:
    """{luogo: gli oggetti del catalogo che vi si producono, nominati o per categoria (D299, D724)}."""
    per_luogo = {p.id: _elenco(db, p, PRODUCE) for p in luoghi}
    elenchi = {(e.tipo, e.id): e for e in per_luogo.values() if e is not None and e.righe}
    if not elenchi:
        return {i: [] for i in per_luogo}
    genitori, per = {}, {}
    for oid, cid in db.execute(select(OggettoCategoria.oggetto_id, OggettoCategoria.categoria_id)):
        if cid not in genitori:
            genitori[cid] = {cid} | oggetti.antenati(db, cid)
        per.setdefault(oid, set()).update(genitori[cid])
    fatti = {}
    for k, e in elenchi.items():
        nominati = {x.oggetto_id for x in e.righe if x.oggetto_id is not None}
        cat = {x.categoria_id for x in e.righe if x.categoria_id is not None}
        fatti[k] = sorted(nominati | {o for o, c in per.items() if c & cat})
    return {i: fatti.get((e.tipo, e.id), []) if e is not None else [] for i, e in per_luogo.items()}


def _produce_o_cerca(db: Session, luogo: Possedimento | None, o: Oggetto) -> list[dict]:
    """Le righe di ciò che nel luogo si produce o si cerca (D299, D724): al più una per verso."""
    cat = _categorie(db, o)
    out = []
    for verso in (PRODUCE, CERCA):
        e = _elenco(db, luogo, verso)
        m = _riga(e, o, cat)
        if m is None:
            continue
        che = o.voce.nome if m.oggetto_id is not None else db.get(CategoriaOggetto, m.categoria_id).voce.nome
        out.append({"tipo": "aumenta", "effetto": calcolo.PERMANENTE,
                    "valore": _REGOLA_DEL_VERSO[verso][1] * regole.valore(db, _REGOLA_DEL_VERSO[verso][0]),
                    "origine": {"tipo": e.tipo, "id": e.id, "nome": f"{e.nome} {verso} «{che}»"}})
    return out


def _del_luogo(db: Session, luogo: Possedimento | None) -> list[dict]:
    """**Il livello dei prezzi del luogo** (D605, D618): una riga per ogni misura con il flag `prezzi` che il luogo
    ha; il valore è una percentuale che si somma. Solo le misure del luogo, non quelle di ciò che lo contiene.
    **Un evento che dura e cambia quella misura** (D641) aggiunge la sua riga, con il suo nome: di quanti punti la
    sposta (una somma così com'è, una percentuale sul valore che la misura ha)."""
    if luogo is None:
        return []
    ids = catalogo.con_flag(db, "misura", FLAG_PREZZI)
    if not ids:
        return []
    out = []
    for m in db.scalars(select(PossedimentoMisura).where(PossedimentoMisura.possedimento_id == luogo.id,
                                                         PossedimentoMisura.misura_id.in_(ids))
                        .order_by(PossedimentoMisura.misura_id)):
        nome = db.scalar(select(Voce.nome).where(Voce.id == m.misura_id)) or "?"
        out.append({"tipo": "aumenta", "effetto": calcolo.PERMANENTE, "valore": float(m.valore),
                    "origine": {"tipo": "misura", "id": m.misura_id, "nome": f"{nome} di {luogo.nome}"}})
        for i, r in eventi_luoghi.modificatori(db, luogo, {m.misura_id}).get(m.misura_id, []):
            punti = r.valore if r.tipo == "somma" else m.valore * r.valore / 100
            if punti:
                out.append({"tipo": "aumenta", "effetto": calcolo.IN_CORSO, "valore": round(float(punti), _CIFRE),
                            "origine": {"tipo": "evento", "id": i.id,
                                        "nome": f"{i.testo or 'Un evento'}: {nome} di {luogo.nome}"}})
    return out


def _segue(db: Session, luogo: Possedimento | None, o: Oggetto, base: Fraction, qui: Fraction) -> list[dict]:
    """**Il mercato piccolo segue quello grande** (D608, D639): se il valore di qui (`qui`, senza il ritocco) esce dalla
    fascia del mercato di riferimento, la riga che ve lo riporta, in percentuale della base come le altre. Il valore del
    grande è quello di adesso, con la sua pressione; di lui non si guarda che cosa segue (un passo solo). Vuota se il
    valore sta nella fascia, se l'oggetto non ha una categoria di mercato (D628) o se il luogo non segue nessuno."""
    m = mercato.di(db, luogo, o.voce_id)
    rif = mercato.riferimento(db, m.luogo) if m is not None and base > 0 else None
    la = valore_di_mercato(db, o, rif.luogo, _da_solo=True) if rif is not None else None
    if la is None:
        return []
    basso, alto = rif.fascia(la.valore)
    nuovo = max(basso, min(alto, qui))
    if nuovo == qui:
        return []
    return [{"tipo": "aumenta", "effetto": calcolo.PERMANENTE, "valore": round(float((nuovo - qui) / base * 100), _CIFRE),
             "origine": {"tipo": "possedimento", "id": rif.luogo.id,
                         "nome": f"Segue il mercato di {rif.luogo.nome}, a {testo(rif.ore if nuovo < qui else rif.ritorno)} "
                                 "ore"}}]


def _mercato(db: Session, luogo: Possedimento | None, o: Oggetto, valore: Fraction, pavimento: Fraction,
             quantita: int | None, compra: bool, corso: dict | None) -> tuple[list[Riga], Fraction, bool] | None:
    """**Il mercato** (D607, app/mercato.py): il fattore per ciò che nel luogo si è comprato e venduto, dopo il
    calcolo. Ritorna le righe, il valore di una copia e se il pavimento lo ha fermato; `None` se il luogo non ha un
    mercato per l'oggetto (D6: la riga non c'è).

    Senza `quantita` è lo spostamento di adesso. Con `quantita` è **la media dell'ordine**: chi compra porta la
    pressione in su di quanto le copie valgono (`valore`, prima del mercato: D637), chi vende in giù, e paga la media
    fra prima e dopo. Che una copia prema esattamente di quanto vale è ciò che rende un giro di compere sempre in
    perdita. `corso` ricorda quanto le voci già contate dello stesso scambio hanno premuto ({(luogo, categoria):
    valore}), e si aggiorna.

    Il moltiplicatore sta fra il tetto in giù e il tetto in su; il pavimento alza il limite basso, così sta dentro la
    media e un ordine spezzato non lo aggira."""
    m = mercato.di(db, luogo, o.voce_id)
    if m is None or valore <= 0:
        return None
    basso = max(1 - m.tetto, pavimento / valore)
    alto = max(1 + m.tetto, basso)
    prima = m.pressione + (corso.get(m.chiave, 0) if corso is not None else 0)
    if quantita:
        preme = valore * quantita if compra else -valore * quantita
        dopo = prima + preme
        molt = mercato.media(prima, dopo, m.scorta, basso, alto)
        if corso is not None:
            corso[m.chiave] = corso.get(m.chiave, 0) + preme
    else:
        dopo = prima
        molt = mercato.moltiplicatore(prima, m.scorta, basso, alto)
    nome = f"Mercato di {m.luogo.nome}, «{m.categoria}»"
    if quantita and quantita > 1:
        nome += f": la media di {quantita} copie"
    nuovo = valore * molt
    righe = [Riga(MERCATO, nome, _perc(round((molt - 1) * 100, 2)), nuovo)]
    fermo = pavimento / valore > 1 - m.tetto and 1 + min(prima, dopo) / m.scorta < pavimento / valore
    if fermo:
        righe.append(Riga(MERCATO, "Pavimento: il prezzo non scende sotto il "
                          f"{testo(_regola(db, 'prezzo_pavimento'))}% della base", "", nuovo))
    return righe, nuovo, fermo


def valore_di_mercato(db: Session, o: Oggetto, luogo: Possedimento | None = None, *,
                      ritocco: Ritocco | None = None, quantita: int | None = None, compra: bool = True,
                      corso: dict | None = None, _da_solo: bool = False) -> Stima | None:
    """**Quanto vale una copia di `o` nel `luogo`**, con le righe che lo spiegano; `None` se l'oggetto non ha un
    valore, né scritto né dalla rarità (D6): allora non c'è un prezzo stimato. Una valuta vale il cambio del regno del
    luogo, altrimenti quanto dice la sua definizione, senza altre righe (D605).

    `quantita` e `compra` dicono l'ordine di chi agisce: il valore è allora quello medio di una copia di quell'ordine,
    lungo la pendenza del mercato (D607); `corso` è la pressione delle voci già contate dello stesso scambio.
    `_da_solo` = senza guardare il mercato più grande che il luogo segue (D608: un passo solo)."""
    v = oggetti.derivati(o)["valori"]["valore"]
    nome = o.voce.nome
    if o.voce_id in {x.voce_id for x in oggetti.oggetti_valuta(db)}:
        righe = [Riga(VALORE, f"Base: «{nome}»", f"valore {testo(frazione(v))}", frazione(v))] if v is not None else []
        locale = _cambi(db, luogo).get(o.voce_id)
        if locale is not None:
            valore, c = locale
            righe.append(Riga(VALORE, f"Cambio di {catalogo.nome(db, c.regno_id)}: 1 «{nome}» = {testo(frazione(c.tasso))} "
                              f"«{catalogo.nome(db, c.in_moneta_id)}»", "", valore))
        elif v is None:
            return None
        else:
            valore = frazione(v)
        return Stima(o.voce_id, frazione(v) if v is not None else valore, valore, valuta=True, righe=tuple(righe))
    if v is None:
        return None
    base = frazione(v)
    prima = Riga(VALORE, f"Base: «{nome}»", f"valore {testo(base)}", base)
    mods: list[dict] = _produce_o_cerca(db, luogo, o)
    mods += _del_luogo(db, luogo)
    mods += eventi_luoghi.righe_mercato(db, luogo, o, _categorie(db, o))
    if not _da_solo:
        mods += _segue(db, luogo, o, base, frazione(round(calcolo.calcola(float(base), mods)["valore"], _CIFRE)))
    if ritocco is not None:
        mods.append({"tipo": ritocco.tipo, "effetto": calcolo.IN_CORSO, "valore": ritocco.valore,
                     "origine": {"tipo": "master", "id": None, "nome": f"Ritocco del Master: {ritocco.motivo.strip()}"}})
    esito = calcolo.calcola(float(base), mods)
    righe = [prima, *(Riga(VALORE, calcolo.nome_di(m), calcolo.testo_effetto(m)) for m in esito["applicati"])]
    valore = frazione(round(esito["valore"], _CIFRE))
    if esito["applicati"]:
        aumenta = frazione(round(esito["aumenta"], _CIFRE))
        somma = "le percentuali si sommano: " + _perc(aumenta) if len([m for m in esito["applicati"]
                                                                         if m["tipo"] == "aumenta"]) > 1 else "Valore di mercato"
        righe.append(Riga(VALORE, somma, "", valore))
    pavimento = base * _regola(db, "prezzo_pavimento") / 100
    m = _mercato(db, luogo, o, valore, pavimento, quantita, compra, corso)  # D607: un fattore a parte, dopo il calcolo
    if m is not None:
        spostato = (m[1] / valore - 1) * 100
        righe += m[0]
        return Stima(o.voce_id, base, m[1], pavimento, m[2], False, tuple(righe), spostato)
    sotto = valore < pavimento
    if sotto:
        valore = pavimento
        righe.append(Riga(MERCATO, "Pavimento: il prezzo non scende sotto il "
                          f"{testo(_regola(db, 'prezzo_pavimento'))}% della base", "", valore))
    return Stima(o.voce_id, base, valore, pavimento, sotto, False, tuple(righe))


def valori_nel(db: Session, luogo: Possedimento | None, oggetti_id) -> dict[int, Fraction | None]:
    """**Quanto vale adesso, sul mercato del luogo, una copia di ognuno di questi oggetti** (vuoto = non definito):
    ciò che il registro scrive accanto a uno scambio il cui prezzo non viene da un'anteprima (D610)."""
    out: dict[int, Fraction | None] = {}
    for oid in dict.fromkeys(oggetti_id):
        o = db.get(Oggetto, oid)
        st = valore_di_mercato(db, o, luogo) if o is not None else None
        out[oid] = st.valore if st is not None else None
    return out


# ---------------------------------------------------------------- lo scarto

def commercio(db: Session, p: PT.Portatore) -> Fraction | None:
    """Il Commercio di un portatore: il totale della sua statistica con il flag `commercio`, con i modificatori che
    ha adesso (passive, status, oggetti: D606). Vuoto se non la ha (D6)."""
    from . import serialize  # import locale: la scheda calcolata legge mezzo programma
    riga = rules.emergent(serialize.bearer_input(PT.corpo(p)).get("stats"), flag=FLAG_COMMERCIO)
    return frazione(rules.stat_total(riga)) if riga is not None else None


def scarto(db: Session, agisce: PT.Portatore, controparte: PT.Portatore) -> Scarto:
    """**Lo scarto fra le due parti** (D606): il Commercio della controparte (il suo margine; se non lo ha, il margine
    di base) meno quello di chi agisce (la sua bravura; se non lo ha, nulla), mai sotto il minimo."""
    suo, mio = commercio(db, controparte), commercio(db, agisce)
    base = suo is None
    margine = _regola(db, "commercio_margine_base") if base else suo
    minimo = _regola(db, "commercio_scarto_minimo")
    grezzo = margine - (mio or 0)
    valore = max(minimo, grezzo)
    righe = [Riga(SCARTO, "Margine di base" if base else "Margine: il Commercio della controparte",
                  "+" + testo(margine))]
    if mio is not None:
        righe.append(Riga(SCARTO, "Bravura: il Commercio di chi agisce", "−" + testo(mio)))
    righe.append(Riga(SCARTO, f"Scarto: {testo(grezzo).replace('-', '−')}, " + (
        f"fermo al minimo di {testo(minimo)}" if grezzo < minimo else f"sopra il minimo di {testo(minimo)}"),
        testo(valore) + "%"))
    return Scarto(margine, base, mio, minimo, valore, grezzo < minimo, tuple(righe))
