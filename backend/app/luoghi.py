"""**Che cosa si vede di un luogo** (D595; D595-T, revisione 0148). Un luogo è un possedimento, e ha quattro parti, ognuna
con il suo grado: il luogo in sé (che esiste, e il suo nome), dove si trova, chi lo tiene, i suoi numeri. Il grado lo
dice la visione (app/visione.py); qui si dice **che cosa passa** a ogni grado (`GRADI`, `letto`).

**Al presente di chi guarda** (D592): di chi è indietro nel tempo si leggono la posizione e chi lo teneva al suo giorno,
dalla loro storia. I numeri, l'amministratore e la descrizione non hanno una storia: si leggono come sono adesso, e
l'amministratore di allora non si dice.

La mappa di un PG non sta qui: è ciò che ricorda (app/mappa.py). Nessuna funzione qui scrive.
"""
from __future__ import annotations

import math
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from . import catalogo, png_nomi, presenti, regni, tempo, visione
from . import organizzazioni as OR
from . import portatore as PT
from .models import (_CAMPI_LUOGO, Character, Npc, Possedimento, PossedimentoMisura, PossedimentoPosizione, Regno,
                     RegnoEvento, Seggio, Visione)

CAMPI = _CAMPI_LUOGO
NOMI = visione.NOMI_LUOGO
# che cosa si sa a ogni grado, come lo legge il Master quando sceglie (la scala è quella della visione)
GRADI = {
    "": ("Niente", "Che esiste, e il nome", "Anche che tipo di luogo è", "Anche la descrizione", "Tutto"),
    "dove": ("Niente", "Su quale piano del mondo", "Anche dentro quale altro luogo", "Il punto esatto", "Tutto"),
    "governo": ("Niente", "Se qualcuno lo tiene", "Che genere di padrone ha", "Chi lo tiene", "Anche chi lo amministra"),
    "numeri": ("Niente", "Quali numeri ha", "All'incirca", "I valori esatti", "Tutto"),
}
SEGNAPOSTO = png_nomi.SEGNAPOSTO


def gradi(lettore: visione.Lettore, p: Possedimento) -> dict[str, int]:
    """{parte: grado} di ciò che chi guarda vede adesso del luogo."""
    return {c: g for c in CAMPI if (g := lettore.grado(p, c)) > visione.NULLA}


def _numero(v: float) -> str:
    v = round(v, 2)
    t = f"{v:,.2f}".rstrip("0").rstrip(".") if v != int(v) else f"{int(v):,}"
    return t.translate(str.maketrans(",.", ".,"))


def _circa(v: float) -> str:
    """Un numero all'incirca: fra quali potenze di dieci sta."""
    if abs(v) < 1:
        return "nessuno" if v == 0 else "meno di 1"
    k = 10 ** math.floor(math.log10(abs(v)) + 1e-9)
    segno = "meno " if v < 0 else ""
    return f"{segno}da {_numero(k)} a {_numero(k * 10)}"


class Vista:
    """Ciò che `oss` sa dire dei luoghi: i PNG, i regni e gli altri luoghi con i nomi che conosce, alla sua ora."""

    def __init__(self, db: Session, oss: Any):
        self.db, self.nomi = db, png_nomi.Nomi(db, oss)
        self.lettore = self.nomi.lettore
        self.ignoti = self.lettore.regni_ignoti()
        self.ora = presenti.ora_di(db, oss)
        self.indietro = self.ora < tempo.ora_di_gioco(db)

    def nome(self, p: Possedimento) -> str:
        return p.nome if self.lettore.grado(p) >= visione.ESISTE else SEGNAPOSTO

    def _chi(self, tipo: str, x: Any) -> str:
        if isinstance(x, Npc):
            return self.nomi(x)
        if isinstance(x, Regno) and x.voce_id in self.ignoti:
            return SEGNAPOSTO
        e = regni.entita_api(self.db, tipo, x)
        return regni.maschera(e["nome"], self.ignoti)

    def _dove(self, p: Possedimento, g: int) -> str:
        pos = self.db.scalar(select(PossedimentoPosizione).where(
            PossedimentoPosizione.possedimento_id == p.id, PossedimentoPosizione.da_ora <= self.ora,
            or_(PossedimentoPosizione.a_ora.is_(None), PossedimentoPosizione.a_ora > self.ora))
            .order_by(PossedimentoPosizione.da_ora.desc(), PossedimentoPosizione.id.desc()).limit(1))
        out = []
        if pos is not None:
            punto = f" ({pos.x:g}, {pos.y:g})" if g >= visione.ESATTO else ""
            out.append(f"{catalogo.nome(self.db, pos.piano_id) or 'Un piano senza nome'}{punto}")
        c = self.db.get(Possedimento, p.contenitore_id) if p.contenitore_id and g >= visione.MINIMO else None
        if c is not None:
            n = self.nome(c)
            out.append(f"dentro {n}" if n != SEGNAPOSTO else "dentro un luogo che non conosce")
        t = ", ".join(out)
        return t[:1].upper() + t[1:]

    def _titolare(self, p: Possedimento) -> tuple[str | None, Any, str]:
        """(tipo, chi, il nome di allora) di chi lo teneva all'ora di chi guarda: prima del primo passaggio che per lui
        deve ancora accadere."""
        if self.indietro:
            e = self.db.scalar(select(RegnoEvento).where(
                RegnoEvento.genere == "passaggio", RegnoEvento.possedimento_id == p.id, RegnoEvento.ora_gioco > self.ora)
                .order_by(RegnoEvento.ora_gioco, RegnoEvento.id).limit(1))
            if e is not None:
                da = (e.dati or {}).get("da")
                if not da:
                    return None, None, ""
                return da["tipo"], self.db.get(regni.TITOLARI[da["tipo"]], da["id"]), e.da_nome
        tipo, x = regni.titolare_di(self.db, p)
        return tipo, x, ""

    def _governo(self, p: Possedimento, g: int) -> str:
        tipo, x, allora = self._titolare(p)
        if tipo is None:
            out = "Non lo tiene nessuno."
        elif g < visione.MINIMO:
            out = "Qualcuno lo tiene."
        elif g < visione.ESATTO:
            genere = {"creatura": "una creatura", "regno": "un'organizzazione"}.get(tipo, "una persona")
            if isinstance(x, Regno) and x.voce_id not in self.ignoti:
                genere += f" ({catalogo.nome(self.db, x.tipo_id)})"
            out = f"Lo tiene {genere}."
        else:
            out = f"Lo tiene {self._chi(tipo, x) if x is not None else allora or SEGNAPOSTO}."
            if p.capitale and not self.indietro:
                out += " È la sua capitale."
        if g >= visione.INTERO and not self.indietro:
            tipo, x = regni.amministratore_di(self.db, p)
            if x is not None:
                out += f" Lo amministra {self._chi(tipo, x)}."
        return out

    def _numeri(self, p: Possedimento, g: int) -> str:
        righe = sorted((catalogo.nome(self.db, m.misura_id) or "?", m.valore) for m in self.db.scalars(
            select(PossedimentoMisura).where(PossedimentoMisura.possedimento_id == p.id)))
        if g < visione.MINIMO:
            return ", ".join(n for n, _ in righe)
        return ", ".join(f"{n}: {_numero(v) if g >= visione.ESATTO else _circa(v)}" for n, v in righe)

    def _in_se(self, p: Possedimento, g: int) -> str:
        out = [catalogo.nome(self.db, p.tipo_id) or ""] if g >= visione.MINIMO else []
        if g >= visione.ESATTO and p.descrizione:
            out.append(p.descrizione)
        return ". ".join(x for x in out if x)

    def letto(self, p: Possedimento, g: dict[str, int]) -> dict[str, tuple[int, dict]]:
        """{parte: (grado, valore)} del luogo a quei gradi, come lo tiene un ricordo. Una parte di cui non c'è nulla da
        dire (nessuna posizione, nessun numero) manca."""
        leggi = {"": self._in_se, "dove": self._dove, "governo": self._governo, "numeri": self._numeri}
        out: dict[str, tuple[int, dict]] = {}
        for c in CAMPI:
            if g.get(c, 0) > visione.NULLA:
                t = leggi[c](p, g[c])
                if t or c == "":
                    out[c] = (g[c], {"testo": t} if t else {})
        return out


def chi_puo_vederlo(db: Session, p: Possedimento) -> list[Character | Npc]:
    """I PG e i PNG che possono vedere qualcosa del luogo per una via che può finire: un permesso del Master, loro o di
    una loro organizzazione; tenerlo o amministrarlo; averci la sede."""
    chi = {p.portatore_id, p.amm_portatore_id}
    if p.amm_seggio_id is not None:
        chi.add(db.get(Seggio, p.amm_seggio_id).portatore_id)
    orgs = set(db.scalars(select(Regno.voce_id).where(Regno.sede_id == p.id)))
    for v in db.scalars(select(Visione).where(Visione.di_possedimento_id == p.id)):
        chi.add(v.portatore_id)
        if v.regno_id is not None:
            orgs.add(v.regno_id)
    persone = [x for i in chi if i is not None and (x := PT.entita(db, i)) is not None]
    persone += [x for o in orgs for x in OR.membri(db, db.get(Regno, o))]
    unici = {PT.corpo(x).portatore_id: PT.corpo(x) for x in persone if isinstance(x, (Character, Npc))}
    return [unici[k] for k in sorted(unici)]


def dell_organizzazione(db: Session, org: Regno) -> list[Possedimento]:
    """I luoghi che i membri vedono perché ne fanno parte: la sede e quelli che il Master le ha fatto vedere."""
    ids = set(db.scalars(select(Visione.di_possedimento_id).where(Visione.regno_id == org.voce_id,
                                                                  Visione.di_possedimento_id.is_not(None))))
    if org.sede_id is not None:
        ids.add(org.sede_id)
    return [p for i in sorted(ids) if (p := db.get(Possedimento, i)) is not None]
