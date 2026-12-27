"""Le statistiche che una fonte dà (D113 §3; docs/migrazione/archivio/PIANO_D113.md §6, D113_C.md).

È **il solo modulo che legge e scrive `fonte_statistica` e `dono_statistica`**.

Una fonte (titolo, classe, razza, talento) è fatta così (D113 §3): nome e descrizione; **le statistiche che dà**;
le abilità passive e attive che concede (app/concessioni.py). Le statistiche che dà sono una lista di righe: una
statistica del catalogo per id e un valore, **un bonus fisso senza condizioni**. Tutto ciò che ha una condizione, un
innesco o cambia qualcosa che non è una statistica è un'abilità passiva concessa (D82, D112), e resta tale: qui non
si rifiuta nulla di ciò che un'abilità può fare (D119).

Ogni riga segue la regola di ogni concessione (D80):
- **vincolata**: vale finché il portatore ha la fonte. Si calcola in lettura, con le stesse fonti per cui valgono le
  concessioni vincolate (`concessioni.vincolanti`): per una classe, la classe attuale e le sue madri;
- **non vincolata** (predefinito): quando il portatore riceve la fonte (`consegna`, chiamata da
  `concessioni.acquisita`) nasce un **dono** (`dono_statistica`) che resta suo anche se perde la fonte. Una riga non
  vincolata aggiunta a una fonte che qualcuno ha già gli viene consegnata subito; riacquisire la fonte consegna di
  nuovo (come uno status riapplicato senza limite, D90).

Nel calcolo (`del_portatore`, che app/modificatori.py aggiunge a ciò che raccoglie) ogni riga è un modificatore
`somma` sulla statistica, un **effetto permanente** (D113 §2): porta `effetto: "permanente"` e, in `origine`, la fonte
(`fonte_id`, `fonte_nome`, `fonte_tipo`, `vincolata`). La spiegazione del numero la mostra sotto la fonte («Fortuna
(titolo Re dei Giochi) +10») e la colonna «Titoli» della scheda (D21, `rules.titoli_di`) la conta senza modifiche.

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any, Iterable, Mapping

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .portatore import e_portatore, Portatore
from . import calcolo, memo, rules
from . import anello_commercio
from .models import _VALE_SE, DonoStatistica, FonteStatistica, Statistica, Voce

# Le fonti che hanno una lista di statistiche (D113 §3, D137). Uno status agisce in proprio con i suoi modificatori (D113 §1)
# D137: il dio è una fonte come una classe; oggetti pacchetto B (D164): un oggetto anche, con le righe che valgono
# mentre è indossato o mentre è posseduto
TIPI_FONTE = ("titolo", "talento", "classe", "razza", "dio", "oggetto")
MAX_RIGHE = 50
VALORE_MAX = 1e9
EFFETTO = "permanente"  # D113 §2: una riga della lista di una fonte è un effetto permanente
AIUTO_BONUS = "Per un bonus fisso a una statistica usa «statistiche»: è una riga della fonte, non un'abilità."


class StatisticheNonValide(ValueError):
    """Lista di statistiche rifiutata: fonte, statistica o valore non ammessi."""


class RigaIn(BaseModel):
    """Una riga come la manda l'editor di una fonte: la statistica per id, il valore (mai 0), vincolata o no
    (predefinito no, D80)."""
    model_config = ConfigDict(extra="forbid")
    statistica_id: int
    valore: float = Field(ge=-VALORE_MAX, le=VALORE_MAX, allow_inf_nan=False)
    vincolata: bool = False
    # D164: per una fonte che ha stati (un oggetto) quando la riga vale; vuoto = «indossato». Per le altre, vuoto
    vale_se: str | None = Field(None, max_length=20)


def righe_di(dati: Iterable[RigaIn] | None) -> list[dict] | None:
    """Le righe arrivate da una richiesta, come dict (None = campo non indicato)."""
    return None if dati is None else [r.model_dump() for r in dati]


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _n(x: float) -> str:
    return calcolo.testo_effetto({"tipo": "somma", "valore": x})


# ---------------------------------------------------------------- validazione

def _fonte(db: Session, fonte: Voce | int) -> Voce:
    v = fonte if isinstance(fonte, Voce) else db.get(Voce, fonte) if isinstance(fonte, int) and not isinstance(fonte, bool) else None
    if v is None:
        raise StatisticheNonValide("La fonte non esiste.")
    if v.tipo not in TIPI_FONTE:
        raise StatisticheNonValide(f"Una voce di tipo «{v.tipo}» non ha una lista di statistiche "
                                   f"(ce l'hanno: {', '.join(TIPI_FONTE)}).")
    return v


def _valide(db: Session, righe: Any, fonte: Voce | None = None) -> list[dict]:
    """Le righe controllate: {statistica_id, valore, vincolata, vale_se}. Rifiuta una statistica che non c'è, un
    valore 0 o non finito, una statistica ripetuta, uno stato che la fonte non ha (D164)."""
    from . import concessioni  # import locale: concessioni usa questo modulo
    if righe is None:
        return []
    if isinstance(righe, (str, bytes, Mapping)) or not isinstance(righe, Iterable):
        raise StatisticheNonValide("Statistiche: un elenco.")
    righe = list(righe)
    if len(righe) > MAX_RIGHE:
        raise StatisticheNonValide(f"Statistiche: al massimo {MAX_RIGHE} per fonte.")
    out, visti = [], set()
    for g in righe:
        if not isinstance(g, Mapping):
            raise StatisticheNonValide("Statistiche: ogni riga è un oggetto con statistica, valore e «vincolata».")
        sid, v, vincolata = g.get("statistica_id"), g.get("valore"), g.get("vincolata", False)
        if isinstance(sid, bool) or not isinstance(sid, int):
            raise StatisticheNonValide("Statistiche: la statistica si indica con il suo id.")
        s = db.get(Statistica, sid)
        if s is None:
            raise StatisticheNonValide("Statistiche: la statistica indicata non è nel catalogo.")
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or abs(v) > VALORE_MAX:
            raise StatisticheNonValide(f"Statistiche: il valore di {s.codice} è un numero.")
        if v == 0:
            raise StatisticheNonValide(f"Statistiche: il valore di {s.codice} non può essere 0. Per toglierla, togli la riga.")
        if not isinstance(vincolata, bool):
            raise StatisticheNonValide("Statistiche: «vincolata» è vero o falso.")
        if sid in visti:
            raise StatisticheNonValide(f"Statistiche: {s.codice} compare due volte. Tienine una sola riga.")
        visti.add(sid)
        vale_se = concessioni.vale_se_di(fonte, g.get("vale_se"), StatisticheNonValide, fra=_VALE_SE) if fonte is not None else None
        out.append({"statistica_id": sid, "valore": float(v), "vincolata": vincolata, "vale_se": vale_se})
    return out


# ---------------------------------------------------------------- lettura

def _nomi_statistiche(db: Session, ids: Iterable[int]) -> dict[int, tuple[str, str]]:
    ids = tuple(sorted(set(ids)))
    if not ids:
        return {}
    return memo.di_catalogo(db, ("statistiche_fonte.nomi", ids), lambda: {
        sid: (codice, nome) for sid, codice, nome in db.execute(
            select(Statistica.voce_id, Statistica.codice, Voce.nome).join(Voce, Voce.id == Statistica.voce_id)
            .where(Statistica.voce_id.in_(ids)))}, copia=False)


def _vincolate(db: Session, fonti: tuple[int, ...]) -> list[FonteStatistica]:
    """Le righe vincolate di quelle fonti, per id: lette una volta per sessione finché nessuno scrive il catalogo
    (app/memo.py, scelta 4452). Chi le riceve non le modifica."""
    return memo.di_catalogo(db, ("statistiche_fonte.vincolate", fonti), lambda: list(db.scalars(
        select(FonteStatistica).where(FonteStatistica.fonte_id.in_(fonti), FonteStatistica.vincolata.is_(True))
        .order_by(FonteStatistica.id))), copia=False)


# D164: come si legge lo stato in cui una concessione vale (models._VALE_SE_CONCESSIONE). D524: una fonte sola, che
# app/concessioni.py importa; una riga di statistica ne usa solo i primi due (models._VALE_SE)
NOMI_STATO = {"indossato": "mentre è indossato", "posseduto": "mentre è posseduto",
              # D515 (P-5): un luogo si detiene vivendoci o trovandocisi (app/fonti_mondo.py)
              "vive": "a chi ci vive", "si_trova": "a chi ci si trova",
              "studiato": "mentre lo si studia"}  # D703


def testo(r: Mapping) -> str:
    """Una riga da leggere: «STR +5 · finché ha la fonte», «Fortuna +10 · una volta, e resta», «FED +30 · mentre è
    indossato · finché ha la fonte»."""
    vinc = "finché ha la fonte" if r.get("vincolata") else "una volta, e resta"
    stato = f" · {NOMI_STATO[r['vale_se']]}" if r.get("vale_se") in NOMI_STATO else ""
    return f"{r.get('codice') or r.get('nome') or 'statistica'} {_n(r.get('valore') or 0)}{stato} · {vinc}"


def di_fonti(db: Session, fonte_ids: Iterable[int]) -> dict[int, list[dict]]:
    """{id della fonte: [righe]}: {id, statistica_id, nome, codice, valore, vincolata, vale_se (D164; vuoto per le
    fonti senza stati), testo}, nell'ordine in cui sono state scritte."""
    ids = list(fonte_ids)
    if not ids:
        return {}
    righe = list(db.scalars(select(FonteStatistica).where(FonteStatistica.fonte_id.in_(ids)).order_by(FonteStatistica.id)))
    nomi = _nomi_statistiche(db, {r.statistica_id for r in righe})
    out: dict[int, list[dict]] = {}
    for r in righe:
        codice, nome = nomi.get(r.statistica_id, ("", ""))
        d = {"id": r.id, "statistica_id": r.statistica_id, "nome": nome, "codice": codice,
             "valore": rules.clean(r.valore), "vincolata": bool(r.vincolata), "vale_se": r.vale_se}
        out.setdefault(r.fonte_id, []).append({**d, "testo": testo(d)})
    return out


def di_fonte(db: Session, fonte_id: int) -> list[dict]:
    return di_fonti(db, [fonte_id]).get(fonte_id, [])


def per_editor(db: Session) -> list[dict]:
    """Le statistiche del catalogo fra cui l'editor di una fonte sceglie, per id: [{id, codice, nome, archiviata}]
    (quelle di sistema per prime)."""
    return [{"id": vid, "codice": codice, "nome": nome, "archiviata": stato == "archiviata"}
            for vid, codice, nome, stato in db.execute(
                select(Statistica.voce_id, Statistica.codice, Voce.nome, Voce.stato)
                .join(Voce, Voce.id == Statistica.voce_id)
                .order_by(Statistica.di_sistema.desc(), Statistica.voce_id))]


def da_codici(db: Session, bonus: Any, *, vincolata: bool, cosa: str = "Bonus") -> tuple[list[dict], list[str]]:
    """I bonus scritti per codice (`{codice: valore}`, come li tiene una bozza della Forgia) come righe della lista di
    una fonte, per id: ([{statistica_id, valore, vincolata}], note). Il codice diventa un id qui
    (`statistiche.per_codice`): uno che non è nel catalogo non diventa nulla, e lo dice la nota; un valore 0 o che non
    è un numero non è un bonus."""
    from . import statistiche  # import locale: il solo punto che legge un codice di statistica
    righe, note, visti = [], [], set()
    for codice, valore in (bonus or {}).items() if isinstance(bonus, Mapping) else ():
        st = statistiche.per_codice(db, str(codice))
        if st is None:
            note.append(f"{cosa} a {codice} ignorato: la statistica non è nel catalogo.")
            continue
        try:
            v = float(valore)
        except (TypeError, ValueError):
            v = float("nan")
        if not math.isfinite(v) or v == 0 or abs(v) > VALORE_MAX:
            note.append(f"{cosa} a {codice} ignorato: non è un numero diverso da 0.")
            continue
        if st.voce_id in visti:
            continue
        visti.add(st.voce_id)
        righe.append({"statistica_id": st.voce_id, "valore": v, "vincolata": vincolata})
    return righe, note


def bonus_fissi(righe: Iterable[Mapping] | None) -> dict[str, float]:
    """{codice della statistica: bonus} delle righe di una fonte (come le dà `di_fonti`): la riga «bonus» della
    Forgia."""
    out: dict[str, float] = {}
    for r in righe or []:
        if r.get("codice"):
            out[r["codice"]] = rules.clean(out.get(r["codice"], 0) + (r.get("valore") or 0))
    return out


# ---------------------------------------------------------------- scrittura

def _detentori(db: Session, v: Voce, vale_se: str | None = None) -> list:
    """Chi detiene la fonte adesso (D164: nello stato in cui la riga vale): lo sa il registro delle fonti di
    app/concessioni.py, lo stesso che consegna le concessioni non vincolate aggiunte dopo (`_propaga`)."""
    from . import concessioni  # import locale: concessioni chiama questo modulo
    if v.tipo not in concessioni._fonti_registrate():
        return []
    return concessioni.detentori_nello_stato(db, v, vale_se)


def imposta(db: Session, fonte: Voce | int, righe: Any) -> list[str]:
    """Le statistiche che una fonte dà diventano esattamente `righe`: [{statistica_id, valore, vincolata}] (sostituisce
    l'elenco intero; una statistica = una riga). Una riga **non vincolata nuova** (o che prima era vincolata) viene
    consegnata subito a chi detiene la fonte; una tolta lascia ciò che è già stato consegnato; cambiare il valore di
    una non vincolata non tocca i doni già fatti (come per le concessioni). Le vincolate valgono in lettura: nulla
    da fare. Ritorna le note."""
    v = _fonte(db, fonte)
    volute = _valide(db, righe, v)
    attuali = {r.statistica_id: r for r in db.scalars(select(FonteStatistica).where(FonteStatistica.fonte_id == v.id))}
    nuove: list[FonteStatistica] = []
    for g in volute:
        r = attuali.pop(g["statistica_id"], None)
        if r is None:
            r = FonteStatistica(fonte_id=v.id, statistica_id=g["statistica_id"])
            db.add(r)
            da_consegnare = not g["vincolata"]
        else:
            da_consegnare = (bool(r.vincolata) or r.vale_se != g["vale_se"]) and not g["vincolata"]
        r.valore, r.vincolata, r.vale_se = g["valore"], g["vincolata"], g["vale_se"]
        if da_consegnare:
            nuove.append(r)
    for r in attuali.values():
        db.delete(r)
    db.flush()
    note: list[str] = []
    for stato in dict.fromkeys(r.vale_se for r in nuove):  # D164: a chi la detiene nello stato in cui la riga vale
        for p in _detentori(db, v, stato):
            note += _dona(db, p, v, [r for r in nuove if r.vale_se == stato])
    visti: set = set()
    for stato in dict.fromkeys(g["vale_se"] for g in volute):  # anche le vincolate: la riga della statistica serve
        for p in _detentori(db, v, stato):
            if (type(p), p.id) not in visti:
                visti.add((type(p), p.id))
                note += assicura_righe(db, p)
    return note


def assicura_righe(db: Session, p: Any) -> list[str]:
    """**Una statistica che una fonte dà, il portatore la ha** (prova «Serata», B4): una riga di statistica che il
    portatore non ha ancora nasce a zero (`statistiche.assegna`), così il bonus della fonte entra nel totale invece di
    restare scritto e non contare (la Fede che un dio dà al devoto: «si sblocca quando crede», D16). Vale per ogni
    fonte e per ogni riga che vale adesso, vincolata o donata (`del_portatore`); la riga resta anche se la fonte si
    perde, a zero come chi non l'ha mai avuta. Ritorna le note."""
    if not e_portatore(p):
        return []
    from . import statistiche  # import locale: statistiche usa i modificatori, che usano questo modulo
    date = list(dict.fromkeys(m["statistica_id"] for m in del_portatore(db, p)))
    if not date:
        return []
    hanno = {r.get("stat_id") for r in statistiche.del_portatore(db, p)}
    nuove = [sid for sid in date if sid not in hanno and statistiche.assegna(db, p, sid)]
    if not nuove:
        return []
    nomi = _nomi_statistiche(db, nuove)
    return [f"{p.name} ha ora la statistica {', '.join(nomi.get(sid, ('statistica', ''))[0] for sid in nuove)}: "
            "una fonte gliela dà."]


def _dona(db: Session, p: Portatore, v: Voce, righe: Iterable[FonteStatistica]) -> list[str]:
    righe = list(righe)
    if not e_portatore(p) or not righe:
        return []
    from . import concessioni  # import locale: concessioni usa questo modulo
    if concessioni.una_consegna(v.tipo):  # D173: una volta sola per personaggio (un oggetto), con qualunque copia
        gia = set(db.scalars(select(DonoStatistica.fonte_statistica_id).where(
            DonoStatistica.portatore_id == p.portatore_id, DonoStatistica.fonte_statistica_id.in_([r.id for r in righe]))))
        righe = [r for r in righe if r.id not in gia]
        if not righe:
            return []
    nomi = _nomi_statistiche(db, {r.statistica_id for r in righe})
    ora = _ora()
    for r in righe:
        db.add(DonoStatistica(portatore_id=p.portatore_id, statistica_id=r.statistica_id, valore=r.valore,
                              fonte_statistica_id=r.id,
                              fonte_id=v.id, at=ora))
    db.flush()
    testi = ", ".join(f"{nomi.get(r.statistica_id, ('statistica', ''))[0]} {_n(r.valore)}" for r in righe)
    return [f"{p.name} riceve {testi} ({v.nome}): resta suo anche se perde «{v.nome}»."]


def consegna(db: Session, p: Portatore, fonte_id: int, *, stato: str | None = None) -> list[str]:
    """Il portatore ha appena ricevuto la fonte (`concessioni.acquisita`): ogni riga **non vincolata** della sua
    lista diventa un dono, che resta suo. Riceverla di nuovo consegna di nuovo, salvo per una fonte che consegna una
    volta sola (D173, un oggetto: una riga già donata a quel personaggio non si dona più). Una fonte senza lista (uno status)
    non dà nulla qui. `stato` (D164): per una fonte con stati, solo le righe che valgono nello stato in cui l'ha
    appena ricevuta. Ritorna le note."""
    v = db.get(Voce, fonte_id)
    if v is None or v.tipo not in TIPI_FONTE:
        return []
    q = select(FonteStatistica).where(FonteStatistica.fonte_id == v.id, FonteStatistica.vincolata.is_(False))
    q = q.where(FonteStatistica.vale_se.is_(None) if stato is None else FonteStatistica.vale_se == stato)
    righe = list(db.scalars(q.order_by(FonteStatistica.id)))
    return _dona(db, p, v, righe)


# ---------------------------------------------------------------- raccolta per il calcolo

def eredita_doni(db: Session, p: Portatore, da_fonte: int, a_fonte: int) -> None:
    """**Un oggetto rielaborato non dona una seconda volta** (D173, D651): le righe della fonte nuova che corrispondono
    a una riga già donata dalla vecchia a quel portatore contano come donate. Il segno è un dono a zero, che la lettura
    salta: ciò che era stato donato resta com'era, sotto la fonte di prima."""
    gia = {(r.statistica_id, r.vale_se) for r in db.scalars(
        select(FonteStatistica).join(DonoStatistica, DonoStatistica.fonte_statistica_id == FonteStatistica.id)
        .where(FonteStatistica.fonte_id == da_fonte, DonoStatistica.portatore_id == p.portatore_id))}
    for r in db.scalars(select(FonteStatistica).where(FonteStatistica.fonte_id == a_fonte)) if gia else ():
        if (r.statistica_id, r.vale_se) in gia:
            db.add(DonoStatistica(portatore_id=p.portatore_id, statistica_id=r.statistica_id, valore=0,
                                  fonte_statistica_id=r.id, fonte_id=a_fonte, at=_ora()))
    db.flush()


def _mod(*, valore: float, statistica_id: int, nome: str, fonte: Mapping, vincolata: bool, ordine: list,
         rid: int | None) -> dict:
    """Una riga nella forma che la funzione unica riceve (app/calcolo.py): un bonus fisso `somma` sulla statistica,
    effetto permanente, sotto la fonte che lo dà."""
    return {"id": None, "tipo": "somma", "effetto": EFFETTO, "valore": float(valore), "bersaglio_tipo": "statistica",
            "statistica_id": statistica_id, "risorsa_id": None, "status_id": None, "derivata": None, "parametro": None,
            "abilita_id": None, "istanza_id": None, "ordine": ordine, "condizione": None,
            "origine": {"tipo": "voce", "id": fonte["id"], "nome": nome, "voce_tipo": fonte["tipo"],
                        "fonte_id": fonte["id"], "fonte_nome": fonte["nome"], "fonte_tipo": fonte.get("detenuta"),
                        "vincolata": vincolata, "statistica_fonte": rid}}


def del_portatore(db: Session, p: Any) -> list[dict]:
    """**Le statistiche che le fonti danno al portatore, adesso**: le righe vincolate delle fonti per cui le
    concessioni vincolate valgono (`concessioni.vincolanti`: per una classe, l'attuale e le sue madri) e i suoi doni.
    Ogni riga è un modificatore `somma` sulla statistica, un effetto permanente (D113 §2), con la fonte in `origine`.
    **Un dono dice sempre da quale fonte viene** (`fonte_nome`: la spiegazione lo mostra sotto di lei), ma ne porta il
    tipo (`fonte_tipo`) solo finché il portatore detiene quella fonte: come una passiva consegnata
    (`concessioni.provenienza`), persa la fonte il bonus è solo suo, e la colonna «Titoli» (D21: i titoli
    posseduti) non lo conta più. Solo un PG o un PNG ha fonti."""
    if not e_portatore(p):
        return []
    from . import concessioni  # import locale: concessioni usa questo modulo
    out: list[dict] = []
    fonti = [f for f in concessioni.vincolanti(db, p) if f.get("tipo") in TIPI_FONTE]
    doni = list(db.scalars(select(DonoStatistica).where(DonoStatistica.portatore_id == p.portatore_id,
                                                        DonoStatistica.valore != 0)  # un dono a zero: `eredita_doni`
                           .order_by(DonoStatistica.at, DonoStatistica.id)))
    if not fonti and not doni:
        return []
    per_id = {f["voce_id"]: f for f in fonti}
    vinc = _vincolate(db, tuple(per_id)) if per_id else []
    nomi = _nomi_statistiche(db, {r.statistica_id for r in vinc} | {d.statistica_id for d in doni})
    voci = {vid: (tipo, nome) for vid, tipo, nome in db.execute(
        select(Voce.id, Voce.tipo, Voce.nome).where(Voce.id.in_({d.fonte_id for d in doni})))} if doni else {}
    detenute = {f["voce_id"] for f in concessioni.detenute(db, p)} if doni else set()
    ordine = {fid: i for i, fid in enumerate(per_id)}
    for r in sorted(vinc, key=lambda r: (ordine[r.fonte_id], r.id)):
        f = per_id[r.fonte_id]
        if not concessioni.vale_nello_stato(f, r.vale_se):  # D164: l'oggetto non è detenuto in quello stato
            continue
        out.append(_mod(valore=r.valore, statistica_id=r.statistica_id, nome=nomi.get(r.statistica_id, ("", "statistica"))[1],
                        fonte={"id": f["voce_id"], "tipo": f["tipo"], "nome": f["nome"], "detenuta": f["tipo"]},
                        vincolata=True,
                        ordine=[f.get("acquisito_at") or "", r.id], rid=r.id))
    for d in doni:
        out.append(_mod(valore=d.valore, statistica_id=d.statistica_id, nome=nomi.get(d.statistica_id, ("", "statistica"))[1],
                        fonte={"id": d.fonte_id, "tipo": voci.get(d.fonte_id, ("", ""))[0],
                               "nome": voci.get(d.fonte_id, ("", ""))[1],
                               "detenuta": voci.get(d.fonte_id, ("", ""))[0] if d.fonte_id in detenute else None},
                        vincolata=False, ordine=[d.at or "", d.id], rid=d.fonte_statistica_id))
    return out


# D611: i legami che app/anello_commercio.py segue
anello_commercio.registra("statistiche", lambda db: [tuple(r) for r in db.execute(
    select(FonteStatistica.fonte_id, FonteStatistica.statistica_id))])
