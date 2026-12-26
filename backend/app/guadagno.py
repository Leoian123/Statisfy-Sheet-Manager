"""**Il guadagno è una lettura del registro** (D610, D605-T; tappa 7 del motore economico, D613).

Una funzione sola, `conto`, rilegge i movimenti di un portatore **nell'ordine di scrittura** (mai dell'ora: l'orologio
può tornare indietro, D269) e ne ricava due cose:
- i **fatti**: per ogni scambio, o movimento fuori da uno scambio, quanto conta in ognuna delle `GRANDEZZE`;
- il **costo di ciò che ha** (`Costo`): ciò che ha pagato per averlo; per un dono o un bottino, il suo valore.

Come si legge un fatto, dal lato del portatore (le monete sono il prezzo, il resto è merce):
- **ha dato merce e ricevuto** monete o altra merce: una vendita. L'incassato conta al massimo il valore di mercato di
  ciò che ha dato; una copia senza un valore non ha un massimo e non conta (D6), e nemmeno una dal costo non definito;
- **ha ricevuto merce e dato** monete o altra merce: un acquisto. Ciò che ha dato è il costo di ciò che ha ricevuto. Un
  baratto è una vendita e un acquisto insieme;
- **ha ricevuto senza dare merce né pagare** (una paga, un dono, un bottino): ricevuto senza dare oggetti;
- **ha pagato senza ricevere merce** (una paga, un affitto, un tributo): pagato senza ricevere oggetti.

Gli scambi annullati e i loro annullamenti si elidono (`registro.fuori_conto`): si legge come se non ci fossero stati.
Una **rettifica** non è né un'entrata né un'uscita: le copie che porta entrano al loro valore. Il valore di una copia
è quello scritto sul movimento; vuoto = non definito, mai zero (D6). Il valore **di mercato** c'è dalla revisione 0154:
una merce venduta prima non ha un massimo che si conosca, e non conta (D632).

**`costo_medio` è una memoria di questa lettura** (D605-T): si aggiorna a ogni movimento (`dopo_un_movimento`) e alla
chiusura di uno scambio (`dopo_uno_scambio`), con la stessa funzione che rilegge il registro (`_leggi`). `ricostruisci`
la rifà da capo e `differenze` dice dove non coincide. Tutto il resto non scrive nulla.

Le voci del guadagno, che danno un nome e una formula a queste grandezze, sono in app/voci_guadagno.py.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from . import oggetti, registro
from .models import CostoMedio, Movimento, Portatore, Scambio
from .valute import frazione
from .voci_guadagno import COSTO_VENDUTO, GRANDEZZE, INCASSATO, PAGATO, RICEVUTO, SPESO

LAVORO = "lavoro"


@dataclass
class Costo:
    """Il costo delle copie di un oggetto che un portatore ha: `copie` dal costo noto, che insieme sono costate
    `totale`, e `ignote`, il cui costo non è definito (D6)."""
    copie: int = 0
    totale: Fraction = Fraction(0)
    ignote: int = 0

    @property
    def medio(self) -> Fraction | None:
        return self.totale / self.copie if self.copie else None

    def entra(self, n: int, uno: Fraction | None) -> None:
        if uno is None:
            self.ignote += n
        else:
            self.copie += n
            self.totale += uno * n

    def esce(self, n: int) -> tuple[int, Fraction]:
        """Escono `n` copie, prima quelle dal costo noto, al costo medio: (quante dal costo noto, quanto erano
        costate)."""
        note = min(n, self.copie)
        costo = self.totale * note / self.copie if note else Fraction(0)
        self.copie -= note
        self.totale -= costo
        self.ignote = max(0, self.ignote - (n - note))
        return note, costo


@dataclass
class Fatto:
    """Uno scambio, o un movimento fuori da uno scambio, come conta per il portatore. `ora` = la sua ora di gioco
    (vuota = non si sa); `fuori` = le copie vendute che non contano, perché senza un valore o senza un costo."""
    ora: int | None
    scambio_id: int | None
    movimenti: list[Movimento]
    grandezze: dict[str, Fraction] = field(default_factory=dict)
    fuori: int = 0

    def aggiunge(self, grandezza: str, v: Fraction) -> None:
        if v:
            self.grandezze[grandezza] = self.grandezze.get(grandezza, Fraction(0)) + v


@dataclass
class Conto:
    fatti: list[Fatto]
    costi: dict[int, Costo]

    def nel_periodo(self, da_ora: int | None) -> list[Fatto]:
        """I fatti dopo `da_ora`; vuoto = da sempre. Un fatto senza ora conta solo da sempre."""
        return [f for f in self.fatti if da_ora is None or (f.ora is not None and f.ora > da_ora)]

    def somme(self, da_ora: int | None = None) -> dict[str, Fraction]:
        """Quanto vale ogni grandezza nel periodo."""
        out = {g: Fraction(0) for g in GRANDEZZE}
        for f in self.nel_periodo(da_ora):
            for g, v in f.grandezze.items():
                out[g] += v
        return out


def _di_mercato(m: Movimento, moneta: bool = False) -> Fraction | None:
    """Quanto valeva una copia sul mercato quando si è mossa: il solo punto che lo dice. Una moneta di un movimento
    scritto prima della 0154 vale quanto diceva la sua definizione: una paga di allora resta una paga."""
    v = m.valore_mercato
    if v is None and moneta:
        v = m.valore
    return frazione(v) if v is not None else None


def _valgono(mm: list[Movimento]) -> Fraction | None:
    """Quanto valgono insieme; vuoto se anche una sola copia non ha un valore."""
    tot = Fraction(0)
    for m in mm:
        v = _di_mercato(m)
        if v is None:
            return None
        tot += v * m.quantita
    return tot


def _entrano(costi: dict[int, Costo], mm: list[Movimento], pagato: Fraction | None) -> None:
    """La merce ricevuta entra al suo costo: `pagato` diviso secondo il valore di ogni copia. Se il costo non è
    definito, o non si sa come dividerlo fra oggetti diversi, le copie entrano senza un costo."""
    valore = _valgono(mm)
    copie = sum(m.quantita for m in mm)
    uno_solo = len({m.oggetto_id for m in mm}) == 1
    for m in mm:
        if pagato is None:
            uno = None
        elif uno_solo:
            uno = pagato / copie
        elif valore:
            uno = pagato * _di_mercato(m) / valore
        else:
            uno = None
        costi.setdefault(m.oggetto_id, Costo()).entra(m.quantita, uno)


def _entrano_al_valore(costi: dict[int, Costo], mm: list[Movimento]) -> Fraction:
    """Un dono, un bottino: ogni copia costa il suo valore. Ritorna quanto valgono quelle che ne hanno uno."""
    tot = Fraction(0)
    for m in mm:
        v = frazione(m.valore) if m.valore is not None else None
        costi.setdefault(m.oggetto_id, Costo()).entra(m.quantita, v)
        tot += (v or 0) * m.quantita
    return tot


def _leggi(f: Fatto, pid: int, monete: set[int], costi: dict[int, Costo]) -> None:
    entra = [m for m in f.movimenti if m.a_portatore_id == pid]
    esce = [m for m in f.movimenti if m.da_portatore_id == pid]
    rettifica = f.scambio_id is None and f.movimenti[0].causa == registro.RETTIFICA_TIPO
    soldi = sum(((_di_mercato(m, moneta=True) or 0) * m.quantita * (1 if m.a_portatore_id == pid else -1)
                 for m in f.movimenti if m.oggetto_id in monete), Fraction(0))
    presa = [m for m in entra if m.oggetto_id not in monete]
    data = [m for m in esce if m.oggetto_id not in monete]
    if rettifica:
        _entrano_al_valore(costi, presa)
        for m in data:
            costi.setdefault(m.oggetto_id, Costo()).esce(m.quantita)
        return
    if f.scambio_id is None and f.movimenti[0].causa == LAVORO:
        # D656: i materiali lasciano il loro costo nell'opera, e l'opera entra con il costo che il lavoro ha scritto. Non è
        # una vendita né un dono: non conta come guadagno
        for m in data:
            costi.setdefault(m.oggetto_id, Costo()).esce(m.quantita)
        for m in presa:
            costi.setdefault(m.oggetto_id, Costo()).entra(m.quantita, None if m.costo is None else frazione(m.costo))
        return
    # ciò che ha avuto in cambio della merce data, e ciò che ha dato in cambio di quella presa
    valore_presa, valore_data = _valgono(presa), _valgono(data)
    venduta = bool(data) and (soldi > 0 or bool(presa))
    comprata = bool(presa) and (soldi < 0 or bool(data))
    if data:
        avuto = max(soldi, Fraction(0)) + sum(((_di_mercato(m) or 0) * m.quantita for m in presa), Fraction(0))
        noto = sum(((_di_mercato(m) or 0) * m.quantita for m in data), Fraction(0))
        quota = min(Fraction(1), avuto / noto) if noto else Fraction(0)  # al massimo il valore di mercato
        for m in data:
            v = _di_mercato(m)
            note, costo = costi.setdefault(m.oggetto_id, Costo()).esce(m.quantita)
            if not venduta:
                continue
            if v is None:
                f.fuori += m.quantita
                continue
            f.fuori += m.quantita - note
            f.aggiunge(INCASSATO, v * note * quota)
            f.aggiunge(COSTO_VENDUTO, costo)
    if comprata:
        pagato = max(-soldi, Fraction(0))
        f.aggiunge(SPESO, pagato + (valore_data or 0))
        _entrano(costi, presa, None if valore_data is None else pagato + valore_data)
    elif presa:
        f.aggiunge(RICEVUTO, _entrano_al_valore(costi, presa) + max(soldi, Fraction(0)))
    elif soldi > 0 and not data:
        f.aggiunge(RICEVUTO, soldi)
    if soldi < 0 and not presa:
        f.aggiunge(PAGATO, -soldi)


def _monete(db: Session) -> set[int]:
    return {o.voce_id for o in oggetti.oggetti_valuta(db)}


def conto(db: Session, portatore_id: int) -> Conto:
    """**Il registro di un portatore riletto da capo**: i suoi fatti e il costo di ciò che ha. Vale per ogni
    portatore. Non scrive nulla."""
    monete = _monete(db)
    fuori = registro.fuori_conto(db)
    fatti: list[Fatto] = []
    per_scambio: dict[int, Fatto] = {}
    ore = dict(db.execute(select(Scambio.id, Scambio.ora_gioco).where(or_(
        Scambio.agisce_portatore_id == portatore_id, Scambio.controparte_portatore_id == portatore_id))).all())
    for m in db.scalars(select(Movimento).where(or_(Movimento.da_portatore_id == portatore_id,
                                                    Movimento.a_portatore_id == portatore_id)).order_by(Movimento.id)):
        if m.scambio_id is None:
            fatti.append(Fatto(m.ora_gioco, None, [m]))
        elif m.scambio_id in fuori:
            continue
        elif m.scambio_id in per_scambio:
            per_scambio[m.scambio_id].movimenti.append(m)
        else:
            f = per_scambio[m.scambio_id] = Fatto(ore.get(m.scambio_id, m.ora_gioco), m.scambio_id, [m])
            fatti.append(f)
    costi: dict[int, Costo] = {}
    for f in fatti:
        _leggi(f, portatore_id, monete, costi)
    return Conto(fatti, {o: c for o, c in costi.items() if c.copie or c.ignote})


# ---------------------------------------------------------------- la memoria del costo

def costi_di(db: Session, portatore_id: int, oggetti_id=None) -> dict[int, Costo]:
    """Il costo di ciò che un portatore ha, dalla memoria (`costo_medio`)."""
    q = select(CostoMedio).where(CostoMedio.portatore_id == portatore_id)
    if oggetti_id is not None:
        q = q.where(CostoMedio.oggetto_id.in_(set(oggetti_id)))
    return {r.oggetto_id: Costo(r.copie, frazione(r.costo), r.ignote) for r in db.scalars(q)}


def _scrivi(db: Session, portatore_id: int, costi: dict[int, Costo]) -> None:
    """I costi degli oggetti in `costi` diventano le righe della memoria; chi non ha più copie non ha una riga."""
    for oid, c in costi.items():
        r = db.get(CostoMedio, (portatore_id, oid))
        if not (c.copie or c.ignote):
            if r is not None:
                db.delete(r)
            continue
        if r is None:
            r = CostoMedio(portatore_id=portatore_id, oggetto_id=oid)
            db.add(r)
        r.copie, r.costo, r.ignote = c.copie, float(max(c.totale, Fraction(0))), c.ignote
    db.flush()


def _aggiorna(db: Session, portatore_id: int, f: Fatto) -> None:
    """Un fatto appena avvenuto cambia il costo di ciò che il portatore ha: la stessa lettura di `conto`."""
    toccati = {m.oggetto_id for m in f.movimenti}
    costi = costi_di(db, portatore_id, toccati)
    _leggi(f, portatore_id, _monete(db), costi)
    _scrivi(db, portatore_id, costi)


def _parti(mm: list[Movimento]) -> list[int]:
    return sorted({p for m in mm for p in (m.da_portatore_id, m.a_portatore_id) if p is not None})


def dopo_un_movimento(db: Session, m: Movimento) -> None:
    """Un movimento fuori da uno scambio è stato scritto (`registro.scrivi`)."""
    for pid in _parti([m]):
        _aggiorna(db, pid, Fatto(m.ora_gioco, None, [m]))


def dopo_uno_scambio(db: Session, s: Scambio) -> None:
    """**Uno scambio si è chiuso**: il costo di ciò che le parti hanno cambia. Un annullamento toglie un fatto dalla
    storia, e la memoria si rifà da capo; così anche se fra i movimenti dello scambio se n'è scritto un altro (la voce
    data con l'offerta ha portato un oggetto): l'ordine di scrittura è quello della ricostruzione."""
    mm = registro.movimenti_di(db, s.id)
    for pid in _parti(mm):
        altri = db.scalar(select(Movimento.id).where(
            Movimento.id > mm[0].id, or_(Movimento.da_portatore_id == pid, Movimento.a_portatore_id == pid),
            or_(Movimento.scambio_id.is_(None), Movimento.scambio_id != s.id)).limit(1))
        if s.annulla_scambio_id is not None or altri is not None:
            ricostruisci(db, pid)
        else:
            _aggiorna(db, pid, Fatto(s.ora_gioco, s.id, mm))


def ricostruisci(db: Session, portatore_id: int | None = None) -> None:
    """**La memoria del costo rifatta da capo dal registro**, nell'ordine di scrittura: di un portatore, o di tutti."""
    ids = [portatore_id] if portatore_id is not None else list(db.scalars(select(Portatore.id).order_by(Portatore.id)))
    for pid in ids:
        db.execute(delete(CostoMedio).where(CostoMedio.portatore_id == pid)
                   .execution_options(synchronize_session="fetch"))
        _scrivi(db, pid, conto(db, pid).costi)


def differenze(db: Session, portatore_id: int | None = None) -> list[dict]:
    """Dove la memoria e il registro riletto da capo non dicono lo stesso costo: [{portatore_id, oggetto_id, memoria,
    registro}], ognuno (copie, costo, ignote). Vuoto = coincidono, a meno di un milionesimo."""
    ids = [portatore_id] if portatore_id is not None else list(db.scalars(select(Portatore.id).order_by(Portatore.id)))
    out = []
    for pid in ids:
        a, b = costi_di(db, pid), conto(db, pid).costi
        for oid in sorted(set(a) | set(b)):
            x, y = a.get(oid, Costo()), b.get(oid, Costo())
            if (x.copie, x.ignote) != (y.copie, y.ignote) \
                    or abs(x.totale - y.totale) > max(Fraction(1), abs(y.totale)) / 10 ** 6:
                out.append({"portatore_id": pid, "oggetto_id": oid,
                            "memoria": (x.copie, float(x.totale), x.ignote),
                            "registro": (y.copie, float(y.totale), y.ignote)})
    return out


def _monete_cambiate(db: Session, diverse: set[int]) -> None:
    """Quegli oggetti sono diventati monete, o non lo sono più (`oggetti.se_cambiano_le_monete`): una moneta non ha un
    costo, quindi la memoria di chi ne ha mosse si rifà."""
    righe = db.execute(select(Movimento.da_portatore_id, Movimento.a_portatore_id)
                       .where(Movimento.oggetto_id.in_(diverse)).distinct()).all()
    for pid in sorted({p for r in righe for p in r if p is not None}):
        ricostruisci(db, pid)


def riempi_se_vuota(db: Session) -> bool:
    """Il primo avvio dopo la revisione 0154: la memoria nasce vuota e il registro c'è già. Vero = l'ha riempita."""
    if db.scalar(select(CostoMedio.oggetto_id).limit(1)) is not None or db.scalar(select(Movimento.id).limit(1)) is None:
        return False
    ricostruisci(db)
    return True


# il registro e gli oggetti stanno sotto il guadagno: lo avvisano, senza importarlo
registro.registra_costo(dopo_un_movimento, _monete_cambiate)
