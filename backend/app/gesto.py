"""**Un solo gesto** (D224): *chi* usa *quale abilità* su *uno o più bersagli*, con un interruttore **stima / applica**.

- **Chi agisce e i bersagli** sono voci di un'unica lista di entità: PG, PNG, esemplari di creature (portatori
  salvati, caricati dal nucleo: app/portatore_motore.py) e bersagli «a voce» (inventati sul momento: stanno nello
  stato e non si salvano). Il Master vede tutto e fa agire chiunque; un giocatore agisce con il suo PG. È un filtro
  della stessa lista (`entita`), non una strada a parte.
- **Stima**: il motore risolve l'azione due volte su copie (tiri al minimo e al massimo, `engine.preview`); nessuna
  tabella cambia. Dà per ogni bersaglio il minimo e il massimo, la probabilità di colpire e di critico, il valore
  atteso per lancio, quanti lanci servono per abbatterlo e la resa per punto di costo. Il Simulatore è questa stima
  (con le `ipotesi`: grado, bonus ai danni, risorse piene); l'anteprima di «Usa abilità» anche.
- **Applica**: il motore esegue l'azione (`engine.act`), poi il nucleo riscrive su ogni portatore ciò che è cambiato
  (`portatore_motore.salva`), l'oggetto usato si consuma (D166), l'uso entra nello storico (D2) e nel registro delle
  plance. «Usa abilità» della plancia e l'uso di un oggetto sono questa applicazione.
- **Lo scontro strutturato** (routers/scontri.py) è uno strato facoltativo sopra lo stesso nucleo: turni, più
  combattenti, storico, «Annulla». Qui non serve.

Niente casi per tipo di entità (D112, D119): il lato di ogni bersaglio lo dice chi lo sceglie (`lato`), altrimenti il
lato dell'abilità; ciò che un'entità non ha (una plancia, una scheda) semplicemente non c'è.
"""
from __future__ import annotations

import copy
import math
import random
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import portatore as PT
from . import engine as E
from . import improvvisati as IMP
from . import classi, creature, fasce_vita, incontrati, incontri, modificatori, oggetti, personalita, presenti, regole, ricordi, risorse, rules, serialize, status, tempo, visione
from . import pg_abilita as PA
from . import portatore_motore as PM
from . import status_istanze as SI
from . import tipi_danno as TD
from . import uso as USO
from .models import Character, CreaturaIstanza, Npc, OggettoIstanza, User

ENTITA = PT.MODELLI
ATTORE = "io"  # l'id di chi agisce nello stato; i bersagli sono «bersaglio», «bersaglio2»…
MAX_BERSAGLI = 20
VITA_A_VOCE = 1e9  # un bersaglio «a voce» senza vita indicata non muore, e la sua vita non si mostra


class GestoNonValido(ValueError):
    """La richiesta non si può eseguire (422)."""


class NonTrovato(GestoNonValido):
    """L'entità o l'abilità non c'è (404)."""


class Vietato(GestoNonValido):
    """Chi chiede non può farlo (403)."""


def cid_bersaglio(i: int) -> str:
    return "bersaglio" if i == 0 else f"bersaglio{i + 1}"


# ---------------------------------------------------------------- entità

def portatore(db: Session, tipo: str, eid) -> PM.Portatore:
    """L'entità che agisce o subisce: di una personalità, il PNG che ha il corpo (D590)."""
    m = ENTITA.get(tipo)
    p = db.get(m, eid) if m is not None and isinstance(eid, int) else None
    if p is None:
        raise NonTrovato({"pg": "Personaggio non trovato.", "npc": "PNG non trovato."}.get(tipo, "Creatura non trovata."))
    if isinstance(p, CreaturaIstanza) and not incontri.al_tavolo(db, p):
        # D235: l'esemplare di un incontro sospeso o chiuso, o di uno scontro finito, non è un'entità del tavolo
        raise NonTrovato(f"{PM.nome_di(p)} non è al tavolo.")
    return PT.corpo(p)


def _scelto(db: Session, user: User, p: PM.Portatore, eid) -> PM.Portatore:
    """D590: la personalità indicata. Il Master ne indica una qualunque (e la mette in scena, `applica`); chi gioca
    ha davanti solo quella in scena."""
    if not isinstance(p, Npc):
        return p
    v = db.get(Npc, eid)
    if user.role != "master" and v is not PT.volto(p):
        raise NonTrovato("PNG non trovato.")
    return v


def agisce(user: User, p: PM.Portatore) -> bool:
    """Chi può far agire il portatore: il Master chiunque, un giocatore il suo PG."""
    return user.role == "master" or getattr(p, "owner_id", None) == user.id


def _esemplari_in_gioco(db: Session) -> list[CreaturaIstanza]:
    """Gli esemplari che sono al tavolo adesso (D235, `incontri.al_tavolo`): vivi, di un incontro in corso o nello
    scontro in corso."""
    return incontri.esemplari_al_tavolo(db)


def _voce_entita(p: PM.Portatore, sotto: str = "") -> dict:
    corpo = PT.corpo(p)
    ri = serialize.bearer_input(corpo)
    mx, val = rules.resource_maxes(ri), rules.resource_values(ri)
    return {"tipo": PM.tipo_di(p), "id": p.id, "nome": SI.nome_suo(p), "livello": PM.livello_di(corpo), "sotto": sotto,
            "hp": rules.clean(rules.num(val.get("hp"))), "hp_max": rules.clean(rules.num(mx.get("hp")))}


def _ridotta(voce: dict, lettore: visione.Lettore, p: PM.Portatore, soglia: float) -> dict | None:
    """**La voce come la vede chi guarda** (D354, D371): il portatore in sé (`sotto`: classe, ruolo o specie) esatto o
    niente, il livello esatto o la sua fascia (D243), la vita esatta o a parole (`stato_vita`). None = non sa che
    esiste (il Master gliel'ha nascosto)."""
    g = {k: lettore.grado(p, k) for k in ("", "livello", "vita")}
    if g[""] < visione.ESISTE:
        return None
    out = {**voce, "vista": {k or "entita": v for k, v in g.items()}}
    if g[""] < visione.ESATTO:
        out["sotto"] = ""
    if g["livello"] < visione.ESATTO:
        out["livello"] = None
        if g["livello"] >= visione.MINIMO:
            out["fascia"] = list(rules.fascia_di_livello(PM.livello_di(PT.corpo(p))))
    if g["vita"] < visione.ESATTO:
        if g["vita"] >= visione.MINIMO:
            out["stato_vita"] = E.stato_vita(voce["hp"], voce["hp_max"], soglia)
            out["vita_pct"] = E.vita_a_occhio(voce["hp"], voce["hp_max"], soglia)  # D506
        out["hp"] = out["hp_max"] = None
    return out


def osservatore(db: Session, user: User, come: dict | None = None) -> Character | None:
    """Con quale PG guarda un giocatore (D371: la visione è di un PG): `come` = {tipo: "pg", id} se è suo, altrimenti
    il suo primo PG; None se non ne ha."""
    pg = list(db.scalars(select(Character).where(Character.owner_id == user.id).order_by(Character.id)))
    scelto = next((c for c in pg if come and come.get("tipo") == "pg" and c.id == come.get("id")), None)
    return scelto or (pg[0] if pg else None)


def entita(db: Session, user: User, come: dict | None = None) -> dict:
    """**La lista unica delle entità** (D224), filtrata per chi la chiede: `chi` = con chi può agire (il Master con
    tutti, un giocatore con i suoi PG); `bersagli` = su chi (i PG, i PNG, gli esemplari al tavolo; D231).
    Ogni voce: {tipo, id, nome, livello, sotto, hp, hp_max}. In più rarità e taglie per un bersaglio «a voce»
    descritto come una creatura.
    D354, D371: un giocatore vede ogni voce come la vede il PG con cui guarda (`come`, altrimenti il suo primo PG;
    `osservatore`): i suoi PG interi; degli altri, alla partenza, il nome, la fascia di livello (`fascia`: [da, a],
    a = None per l'ultima, D243) e la vita a parole (`stato_vita`); di un compagno di gruppo la vita esatta; di più
    se il Master lo rivela (app/visione.py). `vista` = i gradi con cui la vede. Il Master con `come` (D354 passo 5,
    «guarda come»): i bersagli come li vede quel PG (interi i PG del suo giocatore); agisce sempre con tutti.
    `tiri_a_mano`: se chi chiede può dare i propri tiri (il Master sempre; un giocatore se la regola
    `dadi_del_tavolo` è «sì», app/regole.py)."""
    master = user.role == "master"
    pg = list(db.scalars(select(Character).order_by(Character.id)))
    nomi = classi.nomi_attuali(db)
    from . import sessioni  # import locale: D406, chi è al tavolo (per scegliere «il gruppo» fra i bersagli)
    al_tavolo = sessioni.presenza(db)
    tutte = [(c, {**_voce_entita(c, nomi.get(c.id, "")), "presente": al_tavolo is None or c.id in al_tavolo})
             for c in pg]
    tutte += [(n, _voce_entita(n, n.role or "")) for n in db.scalars(select(Npc).order_by(Npc.id))]
    tutte += [(e, _voce_entita(e, e.creatura.voce.nome)) for e in _esemplari_in_gioco(db)]
    guarda = db.get(Character, come["id"]) if master and come and come.get("tipo") == "pg" else None
    if master and guarda is None:
        voci = [v for _, v in tutte]
        chi = voci
    else:
        oss = guarda if master else osservatore(db, user, come)
        padrone = oss.owner_id if master else user.id
        lettore, soglia = visione.Lettore(db, oss), fasce_vita.per_motore(db)  # D506
        suoi = [v for p, v in tutte if isinstance(p, Character) and p.owner_id == padrone]
        voci = [v if isinstance(p, Character) and p.owner_id == padrone else _ridotta(v, lettore, p, soglia)
                for p, v in tutte if PT.volto(p) is p or (isinstance(p, Character) and p.owner_id == padrone)]
        voci = [v for v in voci if v is not None]  # D590: di un PNG, la personalità in scena
        if oss is not None:  # D511: i PNG con i nomi che il PG conosce (app/png_nomi.py)
            from . import png_nomi
            voci = png_nomi.Nomi(db, oss).maschera(voci)
        chi = [v for _, v in tutte] if master else suoi
    return {"chi": chi, "bersagli": voci, "rarita": list(rules.rarities()),
            "taglie": [s["v"] for s in rules.sizes()], "tiri_a_mano": master or regole.dadi_del_tavolo(db)}


# ---------------------------------------------------------------- il paradigma

def uso_azione(db: Session, p: PM.Portatore, par: dict) -> dict:
    """Ciò che del paradigma va al motore con l'azione (`uso.per_azione`), più, per chi ha una scheda, **le sue
    statistiche di combattimento con le righe delle abilità passive la cui condizione d'uso è vera in questa azione**
    (D112, `condizione`): sul combattente quelle righe tacciono; qui si ricalcolano con i modificatori nel contesto
    dell'azione (`par["attivi"]`), e il motore li usa per chi agisce (`uso.valori`)."""
    uso = USO.per_azione(par)
    if PM._ha_scheda(p):
        mods = modificatori.del_portatore(db, p, in_uso=par.get("attivi") or [])
        if any(m.get("condizione") and not m.get("tace") for m in mods):
            stat_vals, calc, tetti = rules.valori_scheda(rules.con_modificatori(serialize.bearer_input(p), mods))
            uso["valori"] = {"stat": stat_vals, "calcolo": calc, "tetti": tetti}
    return uso


def paradigma(db: Session, p: PM.Portatore | None, cb: dict, abilita: str | None, nodi: list[int],
              grado_lancio: int | None = None):
    """L'istanza del catalogo che il combattente sta per usare e il paradigma verificato (D10): (istanza, paradigma).
    (None, None) se l'abilità non è un'istanza del catalogo (l'attacco base, l'uso di un oggetto): lì non c'è un
    albero, e indicare dei nodi è un errore. L'istanza deve essere di chi agisce."""
    iid = USO.istanza_di_chiave(abilita)
    if iid is None or p is None:
        if nodi or grado_lancio is not None:
            raise GestoNonValido("Il paradigma si sceglie solo per le abilità del catalogo.")
        return None, None
    r = PA.istanza(db, iid)
    q = PA.portatore_di(db, r) if r is not None else None
    if r is None or q is None or PA.chiave_di(q) != PM.chiave_di(p):
        raise GestoNonValido(f"{cb['nome']} non conosce questa abilità.")
    try:
        par = USO.paradigma(db, p, r, nodi, grado_lancio)
    except USO.UsoNonValido as ex:
        raise GestoNonValido(str(ex)) from None
    par["_uso"] = uso_azione(db, p, par)
    return r, par


# ---------------------------------------------------------------- i bersagli «a voce»

def a_voce(db: Session, cid: str, e: dict, lato: str) -> dict:
    """Un bersaglio inventato sul momento: con `livello` (e rarità, taglia) è una creatura con i numeri della sua
    scala, come una riga dell'incontro; altrimenti ha la vita, la difesa, l'evasione e la resistenza indicate (a tutti
    i tipi di danno del catalogo tranne il puro, D41). Senza vita indicata non muore e la sua vita non si mostra."""
    nome = str(e.get("nome") or "").strip()[:60] or "Bersaglio"
    if e.get("livello") is not None:
        cb = PM.creature_da_righe([{"name": nome, "count": 1, "level": e["livello"],
                                    "rarity": e.get("rarita") or rules.rarita_chiavi()[0],
                                    "size": e.get("taglia") or "Normale"}], "voce")[0]
        cb.update({"id": cid, "lato": lato, "rif": f"voce:{cid}"})
        return cb
    res = rules.num(e.get("resistenza"))
    cb = E.combatant(cid, nome, lato, rules.num(e.get("hp")) or VITA_A_VOCE,
                     stat_vals={"evasione": rules.num(e.get("evasione")), "difesa": rules.num(e.get("difesa")),
                                "difesaMag": 0},
                     resistenze={k: res for k in TD.tutti(status.tipi_danno(db), senza_puro=True)} if res else None)
    if not e.get("hp"):
        cb["vita_nascosta"] = True
    return cb


# ---------------------------------------------------------------- preparare il gesto

@dataclass
class Gesto:
    """Lo stato del motore pronto per l'azione, con chi agisce, i bersagli e ciò che serve dopo."""
    state: dict
    attore: PM.Portatore
    caricati: list[PM.Caricato]
    azione: dict
    ab: dict
    istanza: object = None
    par: dict | None = None
    bersagli: list[dict] = field(default_factory=list)  # [{cid, entita, portatore}]
    volti: list[Npc] = field(default_factory=list)  # D590: le personalità indicate, da mettere in scena se si applica
    improvvisato: dict | None = None  # D401: la definizione in linea, se è un incantesimo improvvisato


def _lato_abilita(ab: dict) -> str:
    m = E.mech_of(ab)
    return (m.effetti[0].bersaglio.lato if m.effetti else "se") or "se"


def _lato(e: dict, ab: dict) -> str:
    """Il lato del bersaglio nello stato: lo dice chi lo sceglie (`alleato`, `nemico`); altrimenti quello
    dell'abilità («qualsiasi» = nemico)."""
    scelto = e.get("lato") or ("alleato" if _lato_abilita(ab) in ("se", "alleato", "pet") else "nemico")
    return "alleati" if scelto == "alleato" else "nemici"


def _pet_del_pg(db: Session, p, ab: dict) -> dict[int, CreaturaIstanza]:
    """D378: i pet che un'abilità di comando raggiunge fuori dallo scontro: quelli vivi con il PG che agisce (non
    affidati a una stalla, D376). Solo se un effetto ha per bersaglio i propri pet."""
    if not isinstance(p, Character) or all(e.bersaglio.lato != "pet" for e in E.mech_of(ab).effetti):
        return {}
    from . import famigli  # import locale: famigli non dipende dal gesto
    return {e.id: e for e in famigli.con_padrone(db, p) if e.viva}


def prepara(db: Session, user: User, chi: dict, abilita: str | None, bersagli: list[dict], nodi: list[int] | None = None,
            ipotesi: dict | None = None, improvvisato: dict | None = None, grado_lancio: int | None = None,
            oggetto: int | None = None) -> Gesto:
    """Carica chi agisce e i bersagli nello stato del motore. `chi` e ogni bersaglio = {tipo, id} (pg, npc,
    creatura) oppure {tipo: "voce", nome, …}; un bersaglio uguale a chi agisce è «su di sé». `abilita` = la chiave
    dell'abilità nello stato (quella che `abilita_di` dà in `id`). `ipotesi` (solo per la stima): {grado, bonus_danni,
    risorse_piene}. `improvvisato` (D401) = la definizione in linea di un incantesimo improvvisato, al posto di
    `abilita`: passa dalle stesse funzioni di ogni lancio (app/improvvisati.py) e non crea nessuna abilità.
    `oggetto` (D714) = la copia di chi agisce su cui si usa un'abilità che agisce su un oggetto."""
    if len(bersagli or []) > MAX_BERSAGLI:
        raise GestoNonValido(f"Al massimo {MAX_BERSAGLI} bersagli.")
    tab = status.per_scontro(db)
    p, me, ca = _attore(db, user, chi, tab)
    if isinstance(p, Character):  # D468: PNG ed esemplari vivono fino al presente del PG che agisce
        tempo.leggi_al(db, presenti.presente(db, p))
    d_imp = par_imp = None
    if improvvisato is not None:
        if p is None:
            raise GestoNonValido("Improvvisa un incantesimo un personaggio, un PNG o un esemplare, non un'entità «a voce».")
        try:
            d_imp, par_imp, ab_imp = IMP.prepara(db, p, improvvisato, nodi, USO.PREFISSO_IMPROVVISATO + "1", me,
                                                     grado_lancio=grado_lancio)
        except IMP.ImprovvisatoNonValido as ex:
            raise GestoNonValido(str(ex)) from None
        me.setdefault("abilita", []).append(ab_imp)
        abilita = ab_imp["id"]
    ab = E.ability(me, str(abilita or ""))
    if ab is None:
        raise NonTrovato(f"{me['nome']} non conosce questa abilità.")
    if E.mech_of(ab).tipo == "passiva":
        raise GestoNonValido(f"{ab['nome']} è una passiva: non si usa.")
    iid = oggetti.istanza_di_chiave(abilita)
    if iid is not None:
        try:
            oggetti.puo_usare(db, iid)  # D166: senza cariche non si usa finché non tornano
        except oggetti.OggettoNonValido as ex:
            raise GestoNonValido(str(ex)) from None
    limite = quanti_bersagli(ab)
    if limite and len(bersagli or []) > limite:
        raise GestoNonValido(f"{ab['nome']} raggiunge un solo bersaglio." if limite == 1
                             else f"{ab['nome']} raggiunge al massimo {limite} bersagli.")
    if d_imp is not None:
        r, par = None, par_imp
        par["_uso"] = uso_azione(db, p, par)
    else:
        r, par = paradigma(db, p, me, abilita, list(nodi or []), grado_lancio)
    combattenti, caricati, scelti = [me], [ca] if ca is not None else [], []
    visti = {(PM.tipo_di(p), p.id): ATTORE} if p is not None else {}
    volti = [_scelto(db, user, p, chi.get("id"))] if isinstance(p, Npc) else []
    pet = _pet_del_pg(db, p, ab)
    for i, e in enumerate(bersagli or []):
        cid = cid_bersaglio(i)
        if e.get("tipo") == "voce":
            combattenti.append(a_voce(db, cid, e, _lato(e, ab)))
            scelti.append({"cid": cid, "entita": {"tipo": "voce", "nome": combattenti[-1]["nome"]}, "portatore": None})
            continue
        q = portatore(db, e.get("tipo"), e.get("id"))
        v = _scelto(db, user, q, e.get("id"))
        gia = visti.get((PM.tipo_di(q), q.id))
        if gia is None:
            cb, c = PM.carica(db, q, cid=cid, lato=_lato(e, ab), tab=tab, volto=v)
            volti += [v] if isinstance(v, Npc) else []
            if isinstance(q, CreaturaIstanza) and q.id in pet:  # un suo pet: dalla sua parte, con lui come padrone
                cb.update(lato=me["lato"], padrone=ATTORE)
            combattenti.append(cb)
            caricati.append(c)
            visti[(PM.tipo_di(q), q.id)] = gia = cid
        if all(x["cid"] != gia for x in scelti):
            scelti.append({"cid": gia, "entita": {"tipo": PM.tipo_di(v), "id": v.id, "nome": SI.nome_suo(v)},
                           "portatore": q})
    for i, q in enumerate(x for k, x in pet.items() if ("creatura", k) not in visti):  # D378: gli altri pet con lui
        cb, c = PM.carica(db, q, cid=f"pet{i + 1}", lato=me["lato"], tab=tab)
        cb["padrone"] = ATTORE
        combattenti.append(cb)
        caricati.append(c)
    state = PM.stato(db, combattenti, tab)
    state["catalogo_status"] = tab
    su = sull_oggetto(db, state, p, ab, oggetto, iid, caricati)
    _ipotesi(me, ab, ipotesi)
    uso = dict(par["_uso"]) if par else None
    if uso is not None and (ipotesi or {}).get("grado"):  # il grado ipotizzato vale anche per il paradigma scelto
        uso.update(grado=ipotesi["grado"], efficacia=ipotesi["grado"])
    azione = {"attore": ATTORE, "abilita": E.kid(ab), "bersagli": [x["cid"] for x in scelti] or [ATTORE],
              "forza": True, **su, **({"uso": uso} if uso is not None else {})}
    return Gesto(state, p, caricati, azione, ab, r, par, scelti, volti, d_imp)


def su_oggetto(ab: dict) -> bool:
    """L'abilità agisce su un oggetto (D714)?"""
    return any(e.bersaglio.lato == E.SU_OGGETTO for e in E.mech_of(ab).effetti)


def _copia(db: Session, p, ab: dict, oggetto: int | None, usata: int | None) -> OggettoIstanza | None:
    """La copia su cui si usa l'abilità: di chi agisce, e non quella che si sta usando."""
    if oggetto is None:
        return None
    if not su_oggetto(ab):
        raise GestoNonValido(f"{ab['nome']} non si usa su un oggetto.")
    ist = oggetti.istanza(db, oggetto)
    if p is None or ist is None or ist.portatore_id != p.portatore_id:
        raise GestoNonValido("Quell'oggetto non ce l'ha con sé.")
    if ist.id == usata:
        raise GestoNonValido("Un oggetto non si usa su sé stesso.")
    return ist


def sull_oggetto(db: Session, state: dict, p, ab: dict, oggetto: int | None, usata: int | None,
                 caricati: list[PM.Caricato]) -> dict:
    """**La copia su cui si usa l'abilità entra nello stato** (D714), fuori e dentro uno scontro: ciò che le si mette è
    nascosto quanto la Furtività di chi agisce adesso. Ritorna la parte dell'azione che la indica."""
    ist = _copia(db, p, ab, oggetto, usata)
    if ist is None:
        return {}
    cid, c = PM.metti_copia(db, state, PT.Copia(ist), max(0, int(visione.derivata(db, p, "furtivita"))))
    if c is not None:
        caricati.append(c)
    return {"oggetto": cid}


def _attore(db: Session, user: User, chi: dict, tab: dict) -> tuple[PM.Portatore | None, dict, PM.Caricato | None]:
    """Chi agisce: un portatore che l'utente può far agire, caricato dal nucleo; oppure (solo il Master) un'entità
    «a voce», che agisce con l'attacco della sua scala e non si salva."""
    if chi.get("tipo") == "voce":
        if user.role != "master":
            raise Vietato("Solo il Master fa agire un'entità «a voce».")
        return None, a_voce(db, ATTORE, chi, "alleati"), None
    p = portatore(db, chi.get("tipo"), chi.get("id"))
    if not agisce(user, p):
        raise Vietato("Puoi agire solo con i tuoi personaggi.")
    me, ca = PM.carica(db, p, cid=ATTORE, tab=tab, volto=_scelto(db, user, p, chi.get("id")))
    return p, me, ca


def _ipotesi(me: dict, ab: dict, ipotesi: dict | None) -> None:
    """Le ipotesi del Simulatore, solo per la stima: il grado delle abilità al posto di quello in scheda, un bonus ai
    danni di prova (non è uno status del catalogo: porta solo il modificatore che il motore legge), chi agisce con le
    risorse piene (e, per ciò che fa su di sé o su un alleato, quasi a zero HP: si vede la cura intera)."""
    if not ipotesi:
        return
    if ipotesi.get("risorse_piene") and _lato_abilita(ab) in ("se", "alleato"):
        ipotesi = {**ipotesi, "risorse_piene": False}
        me["hp"] = 1
        for e in (me.get("risorse") or {}).values():
            if not e.get("campo"):
                e["att"] = e["max"]
        me["mp"], me["sp"] = me["mp_max"], me["sp_max"]
    if ipotesi.get("grado"):
        for ab in me["abilita"]:
            ab["grado"] = ab["efficacia"] = ipotesi["grado"]
    if ipotesi.get("bonus_danni"):
        me["status"].append({"nome": "Bonus ai danni", "polarita": "buono", "stack": 1, "turni": 0,
                             "valore": ipotesi["bonus_danni"], "stat": "", "fonte": ATTORE, "mod": {"danno_bonus": True},
                             "dispellabile": True, "negativo": False, "status_id": None})
    if ipotesi.get("risorse_piene"):
        me["hp"] = me["hp_max"]
        for e in (me.get("risorse") or {}).values():
            box, att, mx = E.dove(me, e)
            box[att] = box[mx]


# ---------------------------------------------------------------- stima

def _costo(ab: dict, fattore=None) -> tuple[str, float]:
    """Il costo come si mostra: per un'abilità del catalogo con i codici delle risorse letti dal catalogo (`mostra`).
    `fattore` (D395) = quello del paradigma: il costo al lancio in una risorsa si paga sul grado."""
    parts, tot = [], 0.0
    for k in (ab.get("mostra") or {}).get("costi") or ab["mech"].get("costi") or []:
        if k.get("per", "lancio") != "lancio":
            continue
        v = rules.num(k.get("valore"))
        if k.get("risorsa") not in ("stack", "cariche"):
            v = rules.costo_sul_grado(v, fattore)
        tot += v
        parts.append(f"{rules.fmt_n(v)} {k.get('status') if k.get('risorsa') == 'stack' else k.get('risorsa')}")
    return " + ".join(parts), tot


def _senza_costi(state: dict, cid: str) -> dict:
    """D422: una copia dello stato in cui chi agisce ha le risorse piene, nessuna ricarica e nessun uso contato: per
    stimare un'abilità che oggi non potrebbe usare."""
    s = copy.deepcopy(state)
    c = s["combattenti"].get(cid) or {}
    for campo in ("mp", "sp"):
        c[campo] = max(rules.num(c.get(campo)), rules.num(c.get(f"{campo}_max")))
    for e in (c.get("risorse") or {}).values():
        if isinstance(e, dict) and e.get("max") is not None:
            e["att"] = max(rules.num(e.get("att")), rules.num(e.get("max")))
    c["cooldown"], c["ricarica_lunga"], c["usi"] = {}, {}, {}
    return s


def stima(db: Session, g: Gesto, master: bool = False) -> dict:
    """**La stima del gesto** (nessuna tabella cambia): per ogni bersaglio il minimo e il massimo di ciò che riceve
    (`stima`: {danno|cura|scudo…: [min, max]}), poi, sul primo bersaglio, il tipo del valore, il valore atteso per
    lancio (media × probabilità di colpire, con i critici e i blocchi: `engine.atteso`), quanti lanci servono per abbatterlo, il costo e la resa
    per punto di costo; i passi del calcolo e i tiri che l'azione chiede.
    **D422** (TRIZ T8 delle prove al tavolo del 05/12): la stima non rifiuta un'abilità che chi agisce oggi non può
    pagare o che è in ricarica: la calcola come se potesse (risorse piene, nessuna ricarica, su una copia) e lo dice in
    `avviso`. Per un incantesimo dice anche il backlash che rischia (`backlash`: probabilità, gravità, fascia e ciò
    che fa, senza tiro)."""
    avviso, stato = None, g.state
    try:
        p = E.preview(stato, g.azione)
    except E.EngineError as ex:
        stato = _senza_costi(g.state, ATTORE)
        try:
            p = E.preview(stato, g.azione)
        except E.EngineError:
            raise GestoNonValido(str(ex)) from None
        avviso = f"{ex} La stima vale come se potesse."
    cs = g.state["combattenti"]
    vista = None if master else vista_di(db, g)  # D354: ciò che vede chi agisce dei bersagli
    richieste = E.richieste(p["richieste"], vista)
    hit = next((r["soglia"] for r in richieste if r["key"].startswith("colpo:")), None)
    crit = next((r["soglia"] for r in richieste if r["key"].startswith("crit:")), None)
    attesi = E.atteso(stato, g.azione, richieste)
    colpire = {r["key"].removeprefix("colpo:"): r["soglia"] for r in richieste if r["key"].startswith("colpo:")}
    cost_txt, cost = _costo(g.ab, (g.par or {}).get("costo_fattore"))
    out = {"abilita": {"id": E.kid(g.ab), "nome": g.ab["nome"], "tipo": "attacco" if g.ab.get("base") else E.mech_of(g.ab).tipo,
                       "testo": bool(g.ab.get("testo"))},
           "costo": cost_txt, "costo_valore": rules.clean(cost), "colpire": hit, "critico": crit,
           "passi": E.passi(p, vista), "eventi": E.testi(p.get("eventi") or [], master, vista),
           "richieste": [x for x in richieste if not x["key"].startswith("ini:")],
           "paradigma": USO.per_anteprima(g.par) if g.par else None, "bersagli": []}
    for cid in g.azione["bersagli"]:
        s = p["stima"].get(cid) or {}
        cb = cs[cid]
        voce = {"cid": cid, "nome": cb["nome"], "stima": s}
        kind = "danno" if "danno" in s else "cura" if "cura" in s else "scudo" if "scudo" in s else None
        if kind is not None:
            lo, hi = s[kind]
            soglia = colpire.get(cid)  # la soglia di questo bersaglio; None = non tira o chi legge non la vede
            hitp = 1.0 if soglia is None or kind != "danno" else max(0.0, min(100.0, soglia)) / 100
            avg = attesi.get(cid, {}).get(kind, 0.0) * hitp
            hp = rules.num(cb.get("hp_max"))
            # D243, D354: quanti lanci servono dice la vita; solo per chi la vede esatta
            vita_nota = vista is None or vista.grado(cid, "vita") >= E.ESATTO
            voce.update({"tipo_valore": kind, "min": lo, "max": hi, "medio": round(avg),
                         "lanci": math.ceil(hp / avg) if kind == "danno" and avg > 0 and not cb.get("vita_nascosta")
                         and vita_nota else None,
                         "per_costo": round(avg / cost, 2) if cost else None})
        out["bersagli"].append(voce)
    if out["bersagli"]:
        primo = out["bersagli"][0]
        out.update({k: primo[k] for k in ("tipo_valore", "min", "max", "medio", "lanci", "per_costo") if k in primo})
    if avviso:
        out["avviso"] = avviso
    if g.par and g.par.get("backlash"):  # D422: il backlash che rischia, senza tiro
        b = USO.backlash_out(db, USO._backlash_senza_tiro_di(db, g.attore, g.par))
        if b:
            out["backlash"] = {**b, "testo_effetto": rules.testo_effetto_fascia(b.get("effetto"))}
    if g.ab.get("testo"):
        out["nota"] = "Solo testo: nessun numero da calcolare."
    elif "tipo_valore" not in out:
        out["nota"] = "Nessun numero: effetto di status o di controllo."
    return out if master else nomi_noti(db, g, g.attore, out)


def quanti_bersagli(ab: dict) -> int | None:
    """Quanti bersagli scelti un'abilità raggiunge, dalla forma dei suoi effetti (il più largo vince): «singolo» uno,
    «area» o «catena» con un numero quel numero, il resto (tutti, casuali, un'area senza numero) nessun limite; ciò che
    si fa su di sé non ne chiede. Così il gesto non accetta bersagli che il motore poi ignorerebbe."""
    limiti: list[int | None] = []
    for e in E.mech_of(ab).effetti:
        b = e.bersaglio
        if b.lato in ("se", E.SU_OGGETTO):
            continue
        if b.forma == "singolo" or e.azione.op == "resuscita":
            limiti.append(1)
        elif b.forma in ("area", "catena") and b.n > 1:
            limiti.append(b.n)
        else:
            limiti.append(None)
    if not limiti:
        return 0
    return None if None in limiti else max(x for x in limiti if x is not None)


def abilita_di(db: Session, user: User, chi: dict) -> list[dict]:
    """Le abilità che l'entità può usare (non le passive), come le mostra il motore (`engine.public`), con la ricarica
    che resta (`ricarica` in turni, `ricarica_secondi` in tempo di gioco per una lunga, D73) e gli usi (D96)."""
    _, me, _ = _attore(db, user, chi, status.per_scontro(db))
    st = PM.stato(db, [me])
    pub = E.public(st, master=user.role == "master")["combattenti"][ATTORE]["abilita"]
    cds, lunghe = me.get("cooldown") or {}, me.get("ricarica_lunga") or {}

    def usi(a: dict) -> dict:
        per = a.get("usi_per_ricarica", 1)
        restano = a.get("usi_disponibili", per)
        return {"usi_per_ricarica": per, "usi_fatti": per - restano, "usi_disponibili": restano}
    return [{**a, "ricarica": cds.get(a["uso"], 0), "ricarica_secondi": lunghe.get(a["uso"], 0), **usi(a),
             "max_bersagli": quanti_bersagli(E.ability(me, a["id"]) or {}), "su_oggetto": su_oggetto(E.ability(me, a["id"]) or {})}
            for a in pub if a["tipo"] != "passiva"]


def stima_tutte(db: Session, user: User, chi: dict, bersagli: list[dict], ipotesi: dict | None = None) -> dict:
    """Il Simulatore: la stima del gesto per ogni abilità di chi agisce, sugli stessi bersagli, ordinate per valore
    atteso. Un'abilità che non si può stimare porta `nota` con il perché. Ciò che si fa su di sé o su un alleato si
    stima su chi agisce (i bersagli sono quelli contro cui si confronta)."""
    righe, nome = [], None
    for a in abilita_di(db, user, chi):
        base = {"id": a["id"], "abilita": a["nome"], "tipo": "attacco" if a.get("base") else a["tipo"],
                "testo": bool(a.get("testo"))}
        su = [] if (a.get("bersaglio") or {}).get("lato", "nemico") in ("se", "alleato", E.SU_OGGETTO) else bersagli
        try:
            g = prepara(db, user, chi, a["id"], su, ipotesi=ipotesi)
            nome = g.state["combattenti"][ATTORE]["nome"]
            s = stima(db, g, user.role == "master")
        except GestoNonValido as ex:
            righe.append({**base, "nota": str(ex)})
            continue
        righe.append({**base, **{k: s[k] for k in ("costo", "costo_valore", "colpire", "critico", "nota", "tipo_valore",
                                                   "min", "max", "medio", "lanci", "per_costo") if k in s},
                      "passi": s["passi"][:20], "bersagli": s["bersagli"]})
    righe.sort(key=lambda r: (r.get("medio") is None, -(r.get("medio") or 0)))
    return {"chi": {**{k: chi.get(k) for k in ("tipo", "id")}, "nome": nome or chi.get("nome") or ""},
            "risultati": righe}


# ---------------------------------------------------------------- applica

def vista_di(db: Session, g: Gesto) -> E.Vista | None:
    """Ciò che vede chi agisce, se è un PG (D354): i bersagli come li vede lui. None per un PNG o un esemplare (li fa
    agire il Master, che vede tutto). La vita di un bersaglio «a voce» non si scrive (`Ctx.log`)."""
    if not isinstance(g.attore, Character):
        return None
    return visione.vista_scontro(db, g.state, g.attore, {ATTORE})


def nomi_noti(db: Session, g: Gesto, pg, x):
    """**D511: ciò che il gesto dice a un PG, con i nomi dei PNG che il PG conosce** (app/png_nomi.py, D508): chi
    agisce e i bersagli che sono PNG dell'archivio, nei campi e nelle righe. Chi non è un PG (il Master che fa
    agire un PNG) legge com'è."""
    if not isinstance(pg, Character):
        return x
    from . import png_nomi
    npcs = [PT.volto(p).id for p in [g.attore, *(b["portatore"] for b in g.bersagli)] if isinstance(p, Npc)]
    return png_nomi.Nomi(db, pg).maschera(x, testi=npcs) if npcs else x


def _di_nascosto(prima: dict, dopo: dict) -> bool:
    """Il bersaglio non se n'è accorto (D717): gli è arrivato soltanto qualcosa di nascosto (D53)."""
    def visto(cb: dict) -> dict:
        return {**{k: v for k, v in cb.items() if k != "storico"}, "status": [x for x in cb.get("status") or [] if not x.get("nascosto")]}
    nascosti = lambda cb: [x for x in cb.get("status") or [] if x.get("nascosto")]  # noqa: E731
    return nascosti(prima) != nascosti(dopo) and visto(prima) == visto(dopo)


def _righe_registro(res: dict, master: bool, g: Gesto, vista: E.Vista | None = None) -> list[str]:
    return E.testi(res.get("eventi") or [], master, vista)


def applica(db: Session, user: User, g: Gesto, tiri: dict | None = None) -> dict:
    """**Applica il gesto**: il motore esegue l'azione, il nucleo riscrive su ogni portatore ciò che è cambiato
    (status, risorse, ricariche dagli usi contati, scudo speso, posizione), l'oggetto usato si consuma (D166), l'uso
    entra nello storico (D2) e il registro delle plance riceve le righe che legge il giocatore (D53). Non fa commit.
    Un giocatore non può ferire il PG di un altro giocatore, né dare i propri tiri se la regola `dadi_del_tavolo` è
    «no» (`regole.TiriNonAmmessi`)."""
    regole.controlla_tiri(db, user.role, tiri)
    for v in g.volti:
        personalita.metti_in_scena(db, v)
    prima = {x["cid"]: rules.num(g.state["combattenti"][x["cid"]]["hp"]) for x in g.bersagli}
    com_era = {x["cid"]: copy.deepcopy(g.state["combattenti"][x["cid"]]) for x in g.bersagli if x["cid"] != ATTORE}
    try:
        res = E.act(g.state, g.azione, random.SystemRandom(), tiri or {}, reactions=False)
    except E.EngineError as ex:
        raise GestoNonValido(str(ex)) from None
    if user.role != "master":
        for x in g.bersagli:
            q = x["portatore"]
            if isinstance(q, Character) and q.owner_id != user.id \
                    and rules.num(g.state["combattenti"][x["cid"]]["hp"]) < prima[x["cid"]]:
                raise Vietato("Non puoi ferire il personaggio di un altro giocatore.")
    ignari = {cid for cid, cb in com_era.items() if _di_nascosto(cb, g.state["combattenti"][cid])}  # D717
    esito = PM.salva(db, g.state, g.caricati, utente=user.id)
    note = [n for c in g.caricati if isinstance(c.portatore, PT.Copia) for n in c.portatore.note]  # D714
    iid = oggetti.istanza_di_chiave(g.azione["abilita"])
    # D473: un PG che agisce su entità condivise già vissute più avanti da un altro è un contatto: solo un avviso per
    # il Master, l'azione è già avvenuta (mai vietata)
    contatti = []
    if isinstance(g.attore, Character):
        toccate = [x["portatore"] for x in g.bersagli if x["portatore"] is not None]
        ogg = db.get(OggettoIstanza, iid) if iid is not None else None
        contatti = presenti.tocca(db, g.attore, toccate + ([ogg] if ogg is not None else []))
    incontrati.nel_gesto(db, g.attore, [x["portatore"] for x in g.bersagli],  # D586
                         ignari=[x["portatore"] for x in g.bersagli if x["cid"] in ignari])
    # D587: prima di registrare l'uso, così la cronaca trova il nome di allora (D588)
    ricordi.nel_gesto(db, g.state, g.attore, {x["cid"]: x["portatore"] for x in g.bersagli}, ATTORE, ignari)
    consumata = oggetti.consuma(db, iid, note=note, autore_id=user.id) if iid is not None else False
    vista = vista_di(db, g)  # D354: la plancia e lo storico di un PG li legge il suo giocatore
    pubbliche = _righe_registro(res, False, g, vista)
    if g.attore is not None:
        # il registro della plancia lo legge il giocatore: niente status nascosti (D53), i PNG come li conosce (D511)
        for riga in nomi_noti(db, g, g.attore, pubbliche):
            PM.annota(g.attore, riga[:200])
    chi = g.state["combattenti"][ATTORE]["nome"]
    for x in g.bersagli:
        q = x["portatore"]
        if q is not None and q is not g.attore and x["cid"] not in ignari:
            # prova «Serata» del 05/12, B4: il bersaglio legge anche ciò che gli è successo (la cura, il danno), come
            # lo vede lui (D354), con i PNG che conosce (D511)
            sue = [r for r in res.get("eventi") or [] if (r.get("v") or {}).get("di") == x["cid"]]
            vq = visione.vista_scontro(db, g.state, q, {x["cid"]}) if isinstance(q, Character) and sue else None
            for riga in nomi_noti(db, g, q, [f"{chi} usa {g.ab['nome']} su {PM.nome_di(q)}.", *E.testi(sue, False, vq)]):
                PM.annota(q, riga[:200])
    if hasattr(g.attore, "death"):
        g.attore.death = None  # l'esito della morte resta visibile solo fino all'azione successiva
    registrato = None
    su = [{**PT.campi_visti(x["portatore"]), **({"ignaro": True} if x["cid"] in ignari else {})} if x["portatore"] is not None else {"nome": x["entita"]["nome"]}
          for x in g.bersagli] or ([PT.campi_visti(g.attore)] if g.attore is not None else [])
    if g.istanza is not None:
        registrato = USO.registra(db, g.istanza, g.par, bersagli=su, esito=" ".join(pubbliche), usata_da=user.id,
                                  backlash=E.backlash_di(res, ATTORE))
    elif g.improvvisato is not None:  # D401: l'uso con la sua definizione in linea, nessuna abilità nasce
        registrato = USO.registra_improvvisato(db, g.attore, g.improvvisato, g.par, bersagli=su,
                                               esito=" ".join(pubbliche), usata_da=user.id,
                                               backlash=E.backlash_di(res, ATTORE))
    elif g.attore is not None:  # prova «Serata» del 05/12, B2: l'attacco base, l'uso di un oggetto
        registrato = USO.registra_gesto(db, g.attore, g.ab, bersagli=su, esito=" ".join(pubbliche), usata_da=user.id)
    # D403: chi è raggiunto dall'incantesimo lo vede lanciare
    IMP.registra_lancio(db, g.state, ATTORE, g.ab, [x["cid"] for x in g.bersagli if x["cid"] not in ignari],
                        uso_id=registrato.id if registrato is not None else None)
    db.flush()
    master = user.role == "master"
    out = {"esito": res.get("esito"), "eventi": _righe_registro(res, master, g, None if master else vista),
           "passi": E.passi(res, None if master else vista), "tiri": res.get("tiri_usati") or {},
           "tiri_a_mano": res.get("tiri_a_mano") or [],
           "uso": USO.uso_out(db, registrato) if registrato is not None else None,
           "consumata": consumata, "note": note, "richieste": esito["richieste"],
           "bersagli": [{"cid": x["cid"], **x["entita"]} for x in g.bersagli],
           # D473: gli avvisi di contatto sono del Master; il giocatore non li vede
           **({"contatti": [presenti.contatto_api(db, c) for c in contatti]} if master else {})}
    return out if master else nomi_noti(db, g, g.attore, out)  # D511
