"""**Il lavoro dell'artigiano** (D643–D670): un progetto, i suoi pezzi, i tiri, e l'oggetto che ne esce. È il solo modulo
che scrive `lavoro`, `lavoro_pezzo` e `passaggio`. I conti stanno in app/conti_lavoro.py, ciò che si sa fare in app/pezzi.py.

Il giro: `apri` (consuma i materiali della base) → per ogni pezzo `comincia` (consuma i suoi) e `passa` (un tiro, o una
serie fino a uno stop) → `finisci` (si tirano i difetti) → `concludi` (il Master conferma ogni promessa e l'opera nasce).
- **Un passaggio costa fatica e tempo** (D646, D668): la fatica della giornata è l'intensità dello status con il flag
  `stanchezza`, il tempo passa con `tempo.avanza_tempo`, solo per chi lavora.
- **Sotto zero ci si ferma sempre** (D646, D663): chi lavora sceglie se insistere, e a fine lavoro quel pezzo tira il
  difetto. Sotto il gradino più basso delle qualità, o con un critico negativo, il pezzo si rompe con i suoi materiali e gli
  altri restano (D669, D687); il tentativo dopo è un po' più facile (D670). Se si rielabora, si rompe l'oggetto.
- **L'ambizione è una stima** (D708): la rarità a cui arriverebbero le promesse, con chi lavora e a qualità di base. La difficoltà la
  segue; chi vuole un lavoro più facile tiene più bassa la forza di una promessa, prima del primo pezzo. Nessun tetto.
- **Un passaggio costa secondo la forza del pezzo** (D697), diviso per il grado di chi
  lavora in quella promessa (D696, app/maestria.py) e per la sua velocità e la sua tenuta (A34).
- **Attrezzi, tecniche e luogo** contano mentre si usa l'abilità di quel pezzo (D704, app/lavoro_mezzi.py).
- **I materiali portano le loro righe** all'oggetto, se il pezzo riesce (D705, app/materiali.py): dopo i numeri dei pezzi, fuori
  dalla rarità e dalla difficoltà. Chi ci è riuscito, da allora le legge.
- **Chi ha un dono lo mette nelle sue opere** (D698): anche con la ricetta, ma allora la copia è un'opera sua.
- **Il costo dell'opera** è quello dei materiali usciti, anche persi, più il lavoro pagato ad altri (D656).

**Con la ricetta** (`bottone`, D644) si salta tutto: escono i materiali, passa il tempo che ci si metterebbe a mano, e l'oggetto
nasce a qualità base senza tiri né conferma. Vale se ogni pezzo è `pronto`: chi lavora l'ha già risolto con le sue mani (D670),
oppure ne ha la ricetta ed è del mestiere (D688). Un pezzo pronto entra così anche in un lavoro a mano, in ogni opera.

**Smontare** (D718) è un progetto con un pezzo che «smonta»: l'oggetto si perde comunque, i punti dicono quanti materiali tornano, e se
la sua base è nuova chi lavora la impara (app/basi.py). **Una versione** (D671, app/versioni.py) si prova a mano, senza pezzi già pronti:
se ogni pezzo arriva alla qualità che la ricetta darà, chi lavora ne ha la ricetta. Nessuna funzione fa `commit`.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import (abilita as AB, al_posto, basi as BA, classi, concessioni, conoscenza as CO, conti_lavoro as C, guadagno, influssi as INF, lavoro_mezzi as MZ, maestria as MA, mappa, materiali as MT, oggetti, opere, pezzi as PZ, pg_abilita as PA, portatore as PT, prezzi,
               png_nomi, presenti, progresso_proposto as PP, qualita as QU, registro, risorse, rules, statistiche_fonte as SF, status_istanze as SI, studio, tempo, versioni as VE, visione)
from . import libro_aperto as LA
from .lavoro_mezzi import Mezzi
from .models import (_STATI_LAVORO, Character, Contesto, Lavoro, LavoroForza, LavoroPezzo, Movimento, Oggetto, OggettoIstanza, Opera,
                     OperaPezzo, Passaggio, Pezzo, Possedimento, Progetto, ProgettoPezzo, Scambio, Statistica, Voce, VoceFlag)
from .portatore import Portatore
from .quando import adesso

STATI: tuple[str, ...] = _STATI_LAVORO
IN_CORSO, DA_CONFERMARE, CONCLUSO, PERSO, ANNULLATO = STATI
# da stanchi: ci si ferma, si insiste con un malus, si riprende il giorno dopo (D646, D668)
MODI = ("fermati", "insisti", "riposa")
# i nomi che il client mostra (app/vocabolari.py)
NOMI_STATI = {IN_CORSO: "Al banco", DA_CONFERMARE: "Da confermare", CONCLUSO: "Concluso", PERSO: "Oggetto rotto",
              ANNULLATO: "Annullato"}
NOMI_MODI = {"fermati": "Fermati", "riposa": "Riposa e riprendi domani", "insisti": "Insisti"}
SERIE_MAX = 200  # una serie che non arriva allo stop si ferma qui
STOP_MAX = 1000
_MANCA = object()


class LavoroNonValido(oggetti.OggettoNonValido):
    pass


def _caso() -> float:
    """Il caso, fra 0 e 1: il solo punto in cui si tira. I test lo sostituiscono."""
    return random.random()


# ---------------------------------------------------------------- chi e che cosa

def esistente(db: Session, lavoro_id) -> Lavoro:
    r = db.get(Lavoro, lavoro_id) if lavoro_id is not None else None
    if r is None:
        raise LavoroNonValido("Lavoro non trovato.")
    return r


def di_chi(db: Session, lavoro: Lavoro) -> Portatore:
    return PT.entita(db, lavoro.portatore_id)


def chi_fa(db: Session, lavoro: Lavoro, t: LavoroPezzo | None) -> Portatore:
    """Chi fa quel pezzo: un altro artigiano, o chi ha aperto il lavoro (D669)."""
    altro = PT.entita(db, t.portatore_id) if t is not None and t.portatore_id is not None else None
    return altro or di_chi(db, lavoro)


def _tentativi(db: Session, lavoro: Lavoro) -> dict[int, list[LavoroPezzo]]:
    out: dict[int, list[LavoroPezzo]] = {}
    for t in db.scalars(select(LavoroPezzo).where(LavoroPezzo.lavoro_id == lavoro.id)
                        .order_by(LavoroPezzo.pezzo_id, LavoroPezzo.tentativo)):
        out.setdefault(t.pezzo_id, []).append(t)
    return out


def _attuale(tt: list[LavoroPezzo] | None) -> LavoroPezzo | None:
    """Il tentativo in corso; vuoto se il pezzo non è cominciato o l'ultimo è perso."""
    return tt[-1] if tt and tt[-1].stato == "in_corso" else None


def _persi(db: Session, progetto_id: int | None, pezzo_id: int | None, chi: Portatore) -> int:
    """A27, D670: quanti tentativi quell'artigiano ha già perso su quel pezzo di quel progetto, in ogni lavoro."""
    mio = func.coalesce(LavoroPezzo.portatore_id, Lavoro.portatore_id)
    return db.scalar(select(func.count(LavoroPezzo.id)).join(Lavoro, Lavoro.id == LavoroPezzo.lavoro_id)
                     .where(LavoroPezzo.pezzo_id == pezzo_id, LavoroPezzo.stato == "perso", Lavoro.progetto_id == progetto_id,
                            mio == chi.portatore_id)) or 0


@dataclass
class _Quadro:
    """Il progetto di un lavoro letto una volta: `base` = l'oggetto da cui si parte, `g` = il gradino dell'ambizione, cioè della forza
    che le promesse avrebbero tutte insieme (A3, D708), anche fra due."""
    progetto: dict
    pezzi: list[dict]
    base: Oggetto | None
    requisiti_prima: dict[int, float]  # senza i pezzi: quelli del progetto, o della base
    requisiti: dict[int, float]
    livello: int | None
    luogo: int | None = None  # dove si lavora (D704)
    g: float = 1.0
    prima: list[dict] = field(default_factory=list)  # le promesse che l'oggetto rielaborato ha già
    tetti: dict[int, float] = field(default_factory=dict)  # {pezzo: la forza oltre cui chi lavora non vuole andare} (D708)
    rotta: bool = False  # la copia che si rielabora è rotta: niente ricetta, si tira (D716)
    prova: bool = False  # è una versione che chi lavora non ha ancora: si fa tutta a mano (D671)

    @property
    def versione(self) -> dict[str, int]:
        return self.progetto.get("versione") or {}

    @property
    def si_tira(self) -> bool:
        return self.rotta or self.prova

    @property
    def smonta(self) -> bool:
        return PZ.smonta(self.pezzi)

    def chiede(self, effetti) -> dict[int, float]:
        """Che cosa chiederà l'oggetto con quegli effetti."""
        return PZ.requisiti_dopo(self.requisiti_prima, effetti, self.versione.get("requisiti", 0))

    def pezzo(self, pezzo_id: int) -> dict:
        p = next((p for p in self.pezzi if p["id"] == pezzo_id), None)
        if p is None:
            raise LavoroNonValido("Questo pezzo non è nel progetto: non trovato.")
        return p

    @property
    def raccoglie(self) -> bool:
        return PZ.raccoglie(self.progetto, self.pezzi)

    @property
    def ripara(self) -> bool:
        """Ogni pezzo toglie soltanto (D716): l'oggetto resta lo stesso, nessuna opera nuova."""
        return bool(self.pezzi) and self.progetto.get("livello_richiesto") is None and not self.progetto.get("requisiti") \
            and all(p["effetti"] and all(e["cosa"] == "toglie" for e in p["effetti"]) for p in self.pezzi)

    @property
    def fascia(self) -> float:
        """A21: il gradino di chi userà l'oggetto; 1 se l'oggetto non chiede niente. Ciò che si smonta non lo userà nessuno."""
        return self.g if self.smonta else C.fascia(self.livello, self.requisiti.values())


def _quadro(db: Session, lavoro: Lavoro) -> _Quadro:
    pr = PZ.progetti(db, [lavoro.progetto_id])[0]
    ist = db.get(OggettoIstanza, lavoro.istanza_id) if lavoro.istanza_id is not None else None
    q = _quadro_di(db, pr, pr["oggetto_id"] if not lavoro.rielabora else None if ist is None else ist.oggetto_id,
                   lavoro.possedimento_id)
    if q.smonta:
        if q.base is None and (era := db.scalar(select(Movimento.oggetto_id).where(  # già smontato: è ciò che ne è uscito
                Movimento.lavoro_id == lavoro.id, Movimento.causa == "lavoro", Movimento.a_portatore_id.is_(None)).order_by(Movimento.id.desc()).limit(1))) is not None:
            q.base = db.get(Oggetto, era)
    else:
        q.prima, q.rotta = _gia_promesse(db, lavoro), ist is not None and oggetti.rotta(db, ist.id)
    q.prova = bool(q.versione) and not CO.ha_ricetta(db, di_chi(db, lavoro), lavoro.progetto_id)
    q.tetti = dict(db.execute(select(LavoroForza.pezzo_id, LavoroForza.forza).where(LavoroForza.lavoro_id == lavoro.id)).tuples().all())
    tent = _tentativi(db, lavoro)
    return _stimato(db, q, {p["id"]: chi_fa(db, lavoro, _attuale(tent.get(p["id"]))) for p in q.pezzi})


def _stimato(db: Session, q: _Quadro, chi: dict[int, Portatore]) -> _Quadro:
    """A3, D708: il gradino della forza di tutte le promesse insieme, a qualità di base, fatte da `chi`; i materiali non
    contano. Fra il primo e l'ultimo della scala. Chi raccoglie o smonta non promette niente: conta la rarità di ciò che cerca o disfa
    (A23)."""
    if q.raccoglie or q.smonta:
        q.g = max(1.0, float(C.gradino(q.base.rarita_id))) if q.base is not None and q.base.rarita_id is not None else 1.0
        return q
    forza = sum(r["potenza"] or 0 for r in q.prima) + sum(_forza(db, chi[p["id"]], p, q) or 0 for p in q.pezzi)
    q.g = max(1.0, min(float(len(C.scala())), C.gradino_potenza(forza)))
    return q


def _forza(db: Session, chi: Portatore, p: dict, q: _Quadro) -> float | None:
    return _potenza(db, chi, p, None, MZ.di(db, chi, p, q.luogo), q.tetti.get(p["id"]))


def _quadro_di(db: Session, pr: dict, oid: int | None, luogo: int | None = None) -> _Quadro:
    """Senza la stima: la aggiunge `_stimato`, quando si sa chi lavora."""
    per = {p["id"]: p for p in PZ.con_versione(pr, PZ.pezzi(db, [x["id"] for x in pr["pezzi"]]))}
    base = db.get(Oggetto, oid) if oid is not None else None
    prima = {r["statistica_id"]: r["valore"] for r in pr["requisiti"]} \
        or (PZ.requisiti_di(db, base.voce_id) if base is not None else {})
    ordinati = [per[x["id"]] for x in pr["pezzi"]]
    # D684, D700: un pezzo può cambiare un requisito, e la difficoltà guarda a quello che ne esce (A21)
    req = PZ.requisiti_dopo(prima, (e for p in ordinati for e in p["effetti"]), pr["versione"].get("requisiti", 0))
    livello = pr["livello_richiesto"] or (base.livello_richiesto if base is not None else None)
    return _Quadro(pr, ordinati, base, prima, req, livello, luogo)


# ---------------------------------------------------------------- quanto è bravo, quanto è stanco

def _maestria(db: Session, chi: Portatore, p: dict) -> tuple[float, float, float]:
    """(per il tiro, per il caso, per la potenza). Tutte e tre sono A1 sul grado proprio, ma: nella parte fissa del tiro può
    valere di più un'abilità vicina, fino al grado X (A18, D643); nel tiro e nel caso chi non ha l'abilità conta il grado
    della regola `lavoro_grado_minimo`."""
    suo = PA.grado_proprio(db, chi, p["abilita_id"])
    aiuti = [PA.grado_proprio(db, chi, a["id"]) for a in p["ausiliarie"]]
    m = C.maestria(suo or rules.regola("lavoro_grado_minimo"), aiuti)
    passa = [rules.regola(C.LEGAMI[legame]) / 100 * min(PA.grado_proprio(db, chi, altra), AB.x_predefinito())
             for altra, legame in PZ.legami_di(db, p["abilita_id"])]
    return max([m, *passa]), m, C.maestria(suo, aiuti)


def _statistiche(db: Session, chi: Portatore) -> dict[int, float]:
    return {int(k): float(v) for k, v in PA.statistiche_di(db, chi).items()}


def _status(db: Session) -> dict:
    d = SI.di_base(db, "stanchezza")
    if d is None:
        raise LavoroNonValido("Nel catalogo manca lo status della stanchezza: riportalo, o dagli il suo flag.")
    return d


def _stanchezza(db: Session, chi: Portatore):
    sid = _status(db)["id"]
    return next((r for r in SI._righe(db, chi) if r.status_id == sid), None)


def _regge(db: Session, chi: Portatore) -> float:
    vit = db.scalar(select(Statistica.voce_id).where(Statistica.codice == "VIT"))
    return C.regge(_statistiche(db, chi).get(vit, 0))


def giornata(db: Session, chi: Portatore) -> dict:
    """A13: la fatica di oggi, quanta ne regge, e quanto toglie ogni punto in più."""
    r = _stanchezza(db, chi)
    return {"fatica": round(float(r.valore), 2) if r is not None else 0.0, "regge": round(_regge(db, chi), 2),
            "malus": visione.derivata(db, chi, rules.MALUS_STANCHEZZA)}


def grado_maestria(db: Session, chi: Portatore, p: dict) -> int:
    """D696: il grado di chi lavora in quella promessa; chi non l'ha mai fatta conta I."""
    return max(1, PA.grado_proprio(db, chi, p["maestria_id"])) if p["maestria_id"] is not None else 1


def _sforzo(db: Session, chi: Portatore, p: dict, q: _Quadro, z: Mezzi, g: float | None = None) -> tuple[float, float]:
    """A26, A34: (fatica, quanto tempo chiede ogni punto di fatica) di un passaggio, in un'opera di gradino `g`."""
    g, forza = math.floor((q.g if g is None else g) + 1e-9), _potenza(db, chi, p, None, z, q.tetti.get(p["id"]))
    if forza is not None:  # D697: conta la forza di ciò che si mette
        g = max(1, min(g, math.floor(C.gradino_potenza(forza) + 1e-9)))
    tenuta = C.sconto(z.tenuta)
    return (C.fatica(g) * C.versione("lavoro_versione_passo", q.versione.get("tempo", 0)) / grado_maestria(db, chi, p) / tenuta,
            tenuta / C.sconto(C.velocita(z.velocita, z.stat.get(p["statistica_id"], 0))))


def _segna_fatica(db: Session, chi: Portatore, quanta: float, utente: int | None) -> None:
    d, r = _status(db), _stanchezza(db, chi)
    if r is not None:
        SI.modifica(db, r, valore=quanta, durata_s=d["durata_suggerita_s"])
    elif not SI.immune(db, chi, d["id"]):
        SI.applica(db, chi, d["id"], valore=quanta, durata_s=d["durata_suggerita_s"], veicolo="sistema", applicata_da=utente)


def _contesto(db: Session) -> int:
    cid = db.scalar(select(Contesto.voce_id).join(VoceFlag, VoceFlag.voce_id == Contesto.voce_id)
                    .join(Voce, Voce.id == Contesto.voce_id)
                    .where(VoceFlag.flag == "lavoro", Voce.stato != "archiviata").order_by(Contesto.voce_id))
    if cid is None:
        raise LavoroNonValido("Nel catalogo manca il contesto di chi lavora: riportalo, o dagli il suo flag.")
    return cid


def _vive(db: Session, chi: Portatore, secondi: int, contesto_id: int) -> None:
    if secondi > 0:
        tempo.avanza_tempo(db, [chi], secondi, contesto_id)


def _notte(db: Session, chi: Portatore, passo: float = 1.0) -> int:
    """La giornata è finita: si riposa e si aspetta il mattino. Ritorna quanto è durata."""
    rip = risorse.contesto_riposo(db)
    if rip is None:
        raise LavoroNonValido("Nel catalogo nessun contesto è il riposo: chi lavora non può riposare.")
    tot = max(C.notte(passo), min(C.notte(), rip["secondi"]))
    _vive(db, chi, min(tot, rip["secondi"]), rip["id"])
    SI.dopo_riposo(db, chi)
    r = _stanchezza(db, chi)
    if r is not None:  # il Master può aver tolto il flag del riposo: la giornata nuova comincia comunque da zero
        SI.rimuovi(db, r)
    _vive(db, chi, tot - rip["secondi"], _contesto(db))
    return tot


# ---------------------------------------------------------------- i materiali e il loro costo (D656)

def _causa(lavoro: Lavoro, utente: int | None, costo: Fraction | None = None) -> registro.Causa:
    return registro.Causa("lavoro", autore_id=utente, lavoro_id=lavoro.id, costo=None if costo is None else float(costo))


def _costo_di(db: Session, p: Portatore, oggetto_id: int, q: int) -> Fraction | None:
    """Quanto è costata una copia di ciò che sta per uscire; vuoto se anche di una sola non si sa."""
    c = guadagno.costi_di(db, p.portatore_id, [oggetto_id]).get(oggetto_id)
    if c is None or c.copie < q:
        return None
    return c.esce(q)[1] / q


def _consuma(db: Session, lavoro: Lavoro, righe: list[dict], utente: int | None, note: list[str], copie=()) -> None:
    """Escono i materiali. `copie` (`al_posto.CopiaIn`) = le opere che chi lavora ha scelto al posto della loro base (D683);
    il resto sono copie comuni. Ogni copia esce con il costo del suo oggetto."""
    p = PT.corpo(di_chi(db, lavoro))
    scelte: dict[int, list] = {}
    for c in copie:
        ist = oggetti.istanza(db, c.istanza_id)
        if ist is not None and ist.id == lavoro.istanza_id:
            raise LavoroNonValido("L'oggetto che si rielabora non può essere anche un materiale.")
        opera = None if ist is None else db.get(Opera, ist.oggetto_id)
        scelte.setdefault(opera.base_id if opera is not None else ist.oggetto_id if ist is not None else 0, []).append(c)
    if set(scelte) - {r["oggetto_id"] for r in righe}:
        raise LavoroNonValido("Una delle copie scelte non serve a questo lavoro: scegli di nuovo.")
    mancano = [f"{r['nome']} ({ha} su {r['quantita']})" for r in righe
               if r["oggetto_id"] not in scelte and (ha := oggetti.quante(db, p, r["oggetto_id"])) < r["quantita"]]
    if mancano:
        raise LavoroNonValido(f"A {p.name} mancano i materiali: {', '.join(mancano)}.")
    for r in righe:
        prese: dict[int, list] = {}
        for ist, n in al_posto.prendi(db, p, r["oggetto_id"], r["quantita"], scelte.get(r["oggetto_id"], ())):
            prese.setdefault(ist.oggetto_id, []).append((ist.id, n))
        for oggetto_id, uscite in prese.items():
            causa = _causa(lavoro, utente, _costo_di(db, p, oggetto_id, sum(n for _, n in uscite)))
            for iid, n in uscite:
                oggetti.togli(db, iid, n, causa=causa, note=note)


def _da_avere(db: Session, p: Portatore, righe: list[dict]) -> list[dict]:
    """I materiali con quanti ne ha chi lavora, e le opere che può dare al loro posto."""
    return [{**r, "ha": oggetti.quante(db, p, r["oggetto_id"]), "opere": al_posto.proponibili(db, p, r["oggetto_id"])}
            for r in righe]


def _usciti(db: Session, lavoro: Lavoro) -> list[Movimento]:
    return list(db.scalars(select(Movimento).where(Movimento.lavoro_id == lavoro.id, Movimento.causa == "lavoro", Movimento.a_portatore_id.is_(None))
                           .order_by(Movimento.id)))


def pagamenti(db: Session, lavoro: Lavoro) -> list[Scambio]:
    """Le paghe date a chi ha aiutato (D720; app/paga_lavoro.py), senza quelle annullate."""
    ids = set(db.scalars(select(Movimento.scambio_id).where(Movimento.lavoro_id == lavoro.id, Movimento.scambio_id.is_not(None))))
    ids -= registro.fuori_conto(db) if ids else set()
    return list(db.scalars(select(Scambio).where(Scambio.id.in_(ids)).order_by(Scambio.id))) if ids else []


def _pagato(db: Session, lavoro: Lavoro) -> float:
    """`lavoro.pagato` è la cifra che prima di D720 il Master scriveva a mano: resta sui lavori di allora (D263)."""
    return float(lavoro.pagato or 0) + sum(s.prezzo or 0 for s in pagamenti(db, lavoro))


def aiutanti(db: Session, lavoro: Lavoro) -> list[Portatore]:
    """Chi, oltre a chi l'ha aperto, ha messo mano a un pezzo, anche perso."""
    chi = [chi_fa(db, lavoro, t) for tt in _tentativi(db, lavoro).values() for t in tt]
    return list({p.portatore_id: p for p in chi if p.portatore_id != lavoro.portatore_id}.values())


def costo(db: Session, lavoro: Lavoro) -> float | None:
    """Quanto è entrato finora nel lavoro; vuoto se di un materiale non si sa il costo (D6)."""
    tot = _pagato(db, lavoro)
    for m in _usciti(db, lavoro):
        if m.costo is None:
            return None
        tot += m.costo * m.quantita
    return tot


# ---------------------------------------------------------------- chi può, e che cosa sa già fare (D644, D666, D670, D688)

def _del_mestiere(db: Session, chi: Portatore, abilita_id: int) -> bool:
    return PA.grado_proprio(db, chi, abilita_id) >= rules.regola("lavoro_grado_mestiere")


def pronto(db: Session, chi: Portatore, p: dict, progetto_id: int | None) -> bool:
    """Questo pezzo chi lavora lo mette senza tirare: l'ha già risolto (D670), o ne ha la ricetta ed è del mestiere (D688). In una
    bozza (D708) `progetto_id` è vuoto, e `noto` è il pezzo del catalogo, se c'è già."""
    if (pezzo_id := p.get("noto", p["id"])) is None:
        return False
    k = CO.del_pezzo(db, chi, pezzo_id)
    if k is not None and k.rarita_id is not None:
        return True
    return (k is not None or progetto_id is not None and CO.ha_ricetta(db, chi, progetto_id)) and _del_mestiere(db, chi, p["abilita_id"])


def manca_per(db: Session, chi: Portatore, pr: dict) -> str | None:
    """Che cosa manca a chi lavora per usare un progetto che conosce, preset o ricetta (D644, D666); vuoto se niente."""
    if pr["grado_richiesto"] is not None and pr["mestiere_id"] is not None \
            and PA.grado_proprio(db, chi, pr["mestiere_id"]) < pr["grado_richiesto"]:
        return f"serve «{pr['mestiere_nome']}» al grado {pr['grado_richiesto']}"
    if pr["classe_id"] is not None and not any(classi.possiede(db, chi, k) is not None
                                               for k in classi.discendenti(db, pr["classe_id"])):
        return f"serve la classe «{pr['classe_nome']}»"
    return None


def _non_pronti(db: Session, chi: Portatore, q: _Quadro) -> list[dict]:
    return [p for p in q.pezzi if not pronto(db, chi, p, q.progetto["id"])]


def _perche_non_bottone(db: Session, chi: Portatore, q: _Quadro) -> str | None:
    no = _non_pronti(db, chi, q)
    if not no:
        return None
    nomi = ", ".join(dict.fromkeys(f"«{p['abilita_nome']}»" for p in no))
    return f"non è ancora del mestiere in {nomi}: si lavora a mano"


def _qualita_del_bottone(db: Session, pr: dict) -> dict:
    scala = QU.definizioni(db)
    qual = next((x for x in scala if x["id"] == pr["qualita_id"]), None) or QU.di_base(scala)
    if qual is None:
        raise LavoroNonValido("Nel catalogo manca la scala delle qualità.")
    return qual


def _fatica_media(db: Session, chi: Portatore, q: _Quadro, p: dict, qual: dict,
                  g: float | None = None) -> tuple[float, float]:
    """A26: (la fatica, quanto tempo chiede ogni suo punto) che di solito servono a mano per portare il pezzo a quella
    qualità, in un'opera di quel gradino."""
    g = q.g if g is None else g
    m, propria, _ = _maestria(db, chi, p)
    d = MZ.difficolta(db, chi, p, g, q.fascia, q.luogo)
    fatica, passo = _sforzo(db, chi, p, q, MZ.di(db, chi, p, q.luogo), g)
    return C.a_mano(m, propria, d, qual["punti_minimi"] or 1, QU.fondo(QU.definizioni(db)))[1] * fatica, passo


def _fatica_di_tutti(db: Session, chi: Portatore, q: _Quadro, qual: dict) -> tuple[float, float]:
    """Quella di ogni pezzo insieme: il bottone li fa uno dopo l'altro."""
    righe = [_fatica_media(db, chi, q, p, qual) for p in q.pezzi]
    tot = sum(f for f, _ in righe)
    return tot, sum(f * x for f, x in righe) / tot if tot else 1.0


def _insieme(*elenchi: list[dict]) -> list[dict]:
    """I materiali di più elenchi, una riga per oggetto."""
    out: dict[int, dict] = {}
    for r in (r for righe in elenchi for r in righe):
        x = out.setdefault(r["oggetto_id"], {**r, "quantita": 0})
        x["quantita"] += r["quantita"]
    return list(out.values())


def _su_cui(db: Session, chi: Portatore, q: _Quadro) -> list[int]:
    """Le sue copie che un progetto può rielaborare: della categoria giusta e, se aggiusta, con qualcosa da aggiustare (D716)."""
    via, monete = PZ.che_toglie(q.pezzi), {o.voce_id for o in oggetti.oggetti_valuta(db)}
    return [r.id for r in db.scalars(select(OggettoIstanza).where(OggettoIstanza.portatore_id == PT.corpo(chi).portatore_id).order_by(OggettoIstanza.id))
            if (q.progetto["categoria_id"] is None or oggetti.in_categoria(db, r.oggetto, q.progetto["categoria_id"]))
            and (not q.ripara or oggetti.da_togliere(db, r.id, via))
            and not (q.smonta and r.oggetto_id in monete)]


def sa_fare(db: Session, chi: Portatore, nome=lambda x: x.name, luogo_id: int | None = None) -> dict:
    """I progetti e i pezzi che conosce, e che cosa ne può fare adesso (D644, D666, D670). `nome` = come chi legge chiama chi
    glieli ha insegnati (D508). `luogo_id` = dove lavorerebbe: cambia quanto dura una ricetta (D704). `materiali` = quelli di cui
    legge che cosa portano (D705)."""
    righe = CO.di(db, chi)
    prog = {p["id"]: p for p in PZ.progetti(db, [k.progetto_id for k in righe if k.progetto_id is not None])}
    pezzi = {p["id"]: p for p in PZ.pezzi(db, [k.pezzo_id for k in righe if k.pezzo_id is not None])}
    ambizioni = {r["id"]: r["nome"] for r in C.scala()}
    da = {k.da_id: nome(x) for k in righe if k.da_id is not None and (x := PT.entita(db, k.da_id)) is not None}
    regge, fatti = _regge(db, chi), _fatti(db, chi)
    sa = CO.righe_a_parte(db, chi)
    letti = {i: rr for i, tutte in MT.di(db, sa).items() if (rr := MT.lette(tutte, sa[i]))}
    nomi = PZ._nomi(db, letti)
    out = {"progetti": [], "pezzi": [], "materiali": [], "basi": BA.di(db, chi)}
    for k in righe:
        if k.base_id is not None:
            continue
        comune = {"conoscenza_id": k.id, "da": da.get(k.da_id), "dal_lavoro_id": k.lavoro_id}
        if k.materiale_id is not None:
            if k.materiale_id in letti:
                out["materiali"].append({**comune, "id": k.materiale_id, "nome": nomi[k.materiale_id],
                                         "righe": [r["testo"] for r in letti[k.materiale_id]]})
            continue
        if k.pezzo_id is not None:
            p = pezzi[k.pezzo_id]
            out["pezzi"].append({**comune, "id": p["id"], "nome": p["nome"], "descrizione": p["descrizione"],
                                 "abilita": p["abilita_nome"], "effetti": [e["testo"] for e in p["effetti"]],
                                 "risolto": ambizioni.get(k.rarita_id),
                                 "pronto": k.rarita_id is not None or _del_mestiere(db, chi, p["abilita_id"]),
                                 "maestria": grado_maestria(db, chi, p), "opere": fatti.get(p["id"], 0),
                                 "istanza_id": next((r.id for r in reversed(PA.tenute(db, chi, p["maestria_id"]))), None)
                                 if p["maestria_id"] is not None else None})
            continue
        pr = prog[k.progetto_id]
        q = _quadro_di(db, pr, pr["oggetto_id"], luogo_id)
        fa = {p["id"]: chi for p in q.pezzi}
        _stimato(db, q, fa)
        ricetta = k.come == CO.RICETTA
        perche = "archiviato" if pr["archiviato"] else manca_per(db, chi, pr)
        qual = _qualita_del_bottone(db, pr)
        out["progetti"].append({
            **comune, "id": pr["id"], "nome": pr["nome"], "descrizione": pr["descrizione"], "come": k.come,
            "base": pr["oggetto_nome"], "base_id": pr["oggetto_id"], "rielabora": pr["oggetto_id"] is None, "categoria_id": pr["categoria_id"], "categoria": pr["categoria_nome"],
            "copie": _su_cui(db, chi, q) if pr["oggetto_id"] is None else [], "raccoglie": q.raccoglie, "smonta": q.smonta, "versione": VE.testo(pr["versione"]) or None,
            "stima": stima(db, q, fa, sa, gradi=_gradi_ricetta(q) if ricetta else None),
            "quanti": pr["quanti"], "pezzi": [p["nome"] for p in q.pezzi], "manca": perche,
            "senza_bottone": _perche_non_bottone(db, chi, q) if ricetta and perche is None else None,
            "materiali": _da_avere(db, PT.corpo(chi), _insieme(pr["materiali"], *(p["materiali"] for p in q.pezzi))),
            "secondi": _dura(_fatica_di_tutti(db, chi, q, qual), regge) if ricetta else None})
    for v in out.values():
        v.sort(key=lambda x: x["nome"].lower())
    return out


def _dura(sforzo: tuple[float, float], regge: float) -> int:
    return C.durata(sforzo[0], regge, sforzo[1])


def _fatti(db: Session, chi: Portatore) -> dict[int, int]:
    """{pezzo: in quanti lavori conclusi, suoi o aiutando, l'ha fatto}: al Master dice quanto quella promessa è stata usata."""
    suoi = select(ProgettoPezzo.pezzo_id, Lavoro.id).join(Lavoro, Lavoro.progetto_id == ProgettoPezzo.progetto_id) \
        .where(Lavoro.stato == CONCLUSO, Lavoro.portatore_id == chi.portatore_id, Lavoro.bottone.is_(True))
    a_mano = select(LavoroPezzo.pezzo_id, Lavoro.id).join(Lavoro, Lavoro.id == LavoroPezzo.lavoro_id) \
        .where(Lavoro.stato == CONCLUSO, LavoroPezzo.stato == "in_corso",
               func.coalesce(LavoroPezzo.portatore_id, Lavoro.portatore_id) == chi.portatore_id)
    out: dict[int, int] = {}
    for pid, _ in {tuple(r) for r in (*db.execute(suoi), *db.execute(a_mano))}:
        out[pid] = out.get(pid, 0) + 1
    return out


# ---------------------------------------------------------------- aprire, cominciare, lavorare

def _aperto(lavoro: Lavoro, *stati: str) -> None:
    if lavoro.stato not in (stati or (IN_CORSO,)):
        raise LavoroNonValido({DA_CONFERMARE: "Il lavoro è finito: aspetta la conferma del Master.",
                               IN_CORSO: "Il lavoro è ancora in corso."}.get(lavoro.stato, "Questo lavoro è chiuso."))


def _libero(db: Session, chi: Portatore) -> None:
    if SI.in_scontro(SI.scontro_attivo(db), chi) is not None:
        raise LavoroNonValido(f"{chi.name} è in uno scontro: non può lavorare.")
    if isinstance(chi, Character) and chi.id in presenti.fermi(db):
        raise LavoroNonValido(f"{chi.name} è fermo nel tempo: non può lavorare.")
    if LA.riga(db, PT.corpo(chi).portatore_id) is not None:  # D719
        raise LavoroNonValido(f"{chi.name} ha un oggetto aperto: prima lo chiude.")


def _ora(db: Session, chi: Portatore) -> int:
    return presenti.ora_di(db, PT.corpo(chi))


def apri(db: Session, chi: Portatore, progetto_id: int, *, istanza_id: int | None = None, utente: int | None = None,
         eccezione: bool = True, note: list[str] | None = None, copie=(), luogo_id: int | None = None) -> Lavoro:
    """**Si comincia un lavoro**: escono i materiali della base. `istanza_id` = la copia da rielaborare, per un progetto
    senza oggetto di base (D651). `eccezione` = lo decide il Master, e non conta se chi lavora conosce il progetto né se ha
    ciò che il progetto chiede (D666). `luogo_id` = dove si lavora (D704)."""
    r, pr = _apre(db, chi, progetto_id, istanza_id, utente, eccezione, luogo_id=luogo_id)
    with registro.all_ora(db, _ora(db, chi)):
        _consuma(db, r, pr["materiali"], utente, [] if note is None else note, copie)
    return r


def _apre(db: Session, chi: Portatore, progetto_id: int, istanza_id: int | None, utente: int | None, eccezione: bool,
          bottone: bool = False, luogo_id: int | None = None, dal: int | None = None) -> tuple[Lavoro, dict]:
    """`dal` = la ricetta che chi lavora sa, se questo progetto ne è una versione da provare (D671)."""
    pr = next(iter(PZ.progetti(db, [progetto_id])), None)
    if pr is None or (not eccezione and CO.del_progetto(db, chi, dal or progetto_id) is None):
        raise LavoroNonValido("Progetto non trovato.")
    if not eccezione and (manca := manca_per(db, chi, pr if dal is None else PZ.progetti(db, [dal])[0])) is not None:
        raise LavoroNonValido(f"{chi.name} non può ancora usare «{pr['nome']}»: {manca}.")
    if pr["archiviato"]:
        raise LavoroNonValido(f"«{pr['nome']}» è archiviato.")
    rielabora = pr["oggetto_id"] is None
    if rielabora != (istanza_id is not None):
        raise LavoroNonValido("Questo progetto rielabora un oggetto: scegli quale copia." if rielabora
                              else "Questo progetto parte da un oggetto nuovo: non rielabora una copia.")
    if rielabora:
        ist = oggetti.istanza_esistente(db, istanza_id)
        if ist.portatore_id != PT.corpo(chi).portatore_id:
            raise LavoroNonValido(f"{chi.name} non ha questa copia.")
        if pr["categoria_id"] is not None and not oggetti.in_categoria(db, ist.oggetto, pr["categoria_id"]):
            raise LavoroNonValido(f"«{pr['nome']}» vale per gli oggetti di «{pr['categoria_nome']}», e «{ist.oggetto.voce.nome}» non lo è.")
        q = _quadro_di(db, pr, ist.oggetto_id)
        if q.ripara and not oggetti.da_togliere(db, ist.id, PZ.che_toglie(q.pezzi)):
            raise LavoroNonValido(f"«{ist.oggetto.voce.nome}» non ha niente da aggiustare con «{pr['nome']}».")
        if q.smonta and ist.oggetto_id in {o.voce_id for o in oggetti.oggetti_valuta(db)}:
            raise LavoroNonValido("Una moneta non si smonta.")
        if q.smonta:
            al_posto.si_separa(db, ist.id)  # D722; a lavoro cominciato non si guarda più
        if bottone and not eccezione and not q.smonta and oggetti.rotta(db, ist.id):
            raise LavoroNonValido(f"«{ist.oggetto.voce.nome}» è rotto: si aggiusta a mano, e può andare perso (D716).")
        if db.scalar(select(Lavoro.id).where(Lavoro.istanza_id == istanza_id, Lavoro.stato.in_((IN_CORSO, DA_CONFERMARE)))):
            raise LavoroNonValido("Su questa copia c'è già un lavoro in corso.")
    dove = _luogo(db, luogo_id)
    if not eccezione and not rielabora and (perche := non_si_trova(db, _quadro_di(db, pr, pr["oggetto_id"]), dove)) is not None:
        raise LavoroNonValido(perche)
    r = Lavoro(portatore_id=chi.portatore_id, progetto_id=progetto_id, possedimento_id=luogo_id, istanza_id=istanza_id, rielabora=rielabora,
               bottone=bottone, stato=IN_CORSO, inizio_ora=_ora(db, chi), pagato=0, creato_da=utente,
               created_at=adesso())
    db.add(r)
    db.flush()
    return r, pr


def prova_versione(db: Session, chi: Portatore, progetto_id: int, migliora: str, peggiora: str, *, istanza_id: int | None = None,
                   utente: int | None = None, eccezione: bool = False, note: list[str] | None = None, copie=(),
                   luogo_id: int | None = None) -> Lavoro:
    """**Si cerca una versione della ricetta** (D671, D718): la si fa a mano, pezzo per pezzo. Se riesce la ricetta è sua, senza
    chiederla a nessuno; se va male quella di prima resta."""
    if not CO.ha_ricetta(db, chi, progetto_id):
        raise LavoroNonValido(f"{chi.name} non ha questa ricetta: una versione parte da una ricetta che si sa.")
    vid = VE.trova_o_crea(db, progetto_id, migliora, peggiora, utente=utente)
    if CO.ha_ricetta(db, chi, vid):
        raise LavoroNonValido(f"{chi.name} sa già questa versione: «{db.get(Voce, vid).nome}».")
    r, pr = _apre(db, chi, vid, istanza_id, utente, eccezione, luogo_id=luogo_id, dal=progetto_id)
    with registro.all_ora(db, _ora(db, chi)):
        _consuma(db, r, pr["materiali"], utente, [] if note is None else note, copie)
    return r


def versioni(db: Session, chi: Portatore, progetto_id: int) -> list[dict]:
    """Che cosa si può migliorare e peggiorare di una ricetta che sa."""
    if not CO.ha_ricetta(db, chi, progetto_id):
        raise LavoroNonValido("Ricetta non trovata.")
    return VE.scelte(db, PZ.progetti(db, [progetto_id])[0])


def _luogo(db: Session, luogo_id: int | None) -> Possedimento | None:
    p = db.get(Possedimento, luogo_id) if luogo_id is not None else None
    if luogo_id is not None and p is None:
        raise LavoroNonValido("Luogo non trovato.")
    return p


def non_si_trova(db: Session, q: _Quadro, dove: Possedimento | None) -> str | None:
    """Perché lì non si può raccogliere; vuoto se si può, o se il progetto non raccoglie (D716)."""
    if not q.raccoglie or prezzi.produce(db, dove, q.base):
        return None
    cosa = q.base.voce.nome
    return f"Per raccogliere «{cosa}» scegli dove." if dove is None else f"Lì non si trova «{cosa}»."


def _trovati(q: _Quadro, punti) -> int:
    """A23: quanto si trova con quei punti; chi ne fa almeno uno non torna a mani vuote."""
    tot = sum(max(0, x) for x in punti)
    return max(1, int(tot // rules.regola("lavoro_raccolta_punti"))) * q.progetto["quanti"] if tot else 0


def sposta(db: Session, lavoro: Lavoro, luogo_id: int | None) -> None:
    """Il Master cambia il luogo in cui si lavora (D704): vale da adesso, i passaggi già fatti restano."""
    _aperto(lavoro)
    _luogo(db, luogo_id)
    lavoro.possedimento_id = luogo_id
    db.flush()


def usa_ricetta(db: Session, chi: Portatore, progetto_id: int, *, istanza_id: int | None = None, utente: int | None = None,
                eccezione: bool = False, note: list[str] | None = None, copie=(), luogo_id: int | None = None, volte: int = 1,
                vissuto: bool = False) -> Lavoro:
    """**Il bottone** (D644, D668): escono tutti i materiali, passa il tempo che di solito ci si mette a mano, e l'oggetto nasce
    alla qualità della ricetta. Nessun tiro e nessuna conferma: la ricetta è un lavoro già accettato. Le copie della stessa
    ricetta sono lo stesso oggetto; se i pezzi non cambiano niente, quello del catalogo. `eccezione` = lo decide il Master, per
    chi non ha ciò che la ricetta chiede o non è del mestiere. `volte`, solo per raccogliere: tutte di seguito, in un lavoro solo;
    `vissuto` = il tempo lo ha già fatto passare chi chiama, e qui resta la fatica (le routine, D716)."""
    note = [] if note is None else note
    _libero(db, chi)
    lavoro, pr = _apre(db, chi, progetto_id, istanza_id, utente, eccezione, bottone=True, luogo_id=luogo_id)
    if not CO.ha_ricetta(db, chi, progetto_id):
        raise LavoroNonValido(f"{chi.name} non ha questa ricetta.")
    q = _quadro(db, lavoro)
    if not eccezione and (perche := _perche_non_bottone(db, chi, q)) is not None:
        raise LavoroNonValido(f"{chi.name} {perche}.")
    qual = _qualita_del_bottone(db, pr)
    with registro.all_ora(db, _ora(db, chi)):
        _consuma(db, lavoro, _insieme(pr["materiali"], *(p["materiali"] for p in q.pezzi)), utente, note, copie)
    if volte != 1 and not q.raccoglie:
        raise LavoroNonValido("Di seguito si può solo raccogliere: il resto si fa un lavoro alla volta.")
    # prima di far passare il tempo: chi lavora deve avere le statistiche e il grado di adesso
    fatica, passo = _fatica_di_tutti(db, chi, q, qual)
    sforzi = [(chi, p, volte, volte * _sforzo(db, chi, p, q, MZ.di(db, chi, p, q.luogo))[0]) for p in q.pezzi]  # come un passaggio solo (D644)
    dati = _doni(db, lavoro, q, [p["id"] for p in q.pezzi])
    pronta = pr["opera_id"]
    if pronta is None and not lavoro.rielabora and not pr["requisiti"] and pr["livello_richiesto"] is None \
            and not any(p["effetti"] for p in q.pezzi) and not _portano(db, lavoro, q, [p["id"] for p in q.pezzi]):
        pronta = pr["oggetto_id"]
    righe = [] if pronta is not None else _righe_del_bottone(db, chi, q, qual)
    if vissuto:
        r = _stanchezza(db, chi)
        _segna_fatica(db, chi, (float(r.valore) if r is not None else 0.0) + fatica * volte, utente)
    else:
        _lavora(db, chi, fatica * volte, utente, passo)
    lavoro.fine_ora = _ora(db, chi)
    for p in q.pezzi:
        _pratica(db, chi, p, note)
    if q.smonta:
        _smonta(db, lavoro, q, [qual["punti_minimi"] or 1] * len(q.pezzi), utente, note)
        return lavoro
    _cresce(db, lavoro, sforzi, set(), note)
    _legge_i_materiali(db, lavoro, q, {p["id"]: chi for p in q.pezzi}, note)
    if pronta is None and not lavoro.rielabora:
        pronta = db.get(Progetto, progetto_id).opera_id = _crea_opera(
            db, lavoro, q, righe, rarita_id=_rarita(q, [], righe), autore=None, utente=utente, note=note)
        db.flush()
    if q.raccoglie:
        _raccoglie(db, lavoro, q, volte * _trovati(q, [qual["punti_minimi"] or 1] * len(q.pezzi)), utente, note)
        return lavoro
    if pronta is not None:
        if dati:
            pronta = _firmata(db, lavoro, chi, pronta, dati, utente, note)
        totale = costo(db, lavoro)
        with registro.all_ora(db, _ora(db, chi)):
            oggetti.dai(db, PT.corpo(chi), pronta, pr["quanti"], note=note,
                        causa=_causa(lavoro, utente, None if totale is None else Fraction(totale) / pr["quanti"]))
        lavoro.stato = CONCLUSO
        db.flush()
        return lavoro
    if q.ripara:
        _aggiusta(db, lavoro, q, righe, note)
        return lavoro
    prima = _gia_promesse(db, lavoro)
    _nasce(db, lavoro, q, righe, prima, rarita_id=_rarita(q, prima, righe), utente=utente, note=note)
    return lavoro


def _tornano(db: Session, q: _Quadro, punti: list[float]) -> list[dict]:
    """A23: i materiali che tornano, per difetto. Tutta la quota se ogni pezzo arriva alla qualità di base, niente se vanno male."""
    if q.base is None or not (dentro := BA.materiali(db, q.base.voce_id)):
        return []
    piena = max(1, QU.di_base(QU.definizioni(db))["punti_minimi"] or 1)
    quota = rules.regola("lavoro_smonta_resa") / 100 * sum(max(0.0, min(1.0, x / piena)) for x in punti) / len(q.pezzi)
    nomi = PZ._nomi(db, dentro)
    return [{"oggetto_id": i, "nome": nomi[i], "quantita": n} for i, x in dentro.items() if (n := math.floor(x * quota + 1e-9)) > 0]


def _smonta(db: Session, lavoro: Lavoro, q: _Quadro, punti: list[float], utente: int | None, note: list[str]) -> None:
    """**Smontare** (D660, D665, D666, D718): la copia si perde, tornano dei materiali, e la base si impara comunque vada. Una base
    nuova insegna quanto vale l'oggetto; una che si sa già, quanto un passaggio. Il lavoro è concluso."""
    chi, ist = di_chi(db, lavoro), _copia(db, lavoro)
    p, o, tornano = PT.corpo(chi), ist.oggetto, _tornano(db, q, punti)
    era = _costo_di(db, p, o.voce_id, 1)
    with registro.all_ora(db, _ora(db, chi)):
        oggetti.togli(db, ist.id, 1, causa=_causa(lavoro, utente, era), note=note)
        totale, valori = costo(db, lavoro), {m["oggetto_id"]: db.get(Oggetto, m["oggetto_id"]).valore for m in tornano}
        somma = sum((valori[m["oggetto_id"]] or 0) * m["quantita"] for m in tornano)
        for m in tornano:  # ciò che torna costa al più quello che vale: il resto è il prezzo di ciò che si è imparato
            v = valori[m["oggetto_id"]]
            uno = Fraction(min(v, totale * v / somma)) if v and totale is not None else None
            oggetti.dai(db, p, m["oggetto_id"], m["quantita"], note=note, causa=_causa(lavoro, utente, uno))
    note.append(f"{chi.name} ha smontato «{o.voce.nome}»: " + (f"tornano {', '.join(f'{m['quantita']} {m['nome']}' for m in tornano)}." if tornano
                                                   else "non torna nessun materiale."))
    lavoro.stato, lavoro.fine_ora = CONCLUSO, lavoro.fine_ora or _ora(db, chi)
    db.flush()
    base = BA.impara(db, chi, o, lavoro, utente=utente)
    if base is not None:
        note.append(f"{chi.name} ha imparato la base «{base.voce.nome}»: ci può far partire un progetto.")
    if base is None or not isinstance(chi, Character):
        _cresce(db, lavoro, [(chi, x, 1, _sforzo(db, chi, x, q, MZ.di(db, chi, x, q.luogo))[0]) for x in q.pezzi], set(), note)
        return
    x = q.pezzi[0]
    promessa, mestiere = _che_impara(db, chi, db.get(Pezzo, x["id"]).maestria_id), _che_impara(db, chi, x["abilita_id"])
    alla_promessa, al_mestiere = C.insegna_smontato(C.gradino(o.rarita_id), _resta(db, chi, x, promessa))
    righe = {r.id: (1, punti_) for r, punti_ in ((promessa, alla_promessa), (mestiere, al_mestiere)) if r is not None}
    if PP.dal_lavoro(db, chi, lavoro, righe) is not None:
        note.append(f"Ciò che {chi.name} ha imparato è una richiesta da accettare.")


def _raccoglie(db: Session, lavoro: Lavoro, q: _Quadro, quanti: int, utente: int | None, note: list[str]) -> None:
    """**Raccogliere** (D660, D716): ciò che si trova è l'oggetto del catalogo com'è. Il lavoro è concluso."""
    chi, totale = di_chi(db, lavoro), costo(db, lavoro)
    if quanti:
        with registro.all_ora(db, _ora(db, chi)):
            oggetti.dai(db, PT.corpo(chi), q.base.voce_id, quanti, note=note,
                        causa=_causa(lavoro, utente, None if totale is None else Fraction(totale) / quanti))
    lavoro.stato = CONCLUSO
    db.flush()


def raccolta(db: Session, chi: Portatore, progetto_id: int, luogo_id: int | None, secondi: int) -> dict:
    """Quanto si raccoglie in quel tempo con la ricetta, senza lavorare da stanchi (D716): {volte, una: i secondi di una volta,
    perche: perché non si può; vuoto = si può}. Non scrive niente."""
    pr = next(iter(PZ.progetti(db, [progetto_id])), None)
    if pr is None or pr["archiviato"] or not CO.ha_ricetta(db, chi, progetto_id):
        return {"volte": 0, "una": 0, "perche": f"{chi.name} non ha più questa ricetta"}
    q = _quadro_di(db, pr, pr["oggetto_id"], luogo_id)
    _stimato(db, q, {p["id"]: chi for p in q.pezzi})
    perche = f"«{pr['nome']}» non è una raccolta" if not q.raccoglie else \
        manca_per(db, chi, pr) or _perche_non_bottone(db, chi, q) or non_si_trova(db, q, db.get(Possedimento, luogo_id) if luogo_id is not None else None)
    if perche is not None:
        return {"volte": 0, "una": 0, "perche": perche.rstrip(".")}
    fatica, passo = _fatica_di_tutti(db, chi, q, _qualita_del_bottone(db, pr))
    regge, r = _regge(db, chi), _stanchezza(db, chi)
    una = C.secondi(fatica * passo, regge)
    oggi = float(r.valore) if r is not None else 0.0
    return {"volte": min(int(secondi // una), max(0, int((regge - oggi) / fatica + 1e-9)) if fatica else int(secondi // una)),
            "una": una, "perche": None}


def raccolte(db: Session, chi: Portatore, *, ricette: bool = True) -> list[dict]:
    """Ciò che sa fare in cui non entra niente (D716): [{id, nome, oggetto_id}]. `ricette` = solo ciò di cui ha la ricetta."""
    prog = [p for p in PZ.progetti(db, [k.progetto_id for k in CO.di(db, chi)
                                        if k.progetto_id is not None and (k.come == CO.RICETTA or not ricette)])
            if not p["archiviato"]]
    per = {p["id"]: p for p in PZ.pezzi(db, [x["id"] for p in prog for x in p["pezzi"]])}
    return [{"id": p["id"], "nome": p["nome"], "oggetto_id": p["oggetto_id"]} for p in prog
            if PZ.raccoglie(p, [per[x["id"]] for x in p["pezzi"]])]


def _doni(db: Session, lavoro: Lavoro, q: _Quadro, riusciti: list[int]) -> list[int]:
    """D698: le abilità che chi ha fatto i pezzi riusciti dà all'opera. Chi aggiusta soltanto non firma (D716)."""
    if q.ripara or q.smonta:
        return []
    tent, out = _tentativi(db, lavoro), {}
    for pid in riusciti:
        p = q.pezzo(pid)
        usate = [x for x in (p["maestria_id"], p["abilita_id"]) if x is not None]
        out.update(MA.doni(db, chi_fa(db, lavoro, _attuale(tent.get(pid))), usate))
    return list(out)


def _da(db: Session, oggetto_id: int) -> set[int]:
    return {r["oggetto_id"] for r in concessioni.di_fonti(db, [oggetto_id]).get(oggetto_id, [])}


def _firmata(db: Session, lavoro: Lavoro, chi: Portatore, comune: int, dati: list[int], utente: int | None,
             note: list[str]) -> int:
    """D698: ciò che esce da una ricetta è uguale per tutti, ma il dono è solo di chi lo ha: la sua copia è un'opera sua,
    uguale all'altra più il dono. Le prossime, con gli stessi doni, sono la stessa opera."""
    vuole = _da(db, comune) | set(dati)
    if vuole == _da(db, comune):
        return comune
    for oid in db.scalars(select(Opera.oggetto_id).join(Lavoro, Lavoro.id == Opera.lavoro_id)
                          .where(Opera.progetto_id == lavoro.progetto_id, Opera.fatta_da_id == chi.portatore_id,
                                 Lavoro.bottone.is_(True), Lavoro.rielabora.is_(False), Opera.oggetto_id != comune)
                          .order_by(Opera.oggetto_id.desc())):
        if _da(db, oid) == vuole:
            return oid
    o = opere.crea(db, comune, db.get(Voce, comune).nome, promesse=opere.promesse_di(db, comune), fatta_da=chi,
                   creata_da=utente, note=note, lavoro=lavoro)
    _aggiungi(db, o, {}, dati, None, utente, note)
    return o.voce_id


def _righe_del_bottone(db: Session, chi: Portatore, q: _Quadro, qual: dict) -> list[dict]:
    """Ogni pezzo riuscito a quella qualità: il bottone riesce sempre."""
    return [{"pezzo_id": p["id"], "nome": p["nome"], "riuscito": True, "rotto": False, "qualita_id": qual["id"],
              "difetto": False, "difetto_id": None, "potenza": _potenza(db, chi, p, qual, MZ.di(db, chi, p, q.luogo))} for p in q.pezzi]


def comincia(db: Session, lavoro: Lavoro, pezzo_id: int, *, altro: Portatore | None = None, senza_tirare: bool = False,
             utente: int | None = None, note: list[str] | None = None, copie=()) -> LavoroPezzo:
    """**Un tentativo nuovo su un pezzo**: escono i suoi materiali. `altro` = l'artigiano che lo fa al posto di chi ha
    aperto il lavoro (D669). `senza_tirare` = lo sa già fare e lo mette com'è, a qualità base, con il suo tempo (D670)."""
    _aperto(lavoro)
    q = _quadro(db, lavoro)
    p = q.pezzo(pezzo_id)
    tt = _tentativi(db, lavoro).get(pezzo_id, [])
    if _attuale(tt) is not None:
        raise LavoroNonValido(f"«{p['nome']}» è già cominciato.")
    if altro is not None and altro.portatore_id == lavoro.portatore_id:
        altro = None
    chi = altro or di_chi(db, lavoro)
    if senza_tirare:
        _libero(db, chi)
        if lavoro.rielabora:
            _copia(db, lavoro)
        if q.prova:
            raise LavoroNonValido(f"Una versione nuova si fa a mano: «{p['nome']}» si tira, anche per chi lo sa fare (D671).")
        if q.rotta:
            raise LavoroNonValido(f"«{q.base.voce.nome}» è rotto: «{p['nome']}» si tira, anche per chi lo sa fare (D716).")
        if not pronto(db, chi, p, lavoro.progetto_id):
            raise LavoroNonValido(f"{chi.name} non sa ancora fare «{p['nome']}» senza provarci.")
    with registro.all_ora(db, _ora(db, di_chi(db, lavoro))):
        _consuma(db, lavoro, p["materiali"], utente, [] if note is None else note, copie)
    t = LavoroPezzo(lavoro_id=lavoro.id, pezzo_id=pezzo_id, tentativo=len(tt) + 1, punti=0, sotto_zero=False,
                    portatore_id=None if altro is None else altro.portatore_id, stato="in_corso")
    db.add(t)
    if senza_tirare:
        base = QU.di_base(QU.definizioni(db))
        k = CO.del_pezzo(db, chi, pezzo_id)
        g = q.g if k is None or k.rarita_id is None else C.gradino(k.rarita_id)  # A28: il tempo che ci mise allora
        fatica, passo = _fatica_media(db, chi, q, p, base, g)
        _lavora(db, chi, fatica, utente, passo)
        t.punti = max(1, math.ceil(base["punti_minimi"] or 1))
    db.flush()
    return t


def _difficolta(db: Session, q: _Quadro, p: dict, chi: Portatore) -> float:
    return MZ.difficolta(db, chi, p, q.g, q.fascia, q.luogo) - C.sconto_tentativi(_persi(db, q.progetto.get("id"), p.get("id"), chi))


def _lavora(db: Session, chi: Portatore, resta: float, utente: int | None, passo: float = 1.0) -> int:
    """Quella fatica, senza insistere da stanchi: ciò che non sta nella giornata continua il giorno dopo (A26, D668). Ritorna
    quanto è durata, notti comprese."""
    regge, ctx, riga, durata = _regge(db, chi), _contesto(db), _stanchezza(db, chi), 0
    oggi = float(riga.valore) if riga is not None else 0.0
    while oggi + resta > regge + 1e-9:
        fa = max(0.0, regge - oggi)
        if fa > 0:
            s = C.secondi(fa * passo, regge)
            _vive(db, chi, s, ctx)
            durata += s
        durata += _notte(db, chi, passo)
        oggi, resta = 0.0, resta - fa
    s = C.secondi(resta * passo, regge)
    _vive(db, chi, s, ctx)
    _segna_fatica(db, chi, oggi + resta, utente)
    return durata + s


def _un_passaggio(db: Session, lavoro: Lavoro, q: _Quadro, p: dict, t: LavoroPezzo, chi: Portatore, modo: str,
                  utente: int | None) -> Passaggio | None:
    """Un tiro; vuoto se chi lavora è stanco e ha scelto di fermarsi."""
    z = MZ.di(db, chi, p, q.luogo)  # con i mezzi di quando comincia il passaggio
    (costa, passo), regge = _sforzo(db, chi, p, q, z), _regge(db, chi)
    riga = _stanchezza(db, chi)
    oggi = float(riga.valore) if riga is not None else 0.0
    malus = 0.0
    if modo == "insisti":
        malus = max(0.0, oggi + costa - regge) * z.malus
        durata = C.secondi(costa * passo, regge)
        _vive(db, chi, durata, _contesto(db))
        _segna_fatica(db, chi, oggi + costa, utente)
    else:
        if modo == "fermati" and oggi > 0 and oggi + costa > regge + 1e-9:
            return None
        durata = _lavora(db, chi, costa, utente, passo)
    m, propria, _ = _maestria(db, chi, p)
    sotto, sopra = C.dado(propria)
    dado = sotto + (sopra - sotto) * _caso()
    difficolta = _difficolta(db, q, p, chi)
    risultato = C.fisso(m) + dado - malus
    punti, critico = C.punti(risultato - difficolta)
    x = Passaggio(lavoro_pezzo_id=t.id, maestria=m, dado=dado, malus=malus, risultato=risultato, difficolta=difficolta,
                  punti=punti, critico=critico, secondi=durata, ora_gioco=_ora(db, chi), fatica=costa)
    db.add(x)
    t.punti += punti
    t.sotto_zero = t.sotto_zero or t.punti < 0
    if critico or (t.punti < 0 and QU.dei_punti(QU.definizioni(db), t.punti) is None):  # D687: sotto tutta la scala
        t.stato = "perso"
    db.flush()
    return x


def passa(db: Session, lavoro: Lavoro, pezzo_id: int, *, stop: int | None = None, modo: str = "fermati",
          utente: int | None = None, note: list[str] | None = None) -> dict:
    """**Uno o più passaggi** (D646): senza `stop` uno solo; con `stop` si va avanti finché il pezzo ha quei punti. Ci si
    ferma sempre se il pezzo resta sotto zero, se è perso, e da stanchi con «fermati». Ritorna {passaggi: [id], perche:
    uno | stop | avviso | perso | rotto | stanco | troppi}."""
    _aperto(lavoro)
    if modo not in MODI:
        raise LavoroNonValido(f"Da stanchi: uno fra {', '.join(MODI)}.")
    q = _quadro(db, lavoro)
    p = q.pezzo(pezzo_id)
    t = _attuale(_tentativi(db, lavoro).get(pezzo_id))
    if t is None:
        raise LavoroNonValido(f"«{p['nome']}» non è cominciato.")
    if _senza_tiri(db, t):
        raise LavoroNonValido(f"«{p['nome']}» è già a posto: chi lavora lo sapeva fare.")
    if lavoro.rielabora:
        _copia(db, lavoro)
    chi = chi_fa(db, lavoro, t)
    _libero(db, chi)
    if stop is not None:
        if isinstance(stop, bool) or not isinstance(stop, int) or not 1 <= stop <= STOP_MAX:
            raise LavoroNonValido(f"Lo stop è un numero di punti, da 1 a {STOP_MAX}.")
        if t.punti >= stop:
            raise LavoroNonValido(f"«{p['nome']}» ha già {t.punti} punti: metti lo stop più in alto.")
        t.stop = stop
    fatti: list[int] = []
    while True:
        x = _un_passaggio(db, lavoro, q, p, t, chi, modo, utente)
        if x is None:
            perche = "stanco"
            break
        fatti.append(x.id)
        if t.stato == "perso":
            perche = "perso"
            if q.smonta:  # l'oggetto era da perdere comunque: la base si impara, i materiali no
                perche = "rotto"
                _smonta(db, lavoro, q, [], utente, [] if note is None else note)
            elif lavoro.rielabora:
                perche = "rotto"
                _rompi(db, lavoro, utente)
            break
        if t.punti < 0:
            perche = "avviso"
            break
        if stop is None or t.punti >= stop:
            perche = "uno" if stop is None else "stop"
            break
        if len(fatti) >= SERIE_MAX:
            perche = "troppi"
            break
    db.flush()
    return {"passaggi": fatti, "perche": perche}


def _copia(db: Session, lavoro: Lavoro) -> OggettoIstanza:
    ist = db.get(OggettoIstanza, lavoro.istanza_id) if lavoro.istanza_id is not None else None
    if ist is None or ist.portatore_id != PT.corpo(di_chi(db, lavoro)).portatore_id:
        raise LavoroNonValido("La copia da rielaborare non è più di chi lavora: annulla, o riportagliela.")
    return ist


def _rompi(db: Session, lavoro: Lavoro, utente: int | None) -> None:
    """L'oggetto che si rielabora si rompe per sempre (D651, D687)."""
    ist, chi = _copia(db, lavoro), di_chi(db, lavoro)
    sforzi = _sforzi(db, lavoro, _quadro(db, lavoro))
    with registro.all_ora(db, _ora(db, chi)):
        oggetti.togli(db, ist.id, 1, causa=_causa(lavoro, utente, _costo_di(db, PT.corpo(chi), ist.oggetto_id, 1)))
    lavoro.stato, lavoro.fine_ora = PERSO, _ora(db, chi)
    db.flush()
    _cresce(db, lavoro, sforzi, set())


def _senza_tiri(db: Session, t: LavoroPezzo) -> bool:
    """Messo da chi lo sapeva già fare (D670): ha i punti senza un passaggio."""
    return t.punti > 0 and t.id not in _tirati(db, {0: [t]})


def _provati(db: Session, tent: dict[int, list[LavoroPezzo]]) -> set[int]:
    """I tentativi con almeno un passaggio, o messi già pronti: senza, i punti sono zero ma il pezzo non è ancora niente."""
    return _tirati(db, tent) | {t.id for tt in tent.values() for t in tt if t.punti > 0}


def _tirati(db: Session, tent: dict[int, list[LavoroPezzo]]) -> set[int]:
    ids = [t.id for tt in tent.values() for t in tt]
    return set(db.scalars(select(Passaggio.lavoro_pezzo_id).where(Passaggio.lavoro_pezzo_id.in_(ids)).distinct()))


def finisci(db: Session, lavoro: Lavoro) -> None:
    """**Chi lavora ha finito**: ogni pezzo sceso sotto zero tira il suo difetto (D647, D663). La possibilità è la derivata
    `rischio_difetto` di chi l'ha fatto, con le sue passive e attive. Poi si tirano gli influssi (D723)."""
    _aperto(lavoro)
    vivi = [t for tt in _tentativi(db, lavoro).values() if (t := _attuale(tt)) is not None]
    if not vivi:
        raise LavoroNonValido("Non c'è ancora nessun pezzo.")
    q = _quadro(db, lavoro)
    for t in vivi:
        if t.sotto_zero and not q.raccoglie and not q.smonta:  # chi raccoglie o smonta male trova poco: non fa un oggetto, e non ci lascia difetti
            t.rischio_difetto = MZ.di(db, chi_fa(db, lavoro, t), q.pezzo(t.pezzo_id), q.luogo).rischio
            t.tiro_difetto = 100 * _caso()
    if not (q.raccoglie or q.smonta or q.ripara):
        colpi = dict(db.execute(select(Passaggio.lavoro_pezzo_id, func.count()).where(Passaggio.lavoro_pezzo_id.in_([t.id for t in vivi]))
                                .group_by(Passaggio.lavoro_pezzo_id)).tuples().all())
        INF.tira(db, lavoro, [(chi_fa(db, lavoro, t), q.pezzo(t.pezzo_id), colpi.get(t.id, 0)) for t in vivi], _caso)
    lavoro.stato, lavoro.fine_ora = DA_CONFERMARE, _ora(db, di_chi(db, lavoro))
    db.flush()


def riprendi(db: Session, lavoro: Lavoro) -> None:
    """Il Master rimanda al banco un lavoro finito: i difetti e gli influssi si tireranno di nuovo quando si finisce."""
    _aperto(lavoro, DA_CONFERMARE)
    for tt in _tentativi(db, lavoro).values():
        for t in tt:
            t.rischio_difetto = t.tiro_difetto = None
    INF.azzera(db, lavoro)
    lavoro.stato, lavoro.fine_ora = IN_CORSO, None
    db.flush()


def annulla(db: Session, lavoro: Lavoro, *, utente: int | None = None, note: list[str] | None = None) -> None:
    """Solo prima del primo passaggio, o del primo pezzo già pronto: i materiali tornano a chi li aveva, al costo di prima."""
    _aperto(lavoro)
    if _provati(db, _tentativi(db, lavoro)):
        raise LavoroNonValido("Il lavoro è già cominciato: i materiali sono andati. Si può solo finire.")
    p = PT.corpo(di_chi(db, lavoro))
    for m in _usciti(db, lavoro):
        oggetti.dai(db, p, m.oggetto_id, m.quantita, note=note,
                    causa=_causa(lavoro, utente, None if m.costo is None else Fraction(m.costo)))
    lavoro.stato, lavoro.fine_ora = ANNULLATO, _ora(db, di_chi(db, lavoro))
    db.flush()


# ---------------------------------------------------------------- ciò che ne esce

def _dalla_potenza(p: dict) -> bool:
    """La sua potenza la fa chi lavora; falso se i numeri sono già scritti."""
    return PZ.dalla_potenza(p)


def _fissa(p: dict) -> float:
    """D697: il posto delle abilità del pezzo, uguale chiunque lo faccia: la potenza da cui comincia la loro rarità."""
    return sum(C.soglia(C.gradino(e["rarita_id"])) for e in p["effetti"] if e["cosa"] == "abilita" and e["rarita_id"] is not None)


def _potenza(db: Session, chi: Portatore, p: dict, qualita: dict | None, z: Mezzi, tetto: float | None = None) -> float | None:
    """A7; per un pezzo che cambia solo numeri già scritti, quella che valgono (A11); più il posto delle sue abilità (D697).
    Un'abilità che non dice a quale rarità vale pesa ancora quanto chi la fa. Vuota se non ha un pregio: un requisito più
    basso è un obiettivo, non un pregio (D658). `tetto` = la forza oltre cui chi lavora non vuole andare, a qualità di base (D708).
    Senza `qualita` è la forza che ci si mette, quella che guardano difficoltà e fatica; con, è quella che ne esce: ci pesano la
    qualità e la maestria di chi la fa (D712)."""
    fissa = _fissa(p)
    if _dalla_potenza(p):
        m = _maestria(db, chi, p)[2]
        piena = C.potenza(m, z.stat.get(p["statistica_id"], 0), 1.0)
        if tetto is not None:
            piena = min(piena, max(0.0, tetto - fissa))
        return round(fissa + piena * (1.0 if qualita is None else qualita["moltiplicatore"] * C.resa(grado_maestria(db, chi, p))), 1)
    scritti = [C.potenza_di(e["cosa"], e["valore"]) for e in p["effetti"] if e["cosa"] in PZ.CALCOLATI]
    return round(fissa + sum(scritti), 1) if scritti or fissa else None


def _rarita(q: _Quadro, prima: list[dict], righe: list[dict], tolti: int = 0) -> int | None:
    """A11: la rarità della potenza di tutte le promesse, mai sotto quella dell'oggetto di partenza; poi ogni difetto ne
    toglie un gradino (D687). `prima` = le promesse che l'oggetto aveva già, `tolti` = i difetti che questo lavoro leva."""
    base = q.base.rarita_id if q.base is not None else None
    vecchi = sum(1 for r in prima if r["difetto"]) + tolti
    di_prima = C.rarita_di(sum(r["potenza"] or 0 for r in prima))
    base = opere.rarita_con_difetti(base, vecchi, 0, di_prima)  # quella scritta conta già i suoi difetti
    piena = C.rarita_di(sum(r["potenza"] or 0 for r in prima + righe))
    if piena is None or (base is not None and C.gradino(base) >= C.gradino(piena)):
        piena = base
    return opere.rarita_con_difetti(piena, 0, sum(1 for r in prima + righe if r["difetto"]))


def proposta(db: Session, lavoro: Lavoro, q: _Quadro | None = None) -> dict:
    """**Che cosa uscirebbe adesso**, da confermare (D664): {pezzi: [{pezzo_id, nome, riuscito, rotto, qualita_id, potenza,
    difetto, difetto_id}], somma, rarita_id, costo, influssi}. In una rielaborazione contano anche le promesse che l'oggetto aveva già."""
    q = q or _quadro(db, lavoro)
    scala, tent = QU.definizioni(db), _tentativi(db, lavoro)
    provati, righe = _provati(db, tent), []
    for p in q.pezzi:
        t = _attuale(tent.get(p["id"]))
        qual = QU.dei_punti(scala, t.punti) if t is not None and t.id in provati else None
        difetto = t is not None and t.tiro_difetto is not None and t.tiro_difetto < t.rischio_difetto
        chi = chi_fa(db, lavoro, t)
        rotto = difetto and qual is not None and QU.si_rompe(scala, qual["id"])  # D687
        righe.append({"pezzo_id": p["id"], "nome": p["nome"], "riuscito": qual is not None and not rotto, "rotto": rotto,
                      "qualita_id": qual["id"] if qual else None, "difetto": difetto,
                      "difetto_id": p["difetto_id"] if difetto else None,
                      "potenza": _potenza(db, chi, p, qual, MZ.di(db, chi, p, q.luogo), q.tetti.get(p["id"])) if t is not None else None})
    prima, buone = q.prima, [r for r in righe if r["riuscito"]]
    somma = sum(r["potenza"] or 0 for r in prima + buone)
    trovati = None
    if q.raccoglie:
        punti = {p["id"]: t.punti for p in q.pezzi if (t := _attuale(tent.get(p["id"]))) is not None and t.id in provati}
        trovati = _trovati(q, [punti.get(r["pezzo_id"], 0) for r in buone])
    return {"pezzi": righe, "trovati": trovati, "somma": round(somma, 1), "rarita_id": _rarita(q, prima, buone),
            "influssi": INF.per_master(db, lavoro),
            "costo": costo(db, lavoro), "materiali": [{**u, "righe": [r["testo"] for r in u["righe"]]} for u in _portano(db, lavoro, q, [r["pezzo_id"] for r in buone])]}


_IN_NUMERO = {"danno": C.danno, "durabilita": C.durabilita, "uso": C.uso}


def _somma_forze(cosa: str, forze: list[tuple[float, float | None]]) -> float:
    """**Più pezzi sullo stesso numero sommano la forza**, e il numero lo dice la somma (D701, A8, A22, A33). Un numero scritto,
    da solo, resta quello; insieme ad altri vale la sua forza (A11), e non scende mai."""
    scritti = [v for _, v in forze if v is not None]
    if len(forze) == 1 and scritti:
        return scritti[0]
    return max([float(round(_IN_NUMERO[cosa](sum(f for f, _ in forze)))), *scritti])


def _numeri(db: Session, q: _Quadro, righe: list[dict]) -> tuple[dict, dict[int, float], list[int], float | None]:
    """(campi dell'oggetto, punti alle statistiche, abilità, quanto fa quando lo si usa) dei pezzi riusciti (D684, D694, A8,
    A10, A22, A33). Un requisito cambiato da un pezzo che non è riuscito resta quello di prima (D700)."""
    campi: dict[str, Any] = {}
    stat: dict[int, float] = {}
    abil: list[int] = []
    base = q.base
    forze: dict[str, list[tuple[float, float | None]]] = {}  # danno, durabilità, uso: (forza, numero scritto) di ogni pezzo
    riusciti = [(p, r) for p in q.pezzi for r in righe if r["pezzo_id"] == p["id"]]
    req = q.chiede(e for p, _ in riusciti for e in p["effetti"])
    for p, r in riusciti:
        for e in p["effetti"]:
            v, pot = e["valore"], max(0.0, (r["potenza"] or 0) - _fissa(p))
            if e["cosa"] == "statistica":
                s = e["statistica_id"]
                stat[s] = stat.get(s, 0) + (round(C.punti_statistica(pot), 1) if v is None else v)
            elif e["cosa"] == "uso":
                if base.uso_id is None:
                    raise LavoroNonValido(f"«{base.voce.nome}» non si usa ancora, e «{p['nome']}» dice quanto fa quando lo si usa: "
                                          "scrivi prima che cosa succede a usarlo, nel catalogo, poi conferma (D694).")
            elif e["cosa"] == "abilita":
                abil.append(e["abilita_id"])
            if e["cosa"] in _IN_NUMERO:
                forze.setdefault(e["cosa"], []).append((pot if v is None else C.potenza_di(e["cosa"], v), v))
    if "danno" in forze:
        campi["danno_base"] = max(base.danno_base or 0, _somma_forze("danno", forze["danno"]))
    if "durabilita" in forze:
        campi["durabilita_max"] = int(max(base.durabilita_max or 1, round(_somma_forze("durabilita", forze["durabilita"]))))
    uso = max(base.uso_valore or 0, _somma_forze("uso", forze["uso"])) if "uso" in forze else None
    campi["requisiti"] = [{"statistica_id": s, "valore": v} for s, v in sorted(req.items())]
    if q.progetto["livello_richiesto"] is not None:
        campi["livello_richiesto"] = q.progetto["livello_richiesto"]
    return campi, stat, abil, uso


def _gradi_ricetta(q: _Quadro) -> dict[int, int | None]:
    """D724: ciò che esce da una ricetta è uguale per tutti: il grado che conta è quello che la ricetta chiede, non quello di chi
    preme il bottone."""
    pr = q.progetto
    return {p["id"]: pr["grado_richiesto"] if p["abilita_id"] == pr["mestiere_id"] else None for p in q.pezzi}


def _gradi(db: Session, lavoro: Lavoro, q: _Quadro) -> dict[int, int | None]:
    """Con quale grado, nell'abilità del pezzo, si guarda il «solo se» dei suoi materiali (D724)."""
    if lavoro.bottone:
        return _gradi_ricetta(q)
    tent = _tentativi(db, lavoro)
    return _gradi_di(db, q, {p["id"]: chi_fa(db, lavoro, _attuale(tent.get(p["id"]))) for p in q.pezzi})


def _gradi_di(db: Session, q: _Quadro, chi: dict[int, Portatore]) -> dict[int, int | None]:
    return {p["id"]: None if p["abilita_id"] is None else PA.grado_proprio(db, chi[p["id"]], p["abilita_id"]) for p in q.pezzi}


def _gruppi(q: _Quadro, pezzi, gradi: dict[int, int | None]) -> list[MT.Gruppo]:
    """I materiali della base, e quelli di ognuno di quei pezzi con il grado di chi lo fa."""
    return [(q.progetto["materiali"], None), *((p["materiali"], gradi[p["id"]]) for p in q.pezzi if p["id"] in pezzi)]


def _portano(db: Session, lavoro: Lavoro, q: _Quadro, riusciti: list[int]) -> list[dict]:
    """D705: che cosa portano i materiali finiti in ogni copia: quelli della base e quelli dei pezzi riusciti. Contano i materiali
    chiesti: un'opera data al loro posto vale come la sua base (D683)."""
    if not riusciti or q.ripara:  # aggiustare non migliora l'oggetto (D716)
        return []
    return MT.usati(db, _gruppi(q, riusciti, _gradi(db, lavoro, q)), q.progetto["quanti"])


def _numeri_dell_opera(db: Session, lavoro: Lavoro, q: _Quadro, righe: list[dict], rarita_id: int | None, valore) -> tuple:
    """`_numeri`, la rarità, e sopra ciò che portano i materiali. Un valore scritto dal Master è quello finale."""
    campi, stat, abil, uso = _numeri(db, q, righe)
    campi["rarita"] = rarita_id
    vale = q.base.valore if q.base.valore is not None else rules.valore_della_rarita(
        next((r["nome"] for r in C.scala() if r["id"] == rarita_id), None))
    MT.applica(_portano(db, lavoro, q, [r["pezzo_id"] for r in righe]), campi, stat, q.base, vale)
    if valore is not _MANCA:
        campi["valore"] = valore
    return campi, stat, abil, uso


def _legge_i_materiali(db: Session, lavoro: Lavoro, q: _Quadro, chi_riesce: dict[int, Portatore], note: list[str]) -> None:
    """D705: chi riesce in un pezzo da allora legge che cosa portano i suoi materiali; quelli della base li legge chi ha aperto il
    lavoro. D724: di quelle con un «solo se» si leggono solo quelle scattate qui; di quelle che passano un effetto nessuna, e il
    messaggio non dice che ce ne sono."""
    gradi = _gradi(db, lavoro, q)
    di = [(chi, p["materiali"], gradi[p["id"]]) for p in q.pezzi if (chi := chi_riesce.get(p["id"])) is not None]
    if chi_riesce:
        di.append((di_chi(db, lavoro), q.progetto["materiali"], None))
    portano = MT.di(db, {m["oggetto_id"] for _, mm, _ in di for m in mm})
    for chi, mm, grado in di:
        insieme = {m["oggetto_id"] for m in mm}
        for m in mm:
            righe = portano.get(m["oggetto_id"], [])
            viste = {r["id"] for r in MT.scattano(righe, insieme, grado) if r["solo_se"] and r["cosa"] != MT.EFFETTO}
            prima, nuove = CO.impara_materiale(db, chi, m["oggetto_id"], a_parte=viste, lavoro=lavoro)
            legge = [r["testo"] for r in righe if r["id"] in nuove or (prima and not r["a_parte"])]
            if legge:
                note.append(f"{chi.name} ora sa che cosa porta «{m['nome']}»: {', '.join(legge)}.")


def _scelte(prop: dict, scelte: list[dict] | None, scala: list[dict]) -> tuple[list[dict], list[dict]]:
    """La proposta con ciò che il Master ha cambiato ({pezzo_id, riuscito?, rotto?, qualita_id?, potenza?, difetto_id?}):
    (le promesse mantenute, i pezzi rotti)."""
    per = {r["pezzo_id"]: dict(r) for r in prop["pezzi"]}
    for s in scelte or []:
        r = per.get(s["pezzo_id"])
        if r is None:
            raise LavoroNonValido("Questo pezzo non è nel progetto: non trovato.")
        r.update({k: v for k, v in s.items() if k != "pezzo_id"})
        if "difetto_id" in s:
            r["difetto"] = s["difetto_id"] is not None
        if s.get("riuscito") and "rotto" not in s:
            r["rotto"] = False
        if s.get("rotto"):
            r["riuscito"] = False
    buone = [r for r in per.values() if r["riuscito"]]
    for r in buone:
        if r["qualita_id"] is None:
            raise LavoroNonValido(f"«{r['nome']}»: scegli la qualità.")
        if r["difetto"] and QU.si_rompe(scala, r["qualita_id"]):
            nome = next((x["nome"] for x in scala if x["id"] == r["qualita_id"]), "")
            raise LavoroNonValido(f"«{r['nome']}»: {nome} con un difetto si rompe (D687). Segnalo rotto, o togli il difetto.")
        if r["difetto"] and r["difetto_id"] is None:
            raise LavoroNonValido(f"«{r['nome']}» è uscito con un difetto: scegli quale (D647).")
    return buone, [r for r in per.values() if r["rotto"]]


def concludi(db: Session, lavoro: Lavoro, *, nome: str | None = None, descrizione: str | None = None,
             rarita_id=_MANCA, valore=_MANCA, pezzi: list[dict] | None = None,
             togli_difetti: list[int] | None = None, influssi: list[int] | None = None, utente: int | None = None, note: list[str] | None = None) -> int | None:
    """**Il Master conferma, e l'opera nasce** (D664, D682). Ritorna l'id dell'oggetto; vuoto se un pezzo
    rotto si porta via l'oggetto che si rielaborava (D687). I numeri si scrivono adesso e restano
    (D263). `pezzi` = ciò che il Master cambia della proposta; `togli_difetti` = i difetti dell'oggetto di prima che questo
    lavoro ha tolto (D647); `influssi` = le passive degli influssi che valgono (D723), vuoto = quelli riusciti."""
    _aperto(lavoro, DA_CONFERMARE)
    if influssi is not None and not INF.scegli(db, lavoro, influssi):
        raise LavoroNonValido("Questo influsso non c'è in questo lavoro: non trovato.")
    note = [] if note is None else note
    q = _quadro(db, lavoro)
    if lavoro.rielabora:
        _copia(db, lavoro)
    righe, rotti = _scelte(proposta(db, lavoro, q), pezzi, QU.definizioni(db))
    if q.smonta:
        punti = {p: t.punti for p, tt in _tentativi(db, lavoro).items() if (t := _attuale(tt)) is not None}
        _insegna(db, lavoro, q, righe, note, cresce=False)
        _smonta(db, lavoro, q, [punti.get(r["pezzo_id"], 0) for r in righe], utente, note)
        return None
    if rotti and lavoro.rielabora:
        _rompi(db, lavoro, utente)
        return None
    if q.raccoglie:
        punti = {p: t.punti for p, tt in _tentativi(db, lavoro).items() if (t := _attuale(tt)) is not None}
        _raccoglie(db, lavoro, q, _trovati(q, [punti.get(r["pezzo_id"], 0) for r in righe]), utente, note)
        _insegna(db, lavoro, q, righe, note)
        return q.base.voce_id
    if q.ripara and not any(r["difetto"] for r in righe) and not togli_difetti and rarita_id is _MANCA \
            and valore in (_MANCA, None) and nome is None and descrizione is None:
        _aggiusta(db, lavoro, q, righe, note)
        _insegna(db, lavoro, q, righe, note)
        return _copia(db, lavoro).oggetto_id
    prima = _gia_promesse(db, lavoro, togli_difetti)
    if rarita_id is _MANCA:
        tolti = sum(x["difetto"] for x in _gia_promesse(db, lavoro)) - sum(x["difetto"] for x in prima)
        rarita_id = _rarita(q, prima, righe, tolti)
    oid = _nasce(db, lavoro, q, righe, prima, rarita_id=rarita_id, valore=valore, nome=nome, descrizione=descrizione,
                 utente=utente, note=note)
    _insegna(db, lavoro, q, righe, note)
    return oid


def _insegna(db: Session, lavoro: Lavoro, q: _Quadro, righe: list[dict], note: list[str], *, cresce: bool = True) -> None:
    """**Che cosa resta a chi ha lavorato** (D666, D670, D688): la ricetta di ogni pezzo riuscito a mano, il preset del progetto, e
    al grado I l'abilità di un pezzo riuscito a chi non la aveva."""
    tent = _tentativi(db, lavoro)
    tirati, sforzi, nuove = _tirati(db, tent), _sforzi(db, lavoro, q), set()
    _legge_i_materiali(db, lavoro, q, {r["pezzo_id"]: chi_fa(db, lavoro, _attuale(tent.get(r["pezzo_id"]))) for r in righe}, note)
    for r in righe:
        t = _attuale(tent.get(r["pezzo_id"]))
        if t is None or t.id not in tirati:
            continue
        chi, p = chi_fa(db, lavoro, t), q.pezzo(r["pezzo_id"])
        k = CO.del_pezzo(db, chi, p["id"])
        if k is None or k.rarita_id is None:  # mai riuscita prima con le sue mani
            nuove.add((chi.portatore_id, p["id"]))
        CO.impara_pezzo(db, chi, p["id"], rarita_id=C.rarita_del_gradino(q.g + 1e-9)["id"], lavoro=lavoro)
        _pratica(db, chi, p, note)
        if PA.grado_proprio(db, chi, p["abilita_id"]) == 0:
            try:
                PA.dai(db, chi, p["abilita_id"])
                note.append(f"{chi.name} ha imparato «{p['abilita_nome']}», al grado I.")
            except PA.IstanzaNonValida as ex:
                note.append(f"{chi.name} non impara «{p['abilita_nome']}»: {ex}")
    if q.prova:
        _versione_trovata(db, lavoro, q, righe, note)
    else:
        CO.impara_progetto(db, di_chi(db, lavoro), lavoro.progetto_id, CO.PRESET, lavoro=lavoro)
    if cresce:
        _cresce(db, lavoro, sforzi, nuove, note)


def _versione_trovata(db: Session, lavoro: Lavoro, q: _Quadro, righe: list[dict], note: list[str]) -> None:
    """D671: ogni pezzo è uscito almeno alla qualità che la versione darà col bottone? Allora la ricetta è di chi ha lavorato."""
    chi, voluta = di_chi(db, lavoro), _qualita_del_bottone(db, q.progetto)
    if {r["pezzo_id"] for r in righe} == {p["id"] for p in q.pezzi} and all(VE.abbastanza(db, r["qualita_id"], voluta["id"]) for r in righe):
        CO.impara_progetto(db, chi, lavoro.progetto_id, CO.RICETTA, lavoro=lavoro)
        note.append(f"{chi.name} ha trovato una versione della ricetta: «{q.progetto['nome']}».")
    else:
        note.append(f"La versione non è riuscita: ogni pezzo doveva uscire almeno {voluta['nome']}. La ricetta di prima resta.")


def _sforzi(db: Session, lavoro: Lavoro, q: _Quadro) -> list[tuple[Portatore, dict, int, float]]:
    """[(chi, pezzo, passaggi, fatica)] di ogni tentativo fatto con le mani, riuscito o perso. La fatica è quella pagata a ogni
    passaggio (D713); uno di prima, che non la dice, conta con i mezzi e il grado di adesso."""
    fatti = {i: x for i, *x in db.execute(select(Passaggio.lavoro_pezzo_id, func.count(), func.count(Passaggio.fatica),
                                                 func.coalesce(func.sum(Passaggio.fatica), 0.0))
                            .join(LavoroPezzo, LavoroPezzo.id == Passaggio.lavoro_pezzo_id)
                            .where(LavoroPezzo.lavoro_id == lavoro.id).group_by(Passaggio.lavoro_pezzo_id))}
    out = []
    for pid, tt in _tentativi(db, lavoro).items():
        for t in (t for t in tt if t.id in fatti):
            chi, p = chi_fa(db, lavoro, t), q.pezzo(pid)
            volte, scritte, fatica = fatti[t.id]
            if volte > scritte:
                fatica += (volte - scritte) * _sforzo(db, chi, p, q, MZ.di(db, chi, p, q.luogo))[0]
            out.append((chi, p, volte, fatica))
    return out


def _cresce(db: Session, lavoro: Lavoro, sforzi: list[tuple[Portatore, dict, int, float]], nuove: set[tuple[int, int]],
            note: list[str] | None = None) -> None:
    """**Lavorando si impara** (D712, A17): quasi tutto la promessa, un poco il mestiere, secondo la fatica e quanto la promessa ha
    ancora da insegnare. Il programma propone i punti e il Master li dà (D66). Vale per i personaggi: un PNG lo cresce il Master."""
    per: dict[int, tuple[Character, dict[int, tuple[int, float]]]] = {}
    for chi, p, volte, fatica in sforzi:
        if not isinstance(chi, Character):
            continue
        promessa = _che_impara(db, chi, db.get(Pezzo, p["id"]).maestria_id)
        alla_promessa, al_mestiere = C.insegna(fatica, _resta(db, chi, p, promessa), (chi.portatore_id, p["id"]) in nuove)
        righe = per.setdefault(chi.portatore_id, (chi, {}))[1]
        for r, punti in ((promessa, alla_promessa), (_che_impara(db, chi, p["abilita_id"]), al_mestiere)):
            if r is not None:
                n, gia = righe.get(r.id, (0, 0.0))
                righe[r.id] = (n + volte, gia + punti)
    for chi, righe in per.values():
        if PP.dal_lavoro(db, chi, lavoro, righe) is not None and note is not None:
            note.append(f"Ciò che {chi.name} ha imparato è una richiesta da accettare.")


def _resta(db: Session, chi: Character, p: dict, promessa) -> float:
    """Quanta parte di quella promessa ha ancora da insegnargli. Ciò che il Master non ha ancora deciso conta come imparato: aspettare
    non insegna di più."""
    presto = int((promessa.pct + PP.in_attesa(db, chi).get(promessa.id, 0)) // 100) if promessa is not None else 0
    return studio.nuovo(grado_maestria(db, chi, p) + presto, AB.x_predefinito())


def _che_impara(db: Session, chi: Portatore, abilita_id: int | None):
    """L'istanza che riceve il progresso di quell'abilità; vuota se chi lavora non la ha ancora di suo."""
    if abilita_id is None or not PA.tenute(db, chi, abilita_id):
        return None
    return PA.istanza_in_apprendimento(db, chi, abilita_id, crea=False) or PA.tenute(db, chi, abilita_id)[-1]


def _pratica(db: Session, chi: Portatore, p: dict, note: list[str]) -> None:
    """D696: chi fa una promessa ne ha la maestria, al grado I. Da lì la alza il Master, come ogni abilità (D66)."""
    aid = MA.assicura(db, p["id"])
    if PA.tenute(db, chi, aid):
        return
    try:
        PA.dai(db, chi, aid)
    except PA.IstanzaNonValida as ex:
        note.append(f"{chi.name} non ha la maestria in «{p['nome']}»: {ex}")


def _crea_opera(db: Session, lavoro: Lavoro, q: _Quadro, righe: list[dict], *, rarita_id: int | None, autore, utente, note,
                valore=_MANCA, nome=None, descrizione=None, dati=(), punti=None) -> int:
    """L'opera nuova con i numeri dei pezzi riusciti; nessuna copia nasce qui."""
    campi, stat, abil, uso = _numeri_dell_opera(db, lavoro, q, righe, rarita_id, valore)
    _piu(stat, punti)
    o = opere.crea(db, q.base.voce_id, nome or q.progetto["origine_nome"] or q.progetto["nome"], promesse=_promesse(q, righe), descrizione=descrizione,
                   campi=campi, fatta_da=autore, creata_da=utente, note=note, lavoro=lavoro)
    _aggiungi(db, o, stat, [*abil, *dati], uso, utente, note)
    MT.passa(db, o, _portano(db, lavoro, q, [r["pezzo_id"] for r in righe]))
    return o.voce_id


def _piu(stat: dict[int, float], punti: dict[int, float] | None) -> None:
    for s, v in (punti or {}).items():
        stat[s] = stat.get(s, 0) + v


def _promesse(q: _Quadro, righe: list[dict]) -> list[dict]:
    per = {x["id"]: x for x in q.pezzi}
    return [{"promessa": r["nome"], "qualita_id": r["qualita_id"], "potenza": r["potenza"],
             "difetto_id": r["difetto_id"] if r["difetto"] else None}
            for r in righe if per[r["pezzo_id"]]["effetti"] or r["difetto"]]


def _leva(db: Session, ist: OggettoIstanza, q: _Quadro, righe: list[dict], note: list[str]) -> None:
    """D716: gli status che i pezzi riusciti tolgono dalla copia."""
    fatti = {r["pezzo_id"] for r in righe}
    via = oggetti.da_togliere(db, ist.id, PZ.che_toglie(p for p in q.pezzi if p["id"] in fatti))
    for i in [r.id for r in via]:
        oggetti.togli_status(db, i, note=note)


def _aggiusta(db: Session, lavoro: Lavoro, q: _Quadro, righe: list[dict], note: list[str]) -> None:
    """**Riparare** (D716): la copia resta lo stesso oggetto, senza ciò che i pezzi riusciti tolgono. Il lavoro è concluso."""
    ist = _copia(db, lavoro)
    if ist.quantita > 1:  # di una pila se ne aggiusta una: è quella che ha addosso l'usura
        raise LavoroNonValido("Si aggiusta una copia sola: separala dalle altre.")
    _leva(db, ist, q, righe, note)
    lavoro.stato = CONCLUSO
    db.flush()


def _nasce(db: Session, lavoro: Lavoro, q: _Quadro, righe: list[dict], prima: list[dict], *, rarita_id: int | None, valore=_MANCA,
           nome: str | None = None, descrizione: str | None = None, utente: int | None, note: list[str]) -> int:
    """L'opera con i numeri dei pezzi riusciti, o la copia rielaborata; il lavoro è concluso. Ritorna l'id dell'oggetto."""
    p, chi = PT.corpo(di_chi(db, lavoro)), di_chi(db, lavoro)
    dati = _doni(db, lavoro, q, [r["pezzo_id"] for r in righe])
    punti, portate = INF.nell_opera(db, lavoro) if righe else ({}, [])  # D723: se niente riesce, non c'è dove entrare
    dati += portate
    totale = costo(db, lavoro)
    with registro.all_ora(db, _ora(db, chi)):
        if not lavoro.rielabora:
            oid = _crea_opera(db, lavoro, q, righe, rarita_id=rarita_id, valore=valore, nome=nome, descrizione=descrizione,
                              autore=chi, utente=utente, note=note, dati=dati, punti=punti)
            uno = None if totale is None else Fraction(totale) / q.progetto["quanti"]
            oggetti.dai(db, p, oid, q.progetto["quanti"], note=note, causa=_causa(lavoro, utente, uno))
        else:
            campi, stat, abil, uso = _numeri_dell_opera(db, lavoro, q, righe, rarita_id, valore)
            _piu(stat, punti)
            portati = _portano(db, lavoro, q, [r["pezzo_id"] for r in righe])

            def entra_nell_opera(o: Oggetto) -> None:
                _aggiungi(db, o, stat, [*abil, *dati], uso, utente, note)
                MT.passa(db, o, portati)
            ist = _copia(db, lavoro)
            era = _costo_di(db, p, ist.oggetto_id, 1)
            uno = None if era is None or totale is None else era + Fraction(totale)
            ist = opere.rielabora(db, ist.id, nome=nome, descrizione=descrizione, campi=campi, fatta_da=chi,
                                  promesse=[{k: x[k] for k in _PROMESSA} for x in prima] + _promesse(q, righe),
                                  creata_da=utente, note=note, lavoro=lavoro,
                                  causa=_causa(lavoro, utente, era),
                                  entra=_causa(lavoro, utente, uno),
                                  prima=entra_nell_opera)
            lavoro.istanza_id, oid = ist.id, ist.oggetto_id
            _leva(db, ist, q, righe, note)
    lavoro.stato = CONCLUSO
    db.flush()
    return oid


_PROMESSA = ("promessa", "qualita_id", "potenza", "difetto_id")


def _gia_promesse(db: Session, lavoro: Lavoro, togli=None) -> list[dict]:
    """Le promesse della copia che si rielabora, senza i difetti che questo lavoro toglie; vuoto se si crea."""
    ist = db.get(OggettoIstanza, lavoro.istanza_id) if lavoro.rielabora and lavoro.istanza_id is not None else None
    if ist is None:
        return []
    out = [{k: getattr(x, k) for k in _PROMESSA}
           for x in db.scalars(select(OperaPezzo).where(OperaPezzo.opera_id == ist.oggetto_id)
                               .order_by(OperaPezzo.ordine, OperaPezzo.id))]
    for x in out:
        x["difetto_id"] = None if x["difetto_id"] in (togli or ()) else x["difetto_id"]
        x["difetto"] = x["difetto_id"] is not None
    return out


def _aggiungi(db: Session, o: Oggetto, stat: dict[int, float], abil: list[int], uso: float | None, utente: int | None,
              note: list[str]) -> None:
    """Le statistiche e le abilità dei pezzi, oltre a quelle dell'oggetto di partenza (D684), e quanto fa il suo uso (D694)."""
    vale = oggetti.INDOSSATO if oggetti.alternative_di(db, [o.voce_id]).get(o.voce_id) else oggetti.POSSEDUTO
    extra: dict[str, Any] = {}
    if stat:
        righe = [{k: r[k] for k in ("statistica_id", "valore", "vincolata", "vale_se")} for r in SF.di_fonte(db, o.voce_id)]
        for s, v in stat.items():
            r = next((r for r in righe if r["statistica_id"] == s), None)
            if r is not None:
                r["valore"] = round(r["valore"] + v, 1)
            elif v:
                righe.append({"statistica_id": s, "valore": v, "vincolata": True, "vale_se": vale})
        extra["statistiche"] = [r for r in righe if r["valore"]]  # un materiale può azzerarne una
    if abil:
        righe = [{"id": r["id"], **{k: r[k] for k in oggetti.CAMPI_CONCESSIONE}}
                 for r in concessioni.di_fonti(db, [o.voce_id]).get(o.voce_id, [])]
        ci_sono = {r["oggetto_id"] for r in righe}
        righe += [{"oggetto_id": a, "vincolata": True, "parametri": None, "limite_consegne": None, "vale_se": vale}
                  for a in dict.fromkeys(abil) if a not in ci_sono]
        extra["concessioni_"] = righe
    if uso is not None:
        extra["uso"] = {**oggetti.uso_di(o), "valore": uso}
    if extra:
        note += oggetti.comportamenti(db, o.voce_id, creata_da=utente, **extra)


# ---------------------------------------------------------------- lettura

def _chi(p: Portatore) -> dict:
    return {"tipo": PT.tipo_di(p), "id": p.id, "nome": p.name}


def riuscita(db: Session, chi: Portatore, p: dict, d: float) -> float:
    """Con quale possibilità chi lavora porta un pezzo di difficoltà `d` alla qualità di base senza mai perderlo (A26)."""
    scala = QU.definizioni(db)
    base = QU.di_base(scala)
    m, propria, _ = _maestria(db, chi, p)
    return C.a_mano(m, propria, d, (base["punti_minimi"] if base else None) or 1, QU.fondo(scala))[0]


def _prova(db: Session, q: _Quadro, p: dict, chi: Portatore, giorno: dict) -> dict:
    """Che cosa aspettarsi dal prossimo passaggio: fra quanto e quanto esce il risultato e quanto spesso riesce."""
    (m, propria, _), d = _maestria(db, chi, p), _difficolta(db, q, p, chi)
    sotto, sopra = C.dado(propria)
    z = MZ.di(db, chi, p, q.luogo)
    costa, passo = _sforzo(db, chi, p, q, z)
    malus = max(0.0, giorno["fatica"] + costa - giorno["regge"]) * z.malus
    da, a = C.fisso(m) + sotto, C.fisso(m) + sopra

    def riesce(meno: float) -> int:
        return round(100 * max(0.0, min(1.0, (a - meno - d) / (a - da)))) if a > da else 100 * (da - meno >= d)
    return {"difficolta": round(d, 1), "da": round(da, 1), "a": round(a, 1), "riesce": riesce(0), "fatica": round(costa, 2),
            "secondi": C.secondi(costa * passo, giorno["regge"]), "stanco": malus > 0, "malus": round(malus, 1),
            "riesce_insistendo": riesce(malus)}


def stima(db: Session, q: _Quadro, chi: dict, letti: dict[int, set[int]], si_cambia: bool = False,
          gradi: dict[int, int | None] | None = None) -> dict:
    """**L'ambizione** (D708): dove si arriverebbe con quelle promesse, a qualità di base, e quante volte ci si riesce. È la lettura
    di chi lavora (`letti`, di `conoscenza.righe_a_parte`: ciò che di un materiale non sa ancora non si dice, D724): `incognite` = i materiali di cui non sa ancora che cosa portano, detti tutti allo stesso modo, che portino
    qualcosa o no. `si_cambia` = la forza di una promessa si può ancora abbassare. Una promessa a cui manca l'abilità o la statistica
    non si conta."""
    righe, tutte = [], 1.0
    for p in q.pezzi:
        fa, manca = chi[p["id"]], p["abilita_id"] is None or p["statistica_id"] is None
        x = {"pezzo_id": p["id"], "nome": p["nome"], "manca": manca, "forza": None, "massima": None, "tetto": q.tetti.get(p["id"]),
             "si_abbassa": not manca and _dalla_potenza(p), "rende": None, "difficolta": None, "riesce": None}
        if not manca:
            d = _difficolta(db, q, p, fa)
            ok = 1.0 if not q.si_tira and pronto(db, fa, p, q.progetto.get("id")) else riuscita(db, fa, p, d)
            tutte *= ok
            z = MZ.di(db, fa, p, q.luogo)
            x.update(forza=_forza(db, fa, p, q), massima=_potenza(db, fa, p, None, z),
                     rende=_potenza(db, fa, p, {"moltiplicatore": 1.0}, z, q.tetti.get(p["id"])),
                     difficolta=round(d, 1), riesce=round(100 * ok))
        righe.append(x)
    rid = _rarita(q, q.prima, [{"potenza": x["rende"], "difetto": False} for x in righe])
    materiali = [*q.progetto["materiali"], *(m for p in q.pezzi for m in p["materiali"])]
    porta = MT.usati(db, _gruppi(q, {p["id"] for p in q.pezzi}, gradi or _gradi_di(db, q, chi)), q.progetto["quanti"], letti)
    return {"semplice": q.raccoglie or q.ripara or q.smonta, "rarita_id": rid, "rarita": next((r["nome"] for r in C.scala() if r["id"] == rid), None),
            "forza": round(sum(r["potenza"] or 0 for r in q.prima) + sum(x["rende"] or 0 for x in righe), 1),
            "riesce": None if any(x["manca"] for x in righe) else round(100 * tutte), "promesse": righe, "si_cambia": si_cambia,
            "materiali": [{**u, "righe": [r["testo"] for r in u["righe"]]} for u in porta],
            "incognite": list(dict.fromkeys(m["nome"] for m in materiali if m["oggetto_id"] not in letti))}


def stima_di(db: Session, chi: Portatore, *, pezzi: list[dict], oggetto_id: int | None, requisiti: dict[int, float],
             livello: int | None, materiali: list[dict], quanti: int) -> dict:
    """La stima di una combinazione che non è ancora un progetto (D708): `pezzi` come li manda `pezzi.pezzi`, con un `id` che li
    distingue e in `noto` quello del catalogo, vuoto se la promessa è nuova: di quella nota conta anche la maestria."""
    noti = {p["id"]: db.get(Pezzo, p["noto"]) for p in pezzi if p.get("noto") is not None}
    pezzi = [{**p, "maestria_id": noti[p["id"]].maestria_id if noti.get(p["id"]) is not None else None} for p in pezzi]
    base = db.get(Oggetto, oggetto_id) if oggetto_id is not None else None
    prima = requisiti or (PZ.requisiti_di(db, base.voce_id) if base is not None else {})
    q = _Quadro({"oggetto_id": oggetto_id, "requisiti": requisiti, "livello_richiesto": livello, "materiali": materiali, "quanti": quanti}, pezzi, base, prima,
                PZ.requisiti_dopo(prima, (e for p in pezzi for e in p["effetti"])),
                livello or (base.livello_richiesto if base is not None else None))
    fa = {p["id"]: chi for p in pezzi}
    return stima(db, _stimato(db, q, fa), fa, CO.righe_a_parte(db, chi))


def imposta_forza(db: Session, lavoro: Lavoro, pezzo_id: int, forza: float | None) -> None:
    """**Quanta forza dare a una promessa** (D708): meno forza, meno rischio e meno frutto. Vuota = tutta quella che chi lavora sa
    dare. Si decide prima di cominciare il primo pezzo: dopo, la difficoltà di ciò che è già fatto non si può più cambiare."""
    _aperto(lavoro)
    p = _quadro(db, lavoro).pezzo(pezzo_id)
    if _tentativi(db, lavoro):
        raise LavoroNonValido("Il lavoro è già cominciato: quanta forza dare si decide prima del primo pezzo.")
    if not _dalla_potenza(p):
        raise LavoroNonValido(f"«{p['nome']}» ha i numeri già scritti: la sua forza non dipende da chi lavora.")
    r = db.get(LavoroForza, (lavoro.id, pezzo_id))
    if forza is None:
        if r is not None:
            db.delete(r)
    elif r is not None:
        r.forza = forza
    else:
        db.add(LavoroForza(lavoro_id=lavoro.id, pezzo_id=pezzo_id, forza=forza))
    db.flush()


def _dove(db: Session, lavoro: Lavoro, di: Portatore, master: bool) -> dict | None:
    """Dove si lavora: al giocatore il nome arriva solo se chi lavora conosce il luogo (D595)."""
    if (p := db.get(Possedimento, lavoro.possedimento_id) if lavoro.possedimento_id is not None else None) is None:
        return None
    return {"id": p.id, "nome": p.nome if master else mappa.noti(db, PT.corpo(di)).get(p.id, png_nomi.SEGNAPOSTO)}


def luoghi(db: Session, chi: Portatore, *, master: bool) -> list[dict]:
    """I luoghi in cui può dire di lavorare: per il Master tutti, per chi gioca quelli che il suo personaggio conosce.
    `produce` = ciò che ci si può raccogliere, fra le cose che sa raccogliere (D716)."""
    noti = dict(db.execute(select(Possedimento.id, Possedimento.nome)).tuples().all()) if master else mappa.noti(db, PT.corpo(chi))
    cerca = {r["oggetto_id"] for r in raccolte(db, chi, ricette=False)}
    prodotti = prezzi.prodotti(db, db.scalars(select(Possedimento).where(Possedimento.id.in_(noti)))) if cerca else {}
    return [{"id": i, "nome": n, "produce": [o for o in prodotti.get(i, []) if o in cerca]} for i, n in sorted(noti.items(), key=lambda x: x[1].lower())]


def leggi(db: Session, lavoro: Lavoro, *, master: bool, padrone: bool = False) -> dict:
    """Un lavoro per intero. Al giocatore non arrivano i tiri del difetto né la proposta: l'avviso dice che si rischia un
    difetto, non quale (D663). `padrone` = decide per chi ha aperto il lavoro: vede le paghe e le può dare (D720)."""
    q, tent = _quadro(db, lavoro), _tentativi(db, lavoro)
    di, scala = di_chi(db, lavoro), QU.definizioni(db)
    aperto = lavoro.stato == IN_CORSO
    fatti: dict[int, list[Passaggio]] = {}
    ids = [t.id for tt in tent.values() for t in tt]
    for x in db.scalars(select(Passaggio).where(Passaggio.lavoro_pezzo_id.in_(ids)).order_by(Passaggio.id)):
        fatti.setdefault(x.lavoro_pezzo_id, []).append(x)
    provati = _provati(db, tent)
    giorni: dict[int, dict] = {}

    def giorno(chi) -> dict:
        if chi.portatore_id not in giorni:
            giorni[chi.portatore_id] = giornata(db, chi)
        return giorni[chi.portatore_id]

    righe = []
    for p in q.pezzi:
        tt = tent.get(p["id"], [])
        t = _attuale(tt)
        chi = chi_fa(db, lavoro, t)
        qual = QU.dei_punti(scala, t.punti) if t is not None and t.id in provati else None
        messo = t is not None and t.id in provati and t.id not in fatti
        righe.append({
            "pezzo_id": p["id"], "nome": p["nome"], "descrizione": p["descrizione"], "abilita": p["abilita_nome"],
            "statistica": p["statistica_nome"], "ausiliarie": [a["nome"] for a in p["ausiliarie"]],
            "effetti": [e["testo"] for e in p["effetti"]], "materiali": _da_avere(db, PT.corpo(di), p["materiali"]) if aperto else [{**m, "ha": 0, "opere": []} for m in p["materiali"]],
            "chi": _chi(chi), "persi": sum(1 for x in tt if x.stato == "perso"),
            "cominciato": t is not None, "punti": t.punti if t is not None else 0,
            "sotto_zero": t is not None and t.sotto_zero, "stop": t.stop if t is not None else None,
            "qualita": qual["nome"] if qual is not None else None,
            "pronto": messo or (aperto and t is None and not q.si_tira and pronto(db, chi, p, lavoro.progetto_id)),
            "maestria": grado_maestria(db, chi, p),
            "prova": _prova(db, q, p, chi, giorno(chi)) if aperto and not messo else None,
            "passaggi": [{"id": x.id, "tentativo": y.tentativo, "risultato": round(x.risultato, 1),
                          "difficolta": round(x.difficolta, 1), "malus": round(x.malus, 1), "punti": x.punti,
                          "critico": x.critico, "secondi": x.secondi} for y in tt for x in fatti.get(y.id, [])]})
    opera = db.scalar(select(Opera.oggetto_id).where(Opera.lavoro_id == lavoro.id).order_by(Opera.oggetto_id.desc()))
    if opera is None and lavoro.stato == CONCLUSO:  # con la ricetta esce una copia di un oggetto che c'era già
        opera = db.scalar(select(Movimento.oggetto_id).where(Movimento.lavoro_id == lavoro.id, Movimento.causa == "lavoro",
                                                             Movimento.a_portatore_id.is_not(None)).order_by(Movimento.id.desc()))
    if opera is None and lavoro.stato == CONCLUSO and lavoro.rielabora and q.base is not None:  # aggiustata: è lo stesso oggetto
        opera = q.base.voce_id
    if q.smonta:
        opera = None
    usciti = q.progetto["quanti"]
    if q.raccoglie and lavoro.stato == CONCLUSO:  # quanti ne ha trovati davvero (D716)
        usciti = int(db.scalar(select(func.coalesce(func.sum(Movimento.quantita), 0)).where(
            Movimento.lavoro_id == lavoro.id, Movimento.causa == "lavoro", Movimento.a_portatore_id.is_not(None))))
    out = {"id": lavoro.id, "ripara": q.ripara, "raccoglie": q.raccoglie, "smonta": q.smonta, "tornano": _tornati(db, lavoro, q, tent) if q.smonta else [],
           "versione": VE.testo(q.versione) or None, "qualita_versione": _qualita_del_bottone(db, q.progetto)["nome"] if q.prova and aperto else None,
           "rotta": q.rotta, "stato": lavoro.stato, "progetto_id": lavoro.progetto_id, "nome": q.progetto["nome"],
           "descrizione": q.progetto["descrizione"], "chi": _chi(di), "rielabora": bool(lavoro.rielabora),
           "bottone": bool(lavoro.bottone), "istanza_id": lavoro.istanza_id, "luogo": _dove(db, lavoro, di, master), "base": q.base.voce.nome if q.base is not None else None,
           "stima": stima(db, q, {p["id"]: chi_fa(db, lavoro, _attuale(tent.get(p["id"]))) for p in q.pezzi},
                          CO.righe_a_parte(db, di), si_cambia=not tent) if aperto else None,
           "quanti": usciti, "inizio_ora": lavoro.inizio_ora, "fine_ora": lavoro.fine_ora,
           "giornata": giorno(di) if aperto else None, "materiali": q.progetto["materiali"], "pezzi": righe,
           "opera_id": opera, "opera_nome": db.get(Voce, opera).nome if opera is not None else None, "proposta": None,
           "difetti_di_prima": [], "pagato": None, "costo": None, "pagamenti": [], "aiutanti": None}
    if master or padrone:
        paghe = [(s, PT.entita(db, s.controparte_portatore_id) if s.controparte_portatore_id is not None else None) for s in pagamenti(db, lavoro)]
        out.update(pagato=_pagato(db, lavoro), pagamenti=[{"scambio_id": s.id, "a": _chi(a) if a is not None else None, "quanto": s.prezzo} for s, a in paghe])
        if lavoro.stato in (IN_CORSO, DA_CONFERMARE):
            out["aiutanti"] = [_chi(p) for p in aiutanti(db, lavoro)]
    if master:
        out["costo"] = costo(db, lavoro)
        if lavoro.stato in (IN_CORSO, DA_CONFERMARE):
            out["proposta"] = proposta(db, lavoro, q)
        if lavoro.stato == DA_CONFERMARE:
            out["difetti_di_prima"] = [{"id": x["difetto_id"], "nome": db.get(Voce, x["difetto_id"]).nome}
                                       for x in _gia_promesse(db, lavoro) if x["difetto"]]
    return out


def _tornati(db: Session, lavoro: Lavoro, q: _Quadro, tent: dict[int, list[LavoroPezzo]]) -> list[dict]:
    """I materiali che tornano smontando: quelli tornati, o quelli che tornerebbero adesso."""
    if lavoro.stato != CONCLUSO:
        return _tornano(db, q, [t.punti for p in q.pezzi if (t := _attuale(tent.get(p["id"]))) is not None])
    righe = db.execute(select(Movimento.oggetto_id, func.sum(Movimento.quantita)).where(
        Movimento.lavoro_id == lavoro.id, Movimento.causa == "lavoro", Movimento.a_portatore_id.is_not(None)).group_by(Movimento.oggetto_id)).all()
    nomi = PZ._nomi(db, [i for i, _ in righe])
    return [{"oggetto_id": i, "nome": nomi[i], "quantita": int(n)} for i, n in righe]


def elenco(db: Session, portatori_ids: set[int] | None = None) -> list[Lavoro]:
    """I lavori, dal più recente; con `portatori_ids`, quelli che quei portatori hanno aperto o in cui fanno un pezzo."""
    q = select(Lavoro).order_by(Lavoro.id.desc())
    if portatori_ids is not None:
        in_parte = select(LavoroPezzo.lavoro_id).where(LavoroPezzo.portatore_id.in_(portatori_ids))
        q = q.where(Lavoro.portatore_id.in_(portatori_ids) | Lavoro.id.in_(in_parte))
    return list(db.scalars(q))


def da_confermare(db: Session) -> int:
    """Quanti lavori finiti aspettano la conferma del Master (D664)."""
    return db.scalar(select(func.count()).select_from(Lavoro).where(Lavoro.stato == DA_CONFERMARE)) or 0


def breve(db: Session, lavoro: Lavoro) -> dict:
    return {"id": lavoro.id, "stato": lavoro.stato, "nome": db.get(Voce, lavoro.progetto_id).nome,
            "chi": _chi(di_chi(db, lavoro)), "rielabora": bool(lavoro.rielabora), "bottone": bool(lavoro.bottone),
            "inizio_ora": lavoro.inizio_ora,
            "fine_ora": lavoro.fine_ora}
