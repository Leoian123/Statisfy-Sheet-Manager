"""L'uso delle abilità (passo 7c della migrazione a entità, docs/migrazione/SCHEMA.md §4.7, §4.7b e §7; D2, D10,
D30, D59).

È il solo modulo che scrive `uso_abilita`, `uso_nodo` e `roll_nodo`.

- **Si usa solo ciò che viene dal catalogo (D59)**: `per_motore` prepara per il motore di combattimento le abilità
  che un personaggio conosce (`pg_abilita`), con la meccanica effettiva (base più varianti). L'abilità concessa da
  una specializzazione è un'abilità sua come le altre (D112): arriva al motore con la sua istanza. Le abilità scritte
  sulle schede non passano di qui: non si usano più.
- **Il paradigma (D10)**: quando usa un'abilità il giocatore sceglie con quale nodo dell'albero la esegue. Più nodi
  dello stesso albero si combinano solo se ciascuno è padroneggiato, e i gradi si sommano. Lo verifica `paradigma`,
  l'unico punto che lo fa, con le letture del grado di app/pg_abilita.py.
  - **Sostituibilità (D64)**: dove serve un nodo valgono quel nodo e ogni suo discendente, non il contrario. Una
    **skill** si esegue con lei stessa (predefinito) o con una sua specializzazione, non con la disciplina madre.
  - Un **incantesimo** si esegue, per ogni sua sfera, con un nodo dell'albero della conoscenza di quella sfera
    (`abilita.sfera_id`, D3: mai per nome): la radice se il giocatore non sceglie. Chi non conosce la sfera lancia
    lo stesso (D30), con grado 0 in quella sfera.
  - Un **miracolo** e le abilità dei titoli non hanno un albero: il nodo è l'istanza stessa.
  - **Che cosa decide il nodo scelto (D64, D84)**: il grado usato (quello dell'abilità del nodo: il suo nodo
    padroneggiato, D100), che cosa è **in uso** e dove l'uso si registra (`registra`: solo sui nodi scelti; gli
    antenati non ricevono storico).
  - **Che cosa è in uso (D84, D112)**: l'abilità usata, i nodi scelti e **tutti i loro antenati**, lungo ogni linea
    (D99: una sintesi discende da entrambi i genitori, e un antenato comune conta una volta). È `attivi`, per id di
    definizione. Un'abilità passiva con una condizione d'uso («usando Spada o un suo discendente») vale in
    quell'azione se l'abilità che indica è fra quelle: lo decide `calcolo.condizione_vera`, per la scheda
    (`modificatori.del_portatore`) e per il motore (`engine.vale`). Qui non si decide quali abilità passive valgono.
  - **Un percorso fuso si usa come il suo nodo (D100)**: chi indica l'id di un percorso (una schermata rimasta
    indietro) usa il nodo. Lo storico di un nodo comprende quello dei suoi percorsi.
  - **Il grado nella sfera (D63)**: il grado del paradigma di ogni sfera va al motore (`sfere`), dove lo legge solo
    la formula che lo cita.
- **L'overcast (D30, D391)** si calcola qui, al lancio: il livello di lancio dell'incantesimo è **il livello
  richiesto** dall'effetto, e il mago lancia sempre con il grado pieno che ha in ogni sfera (il paradigma). Se il
  grado di una sfera è sotto il richiesto c'è uno **scarto**: è l'overcast. È una conseguenza, non un permesso: non
  blocca nulla. Si registra con l'uso e il Master lo può togliere dopo (`correggi_overcast`: lo scarto di quell'uso
  vale 0). Vale allo stesso modo per gli incantesimi combinati: `COMBO_GRADE` non c'è più.
- **Il backlash (D391)**: `paradigma` prepara i pezzi che vengono dai dati (lo scarto della sfera peggiore, la sfera
  pura, la coppia peggiore: `backlash.pezzi`) e i numeri delle regole con lo status di ogni fascia; il motore li
  riceve con l'azione (`per_azione`), aggiunge i modificatori del rischio di chi lancia e tira una volta d100
  (`engine.backlash_al_lancio`). L'esito si registra con l'uso (`uso_abilita.backlash`); un uso registrato a mano,
  senza il motore, ha il calcolo senza il tiro. Il Master corregge «è avvenuto» (`correggi_backlash`).
- **Lo storico (D2)**: ogni uso è una riga di `uso_abilita` con i suoi nodi in `uso_nodo`, e l'istanza conta un uso
  in più. Ogni tiro con un bonus da un'abilità ha i suoi nodi in `roll_nodo`.
- **L'uso di un'abilità concessa si registra sull'istanza personale (D81)**: il livello concesso è della fonte e non
  raccoglie nulla. Al primo uso nasce l'istanza personale del personaggio, allo 0% (`pg_abilita.personale_di`), e da
  lì lo storico è suo. L'uso da solo non fa crescere nulla (D66): il progresso lo alza il Master su quell'istanza.
- **La ricarica è dell'abilità, non dell'istanza (D86)**: nel motore ricarica, usi, cariche e contatori hanno per
  chiave il riferimento alla definizione (`chiave_uso`), la stessa per tutte le istanze. Gli usi disponibili per
  ricarica li dice la funzione unica dei modificatori: `per_motore` passa al motore quelli delle abilità passive
  (`usi_ricarica.mods`), il motore aggiunge quelli degli status (app/ricariche.py tiene la riga).
"""
from __future__ import annotations

from typing import Any, Callable, Iterable, Mapping

from sqlalchemy import select
from sqlalchemy.orm import Session

from .portatore import Portatore
from . import abilita as AB
from . import backlash as BL
from . import calcolo, catalogo, concessioni, memo, rules, sessioni
from . import dati_comportamento as DC
from . import mech as MECH
from . import passive_status as PS
from . import modificatori as MOD
from . import pg_abilita as PA
from . import richieste_abilita as RA
from . import status as ST
from . import tipi_danno as TD
from .models import PgAbilita, Roll, RollNodo, StatusIstanza, UsoAbilita, UsoNodo, Voce

PREFISSO = "ist:"       # la chiave nel motore di un'abilità del catalogo: "ist:<id dell'istanza>"
MAX_ESITO = 2000
MAX_NODI = 12


class UsoNonValido(ValueError):
    pass


def chiave(istanza_id: int) -> str:
    return f"{PREFISSO}{int(istanza_id)}"


def istanza_di_chiave(testo) -> int | None:
    """L'id dell'istanza indicata dalla chiave di un'abilità nel motore; None se non è un'abilità del catalogo."""
    t = str(testo or "")
    return int(t[len(PREFISSO):]) if t.startswith(PREFISSO) and t[len(PREFISSO):].isdigit() else None


def chiave_uso(abilita_id: int) -> str:
    """La chiave con cui il motore conta ricarica, usi e cariche di un'abilità (D86; `engine.chiave_uso`): il
    riferimento alla definizione, lo stesso per tutte le istanze."""
    return TD.rif_voce(abilita_id)


def abilita_di_chiave(testo) -> int | None:
    """L'id dell'abilità indicata da una chiave d'uso del motore; None se non è un'abilità del catalogo."""
    return TD.voce_di(testo)


# ---------------------------------------------------------------- gli alberi e il paradigma (D10)

def _nodo(db: Session, r: PgAbilita, profondita: int = 0) -> dict:
    """Un nodo come si mostra: `grado` = quello con cui l'abilità si usa scegliendolo (D62: tutte le istanze di quella
    abilità), `grado_istanza` = quello di questa sola istanza; `istanze` e `istanza_n` distinguono più istanze del
    personaggio; `concessa` = è il livello concesso da una fonte (D81)."""
    a = AB.per_id(db, r.abilita_id)
    istanze, n = PA.posto(db, r)
    return {"id": r.id, "abilita_id": r.abilita_id, "nome": a.voce.nome, "parent_id": r.parent_id,
            "profondita": profondita, "grado": PA.grado_abilita(db, r), "grado_istanza": PA.grado_nodo(r),
            "istanze": istanze, "istanza_n": n, "x": PA.x_di(a), "concessa": r.concessione_id is not None,
            "padroneggiato": PA.padroneggiato(db, r), "grado_agito": PA.grado_agito_nodo(db, r)}


def _nodi_albero(db: Session, p: Portatore, radici: Iterable[PgAbilita]) -> list[dict]:
    """I nodi validi come si mostrano: ogni radice e sotto i suoi rami, ognuno con il suo grado e la padronanza.
    `radici` = le voci del nodo richiesto (D62, D100: il nodo padroneggiato e le istanze in apprendimento); i rami
    sono i suoi discendenti (D64), nati da qualunque percorso del nodo.
    **Più genitori (D99)**: vale anche una voce la cui definizione discende dal nodo richiesto per un genitore che
    non è quello sotto cui sta nell'albero (una sintesi sta sotto il primo genitore e vale anche dove è richiesto
    l'altro). Ogni voce compare una volta sola."""
    out: list[dict] = []
    visti: set[int] = set()
    radici = list(radici)

    def scendi(r: PgAbilita, profondita: int) -> None:
        if r.id in visti:
            return
        visti.add(r.id)
        out.append(_nodo(db, r, profondita))
        for f in PA.figli_del_nodo(db, r):
            scendi(f, profondita + 1)
    for radice in radici:
        scendi(radice, 0)
    if radici and AB.con_piu_genitori(db):
        sotto = AB.discendenti(db, radici[0].abilita_id)
        for x in PA._righe(db, p):
            if x.fuso_in_id is None and x.abilita_id in sotto:
                scendi(x, 1)
    return out


def alberi(db: Session, p: Portatore, r: PgAbilita) -> list[dict]:
    """Gli alberi fra i cui nodi si sceglie il paradigma per usare l'istanza `r` (D10), cioè **i nodi validi (D64)**:
    il nodo richiesto e ogni suo discendente, mai un suo antenato.
    [{sfera_id, sfera (codice, per mostrarla), radice_id (None = il personaggio non conosce quella sfera), nodi[…],
      predefinito[id…] (ciò che vale se il giocatore non sceglie), complessivo (grado complessivo dell'albero: solo
      un'informazione)}].
    Skill: lei stessa (predefinita, con le altre sue istanze) e i suoi rami; la skill da cui deriva non vale.
    Incantesimo: per ogni sfera, la conoscenza di quella sfera e le sue specializzazioni; predefinita la radice (se
    il personaggio la sta riapprendendo, l'istanza più recente: è quella che raccoglie lo storico, D62).
    Miracolo e abilità dei titoli: l'istanza da sola."""
    a = AB.per_id(db, r.abilita_id)
    if a.sfere:  # D526: un incantesimo, o un'altra abilità a cui il Master ha dato una sfera
        return alberi_sfere(db, p, [riga.sfera_id for riga in a.sfere])
    if a.sottotipo == "skill":
        radice = PA.radice_di(db, r)
        r = PA.nodo_di(db, r)
        return [{"sfera_id": None, "sfera": None, "radice_id": radice.id,
                 "nodi": _nodi_albero(db, p, [g for g in PA.gruppo(db, r) if g.fuso_in_id is None]),
                 "predefinito": [r.id], "complessivo": PA.grado_complessivo(db, radice)}]
    return [{"sfera_id": None, "sfera": None, "radice_id": r.id, "nodi": [_nodo(db, r)], "predefinito": [r.id],
             "complessivo": PA.grado_abilita(db, r)}]


def _attivi(db: Session, scelte: Iterable[int]) -> list[int]:
    """**Le definizioni in uso** (D84, D112): le abilità `scelte` (id delle definizioni: i nodi del paradigma e, se
    non è una skill, l'abilità usata) con **tutti i loro antenati**, ognuno una volta sola anche se ci si arriva da
    due genitori (D99). La catena dei genitori è quella di `abilita.catena` (D64)."""
    madri = AB.genitori(db)
    out: list[int] = []
    for sid in dict.fromkeys(scelte):
        out += [a for a in ST.catena_di(madri, sid) if a not in out]
    return out


def _antenati(db: Session, nodo_id: int, per_id: Mapping[int, dict]) -> list[dict]:
    """I nodi dell'albero (come li mostra `alberi`) da cui il nodo `nodo_id` discende nell'albero del personaggio, dal
    più vicino: si risale `parent_id`, e di ogni percorso vale il suo nodo (D100). Solo quelli dell'albero."""
    out: list[dict] = []
    x = PA.istanza(db, nodo_id)
    visti = {nodo_id}
    while x is not None and x.parent_id is not None:
        madre = PA.istanza(db, x.parent_id)
        if madre is None:
            break
        madre = PA.nodo_di(db, madre)
        if madre.id in visti:
            break
        visti.add(madre.id)
        if madre.id in per_id:
            out.append(per_id[madre.id])
        x = madre
    return out


def paradigma(db: Session, p: Portatore, r: PgAbilita, nodi: Iterable[int] | None = None,
              grado_lancio: int | None = None) -> dict:
    """**Il paradigma con cui l'istanza `r` viene usata** (D10), verificato. `nodi` = gli id dei nodi scelti dal
    giocatore; vuoto = quelli predefiniti. È l'unico punto che applica le regole di D10:
    - ogni nodo scelto è uno dei nodi validi dell'abilità (`alberi`: il nodo richiesto e i suoi discendenti, D64);
    - più abilità dello stesso albero (specializzazione e sotto-specializzazione) si combinano solo se ciascuna è
      padroneggiata (`pg_abilita.padroneggiato`); in quel caso i gradi si sommano. Due istanze della stessa abilità
      non sono una combinazione: il loro grado è già uno solo (D62) e si conta una volta;
    - un albero per cui non si è scelto nulla vale con il suo predefinito.
    Ritorna {nodi[id…] (tutti, da registrare), alberi[{sfera_id, sfera, nodi[id…], nomi[…], grado}],
    grado (il grado con cui l'abilità viene eseguita), efficacia, livello_lancio (D391: il livello richiesto),
    livello_costo e costo_fattore (D395: il Mana si paga sul grado, `rules.livello_del_costo`; il motore moltiplica
    il costo al lancio scritto per `costo_fattore`),
    overcast (uno scarto > 0 in una sfera), note[righe per il registro], backlash {pezzi, regole, rischio} (D391: ciò
    che il motore riceve per il backlash),
    sfere {id della sfera: grado del suo paradigma} (D63: lo legge solo la formula che lo cita),
    attivi[id di definizione…] (D84, D112: le abilità in uso con tutti i loro antenati. Un'abilità passiva con una
    condizione d'uso vale in questa azione se l'abilità che indica è fra queste)}.
    Un percorso fuso in un nodo (D100) vale come il suo nodo: `r` e i nodi scelti si leggono così.
    **Il grado usato**: per una skill, quello del paradigma del suo albero; per un incantesimo, un miracolo o
    un'abilità di un titolo, quello dell'abilità (`grado_abilita`, D62: due «Dardo Arcano» a X valgono 20): il
    paradigma delle sfere serve all'overcast (SCHEMA §7) e alle formule che lo citano (D63).
    **Il grado di una sfera con un suo nodo (D396)**: lanciando con un nodo che discende dalla conoscenza della sfera
    (la teoria magica nata al Grado X, D392) contano i suoi gradi più quelli degli antenati padroneggiati nell'albero
    del personaggio (la sfera madre a X, o XX se fusa, D100): una teoria fresca al Grado I vale 11, e non dà overcast
    a chi ha la sfera a X. Nessun nome: è la forma dell'albero (`_antenati`).
    **L'efficacia** è quella della definizione, se la indica; altrimenti il grado usato. Con lo scarto (un incantesimo
    sopra il grado del paradigma in una sua sfera) si ferma al grado più basso fra le sfere, minimo 1 (D391).
    Non concede e non vieta nulla in base al grado (D10): rifiuta solo un paradigma scritto male."""
    r = PA.nodo_di(db, r)
    a = AB.per_id(db, r.abilita_id)
    return _paradigma(db, alberi(db, p, r), nodi, nome=a.voce.nome, sottotipo=a.sottotipo,
                      livello=a.livello_lancio, efficacia=a.efficacia,
                      grado=lambda: PA.grado_abilita(db, r), rischio=(a.mech or {}).get("rischio"),
                      proprio=r.abilita_id, istanza_id=r.id,
                      grado_lancio=frazionamento(db, p, grado_lancio, a.sottotipo == "incantesimo"))


def alberi_sfere(db: Session, p: Portatore, sfere: Iterable[int]) -> list[dict]:
    """Gli alberi di un incantesimo, per ogni sfera indicata per id: la conoscenza di quella sfera e le sue
    specializzazioni (D3, D64), predefinita la radice. La stessa forma di `alberi`; la usa anche l'incantesimo
    improvvisato (D401), che non ha un'istanza."""
    out = []
    tipi = ST.tipi_danno(db)
    for sfera_id in sfere:
        conoscenza = AB.conoscenza_della_sfera(db, sfera_id)
        radici = PA.voci(db, p, conoscenza.voce_id) if conoscenza is not None and p is not None else []
        radice = radici[-1] if radici else None
        out.append({"sfera_id": sfera_id, "sfera": TD.nome(tipi, TD.rif_voce(sfera_id)),
                    "radice_id": radice.id if radice else None,
                    "nodi": _nodi_albero(db, p, radici),
                    "predefinito": [radice.id] if radice else [],
                    "complessivo": PA.grado_complessivo(db, radice) if radice else 0})
    return out


def paradigma_improvvisato(db: Session, p: Portatore, d: Mapping, nodi: Iterable[int] | None = None,
                           grado_lancio: int | None = None) -> dict:
    """**Il paradigma di un incantesimo improvvisato** (D401): le stesse regole di `paradigma` (D10, D30, D391, D395,
    D396) sulle sfere della definizione portata in linea (`d` = quella di app/improvvisati.py, già valida). Chi
    lancia lancia con il grado che ha in ogni sfera; una sfera che non conosce vale 0 (overcast). Il livello
    richiesto è quello della definizione; l'effetto vale quel livello, fermo al grado più basso se c'è scarto."""
    livello = int(d["livello_lancio"])
    return _paradigma(db, alberi_sfere(db, p, d["sfere"]), nodi, nome=d["nome"], sottotipo="incantesimo",
                      livello=livello, efficacia=None, grado=lambda: livello,
                      rischio=(d.get("mech") or {}).get("rischio"), proprio=None, istanza_id=None,
                      grado_lancio=frazionamento(db, p, grado_lancio, True))


FLAG_FRAZIONAMENTO = "frazionamento"  # D437: la capacità di scegliere il grado di lancio (una passiva che lo porta)


def frazionamento(db: Session, p: Portatore | None, grado_lancio, incantesimo: bool) -> int | None:
    """**Il grado di lancio scelto** (D437, Magic.txt «Creare è libero, applicare no»): di base il mago lancia con
    il grado pieno che ha; chi possiede un'abilità con il flag `frazionamento` (una passiva concessa da un talento,
    una specializzazione, uno status…) sceglie un grado fino al proprio. None = il grado pieno. Senza la capacità,
    un grado scelto si rifiuta con il motivo."""
    if grado_lancio is None:
        return None
    if isinstance(grado_lancio, bool) or not isinstance(grado_lancio, int) or grado_lancio < 1:
        raise UsoNonValido("Il grado di lancio è un intero da 1 in su.")
    if not incantesimo:
        raise UsoNonValido("Il grado di lancio si sceglie solo per un incantesimo.")
    if p is None or not PA.ha_flag(db, p, FLAG_FRAZIONAMENTO):
        raise UsoNonValido("Scegliere il grado di lancio richiede la capacità di frazionarlo (un'abilità che la "
                           "concede): di base il mago lancia con il grado pieno che ha.")
    return int(grado_lancio)


def _paradigma(db: Session, trees: list[dict], nodi, *, nome: str, sottotipo: str, livello, efficacia, grado,
               rischio, proprio: int | None, istanza_id: int | None, grado_lancio: int | None = None) -> dict:
    """Il cuore di `paradigma` (D10, D30, D391, D395, D396), su alberi già letti: per un'abilità del catalogo
    (`proprio` = la sua definizione, `istanza_id` = l'istanza usata) e per un incantesimo improvvisato (nessuna
    definizione: D401). `grado` = la funzione che dà il grado di chi la esegue se non è una skill."""
    scelti = list(dict.fromkeys(nodi or []))
    if len(scelti) > MAX_NODI or any(isinstance(n, bool) or not isinstance(n, int) for n in scelti):
        raise UsoNonValido("Paradigma: indica i nodi con il loro id.")
    scelti = list(dict.fromkeys(_nodo_id(db, n) for n in scelti))
    dove = {n["id"]: i for i, t in enumerate(trees) for n in t["nodi"]}
    fuori = [n for n in scelti if n not in dove]
    if fuori:
        raise UsoNonValido(f"Paradigma: il nodo scelto non vale per «{nome}». Valgono l'abilità richiesta e le "
                           "sue specializzazioni, non la disciplina da cui deriva (D64).")
    out_alberi, tutti, note, usate = [], [], [], []
    for i, t in enumerate(trees):
        miei = [n for n in scelti if dove[n] == i] or list(t["predefinito"])
        per_id = {n["id"]: n for n in t["nodi"]}
        abilita: dict[int, dict] = {}  # le abilità distinte fra i nodi scelti (D62: più istanze, una sola abilità)
        for n in miei:
            abilita.setdefault(per_id[n]["abilita_id"], per_id[n])
        if len(abilita) > 1:
            deboli = [d for d in abilita.values() if not d["padroneggiato"]]
            if deboli:
                d = deboli[0]
                raise UsoNonValido(f"Paradigma: «{d['nome']}» è al grado {d['grado']} e non è padroneggiato (serve il "
                                   f"grado {d['x']}): più nodi si combinano solo se ciascuno è padroneggiato.")
        # D428 (corregge D396; ogni albero, skill e sfere): ogni nodo scelto agisce con la somma dei nodi padroneggiati
        # della sua catena, lui compreso solo se è a X (`pg_abilita.grado_agito_nodo`); un ramo sotto X prende in
        # prestito il grado degli antenati. Più nodi scelti non sommano i rami fratelli: vale la catena più alta, e
        # un antenato conta una volta (Spada X con Iaido X scelti insieme: XX)
        madri: dict[int, dict] = {}
        for n in miei:
            for m in _antenati(db, n, per_id):
                if m["padroneggiato"] and m["abilita_id"] not in abilita:
                    madri.setdefault(m["abilita_id"], m)
        g = max((per_id[n]["grado_agito"] for n in miei), default=0)
        if grado_lancio is not None and t["sfera_id"] is not None and grado_lancio < g:
            # D437: con il frazionamento il mago lancia al grado che sceglie, fino al proprio
            note.append(f"Frazionamento: {t['sfera']} al grado {grado_lancio} (su {g}).")
            g = grado_lancio
        abilita = {**madri, **abilita}
        out_alberi.append({"sfera_id": t["sfera_id"], "sfera": t["sfera"], "nodi": miei,
                           "nomi": [d["nome"] for d in abilita.values() if d["padroneggiato"] or d["id"] in miei],
                           "grado": g})
        tutti += miei
        usate += list(abilita)
    suo = sottotipo == "skill" and out_alberi[0]["sfera_id"] is None  # il suo albero, non quelli delle sue sfere
    if suo:
        grado_usato = out_alberi[0]["grado"]
        if out_alberi[0]["nodi"] != [istanza_id]:
            note.append(f"Paradigma: {' + '.join(out_alberi[0]['nomi'])} (grado {grado_usato}).")
    else:
        grado_usato = grado()
    # D112: ciò che è in uso. I nodi scelti; un incantesimo, un miracolo o un'attiva sono anche il proprio nodo
    # (un incantesimo improvvisato non ha una definizione: solo i nodi delle sue sfere, D401)
    propri = [proprio] if proprio is not None else []
    attivi = _attivi(db, usate if suo and usate else [*usate, *propri])
    overcast = False
    for t in out_alberi:
        if t["sfera_id"] is None:
            continue
        come = " + ".join(t["nomi"]) if t["nomi"] else f"{t['sfera']} non studiata"
        note.append(f"Paradigma: {come} (grado {t['grado']}).")
        if livello is not None and t["grado"] < livello:
            overcast = True
            note.append(f"Overcast: {t['sfera']} grado {t['grado']}, sotto il livello richiesto {livello} "
                        f"(scarto {livello - t['grado']}). Il Master può toglierlo.")
    # D391 (Magic.txt, «Creare è libero, applicare no»): con lo scarto l'effetto si ferma al grado del mago, il più
    # basso fra le sfere dell'incantesimo, mai sotto 1 (irrisorio, non nullo). È l'efficacia con cui il motore applica
    # l'effetto; il livello richiesto (backlash, costo) resta quello dell'incantesimo
    eff = efficacia or grado_usato
    gradi_sfere = [t["grado"] for t in out_alberi if t["sfera_id"] is not None]
    if livello is not None and gradi_sfere and min(gradi_sfere) < livello:
        tetto = max(1, min(gradi_sfere))
        if eff > tetto:
            note.append(f"Scarto: l'effetto si ferma al grado {tetto} (efficacia {rules.fmt_n(eff)} → {tetto}).")
            eff = tetto
    # D395: il Mana si paga sul grado (l'energia mossa davvero): il livello richiesto fermo al grado più basso fra le
    # sfere, minimo 1. Il livello richiesto resta quello del backlash e del tetto dell'effetto
    livello_costo = rules.livello_del_costo(livello, gradi_sfere)
    costo_fattore = rules.fattore_del_costo(livello, livello_costo)
    if costo_fattore != 1:
        note.append(f"Mana sul grado: si paga come al livello {livello_costo}, non al {livello} richiesto "
                    f"(costo × {rules.fmt_dec(costo_fattore, 3)}).")
    # D391: i pezzi del backlash che vengono dai dati, con le regole; il motore aggiunge i modificatori e tira
    regole_bl = BL.regole_di(db)
    sfere_gradi = [(t["sfera_id"], t["grado"]) for t in out_alberi if t["sfera_id"] is not None]
    backlash = {"pezzi": BL.pezzi(db, sfere_gradi, livello, regole_bl), "regole": regole_bl,
                "rischio": rules.num(rischio)}
    # D433: il tempo di lancio delle regole (⌈L/3⌉ turni, ×1,5 combinato: `rules.cast_turns`). Nello scontro un
    # tempo sopra 1 turno è una canalizzazione (il motore, con i modificatori di chi lancia); fuori è un'informazione
    tempo_lancio = rules.cast_turns(int(livello), len(gradi_sfere) > 1) if livello is not None else None
    # D436: il tetto dello scarto vale anche sul danno fisso, in proporzione grado / livello richiesto
    scarto = livello is not None and bool(gradi_sfere) and min(gradi_sfere) < livello
    scarto_fattore = max(1, min(gradi_sfere)) / livello if scarto else None
    return {"nodi": list(dict.fromkeys(tutti)), "alberi": out_alberi, "grado": grado_usato,
            "efficacia": eff, "livello_lancio": livello, "overcast": overcast, "note": note,
            "tempo_lancio": tempo_lancio, "scarto_fattore": scarto_fattore, "grado_lancio": grado_lancio,
            "livello_costo": livello_costo, "costo_fattore": costo_fattore,
            "sfere": {str(t["sfera_id"]): t["grado"] for t in out_alberi if t["sfera_id"] is not None},
            "attivi": attivi, "backlash": backlash}


def _nodo_id(db: Session, istanza_id: int) -> int:
    """L'id della voce dell'albero indicata da quell'id di istanza: un percorso fuso vale come il suo nodo (D100)."""
    x = PA.istanza(db, istanza_id)
    return PA.nodo_di(db, x).id if x is not None else istanza_id


def per_anteprima(par: Mapping) -> dict:
    """Ciò che del paradigma si mostra prima di confermare: i gradi per albero, il livello di lancio, l'overcast, il
    livello su cui si paga il Mana (D395)."""
    return {k: par.get(k) for k in ("alberi", "grado", "efficacia", "livello_lancio", "overcast", "note",
                                    "livello_costo", "costo_fattore", "tempo_lancio", "grado_lancio")}


def per_azione(par: Mapping) -> dict:
    """Ciò che del paradigma serve al motore (`azione["uso"]`): il grado, l'efficacia, le righe per il registro, il
    grado del paradigma di ogni sfera (D63), le abilità in uso con i loro antenati (`attivi`, D112: da lì il
    motore sa quali abilità passive con una condizione d'uso valgono in questa azione), i pezzi del backlash (D391)
    e il fattore del costo al lancio pagato sul grado (D395, solo se non è 1)."""
    return {"grado": par["grado"], "efficacia": par["efficacia"], "note": list(par["note"]),
            "sfere": dict(par.get("sfere") or {}), "attivi": list(par.get("attivi") or []),
            **({"costo_fattore": par["costo_fattore"]} if par.get("costo_fattore", 1) != 1 else {}),
            **({"tempo_lancio": par["tempo_lancio"]} if par.get("tempo_lancio") is not None else {}),
            **({"scarto_fattore": par["scarto_fattore"]} if par.get("scarto_fattore") is not None else {}),
            **({"backlash": dict(par["backlash"])} if par.get("backlash") else {})}


def gradi_sfere(db: Session, p: Portatore) -> dict[str, dict]:
    """Il grado del personaggio nelle sfere che ha studiato: {codice della sfera: {istanza_id, grado, complessivo,
    pct, istanze}}. La sfera si trova per id sulla skill che ne è la conoscenza (`abilita.sfera_id`, D3), mai per nome
    né cercando «knowledge» nel tipo. `grado` = quello della conoscenza (`grado_abilita`: con più istanze, D62),
    `complessivo` = l'ampiezza dell'albero (`grado_complessivo`); `istanza_id` e `pct` sono dell'istanza più recente.
    Solo informazione (D10): lo mostrano la Forgia e le richieste di incantesimo (SCHEMA §7)."""
    righe = PA._righe(db, p)
    if not righe:
        return {}
    tipi = ST.tipi_danno(db)
    out = {}
    for r in righe:  # in ordine di id: l'istanza più recente di ogni conoscenza è l'ultima che passa
        if r.parent_id is not None or r.fuso_in_id is not None:  # D100: un percorso fuso non è una voce a sé
            continue
        a = AB.per_id(db, r.abilita_id)
        if a.sfera_id is None:
            continue
        codice = TD.nome(tipi, TD.rif_voce(a.sfera_id))
        out[codice] = {
            "istanza_id": r.id, "grado": PA.grado_abilita(db, r), "complessivo": PA.grado_complessivo(db, r),
            "pct": int(r.pct) if float(r.pct).is_integer() else round(float(r.pct), 2),
            "istanze": (out.get(codice) or {}).get("istanze", 0) + 1}
    return out


# ---------------------------------------------------------------- le abilità di un personaggio per il motore (D59)

def _citate(m: Mapping, tab: Mapping) -> dict:
    """{riferimento: nome} di ciò che la meccanica cita (dopo quale abilità, combo, fusione): il motore lo usa solo
    per scrivere il registro con i nomi."""
    rifs: list[str] = []
    for e in AB._effetti(dict(m)):
        tr = e.get("trigger") or {}
        if tr.get("evento") == "dopo_abilita" and tr.get("abilita"):
            rifs.append(tr["abilita"])
    rifs += [i.get("dopo") for i in m.get("interazioni") or [] if i.get("dopo")]
    rifs += list(m.get("fusione") or [])
    nomi = tab.get("abilita_nomi") or {}
    out = {}
    # la statistica modificata e la specie evocata, per chi scrive il registro e l'etichetta dello status
    for e in AB._effetti(dict(m)):
        az = e.get("azione") or {}
        vid = TD.voce_di(az.get("stat"))
        if vid is not None:
            out[az["stat"]] = (tab.get("statistiche_codici") or {}).get(vid) or TD.nome(tab.get("tipi_danno"), az["stat"])
        vid = TD.voce_di(az.get("nome")) if az.get("op") == "evoca" else None
        if vid is not None and (tab.get("creature_nomi") or {}).get(vid):
            out[az["nome"]] = tab["creature_nomi"][vid]
    for r in rifs:
        if str(r).startswith("#"):
            out[r] = "#" + AB.nome_etichetta(tab, str(r)[1:])  # D368: un'etichetta, un dio o una sfera
        elif r == AB.RIF_ATTACCO:
            out[r] = "Attacco"
        elif TD.voce_di(r) is not None and nomi.get(TD.voce_di(r)):
            out[r] = nomi[TD.voce_di(r)]
    return out


def nome_istanza(x: Mapping) -> str:
    """Ciò che distingue un'istanza nel nome di un'abilità (`x` = una voce di `pg_abilita.di`): « (2ª istanza)» fra
    più istanze del personaggio (D62), « (personale)» per una sua istanza accanto al livello concesso (D81)."""
    quale = f"{x['istanza_n']}ª istanza" if x["istanze"] > 1 else ""
    if x.get("concessa_id") is not None:
        return f" (personale{', ' + quale if quale else ''})"
    return f" ({quale})" if quale else ""


MECH_PASSIVA_VUOTA = {"v": 1, "tipo": "passiva"}  # un'abilità passiva fatta solo di modificatori


def usi_ricarica_per_motore(fissi: Iterable[Mapping], abilita_id: int, catena: Iterable[int]) -> dict:
    """**Gli usi per ricarica di un'abilità, come il motore li riceve** (D86): `{"usi_ricarica": {"mods": […]}}`
    con le righe che lo scontro non ricalcola da solo (`fissi`, già passati da `calcolo.senza_vivi`: quelle delle
    abilità passive), lette **usando quell'abilità** (`catena` = lei e le definizioni da cui deriva, D112, scelta
    2331); vuoto se nessuna riga la riguarda. Quelle degli status addosso le legge il motore, dal vivo. È la sola via,
    per l'abilità conosciuta (`per_motore`) e per l'uso di un oggetto (`oggetti.usi_per_motore`)."""
    usi = [m for m in fissi if m.get("bersaglio_tipo") == calcolo.USI_RICARICA]
    # una riga «usando» un nodo arriva lo stesso: la legge il motore, che al lancio sa quali nodi sono scelti (D527)
    suoi = [m for m in calcolo.per_usi_ricarica(calcolo.nel_contesto(usi, list(catena)), abilita_id)
            if not m.get("tace") or m.get("condizione")]
    return {"usi_ricarica": {"mods": suoi}} if suoi else {}


def per_motore(db: Session, p: Portatore) -> list[dict]:
    """**Le abilità del personaggio per il motore**, nella forma che il motore riceve (engine.py, «Abilità»): solo
    quelle del catalogo che conosce (D59) e che hanno una meccanica. Di ognuna la meccanica effettiva (base più
    varianti). **L'abilità concessa da una specializzazione è un'abilità come le altre** (D112): ha la sua istanza e
    arriva qui con quella; non c'è una voce a parte per la specializzazione.
    Ogni abilità porta:
    - `vale_usando` ({abilita_id, nome} oppure None): la condizione d'uso di un'abilità passiva (D112). Il motore
      decide con quella se la passiva vale nell'azione in corso (`engine.vale`);
    - `modificatori` (solo un'abilità passiva che ne ha): le sue righe sul **costo dell'azione** e sull'**intensità
      di uno status applicato** (D112) e sui **punti di rischio di backlash** (D391), che si leggono solo durante
      un'azione. Un'abilità passiva fatta solo di
      queste righe arriva al motore lo stesso, con una meccanica vuota;
    - `comportamenti` (solo un'abilità passiva che ne ha, D112 pacchetto E): {flags, valore} = i suoi comportamenti
      (`catalogo.COMPORTAMENTI`: «Non subisce danni», «Salta il turno»…) e l'intensità con cui la fonte la concede
      (`concessioni.intensita_di`: `parametri.valore` della concessione, oppure l'intensità dell'istanza dello
      status che la concede; senza, la regola `intensita_partenza`, D443, D453). Il motore li legge da qui **qualunque sia la fonte** (un titolo, un
      talento, la classe, la razza, uno status, una specializzazione, il Master), con la condizione d'uso
      dell'abilità (D113: ciò che uno status fa da sé lo porta lo status, ciò che concede è un'abilità come le
      altre). Un'abilità passiva fatta solo di comportamenti arriva al motore lo stesso, con una meccanica vuota.
      **D121**: `dati` = {comportamento: […]}, il dato dei comportamenti che lo chiedono (i tipi di danno di una
      resistenza, le statistiche di «Statistica modificata»); un comportamento che chiede un dato e non ce l'ha non
      arriva (non agisce);
    - `aggiunte` (D120) e `eccezioni` (D122), solo una passiva che ne ha: ciò che la passiva dà agli status che chi la
      possiede applica (gli effetti aggiunti, l'eccezione «si unisce comunque»). Li legge `engine.add_status`, con la
      condizione d'uso dell'abilità, quando lo status nasce;
    - `usi_ricarica` {mods} e `potenza` {…, mods}: i modificatori che lo scontro non ricalcola da solo. Si leggono
      **usando quell'abilità**: una riga con una condizione d'uso c'è solo se è vera con l'abilità e le definizioni
      da cui deriva (il paradigma scelto al momento non le aggiunge: scelta 2331).
    Le etichette di un incantesimo comprendono sempre le sue sfere, per riferimento (D3: si derivano, non si scrivono
    a mano); quelle di un miracolo il suo dio, allo stesso modo (il dio è della definizione: non si scrive il suo nome
    fra le etichette). `mostra` e `citate` portano i nomi letti adesso dal catalogo, per la plancia e per il registro: il
    motore ragiona solo con gli id. `paradigma` = gli alberi fra cui scegliere il nodo (`alberi`).
    Calcolate una volta per sessione e portatore finché nessuno scrive (app/memo.py): chi chiama riceve una copia."""
    if p.id is None:
        return _per_motore(db, p)
    return memo.di_sessione(db, ("uso.per_motore", type(p).__name__, p.id), lambda: _per_motore(db, p))


def _per_motore(db: Session, p: Portatore) -> list[dict]:
    conosciute = PA.di(db, p)
    if not conosciute:
        return []
    tab = AB.tabella(db)
    righe = {r.id: r for r in PA._righe(db, p)}
    _vive = AB.per_ids(db, {r.abilita_id for r in righe.values()})  # tenute vive: `per_id` non le rilegge una a una
    potenze = PA.potenza_per_motore(db, p, conosciute)
    # i modificatori che lo scontro non ricalcola da solo (quelli delle abilità passive); quelli degli status li
    # legge il motore dallo stato, dal vivo
    fissi = calcolo.senza_vivi(MOD.del_portatore(db, p))
    usi = [m for m in fissi if m.get("bersaglio_tipo") == calcolo.USI_RICARICA]  # D86
    # D112: costo e intensità di uno status, per istanza della passiva; D391: i punti di rischio di backlash
    di_azione: dict[int, list[dict]] = {}
    di_contro: dict[int, list[dict]] = {}  # D477: le righe contro un'etichetta, per istanza della passiva
    for m in fissi:
        origine = m.get("origine") or {}
        if m.get("contro") and origine.get("tipo") == "abilita" and origine.get("istanza") is not None:
            di_contro.setdefault(origine["istanza"], []).append({k: v for k, v in m.items() if k != "tace"})
            continue
        if m.get("bersaglio_tipo") in (calcolo.COSTO, calcolo.INTENSITA_STATUS, calcolo.RISCHIO_BACKLASH,
                                       calcolo.TEMPO_LANCIO) \
                and origine.get("tipo") == "abilita" \
                and origine.get("istanza") is not None:
            di_azione.setdefault(origine["istanza"], []).append({k: v for k, v in m.items() if k != "tace"})
    # D112 (pacchetto E), D113: i comportamenti delle passive, da ogni fonte, uno status compreso
    passive = [x for x in conosciute if x["tipo"] == "passiva"]
    flag = catalogo.flag_di(db, {x["abilita_id"] for x in passive})
    dati = DC.di(db, {x["abilita_id"] for x in passive})  # D121: il dato dei comportamenti
    su_status = PS.di(db, {x["abilita_id"] for x in passive})  # D120, D122
    comportamenti = {x["id"]: DC.attivi([f for f in catalogo.COMPORTAMENTI_ABILITA if f in flag.get(x["abilita_id"], ())],
                                        dati.get(x["abilita_id"], {})) for x in passive}
    intensita = concessioni.intensita_di(db, {(x.get("concessa_da") or {}).get("concessione_id") for x in passive
                                              if comportamenti[x["id"]]}, p)
    # D443, D453: una passiva concessa senza un'intensità vale la regola `intensita_partenza` (seme 1), anche per i
    # suoi comportamenti (uno scudo, una resistenza), da qualunque fonte o conosciuta senza fonte
    from . import regole  # import locale: regole non dipende da questo modulo, ma lo legge solo qui
    partenza = regole.valore(db, regole.INTENSITA_PARTENZA) if any(comportamenti.values()) else 0.0
    out: list[dict] = []
    totali: dict[str, float] | None = None  # D193: letti una volta, solo se una formula cita una statistica
    for x in conosciute:
        r = righe[x["id"]]
        # D62: il grado con cui l'abilità si usa è quello dell'abilità, con tutte le sue istanze. Più istanze della
        # stessa abilità sono voci distinte (ognuna ha il suo storico): il nome dice quale
        # D81: accanto al livello concesso, le istanze del personaggio si dicono «personali». Quella nata al primo uso
        # è la stessa abilità, senza nulla di suo: finché la concessione vale non è una voce a sé
        nome = x["nome"] + nome_istanza(x)
        doppia = x["provvisoria"] and x["concessa_id"] is not None and not x["varianti"]
        base = {"istanza_id": x["id"], "abilita_id": x["abilita_id"], "tipo_abilita": x["tipo"], "fonte": "catalogo",
                "grado": x["grado_abilita"], "efficacia": x["efficacia"] or x["grado_abilita"],
                "livello_lancio": x["livello_lancio"],
                # D64: una specializzazione è anche la disciplina da cui deriva: chi cita la madre trova anche lei
                "antenati": list(x["deriva_catena"][1:]),
                # D112: la condizione d'uso di un'abilità passiva («usando quell'abilità o un suo discendente»)
                "vale_usando": ({"abilita_id": x["vale_usando_id"], "nome": (x.get("vale_usando") or {}).get("nome")}
                                if x.get("vale_usando_id") is not None else None),
                # la potenza di un miracolo per chi lo invoca ({a, b, fede, mods}: D16, D27): il motore la legge da
                # qui per gli effetti con base `potenza`. Senza, un effetto così varrebbe 0. `mods` = i modificatori
                # che lo scontro non ricalcola da solo (passo 8); quelli degli status li aggiunge il motore, dal vivo
                **({"potenza": potenze[x["id"]]} if x["id"] in potenze else {}),
                **usi_ricarica_per_motore(usi, x["abilita_id"], x["deriva_catena"]),
                **({"modificatori": di_azione[x["id"]]} if x["tipo"] == "passiva" and x["id"] in di_azione else {}),
                **({"contro": di_contro[x["id"]]} if x["tipo"] == "passiva" and x["id"] in di_contro else {}),
                **({"comportamenti": {
                    "flags": comportamenti[x["id"]],
                    "valore": intensita.get((x.get("concessa_da") or {}).get("concessione_id"), partenza),
                    **({"dati": DC.per_motore({f: v for f, v in dati[x["abilita_id"]].items()
                                               if f in comportamenti[x["id"]]})} if dati.get(x["abilita_id"]) else {})}}
                   if comportamenti.get(x["id"]) else {}),
                **({k: v for k, v in su_status[x["abilita_id"]].items() if v}
                   if x["tipo"] == "passiva" and x["abilita_id"] in su_status else {})}
        grezza = dict(x["mech"]) if x["mech"] else (
            dict(MECH_PASSIVA_VUOTA) if base.get("modificatori") or base.get("comportamenti") or base.get("aggiunte")
            or base.get("eccezioni") or base.get("contro") else None)
        if grezza is None or doppia:
            continue
        if x["sfere_ids"]:
            grezza["etichette"] = list(dict.fromkeys([*(grezza.get("etichette") or []),
                                                      *(TD.rif_voce(s) for s in x["sfere_ids"])]))[:12]
        if x["tipo"] == "miracolo" and x.get("dio_id") is not None:
            grezza["etichette"] = list(dict.fromkeys([*(grezza.get("etichette") or []),
                                                      TD.rif_voce(x["dio_id"])]))[:12]
        m, errori = MECH.parse(grezza)
        if m is None or errori:
            continue
        salvata = MECH.dump(m)
        nomi = AB.mech_con_nomi(tab, salvata) or {}
        lette = MECH.statistiche_citate(salvata)  # D193: le statistiche di chi usa che le formule leggono
        del_guadagno = guadagni_per_motore(db, p, salvata)  # D634
        if lette and totali is None:
            totali = PA.statistiche_di(db, p)
        trees = alberi(db, p, r)
        # D63: il grado nelle sfere con il paradigma predefinito; l'azione porta quello scelto (`uso.sfere`)
        sfere = {str(t["sfera_id"]): sum(n["grado"] for n in t["nodi"] if n["id"] in t["predefinito"])
                 for t in trees if t["sfera_id"] is not None}
        out.append({**base, "id": chiave(x["id"]), "nome": nome, "mech": salvata,
                    "descrizione": (x["mech_testo"] or x["descrizione"] or "")[:300],
                    "citate": _citate(salvata, tab),
                    "mostra": {"etichette": list(nomi.get("etichette") or []), "costi": list(nomi.get("costi") or [])},
                    "paradigma": trees, **({"gradi_sfere": sfere} if sfere else {}),
                    **({"statistiche": {str(TD.voce_di(x)): (totali or {}).get(str(TD.voce_di(x)), 0)
                                        for x in lette if TD.voce_di(x) is not None}} if lette else {}),
                    **del_guadagno})
    return out


_GUADAGNO: list[Callable] = []


def registra_guadagno(fn: Callable) -> None:
    """`fn(db, portatore) -> {id della voce: valore}` (app/lettura_guadagno.py): il registro sta sopra l'uso, che non lo
    importa."""
    _GUADAGNO[:] = [fn]


def guadagni_per_motore(db: Session, p: Portatore | None, salvata: Mapping) -> dict:
    """**Le voci del guadagno di chi usa che le formule leggono** (D634), come il motore le riceve: `{"guadagni": {id:
    valore}}`, una voce non definita vuota. Niente se la meccanica non ne legge: il registro si rilegge solo se serve."""
    lette = [x for x in (TD.voce_di(r) for r in MECH.voci_guadagno_citate(salvata)) if x is not None]
    if not lette:
        return {}
    valori = _GUADAGNO[0](db, p) if p is not None else {}
    return {"guadagni": {str(x): valori.get(x) for x in lette}}


# ---------------------------------------------------------------- lo storico d'uso (D2)

def insieme_a(db: Session, r: PgAbilita, scontro_id: int | None, turno: int | None) -> list[dict]:
    """Con che cosa l'abilità è stata usata: le altre istanze dello stesso personaggio usate nello stesso round dello
    stesso scontro, in ordine. [{uso_id, istanza_id, abilita_id}]. Fuori dagli scontri: niente."""
    if scontro_id is None or turno is None:
        return []
    righe = db.execute(select(UsoAbilita.id, UsoAbilita.istanza_id, PgAbilita.abilita_id)
                       .join(PgAbilita, PgAbilita.id == UsoAbilita.istanza_id)
                       .where(UsoAbilita.scontro_id == scontro_id, UsoAbilita.turno == turno,
                              PgAbilita.portatore_id == r.portatore_id)
                       .order_by(UsoAbilita.id)).all()
    return [{"uso_id": u, "istanza_id": i, "abilita_id": a} for u, i, a in righe]


def registra(db: Session, r: PgAbilita, par: Mapping, *, scontro_id: int | None = None, turno: int | None = None,
             bersagli: Iterable[Mapping] = (), esito: str | None = None, usata_da: int | None = None,
             backlash: Mapping | None = None) -> UsoAbilita:
    """**Registra un uso** dell'istanza con il paradigma `par` (quello ritornato da `paradigma`): la riga dello
    storico e i suoi nodi. **L'uso si registra sui nodi scelti (D64)**: contano un uso in più i nodi del paradigma e,
    se non è una skill, l'istanza stessa (un incantesimo si esegue con i nodi delle sue sfere ma resta lui a essere
    lanciato); una skill eseguita con una sua specializzazione conta sulla specializzazione. `storico` segue la stessa
    regola. `bersagli` = su chi ([{pg_id}|{npc_id}|{creatura_id}|{nome}]), `turno` = il round dello scontro.
    **Un'abilità concessa (D81)**: l'uso si registra sull'istanza personale del personaggio, non sul livello concesso.
    Se non c'è ancora nasce adesso, allo 0%: è il primo uso. Vale per l'istanza usata e per ogni nodo del paradigma.
    L'uso conta e basta (D66): percentuale e grado li alza il Master.
    **Il backlash (D391)**: `backlash` = ciò che il motore ha calcolato e tirato al lancio (`engine.backlash_di`).
    Senza (un uso registrato a mano, o un lancio rimasto in una finestra di reazione) si calcola qui con i
    modificatori che il portatore ha adesso, senza tiro: «è avvenuto» lo dice il Master."""
    if backlash is None:
        backlash = _backlash_senza_tiro(db, r, par)
    r = PA.personale_di(db, PA.nodo_di(db, r), crea=True)
    nodi = list(dict.fromkeys(_personale(db, n) for n in par["nodi"]))
    u = UsoAbilita(istanza_id=r.id, scontro_id=scontro_id, turno=turno, bersagli=[dict(b) for b in bersagli][:40],
                   insieme_a=insieme_a(db, r, scontro_id, turno), esito=(str(esito)[:MAX_ESITO] or None) if esito else None,
                   grado=max(0, int(par["grado"])), livello_lancio=par.get("livello_lancio"),
                   overcast=bool(par.get("overcast")), overcast_calcolato=bool(par.get("overcast")), usata_da=usata_da,
                   backlash=_da_registrare(backlash), **_quando_di(db, r.pg_id))
    db.add(u)
    db.flush()
    for n in nodi:
        db.add(UsoNodo(uso_id=u.id, istanza_id=n))
    grado_prima = r.grado
    db.flush()
    for x in _contate(db, r, nodi):
        PA.segna_uso(db, x, 1)
    db.flush()
    if r.grado != grado_prima:
        # Oggi l'uso conta e basta: non fa salire né la percentuale né il grado (nessuna regola lo dice: vedi
        # DOMANDE_IN_SOSPESO, «Passo 7c»). Il giorno in cui lo farà, il cambio di grado passa di qui: se l'abilità
        # arriva al grado X nasce la richiesta di specializzazione (D2, passo 7d)
        RA.alla_chiusura(db, r)
    return u


PREFISSO_IMPROVVISATO = "imp:"  # la chiave nel motore di un incantesimo improvvisato (D401)


PREFISSO_IDEA = "idea:"  # la chiave d'uso di un'idea improvvisata (prova «Regole» del 05/12, T1)


def chiave_idea(d: Mapping) -> str:
    """**La chiave d'uso di un incantesimo improvvisato** (prova «Regole» del 05/12, T1): la sua idea, cioè l'insieme
    delle sfere e gli effetti (la stessa lettura di «stessa idea» di D405, `richieste_abilita.diversa`). Due
    improvvisazioni della stessa idea condividono la ricarica, come due istanze della stessa abilità (D86); il nome e il
    livello non contano."""
    import hashlib
    import json
    m = d.get("mech") or {}
    testo = json.dumps([sorted(int(x) for x in d.get("sfere") or []), m.get("effetti") or []], sort_keys=True,
                       ensure_ascii=False)
    return PREFISSO_IDEA + hashlib.sha1(testo.encode("utf-8")).hexdigest()[:16]


def ricarica_improvvisata(db: Session, p: Portatore, d: Mapping) -> tuple[str, int, bool]:
    """**La ricarica che resta a un'idea improvvisata** (T1 del 05/12), letta dallo storico (le tabelle sono la verità,
    D226): l'ultimo uso improvvisato del portatore con la stessa idea (`chiave_idea`), e il tempo di gioco passato da
    allora contro la ricarica della definizione (quella delle regole al suo livello, come un incantesimo del catalogo:
    `improvvisati.valida`). Ritorna (la chiave, quanto resta, lunga): in turni per una ricarica a turni, in secondi per
    una lunga (D73); 0 = pronta. «Annulla» toglie l'uso, e con lui la ricarica."""
    chiave = chiave_idea(d)
    cd = (d.get("mech") or {}).get("cooldown")
    durata = MECH.cd_secondi(cd)
    if durata <= 0 or p is None or getattr(p, "id", None) is None:
        return chiave, 0, False
    adesso = _adesso_di(db, p)  # D540: l'uso di un PG è datato al suo presente
    for u in db.scalars(select(UsoAbilita).where(UsoAbilita.portatore_id == p.portatore_id,
                                                 UsoAbilita.istanza_id.is_(None),
                                                 UsoAbilita.ora_gioco.is_not(None))
                        .order_by(UsoAbilita.id.desc()).limit(200)):
        if not e_improvvisato(u) or chiave_idea(u.definizione or {}) != chiave:
            continue
        resto = durata - _passato(u, adesso)
        if resto <= 0:
            return chiave, 0, False
        if MECH.cd_lunga(cd):
            return chiave, int(resto), True
        return chiave, -(-int(resto) // rules.turno_secondi()), False
    return chiave, 0, False


# D442 (l'autore, 05/12): la ricarica di un'idea improvvisata scorre con ogni tempo vissuto da chi l'ha lanciata,
# anche quello che il Master fa passare per lui senza muovere l'orologio. L'uso tiene i secondi vissuti dopo il lancio
VISSUTO = "vissuto_s"


def definizione_di(u: UsoAbilita) -> dict:
    """La definizione in linea di un uso improvvisato com'è stata lanciata, senza il conto dei secondi vissuti dopo il
    lancio (`VISSUTO`, D442), che è dello storico e non dell'incantesimo: la mostra l'API e la consolida chi la scrive."""
    return {k: v for k, v in (u.definizione or {}).items() if k != VISSUTO}


def _adesso_di(db: Session, p: Portatore) -> int:
    """L'«adesso» di chi ha lanciato, sullo stesso asse della data del suo uso: il presente di un PG (D540), l'ora del
    mondo per un PNG o un esemplare."""
    pg_id = PA.chiave_di(p).get("pg_id")
    return sessioni.presente_di(db, pg_id) if pg_id is not None else sessioni.ora_di_gioco(db)


def _passato(u: UsoAbilita, adesso: int) -> int:
    """Il tempo passato dal lancio per chi ha lanciato: il più lungo fra il suo adesso (`_adesso_di`) e il tempo che
    ha vissuto (D442). Il più lungo, non la somma: il Master che fa passare il tempo per tutti muove l'orologio e lo fa vivere."""
    return max(0, adesso - int(u.ora_gioco or 0), int((u.definizione or {}).get(VISSUTO) or 0))


def passa_idee(db: Session, p: Portatore, secondi: int) -> list[str]:
    """**Il tempo vissuto scorre anche sulle ricariche delle idee improvvisate** (D442): ogni uso improvvisato del
    portatore ancora in ricarica conta i secondi vissuti. La chiama la reazione delle ricariche (`tempo._ricariche`).
    Ritorna i nomi delle idee tornate pronte."""
    if secondi <= 0 or p is None or getattr(p, "id", None) is None:
        return []
    adesso = _adesso_di(db, p)  # D540: l'uso di un PG è datato al suo presente
    pronte = []
    for u in db.scalars(select(UsoAbilita).where(UsoAbilita.portatore_id == p.portatore_id,
                                                 UsoAbilita.istanza_id.is_(None),
                                                 UsoAbilita.ora_gioco.is_not(None))
                        .order_by(UsoAbilita.id.desc()).limit(200)):
        if not e_improvvisato(u):
            continue
        durata = MECH.cd_secondi(((u.definizione or {}).get("mech") or {}).get("cooldown"))
        if durata <= 0 or _passato(u, adesso) >= durata:
            continue
        u.definizione = {**u.definizione, VISSUTO: int((u.definizione or {}).get(VISSUTO) or 0) + int(secondi)}
        if _passato(u, adesso) >= durata:
            pronte.append(str(u.definizione.get("nome") or "Improvvisato"))
    return pronte


def abilita_improvvisata(db: Session, p: Portatore, d: Mapping, chiave_motore: str, par: Mapping) -> dict:
    """**Un incantesimo improvvisato come il motore lo riceve** (D401): la stessa forma di una voce di `per_motore`,
    senza istanza né definizione (`istanza_id` e `abilita_id` vuoti: ricarica e usi si contano sulla sua chiave,
    `engine.chiave_uso`), con la meccanica della definizione in linea (`d`, già valida: app/improvvisati.py), le
    sfere fra le etichette (D3) e i gradi del paradigma (`par`). `improvvisato` la distingue: lo stato la tiene per
    ciò che dura (una finestra di reazione, un effetto mantenuto) ma non la offre come abilità da usare."""
    tab = AB.tabella(db)
    grezza = dict(d["mech"])
    grezza["tipo"] = "incantesimo"
    grezza["etichette"] = list(dict.fromkeys([*(grezza.get("etichette") or []),
                                              *(TD.rif_voce(s) for s in d["sfere"])]))[:12]
    m, errori = MECH.parse(grezza)
    if m is None or errori:
        raise UsoNonValido((errori or ["Meccanica non valida."])[0])
    salvata = MECH.dump(m)
    if MECH.voci_guadagno_citate(salvata):  # D611: ciò che dipende dal guadagno si segue nel catalogo
        raise UsoNonValido("Una voce del guadagno la legge solo un'abilità del catalogo, non un incantesimo improvvisato.")
    nomi = AB.mech_con_nomi(tab, salvata) or {}
    lette = MECH.statistiche_citate(salvata)
    totali = PA.statistiche_di(db, p) if lette and p is not None else {}
    return {"id": chiave_motore, "nome": d["nome"], "istanza_id": None, "abilita_id": None,
            "tipo_abilita": "incantesimo", "fonte": "improvvisato", "improvvisato": True,
            "chiave_idea": chiave_idea(d),  # T1 del 05/12: ricarica e usi si contano sull'idea (`engine.chiave_uso`)
            "grado": par["grado"], "efficacia": par["efficacia"], "livello_lancio": d["livello_lancio"],
            "mech": salvata, "descrizione": (d.get("descrizione") or MECH.describe(m))[:300],
            "citate": _citate(salvata, tab),
            "mostra": {"etichette": list(nomi.get("etichette") or []), "costi": list(nomi.get("costi") or [])},
            "gradi_sfere": dict(par.get("sfere") or {}), "sfere_ids": list(d["sfere"]),
            **({"statistiche": {str(TD.voce_di(x)): (totali or {}).get(str(TD.voce_di(x)), 0)
                                for x in lette if TD.voce_di(x) is not None}} if lette else {})}


def registra_improvvisato(db: Session, p: Portatore, d: Mapping, par: Mapping, *, scontro_id: int | None = None,
                          turno: int | None = None, bersagli: Iterable[Mapping] = (), esito: str | None = None,
                          usata_da: int | None = None, backlash: Mapping | None = None) -> UsoAbilita:
    """**Registra un uso improvvisato** (D401): la riga dello storico con chi ha lanciato e la definizione in linea,
    senza istanza; **non nasce nessuna abilità**. Contano un uso i nodi del paradigma (la conoscenza delle sfere con
    cui ha lanciato, D64), come per ogni incantesimo. Il backlash è quello che il motore ha tirato; senza (un lancio
    rimasto in una finestra di reazione) si calcola qui senza tiro, come `registra`."""
    if backlash is None:
        backlash = _backlash_senza_tiro_di(db, p, par)
    nodi = list(dict.fromkeys(_personale(db, n) for n in par["nodi"]))
    u = UsoAbilita(istanza_id=None, **PA.chiave_di(p), definizione=dict(d), scontro_id=scontro_id, turno=turno,
                   bersagli=[dict(b) for b in bersagli][:40], insieme_a=[],
                   esito=(str(esito)[:MAX_ESITO] or None) if esito else None,
                   grado=max(0, int(par["grado"])), livello_lancio=par.get("livello_lancio"),
                   overcast=bool(par.get("overcast")), overcast_calcolato=bool(par.get("overcast")), usata_da=usata_da,
                   backlash=_da_registrare(backlash), **_quando_di(db, PA.chiave_di(p).get("pg_id")))
    db.add(u)
    db.flush()
    for n in nodi:
        db.add(UsoNodo(uso_id=u.id, istanza_id=n))
    db.flush()
    for x in (db.get(PgAbilita, n) for n in nodi):
        if x is not None:
            PA.segna_uso(db, x, 1)
    db.flush()
    return u


# Prova «Serata» del 05/12, B2: un gesto fuori dagli scontri senza un'abilità del catalogo (l'attacco base, l'uso di un
# oggetto) lascia anche lui un uso, così il racconto e lo storico lo vedono. Non ha istanza: la sua definizione è
# {gesto: "attacco" | "oggetto", nome, oggetto_istanza_id?} (non è un improvvisato: `e_improvvisato`)
GESTO = "gesto"


def e_improvvisato(u: UsoAbilita) -> bool:
    """Un uso improvvisato (D401): senza istanza e non un gesto senza abilità (B2 del 05/12)."""
    return u.istanza_id is None and not (u.definizione or {}).get(GESTO)


def _quando_di(db: Session, pg_id: int | None) -> dict:
    """D540: l'uso di un PG porta il suo presente; quello di un PNG o di un esemplare (`pg_id` None) l'ora del
    mondo."""
    return sessioni.quando_di(db, pg_id) if pg_id is not None else sessioni.quando(db)


def registra_gesto(db: Session, p: Portatore, ab: Mapping, *, bersagli: Iterable[Mapping] = (),
                   esito: str | None = None, usata_da: int | None = None) -> UsoAbilita:
    """**L'uso di un gesto senza abilità del catalogo** (prova «Serata» del 05/12, B2): l'attacco base o l'uso di un
    oggetto, con chi agisce, i bersagli e l'esito, nella sessione e all'ora di gioco di adesso. Nessun nodo conta un
    uso: non c'è un'abilità che cresce."""
    oid = ab.get("oggetto_istanza_id")
    d = {GESTO: "oggetto" if oid is not None else "attacco", "nome": str(ab.get("nome") or "Attacco")[:120],
         **({"oggetto_istanza_id": oid} if oid is not None else {})}
    u = UsoAbilita(istanza_id=None, **PA.chiave_di(p), definizione=d, bersagli=[dict(b) for b in bersagli][:40],
                   insieme_a=[], esito=(str(esito)[:MAX_ESITO] or None) if esito else None, grado=0,
                   usata_da=usata_da, **_quando_di(db, PA.chiave_di(p).get("pg_id")))
    db.add(u)
    db.flush()
    return u


def portatore_uso(db: Session, u: UsoAbilita) -> Portatore | None:
    """Chi ha lanciato: il portatore dell'istanza usata, oppure quello dell'uso improvvisato (D401)."""
    if u.istanza_id is not None:
        r = db.get(PgAbilita, u.istanza_id)
        return PA.portatore_di(db, r) if r is not None else None
    from .models import Character, CreaturaIstanza, Npc
    if u.pg_id is not None:
        return db.get(Character, u.pg_id)
    return db.get(Npc, u.npc_id) if u.npc_id is not None else db.get(CreaturaIstanza, u.creatura_id)


def _personale(db: Session, istanza_id: int) -> int:
    """L'id dell'istanza su cui si registra l'uso di quel nodo: lei stessa, o la sua istanza personale se è un
    livello concesso (D81; nasce se manca)."""
    n = db.get(PgAbilita, istanza_id)
    return PA.personale_di(db, PA.nodo_di(db, n), crea=True).id if n is not None else istanza_id


def _contate(db: Session, r: PgAbilita, nodi: Iterable[int]) -> list[PgAbilita]:
    """Le istanze su cui un uso di `r` con quei nodi si registra (D64): i nodi scelti, più `r` se non è una skill
    (o se il paradigma è vuoto: una riga di prima, un'abilità senza albero)."""
    nodi = list(dict.fromkeys(nodi))
    a = AB.per_id(db, r.abilita_id)
    ids = list(nodi) if a is not None and a.sottotipo == "skill" and not a.sfere and nodi else [r.id, *nodi]
    return [x for x in (db.get(PgAbilita, i) for i in dict.fromkeys(ids)) if x is not None]


def uso(db: Session, uso_id) -> UsoAbilita | None:
    return db.get(UsoAbilita, uso_id) if isinstance(uso_id, int) and not isinstance(uso_id, bool) else None


def aggiungi_esito(db: Session, u: UsoAbilita, testo: str) -> None:
    """Completa l'esito di un uso rimasto in sospeso (una finestra di reazione che si chiude)."""
    u.esito = ((u.esito + " " if u.esito else "") + str(testo))[:MAX_ESITO]
    db.flush()


def _backlash_senza_tiro(db: Session, r: PgAbilita, par: Mapping) -> dict | None:
    """Il backlash di un uso che il motore non ha tirato (D391): la stessa funzione, con i modificatori del rischio che
    il portatore ha adesso (status e passive, nel contesto dell'azione), senza tiro (`avvenuto` vuoto)."""
    return _backlash_senza_tiro_di(db, PA.portatore_di(db, r), par)


def _backlash_senza_tiro_di(db: Session, p: Portatore | None, par: Mapping) -> dict | None:
    prep = par.get("backlash") or {}
    if not prep:
        return None
    mods = calcolo.per_rischio_backlash(MOD.del_portatore(db, p, in_uso=par.get("attivi") or [])) if p is not None else []
    mods = [m for m in mods if not m.get("tace")]
    esito = rules.backlash_esito(prep.get("pezzi"), prep.get("regole"), mods, prep.get("rischio"))
    return rules.backlash_registro(prep.get("pezzi"), prep.get("regole"), mods, prep.get("rischio"), esito)


def _da_registrare(b: Mapping | None) -> dict | None:
    """Il backlash si scrive sull'uso solo se c'era qualcosa da calcolare: un livello richiesto, un fattore, una
    probabilità. Un'abilità senza rischio non ne ha."""
    if not b:
        return None
    pezzi = (b.get("ingressi") or {}).get("pezzi") or {}
    if pezzi.get("richiesto") is None and not b.get("fattori") and not b.get("probabilita"):
        return None
    return {k: v for k, v in b.items() if k not in ("attore", "abilita")}


def backlash_al_lancio(db: Session, u: UsoAbilita, b: Mapping | None) -> None:
    """Il backlash tirato dal motore per un uso che era rimasto in una finestra di reazione (D391): il lancio è avvenuto
    adesso, e ciò che il motore ha calcolato prende il posto del calcolo senza tiro. Senza un esito non cambia nulla."""
    if b:
        u.backlash = _da_registrare(b)
        db.flush()


def correggi_overcast(db: Session, u: UsoAbilita, overcast: bool) -> UsoAbilita:
    """Il Master toglie (o rimette) l'overcast di un uso dopo il lancio (D30). Ciò che il programma aveva calcolato
    resta in `overcast_calcolato`. **D391**: senza overcast lo scarto di quell'uso vale 0, e il backlash registrato si
    ricalcola con gli stessi pezzi (`rules.backlash_ricalcola`); il tiro e ciò che il programma aveva deciso
    restano, «è avvenuto» si rilegge dallo stesso tiro. **D395** (supera la scelta 5115): se cambia l'esito o la
    fascia, lo status della fascia su chi ha lanciato si toglie, si mette o si cambia (`_allinea_fascia`)."""
    u.overcast = bool(overcast)
    if u.backlash:
        prima = u.backlash
        u.backlash = rules.backlash_ricalcola(u.backlash, scarto_conta=u.overcast)
        _allinea_fascia(db, u, prima)
        _allinea_esito(db, u, prima)  # D421: anche la vita di chi ha lanciato
    db.flush()
    return u


def correggi_livello(db: Session, u: UsoAbilita, livello: int) -> UsoAbilita:
    """**Il Master corregge il livello richiesto di un incantesimo improvvisato dopo il lancio** (D438, l'autore 05/12:
    l'improvvisato lo applica il Master). Si rifanno lo scarto e il backlash come nella rettifica dell'overcast: lo
    scarto è il livello nuovo meno il grado più basso fra le sfere del paradigma (lo stesso conto di
    `rules.backlash_fattori`, che sui pezzi registrati cambia solo lì: sfera pura e coppia non dipendono dal livello),
    l'overcast segue lo scarto, la probabilità e la fascia si rileggono dallo **stesso tiro**; poi lo status della
    fascia e l'esito (vita di chi ha lanciato, effetti sui bersagli: `_allinea_fascia`, `_allinea_esito`) seguono.
    **D451**: anche il Mana si ricalcola sul livello corretto (`_allinea_mana`): la differenza si restituisce o si
    toglie a chi ha lanciato."""
    if not e_improvvisato(u):
        raise UsoNonValido("Il livello si corregge dopo il lancio solo per un incantesimo improvvisato.")
    if isinstance(livello, bool) or not isinstance(livello, int) or livello < 1:
        raise UsoNonValido("Il livello richiesto è un intero da 1 in su.")
    d = dict(u.definizione or {})
    era = d.get("livello_lancio") or u.livello_lancio
    d["livello_lancio"] = livello
    u.definizione = d
    u.livello_lancio = livello
    if era is not None and int(rules.num(era)) != livello:
        _allinea_mana(db, u, int(rules.num(era)), livello)
    if not u.backlash:
        db.flush()
        return u
    prima = u.backlash
    ing = dict(prima.get("ingressi") or {})
    pezzi = dict(ing.get("pezzi") or {})
    grado = pezzi.get("grado")
    scarto = max(0, livello - int(rules.num(grado))) if grado is not None else 0
    peso = rules.num((rules._pesi(ing.get("regole")) or {}).get("scarto"))
    fattori = [f for f in pezzi.get("fattori") or [] if f.get("tipo") != "scarto"]
    if scarto and peso:
        fattori.insert(0, {"tipo": "scarto", "v": scarto * peso,
                           "label": f"Scarto {scarto} (grado {int(rules.num(grado))}, richiesto {livello})"})
    pezzi.update(richiesto=livello, scarto=scarto, fattori=fattori)
    u.overcast = u.overcast_calcolato = scarto > 0
    u.backlash = rules.backlash_ricalcola({**prima, "ingressi": {**ing, "pezzi": pezzi}}, scarto_conta=u.overcast)
    _allinea_fascia(db, u, prima)
    _allinea_esito(db, u, prima)
    db.flush()
    return u


def _grado_del_costo(u: UsoAbilita) -> int:
    """Il grado più basso fra le sfere del lancio (D395), dai pezzi del backlash registrati; senza, il grado dell'uso."""
    g = (((u.backlash or {}).get("ingressi") or {}).get("pezzi") or {}).get("grado")
    return max(1, int(rules.num(g if g is not None else u.grado)))


def _allinea_mana(db: Session, u: UsoAbilita, era: int, livello: int) -> None:
    """**Il Mana segue il livello corretto** (D451, l'autore 05/12, completa D438). Per ogni costo al lancio della
    meccanica dell'improvvisato (non stack né cariche):
    - il costo scritto si ricalcola se era quello della regola al livello di prima (`rules.spell_cost`, ×1,5 combinato:
      così lo scrive `improvvisati`, T1 del 05/12); un costo scritto diverso resta quello (D418);
    - ciò che si paga è sul grado (D395: `livello_del_costo`, `fattore_del_costo`, `costo_sul_grado`), prima e dopo;
    - la differenza si toglie a chi ha lanciato (o gli si restituisce, fino al massimo), passando dal nucleo del
      portatore come la vita di D421.
    I modificatori del costo che valevano al lancio (una passiva che lo riduce) non si rileggono: la differenza è
    fra le formule (scelta tecnica 5501). Scrive nella definizione `mana_corretto` [{risorsa, pagato_prima,
    pagato_ora, cambio}]: cambio + = tolto, − = restituito."""
    d = dict(u.definizione or {})
    mech = dict(d.get("mech") or {})
    combo = len(d.get("sfere") or []) > 1
    grado = _grado_del_costo(u)
    righe, costi = [], []
    for k in mech.get("costi") or []:
        k = dict(k) if isinstance(k, Mapping) else k
        if (isinstance(k, dict) and k.get("per", "lancio") == "lancio"
                and k.get("risorsa") not in ("stack", "cariche") and k.get("valore") is not None):
            scritto = rules.num(k["valore"])
            nuovo = rules.spell_cost(livello, combo) if scritto == rules.spell_cost(era, combo) else scritto
            prima = rules.costo_sul_grado(scritto, rules.fattore_del_costo(era, rules.livello_del_costo(era, [grado])))
            ora = rules.costo_sul_grado(nuovo, rules.fattore_del_costo(livello,
                                                                        rules.livello_del_costo(livello, [grado])))
            k["valore"] = rules.clean(nuovo)
            righe.append({"risorsa": k.get("risorsa"), "pagato_prima": rules.clean(prima),
                          "pagato_ora": rules.clean(ora), "cambio": rules.clean(ora - prima)})
        costi.append(k)
    if not righe:
        return
    mech["costi"] = costi
    d["mech"] = mech
    p = portatore_uso(db, u)
    if p is not None and any(r["cambio"] for r in righe):
        from . import engine as E  # import locale: il motore usa questo modulo
        from . import portatore_motore as PM
        cb, c = PM.carica(db, p, cid="solo", pezzi=PM.FUORI)
        st = PM.stato(db, [cb])
        cb = st["combattenti"].get(cb["id"], cb)  # il combattente dello stato, quello che il nucleo salva
        for r in righe:
            dove = E.risorsa_di(st, cb, r["risorsa"]) if r["cambio"] else None
            if dove is None:
                continue
            box, att, mx = dove
            v = rules.num(box.get(att)) - r["cambio"]
            massimo = box.get(mx)
            if massimo is not None and rules.num(massimo) > 0:
                v = min(rules.num(massimo), v)
            box[att] = max(0.0, v)
        PM.salva(db, st, [c])
    d["mana_corretto"] = righe
    u.definizione = d


def correggi_backlash(db: Session, u: UsoAbilita, avvenuto: bool | None) -> UsoAbilita:
    """Il Master dice se il backlash di un uso è avvenuto (D391): vero, falso, o vuoto (non si sa). Ciò che il
    programma aveva deciso resta in `calcolato`. **D395** (supera la scelta 5115): lo status della fascia segue la
    correzione, nella stessa chiamata: avvenuto → chi ha lanciato lo prende; non avvenuto (o non si sa) → si toglie.
    Un uso senza backlash registrato non ha nulla da correggere."""
    if not u.backlash:
        raise UsoNonValido("Questo uso non ha un backlash da correggere.")
    prima = u.backlash
    u.backlash = {**u.backlash, "avvenuto": None if avvenuto is None else bool(avvenuto)}
    _allinea_fascia(db, u, prima)
    _allinea_esito(db, u, prima)
    db.flush()
    return u


def _danno_di_prima(b: Mapping) -> float:
    """La vita che il backlash di quell'uso ha tolto a chi ha lanciato (D421). Un registro scritto prima di D421 non
    lo dice: allora il danno della fascia, se il backlash era avvenuto (l'«inerme» non si sa: scelta tecnica 5367)."""
    if "danno_applicato" in b:
        return rules.num(b.get("danno_applicato"))
    return rules.num((b.get("effetto") or {}).get("danno_valore")) if b.get("avvenuto") else 0.0


def _allinea_esito(db: Session, u: UsoAbilita, prima: Mapping) -> None:
    """**L'esito segue la correzione del Master, non solo lo status** (D421, TRIZ T7 delle prove al tavolo del 05/12,
    dopo D395). Se «è avvenuto» cambia:
    - **la vita di chi ha lanciato**: non avvenuto (o non si sa) → gli si restituisce la vita che il backlash gli
      aveva tolto (fino al massimo); avvenuto → la perde ora (il danno della fascia; con «inerme» va a 0), passando
      dal nucleo del portatore (carica → salva), come ogni cambio di vita;
    - **il lancio**: il registro dice che cosa l'incantesimo avrebbe fatto (`lancio`: 1 pieno, fra 0 e 1 ridotto,
      0 fallito) e `da_fare` dice al Master ciò che il programma non può rifare: gli effetti sui bersagli sono già
      avvenuti (o non avvenuti) e non si ripetono da soli.
    Scrive sul registro dell'uso `danno_applicato` e `correzione` {vita (il cambio, + restituita / − tolta),
    lancio, da_fare}."""
    b = dict(u.backlash or {})
    era, ora = bool(prima.get("avvenuto")), bool(b.get("avvenuto"))
    e = b.get("effetto") or {}
    l_prima = rules.num((prima.get("effetto") or {}).get("lancio", 1)) if era else 1.0
    l_ora = rules.num(e.get("lancio", 1)) if ora else 1.0
    if era == ora and l_prima == l_ora:
        return
    if era == ora:  # D438: stesso esito, un'altra fascia (il livello corretto): cambiano solo i bersagli
        b["correzione"] = {"vita": 0.0, "lancio": l_ora, "bersagli": _allinea_bersagli(db, b, l_prima, l_ora),
                           "da_fare": _da_fare_bersagli(b, l_prima, l_ora)}
        u.backlash = b
        return
    gia = _danno_di_prima(prima)
    p = portatore_uso(db, u)
    cambio = 0.0
    applicato = 0.0
    if p is not None:
        from . import portatore_motore as PM  # import locale: il nucleo usa questo modulo
        cb, c = PM.carica(db, p, cid="solo", pezzi=PM.FUORI)
        hp, massimo = rules.num(cb.get("hp")), rules.num(cb.get("hp_max"))
        if ora:
            nuovo = max(0.0, hp - rules.num(e.get("danno_valore")))
            if e.get("a_terra"):
                nuovo = 0.0
            applicato = hp - nuovo
        else:
            nuovo = min(massimo, hp + gia) if massimo > 0 else hp + gia
        cambio = nuovo - hp
        if cambio:
            cb["hp"] = nuovo
            PM.salva(db, PM.stato(db, [cb]), [c])
    b["danno_applicato"] = round(applicato, 6)
    b["correzione"] = {"vita": round(cambio, 6), "lancio": l_ora,
                       "bersagli": _allinea_bersagli(db, b, l_prima, l_ora),
                       "da_fare": _da_fare_bersagli(b, l_prima, l_ora)}
    u.backlash = b


def _allinea_bersagli(db: Session, b: Mapping, l_prima: float, l_ora: float) -> list[dict]:
    """**Gli effetti sui bersagli seguono la correzione** (D442, l'autore 05/12, estende D421): la vita che il lancio
    ha cambiato a ogni bersaglio (`bersagli_vita`, scritta al lancio) si porta a ciò che il lancio di adesso avrebbe
    fatto: cambio × (lancio di adesso / lancio di prima), fino al massimo e non sotto 0, passando dal nucleo del
    portatore come ogni cambio di vita. Un lancio prima fallito (0) non ha cambiato nulla da riscalare: lo dice
    `da_fare`. Ritorna [{nome, vita}] con il cambio fatto adesso."""
    if l_prima <= 0 or l_prima == l_ora:
        return []
    from . import portatore_motore as PM  # import locale: il nucleo usa questo modulo
    from . import status_istanze as SI
    out, righe = [], []
    for x in b.get("bersagli_vita") or []:
        delta = rules.num(x.get("vita"))
        p = SI.portatore(db, x.get("portatore") or {}) if x.get("portatore") else None
        voluto = delta / l_prima * l_ora
        righe.append({**x, "vita": round(voluto, 6)})  # ciò che il lancio ha cambiato, adesso
        if not delta or p is None:
            continue
        cb, c = PM.carica(db, p, cid="solo", pezzi=PM.FUORI)
        hp, massimo = rules.num(cb.get("hp")), rules.num(cb.get("hp_max"))
        nuovo = max(0.0, hp + voluto - delta)
        if massimo > 0:
            nuovo = min(massimo, nuovo)
        if nuovo != hp:
            cb["hp"] = nuovo
            PM.salva(db, PM.stato(db, [cb]), [c])
        out.append({"nome": x.get("nome") or "", "vita": round(nuovo - hp, 6)})
    if isinstance(b, dict) and righe:
        b["bersagli_vita"] = righe
    return out


def _da_fare_bersagli(b: Mapping, l_prima: float, l_ora: float) -> str | None:
    """Ciò che il programma non rifà da solo dopo una correzione (D442): un lancio prima fallito che ora riesce (gli
    effetti non sono mai avvenuti) e gli status messi o non messi ai bersagli."""
    if l_prima == l_ora:
        return None
    if l_prima <= 0 < l_ora:
        return ("L'incantesimo prima era fallito e ora riesce: i suoi effetti sui bersagli non sono mai avvenuti, "
                "applicali a mano se serve.")
    if l_ora <= 0:
        return ("L'incantesimo ora fallisce: la vita dei bersagli è tornata com'era; gli status che aveva messo "
                "toglili a mano se serve.")
    return None


def _fascia_applicata(b: Mapping) -> int | None:
    """Lo status della fascia che quell'uso ha messo addosso a chi ha lanciato. Un registro scritto prima di D395 non
    lo dice: allora è la fascia, se il programma aveva deciso che il backlash era avvenuto (il motore la applicava)."""
    if "fascia_applicata" in b:
        return b["fascia_applicata"]
    return b.get("fascia") if b.get("calcolato") and b.get("tiro") is not None else None


def _allinea_fascia(db: Session, u: UsoAbilita, prima: Mapping) -> None:
    """**Lo status della fascia segue la correzione del Master** (D395). Voluto: la fascia del backlash se è avvenuto,
    nessuna altrimenti. Se è diverso da quello che l'uso aveva messo addosso, a chi ha lanciato (il portatore
    dell'istanza usata) si toglie quello di prima (l'istanza con quell'origine: l'abilità di quest'uso) e si mette
    quello nuovo, con la durata suggerita dallo status e l'abilità come origine (veicolo «abilità»). Il danno della
    fascia non si rifà né si restituisce: la vita la corregge il Master."""
    b = dict(u.backlash or {})
    ora = _fascia_applicata(prima)
    voluta = b.get("fascia") if b.get("avvenuto") else None
    if voluta == ora:
        b["fascia_applicata"] = ora
        u.backlash = b
        return
    r = db.get(PgAbilita, u.istanza_id) if u.istanza_id is not None else None
    p = portatore_uso(db, u)  # D401: di un uso improvvisato, chi ha lanciato
    from . import status_istanze as SI  # import locale: status_istanze usa il motore
    if p is not None and ora is not None:
        tolta = db.scalars(select(StatusIstanza).filter_by(**SI.chiave_di(p))
                           .where(StatusIstanza.status_id == ora, StatusIstanza.origine_pg_abilita_id == u.istanza_id)
                           .order_by(StatusIstanza.applicata_at.desc(), StatusIstanza.id.desc())).first()
        if tolta is not None:
            SI.rimuovi(db, tolta)
    messa = None
    d = ST.definizione(ST.per_scontro(db), voluta) if voluta is not None else None
    if p is not None and d:
        chi = {f"usata_da_{k}": v for k, v in SI.chiave_di(p).items()}
        SI.applica(db, p, voluta, durata_s=d.get("durata_suggerita_s") or None, veicolo="abilita",
                   origine_pg_abilita_id=u.istanza_id, origine_voce_id=r.abilita_id if r is not None else None, **chi)
        messa = voluta
    b["fascia_applicata"] = messa
    u.backlash = b


def backlash_out(db: Session, b: Mapping | None) -> dict | None:
    """Il backlash di un uso come si mostra (D391): senza gli ingressi del calcolo, con il nome della fascia letto
    adesso dal catalogo (lo status, per id)."""
    if not b:
        return None
    out = {k: v for k, v in b.items() if k not in ("ingressi", "bersagli_vita")}  # D442: la vita dei bersagli è dato
    v = db.get(Voce, b.get("fascia")) if isinstance(b.get("fascia"), int) else None
    out["fascia_nome"] = v.nome if v is not None else None
    return out


def annulla(db: Session, scontro_id: int, restano: Iterable[int]) -> list[int]:
    """«Annulla» in uno scontro: gli usi di quello scontro che lo stato tornato indietro non conosce si tolgono, e le
    loro istanze contano un uso in meno. Ritorna gli id tolti."""
    tieni = set(restano)
    via = [u for u in db.scalars(select(UsoAbilita).where(UsoAbilita.scontro_id == scontro_id)) if u.id not in tieni]
    for u in via:
        r = db.get(PgAbilita, u.istanza_id) if u.istanza_id is not None else None
        nodi = list(db.scalars(select(UsoNodo).where(UsoNodo.uso_id == u.id)))
        if r is not None:
            for x in _contate(db, r, [n.istanza_id for n in nodi]):
                PA.segna_uso(db, x, -1)
        elif u.istanza_id is None:  # D401: un uso improvvisato ha contato solo i nodi delle sue sfere
            for x in (db.get(PgAbilita, n.istanza_id) for n in nodi):
                if x is not None:
                    PA.segna_uso(db, x, -1)
        for n in nodi:
            db.delete(n)
        db.flush()
        db.delete(u)
    db.flush()
    return [u.id for u in via]


def _uso_out(db: Session, u: UsoAbilita, nomi: Mapping[int, str]) -> dict:
    nodi = list(db.scalars(select(UsoNodo.istanza_id).where(UsoNodo.uso_id == u.id).order_by(UsoNodo.istanza_id)))
    return {"id": u.id, "istanza_id": u.istanza_id, "scontro_id": u.scontro_id, "turno": u.turno,
            # D401: un uso improvvisato porta chi ha lanciato e la definizione in linea
            **({"improvvisato": True} if e_improvvisato(u) else {}),
            # B2 del 05/12: l'attacco base o l'uso di un oggetto fuori dagli scontri
            **({"gesto": u.definizione[GESTO]} if u.istanza_id is None and not e_improvvisato(u) else {}),
            **({"definizione": definizione_di(u),
                "portatore": {k: v for k, v in (("pg_id", u.pg_id), ("npc_id", u.npc_id),
                                                ("creatura_id", u.creatura_id)) if v is not None}}
               if u.istanza_id is None else {}),
            "bersagli": u.bersagli or [], "insieme_a": u.insieme_a or [], "esito": u.esito or "", "at": u.at,
            "grado": u.grado, "livello_lancio": u.livello_lancio, "overcast": bool(u.overcast),
            "overcast_calcolato": bool(u.overcast_calcolato), "usata_da": u.usata_da,
            "backlash": backlash_out(db, u.backlash),
            "nodi": [{"istanza_id": n, "nome": nomi.get(n, "")} for n in nodi]}


def _nomi_istanze(db: Session, ids: Iterable[int]) -> dict[int, str]:
    ids = set(ids)
    if not ids:
        return {}
    out = {}
    for r in db.scalars(select(PgAbilita).where(PgAbilita.id.in_(ids))):
        out[r.id] = AB.per_id(db, r.abilita_id).voce.nome
    return out


def uso_out(db: Session, u: UsoAbilita) -> dict:
    nodi = list(db.scalars(select(UsoNodo.istanza_id).where(UsoNodo.uso_id == u.id)))
    return _uso_out(db, u, _nomi_istanze(db, [*nodi, *([u.istanza_id] if u.istanza_id is not None else [])]))


def improvvisati_di(db: Session, p: Portatore, limite: int = 50) -> list[dict]:
    """Gli usi improvvisati del portatore (D401), dal più recente: ciò che si può consolidare (D404)."""
    righe = list(db.scalars(select(UsoAbilita).where(UsoAbilita.portatore_id == p.portatore_id,
                                                     UsoAbilita.istanza_id.is_(None))
                            .order_by(UsoAbilita.id.desc()).limit(max(1, min(200, limite)) * 2)))
    return [uso_out(db, u) for u in righe if e_improvvisato(u)][:max(1, min(200, limite))]


def storico(db: Session, r: PgAbilita, limite: int = 50) -> list[dict]:
    """Gli ultimi usi **registrati su quell'istanza**, dal più recente: il materiale su cui il Master costruisce la
    specializzazione (D2), di quella sola istanza (D62). Sono gli usi eseguiti con lei come nodo del paradigma (anche
    di un'altra abilità: l'incantesimo lanciato con questa conoscenza di sfera, D64) e, se non è una skill, i suoi.
    Di ognuno i nodi del paradigma, con il nome letto adesso dal catalogo.
    Per un livello concesso (D81) è lo storico della sua istanza personale: vuoto finché non è mai stata usata.
    **Per un nodo padroneggiato (D100) è lo storico di tutti i suoi percorsi**: quello dei percorsi fusi si
    conserva, sulle loro righe. Chi indica un percorso fuso legge il suo solo storico (il materiale per la sua
    passiva)."""
    r = PA.personale_di(db, r)
    if r is None:
        return []
    ids = {g.id for g in PA.percorsi(db, r)} if r.fuso_in_id is None else {r.id}
    come_nodo = select(UsoNodo.uso_id).where(UsoNodo.istanza_id.in_(ids))
    candidati = list(db.scalars(select(UsoAbilita).where(UsoAbilita.istanza_id.in_(ids) | UsoAbilita.id.in_(come_nodo))
                                .order_by(UsoAbilita.id.desc()).limit(1000)))
    righe = []
    for u in candidati:
        if u.istanza_id in ids and not ids & {x.id for x in _contate(db, db.get(PgAbilita, u.istanza_id), list(db.scalars(
                select(UsoNodo.istanza_id).where(UsoNodo.uso_id == u.id))))}:
            continue  # una skill eseguita con un'altra sua specializzazione: l'uso è di quella
        righe.append(u)
        if len(righe) >= max(1, min(200, limite)):
            break
    ids = list(db.scalars(select(UsoNodo.istanza_id).where(UsoNodo.uso_id.in_([u.id for u in righe])))) if righe else []
    nomi = _nomi_istanze(db, ids)
    return [_uso_out(db, u, nomi) for u in righe]


# ---------------------------------------------------------------- i nodi allegati a un tiro (D10)

def allega(db: Session, tiro: Roll, p: Portatore, voci: Iterable[Mapping[str, Any]]) -> list[RollNodo]:
    """Allega a un tiro i bonus che vengono da abilità del personaggio: `voci` = [{istanza_id, mod, testo}]. Ogni
    voce è un nodo. Vale la regola di D10: più nodi **dello stesso albero** si allegano insieme solo se ciascuno è
    padroneggiato. Nodi di alberi diversi sono abilità diverse allegate allo stesso tiro, come è sempre stato
    possibile."""
    voci = [dict(v) for v in voci]
    if not voci:
        return []
    visti: dict[int, list[PgAbilita]] = {}
    righe = []
    for v in voci:
        r = PA.istanza(db, v.get("istanza_id"))
        if r is None or PA.chiave_di(p) != {k: getattr(r, k) for k in PA.chiave_di(p)}:
            raise UsoNonValido(f"{p.name} non conosce l'abilità allegata al tiro.")
        if any(r.id == x.id for gruppo in visti.values() for x in gruppo):
            raise UsoNonValido("La stessa abilità è allegata due volte al tiro.")
        # lo stesso albero = la stessa abilità di base, con qualunque sua istanza (D62)
        visti.setdefault(PA.radice_di(db, r).abilita_id, []).append(r)
        righe.append((r, v))
    for gruppo in visti.values():
        if len({r.abilita_id for r in gruppo}) > 1:
            debole = next((r for r in gruppo if not PA.padroneggiato(db, r)), None)
            if debole is not None:
                a = AB.per_id(db, debole.abilita_id)
                raise UsoNonValido(f"«{a.voce.nome}» è al grado {PA.grado_nodo(debole)} e non è padroneggiato (serve il "
                                   f"grado {PA.x_di(a)}): più nodi dello stesso albero si combinano solo se ciascuno è "
                                   "padroneggiato.")
    out = []
    for r, v in righe:
        n = RollNodo(roll_id=tiro.id, istanza_id=r.id, mod=int(v.get("mod") or 0), testo=str(v.get("testo") or "").strip()[:200])
        db.add(n)
        out.append(n)
    db.flush()
    return out


def allegati(db: Session, roll_ids: Iterable[int]) -> dict[int, list[dict]]:
    """I nodi allegati a quei tiri: {roll_id: [{istanza_id, abilita_id, nome, grado, mod, testo}]}. Il nome e il grado
    si leggono adesso dal catalogo e dall'istanza."""
    ids = list(roll_ids)
    if not ids:
        return {}
    out: dict[int, list[dict]] = {}
    for n in db.scalars(select(RollNodo).where(RollNodo.roll_id.in_(ids)).order_by(RollNodo.roll_id, RollNodo.istanza_id)):
        r = db.get(PgAbilita, n.istanza_id)
        a = AB.per_id(db, r.abilita_id)
        out.setdefault(n.roll_id, []).append({"istanza_id": r.id, "abilita_id": r.abilita_id, "nome": a.voce.nome,
                                              "grado": PA.grado_abilita(db, r), "mod": n.mod, "testo": n.testo})
    return out
