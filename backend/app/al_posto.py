"""**Un'opera al posto della sua base** (D683): quali copie contano come «una Spada di Ferro» quando qualcuno la
chiede, e come si prendono quelle che chi la dà ha scelto. Il solo punto che lo decide: lo usano le offerte, gli scambi
e i pagamenti a scadenza, e chiunque altro chieda a un portatore un oggetto del catalogo.

- **Senza una scelta** si prendono solo le copie di quell'oggetto (`oggetti.copie_di`), mai un'opera.
- **La scelta** (`CopiaIn`) indica le copie per id e quante da ciascuna. Una copia vale se è di chi la dà ed è l'oggetto
  chiesto, o un'opera nata da quello (`Opera.base_id`: la base non è mai un'altra opera). Se le scelte sono meno di
  quelle chieste, il resto sono copie dell'oggetto chiesto; di più è un errore.
- Una copia che passa resta sé stessa: il registro, il valore e il costo sono i suoi, non quelli della base.

**Ciò che si dona e non si vende** (D721): il flag `non_si_vende` sta su una passiva che l'oggetto concede (vale per tutte le sue
copie) o su uno status messo su una copia (vale per quella). In uno scambio, `vende`, quelle copie non passano; in un dono sì.

Sta sopra app/oggetti.py. Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from typing import Iterable

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import catalogo, catena, concessioni, oggetti, registro
from . import lettura_opere as LO
from . import portatore as PT
from . import status_copia as SC
from .models import OggettoIstanza, Opera, Voce

SCELTE_MAX = 200
NON_SI_VENDE = "non_si_vende"


class CopiaIn(BaseModel):
    """Una copia scelta da chi dà: l'istanza, e quante della sua pila."""
    model_config = ConfigDict(extra="forbid")
    istanza_id: int
    quantita: int = Field(1, ge=1, le=oggetti.QUANTITA_MAX)


def opere_di(db: Session, p: PT.Portatore, oggetto_id: int) -> list[OggettoIstanza]:
    """Le copie delle opere nate da un oggetto che un portatore ha: prima quelle nella borsa, poi quelle indossate."""
    return list(db.scalars(select(OggettoIstanza).join(Opera, Opera.oggetto_id == OggettoIstanza.oggetto_id)
                           .where(OggettoIstanza.portatore_id == PT.corpo(p).portatore_id, Opera.base_id == oggetto_id)
                           .order_by(OggettoIstanza.alternativa.is_not(None), OggettoIstanza.id)))


def proponibili(db: Session, p: PT.Portatore, oggetto_id: int) -> list[dict]:
    """Le opere che chi dà può scegliere al posto dell'oggetto chiesto, da mostrare **a chi decide per lui**:
    [{istanza_id, oggetto_id, nome, qualita (il nome, o vuota), quantita, indossata, valore}]."""
    righe = opere_di(db, p, oggetto_id)
    q = qualita(db, {i.oggetto_id for i in righe})
    return [{"istanza_id": i.id, "oggetto_id": i.oggetto_id, "nome": i.oggetto.voce.nome,
             "qualita": q.get(i.oggetto_id), "quantita": i.quantita, "indossata": i.alternativa is not None,
             "valore": oggetti.derivati(i.oggetto)["valori"]["valore"]} for i in righe]


def qualita(db: Session, oggetto_ids: Iterable[int]) -> dict[int, str]:
    """{id dell'opera: il nome della sua qualità}, per chi legge che cosa si dà; solo le opere che ne hanno una."""
    return {k: x["qualita"]["nome"] for k, x in LO.di(db, oggetto_ids, master=False).items() if x["qualita"]}


def suggerimento(db: Session, p: PT.Portatore, oggetto_id: int) -> str:
    """Che cosa dire a chi decide per `p` quando le copie comuni non bastano ma ha opere che valgono lo stesso; vuoto
    se non ne ha."""
    n = sum(i.quantita for i in opere_di(db, p, oggetto_id))
    if not n:
        return ""
    cosa = f"un'opera nata da «{catalogo.nome(db, oggetto_id)}»: vale" if n == 1 \
        else f"{n} opere nate da «{catalogo.nome(db, oggetto_id)}»: valgono"
    return f" Ha però {cosa} lo stesso, se chi la dà la sceglie."


def manca(db: Session, p: PT.Portatore, oggetto_id: int, n: int) -> str:
    """«Kelvin non ha 2 × «Spada di Ferro».», con il suggerimento."""
    return f"{p.name} non ha {n} × «{catalogo.nome(db, oggetto_id)}».{suggerimento(db, p, oggetto_id)}"


def _la_danno(db: Session) -> set[int]:
    """Le voci del catalogo che concedono una passiva con `non_si_vende`: oggetti, o status che da una copia la danno."""
    passive = db.scalars(select(Voce.id).where(Voce.tipo == "abilita", Voce.id.in_(SC.con_flag(db, NON_SI_VENDE)))).all()
    return concessioni.voci_che_danno(db, passive)


def solo_doni(db: Session, oggetto_ids: Iterable[int]) -> set[int]:
    """Gli oggetti del catalogo che si donano e non si vendono, qualunque copia sia (D721)."""
    ids = set(oggetto_ids)
    return ids & _la_danno(db) if ids and SC.con_flag(db, NON_SI_VENDE) else set()


def trattenute(db: Session, copie: Iterable[OggettoIstanza]) -> set[int]:
    """Le copie che si donano e non si vendono: per l'oggetto che sono, o per uno status che hanno addosso (D721)."""
    copie = list(copie)
    con = SC.con_flag(db, NON_SI_VENDE)
    if not con or not copie:
        return set()
    danno, genitori = _la_danno(db), catena.genitori(db)
    out = {i.id for i in copie if i.oggetto_id in danno}
    for copia, righe in SC.di(db, [i.id for i in copie]).items():
        if any((con | danno) & {r.status_id, *catena.catena_di(genitori, r.status_id)} for r in righe):
            out.add(copia)
    return out


def non_si_vende(db: Session, oggetto_id: int) -> str:
    return f"«{catalogo.nome(db, oggetto_id)}» non si vende e non si baratta: si può solo donare."


def vieta_vendita(db: Session, p: PT.Portatore, oggetto_id: int, n: int) -> str | None:
    """Perché `p` non può dare `n` copie comuni in cambio di qualcosa: ne ha abbastanza, ma non tutte si vendono (D721).
    Vuoto = si può, o non le ha (lo dice chi chiama)."""
    if solo_doni(db, [oggetto_id]):
        return non_si_vende(db, oggetto_id)
    copie = oggetti.copie_di(db, p, oggetto_id)
    ferme = trattenute(db, copie)
    libere = sum(i.quantita for i in copie if i.id not in ferme)
    if ferme and libere < n <= sum(i.quantita for i in copie):
        return non_si_vende(db, oggetto_id) + (f" {p.name} ne ha {libere} che si {'può' if libere == 1 else 'possono'} vendere." if libere else "")
    return None


def scelte(db: Session, p: PT.Portatore, oggetto_id: int, n: int,
           copie: Iterable[CopiaIn]) -> list[tuple[OggettoIstanza, int]]:
    """Le copie scelte, controllate: di `p`, dell'oggetto giusto o di un'opera nata da quello, non più di quante ne ha
    la pila e non più di `n` in tutto. Non muove nulla."""
    nome = catalogo.nome(db, oggetto_id)
    out: list[tuple[OggettoIstanza, int]] = []
    viste: set[int] = set()
    for c in copie:
        ist = oggetti.istanza(db, c.istanza_id)
        if ist is None or ist.portatore_id != PT.corpo(p).portatore_id:
            raise oggetti.OggettoNonValido(f"Una delle copie scelte non è di {p.name}: scegli di nuovo.")
        if ist.id in viste:
            raise oggetti.OggettoNonValido("La stessa copia è scelta due volte.")
        viste.add(ist.id)
        opera = db.get(Opera, ist.oggetto_id)
        if ist.oggetto_id != oggetto_id and (opera is None or opera.base_id != oggetto_id):
            raise oggetti.OggettoNonValido(f"«{ist.oggetto.voce.nome}» non è «{nome}», né un'opera nata da quello.")
        if c.quantita > ist.quantita:
            raise oggetti.OggettoNonValido(f"«{ist.oggetto.voce.nome}»: la pila ha {ist.quantita} copie, non {c.quantita}.")
        out.append((ist, c.quantita))
    tot = sum(q for _, q in out)
    if tot > n:
        raise oggetti.OggettoNonValido(f"Di «{nome}» ne servono {n}: ne hai scelte {tot}.")
    return out


def prendi(db: Session, p: PT.Portatore, oggetto_id: int, n: int, copie: Iterable[CopiaIn] = (), *,
           aiuta: bool = True, vende: bool = False) -> list[tuple[OggettoIstanza, int]]:
    """**Da quali copie esce «`n` × un oggetto»**, e quante da ciascuna: quelle scelte, poi le comuni, come le sceglie
    `oggetti`. Se non bastano, errore; con `aiuta` il messaggio dice se ci sono opere da scegliere (solo se lo legge chi
    decide per `p`). Con `vende` (in cambio si riceve qualcosa) le copie che si possono solo donare non escono (D721).
    Non muove nulla."""
    out = scelte(db, p, oggetto_id, n, copie)
    if vende and (ferme := trattenute(db, [i for i, _ in out])):
        raise oggetti.OggettoNonValido(non_si_vende(db, next(i.oggetto_id for i, _ in out if i.id in ferme)))
    gia = {i.id: q for i, q in out}
    resta = n - sum(gia.values())
    if resta <= 0:
        return out
    impegnate = dict(gia)
    if vende:
        if perche := vieta_vendita(db, p, oggetto_id, resta):
            raise oggetti.OggettoNonValido(perche)
        sue = oggetti.copie_di(db, p, oggetto_id)
        ferme = trattenute(db, sue)
        impegnate.update({i.id: i.quantita for i in sue if i.id in ferme})
    try:
        comuni = oggetti._giro(db, p, oggetto_id, resta, impegnate)
    except oggetti.OggettoNonValido as e:
        raise oggetti.OggettoNonValido(f"{e}{suggerimento(db, p, oggetto_id) if aiuta and not gia else ''}") from None
    for i, q in comuni:
        gia[i.id] = gia.get(i.id, 0) + (i.quantita if q is None else q)
    istanze = {i.id: i for i, _ in [*out, *comuni]}
    return [(istanze[k], q) for k, q in gia.items()]


def sposta(db: Session, da: PT.Portatore, verso: PT.Portatore, oggetto_id: int, n: int, copie: Iterable[CopiaIn] = (), *,
           causa: registro.Causa, note: list[str] | None = None, aiuta: bool = True, vende: bool = False) -> None:
    """Come `oggetti.sposta_quantita`, con le copie scelte da chi dà."""
    verso = PT.corpo(verso)
    for ist, q in prendi(db, da, oggetto_id, n, copie, aiuta=aiuta, vende=vende):
        oggetti.sposta(db, ist.id, verso, q, causa=causa, note=note)


def togli(db: Session, p: PT.Portatore, oggetto_id: int, n: int, copie: Iterable[CopiaIn] = (), *,
          causa: registro.Causa, note: list[str] | None = None) -> None:
    """Come `oggetti.togli_quantita`, con le copie scelte da chi dà."""
    for ist, q in prendi(db, p, oggetto_id, n, copie):
        oggetti.togli(db, ist.id, q, causa=causa, note=note)
