"""Il gruppo (D125) e che cosa vuol dire «insieme» (D126). **D332 (revisione 0070): il gruppo è un'organizzazione**
(app/organizzazioni.py) di un tipo che ha il pezzo `viaggiano_insieme`: questo modulo è la vista «party» delle
organizzazioni, usata dalle rotte di sempre (`/api/gruppi`), dal motore e dagli status. Le tabelle `gruppo` e
`gruppo_membro` non ci sono più: i membri stanno in `appartenenza`, il capogruppo è un rango (`rango.capo`).

Un gruppo è l'elenco di chi viaggia insieme: un nome e i suoi membri, che possono essere PG, PNG ed esemplari di
creature (un famiglio, un alleato di passaggio). Se il tipo è esclusivo (il party del seme lo è, D331) un portatore
sta in un solo gruppo di quel tipo: chi entra in uno esce dall'altro (`spostati`). Lo compone il Master.

**A cosa serve.**
- Fuori dagli scontri **«alleati» sono i membri del proprio gruppo** (in scontro resta il lato alleato): una passiva
  «sempre» che applica uno status «finché l'origine lo mantiene» (D124) lo tiene sui compagni anche fuori dagli
  scontri (`allinea`, quando il gruppo cambia o quando il Master lo chiede).
- **«Insieme» (D126, `insieme`)**: fuori dagli scontri due portatori sono insieme se stanno in una stessa
  organizzazione il cui tipo ha `viaggiano_insieme`; in uno scontro, finché nessuno dei due esce. Ognuno è insieme a
  sé stesso. Una gilda o un regno non fanno «insieme» (il loro tipo non ha il pezzo). Chi esce dal gruppo smette di
  mantenere gli status che vi aveva portato e perde quelli mantenuti dagli altri: lo fa
  `status_istanze.controlla_mantenuti`, prima del commit.
- Il riposo del gruppo e la scelta dei personaggi per `avanza_tempo` **propongono** i membri del gruppo (`proposti`):
  il Master li cambia.
Nessun comportamento dipende dal nome del gruppo (D119): il programma lo indica per id.

**Sciogliere un gruppo lo archivia** (D359, `sciogli`): la storia e i membri di allora restano.

**Il capogruppo (D251).** È il rango segnato `capo` dell'organizzazione (D332): riceve le ricompense «una sola» di
una missione e poi le divide. Uno solo (lo garantisce il database); chi esce dal gruppo smette di esserlo. Lo sceglie
il Master (`imposta_capogruppo`): se il gruppo non ha ancora un rango di capo, nasce «Capogruppo».
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import portatore as PT
from . import memo
from . import engine as E
from . import organizzazioni as OR
from . import risorse, rules
from . import status as ST
from . import status_istanze as SI
from . import uso as USO
from .accesso import per_id
from .models import Appartenenza, Character, CreaturaIstanza, Npc, Regno, Voce

NOME_MAX = 80
MEMBRI_MAX = 60
NOME_SEED = "Gruppo di Alba Chiara"  # il gruppo che nasce con i dati di esempio, come quello della revisione 0043
NOME_CAPO = "Capogruppo"  # il rango di capo che nasce quando il Master sceglie il capogruppo (D251, D332)
_LEGGI = object()  # in `insieme`: lo scontro in corso si legge dal database


class GruppoNonValido(ValueError):
    pass


def _fai(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except OR.OrganizzazioneNonValida as e:
        raise GruppoNonValido(str(e)) from None


# ---------------------------------------------------------------- lettura

def tutti(db: Session) -> list[Regno]:
    """I gruppi: le organizzazioni il cui tipo ha `viaggiano_insieme`, nell'ordine in cui sono nate. Un gruppo sciolto
    (archiviato, D359) esce dall'elenco."""
    ids = OR.tipi_con(db, OR.INSIEME)
    return list(db.scalars(select(Regno).join(Voce, Voce.id == Regno.voce_id)
                           .where(Regno.tipo_id.in_(ids or [-1]), Voce.stato != "archiviata").order_by(Regno.voce_id)))


def gruppo(db: Session, gid: int) -> Regno | None:
    """Il gruppo con quell'id, se non è sciolto (D359)."""
    g = per_id(db, Regno, gid)
    return g if g is not None and OR.ha(db, g, OR.INSIEME) and not OR.archiviata(g) else None


def membri(db: Session, g: Regno) -> list:
    """Chi viaggia nel gruppo, nell'ordine in cui è entrato: PG, PNG ed esemplari di creature. Di una personalità c'è
    il corpo (D590): è lui che riposa, riceve le aure, sta nello scontro."""
    return list(dict.fromkeys(PT.corpo(p) for p in OR.membri(db, g)))


def gruppi_del_corpo(db: Session, p) -> list[Regno]:
    """I gruppi di un portatore e di tutte le sue personalità (D590)."""
    chi = PT.tutte(p) if isinstance(p, Npc) else [p]
    return list({g.voce_id: g for x in chi for g in gruppi_di(db, x)}.values())


def gruppo_di(db: Session, p) -> Regno | None:
    """Il gruppo in cui sta il portatore (il primo in cui è entrato, se il tipo non è esclusivo), o None."""
    gs = gruppi_di(db, p)
    return gs[0] if gs else None


def gruppi_di(db: Session, p) -> list[Regno]:
    """I gruppi del portatore, senza quelli sciolti (D359: lì è un membro di allora, non viaggia più con loro)."""
    return OR.di(db, p, flag=OR.INSIEME, archiviate=False)


def stesso_gruppo(db: Session, a, b) -> bool:
    ga = {g.voce_id for g in gruppi_di(db, a)}
    return bool(ga) and any(g.voce_id in ga for g in gruppi_di(db, b))


def _stesso(a, b) -> bool:
    return a is not None and b is not None and type(a) is type(b) and a.id == b.id


def insieme(db: Session, a, b, stato=_LEGGI) -> bool:
    """**Due portatori sono insieme?** (D126). Ognuno è insieme a sé stesso. Se tutti e due sono combattenti dello
    scontro in corso (`stato`; senza indicarlo si legge dal database), sono insieme finché nessuno dei due esce
    (`engine.esce`). **Se uno dei due è nello scontro e l'altro no, non sono insieme** (D192), qualunque sia il gruppo.
    Fuori dagli scontri decide il gruppo: insieme se sono nello stesso."""
    if _stesso(a, b):
        return True
    if stato is _LEGGI:
        stato = SI.scontro_attivo(db)
    ca, cb = SI.in_scontro(stato, a), SI.in_scontro(stato, b)
    if ca is not None and cb is not None:
        return not ca.get("uscito") and not cb.get("uscito")
    # chi è uscito dallo scontro (D126) non vi è più: con chi è fuori decide il gruppo, come prima
    dentro_a, dentro_b = ca is not None and not ca.get("uscito"), cb is not None and not cb.get("uscito")
    if dentro_a != dentro_b:
        return False
    ga = {g.voce_id for g in gruppi_del_corpo(db, a)}
    return bool(ga) and any(g.voce_id in ga for g in gruppi_del_corpo(db, b))


def per_api(db: Session, g: Regno) -> dict:
    """{id, nome, creato_at, membri: [{tipo (pg, npc, creatura), id, nome}], capogruppo: {tipo, id, nome} o null}."""
    capo = capogruppo(db, g)
    return {"id": g.voce_id, "nome": g.voce.nome, "creato_at": g.voce.created_at, "exp_modo": g.exp_modo,
            "membri": [chiave_api(p) for p in OR.membri(db, g)],
            "capogruppo": chiave_api(capo) if capo is not None else None}


def capogruppo(db: Session, g: Regno):
    """Il capogruppo (D251): chi tiene il rango di capo, o None."""
    return OR.capo(db, g)


def proposti_portatori(db: Session) -> list:
    """**Chi il riposo del gruppo e «Il tempo passa» propongono** (D125): tutti i membri del primo gruppo che ne ha,
    PG, PNG ed esemplari di creature (D15, D29: il tempo passa per ogni portatore). Il Master li cambia. Vuoto se
    nessun gruppo ha membri.
    **D406: chi è al tavolo.** Se la sessione in corso dice quali PG sono presenti, i PG proposti sono solo loro
    (anche quelli fuori dal gruppo), e degli altri membri restano i PNG e gli esemplari che non sono pet di un PG
    assente. Un assente non si tocca."""
    from . import famigli, sessioni  # import locale: le sessioni leggono la campagna
    chi: list = []
    for g in tutti(db):
        chi = membri(db, g)
        if chi:
            break
    al_tavolo = sessioni.presenti(db)
    if al_tavolo is None:
        return chi
    ids = {c.id for c in al_tavolo}

    def resta(p) -> bool:
        if isinstance(p, Character):
            return False  # i PG sono quelli al tavolo, qui sotto
        if isinstance(p, CreaturaIstanza):
            padrone = famigli.padrone_id(db, p)
            return padrone is None or padrone in ids
        return True
    return list(al_tavolo) + [p for p in chi if resta(p)]


def proposti(db: Session) -> list[int]:
    """Gli id dei PG fra i proposti (`proposti_portatori`)."""
    return [p.id for p in proposti_portatori(db) if isinstance(p, Character)]


def chiave_api(p) -> dict:
    """{tipo (pg, npc, creatura), id, nome}: come le rotte indicano un portatore."""
    return OR.chiave_api(p)


# ---------------------------------------------------------------- scrittura (solo il Master: routers/gruppi.py)

def _nome(nome) -> str:
    n = " ".join(str(nome or "").split())
    if not n or len(n) > NOME_MAX:
        raise GruppoNonValido(f"Il nome del gruppo va da 1 a {NOME_MAX} caratteri.")
    return n


def risolvi_membri(db: Session, righe) -> list:
    """[{tipo, id}] → i portatori, senza doppioni. Un portatore che non esiste è rifiutato."""
    out, visti = [], set()
    for r in righe or []:
        tipo, pid = (r.get("tipo"), r.get("id")) if isinstance(r, dict) else (getattr(r, "tipo", None), getattr(r, "id", None))
        p = PT.prendi(db, tipo, pid)
        if p is None:
            raise GruppoNonValido(f"Membro non trovato: {tipo} {pid}.")
        if (tipo, pid) not in visti:
            visti.add((tipo, pid))
            out.append(p)
    if len(out) > MEMBRI_MAX:
        raise GruppoNonValido(f"Al più {MEMBRI_MAX} membri in un gruppo.")
    return out


def _tipo_party(db: Session) -> int:
    tid = OR.primo_tipo_con(db, OR.INSIEME)
    if tid is None:
        raise GruppoNonValido("Nessun tipo di organizzazione fa viaggiare insieme i suoi membri: creane uno "
                              "(Mondo → Organizzazioni) prima di comporre un gruppo.")
    return tid


def crea(db: Session, nome: str, chi: list | None = None, *, avvisi_tempo: list | None = None
         ) -> tuple[Regno, list[dict]]:
    """Un gruppo nuovo (un'organizzazione del primo tipo che fa viaggiare insieme), con i suoi membri. Chi era in un
    altro gruppo dello stesso tipo esclusivo passa a questo. Ritorna (gruppo, spostati: [{nome, da}])."""
    g = _fai(OR.crea, db, _nome(nome), _tipo_party(db))
    return g, imposta_membri(db, g, chi or [], avvisi_tempo=avvisi_tempo)


def rinomina(db: Session, g: Regno, nome: str) -> Regno:
    _fai(OR.modifica, db, g.voce_id, nome=_nome(nome))
    return g


def imposta_exp_modo(db: Session, g: Regno, modo: str) -> None:
    """D711: come il party divide l'EXP di una caccia, fra chi partecipa (`rules.EXP_MODES`)."""
    if modo not in rules.EXP_MODES:
        raise GruppoNonValido("L'EXP di un gruppo è intera o divisa.")
    g.exp_modo = modo
    db.flush()


def imposta_membri(db: Session, g: Regno, chi: list, *, avvisi_tempo: list | None = None) -> list[dict]:
    """**I membri del gruppo diventano questi** (D125). Chi era in un altro gruppo dello stesso tipo esclusivo passa a
    questo; chi non c'è più esce. Chi esce smette di mantenere gli status che aveva portato e perde quelli che gli
    altri mantenevano su di lui (`status_istanze.controlla_mantenuti`); chi entra riceve ciò che le passive «sempre»
    dei compagni tengono sul gruppo, e porta le sue (`allinea`). Il Master compone: i requisiti d'ingresso non
    fermano (D331, forzato). D480: un PG che entra indietro rispetto al presente del gruppo lo raggiunge; uno avanti
    resta dov'è, e l'avviso per il Master si aggiunge a `avvisi_tempo` (`presenti.allinea_al_gruppo`). Ritorna
    [{nome, da}] di chi è passato da un altro gruppo."""
    voluti = {p.portatore_id: p for p in chi}
    spostati = []
    usciti = []
    restano: list = []
    for a in OR.righe(db, g):
        if a.portatore_id not in voluti:
            usciti.append(OR.portatore_di(db, a))
            db.delete(a)
        else:
            restano.append(voluti.pop(a.portatore_id))
    db.flush()
    esclusivo = OR.ha(db, g, OR.ESCLUSIVA)
    for p in voluti.values():
        for altro in OR.di(db, p, archiviate=False):
            if altro.voce_id != g.voce_id and altro.tipo_id == g.tipo_id and (esclusivo or g.esclusiva
                                                                               or altro.esclusiva):
                spostati.append({"nome": p.name, "da": altro.voce.nome})
                OR.esce(db, altro, p)
        _fai(OR.entra, db, g, p, forza=True)
    db.flush()
    SI.controlla_mantenuti(db)
    if voluti:
        allinea(db, g)
    _missioni_cambiate(db, usciti + list(voluti.values()))
    from . import presenti  # import locale: i presenti leggono l'orologio
    avvisi = presenti.allinea_al_gruppo(db, g.voce.nome, restano, list(voluti.values()))
    if avvisi_tempo is not None:
        avvisi_tempo.extend(avvisi)
    return spostati


def _missioni_cambiate(db: Session, chi: list) -> None:
    """D253: chi entra in un gruppo o ne esce riceve o perde ciò che concedono le missioni aperte del gruppo (e,
    D385, gli eventi del gruppo che durano)."""
    from . import eventi, missioni  # import locale: le missioni usano i gruppi
    missioni.membri_cambiati(db, [p for p in chi if p is not None])
    eventi.membri_cambiati(db, [p for p in chi if p is not None])


def imposta_capogruppo(db: Session, g: Regno, p) -> None:
    """**Il capogruppo diventa `p`** (D251), che deve essere un membro del gruppo; None = nessuno. Il capogruppo è il
    rango di capo (D332): se il gruppo non lo ha, nasce «Capogruppo»."""
    a = OR.riga_di(db, g, p) if p is not None else None
    if p is not None and a is None:
        raise GruppoNonValido(f"{p.name} non è nel gruppo «{g.voce.nome}»: il capogruppo è uno dei membri.")
    x = OR.rango_capo(db, g)
    if x is not None:
        for r in db.scalars(select(Appartenenza).where(Appartenenza.rango_id == x.id)):
            if r is not a:
                r.rango_id = None
        db.flush()  # prima si toglie il rango al capogruppo di prima: il capo è uno solo
    if a is None:
        return
    if x is None:
        x = _fai(OR.crea_rango, db, g.voce_id, NOME_CAPO, ordine=100, capo=True)
    _fai(OR.imposta_rango, db, g, p, x.id)


def togli(db: Session, p) -> Regno | None:
    """Il portatore esce dal suo gruppo (e non entra in nessun altro). Ritorna il gruppo che ha lasciato."""
    g = gruppo_di(db, p)
    if g is None:
        return None
    OR.esce(db, g, p)
    SI.controlla_mantenuti(db)
    _missioni_cambiate(db, [p])
    return g


def sciogli(db: Session, g: Regno) -> None:
    """**Sciogliere un gruppo lo archivia** (D359), come ogni organizzazione: esce dagli elenchi, la sua storia e i
    membri di allora restano (le righe di `appartenenza`, le missioni chiuse e aperte, la reputazione verso di lui).
    I membri non viaggiano più insieme: chi manteneva uno status sui compagni smette (`controlla_mantenuti`, in
    `organizzazioni.modifica`), e possono entrare in un altro gruppo dello stesso tipo esclusivo. Si riporta fra gli
    attivi da Mondo → Organizzazioni."""
    _fai(OR.modifica, db, g.voce_id, archiviata=True)
    memo.dimentica(db)


def seed(db: Session, pg: list[Character]) -> Regno | None:
    """I dati di esempio: «Gruppo di Alba Chiara» con i PG, come la revisione 0043 (e la 0070) lo crea sui dati veri."""
    if not pg or tutti(db):
        return None
    g = OR.crea(db, NOME_SEED, _tipo_party(db))
    for p in pg:
        OR.entra(db, g, p, forza=True)
    db.flush()
    return g


# ---------------------------------------------------------------- le passive «sempre» fuori dagli scontri (D125)

def allinea(db: Session, g: Regno) -> list[dict]:
    """**Fuori dagli scontri «alleati» sono i membri del gruppo** (D125). Le passive «sempre» (innesco `passivo`) dei
    membri che hanno abilità del catalogo (PG e PNG) applicano ai compagni gli status «finché l'origine lo mantiene»
    (D124) che il motore applicherebbe in uno scontro al lato alleato: con il motore stesso (`engine.run_effects`), su
    uno stato di lavoro in cui i membri del gruppo sono tutti alleati. Gli altri effetti di quelle passive (un danno,
    uno status a tempo) sono cose di uno scontro e qui non agiscono: riapplicarli ogni volta che il gruppo cambia li
    ripeterebbe. Uno status già mantenuto dalla stessa origine non si somma (`engine.stessa_origine`). Poi gli status
    tornano sulle righe con le tre operazioni (`status_istanze.sincronizza`). Ritorna [{portatore, nome}] di ciò che
    è arrivato."""
    chi = membri(db, g)
    if len(chi) < 1:
        return []
    tab = ST.per_scontro(db)
    cbs = []
    for i, p in enumerate(chi):
        ab = USO.per_motore(db, p)
        cb = E.combatant(f"g{i}", SI.nome_di(p), "alleati", 1, abilita=ab)
        cb["portatore"] = SI.chiave_di(p)
        cb["status"] = [SI._per_motore(tab, r) for r in SI._righe(db, p)]
        cbs.append(cb)
    state = E.new_state(cbs, risorse.codici(db), tab)
    prima = {cb["id"]: len(cb["status"]) for cb in cbs}
    ctx = E.Ctx(state, None, None)
    for cb in cbs:
        for ab in cb.get("abilita") or []:
            m = E.mech_of(ab)
            effs = [e for e in m.effetti if e.trigger.evento == "passivo" and e.azione.op == "status_applica"
                    and e.azione.applicazione is not None and e.azione.applicazione.finche_origine]
            if m.tipo != "passiva" or not effs or not E.vale(ctx, cb, ab):
                continue
            try:
                E.run_effects(ctx, cb, effs, [], {**ab, "_m": m}, f"gruppo.{E.kid(ab)}", False, only_event=None)
            except E.EngineError:  # un bersaglio da scegliere: fuori da uno scontro non c'è chi lo sceglie
                continue
    fonti = {cb["id"]: cb["portatore"] for cb in cbs}
    out = []
    for p, cb in zip(chi, cbs):
        out += [{"portatore": SI.nome_di(p), "nome": st["nome"]} for st in cb["status"][prima[cb["id"]]:]]
        SI.sincronizza(db, p, cb["status"], tab, None, "sistema", fonti=fonti)
    db.flush()
    return out


def allinea_di(db: Session, p) -> list[dict]:
    """`allinea` per il gruppo del portatore, se ne ha uno."""
    g = gruppo_di(db, p)
    return allinea(db, g) if g is not None else []
