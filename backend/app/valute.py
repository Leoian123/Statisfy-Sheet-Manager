"""**Pagare in monete** (D605 punto 4, D605-T, D615; tappa 2 del motore economico, D613).

Un importo scritto nella moneta di conto (D323) diventa monete che passano da una borsa a un'altra.

- **Le valute** sono gli oggetti della categoria delle monete della campagna (D325) che hanno un valore: quello scritto
  sulla definizione, o quello della rarità (`oggetti.derivati`). Una valuta senza valore non paga nulla (D6).
- **Un solo arrotondamento**, alla valuta più piccola del catalogo (D615), a sfavore di chi agisce: chi paga agendo
  paga in su, chi incassa agendo incassa in giù.
- **Le monete le sceglie chi paga** (D615): `monete` dice quali. Il programma ne propone una scelta (`proposta`: prima
  le monete grandi fino all'importo esatto; se l'esatto non riesce, una moneta in più) e nulla la impone.
- **Il resto lo dà chi incassa, dalla sua borsa** di prima del pagamento. Se non ha le monete, il pagamento chiede una
  conferma: confermato, chi incassa rende ciò che può e la differenza resta a lui (D615).
- **«Nessuno» è il mondo** (D605): chi paga è vuoto = le monete nascono (`oggetti.dai`; così dà un PNG «dal catalogo»),
  chi incassa è vuoto = le monete spariscono (`oggetti.togli_quantita`). Il mondo ha ogni moneta in corso.
- **Tutto o niente.** `anteprima` non scrive nulla e dice che cosa succederebbe, o perché non si può; `paga` rifà
  l'anteprima e muove le monete dentro un punto di salvataggio. Ogni moneta passa da `oggetti`, con la causa ricevuta:
  il registro lo scrive (D609).

- **Il cambio del luogo** (D605, tappa 4). In uno scambio una moneta vale quanto dice il cambio del regno del luogo
  (`prezzi.cambio_del_luogo`), altrimenti quanto dice la sua definizione: chi chiama passa `cambio`
  ({oggetto_id: valore}) ad `anteprima` e a `paga`, e vale per le monete pagate, per il resto e per l'arrotondamento.

I conti sono frazioni esatte, non numeri con la virgola: 0,05 × 20 fa 1.
Prezzo, scarto, anteprima ed esecuzione di uno scambio: app/prezzi.py e app/scambi.py.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from math import ceil, floor

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import al_posto, oggetti, registro
from . import portatore as PT
from .models import Oggetto, OggettoIstanza

# chi è sfavorito dall'arrotondamento: chi agisce (D605)
PAGA, INCASSA = "paga", "incassa"
AGISCE = (PAGA, INCASSA)


class PagamentoNonValido(ValueError):
    pass


class RestoMancante(PagamentoNonValido):
    """Chi incassa non ha le monete per tutto il resto: serve la conferma di chi paga (D615)."""

    def __init__(self, messaggio: str, piano: "Piano"):
        super().__init__(messaggio)
        self.piano = piano


@dataclass(frozen=True)
class Valuta:
    oggetto_id: int
    nome: str
    valore: Fraction  # nella moneta di conto
    in_corso: bool  # non archiviata


@dataclass(frozen=True)
class Piano:
    """Che cosa succede pagando. `motivo` vuoto = si può; `resto_mancante` più di zero = serve la conferma."""
    importo: Fraction  # chiesto
    unita: Fraction | None  # la valuta più piccola: a lei si arrotonda
    dovuto: Fraction | None  # l'importo arrotondato
    monete: dict[int, int]  # {oggetto_id: quante} da chi paga a chi incassa
    proposta: bool  # le monete le ha proposte il programma
    resto: dict[int, int]  # {oggetto_id: quante} da chi incassa a chi paga
    resto_dovuto: Fraction
    resto_mancante: Fraction  # ciò che chi incassa non riesce a rendere
    motivo: str | None = None

    @property
    def si_puo(self) -> bool:
        return self.motivo is None

    @property
    def serve_conferma(self) -> bool:
        return self.motivo is None and self.resto_mancante > 0


@dataclass(frozen=True)
class Ricchezza:
    """Il valore di ciò che un portatore ha (D610). Vuoto = non definito, mai zero (D6): `totale` è vuoto se ha
    qualcosa e nulla di ciò che ha porta un valore; zero solo se non ha nulla."""
    totale: Fraction | None
    valute: Fraction | None  # delle sole valute
    senza_valore: int  # quante copie non hanno un valore, e non contano
    valute_senza_valore: int


def frazione(v) -> Fraction:
    """Un numero come frazione esatta: 0.05 è un ventesimo."""
    if isinstance(v, Fraction):
        return v
    if isinstance(v, bool) or not isinstance(v, (int, float, Decimal, str)):
        raise PagamentoNonValido("L'importo è un numero.")
    try:
        return Fraction(str(v))
    except (ValueError, ZeroDivisionError):
        raise PagamentoNonValido("L'importo è un numero.") from None


def testo(v: Fraction) -> str:
    """Un importo da leggere: 52,25."""
    return f"{float(v):.6f}".rstrip("0").rstrip(".").replace(".", ",")


def _valore(o: Oggetto) -> Fraction | None:
    v = oggetti.derivati(o)["valori"]["valore"]
    return frazione(v) if v is not None else None


def valute(db: Session, cambio: dict[int, Fraction] | None = None) -> list[Valuta]:
    """Le valute che hanno un valore maggiore di zero, dalla più grande (D325). `cambio` = il valore che alcune
    monete hanno nel luogo dello scambio ({oggetto_id: valore}, D605): prevale su quello della definizione."""
    out = []
    for o in oggetti.oggetti_valuta(db):
        v = (cambio or {}).get(o.voce_id)
        if v is None:
            v = _valore(o)
        if v is not None and v > 0:
            out.append(Valuta(o.voce_id, o.voce.nome, v, o.voce.stato != "archiviata"))
    return sorted(out, key=lambda x: (-x.valore, x.oggetto_id))


def unita(vv: list[Valuta]) -> Fraction | None:
    """La valuta più piccola fra quelle in corso (D615); se nessuna è in corso, fra tutte."""
    scelte = [v.valore for v in vv if v.in_corso] or [v.valore for v in vv]
    return min(scelte) if scelte else None


def _borsa(db: Session, p: PT.Portatore | None) -> dict[int, int] | None:
    """Quante copie di ogni oggetto un portatore può dare (D722: quelle che lo legano no); vuoto (None) per il mondo, che ha ogni moneta in corso."""
    if p is None:
        return None
    pid = PT.corpo(p).portatore_id
    borsa = {o: n for (_, o), n in registro.borse(db, pid).items()}
    sue = list(db.scalars(select(OggettoIstanza).where(OggettoIstanza.portatore_id == pid)))
    ferme = al_posto.legate(db, p, sue)
    for i in sue:
        if i.id in ferme:
            borsa[i.oggetto_id] -= i.quantita
    return borsa


def _ha(borsa: dict[int, int] | None, v: Valuta) -> int | None:
    """Quante monete di una valuta ci sono; None = senza limite (il mondo)."""
    if borsa is None:
        return None if v.in_corso else 0
    return borsa.get(v.oggetto_id, 0)


def _somma(monete: dict[int, int], vv: list[Valuta]) -> Fraction:
    per_id = {v.oggetto_id: v.valore for v in vv}
    return sum((per_id[o] * n for o, n in monete.items()), Fraction(0))


def _elenco(monete: dict[int, int], vv: list[Valuta]) -> str:
    nomi = {v.oggetto_id: v.nome for v in vv}
    return ", ".join(f"{n} × «{nomi.get(o, '?')}»" for o, n in monete.items()) or "nulla"


def _rende(resto: Fraction, vv: list[Valuta], borsa: dict[int, int] | None) -> tuple[dict[int, int], Fraction]:
    """Le monete che rendono `resto`, prima le grandi, senza superarlo: (monete, ciò che manca)."""
    out: dict[int, int] = {}
    for v in vv:
        ha = _ha(borsa, v)
        k = resto // v.valore
        if ha is not None:
            k = min(k, ha)
        if k > 0:
            out[v.oggetto_id] = int(k)
            resto -= k * v.valore
    return out, resto


def _proposta(dovuto: Fraction, vv: list[Valuta], borsa: dict[int, int] | None,
              borsa_verso: dict[int, int] | None) -> dict[int, int] | None:
    """**Le monete che il programma propone**: prima le grandi, fino all'importo esatto. Se l'esatto non riesce, una
    moneta in più: fra le scelte possibili, quella che lascia meno resto non reso, poi quella che paga meno in più.
    None se le monete non bastano. Non prova ogni combinazione: è una proposta, chi paga sceglie (D615)."""
    prese: dict[int, int] = {}
    resta = dovuto
    in_piu: list[dict[int, int]] = []
    for v in vv:
        ha = _ha(borsa, v)
        k = resta // v.valore
        if ha is not None:
            k = min(k, ha)
        if k > 0:
            prese[v.oggetto_id] = int(k)
            resta -= k * v.valore
        if resta > 0 and (ha is None or ha > k):
            in_piu.append({**prese, v.oggetto_id: int(k) + 1})
    if resta == 0:
        return prese
    if not in_piu:
        return None

    def costo(m: dict[int, int]) -> tuple[Fraction, Fraction]:
        sopra = _somma(m, vv) - dovuto
        return _rende(sopra, vv, borsa_verso)[1], sopra
    return min(in_piu, key=costo)


def anteprima(db: Session, da: PT.Portatore | None, verso: PT.Portatore | None, importo, *,
              monete: dict[int, int] | None = None, agisce: str = PAGA,
              cambio: dict[int, Fraction] | None = None) -> Piano:
    """**Che cosa succederebbe pagando**, senza scrivere nulla: quali monete escono, quale resto torna, o perché non
    si può (`Piano.motivo`). `importo` è nella moneta di conto; `monete` sono quelle scelte da chi paga
    ({oggetto_id: quante}; vuoto = la proposta del programma); `agisce` dice chi è sfavorito dall'arrotondamento.
    `da` o `verso` vuoto è il mondo; `cambio` = il valore delle monete nel luogo dello scambio (`valute`). Un dato
    scritto male (importo non positivo, due volte lo stesso portatore) è un
    errore, non un motivo."""
    if agisce not in AGISCE:
        raise PagamentoNonValido(f"Chi agisce è uno fra {', '.join(AGISCE)}.")
    if da is None and verso is None:
        raise PagamentoNonValido("Un pagamento ha almeno una parte: chi paga o chi incassa.")
    if da is not None and verso is not None and PT.corpo(da).portatore_id == PT.corpo(verso).portatore_id:
        raise PagamentoNonValido("Un pagamento va a qualcun altro.")
    imp = frazione(importo)
    if imp <= 0:
        raise PagamentoNonValido("L'importo è maggiore di zero.")
    zero = Fraction(0)

    def no(motivo: str, u=None, dovuto=None, scelte=None) -> Piano:
        return Piano(imp, u, dovuto, dict(scelte or {}), monete is None, {}, zero, zero, motivo)

    vv = valute(db, cambio)
    u = unita(vv)
    if u is None:
        return no("Nessuna valuta ha un valore: scegli la categoria delle monete e dai un valore alle monete (D325).")
    passi = imp / u
    dovuto = (ceil(passi) if agisce == PAGA else floor(passi)) * u
    borsa, borsa_verso = _borsa(db, da), _borsa(db, verso)
    chi = da.name if da is not None else "Il mondo"
    if monete is None:
        if borsa is not None:
            ha = _somma({v.oggetto_id: borsa[v.oggetto_id] for v in vv if borsa.get(v.oggetto_id)}, vv)
            if ha < dovuto:
                return no(f"{chi} non ha abbastanza: ha {testo(ha)} in monete, ne servono {testo(dovuto)}.", u, dovuto)
        scelte = _proposta(dovuto, vv, borsa, borsa_verso)
        if scelte is None:
            return no(f"{chi} non ha le monete per pagare {testo(dovuto)}.", u, dovuto)
    else:
        scelte = {}
        per_id = {v.oggetto_id: v for v in vv}
        for oid, n in monete.items():
            if isinstance(n, bool) or not isinstance(n, int) or n < 0:
                raise PagamentoNonValido("Le monete scelte si contano con numeri interi.")
            if n == 0:
                continue
            v = per_id.get(oid)
            if v is None:
                return no("Fra le monete scelte c'è un oggetto che non è una valuta con un valore (D325).", u, dovuto)
            ha = _ha(borsa, v)
            if ha is not None and ha < n:
                return no(f"{chi} non ha {n} × «{v.nome}»: ne ha {ha}.", u, dovuto)
            scelte[oid] = n
        dato = _somma(scelte, vv)
        if dato < dovuto:
            return no(f"Le monete scelte valgono {testo(dato)}: ne servono {testo(dovuto)}.", u, dovuto, scelte)
    resto_dovuto = _somma(scelte, vv) - dovuto
    resto, manca = _rende(resto_dovuto, vv, borsa_verso)
    return Piano(imp, u, dovuto, scelte, monete is None, resto, resto_dovuto, manca)


def _muovi(db: Session, da: PT.Portatore | None, verso: PT.Portatore | None, oggetto_id: int, n: int,
           causa: registro.Causa, note: list[str] | None) -> None:
    if da is None:
        oggetti.dai(db, PT.corpo(verso), oggetto_id, n, causa=causa, note=note)
    elif verso is None:
        al_posto.togli(db, da, oggetto_id, n, causa=causa, note=note)
    else:
        al_posto.sposta(db, da, verso, oggetto_id, n, aiuta=False, causa=causa, note=note)


def paga(db: Session, da: PT.Portatore | None, verso: PT.Portatore | None, importo, *, causa: registro.Causa,
         monete: dict[int, int] | None = None, agisce: str = PAGA, resto_mancante_accettato: bool = False,
         note: list[str] | None = None, cambio: dict[int, Fraction] | None = None) -> Piano:
    """**Un pagamento**: `importo` (nella moneta di conto) passa da `da` a `verso` in monete, con il resto, tutto o
    niente. Gli argomenti sono quelli di `anteprima`, che qui si rifà sulle borse di adesso. Se non si può,
    `PagamentoNonValido` e nulla si muove; se chi incassa non ha le monete per tutto il resto, `RestoMancante`,
    salvo `resto_mancante_accettato`: allora rende ciò che può (D615). Ritorna il piano eseguito."""
    if not isinstance(causa, registro.Causa):
        raise TypeError("Un pagamento chiede una causa (registro.Causa).")
    p = anteprima(db, da, verso, importo, monete=monete, agisce=agisce, cambio=cambio)
    vv = valute(db, cambio)
    if p.motivo is not None:
        raise PagamentoNonValido(p.motivo)
    if p.resto_mancante > 0 and not resto_mancante_accettato:
        chi = verso.name if verso is not None else "Il mondo"
        raise RestoMancante(f"{chi} non ha le monete per il resto: deve {testo(p.resto_dovuto)}, può rendere "
                            f"{_elenco(p.resto, vv)}; {testo(p.resto_mancante)} resterebbero a lui. "
                            "Serve la conferma di chi paga.", p)
    with db.begin_nested():
        for oid, n in p.monete.items():
            _muovi(db, da, verso, oid, n, causa, note)
        for oid, n in p.resto.items():
            _muovi(db, verso, da, oid, n, causa, note)
    return p


def ricchezza(db: Session, p: PT.Portatore) -> Ricchezza:
    """**Il valore di ciò che un portatore ha**, in moneta di conto: di tutto e delle sole valute. Un oggetto senza
    valore non conta, e si dice quante copie sono (D6)."""
    borsa = _borsa(db, p) or {}
    monete = {o.voce_id for o in oggetti.oggetti_valuta(db)}
    tot = val = None
    senza = val_senza = 0
    for oid, n in sorted(borsa.items()):
        o = db.get(Oggetto, oid)
        v = _valore(o) if o is not None else None
        if v is None:
            senza += n
            val_senza += n if oid in monete else 0
            continue
        tot = (tot or Fraction(0)) + v * n
        if oid in monete:
            val = (val or Fraction(0)) + v * n
    zero = Fraction(0)
    ha_monete = any(o in monete for o in borsa)
    return Ricchezza(tot if borsa else zero, val if ha_monete else zero, senza, val_senza)
