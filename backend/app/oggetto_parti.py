"""**Il testo dell'oggetto a parti** (D507, revisione 0122; tavolo simulato del 7 dicembre: una lettera cifrata, più
analisi dello stesso oggetto, una nota segreta).

La descrizione della voce è il testo che tutti leggono. Una **parte** (`oggetto_parte`, del catalogo: tutte le copie
della definizione hanno le stesse parti) si legge a una condizione:
- **un'abilità a un grado minimo** di chi legge (`abilita_id`, `grado_min`; vuoto = 1), per id: il grado è quello con
  cui il portatore ha l'abilità (`pg_abilita.grado_abilita`: sua o concessa da una fonte, con i blocchi), come
  `pg_abilita.grado_con_flag`;
- **una rivelazione del Master** a un PG (o a un PNG, a un'organizzazione): una riga della visione sul dato `parte`,
  scritta da «Rivela a…» come per i PNG e le missioni (D354, D373). La rivelazione è di chi legge, non della copia:
  il PG che l'ha letta la sa anche se la copia passa a un altro (la visione guarda sempre un osservatore).
Le due condizioni sono due fonti della visione (app/visione.py, l'unico lettore): l'abilità è «esserne parte»,
la rivelazione è la riga del Master, che vince su tutto (anche una riga a «non lo sa» la nega a chi ha l'abilità).

**Come si compone il testo letto** (`componi`): si parte dalla descrizione; le parti si leggono in ordine (`ordine`,
poi `id`); una parte letta **si aggiunge** al testo letto fin lì oppure **lo sostituisce** (`modo`); una parte non
letta si salta. Il messaggio cifrato è la descrizione; la parte «sostituisce» con l'abilità di decifrare è il testo
in chiaro. Più analisi sono più parti che «si aggiungono».

Chi legge è il portatore della copia: il PG nella sua scheda, il PNG o l'esemplare nelle copie che il Master guarda.
Il giocatore riceve solo il testo che il suo PG legge adesso (`descrizione`); il Master riceve in più tutte le parti
con le loro condizioni e se il portatore le legge (`parti`). Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from typing import Any, Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import _MODI_PARTE, Abilita, Character, CreaturaIstanza, Npc, Oggetto, OggettoParte, Voce

MODI = _MODI_PARTE
AGGIUNGE, SOSTITUISCE = MODI
PARTI_MAX = 50  # quante parti ha al più un oggetto
TESTO_MAX = 4000  # come la descrizione di una voce
GRADO_MAX = 99  # come il grado di una concessione (app/concessioni.py)
SEPARATORE = "\n\n"


class ParteNonValida(ValueError):
    pass


def _oggetto(db: Session, oggetto_id) -> Oggetto:
    o = db.get(Oggetto, oggetto_id) if isinstance(oggetto_id, int) and not isinstance(oggetto_id, bool) else None
    if o is None:
        raise ParteNonValida(f"Oggetto non trovato: {oggetto_id}.")
    return o


def di(db: Session, oggetto_ids: Iterable[int]) -> dict[int, list[OggettoParte]]:
    """{oggetto_id: [parti in ordine]} degli oggetti indicati (solo quelli che ne hanno)."""
    ids = sorted(set(oggetto_ids))
    out: dict[int, list[OggettoParte]] = {}
    if ids:
        q = select(OggettoParte).where(OggettoParte.oggetto_id.in_(ids)).order_by(
            OggettoParte.oggetto_id, OggettoParte.ordine, OggettoParte.id)
        for p in db.scalars(q):
            out.setdefault(p.oggetto_id, []).append(p)
    return out


def nome_di(db: Session, parte: OggettoParte) -> str:
    """Come la visione nomina una parte: «Lettera sigillata», parte 2."""
    v = db.get(Voce, parte.oggetto_id)
    return f"«{v.nome if v else parte.oggetto_id}», parte {parte.ordine}"


def grado_di(db: Session, p, abilita_id: int) -> int:
    """Il grado con cui il portatore `p` (PG, PNG, esemplare) ha l'abilità; 0 se non la ha. Il più alto fra le sue
    istanze non fuse (`pg_abilita.grado_abilita`), come `pg_abilita.grado_con_flag`."""
    from . import pg_abilita as PA  # import locale: pg_abilita importa molti moduli
    if not isinstance(p, (Character, Npc, CreaturaIstanza)) or p.id is None:
        return 0
    righe = [r for r in PA._righe(db, p) if r.abilita_id == abilita_id and r.fuso_in_id is None]
    return max((PA.grado_abilita(db, r) for r in righe), default=0)


def per_abilita(db: Session, oss, parte: OggettoParte) -> str:
    """Il perché chi guarda legge la parte per l'abilità (per app/visione.py), oppure "" se non la legge così."""
    if parte.abilita_id is None:
        return ""
    g = grado_di(db, oss, parte.abilita_id)
    minimo = parte.grado_min or 1
    if g < minimo:
        return ""
    v = db.get(Voce, parte.abilita_id)
    return f"Ha «{v.nome if v else parte.abilita_id}» al grado {g} (serve almeno {minimo})"


def componi(base: str, parti: Iterable[tuple[OggettoParte, bool]]) -> str:
    """Il testo letto: la descrizione, poi ogni parte letta che si aggiunge o sostituisce il testo fin lì (D507)."""
    testo = (base or "").strip()
    for parte, letta in parti:
        if not letta:
            continue
        t = (parte.testo or "").strip()
        testo = t if parte.modo == SOSTITUISCE else (f"{testo}{SEPARATORE}{t}" if testo else t)
    return testo


def _abilita_nomi(db: Session, parti: Iterable[OggettoParte]) -> dict[int, str]:
    ids = {p.abilita_id for p in parti if p.abilita_id is not None}
    return {v.id: v.nome for v in db.scalars(select(Voce).where(Voce.id.in_(ids)))} if ids else {}


def _condizione(parte: OggettoParte, nomi: dict[int, str]) -> str:
    if parte.abilita_id is None:
        return "Solo se il Master la rivela."
    return (f"Con «{nomi.get(parte.abilita_id, parte.abilita_id)}» almeno al grado {parte.grado_min or 1}, "
            "oppure se il Master la rivela.")


def _base(parte: OggettoParte, nomi: dict[int, str]) -> dict:
    return {"id": parte.id, "ordine": parte.ordine, "testo": parte.testo, "modo": parte.modo,
            "abilita_id": parte.abilita_id, "abilita_nome": nomi.get(parte.abilita_id) if parte.abilita_id else None,
            "grado_min": parte.grado_min, "condizione": _condizione(parte, nomi)}


def leggi(db: Session, p, istanze: list[dict], *, master: bool = False) -> list[dict]:
    """Le copie di un portatore (`oggetti.di`) con il testo che il portatore legge adesso (`descrizione`) al posto
    della sola descrizione della voce. Con `master` ogni copia con parti porta anche `parti`: tutte, con la
    condizione, se il portatore la legge (`letta`) e perché (`perche`). Le copie senza parti restano come sono."""
    parti = di(db, {x["oggetto_id"] for x in istanze})
    if not parti:
        return istanze
    from . import visione as V  # import locale: la visione importa questo modulo
    lettore = V.Lettore(db, p) if isinstance(p, (Character, Npc, CreaturaIstanza)) else None
    nomi = _abilita_nomi(db, [x for ps in parti.values() for x in ps])
    fonti: dict[int, Any] = {}
    for ps in parti.values():
        for x in ps:
            fonti[x.id] = lettore.fonti(x)[0] if lettore is not None else None
    for ist in istanze:
        ps = parti.get(ist["oggetto_id"])
        if not ps:
            continue
        lette = [(x, fonti[x.id] is not None and fonti[x.id].grado >= V.ESATTO) for x in ps]
        ist["descrizione"] = componi(ist.get("descrizione") or "", lette)
        if master:
            ist["parti"] = [{**_base(x, nomi), "letta": letta, "perche": fonti[x.id].perche if fonti[x.id] else ""}
                            for x, letta in lette]
    return istanze


def per_editor(db: Session, oggetto_id: int) -> dict:
    """Per la scheda dell'oggetto nel catalogo: {oggetto_id, descrizione, parti: [{id, ordine, testo, modo,
    abilita_id, abilita_nome, grado_min, condizione}]}."""
    o = _oggetto(db, oggetto_id)
    ps = di(db, [o.voce_id]).get(o.voce_id, [])
    nomi = _abilita_nomi(db, ps)
    return {"oggetto_id": o.voce_id, "descrizione": o.voce.descrizione or "", "parti": [_base(x, nomi) for x in ps]}


def imposta(db: Session, oggetto_id: int, righe: list[dict]) -> list[OggettoParte]:
    """Scrive le parti di un oggetto, nell'ordine dell'elenco: una riga con `id` cambia quella parte (e le sue
    rivelazioni restano), una senza ne crea una nuova, una parte che non c'è più si toglie con le sue rivelazioni.
    Ogni riga: {id?, testo, modo, abilita_id?, grado_min?}."""
    o = _oggetto(db, oggetto_id)
    if len(righe) > PARTI_MAX:
        raise ParteNonValida(f"Un oggetto ha al più {PARTI_MAX} parti.")
    esistenti = {x.id: x for x in di(db, [o.voce_id]).get(o.voce_id, [])}
    visti: set[int] = set()
    pronte: list[tuple[OggettoParte | None, dict]] = []
    for i, r in enumerate(righe, start=1):
        testo = str(r.get("testo") or "").strip()
        if not testo:
            raise ParteNonValida(f"La parte {i} è vuota: scrivi il suo testo.")
        if len(testo) > TESTO_MAX:
            raise ParteNonValida(f"La parte {i} è lunga al più {TESTO_MAX} caratteri.")
        modo = r.get("modo") or AGGIUNGE
        if modo not in MODI:
            raise ParteNonValida(f"La parte {i} si aggiunge o sostituisce: «{modo}» non vale.")
        abilita_id, grado_min = r.get("abilita_id"), r.get("grado_min")
        if abilita_id is not None:
            if not isinstance(abilita_id, int) or isinstance(abilita_id, bool) or db.get(Abilita, abilita_id) is None:
                raise ParteNonValida(f"La parte {i}: abilità non trovata ({abilita_id}).")
        if grado_min is not None:
            if abilita_id is None:
                raise ParteNonValida(f"La parte {i}: il grado minimo vale solo con un'abilità.")
            if not isinstance(grado_min, int) or isinstance(grado_min, bool) or not 1 <= grado_min <= GRADO_MAX:
                raise ParteNonValida(f"La parte {i}: il grado minimo va da 1 a {GRADO_MAX}.")
        pid = r.get("id")
        x = None
        if pid is not None:
            x = esistenti.get(pid)
            if x is None or pid in visti:
                raise ParteNonValida(f"La parte {i}: non è una parte di questo oggetto ({pid}).")
            visti.add(pid)
        pronte.append((x, {"ordine": i, "testo": testo, "modo": modo, "abilita_id": abilita_id,
                           "grado_min": grado_min}))
    for pid, x in esistenti.items():
        if pid not in visti:
            db.delete(x)
    db.flush()
    out = []
    for x, campi in pronte:
        if x is None:
            x = OggettoParte(oggetto_id=o.voce_id, **campi)
            db.add(x)
        else:
            for k, v in campi.items():
                setattr(x, k, v)
        out.append(x)
    db.flush()
    return out


# ---------------------------------------------------------------- «Difesa N» fuori dai testi del seme (D507)

# Gli oggetti del seme il cui testo era solo «Difesa N» (risposta dell'8 dicembre: la Difesa non è una statistica
# degli oggetti; i bonus veri li riscrive il Master). Il file del seme (app/seme/catalogo.json) li ha già senza; le
# revisioni di prima che un DB nuovo attraversa li scrivono ancora, e qui si tolgono. Solo per un DB nuovo (il seed):
# i DB esistenti tengono i loro testi, che il Master può aver cambiato.
SENZA_DIFESA = {"Armatura di Cuoio Rinforzato": "Difesa 5", "Vesti Sacre": "Difesa magica 5"}


def togli_difesa_dal_seme(db: Session) -> list[str]:
    """Toglie il testo «Difesa N» dagli oggetti del seme che hanno ancora esattamente quel testo. Ritorna i nomi."""
    from . import catalogo, oggetti  # import locali: il seed le chiama dopo aver scritto il catalogo
    out = []
    for nome, testo in SENZA_DIFESA.items():
        o = oggetti.per_nome(db, nome)
        if o is not None and (o.voce.descrizione or "").strip() == testo:
            catalogo.descrivi(db, o.voce, None)
            out.append(nome)
    return out
