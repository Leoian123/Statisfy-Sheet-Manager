"""**Import ed export JSON del catalogo** (D355). Solo il Master, dalle rotte di routers/catalogo_json.py.

L'export scrive tutto il catalogo in un file JSON con una versione di formato; l'import lo rilegge, prima in **prova a
secco** (che cosa crea, che cosa cambia, che cosa non trova, gli errori di ogni voce), poi lo applica in una
transazione sola. Serve a inserire i dati in blocco (anche con un agente) e a portare sul server il catalogo scritto
in sviluppo, che D59 azzera al rilascio.

**Riferimenti per nome.** Nel file una voce ne indica un'altra con `{"tipo", "sottotipo"?, "nome", "id"?}`: tipo e
nome (più il sottotipo delle abilità) bastano, perché nel catalogo il nome è unico per tipo. L'`id` è solo un aiuto
per chi legge: l'import risolve per nome e per alias (D6) e non lo usa mai, perché in un altro DB lo stesso id è di
un'altra voce. Una voce indicata che non c'è nasce **abbozzo** (D6), con il solo nome.

**Che cosa è catalogo** (scelta 4501): le voci di ogni tipo tranne le organizzazioni (`regno`, istanze: D329), la
tabella propria del tipo (`statistica`, `status`, `abilita`…), le righe che appartengono a una voce (`SATELLITI`:
alias, flag, modificatori, concessioni, rigenerazioni, compatibilità fra sfere…), le combinazioni fra status e le
regole del Master. Mai PG, PNG, istanze, scontri, missioni: un test controlla che ogni tabella dei modelli stia in
`CATALOGO` o in `FUORI`, così una tabella nuova obbliga a scegliere.

**Il formato** (versione 1):

    {"formato": "statisfy-catalogo", "versione": 1, "esportato_at": "…",
     "voci": [{"tipo", "sottotipo"?, "nome", "id"?, "descrizione"?, "stato"?, "x_ciclo"?, "alias"?: [testi],
               "dati"?: {colonna: valore}, "righe"?: {tabella: [{colonna: valore}]}}],
     "combinazioni_status": [{"status_a_id": rif, "status_b_id": rif, "risultato_id": rif | null}],
     "regole": {chiave: numero},
     "derivate": [{"chiave", "nome", "formato", "formula", "parametri", "tetto", …}],
     "tabelle": [{"chiave", "nome", "righe": [{…}]}]}

Le derivate (D412) e le tabelle di nomi (D462: gradi di potere, profili del bottino, zone magiche, linee di potere,
metamagie) viaggiano per chiave, come le regole: l'import le crea o le aggiorna, mai le toglie. Le
rarità e gli slot sono voci (D534); un file di prima, con la sezione `rarita` e le rarità indicate per chiave, si
importa ancora.

Le colonne hanno i nomi del DB; una colonna che indica una voce vale un riferimento, una formula vale la formula
intera (`{"base", "fonte", "termini": [...]}`). Dentro i campi JSON (la meccanica di un'abilità) un `voce:<id>` e
uno `status_id` diventano `{"$voce": rif, "$forma": "voce:"}`. **Un campo assente non si tocca**: aggiornare una voce
con un file che ne dice solo il nome non cancella nulla; una tabella di `righe` presente invece diventa esattamente
quella del file (le righe che c'erano e non ci sono più si tolgono).
"""
from __future__ import annotations

import json
import math
import re
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import JSON, Boolean, Float, Integer, String, Table, and_, delete, func, insert, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import catalogo, mech, modificatori, oggetti, regole, tipi_voce
from . import derivate as DV
from . import rarita as RA
from . import tabelle_nomi as TN
from . import voci_guadagno as VG
from .db import Base
from .models import _STATI_VOCE, _TIPI_VOCE

FORMATO = "statisfy-catalogo"
VERSIONE = 1
MODI = ("aggiorna", "salta")
VOCI_MAX = 20000

# Le voci di questi tipi sono istanze, non catalogo: le organizzazioni (D329) con membri, ranghi e seggi. Si possono
# indicare (un requisito «cittadinanza di …»), ma non si esportano né nascono come abbozzi.
TIPI_FUORI = ("regno",
              "pezzo", "progetto")  # D645, D669 (revisione 0159): nascono al tavolo, come le opere

# La tabella propria di ogni tipo che ne ha una (chiave primaria `voce_id`). Le altre voci (contesto escluso, che ha
# la sua tabella vuota) sono solo `voce`: forma di governo, tipo di relazione, legge di successione, misura, piano,
# tipo di organizzazione.
TIPATE = ("statistica", "contesto", "risorsa", "sfera", "dominio", "dio", "status", "creatura", "categoria_oggetto",
          "oggetto", "categoria_skill", "abilita", "titolo", "talento", "classe", "razza", "tipo_possedimento",
          "scala_reputazione", "calendario", "preset", "tipo_legame", "rarita", "slot",
          "ambiente", "categoria_bottino", "modo_acquisizione", "rapporto_razze",
          "voce_guadagno",  # D610 (revisione 0154)
          "qualita")  # D647 (revisione 0158)

# Le righe che appartengono a una voce: {tabella: colonna della voce a cui appartengono}. Aggiornare la voce
# riscrive le sue righe di ogni tabella presente nel file.
SATELLITI = {
    "voce_flag": "voce_id",
    "voce_etichetta": "voce_id",  # D477 (revisione 0109): le etichette che una voce porta
    "risorsa_rigenerazione": "risorsa_id",
    "sfera_compatibilita": "sfera_id",
    "status_alla_scadenza": "status_id",
    "status_mostra": "status_id",  # D717 (revisione 0179)
    "status_genitore": "status_id",
    "specie_statistica": "creatura_id",
    "specie_mossa": "creatura_id",  # D706 (revisione 0172): che cosa preferisce usare
    "categoria_oggetto_genitore": "categoria_id",
    "oggetto_categoria": "oggetto_id",
    "oggetto_slot": "oggetto_id",
    "oggetto_requisito": "oggetto_id",
    "oggetto_insegna": "oggetto_id",  # D699 (revisione 0167)
    "materiale_riga": "oggetto_id",  # D705 (revisione 0171)
    "oggetto_parte": "oggetto_id",  # D507 (revisione 0122): le parti del testo di un oggetto
    "incantesimo_sfera": "abilita_id",
    "abilita_genitore": "abilita_id",
    "abilita_dato": "abilita_id",
    "aggiunta_status": "abilita_id",
    "eccezione_status": "abilita_id",
    "modificatore": "voce_id",
    "concessione": "fonte_id",
    "fonte_statistica": "fonte_id",
    "misura_modificatore": "fonte_id",
    "abilita_compatibilita": "abilita_id",  # D643 (revisione 0159): quanto un'abilità aiuta un'altra
    "fascia_reputazione": "scala_id",
    "requisito_ingresso": "tipo_id",
    "calendario_mese": "calendario_id",
    "calendario_giorno": "calendario_id",
    "calendario_era": "calendario_id",
    "calendario_luna": "calendario_id",  # D510 (revisione 0124): le lune di un calendario
    # D515 (revisione 0126): ciò che un preset dei PNG porta e dove si applica (le righe che indicano
    # un'organizzazione o un possedimento sono dati del mondo: non viaggiano)
    "preset_pezzo": "preset_id",
    "preset_ambito": "preset_id",
}
# Le derivazioni fra voci dello stesso tipo, dove un giro non ha senso: {nome: [(tabella, figlia, madre)]}
DERIVAZIONI = {
    "Status": [("status", "voce_id", "parent_id"), ("status_genitore", "status_id", "genitore_id")],
    "Abilità": [("abilita", "voce_id", "deriva_da_id"), ("abilita_genitore", "abilita_id", "genitore_id")],
    "Categorie di oggetti": [("categoria_oggetto_genitore", "categoria_id", "genitore_id")],
    "Classi": [("classe", "voce_id", "parent_id")],
    "Domini": [("dominio", "voce_id", "genitore_id")],
    "Preset dei PNG": [("preset", "voce_id", "eredita_id")],
}
# Il resto del catalogo: le voci, gli alias, le formule (dentro chi le usa), le combinazioni fra status (una sezione
# a sé: l'ordine dei due status dipende dagli id, D12) e le regole del Master.
ALTRE = ("voce", "voce_alias", "formula", "formula_termine", "status_combinazione", "regola", "derivata",
         "tabella_nomi")
CATALOGO = frozenset((*TIPATE, *SATELLITI, *ALTRE))
# Tutto ciò che non è catalogo: lo stato dei portatori e del tavolo, le organizzazioni, le missioni, la Forgia.
FUORI = frozenset((
    "users", "admin_log", "revoked_tokens", "invito", "rientro", "campaigns", "fascia_vita", "talento_livello", "characters", "npcs", "issues", "forge_entries", "incontro_bottino", "offerta_dono", "razza_evento", "scontri",
    "rolls", "roll_requests", "journal_entries", "tickets", "legami", "segreti_legami", "mappa_disposizioni",
    "mappa_persone", "pg_statistica", "pg_risorsa", "creatura_istanza", "status_istanza",
    "status_istanza_aggiunta", "oggetto_istanza", "portatore", "pg_abilita", "particolarita", "uso_abilita", "ricarica",
    "passiva_spesa", "tratto_scatto", "uso_nodo", "roll_nodo", "consegna", "insight", "pg_titolo", "roll_titolo", "roll_oggetto", "roll_rettifica", "offerta", "offerta_voce",
    "pg_talento", "devozione", "roll_talento", "pg_classe", "dono_statistica",
    "missione", "missione_allegato", "missione_partecipazione", "missione_membro", "missione_obiettivo",
    "missione_finale", "missione_condizione", "missione_ricompensa", "missione_offerta",
    "missione_report", "missione_reputazione",
    "regno", "regno_popolo", "regno_culto", "regno_mercato", "possedimento_mercato", "regno_cambio", "regno_relazione", "possedimento",
    "possedimento_misura", "possedimento_posizione", "vassallaggio", "seggio", "seggio_elettore", "rango",
    "appartenenza", "reputazione", "reputazione_evento", "innesco", "regno_evento", "visione", "porzione", "tempo_vissuto", "istantanea",
    "sessione_tavolo", "routine", "routine_passo", "routine_esito", "esemplare_mossa", "routine_compagno", "routine_passo_pet", "libro_aperto", "libro_aperto_colpo", "routine_esito_uso", "routine_esito_risorsa", "routine_esito_preda", "routine_esito_bottino", "slot_grimorio", "incantesimo_visto",
    "sessione_presenza", "ricompensa",  # D406, D408 (revisione 0100)
    "regola_cambio",  # D419 (revisione 0102): la traccia dei cambi di regola, non catalogo
    "tocco_tempo", "contatto_tempo", "evento_partecipante",  # D468–D474 (revisione 0108): stato del tempo asincrono
    "avviso_combinazione",  # D490 (revisione 0113): indica un regno, che è un'istanza (D329) come gli altri pezzi dei regni
    "novita_vista", "novita",  # D497 (revisione 0116): ciò che il giocatore ha visto e le sue novità, stato del tavolo
    "missione_offerta_png",  # D509 (revisione 0123): la missione offerta da un PNG, stato come le altre missione_*
    "terreno_caccia", "terreno_specie", "terreno_branco", "terreno_vinte",  # D707 (revisione 0172): dove nascono i mostri, dati del mondo
    "mezzo_viaggio", "distanza",  # D510 (revisione 0124): le strade fra i possedimenti, dati del mondo come loro
    "png_incontrato",  # D586 (revisione 0144): i PNG che un PG ha incontrato, stato del tavolo
    "ricordo",  # D587 (revisione 0145): ciò che un PG o un PNG ha visto, stato del tavolo
    "png_alias",  # D508 (revisione 0125): gli altri nomi di un PNG, stato del portatore come il suo nome
    "mappa_posizione",  # D533 (revisione 0133): dove un utente ha messo i nodi della mappa dei legami
    "npc_preset", "npc_spunto",  # D515 (revisione 0126): da quali preset è nato un PNG e i suoi spunti, stato
    "scambio_riga",  # D619 (revisione 0150): le righe del prezzo di uno scambio avvenuto
    "pressione", "pressione_ritocco",  # D607 (revisione 0153): la pressione dei mercati e le sue correzioni
    "costo_medio",  # D610 (revisione 0154): il costo di ciò che ognuno ha, una memoria del registro
    "innesco_mercato", "innesco_misura",  # D641 (revisione 0156): ciò che un evento concede ai luoghi, come l'innesco
    "opera", "opera_pezzo", "opera_passa",  # D682 (revisione 0158): ciò che si crea al tavolo; le loro voci non si esportano
    # D643–D671 (revisione 0159): i pezzi e i progetti del tavolo, e i lavori
    "pezzo", "pezzo_ausiliaria", "pezzo_effetto", "progetto", "progetto_pezzo", "progetto_requisito", "progetto_versione",
    "materiale_richiesto", "lavoro", "lavoro_pezzo", "lavoro_forza", "lavoro_influsso", "passaggio", "conoscenza", "conoscenza_riga",
    "movimento", "scambio",  # D609 (revisione 0149): il registro dei movimenti e gli scambi avvenuti, stato del tavolo
))

_VOCE_RE = re.compile(r"^(#?voce:)(\d+)$")
_SENZA = ("created_at", "updated_at", "version")  # colonne di servizio: non viaggiano
_NEL_FILE = {"derivata_id": "derivata"}  # D533: nel DB per id, nel file per chiave, con il nome di sempre
_CAMPI_VOCE = ("descrizione", "stato", "x_ciclo", "alias", "dati", "righe")
_CHIAVI_VOCE = frozenset(("tipo", "sottotipo", "nome", "id", *_CAMPI_VOCE))


class FileNonValido(ValueError):
    """Il file non è un export del catalogo (formato, versione, struttura)."""


class _Errore(ValueError):
    """L'errore di una voce: la voce non si importa, le altre sì (nella prova)."""


def _t(nome: str) -> Table:
    return Base.metadata.tables[nome]


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _fk(col) -> str | None:
    """La tabella a cui punta una colonna, se è una foreign key."""
    for fk in col.foreign_keys:
        return fk.column.table.name
    return None


def _e_voce(tabella: str | None) -> bool:
    return tabella == "voce" or tabella in TIPATE or tabella == "regno"


def _surrogata(t: Table) -> bool:
    pk = list(t.primary_key.columns)
    return len(pk) == 1 and pk[0].name == "id"


def _fuori_catalogo(col) -> bool:
    """Una colonna che punta fuori dal catalogo (una missione, un regno-istanza, un utente): nel catalogo è vuota."""
    dest = _fk(col)
    return dest is not None and dest not in CATALOGO and dest != "users"


def _colonne(t: Table, *, salta: tuple[str, ...] = ()) -> list:
    """Le colonne che viaggiano nel file: niente id surrogato, colonne di servizio, utenti, riferimenti fuori."""
    out = []
    for c in t.columns:
        if c.name in salta or c.name in _SENZA or (c.name == "id" and _surrogata(t)):
            continue
        if _fk(c) == "users" or _fuori_catalogo(c):
            continue
        out.append(c)
    return out


def _sat_righe_ok(t: Table):
    """Il filtro delle righe di catalogo di una tabella di righe: chi punta fuori dal catalogo (la concessione di una
    missione, il requisito di un'organizzazione precisa) non è catalogo."""
    conds = [c.is_(None) for c in t.columns if _fuori_catalogo(c)]
    return and_(*conds) if conds else None


def _canonico(x: Any) -> str:
    return json.dumps(_senza_id(x), sort_keys=True, ensure_ascii=False)


def _senza_id(x: Any) -> Any:
    """Lo stesso valore senza gli `id` d'aiuto: due export di DB diversi si confrontano così."""
    if isinstance(x, dict):
        return {k: _senza_id(v) for k, v in x.items() if k != "id"}
    if isinstance(x, list):
        return [_senza_id(v) for v in x]
    return x


# ---------------------------------------------------------------- l'indice delle voci

class _Indice:
    """Le voci del DB per id e per nome (con gli alias), aggiornato con quelle che l'import crea."""

    def __init__(self, db: Session):
        self.per_id: dict[int, tuple[str, str, str]] = {}
        self.per_nome: dict[tuple[str, str, str], int] = {}
        self.per_alias: dict[tuple[str, str, str], int] = {}
        for vid, tipo, sott, nome, nn in db.execute(select(_t("voce").c.id, _t("voce").c.tipo, _t("voce").c.sottotipo,
                                                           _t("voce").c.nome, _t("voce").c.nome_norm)):
            self.per_id[vid] = (tipo, sott or "", nome)
            self.per_nome[(tipo, sott or "", nn)] = vid
        v, a = _t("voce"), _t("voce_alias")
        for vid, tipo, sott, tn in db.execute(select(a.c.voce_id, v.c.tipo, v.c.sottotipo, a.c.testo_norm)
                                              .join(v, v.c.id == a.c.voce_id)):
            self.per_alias.setdefault((tipo, sott or "", tn), vid)

    def aggiungi(self, vid: int, tipo: str, sott: str, nome: str) -> None:
        self.per_id[vid] = (tipo, sott, nome)
        self.per_nome[(tipo, sott, catalogo.norm(nome))] = vid

    def togli(self, vid: int) -> None:
        tipo, sott, nome = self.per_id.pop(vid)
        self.per_nome.pop((tipo, sott, catalogo.norm(nome)), None)

    def rif(self, vid: int) -> dict | None:
        if vid not in self.per_id:
            return None
        tipo, sott, nome = self.per_id[vid]
        return {"tipo": tipo, **({"sottotipo": sott} if sott else {}), "nome": nome, "id": vid}

    def trova(self, tipo: str, sott: str | None, nome: str) -> list[int]:
        """Gli id con quel nome (o alias) per quel tipo; con `sott` None, in ogni sottotipo."""
        n = catalogo.norm(nome)
        sotti = [sott] if sott is not None else sorted({k[1] for k in self.per_nome if k[0] == tipo}
                                                       | {k[1] for k in self.per_alias if k[0] == tipo} | {""})
        trovati = []
        for s in sotti:
            vid = self.per_nome.get((tipo, s, n))
            if vid is None:
                vid = self.per_alias.get((tipo, s, n))
            if vid is not None and vid in self.per_id:
                trovati.append(vid)
        return trovati


# ---------------------------------------------------------------- export

class _Esporta:
    def __init__(self, db: Session, ix: _Indice | None = None):
        self.db = db
        self.ix = ix if ix is not None else _Indice(db)
        self.formule: dict[int, dict] = {}
        ft = _t("formula_termine")
        termini: dict[int, list[dict]] = {}
        for r in db.execute(select(ft).order_by(ft.c.id)).mappings():
            termini.setdefault(r["formula_id"], []).append(
                {c.name: self.valore(c, r[c.name]) for c in _colonne(ft, salta=("formula_id",))})
        for r in db.execute(select(_t("formula"))).mappings():
            self.formule[r["id"]] = {"base": r["base"], "fonte": r["fonte"], "termini": termini.get(r["id"], [])}

    def valore(self, col, v: Any) -> Any:
        if v is None:
            return None
        dest = _fk(col)
        if dest == "formula":
            return self.formule.get(v)
        if _e_voce(dest):
            return self.ix.rif(v)
        if dest == "derivata":
            return self.db.scalar(select(_t("derivata").c.chiave).where(_t("derivata").c.id == v))
        if isinstance(col.type, JSON):
            return self.json(v)
        return v

    def derivate(self) -> list[dict]:
        """B5 (mappa A001): le derivate, con le statistiche che la formula indica per id (`{"stat": 12}`) come
        riferimento (`{"$voce": rif}`): l'id del database di partenza non vale in un altro."""
        def rif(x: Any) -> Any:
            if isinstance(x, dict):
                return {k: ({"$voce": self.ix.rif(v)} if k == "stat" and isinstance(v, int) and not isinstance(v, bool)
                            and v in self.ix.per_id else rif(v)) for k, v in x.items()}
            if isinstance(x, list):
                return [rif(v) for v in x]
            return x
        return [{k: (rif(v) if k in ("formula", "tetto") else v) for k, v in d.items()} for d in DV.esporta(self.db)]

    def json(self, x: Any, chiave: str | None = None) -> Any:
        if isinstance(x, dict):
            return {k: self.json(v, k) for k, v in x.items()}
        if isinstance(x, list):
            return [self.json(v) for v in x]
        if isinstance(x, str):
            m = _VOCE_RE.match(x)
            if m and int(m.group(2)) in self.ix.per_id:
                return {"$voce": self.ix.rif(int(m.group(2))), "$forma": m.group(1)}
            return x
        if chiave == "status_id" and isinstance(x, int) and not isinstance(x, bool) and x in self.ix.per_id:
            return {"$voce": self.ix.rif(x)}
        return x

    def righe(self, tabella: str, owner: str, ids: list[int]) -> dict[int, list[dict]]:
        t = _t(tabella)
        q = select(t).where(t.c[owner].in_(ids))
        filtro = _sat_righe_ok(t)
        if filtro is not None:
            q = q.where(filtro)
        cols = _colonne(t, salta=(owner,))
        out: dict[int, list[dict]] = {}
        for r in self.db.execute(q.order_by(*t.primary_key.columns)).mappings():
            out.setdefault(r[owner], []).append({_NEL_FILE.get(c.name, c.name): self.valore(c, r[c.name]) for c in cols})
        for lista in out.values():
            lista.sort(key=_canonico)
        return out

    def voci(self, ids: list[int] | None = None) -> list[dict]:
        v = _t("voce")
        q = select(v).where(v.c.tipo.not_in(TIPI_FUORI),
                            v.c.id.not_in(select(_t("opera").c.oggetto_id)))  # D682: le opere sono del tavolo
        if ids is not None:
            q = q.where(v.c.id.in_(ids))
        righe_voce = list(self.db.execute(q).mappings())
        ids = [r["id"] for r in righe_voce]
        alias: dict[int, list[str]] = {}
        for vid, testo in self.db.execute(select(_t("voce_alias").c.voce_id, _t("voce_alias").c.testo)
                                          .where(_t("voce_alias").c.voce_id.in_(ids)).order_by(_t("voce_alias").c.id)):
            alias.setdefault(vid, []).append(testo)
        dati: dict[int, dict] = {}
        for tipo in TIPATE:
            t = _t(tipo)
            cols = _colonne(t, salta=("voce_id", "sottotipo"))
            for r in self.db.execute(select(t).where(t.c.voce_id.in_(ids))).mappings():
                dati[r["voce_id"]] = {c.name: self.valore(c, r[c.name]) for c in cols}
        righe: dict[int, dict[str, list]] = {}
        for tabella, owner in SATELLITI.items():
            for vid, lista in self.righe(tabella, owner, ids).items():
                righe.setdefault(vid, {})[tabella] = lista
        out = []
        for r in righe_voce:
            vid = r["id"]
            d: dict[str, Any] = {"tipo": r["tipo"], **({"sottotipo": r["sottotipo"]} if r["sottotipo"] else {}),
                                 "nome": r["nome"], "id": vid, "descrizione": r["descrizione"], "stato": r["stato"],
                                 "x_ciclo": r["x_ciclo"], "alias": alias.get(vid, [])}
            if vid in dati and dati[vid]:
                d["dati"] = dati[vid]
            if vid in righe:
                d["righe"] = dict(sorted(righe[vid].items()))
            out.append(d)
        ordine = {t: i for i, t in enumerate(_TIPI_VOCE)}
        out.sort(key=lambda d: (ordine.get(d["tipo"], 99), d.get("sottotipo", ""), catalogo.norm(d["nome"])))
        return out

    def combinazioni(self) -> list[dict]:
        t = _t("status_combinazione")
        cols = _colonne(t)
        out = [{c.name: self.valore(c, r[c.name]) for c in cols} for r in self.db.execute(select(t)).mappings()]
        return sorted(out, key=_canonico)

    def regole(self) -> dict[str, float]:
        return {k: v for k, v in self.db.execute(select(_t("regola").c.chiave, _t("regola").c.valore)
                                                 .order_by(_t("regola").c.chiave))}


def esporta(db: Session) -> dict:
    """Tutto il catalogo, nel formato del modulo."""
    e = _Esporta(db)
    return {"formato": FORMATO, "versione": VERSIONE, "esportato_at": _ora(), "voci": e.voci(),
            "combinazioni_status": e.combinazioni(), "regole": e.regole(),
            "derivate": e.derivate(), "tabelle": TN.esporta(db)}


def uguali(a: dict, b: dict) -> bool:
    """Due export dicono lo stesso catalogo (salvo gli id e la data)."""
    return all(_senza_id(a.get(k)) == _senza_id(b.get(k))
               for k in ("voci", "combinazioni_status", "regole", "derivate", "tabelle"))


# ---------------------------------------------------------------- import

def _nome_di(d: dict) -> str:
    return f"{d.get('tipo', '?')} «{d.get('nome', '?')}»"


def _messaggio(ex: Exception) -> str:
    if isinstance(ex, IntegrityError):
        testo = str(ex.orig) if ex.orig is not None else str(ex)
        m = re.search(r"UNIQUE constraint failed: ([\w., ]+)", testo)
        if m:
            return f"Valore già usato da un'altra voce o riga ({m.group(1)})."
        m = re.search(r"CHECK constraint failed: (\w+)", testo)
        if m:
            return f"Valore non ammesso (regola «{m.group(1)}» del database)."
        if "FOREIGN KEY" in testo:
            return "Riga ancora usata da un personaggio o da un'altra voce: non si può togliere."
        if "NOT NULL" in testo:
            return f"Manca un campo obbligatorio ({testo.split(':')[-1].strip()})."
        return f"Rifiutato dal database: {testo}"
    return str(ex)


class _Importa:
    def __init__(self, db: Session, dati: Any, modo: str, master_id: int | None, con_id: bool = False):
        if modo not in MODI:
            raise FileNonValido(f"Modo sconosciuto: {modo}. Valgono: {', '.join(MODI)}.")
        self.db, self.modo, self.master_id, self.con_id = db, modo, master_id, con_id
        self.file = self._controlla(dati)
        self.ix = _Indice(db)
        self.esp = _Esporta(db)
        self.voci_out: list[dict] = []
        self.abbozzi: list[dict] = []
        self.non_trovate: list[dict] = []
        self.regole_out: list[dict] = []
        self.rarita_out: list[dict] = []
        # B5 (mappa A001, scelta dell'utente 10/12): ciò che il DB ha e il file no, per sezione. L'import non lo toglie
        # (D412, D413, D462): lo dice, e il Master lo toglie a mano se non serve più
        self.solo_nel_db: dict[str, list[dict]] = {}
        self.derivate_out: list[dict] = []
        self.tabelle_out: list[dict] = []
        self.combinazioni = {"nuove": 0, "gia": 0}
        self.errori: list[str] = []
        self.statistiche_nuove: list[int] = []
        self.nate: set[int] = set()  # le voci nate in questo import: scriverne i campi non è una nuova versione
        self.voce_in_corso = ""
        self.guaste: set[tuple[str, str, str]] = set()

    # ------------------------------------------------ il file

    @staticmethod
    def _controlla(dati: Any) -> dict:
        if not isinstance(dati, dict):
            raise FileNonValido("Il file non è un export del catalogo: serve un oggetto JSON.")
        if dati.get("formato") != FORMATO:
            raise FileNonValido(f"Il file non è un export del catalogo (formato «{FORMATO}»).")
        if dati.get("versione") != VERSIONE:
            raise FileNonValido(f"Versione del formato non supportata: {dati.get('versione')!r} (questa è la {VERSIONE}).")
        for k, tipo in (("voci", list), ("combinazioni_status", list), ("regole", dict), ("rarita", list),
                        ("derivate", list), ("tabelle", list)):
            if k in dati and not isinstance(dati[k], tipo):
                raise FileNonValido(f"«{k}» deve essere {'un elenco' if tipo is list else 'un oggetto'}.")
        if len(dati.get("voci") or []) > VOCI_MAX:
            raise FileNonValido(f"Troppe voci: al massimo {VOCI_MAX} per file.")
        return dati

    # ------------------------------------------------ i riferimenti

    def risolvi(self, rif: Any, tipo_atteso: str | None = None) -> int:
        """L'id della voce indicata; se non c'è nasce abbozzo (D6)."""
        if not isinstance(rif, dict) or not isinstance(rif.get("tipo"), str) or not isinstance(rif.get("nome"), str):
            raise _Errore(f"Riferimento non valido: {json.dumps(rif, ensure_ascii=False)[:120]} (serve {{tipo, nome}}).")
        tipo, nome = rif["tipo"], rif["nome"]
        sott = rif.get("sottotipo")
        if sott is not None and not isinstance(sott, str):
            raise _Errore(f"Riferimento a «{nome}»: il sottotipo è un testo.")
        if tipo_atteso and tipo_atteso != "voce" and tipo != tipo_atteso:
            raise _Errore(f"«{nome}»: qui serve una voce di tipo {tipo_atteso}, non {tipo}.")
        if tipo not in catalogo.TIPI:
            raise _Errore(f"«{nome}»: tipo di voce sconosciuto ({tipo}).")
        if tipo not in catalogo.SOTTOTIPI:
            sott = ""
        trovati = self.ix.trova(tipo, sott, nome)
        if len(trovati) == 1:
            return trovati[0]
        if len(trovati) > 1:
            raise _Errore(f"«{nome}» indica più voci di tipo {tipo}: indica il sottotipo.")
        chiave = (tipo, sott or "", catalogo.norm(nome))
        if chiave in self.guaste:
            raise _Errore(f"{tipo} «{nome}» ha un errore nel file: correggila prima.")
        if tipo in TIPI_FUORI:
            self.non_trovate.append({"tipo": tipo, "nome": nome, "da": self.voce_in_corso})
            raise _Errore(f"{tipo} «{nome}» non c'è, e un'organizzazione non nasce come abbozzo.")
        if sott is None:
            raise _Errore(f"{tipo} «{nome}» non c'è: per crearla come abbozzo serve il sottotipo.")
        vid = self.nasce(tipo, sott, nome, stato="abbozzo", dati={})
        self.abbozzi.append({"tipo": tipo, **({"sottotipo": sott} if sott else {}), "nome": nome,
                             "da": self.voce_in_corso})
        return vid

    def valore(self, col, x: Any, *, formula_di: int | None = None) -> Any:
        """Il valore del file per la colonna: riferimenti in id, formule in righe, controllo del tipo."""
        if x is None:
            if not col.nullable and col.default is None and col.server_default is None:
                raise _Errore(f"«{col.name}» non può essere vuoto.")
            return None
        dest = _fk(col)
        if dest == "formula":
            return self.formula(x, formula_di)
        if dest in ("rarita", "slot"):  # D464, D534: per riferimento o (i file di prima) per chiave; non nascono abbozzi
            from . import riferimenti
            nome = x.get("nome") if isinstance(x, dict) else x
            try:
                return riferimenti.rarita(self.db, nome, col.name) if dest == "rarita" else riferimenti.slot(self.db, nome)
            except riferimenti.RiferimentoNonValido as ex:
                raise _Errore(str(ex)) from None
        if _e_voce(dest):
            vid = self.risolvi(x, dest)
            try:
                tipi_voce.controlla(self.db, f"{col.table.name}.{col.name}", vid)
            except tipi_voce.TipoSbagliato as ex:
                raise _Errore(str(ex)) from None
            return vid
        if dest == "derivata":
            ident = DV.id_di(self.db, x)
            if ident is None:
                raise _Errore(f"La derivata «{x}» non c'è.")
            return ident
        if isinstance(col.type, JSON):
            return self.json(x)
        return _scalare(col, x)

    def json(self, x: Any) -> Any:
        if isinstance(x, dict):
            if "$voce" in x:
                vid = self.risolvi(x["$voce"])
                forma = x.get("$forma")
                return f"{forma}{vid}" if isinstance(forma, str) and forma in ("voce:", "#voce:") else vid
            return {k: self.json(v) for k, v in x.items()}
        if isinstance(x, list):
            return [self.json(v) for v in x]
        return x

    def formula(self, x: Any, esistente: int | None) -> int:
        """Una formula del file: aggiorna quella che c'è (`esistente`) o ne crea una nuova."""
        if not isinstance(x, dict) or not isinstance(x.get("termini", []), list):
            raise _Errore("Una formula è {base, fonte, termini: [...]}.")
        f, ft = _t("formula"), _t("formula_termine")
        campi = {}
        if "base" in x:
            campi["base"] = _scalare(f.c.base, x["base"])
        if "fonte" in x and x["fonte"] is not None:
            campi["fonte"] = _scalare(f.c.fonte, x["fonte"])
        if esistente is None:
            esistente = self.db.execute(insert(f).values(**campi)).inserted_primary_key[0]
        elif campi:
            self.db.execute(update(f).where(f.c.id == esistente).values(**campi))
        if "termini" in x:
            self.db.execute(delete(ft).where(ft.c.formula_id == esistente))
            for term in x["termini"]:
                if not isinstance(term, dict):
                    raise _Errore("Un termine di formula è un oggetto.")
                self.db.execute(insert(ft).values(formula_id=esistente, **self.riga(ft, term, salta=("formula_id",))))
        return esistente

    def riga(self, t: Table, r: dict, *, salta: tuple[str, ...] = (), esistente: dict | None = None,
             formule: bool = True) -> dict:
        """I valori di una riga del file per la tabella `t`, convertiti. Colonne sconosciute: errore. `formule` falso:
        le colonne che indicano una formula restano fuori (le scrive chi sa quale riga aggiornare)."""
        cols = {c.name: c for c in _colonne(t, salta=salta)}
        if "rarita" in r and "rarita" not in cols and "rarita_id" in cols:  # D464: il nome di prima della 0107
            r = {("rarita_id" if k == "rarita" else k): v for k, v in r.items()}
        if "slot" in r and "slot" not in cols and "slot_id" in cols:  # D534: il nome di prima della 0134
            r = {("slot_id" if k == "slot" else k): v for k, v in r.items()}
        r = {next((c for c, f in _NEL_FILE.items() if f == k and c in cols), k): v for k, v in r.items()}
        fuori = sorted(k for k in r if k not in cols)
        if fuori:
            raise _Errore(f"{t.name}: colonna sconosciuta ({', '.join(fuori)}).")
        out = {}
        for nome, x in r.items():
            col = cols[nome]
            if not formule and _fk(col) == "formula":
                continue
            formula_di = esistente.get(nome) if esistente is not None and _fk(col) == "formula" else None
            out[nome] = self.valore(col, x, formula_di=formula_di)
        return out

    # ------------------------------------------------ nascita di una voce

    def nasce(self, tipo: str, sott: str, nome: str, *, stato: str, dati: dict, vid: int | None = None) -> int:
        """Voce nuova con la sua tabella di tipo, i soli campi obbligatori (gli altri li scrive `scrivi`). `vid` = l'id
        che la voce ha nel file, quando l'import lo tiene (il seed di un DB nuovo, D467)."""
        try:
            catalogo._tipo(tipo, sott)
            nome = catalogo._nome(nome)
        except catalogo.VoceNonValida as ex:
            raise _Errore(str(ex)) from None
        ora = _ora()
        vid = self.db.execute(insert(_t("voce")).values(
            **({"id": vid} if vid is not None else {}),
            tipo=tipo, sottotipo=sott, nome=nome, nome_norm=catalogo.norm(nome), stato=stato, creata_da=self.master_id,
            created_at=ora, updated_at=ora, version=1)).inserted_primary_key[0]
        self.ix.aggiungi(vid, tipo, sott, nome)
        self.nate.add(vid)
        if tipo in TIPATE:
            t = _t(tipo)
            valori: dict[str, Any] = {"voce_id": vid}
            if tipo == "abilita":
                valori["sottotipo"] = sott
                # il dio di un miracolo nasce con lui (il vincolo `ck_abilita_dio`), se c'è già: su un DB vuoto
                # nessuna revisione ha seminato «Cura» prima dell'import (il seed dal file del seme, D467)
                rif = dati.get("dio_id") if sott == "miracolo" else None
                nome_dio = rif.get("nome") if isinstance(rif, dict) else None
                trovati = self.ix.trova("dio", "", nome_dio) if isinstance(nome_dio, str) else []
                if len(trovati) == 1:
                    valori["dio_id"] = trovati[0]
            for c in t.columns:
                if c.name in valori or c.nullable or c.default is not None or c.server_default is not None:
                    continue
                if c.name in dati and dati[c.name] is not None:
                    valori[c.name] = self.valore(c, dati[c.name])
                else:
                    valori[c.name] = self.obbligatorio(tipo, c, nome)
            self.db.execute(insert(t).values(**valori))
        if tipo == "statistica":
            self.statistiche_nuove.append(vid)
        return vid

    def obbligatorio(self, tipo: str, col, nome: str) -> Any:
        """Il valore di un campo obbligatorio che il file non dà (un abbozzo): un codice libero, una formula vuota, un
        dominio con il nome del dio."""
        dest = _fk(col)
        if dest == "formula":
            return self.db.execute(insert(_t("formula")).values(base=0)).inserted_primary_key[0]
        if tipo == "dio" and col.name == "dominio_id":
            for vid in self.ix.trova("dominio", "", nome):
                if self.db.scalar(select(func.count()).select_from(_t("dio")).where(_t("dio").c.dominio_id == vid)) == 0:
                    return vid
            return self.nasce("dominio", "", nome if not self.ix.trova("dominio", "", nome) else f"Dominio di {nome}",
                              stato="abbozzo", dati={})
        if tipo == "rarita" and col.name == "ordine":
            return (self.db.scalar(select(func.max(col))) or 0) + 1
        if tipo in ("rarita", "slot") and col.name == "chiave":
            return RA.chiave_da_nome(nome)
        if isinstance(col.type, String) and col.name in ("codice", "chiave"):
            return self.codice_libero(_t(tipo), col, nome)
        raise _Errore(f"{tipo} «{nome}»: serve «{col.name}» (non nasce come abbozzo senza).")

    def codice_libero(self, t: Table, col, nome: str) -> str:
        lung = col.type.length or 10
        corto = lung <= 10
        base = re.sub(r"[^A-Z0-9]", "", catalogo.norm(nome).upper()) if corto else nome.strip()
        base = (base or "X")[: lung - 3]
        for i in range(1000):
            prova = base if i == 0 else f"{base}{i}"
            if corto and prova.lower() in ("stack", "cariche"):
                continue
            if self.db.scalar(select(func.count()).select_from(t).where(func.lower(col) == prova.lower())) == 0:
                return prova
        raise _Errore(f"Nessun codice libero per «{nome}».")

    # ------------------------------------------------ scrittura di una voce

    def scrivi(self, vid: int, d: dict) -> None:
        """Scrive sulla voce `vid` i campi del file che ci sono (quelli assenti non si toccano)."""
        tipo = d["tipo"]
        v = _t("voce")
        campi: dict[str, Any] = {}
        if "descrizione" in d:
            campi["descrizione"] = _scalare(v.c.descrizione, d["descrizione"]) if d["descrizione"] is not None else None
            campi["descrizione"] = (campi["descrizione"] or "").strip() or None
        if "stato" in d:
            if d["stato"] not in _STATI_VOCE:
                raise _Errore(f"Stato sconosciuto: {d['stato']!r}.")
            campi["stato"] = d["stato"]
        if "x_ciclo" in d:
            campi["x_ciclo"] = _scalare(v.c.x_ciclo, d["x_ciclo"]) if d["x_ciclo"] is not None else None
        if campi:
            prima = self.db.execute(select(*(v.c[k] for k in campi)).where(v.c.id == vid)).one()
            if tuple(prima) != tuple(campi.values()):
                versione = v.c.version if vid in self.nate else v.c.version + 1
                self.db.execute(update(v).where(v.c.id == vid).values(**campi, updated_at=_ora(), version=versione))
        if "alias" in d:
            self.alias(vid, d["alias"])
        dati = d.get("dati")
        if dati is not None:
            if not isinstance(dati, dict):
                raise _Errore("«dati» è un oggetto.")
            for flag in [k for k in ("di_sistema", "cavalcabile") if k in dati]:  # i file di prima di D526
                dati = {k: x for k, x in dati.items() if k != flag}
                if d.get("dati")[flag]:
                    righe = d.get("righe") or {}
                    d = {**d, "righe": {**righe, "voce_flag": [*(righe.get("voce_flag") or []),
                                                               {"flag": flag, "valore": None}]}}
            if tipo == "dio":  # i file di prima di D534: il nome del dominio è quello della sua voce
                dati = {k: x for k, x in dati.items() if k != "dominio"}
            if tipo not in TIPATE:
                if dati:
                    raise _Errore(f"Una voce di tipo {tipo} non ha «dati».")
            else:
                t = _t(tipo)
                attuale = dict(self.db.execute(select(t).where(t.c.voce_id == vid)).mappings().one())
                valori = self.riga(t, dati, salta=("voce_id", "sottotipo"), esistente=attuale)
                if tipo == "voce_guadagno" and valori.get("formula") is not None:
                    try:
                        VG.valida(valori["formula"])
                    except VG.VoceGuadagnoNonValida as ex:
                        raise _Errore(str(ex)) from None
                if tipo == "abilita" and "mech" in valori and valori["mech"] is not None:
                    _, errs = mech.parse(valori["mech"])
                    if errs:
                        raise _Errore("Meccanica non valida: " + "; ".join(errs[:3]))
                if tipo in ("rarita", "slot") and "chiave" in valori and not RA.CHIAVE_RE.match(valori["chiave"].lower()):
                    raise _Errore(f"Chiave non valida: «{valori['chiave']}».")
                diversi = {k: x for k, x in valori.items() if attuale.get(k) != x}
                if tipo == "razza" and diversi.get("di_partenza"):  # D538: una sola; quella del file prende il posto
                    self.db.execute(update(t).where(t.c.di_partenza).values(di_partenza=False))
                if diversi:
                    self.db.execute(update(t).where(t.c.voce_id == vid).values(**diversi))
        righe = d.get("righe")
        if righe is not None:
            if not isinstance(righe, dict):
                raise _Errore("«righe» è un oggetto {tabella: [righe]}.")
            for tabella, lista in righe.items():
                if tabella not in SATELLITI:
                    raise _Errore(f"Tabella sconosciuta in «righe»: {tabella}.")
                if not isinstance(lista, list) or not all(isinstance(r, dict) for r in lista):
                    raise _Errore(f"{tabella}: un elenco di righe.")
                self.satelliti(vid, tipo, tabella, lista)
        if tipo == "abilita" and isinstance(dati, dict) and dati.get("mech"):
            self.incantesimo_alle_regole(vid)

    def incantesimo_alle_regole(self, vid: int) -> None:
        """D465 (D427 ovunque): un incantesimo del file senza costo in Mana o ricarica scritti li prende dalla regola,
        come nato dall'editor (`abilita.regole_alla_nascita`, lo stesso meccanismo); presi dalla regola, la seguono
        (`costo_dalla_regola`, `ricarica_dalla_regola`). Scritti, anche 0, restano quelli del file."""
        from . import abilita as AB  # import locale: abilita non serve al resto dell'import
        t, s = _t("abilita"), _t("incantesimo_sfera")
        r = self.db.execute(select(t.c.sottotipo, t.c.mech, t.c.livello_lancio).where(t.c.voce_id == vid)).one()
        if r.sottotipo != "incantesimo" or not r.livello_lancio:
            return
        n = self.db.scalar(select(func.count()).select_from(s).where(s.c.abilita_id == vid)) or 0
        try:
            completa, presi = AB.regole_alla_nascita(self.db, "incantesimo", r.mech, r.livello_lancio, n)
            if not presi:
                return
            valori: dict[str, Any] = {"mech": AB.mech_da_nomi(self.db, completa, "incantesimo")}
        except AB.AbilitaNonValida as ex:
            raise _Errore(str(ex)) from None
        if "costo" in presi:
            valori["costo_dalla_regola"] = True
        if "ricarica" in presi:
            valori["ricarica_dalla_regola"] = True
        self.db.execute(update(t).where(t.c.voce_id == vid).values(**valori))

    def alias(self, vid: int, alias: Any) -> None:
        if not isinstance(alias, list) or not all(isinstance(a, str) for a in alias):
            raise _Errore("«alias» è un elenco di testi.")
        a = _t("voce_alias")
        tipo, sott, nome = self.ix.per_id[vid]
        voluti = {catalogo.norm(x): catalogo._nome(x) for x in alias if catalogo.norm(x) and catalogo.norm(x) != catalogo.norm(nome)}
        esistenti = {r.testo_norm: r.id for r in self.db.execute(select(a.c.id, a.c.testo_norm).where(a.c.voce_id == vid))}
        for tn, rid in esistenti.items():
            if tn not in voluti:
                self.db.execute(delete(a).where(a.c.id == rid))
                self.ix.per_alias.pop((tipo, sott, tn), None)
        for tn, testo in voluti.items():
            if tn in esistenti:
                continue
            altra = self.ix.per_nome.get((tipo, sott, tn)) or self.ix.per_alias.get((tipo, sott, tn))
            if altra is not None and altra != vid:
                raise _Errore(f"L'alias «{testo}» indica già «{self.ix.per_id[altra][2]}».")
            self.db.execute(insert(a).values(voce_id=vid, testo=testo, testo_norm=tn))
            self.ix.per_alias[(tipo, sott, tn)] = vid

    def satelliti(self, vid: int, tipo: str, tabella: str, lista: list[dict]) -> None:
        """Le righe della voce in quella tabella diventano quelle del file. Si confrontano per chiave (vincolo di
        unicità o chiave primaria) e, dove non c'è, per posizione: una riga uguale resta con il suo id (le
        concessioni che i personaggi hanno ricevuto continuano a puntarci)."""
        t = _t(tabella)
        owner = SATELLITI[tabella]
        if tabella == "voce_flag" and lista and tipo in catalogo.TIPI_SENZA_FLAG:
            raise _Errore(catalogo.SENZA_FLAG)
        nuove, grezze = [], {}
        for r in lista:
            valori = self.riga(t, r, salta=(owner,), formule=False)
            if tabella == "voce_flag" and valori.get("flag") not in catalogo.FLAGS:
                raise _Errore(f"Flag sconosciuto: {valori.get('flag')}.")
            nuove.append({**valori, owner: vid})
            grezze[id(nuove[-1])] = r
        q = select(t).where(t.c[owner] == vid)
        filtro = _sat_righe_ok(t)
        if filtro is not None:
            q = q.where(filtro)
        esistenti = [dict(r) for r in self.db.execute(q.order_by(*t.primary_key.columns)).mappings()]
        chiave = _chiave(t, owner)
        pk = [c.name for c in t.primary_key.columns]
        abbinate: list[tuple[dict | None, dict]] = []
        if chiave is None:
            esistenti.sort(key=lambda r: _canonico(self._esporta_riga(t, owner, r)))
            nuove_ord = sorted(nuove, key=lambda r: _canonico(self._esporta_riga(t, owner, r)))
            for i, n in enumerate(nuove_ord):
                abbinate.append((esistenti[i] if i < len(esistenti) else None, n))
            restano = esistenti[len(nuove_ord):]
        else:
            per_chiave = {tuple(r[k] for k in chiave): r for r in esistenti}
            viste = set()
            for n in nuove:
                k = tuple(n.get(c) for c in chiave)
                if k in viste:
                    raise _Errore(f"{tabella}: due righe uguali ({', '.join(map(str, k))}).")
                viste.add(k)
                abbinate.append((per_chiave.pop(k, None), n))
            restano = list(per_chiave.values())
        for r in restano:
            self._non_in_uso(t, r, "togliere")
            self.db.execute(delete(t).where(and_(*(t.c[c] == r[c] for c in pk))))
        formule = [c for c in _colonne(t, salta=(owner,)) if _fk(c) == "formula"]
        for vecchia, n in abbinate:
            # D467: la formula di una riga abbinata si aggiorna al suo posto, non ne nasce un'altra (prima ogni import
            # riscriveva la riga con una formula nuova, e quella di prima restava orfana)
            for c in formule:
                if c.name in grezze[id(n)]:
                    n[c.name] = self.valore(c, grezze[id(n)][c.name],
                                            formula_di=vecchia.get(c.name) if vecchia is not None else None)
            if vecchia is None:
                self.db.execute(insert(t).values(**n))
                continue
            diversi = {k: x for k, x in n.items() if vecchia.get(k) != x and k not in pk}
            if diversi or any(vecchia.get(k) != n[k] for k in n if k in pk):
                self._non_in_uso(t, vecchia, "cambiare")
            if any(k in pk for k in n if vecchia.get(k) != n[k]):  # cambia la chiave primaria: si riscrive
                self.db.execute(delete(t).where(and_(*(t.c[c] == vecchia[c] for c in pk))))
                self.db.execute(insert(t).values(**n))
            elif diversi:
                self.db.execute(update(t).where(and_(*(t.c[c] == vecchia[c] for c in pk))).values(**diversi))

    def _non_in_uso(self, t: Table, r: dict, cosa: str) -> None:
        """L'import non tocca PG, PNG e istanze (D355): una riga che qualcuno ha già ricevuto (una concessione con le
        sue consegne e le istanze vincolate, le statistiche di una fonte già donate) non si cambia né si toglie da
        qui. Lo fa il suo editor, che riallinea chi la possiede (`concessioni.imposta`)."""
        for altra in Base.metadata.sorted_tables:
            if altra.name in CATALOGO:
                continue
            for fk in altra.foreign_keys:
                if fk.column.table is t and r.get(fk.column.name) is not None:
                    n = self.db.scalar(select(func.count()).select_from(altra).where(fk.parent == r[fk.column.name]))
                    if n:
                        raise _Errore(f"{t.name}: una riga da {cosa} è già stata data a qualcuno ({altra.name}); "
                                      f"cambiala dall'editor della voce, che riallinea chi la possiede.")

    def _esporta_riga(self, t: Table, owner: str, r: dict) -> dict:
        return {c.name: r.get(c.name) for c in _colonne(t, salta=(owner,)) if _fk(c) != "formula"}

    # ------------------------------------------------ il giro intero

    def esegui(self) -> None:
        self.voce_in_corso = "scala delle rarità"
        self._per_chiave("rarita", RA.imposta, (RA.RaritaNonValida,), self.rarita_out, "Rarità")
        if self.rarita_out:  # un file di prima della 0134: le rarità che ha creato sono voci
            self.ix = _Indice(self.db)
        voci = self.file.get("voci") or []
        viste: dict[tuple, int] = {}
        piano: list[tuple[dict, dict, int | None]] = []  # (voce del file, riga del rapporto, id se c'è)
        for i, d in enumerate(voci):
            riga = {"tipo": d.get("tipo") if isinstance(d, dict) else None, "nome": d.get("nome") if isinstance(d, dict) else None,
                    "esito": "errore", "cambia": [], "errori": []}
            if isinstance(d, dict) and d.get("sottotipo"):
                riga["sottotipo"] = d["sottotipo"]
            self.voci_out.append(riga)
            try:
                d = self._voce_valida(d)
                chiave = (d["tipo"], d.get("sottotipo") or "", catalogo.norm(d["nome"]))
                if chiave in viste:
                    raise _Errore(f"Compare due volte nel file (voce {viste[chiave] + 1}).")
                viste[chiave] = i
                trovati = self.ix.trova(d["tipo"], d.get("sottotipo") or "", d["nome"])
                piano.append((d, riga, trovati[0] if trovati else None))
            except _Errore as ex:
                riga["errori"].append(str(ex))
                if isinstance(d, dict) and isinstance(d.get("tipo"), str) and isinstance(d.get("nome"), str):
                    self.guaste.add((d["tipo"], d.get("sottotipo") or "", catalogo.norm(d["nome"])))
        prima: dict[int, dict] = {}
        esistenti = [vid for _, _, vid in piano if vid is not None]
        for e in self.esp.voci(esistenti) if esistenti else []:
            prima[e["id"]] = e
        # 1. le voci nuove nascono, con i soli campi obbligatori (i domini prima degli dei che li indicano)
        nuove = sorted((p for p in piano if p[2] is None), key=lambda p: _ordine_nascita(p[0]["tipo"]))
        ids: dict[int, int] = {}
        for d, riga, _ in nuove:
            vid = self._in_savepoint(d, riga, lambda d=d: self.nasce(
                d["tipo"], d.get("sottotipo") or "", d["nome"], stato=d.get("stato") or "definita",
                dati=d.get("dati") if isinstance(d.get("dati"), dict) else {},
                vid=d["id"] if self.con_id and isinstance(d.get("id"), int) else None))
            if vid is not None:
                ids[id(d)] = vid
                riga["esito"] = "crea"
        # le derivate prima delle righe che le indicano (D533), dopo le statistiche che le loro formule leggono
        self.voce_in_corso = "derivate"
        self._per_chiave("derivate", DV.imposta, (DV.FormulaNonValida,), self.derivate_out, "Derivata")
        # 2. ogni voce scrive i suoi campi e le sue righe (ora tutte le voci del file esistono)
        for d, riga, vid in piano:
            if riga["errori"]:
                continue
            if vid is not None and self.modo == "salta":
                riga["esito"] = "salta"
                continue
            vid = vid if vid is not None else ids[id(d)]
            self._in_savepoint(d, riga, lambda d=d, vid=vid: self.scrivi(vid, d))
        # 3. che cosa è cambiato davvero nelle voci che c'erano: il loro export prima e dopo
        aggiornate = {vid: riga for _, riga, vid in piano if vid is not None and riga["esito"] == "errore"
                      and not riga["errori"]}
        if aggiornate:
            for e in _Esporta(self.db, self.ix).voci(list(aggiornate)):
                riga = aggiornate[e["id"]]
                riga["cambia"] = _differenze(prima.get(e["id"]), e)
                riga["esito"] = "aggiorna" if riga["cambia"] else "invariata"
        self._cicli()
        self._come_gli_editor(piano, ids)
        self.voce_in_corso = "combinazioni fra status"
        self._combinazioni()
        self._regole()
        self.voce_in_corso = "tabelle di nomi"
        self._per_chiave("tabelle", TN.imposta, (TN.TabellaNonValida,), self.tabelle_out, "Tabella di nomi")
        for sid in self.statistiche_nuove:
            if sid in self.ix.per_id:
                modificatori.copri_statistica(self.db, sid)

    def _in_savepoint(self, d: dict, riga: dict, fn: Callable[[], Any]) -> Any:
        """Esegue `fn` per una voce: se fallisce, la voce torna com'era e l'errore va nel suo rapporto."""
        self.voce_in_corso = _nome_di(d)
        n_abbozzi, n_non_trovate = len(self.abbozzi), len(self.non_trovate)
        sp = self.db.begin_nested()
        try:
            out = fn()
            self.db.flush()
            sp.commit()
            return out
        except (_Errore, IntegrityError, catalogo.VoceNonValida) as ex:
            sp.rollback()
            riga["errori"].append(_messaggio(ex))
            riga["esito"] = "errore"
            self.guaste.add((d["tipo"], d.get("sottotipo") or "", catalogo.norm(d["nome"])))
            # l'indice torna quello del DB: gli abbozzi e gli alias nati dentro la voce non ci sono più
            self.ix = _Indice(self.db)
            del self.abbozzi[n_abbozzi:]
            del self.non_trovate[n_non_trovate:]
            return None

    def _voce_valida(self, d: Any) -> dict:
        if not isinstance(d, dict):
            raise _Errore("Una voce è un oggetto.")
        if not isinstance(d.get("tipo"), str) or not isinstance(d.get("nome"), str) or not d["nome"].strip():
            raise _Errore("Una voce ha almeno «tipo» e «nome».")
        if d["tipo"] in TIPI_FUORI:
            raise _Errore(f"Le voci di tipo {d['tipo']} non sono catalogo: non si importano.")
        if "sottotipo" in d and d["sottotipo"] is not None and not isinstance(d["sottotipo"], str):
            raise _Errore("Il sottotipo è un testo.")
        fuori = sorted(k for k in d if k not in _CHIAVI_VOCE)
        if fuori:
            raise _Errore(f"Campo sconosciuto: {', '.join(fuori)}.")
        try:
            catalogo._tipo(d["tipo"], d.get("sottotipo") or "")
        except catalogo.VoceNonValida as ex:
            raise _Errore(str(ex)) from None
        return d

    def _combinazioni(self) -> None:
        t = _t("status_combinazione")
        for c in self.file.get("combinazioni_status") or []:
            try:
                if not isinstance(c, dict):
                    raise _Errore("Una combinazione è un oggetto.")
                sp = self.db.begin_nested()
                try:
                    v = self.riga(t, c)
                    a, b, ris = v.get("status_a_id"), v.get("status_b_id"), v.get("risultato_id")
                    if a is None or b is None or a == b:
                        raise _Errore("Una combinazione unisce due status diversi.")
                    a, b = min(a, b), max(a, b)
                    gia = self.db.scalar(select(func.count()).select_from(t).where(
                        t.c.status_a_id == a, t.c.status_b_id == b,
                        t.c.risultato_id.is_(None) if ris is None else t.c.risultato_id == ris))
                    if gia:
                        self.combinazioni["gia"] += 1
                    else:
                        self.db.execute(insert(t).values(status_a_id=a, status_b_id=b, risultato_id=ris,
                                                         creata_da=self.master_id))
                        self.combinazioni["nuove"] += 1
                    self.db.flush()
                    sp.commit()
                except BaseException:
                    sp.rollback()
                    raise
            except (_Errore, IntegrityError) as ex:
                self.errori.append(f"Combinazione fra status: {_messaggio(ex)}")
                self.ix = _Indice(self.db)

    def _cicli(self) -> None:
        """Nessuna voce può derivare da se stessa, nemmeno passando da altre: il controllo che fanno gli editor, per
        ogni tabella di derivazione (`DERIVAZIONI`), su ciò che il file ha scritto."""
        for nome, archi in DERIVAZIONI.items():
            madri: dict[int, set[int]] = {}
            for tabella, figlia, madre in archi:
                t = _t(tabella)
                for a, b in self.db.execute(select(t.c[figlia], t.c[madre]).where(t.c[madre].is_not(None))):
                    madri.setdefault(a, set()).add(b)
            in_ciclo = set(madri)
            while True:  # si tolgono via via le voci senza madri rimaste: ciò che resta gira in tondo, o ne discende
                restano = {x for x in in_ciclo if madri[x] & in_ciclo}
                if restano == in_ciclo:
                    break
                in_ciclo = restano
            if in_ciclo:
                v = _t("voce")
                nomi = self.db.scalars(select(v.c.nome).where(v.c.id.in_(in_ciclo)).order_by(v.c.nome)).all()
                self.errori.append(f"{nome}: una voce non può derivare da se stessa, nemmeno passando da altre "
                                   f"({', '.join(nomi)}).")

    def _come_gli_editor(self, piano: list, ids: dict[int, int]) -> None:
        """Ciò che gli editor controllano e il database no, sulle voci che il file crea o cambia: le concessioni di una
        fonte (D80, D170) e i comportamenti di un'abilità con il loro dato (D121)."""
        from . import abilita as AB
        from . import concessioni as CN
        from . import dati_comportamento as DC
        from .models import Voce
        self.db.expire_all()
        for d, riga, vid in piano:
            if riga["errori"] or riga["esito"] not in ("crea", "aggiorna"):
                continue
            v = self.db.get(Voce, vid if vid is not None else ids[id(d)])
            righe = d.get("righe") or {}
            try:
                if "concessione" in righe:
                    CN.valide(self.db, v, CN.di_fonte(self.db, v))
                if v.tipo == "abilita" and ("voce_flag" in righe or "abilita_dato" in righe):
                    flags = [f for f in catalogo.flag_di(self.db, [v.id]).get(v.id, ()) if f in AB.FLAG]
                    AB.valida_passiva_status(self.db, v.sottotipo, flags, DC.di(self.db, [v.id]).get(v.id, {}))
            except (CN.ConcessioneNonValida, AB.AbilitaNonValida) as ex:
                self.errori.append(f"{v.nome}: {ex}")

    def _regole(self) -> None:
        r = _t("regola")
        for chiave, v in (self.file.get("regole") or {}).items():
            prima = self.db.scalar(select(r.c.valore).where(r.c.chiave == chiave))
            if prima is not None and self.modo == "salta":
                self.regole_out.append({"chiave": chiave, "esito": "salta", "da": prima, "a": v})
                continue
            sp = self.db.begin_nested()
            try:
                regole.imposta(self.db, chiave, v, self.master_id)  # D419: la traccia dice chi ha importato
                self.db.flush()
                sp.commit()
            except (regole.RegolaNonValida, IntegrityError, ValueError, TypeError) as ex:
                sp.rollback()
                self.errori.append(f"Regola «{chiave}»: {_messaggio(ex)}")
                continue
            dopo = self.db.scalar(select(r.c.valore).where(r.c.chiave == chiave))
            self.regole_out.append({"chiave": chiave, "esito": "crea" if prima is None else
                                    ("invariata" if prima == dopo else "aggiorna"), "da": prima, "a": dopo})

    def _per_chiave(self, sezione: str, imposta: Callable, errori: tuple, out: list[dict], nome: str) -> None:
        """Le righe di una sezione per chiave (rarità, derivate, tabelle di nomi): ognuna in un savepoint."""
        for x in self.file.get(sezione) or []:
            chiave = x.get("chiave") if isinstance(x, dict) else None
            if sezione == "tabelle" and chiave in TN.TOLTI:
                continue
            if isinstance(x, dict) and self.modo == "salta":
                esiste = {"rarita": RA.esporta, "derivate": DV.esporta, "tabelle": TN.esporta}[sezione](self.db)
                if any(r["chiave"] == chiave for r in esiste):
                    out.append({"chiave": chiave, "esito": "salta"})
                    continue
            sp = self.db.begin_nested()
            try:
                if not isinstance(x, dict):
                    raise ValueError("ogni riga è un oggetto con la sua chiave.")
                dati = {k: v for k, v in x.items() if k != "chiave"}
                if sezione == "derivate":  # B5: le statistiche indicate per riferimento tornano id di questo database
                    dati = {k: (self.json(v) if k in ("formula", "tetto") else v) for k, v in dati.items()}
                esito = imposta(self.db, chiave, dati)
                sp.commit()
            except (*errori, IntegrityError, ValueError, TypeError) as ex:
                sp.rollback()
                self.errori.append(f"{nome} «{chiave}»: {_messaggio(ex)}")
                continue
            out.append({"chiave": chiave, "esito": "invariata" if esito == "uguale" else esito})
        if isinstance(self.file.get(sezione), list):  # solo se il file porta la sezione: altrimenti non dice nulla
            nel_file = {x.get("chiave") for x in self.file[sezione] if isinstance(x, dict)}
            esistono = {"rarita": RA.esporta, "derivate": DV.esporta, "tabelle": TN.esporta}[sezione](self.db)
            solo = [{"chiave": e["chiave"], "nome": e.get("nome")} for e in esistono if e["chiave"] not in nel_file]
            if solo:
                self.solo_nel_db[sezione] = solo

    def rapporto(self, applicato: bool) -> dict:
        conta = {k: 0 for k in ("crea", "aggiorna", "invariata", "salta", "errore")}
        for r in self.voci_out:
            conta[r["esito"]] = conta.get(r["esito"], 0) + 1
        errori = self.errori + [f"{r.get('tipo')} «{r.get('nome')}»: {e}" for r in self.voci_out for e in r["errori"]]
        return {
            "applicato": applicato, "modo": self.modo,
            "contatori": {**conta, "abbozzi": len(self.abbozzi), "non_trovate": len(self.non_trovate),
                          "regole": sum(1 for r in self.regole_out if r["esito"] in ("crea", "aggiorna")),
                          "combinazioni": self.combinazioni["nuove"], "errori": len(errori),
                          "rarita": sum(1 for r in self.rarita_out if r["esito"] in ("crea", "aggiorna")),
                          "derivate": sum(1 for r in self.derivate_out if r["esito"] in ("crea", "aggiorna")),
                          "tabelle": sum(1 for r in self.tabelle_out if r["esito"] in ("crea", "aggiorna")),
                          "solo_nel_db": sum(len(v) for v in self.solo_nel_db.values())},
            "voci": self.voci_out, "abbozzi": self.abbozzi, "non_trovate": self.non_trovate,
            "regole": self.regole_out, "rarita": self.rarita_out, "derivate": self.derivate_out,
            "tabelle": self.tabelle_out, "solo_nel_db": self.solo_nel_db, "errori": errori,
        }


def _scalare(col, x: Any) -> Any:
    """Un valore semplice del file, controllato sul tipo della colonna."""
    tipo = col.type
    if isinstance(tipo, Boolean):
        if not isinstance(x, bool):
            raise _Errore(f"«{col.name}»: vero o falso.")
        return x
    if isinstance(tipo, Integer):
        if isinstance(x, bool) or not isinstance(x, (int, float)) or (isinstance(x, float) and not x.is_integer()):
            raise _Errore(f"«{col.name}»: un numero intero.")
        return int(x)
    if isinstance(tipo, Float):
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
            raise _Errore(f"«{col.name}»: un numero.")
        return float(x)
    if isinstance(tipo, String):  # anche Text
        if not isinstance(x, str):
            raise _Errore(f"«{col.name}»: un testo.")
        if tipo.length and len(x) > tipo.length:
            raise _Errore(f"«{col.name}»: al massimo {tipo.length} caratteri.")
        return x
    return x


def _chiave(t: Table, owner: str) -> tuple[str, ...] | None:
    """Come si riconosce una riga della stessa voce: il vincolo di unicità che comprende la voce, o la chiave
    primaria composta; None = per posizione."""
    # D515: un vincolo le cui altre colonne puntano tutte fuori dal catalogo (un regno, un possedimento) non riconosce
    # nessuna riga del file, dove sono vuote; nell'ordine dei nomi, perché i vincoli di una tabella sono un insieme
    for uq in sorted(t.constraints, key=lambda x: str(x.name or "")):
        if uq.__class__.__name__ == "UniqueConstraint":
            nomi = [c.name for c in uq.columns]
            altre = tuple(n for n in nomi if n != owner)
            if owner in nomi and not (altre and all(_fuori_catalogo(t.c[n]) for n in altre)):
                return altre
    if not _surrogata(t):
        return tuple(c.name for c in t.primary_key.columns if c.name != owner)
    return None


def _ordine_nascita(tipo: str) -> int:
    return {"dominio": 0, "statistica": 1, "risorsa": 2, "dio": 3}.get(tipo, 5)  # D467: gli dei prima dei miracoli


def _differenze(prima: dict | None, dopo: dict | None) -> list[str]:
    """I campi di una voce che l'import ha cambiato («descrizione», «dati.polarita», «righe.concessione»)."""
    if prima is None or dopo is None:
        return []
    prima, dopo = _senza_id(prima), _senza_id(dopo)
    out = []
    for k in ("descrizione", "stato", "x_ciclo", "alias"):
        if prima.get(k) != dopo.get(k):
            out.append(k)
    for k in sorted(set(prima.get("dati") or {}) | set(dopo.get("dati") or {})):
        if (prima.get("dati") or {}).get(k) != (dopo.get("dati") or {}).get(k):
            out.append(f"dati.{k}")
    for k in sorted(set(prima.get("righe") or {}) | set(dopo.get("righe") or {})):
        if (prima.get("righe") or {}).get(k) != (dopo.get("righe") or {}).get(k):
            out.append(f"righe.{k}")
    return out


def importa(db: Session, dati: Any, *, modo: str = "aggiorna", applica: bool = False,
            master_id: int | None = None, con_id: bool = False,
            poi: Callable[[_Importa], None] | None = None) -> dict:
    """Prova a secco (`applica` falso: nulla resta scritto) o applicazione in una transazione sola. Con un errore
    anche in una sola voce l'applicazione non scrive nulla: il rapporto dice dove correggere il file. `con_id` (D467,
    solo per il seed di un DB nuovo): le voci che nascono prendono l'id che hanno nel file. `poi`: che cosa scrivere
    dopo le voci, nella stessa transazione e con lo stesso rapporto (app/esempi_lavoro.py)."""
    imp = _Importa(db, dati, modo, master_id, con_id)
    try:
        # Il driver di SQLite apre la transazione solo alla prima scrittura: un SAVEPOINT arrivato prima ne aprirebbe
        # una sua, e il suo RELEASE la confermerebbe (la prova a secco scriverebbe). Una scrittura che non tocca nulla
        # apre la transazione vera; i SAVEPOINT delle voci stanno dentro e il rollback finale li toglie tutti.
        r = _t("regola")
        db.execute(update(r).where(r.c.chiave.is_(None)).values(valore=r.c.valore))
        with oggetti.se_cambiano_le_monete(db):  # il file può spostare le categorie degli oggetti
            imp.esegui()
        if poi is not None:
            poi(imp)
        rapporto = imp.rapporto(False)
        if applica and not rapporto["errori"]:
            db.commit()
            rapporto["applicato"] = True
        else:
            db.rollback()
    except BaseException:
        db.rollback()
        raise
    return rapporto


def lettore(db: Session) -> _Importa:
    """Chi legge i valori di un altro file del seme (app/mondo.py) con i riferimenti per nome di questo formato:
    `lettore(db).valore(colonna, x)`."""
    return _Importa(db, {"formato": FORMATO, "versione": VERSIONE}, "aggiorna", None)


__all__ = ["CATALOGO", "FUORI", "FORMATO", "VERSIONE", "FileNonValido", "esporta", "importa", "lettore", "uguali"]
