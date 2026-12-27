"""Specie e famigli, passo 1 (D344–D350, revisione 0074; docs/migrazione/REGOLE/famigli.md).

Un famiglio (anche una cavalcatura, un'evocazione) è un **esemplare** di una specie del bestiario, come le creature
degli scontri, legato al PG dallo status permanente «Legame permanente» (D344, D123): nessuna entità nuova. Chi lo ha
legato è `usata_da_pg_id` dell'istanza dello status; lo status si riconosce dal flag `legame_permanente` (D119: un
pezzo, mai un nome nel codice).

È il solo modulo che legge e scrive `specie_statistica`, e il solo che lega e scioglie.
- **La specie** (D345): statistiche al livello di riferimento (`creatura.livello_base`; vuoto = 1) e crescita per
  livello, moltiplicata dalla rarità della specie (le regole `crescita_<rarità>`, app/regole.py). L'esemplare ha i
  valori del suo livello (`statistiche_esemplare`); HP, MP, SP e rigenerazione escono dalle formule di tutti
  (`scheda`), come per un PG: niente più massimo dell'ultimo scontro (risponde a D205). Una specie senza statistiche
  resta com'era (il massimo scritto dallo scontro).
- **Le abilità** (D346): quelle della specie sono le sue concessioni (la specie è una fonte, `concessioni`), lette
  adesso; quelle sue sono istanze di `pg_abilita` con `creatura_id`, che crescono come quelle di un PG.
- **L'esperienza** (D347): `creatura_istanza.exp_pct`; a 100 l'esemplare sale di livello da sé. Il Master rettifica.
- **Il controllo** (D350, D364): quanti pet il PG può avere legati è la derivata `controllo` della sua scheda
  (`1 + ⌊Autorità / 50⌋`, poi i modificatori: app/rules.py). Legarne uno oltre il limite si rifiuta, salvo che il
  Master lo voglia (`oltre_il_limite`, D30).
- **Il nome** (D366): il giocatore rinomina i pet del suo PG (`rettifica` con il solo nome; il controllo è della rotta).
- **Il legame** (D375, D377): una risorsa del catalogo con il flag `legame_pet` (0–100), che ogni pet legato possiede
  come HP e MP: nasce al valore della regola `legame_partenza`, la cambiano il Master (`rettifica`), le abilità e gli
  status; sciolto il legame, la riga si toglie. Un pet con il legame sopra la regola `legame_soglia` non conta nel
  controllo (`nel_controllo`). Non lo vede nemmeno il padrone (D376): il campo «legame» della visione, che solo il
  Master e percepire coprono (`esemplare_out` con `oss`).
- **Le stalle** (D375, D376): un possedimento con una misura che porta il flag `posti_pet` (valore > 0) è una stalla
  con quei posti. Il pet affidato (`creatura_istanza.stalla_id`) resta legato ma non conta nel controllo e non entra
  in campo; si affida a una stalla qualunque con un posto libero, si reclama se il controllo ha posto (il Master anche
  oltre). Senza costo, per ora (docs/migrazione/STUDIO_DENARO.md, riga 1).

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

import math

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import abilita as AB
from . import catalogo, concessioni, creature, maledizioni, quadro, regole, risorse, rules, statistiche
from . import modificatori as MOD
from . import pg_abilita as PA
from . import status as ST
from . import status_istanze as SI
from .models import (Character, Creatura, CreaturaIstanza, PgAbilita, Possedimento, PossedimentoMisura,
                     SpecieStatistica, Statistica, StatusIstanza, Voce)

FLAG = "legame_permanente"
VALORE_MAX = 1_000_000.0
STATISTICHE_MAX = 50


class FamiglioNonValido(ValueError):
    pass


def ramo(db: Session) -> set[int]:
    """Gli status che legano: quelli con il flag `legame_permanente`, proprio o ereditato."""
    return {d["id"] for d in ST.definizioni(db) if FLAG in d["flags"]}


def status_legame(db: Session) -> int:
    """Lo status con cui si lega: il primo senza genitore con il flag; nasce se manca (D6), come il
    file del seme lo scrive (D529)."""
    sid = next((d["id"] for d in ST.definizioni(db) if d["parent_id"] is None and FLAG in d["flags_propri"]), None)
    if sid is not None:
        return sid
    v = next(x for x in quadro.file_del_seme()["voci"] if x["tipo"] == "status" and not x["dati"]["parent_id"]
             and any(r["flag"] == FLAG for r in x["righe"].get("voce_flag", ())))
    nome = v["nome"] if ST.id_di(db, v["nome"]) is None else f"{v['nome']} (famigli)"
    return ST.crea(db, nome, descrizione=v["descrizione"], flags=[r["flag"] for r in v["righe"]["voce_flag"]],
                   **{k: v["dati"][k] for k in ("polarita", "dispellabile", "unibile")}).voce_id


# ---------------------------------------------------------------- la specie (D345)

def _numero(v, cosa: str) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or abs(v) > VALORE_MAX:
        raise FamiglioNonValido(f"{cosa}: un numero (al massimo {int(VALORE_MAX)} in valore assoluto).")
    return float(v)


def riferimento(c: Creatura) -> int:
    """Il livello a cui la specie ha le sue statistiche: il livello di base; vuoto = 1."""
    return c.livello_base if c.livello_base is not None else 1


def statistiche_specie(db: Session, creatura_ids=None) -> dict[int, list[dict]]:
    """{id della specie: [{statistica_id, codice, nome, base, crescita}]}, nell'ordine delle statistiche del
    catalogo (prima quelle di sistema)."""
    q = select(SpecieStatistica, Statistica).join(Statistica, Statistica.voce_id == SpecieStatistica.statistica_id)
    if creatura_ids is not None:
        ids = list(creatura_ids)
        if not ids:
            return {}
        q = q.where(SpecieStatistica.creatura_id.in_(ids))
    out: dict[int, list[dict]] = {}
    for r, s in sorted(db.execute(q).all(), key=lambda x: (not x[1].di_sistema, x[1].voce_id)):
        out.setdefault(r.creatura_id, []).append({"statistica_id": s.voce_id, "codice": s.codice, "nome": s.voce.nome,
                                                  "base": rules.clean(r.base), "crescita": rules.clean(r.crescita)})
    return out


def imposta_statistiche(db: Session, creatura_id: int, righe) -> None:
    """Le statistiche della specie diventano esattamente `righe`: [{statistica_id, base, crescita}]. Una statistica
    una volta sola. Gli esemplari la seguono subito (si calcolano in lettura)."""
    c = creature._esiste(db, creatura_id)
    if not isinstance(righe, (list, tuple)) or len(righe) > STATISTICHE_MAX:
        raise FamiglioNonValido(f"Statistiche della specie: un elenco, al massimo {STATISTICHE_MAX}.")
    volute: dict[int, tuple[float, float]] = {}
    for g in righe:
        sid = g.get("statistica_id") if isinstance(g, dict) else None
        if isinstance(sid, bool) or not isinstance(sid, int) or db.get(Statistica, sid) is None:
            raise FamiglioNonValido("Statistiche della specie: ogni riga indica una statistica del catalogo, per id.")
        if sid in volute:
            raise FamiglioNonValido(f"Statistiche della specie: «{db.get(Statistica, sid).voce.nome}» compare due volte.")
        base = _numero(g.get("base", 0), "Il valore al livello di riferimento")
        if base < 0:
            raise FamiglioNonValido("Il valore al livello di riferimento non può essere negativo.")
        volute[sid] = (base, _numero(g.get("crescita", 0), "La crescita per livello"))
    attuali = {r.statistica_id: r for r in db.scalars(select(SpecieStatistica)
                                                      .where(SpecieStatistica.creatura_id == c.voce_id))}
    for sid, r in attuali.items():
        if sid not in volute:
            db.delete(r)
    for sid, (base, cresc) in volute.items():
        r = attuali.get(sid)
        if r is None:
            db.add(SpecieStatistica(creatura_id=c.voce_id, statistica_id=sid, base=base, crescita=cresc))
        else:
            r.base, r.crescita = base, cresc
    db.flush()


def imposta_cavalcabile(db: Session, creatura_id: int, cavalcabile: bool) -> None:
    c = creature._esiste(db, creatura_id)
    catalogo.imposta_flags(db, c.voce, ["cavalcabile"] if cavalcabile else [], ("cavalcabile",))
    db.expire(c, ["cavalcabile"])


def valore_al_livello(base: float, crescita: float, moltiplicatore: float, livello: int, rif: int) -> float:
    """D345: `base + crescita × moltiplicatore × (livello − riferimento)`, mai sotto zero."""
    return max(0.0, base + crescita * moltiplicatore * (livello - rif))


# ---------------------------------------------------------------- l'esemplare: statistiche e risorse

def statistiche_esemplare(db: Session, e: CreaturaIstanza, righe: list[dict] | None = None) -> list[dict]:
    """Le righe di statistica dell'esemplare al suo livello, nella forma di una scheda (`statistiche._riga`): il
    valore sta nella colonna «iniziale». Vuote se la specie non ne ha."""
    righe = statistiche_specie(db, [e.creatura_id]).get(e.creatura_id, []) if righe is None else righe
    if not righe:
        return []
    c = e.creatura
    molt, rif = regole.crescita(db, c.rarita), riferimento(c)
    # D706: un esemplare di una rarità sua ha le statistiche più alte (o più basse) quanto le due crescite fra loro
    suo = regole.crescita(db, e.rarita) / regole.crescita(db, creature.rarita_della_specie(c, e.livello)) if e.rarita else 1
    flags = catalogo.flag_di(db, [r["statistica_id"] for r in righe])
    out = []
    for r in righe:
        st = db.get(Statistica, r["statistica_id"])
        out.append({"code": r["codice"], "name": r["nome"], "kind": "base" if st.di_sistema else "avanzata",
                    **{k: 0 for k in statistiche.COLONNE},
                    "iniziale": rules.clean(suo * valore_al_livello(r["base"], r["crescita"], molt, e.livello, rif)),
                    "titoli": 0, "oggetti": 0, "note": None, "stat_id": r["statistica_id"],
                    "flags": list(flags.get(r["statistica_id"], ()))})
    return out


def ha_statistiche(db: Session, e: CreaturaIstanza) -> bool:
    return db.scalar(select(SpecieStatistica.id).where(SpecieStatistica.creatura_id == e.creatura_id).limit(1)) is not None


def scheda(db: Session, e: CreaturaIstanza) -> dict:
    """I dati per le regole di un esemplare la cui specie ha statistiche (D345): le statistiche del suo livello, le
    risorse di sistema e quelle di cui ha la riga, con le formule di tutti, e i modificatori che ha (gli status
    addosso, le passive sue)."""
    stats = statistiche.del_portatore(db, e)
    ris = rules.owned_resources(risorse.definizioni(db), stats, risorse.leggi_esemplare(db, e), sistema=True)
    return rules.con_modificatori({"stats": stats, "risorse": ris}, MOD.del_portatore(db, e))


# ---------------------------------------------------------------- il legame (D344) e il controllo (D350)

def _legami(db: Session, *, pg_id: int | None = None, esemplare_id: int | None = None) -> list[StatusIstanza]:
    ids = ramo(db)
    if not ids:
        return []
    q = select(StatusIstanza).where(StatusIstanza.status_id.in_(ids), StatusIstanza.creatura_id.is_not(None))
    if pg_id is not None:
        q = q.where(StatusIstanza.usata_da_pg_id == pg_id)
    if esemplare_id is not None:
        q = q.where(StatusIstanza.creatura_id == esemplare_id)
    return list(db.scalars(q.order_by(StatusIstanza.id)))


def tutti_i_legati(db: Session) -> set[int]:
    """Gli id degli esemplari legati a qualcuno."""
    return {r.creatura_id for r in _legami(db)}


def padrone_id(db: Session, e: CreaturaIstanza) -> int | None:
    """Il PG a cui l'esemplare è legato; None se non è legato (o il padrone non c'è più)."""
    return next((r.usata_da_pg_id for r in _legami(db, esemplare_id=e.id) if r.usata_da_pg_id is not None), None)


def legati(db: Session, pg: Character) -> list[CreaturaIstanza]:
    """Gli esemplari legati al PG, nell'ordine in cui sono stati legati (uno per esemplare)."""
    out, visti = [], set()
    for r in _legami(db, pg_id=pg.id):
        if r.creatura_id not in visti:
            visti.add(r.creatura_id)
            out.append(db.get(CreaturaIstanza, r.creatura_id))
    return out


def con_padrone(db: Session, pg: Character) -> list[CreaturaIstanza]:
    """I pet del PG che sono con lui (non affidati a una stalla, D376)."""
    return [e for e in legati(db, pg) if e.stalla_id is None]


def nel_controllo(db: Session, pg: Character) -> list[CreaturaIstanza]:
    """I pet che contano nel controllo (D375): quelli con lui, tranne chi ha il legame sopra la soglia."""
    return [e for e in con_padrone(db, pg) if conta_nel_controllo(db, e)]


# ---------------------------------------------------------------- il legame (D375, D377)

def risorsa_legame(db: Session) -> dict | None:
    """La definizione della risorsa del legame: la prima con il flag `legame_pet`; None se il catalogo non ne ha."""
    ids = set(catalogo.con_flag(db, "risorsa", "legame_pet"))
    return next((d for d in risorse.definizioni(db) if d["id"] in ids), None) if ids else None


def _massimo(d: dict) -> float:
    return float(d["max"]["base"])


def legame(db: Session, e: CreaturaIstanza) -> float | None:
    """Il legame del pet (0–massimo); None se non ne ha la riga (un esemplare non legato)."""
    d = risorsa_legame(db)
    if d is None:
        return None
    valori = risorse.leggi_esemplare(db, e)
    if d["id"] not in valori:
        return None
    v = valori[d["id"]]
    return float(v) if v is not None else _massimo(d)


def soglia(db: Session) -> float:
    return regole.valore(db, regole.LEGAME_SOGLIA)


def conta_nel_controllo(db: Session, e: CreaturaIstanza) -> bool:
    """D375: un pet affidato a una stalla o con il legame sopra la soglia non conta nel controllo."""
    lg = legame(db, e)
    return e.stalla_id is None and (lg is None or lg <= soglia(db))


def _nasce_legame(db: Session, e: CreaturaIstanza) -> None:
    d = risorsa_legame(db)
    if d is not None:
        mx = _massimo(d)
        risorse.scrivi_esemplare(db, e, {d["id"]: min(mx, regole.valore(db, regole.LEGAME_PARTENZA))}, {d["id"]: mx})


def imposta_legame(db: Session, e: CreaturaIstanza, v) -> None:
    """Il Master scrive il legame (D375): da 0 al massimo della risorsa."""
    d = risorsa_legame(db)
    if d is None:
        raise FamiglioNonValido("Nel catalogo non c'è una risorsa con il flag «legame del pet».")
    x, mx = _numero(v, "Il legame"), _massimo(d)
    if not 0 <= x <= mx:
        raise FamiglioNonValido(f"Il legame va da 0 a {rules.fmt_it(mx)}.")
    risorse.scrivi_esemplare(db, e, {d["id"]: x}, {d["id"]: mx})


def legame_out(db: Session, e: CreaturaIstanza, *, master: bool = False, oss=None) -> dict | None:
    """Il legame come lo vede chi legge (D376): il Master sempre, con la soglia e se conta nel controllo; un altro
    (`oss`, il PG che guarda) solo se la visione gli dà il campo «legame» esatto. None = non lo vede (o non c'è)."""
    lg = legame(db, e)
    if lg is None:
        return None
    if not master:
        from . import visione as V  # import locale: visione usa questo modulo
        if oss is None or V.grado(db, oss, e, "legame") < V.ESATTO:
            return None
    d = risorsa_legame(db)
    out = {"valore": rules.clean(lg), "massimo": rules.clean(_massimo(d))}
    if master:
        s = soglia(db)
        out.update({"soglia": rules.clean(s), "conta": lg <= s})
    return out


def _derivata(ri: dict, chiave: str) -> float:
    d = next((d for d in rules.derived_for(ri) if d["key"] == chiave), None)
    return rules.derivata_esito(d, ri)["valore"] if d is not None else 1


PREFISSO_PET = "f"  # l'id nello stato di uno scontro di un pet chiamato in campo: f<id dell'esemplare>


def controllo(ri: dict) -> float:
    """Il controllo del PG (D350): la derivata `controllo` della sua scheda, con i suoi modificatori."""
    return _derivata(ri, "controllo")


def in_campo(ri: dict) -> float:
    """Quanti pet il PG può avere in campo insieme in uno scontro (D375): la derivata `pet_in_campo`, di base 1."""
    return _derivata(ri, "pet_in_campo")


def _ri(pg: Character) -> dict:
    from .serialize import rules_input  # import locale: serialize usa questo modulo
    return rules_input(pg)


def _livello(v) -> int:
    if isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= creature.LIVELLO_MAX:
        raise FamiglioNonValido(f"Il livello va da 0 a {creature.LIVELLO_MAX}.")
    return v


def _exp(v) -> float:
    x = _numero(v, "L'esperienza")
    if not 0 <= x < 100:
        raise FamiglioNonValido("L'esperienza verso il livello dopo va da 0 a meno di 100 (%).")
    return x


def _testo(v, massimo: int) -> str | None:
    return (str(v).strip()[:massimo] or None) if v is not None else None


def lega(db: Session, pg: Character, specie_id: int, *, nome: str | None = None, livello: int | None = None,
         descrizione: str | None = None, applicata_da: int | None = None, oltre_il_limite: bool = False) -> CreaturaIstanza:
    """Un esemplare nuovo della specie, legato al PG (D344): nasce con il livello indicato (vuoto = il livello di base
    della specie, o 1) e riceve «Legame permanente», perenne, con il PG come chi lo ha applicato. Oltre il controllo
    del PG (D350) si rifiuta, salvo `oltre_il_limite` (lo decide il Master, D30)."""
    c = creature.specie(db, specie_id)
    if c is None:
        raise FamiglioNonValido("Specie non trovata nel bestiario.")
    if c.voce.stato == "archiviata":
        raise FamiglioNonValido(f"«{c.voce.nome}» è archiviata: riportala nel bestiario prima di legarne un esemplare.")
    gia, limite = len(nel_controllo(db, pg)), controllo(_ri(pg))
    if gia + 1 > limite and not oltre_il_limite:
        raise FamiglioNonValido(f"{pg.name} ha già {gia} pet su un controllo di {rules.fmt_it(limite)}: per legarne un "
                                "altro oltre il limite scegli «oltre il limite».")
    liv = _livello(livello) if livello is not None else (c.livello_base if c.livello_base is not None else 1)
    e = creature.nuovo_esemplare(db, c, nome=_testo(nome, 80), livello=liv)
    e.descrizione = _testo(descrizione, 4000)
    _nasce_legame(db, e)
    SI.applica(db, e, status_legame(db), veicolo="mano", usata_da_pg_id=pg.id, applicata_da=applicata_da)
    db.flush()
    _eventi(db, e)
    return e


def legato_o_none(db: Session, pg: Character, esemplare_id) -> CreaturaIstanza | None:
    """L'esemplare legato a quel PG; None se non c'è o non è suo."""
    e = creature.esemplare(db, esemplare_id)
    return e if e is not None and padrone_id(db, e) == pg.id else None


def legato(db: Session, pg: Character, esemplare_id) -> CreaturaIstanza:
    """L'esemplare legato a quel PG; errore se non lo è."""
    e = legato_o_none(db, pg, esemplare_id)
    if e is None:
        raise FamiglioNonValido(f"Non è un pet di {pg.name}.")
    return e


def sciogli(db: Session, pg: Character, e: CreaturaIstanza) -> None:
    """Il legame si scioglie: l'esemplare resta nel mondo, con ciò che ha, ma non è più del PG."""
    for r in _legami(db, pg_id=pg.id, esemplare_id=e.id):
        SI.rimuovi(db, r)
    d = risorsa_legame(db)
    if d is not None:  # D377: senza legame non c'è più il suo valore
        risorse.togli_esemplare(db, e, d["id"])
    _eventi(db, e)


def rettifica(db: Session, e: CreaturaIstanza, *, nome=..., descrizione=..., livello=..., exp_pct=...,
              viva=..., legame=...) -> None:
    """Il Master corregge l'esemplare (D347): nome, descrizione, livello, esperienza, e se è vivo. Cambia solo ciò che
    indica. Un pet morto resta legato (D375); `viva` = True lo riporta in vita fuori da uno scontro, con 1 HP se ne
    aveva 0 (il resto lo rettifica il Master; in scontro lo fa un effetto di resurrezione); False lo fa morire."""
    if viva is not ...:
        if not isinstance(viva, bool):
            raise FamiglioNonValido("«Viva» è sì o no.")
        if viva and not e.viva:
            hp = risorse.codici(db).get("HP")
            if hp is not None and (risorse.leggi_esemplare(db, e).get(hp) or 0) <= 0:
                risorse.scrivi_esemplare(db, e, {hp: 1})
        creature.segna(e, viva)
    if nome is not ...:
        e.nome = _testo(nome, 80) if nome and catalogo.norm(nome) != e.creatura.voce.nome_norm else None
    if descrizione is not ...:
        e.descrizione = _testo(descrizione, 4000)
    if livello is not ...:
        e.livello = _livello(livello)
    if exp_pct is not ...:
        e.exp_pct = _exp(exp_pct)
    if legame is not ...:
        imposta_legame(db, e, legame)
    db.flush()
    if viva is not ...:
        _eventi(db, e)


def imposta_mosse(db: Session, e: CreaturaIstanza, righe) -> None:
    """**Il padrone decide che cosa preferisce usare il suo pet** (D711): [{abilita_id, priorita}], solo abilità sue."""
    sue = {a["abilita_id"] for a in abilita_di(db, e) if a["tipo"] != "passiva"}
    if any(r.get("abilita_id") not in sue for r in righe):
        raise FamiglioNonValido(f"{creature.nome_di(e)} non ha una di queste mosse.")
    try:
        creature.imposta_mosse_esemplare(db, e, righe)
    except creature.CreaturaNonValida as x:
        raise FamiglioNonValido(str(x)) from None


def dai_exp(db: Session, e: CreaturaIstanza, pct) -> dict:
    """D347: l'esemplare riceve esperienza (in %): ogni 100% sale di un livello da sé. {livello, exp_pct, saliti}.
    D452 (come D431 per i PG): l'avanzo oltre il 100% resta, ricontestualizzato al livello nuovo (`rules.gain_exp`), e
    salendo le risorse tornano piene al massimo nuovo (`risorse.piene`, la stessa funzione del level up di un PG)."""
    pct =_numero(pct, "L'esperienza")
    if pct <= 0:
        raise FamiglioNonValido("L'esperienza da dare è più di 0 (%).")
    g = rules.gain_exp(e.livello, e.exp_pct, pct)
    if g["level"] > creature.LIVELLO_MAX:
        raise FamiglioNonValido(f"Il livello non va oltre {creature.LIVELLO_MAX}.")
    e.livello, e.exp_pct = g["level"], float(g["exp_pct"])
    if g["ups"]:
        risorse.piene(e)
    db.flush()
    return {"livello": e.livello, "exp_pct": rules.clean(e.exp_pct), "saliti": g["ups"]}


# ---------------------------------------------------------------- le abilità (D346)

def dai_abilita(db: Session, e: CreaturaIstanza, abilita_id, *, grado: int = 1, pct: float = 0) -> PgAbilita:
    if AB.per_id(db, abilita_id) is None:
        raise FamiglioNonValido("Abilità non trovata nel catalogo.")
    try:
        return PA.dai(db, e, abilita_id, grado=grado, pct=pct)
    except PA.IstanzaNonValida as ex:
        raise FamiglioNonValido(str(ex)) from None


def _sua(db: Session, e: CreaturaIstanza, istanza_id) -> PgAbilita:
    r = PA.istanza(db, istanza_id) if isinstance(istanza_id, int) and not isinstance(istanza_id, bool) else None
    if r is None or r.creatura_id != e.id:
        raise FamiglioNonValido(f"Non è un'abilità di {e.name}.")
    return r


def imposta_abilita(db: Session, e: CreaturaIstanza, istanza_id, *, grado=..., pct=...) -> None:
    r = _sua(db, e, istanza_id)
    kw = {k: v for k, v in (("grado", grado), ("pct", pct)) if v is not ...}
    try:
        PA.imposta(db, r, **kw)
    except PA.IstanzaNonValida as ex:
        raise FamiglioNonValido(str(ex)) from None


def togli_abilita(db: Session, e: CreaturaIstanza, istanza_id) -> None:
    try:
        PA.rimuovi(db, _sua(db, e, istanza_id), con_rami=True)
    except PA.IstanzaNonValida as ex:
        raise FamiglioNonValido(str(ex)) from None


def abilita_di(db: Session, e: CreaturaIstanza, conc: list[dict] | None = None) -> list[dict]:
    """Le abilità dell'esemplare: quelle della specie (le sue concessioni di abilità, lette adesso: `da` = specie,
    il grado della concessione), quelle che una fonte gli concede adesso (`da` = concessa, `fonte` = il suo nome: un
    evento, D386) e le sue (`da` = sua, con grado e percentuale), per nome.
    D400: un'abilità della specie ha la sua istanza sull'esemplare (il livello concesso di una concessione vincolata,
    oppure l'istanza sua consegnata): la riga della specie ne porta l'id, e l'istanza non si ripete. Un'abilità
    consegnata che l'esemplare ha fatto salire (grado o percentuale) è sua, e si mostra come sua.
    [{id (dell'istanza; vuoto per quelle della specie che non l'hanno ancora), abilita_id, nome, tipo, descrizione,
    grado, pct, x, da, fonte?}]"""
    conc = concessioni.di_fonti(db, [e.creatura_id]).get(e.creatura_id, []) if conc is None else conc
    righe = list(db.scalars(select(PgAbilita).where(PgAbilita.creatura_id == e.id).order_by(PgAbilita.id)))
    vincolate = {r.concessione_id: r for r in righe if r.concessione_id is not None}
    out, mostrate = [], set()
    for c in conc:
        if c["oggetto_tipo"] != "abilita":
            continue
        a = AB.per_id(db, c["oggetto_id"])
        grado = (c.get("parametri") or {}).get("grado") or 1
        r = vincolate.get(c["id"])
        if r is None and not c.get("vincolata"):  # consegnata: l'istanza sua, finché è com'era alla consegna
            r = next((x for x in righe if x.abilita_id == c["oggetto_id"] and x.concessione_id is None
                      and x.particolarita_id is None and x.id not in mostrate and x.grado == grado and not x.pct), None)
        if r is not None:
            mostrate.add(r.id)
        out.append({"id": r.id if r is not None else None, "abilita_id": c["oggetto_id"], "nome": c["oggetto"],
                    "tipo": c["oggetto_sottotipo"], "descrizione": a.voce.descrizione or "" if a else "",
                    "grado": grado, "pct": 0, "x": PA.x_di(a) if a else AB.x_predefinito(), "da": "specie"})
    fonti = concessioni.fonti_di(db, {r.concessione_id for r in righe if r.concessione_id is not None})
    ordine = {"specie": 0, "concessa": 1, "sua": 2}
    for r in righe:
        if r.id in mostrate:
            continue
        a = AB.per_id(db, r.abilita_id)
        f = fonti.get(r.concessione_id) if r.concessione_id is not None else None
        out.append({"id": r.id, "abilita_id": r.abilita_id, "nome": a.voce.nome, "tipo": a.sottotipo,
                    "descrizione": a.voce.descrizione or "", "grado": r.grado, "pct": rules.clean(r.pct),
                    "x": PA.x_di(a), "da": "sua" if r.concessione_id is None else "concessa",
                    **({"fonte": (f or {}).get("fonte") or ""} if r.concessione_id is not None else {})})
    return sorted(out, key=lambda x: (catalogo.norm(x["nome"]), ordine[x["da"]]))


# ---------------------------------------------------------------- lettura

def esemplare_out(db: Session, e: CreaturaIstanza, *, legame_id: int | None = None, master: bool = False,
                  oss=None) -> dict:
    """Un esemplare come lo mostrano la scheda del padrone e il bestiario: {id, nome, specie {id, nome, rarita,
    rarita_nome, cavalcabile, livello_riferimento}, livello, exp_pct, viva, descrizione, statistiche [{statistica_id,
    codice, nome, valore, base, crescita}], risorse [{codice, nome, colore, valore, massimo}], abilita (`abilita_di`),
    mosse (D711: ciò che può usare, con la priorità: [{abilita_id, nome, descrizione, priorita}]),
    legame_id (l'istanza di «Legame permanente»), maledizioni (D362: `maledizioni.di`, le nascoste solo al Master),
    stalla (D376), legame (D377: `legame_out`; fra le risorse non c'è)}."""
    c = e.creatura
    righe = statistiche_specie(db, [c.voce_id]).get(c.voce_id, [])
    ri = scheda(db, e) if righe else {"stats": [], "risorse": risorse.dell_esemplare(db, e), "scala": True}
    valori = {r["stat_id"]: rules.stat_total(r) for r in ri["stats"]}
    abilita, preferite = abilita_di(db, e), creature.mosse_esemplare(db, e)
    massimi, attuali = rules.resource_maxes(ri), rules.resource_values(ri)
    return {
        "id": e.id, "nome": creature.nome_di(e), "nome_proprio": e.nome,
        "specie": {"id": c.voce_id, "nome": c.voce.nome, "rarita": c.rarita, "rarita_nome": rules.rarita_nome(c.rarita),
                   "cavalcabile": bool(c.cavalcabile), "livello_riferimento": riferimento(c),
                   "abbozzo": c.voce.stato == "abbozzo"},
        "livello": e.livello, "exp_pct": rules.clean(e.exp_pct or 0), "viva": bool(e.viva),
        "descrizione": e.descrizione or "",
        "statistiche": [{**r, "valore": rules.clean(valori.get(r["statistica_id"], 0))} for r in righe],
        "risorse": [{"codice": d["code"], "nome": d.get("nome") or d["code"], "colore": d.get("colore") or "",
                     "valore": attuali.get(d["code"]), "massimo": massimi.get(d["code"])} for d in ri["risorse"]
                    if d.get("vista", "risorse") == "risorse"],
        "abilita": abilita, "legame_id": legame_id,
        "mosse": list({a["abilita_id"]: {"abilita_id": a["abilita_id"], "nome": a["nome"], "descrizione": a["descrizione"],
                                         "priorita": preferite.get(a["abilita_id"], 0)}
                       for a in abilita if a["tipo"] != "passiva"}.values()),
        "maledizioni": maledizioni.di(db, e, nascosti=master),
        "stalla": _stalla_breve(db, e.stalla_id),
        "legame": legame_out(db, e, master=master, oss=oss),
    }


def per_scheda(db: Session, pg: Character, ri: dict | None = None, *, master: bool = False) -> dict:
    """Ciò che la scheda del PG mostra dei suoi pet: {controllo (D350), in_campo (D375), legati (quanti sono con lui:
    contano nel controllo), affidati (quanti sono in una stalla, D376), esemplari [esemplare_out]}. Il controllo è
    quello della scheda (`ri`, con i suoi modificatori)."""
    ri = _ri(pg) if ri is None else ri
    esemplari, visti = [], set()
    for r in _legami(db, pg_id=pg.id):
        if r.creatura_id in visti:
            continue
        visti.add(r.creatura_id)
        esemplari.append(esemplare_out(db, db.get(CreaturaIstanza, r.creatura_id), legame_id=r.id, master=master,
                                       oss=pg))
    affidati = sum(1 for e in esemplari if e["stalla"] is not None)
    return {"controllo": rules.clean(controllo(ri)), "in_campo": rules.clean(in_campo(ri)),
            "legati": len(nel_controllo(db, pg)), "affidati": affidati, "esemplari": esemplari}


# ---------------------------------------------------------------- le stalle (D375, D376)

def misure_posti(db: Session) -> list[int]:
    """Le misure che danno posti per pet: quelle con il flag `posti_pet`."""
    return catalogo.con_flag(db, "misura", "posti_pet")


def posti(db: Session, pids=None) -> dict[int, int]:
    """{possedimento: posti per pet} dei possedimenti che sono stalle (la somma delle loro misure con il flag, > 0).
    `pids` = solo quelli; vuoto = tutti."""
    mids = misure_posti(db)
    if not mids:
        return {}
    q = (select(PossedimentoMisura.possedimento_id, func.sum(PossedimentoMisura.valore))
         .where(PossedimentoMisura.misura_id.in_(mids)).group_by(PossedimentoMisura.possedimento_id))
    if pids is not None:
        q = q.where(PossedimentoMisura.possedimento_id.in_(list(pids)))
    return {pid: int(v) for pid, v in db.execute(q).all() if v is not None and int(v) > 0}


def occupati(db: Session, pids) -> dict[int, int]:
    """{stalla: quanti pet le sono affidati}."""
    pids = list(pids)
    if not pids:
        return {}
    return dict(db.execute(select(CreaturaIstanza.stalla_id, func.count()).where(CreaturaIstanza.stalla_id.in_(pids))
                           .group_by(CreaturaIstanza.stalla_id)).all())


def stalle(db: Session) -> list[dict]:
    """Le stalle del mondo: [{id, nome, posti, occupati, liberi}], per nome. Qualunque stalla con posto accetta
    (D376: nessun consenso del titolare)."""
    quanti = posti(db)
    occ = occupati(db, quanti)
    out = [{"id": p.id, "nome": p.nome, "posti": quanti[p.id], "occupati": occ.get(p.id, 0),
            "liberi": max(0, quanti[p.id] - occ.get(p.id, 0))}
           for p in db.scalars(select(Possedimento).where(Possedimento.id.in_(list(quanti))))]
    return sorted(out, key=lambda s: (s["nome"].casefold(), s["id"]))


def _stalla_breve(db: Session, pid: int | None) -> dict | None:
    if pid is None:
        return None
    p = db.get(Possedimento, pid)
    return {"id": p.id, "nome": p.nome} if p is not None else None


def affida(db: Session, pg: Character, e: CreaturaIstanza, stalla_id) -> None:
    """Il pet va nella stalla (D376): una stalla con un posto libero. Se era in un'altra, cambia stalla. Che non sia in
    campo lo controlla chi chiama (lo scontro è della rotta)."""
    if isinstance(stalla_id, bool) or not isinstance(stalla_id, int):
        raise FamiglioNonValido("Scegli una stalla.")
    if e.stalla_id == stalla_id:
        raise FamiglioNonValido(f"{creature.nome_di(e)} è già in quella stalla.")
    p = db.get(Possedimento, stalla_id)
    n = posti(db, [stalla_id]).get(stalla_id, 0)
    if p is None or n <= 0:
        raise FamiglioNonValido("Non è una stalla: il possedimento non ha posti per pet.")
    if occupati(db, [stalla_id]).get(stalla_id, 0) >= n:
        raise FamiglioNonValido(f"{p.nome} non ha posti liberi ({n} su {n}).")
    e.stalla_id = p.id
    db.flush()
    _eventi(db, e)


def reclama(db: Session, pg: Character, e: CreaturaIstanza, *, oltre_il_limite: bool = False) -> None:
    """Il pet torna con il PG (D376): se il controllo ha posto, salvo `oltre_il_limite` (lo decide il Master, D30)."""
    if e.stalla_id is None:
        raise FamiglioNonValido(f"{creature.nome_di(e)} è già con {pg.name}.")
    gia, limite = len(nel_controllo(db, pg)), controllo(_ri(pg))
    lg = legame(db, e)  # tornato con il PG conta, salvo il legame sopra la soglia (D375)
    if (lg is None or lg <= soglia(db)) and gia + 1 > limite and not oltre_il_limite:
        raise FamiglioNonValido(f"{pg.name} ha già {gia} pet con sé su un controllo di {rules.fmt_it(limite)}: "
                                "affidane uno prima di reclamarne un altro.")
    e.stalla_id = None
    db.flush()
    _eventi(db, e)


def _eventi(db: Session, e: CreaturaIstanza) -> None:
    """D386: ciò che gli eventi concedono a un pet dipende da dove sta, da chi lo ha legato e se è vivo."""
    from . import eventi  # import locale: gli eventi usano i famigli
    eventi.esemplare_cambiato(db, e)


# ---------------------------------------------------------------- la specie come fonte (D346, D400)
# Una specie concede abilità ai suoi esemplari: le sue concessioni si scrivono con app/concessioni.py come per ogni
# fonte, e si leggono qui (`abilita_di`). Nessun PG o PNG detiene una specie: a loro non arriva nulla.
# D400: **l'esemplare detiene la sua specie**, e ne è vincolato. Le concessioni vincolate della specie diventano le sue
# istanze (`concessioni.allinea`: il livello concesso, con `creatura_id`), quelle non vincolate gli si consegnano
# quando nasce (`creature.nuovo_esemplare`, `concessioni.acquisita`). Così il motore le carica come per un
# personaggio, e ricariche e usi stanno sull'esemplare.

def _specie_di(db: Session, p) -> list[dict]:
    """La specie dell'esemplare, come fonte: [{voce_id, tipo, nome, acquisito_at}]; vuoto per un PG o un PNG."""
    if not isinstance(p, CreaturaIstanza) or p.id is None:
        return []
    v = db.get(Voce, p.creatura_id)
    return [{"voce_id": p.creatura_id, "tipo": "creatura", "nome": v.nome if v is not None else "",
             "acquisito_at": p.created_at or ""}]


def _esemplari_di(db: Session, voce_id: int) -> list:
    """Gli esemplari di quella specie (anche quelli non più vivi: le istanze restano con loro)."""
    return list(db.scalars(select(CreaturaIstanza).where(CreaturaIstanza.creatura_id == voce_id)
                           .order_by(CreaturaIstanza.id)))


concessioni.registra_fonte("creatura", _specie_di, _esemplari_di, vincolata_proposta=True)
