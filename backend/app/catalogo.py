"""Catalogo aperto delle voci del mondo (passo 1, docs/migrazione/SCHEMA.md §2).

Ogni contenuto (statistica, risorsa, sfera, abilità, status, classe…) è una `Voce` con id; il suo tipo aggiunge una
tabella propria nei passi successivi. Qui stanno i vocabolari chiusi del motore e le sole vie per creare, cercare,
etichettare e archiviare una voce. Le voci non si cancellano mai: si archiviano (scelta tecnica 2).
"""
from __future__ import annotations

import re
import unicodedata
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from . import memo
from .catena import catena_di, genitori
from . import tipi_voce  # noqa: F401 (il salvataggio controlla il tipo delle voci indicate)
from .models import _STATI_VOCE, _TIPI_ABILITA, _TIPI_VOCE, Voce, VoceAlias, VoceFlag

# Vocabolari chiusi del motore (SCHEMA.md §11): definiti accanto ai vincoli del DB, in models.py.
# Aggiungerne un valore è un cambio di schema (nuova revisione).
TIPI = _TIPI_VOCE
# D524: i nomi dei tipi di voce come li legge il Master, una fonte sola per il server e il client (prima due copie:
# `da_completare.NOMI_TIPO` e `lib/importExport.ts`, con «Regno» contro «Organizzazione» e senza calendario, preset e
# spunto). Il tipo `regno` è ogni organizzazione (D329): «Organizzazione». Un test controlla che ci siano tutti i tipi.
NOMI_TIPI_VOCE = {"statistica": "Statistica", "risorsa": "Risorsa", "contesto": "Contesto", "sfera": "Sfera", "dio": "Dio",
                  "abilita": "Abilità", "status": "Status", "talento": "Talento", "classe": "Classe", "razza": "Razza",
                  "titolo": "Titolo", "creatura": "Specie", "dominio": "Dominio", "categoria_skill": "Categoria di skill",
                  "categoria_oggetto": "Categoria di oggetti", "oggetto": "Oggetto", "regno": "Organizzazione",
                  "forma_governo": "Forma di governo", "tipo_possedimento": "Tipo di possedimento",
                  "tipo_relazione": "Tipo di relazione", "legge_successione": "Legge di successione",
                  "misura": "Misura", "piano": "Piano", "tipo_organizzazione": "Tipo di organizzazione",
                  "scala_reputazione": "Scala di reputazione", "etichetta": "Etichetta", "calendario": "Calendario",
                  "preset": "Preset dei PNG", "spunto": "Spunto", "tipo_legame": "Tipo di legame",
                  "dotazione": "Dotazione", "rarita": "Rarità", "slot": "Slot",
                  "ambiente": "Ambiente", "categoria_bottino": "Categoria di bottino",
                  "modo_acquisizione": "Modo di acquisizione", "rapporto_razze": "Rapporto fra razze",
                  "voce_guadagno": "Voce del guadagno", "qualita": "Qualità", "pezzo": "Pezzo",
                  "progetto": "Progetto"}
SEGNO_OPERA = "\x1f"  # D682: divide il nome di un'opera dal suo id nella forma di confronto (`_norm_di_opera`)
SOTTOTIPI = {"abilita": _TIPI_ABILITA}
STATI = _STATI_VOCE

# Flag: ognuno corrisponde a un comportamento scritto nel motore; si aggiungono qui insieme al codice che li usa.
FLAGS = {
    "preset_base": "Preset dei PNG di base: vale per ogni PNG, prima di ogni altro (D515, app/png/componi.py).",
    "fede": "Statistica della Fede: determina la potenza dei miracoli (D16).",
    "fortuna": "Statistica della Fortuna: Evasione e Bonus Fortuna (D9).",
    "autorita": "Statistica dell'Autorità: fa crescere il controllo dei pet (D364).",
    "commercio": "Statistica del Commercio: il margine di chi vende e la bravura di chi tratta nello scarto di uno "
                 "scambio (D606).",
    "posti_pet": "Posti per pet: un possedimento con questa misura > 0 è una stalla con quei posti (D376).",
    "prezzi": "Livello dei prezzi: il valore di questa misura in un luogo è una percentuale che si somma al valore "
              "di mercato di ciò che lì si scambia (D605, D618).",
    "taglia_mercato": "Taglia del mercato: il valore di questa misura in un luogo, per il peso scritto nel flag (vuoto "
                      "= 1), fa la taglia da cui viene il giro d'affari del luogo (D607).",
    "giro": "Giro d'affari: quanta merce di questa categoria, in valore (la moneta di conto), un luogo della taglia di "
            "riferimento scambia da solo in un giorno (il valore del flag). Una categoria con il giro è una categoria di mercato (D607).",
    "turno_scontro": "Contesto passato dal motore a fine turno (D15).",
    "di_sistema": "Usata dal motore: ogni personaggio la ha, il codice non cambia e non si archivia (D526).",
    "cavalcabile": "Una creatura che si può cavalcare (D344, D526).",
    "segue_statistica": "Risorsa posseduta da chi ha la statistica emergente della sua formula del massimo (oggi il KI).",
    "legame_pet": "Il legame di un pet con il padrone (D377): ogni pet legato la possiede; si vede con il campo «legame» "
                  "della visione.",
    "sfera_pura": "Sfera pura: un incantesimo che la usa ha più rischio di backlash (la regola del suo peso, D391).",
    # Passo 6, D113: ciò che il motore di combattimento legge su chi ha addosso uno status. Il testo è quello
    # mostrato nell'editor delle meccaniche. I **comportamenti** (`COMPORTAMENTI`, più sotto) li porta lo status, e
    # anche un'abilità passiva; gli altri (quando finisce, come si legge il valore) sono solo dello status.
    "salta_turno": "Salta il turno",
    "si_rompe_colpito": "Finisce quando subisce danno",
    "si_rompe_agisce": "Finisce quando agisce",
    "immobilizzato": "Non può muoversi né schivare",
    "silenzio": "Non può lanciare incantesimi o miracoli",
    "disarmo": "Non può attaccare con le armi",
    "provocazione": "Deve bersagliare chi lo ha provocato",
    "charme": "Attacca i propri alleati",
    "confuso": "Sceglie bersagli a caso",
    "non_bersagliabile": "Non può essere scelto come bersaglio",
    "invulnerabile": "Non subisce danni",
    "marchio": "Subisce +valore% danni",
    "vulnerabilita": "Subisce +valore% danni del tipo indicato",
    "resistenza": "Subisce −valore% danni del tipo indicato",
    "anti_cura": "Cure ricevute −valore%",
    "danno_bonus": "Infligge +valore% danni",
    "furto_vita": "Si cura del valore% del danno inflitto",
    "riflesso": "Restituisce il valore% del danno subito",
    "scudo": "Assorbe danni fino a valore",
    "salvavita": "Resta a 1 HP invece di morire (una volta)",
    "legame": "Il valore% del danno subito passa a chi ha creato il legame",
    "azioni_extra": "+valore azioni principali per turno",
    "reazioni_extra": "+valore reazioni per turno",
    "lanci_doppi": "Può lanciare due incantesimi con una sola azione",
    "stat_mod": "Statistica modificata di valore%",
    "non_ostile": "Non attacca per primo",
    "rivelato": "Non può diventare invisibile",
    "tick_danno": "Subisce valore danni (× stack) a inizio turno",
    "tick_cura": "Recupera valore HP (× stack) a inizio turno",
    "tick_percento": "Il danno o la cura a inizio turno è valore% della vita massima, non un numero di HP",  # D703
    # D4, D41: chi possiede l'abilità non riceve gli status indicati né i loro derivati, e non subisce il loro danno
    "immunita": "Immune agli status indicati (e ai loro derivati) e al loro danno",
    # D192: le abilità indicate raggiungono chi possiede l'abilità ovunque si trovi
    "portata": "Le abilità indicate lo raggiungono ovunque si trovi, anche lontano da chi le usa",
    # D378: il bersaglio «i propri pet» raggiunge anche le evocazioni di chi la possiede (app/engine.py)
    "comanda_evocazioni": "Le abilità sui propri pet raggiungono anche le sue evocazioni",
    # D386: ciò che gli eventi concedono a chi la possiede arriva anche ai suoi pet (app/eventi.py)
    "estende_ai_pet": "Ciò che gli eventi concedono a chi la possiede arriva anche ai suoi pet che sono con lui",
    # D354, D372: la visione (app/visione.py)
    "percepire": "Vede i campi indicati degli altri con il grado indicato (uno in meno se la sua lettura è più bassa "
                 "della furtività dell'altro)",
    "celare": "Gli altri vedono i campi indicati al più con il grado indicato, se non li percepiscono",
    "invisibilita": "È un'invisibilità: non si applica a chi è rivelato",
    "valore_negativo": "Il valore conta con il segno meno (−valore% danni inflitti)",
    # Passo 6c-2: letti da app/status_istanze.py (`fine_scontro`, `alla_morte`) e da routers/combat.py (morte)
    "termina_con_scontro": "Finisce quando lo scontro si chiude (D51)",
    "persiste_alla_morte": "Resta addosso anche dopo la morte (D50)",
    "malus_morte": "È la penalità che la morte applica (D50)",
    "bonus_morte": "È il bonus che la morte applica (D50)",
    # D391: le fasce del backlash. Il motore applica a chi lancia lo status di base della fascia (rules.BACKLASH_FASCE)
    "backlash_minore": "È il backlash minore che il lancio applica (D391)",
    "backlash_moderato": "È il backlash moderato che il lancio applica (D391)",
    "backlash_maggiore": "È il backlash maggiore che il lancio applica (D391)",
    "backlash_grave": "È il backlash grave che il lancio applica (D391)",
    "backlash_catastrofico": "È il backlash catastrofico che il lancio applica (D391)",
    # Passo 6c-3: letti da app/risorse.py (`contesto_riposo`) e da app/status_istanze.py (`dopo_riposo`)
    "riposo": "Contesto usato dal «Riposo del gruppo»; il valore è la durata proposta, in secondi (D56)",
    "rimosso_dal_riposo": "Il riposo del gruppo lo toglie (D56)",
    # D646, D668 (revisione 0159): letti da app/lavoro.py
    "lavoro": "Contesto di chi lavora a un'opera: il tempo dei suoi passaggi passa così (D668)",
    "stanchezza": "È la stanchezza di chi lavora: l'intensità è la fatica di oggi (D646)",
    # D660, D661, D716 (revisione 0178): l'usura. Li legge app/oggetti.py su una copia; addosso a una persona non fanno niente
    "in_uso": "È lo status che prende un oggetto con una durabilità quando lo si usa, o quando chi lo indossa viene colpito (D716)",
    "soglia_durabilita": "Su un oggetto la sua soglia è la durabilità dell'oggetto, e quanto se n'è accumulato è quanto manca (D716)",
    "rotto": "L'oggetto che ce l'ha non si usa e non dà niente, finché non lo si toglie (D716)",
    # D721: su uno status messo su una copia, o su una passiva che un oggetto concede. Letto da app/al_posto.py
    "non_si_vende": "Su un oggetto (uno status messo sopra, o una passiva che l'oggetto dà): non si vende e non si baratta, si può "
                    "solo donare (D721)",
    "non_si_cede": "Su un oggetto (uno status messo sopra, o una passiva o uno status che l'oggetto dà): lega chi lo ha, che non può "
                   "separarsene (D722)",
    # D703: letto da app/recupero.py
    "trattiene": "Chi lo porta non può smettere: «Fermati se…» della sua routine non vale (D703)",
    # D717: letto da engine.add_status; a mano decide il Master (D53)
    "arriva_nascosto": "Chi lo riceve non sa di averlo; lo vedono il Master e chi l'ha messo (D717)",
    # Passo 9: letto da app/status_istanze.py quando un'istanza a tempo finisce
    "avvisa_scadenza": "Quando scade, il Master riceve un avviso (D9)",
    # D341, D342 (revisione 0073): li porta lo status «Maledizione», e ogni maledizione li eredita. Li leggono
    # app/status.py (`dispellabile` della definizione) e app/maledizioni.py (la tab Maledizioni della scheda)
    "non_dissolvibile": "Un «dissolvi» generico non lo toglie: lo toglie solo ciò che toglie il suo ramo (D342)",
    "maledizione": "È una maledizione: la scheda lo mostra fra le Maledizioni (D341)",
    # D344 (revisione 0074): lo porta «Legame permanente». Lo legge app/famigli.py: chi lo ha addosso è un esemplare
    # legato al PG che lo ha applicato (un famiglio, una cavalcatura, un'evocazione)
    "legame_permanente": "Lega chi lo porta al PG che lo ha applicato: un famiglio, una cavalcatura (D344)",
    # D471 (revisione 0108): lo porta «Fermo nel tempo». Lo legge app/presenti.py: chi lo ha addosso non vive tempo
    "fermo_nel_tempo": "È fermo nel tempo: non vive tempo finché il Master non lo toglie (D471)",
    # D506 (revisione 0121): lo porta «Privo di sensi». Lo legge il motore (engine.stordisce) e la chiusura dello scontro
    "privo_di_sensi": "È privo di sensi: colpito «per stordire» è arrivato a 0, vivo; alla chiusura parte catturato (D506)",
    # D83: sta su un'abilità passiva, mai su una classe. Lo legge app/pg_abilita.py (`ha_flag`) per la Forgia degli
    # incantesimi: «il personaggio possiede un'abilità con questo flag?»
    "incantatore": "Chi la possiede è un incantatore",
    # D437, D439: capacità che una passiva concede (un talento, una specializzazione): di base non ci sono
    "frazionamento": "Chi la possiede sceglie il grado di lancio di un incantesimo, fino al proprio",
    "reazione_improvvisata": "Chi la possiede può improvvisare un incantesimo come reazione",
    # D446: fondere più fonti della regola `fusione_fonti_base`; il valore (un numero) dice quante, vuoto = quante vuole
    # D532: di base chi combatte non fa altro; con questa capacità (cloni, ubiquità) agisce anche fuori dallo scontro
    "ubiquita": "Chi la possiede agisce anche fuori dallo scontro mentre vi combatte (cloni, ubiquità)",
    "fusione_ampia": "Chi la possiede fonde più incantesimi della regola (il valore: quanti; vuoto: senza limite)",
    # D398: sta su una skill, il nucleo magico. Lo legge app/serialize.py (`magia_di`): il suo grado abbassa il divisore
    # del moltiplicatore magico (app/rules.py, `magic_divisor`)
    "nucleo_magico": "È il nucleo magico: il suo grado abbassa il divisore del moltiplicatore magico",
    # D300: stanno su una legge di successione. Li legge app/regni.py (`successione`) per la proposta del programma
    "rieleggibile": "Chi siede può essere scelto di nuovo",
    "candidati_elettori": "I candidati sono gli elettori stessi (la torre elegge uno dei suoi)",
    # D329–D332: stanno su un tipo di organizzazione. Li legge app/organizzazioni.py: ognuno è un pezzo che un tipo ha
    # o non ha, mai un «se è un regno» nel codice
    "esclusiva": "Si sta in una sola organizzazione di questo tipo (D331: il party, la gilda di giocatori)",
    "viaggiano_insieme": "I membri viaggiano insieme: fuori dagli scontri sono alleati e «insieme» (D125, D126)",
    "cittadinanza": "Se ne può essere cittadini; i cittadini conoscono le sue missioni (D298, D310)",
    "incassa_chi_chiude": "Le sue missioni le incassa chi le chiude, e ciò che concedono va a chi le fa (D310, D320)",
}

# D83: classi, razze, titoli e talenti non portano flag di comportamento (né modificatori, D82). Concedono entità;
# flag e modificatori stanno solo su ciò che agisce: abilità e status.
TIPI_SENZA_FLAG = ("classe", "razza", "titolo", "talento", "dio")  # D137: anche il dio
SENZA_FLAG = ("Una fonte (classe, razza, titolo, talento, dio) non porta flag di comportamento: il comportamento sta su "
              "un'abilità o su uno status, e la fonte li concede (D83).")

NOME_MAX = 120


class VoceNonValida(ValueError):
    pass


def norm(testo: str) -> str:
    """Forma di confronto: minuscola, senza accenti né spazi in eccesso. «  Dàrdo   Arcano » → «dardo arcano»."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _nome(testo: str) -> str:
    nome = re.sub(r"\s+", " ", str(testo or "")).strip()
    if not nome:
        raise VoceNonValida("Il nome non può essere vuoto.")
    if len(nome) > NOME_MAX:
        raise VoceNonValida(f"Nome troppo lungo: massimo {NOME_MAX} caratteri.")
    return nome


def _tipo(tipo: str, sottotipo: str) -> None:
    if tipo not in TIPI:
        raise VoceNonValida(f"Tipo di voce sconosciuto: {tipo}.")
    ammessi = SOTTOTIPI.get(tipo, ())
    if (sottotipo or ammessi) and sottotipo not in ammessi:
        raise VoceNonValida(f"Sottotipo «{sottotipo}» non valido per {tipo}" + (f": {', '.join(ammessi)}." if ammessi else "."))


def trova(db: Session, tipo: str, nome: str, sottotipo: str = "") -> Voce | None:
    """Voce con quel nome esatto (forma di confronto), o con quell'alias."""
    n = norm(nome)
    v = db.scalar(select(Voce).where(Voce.tipo == tipo, Voce.sottotipo == sottotipo, Voce.nome_norm == n))
    if v is not None:
        return v
    return db.scalar(select(Voce).join(VoceAlias, VoceAlias.voce_id == Voce.id)
                     .where(Voce.tipo == tipo, Voce.sottotipo == sottotipo, VoceAlias.testo_norm == n))


def crea(db: Session, tipo: str, nome: str, *, sottotipo: str = "", descrizione: str | None = None,
         creata_da: int | None = None, stato: str = "abbozzo") -> Voce:
    """Nuova voce. Rifiuta un nome già usato, anche come alias, dallo stesso tipo (D6: prima si cerca)."""
    _tipo(tipo, sottotipo)
    nome = _nome(nome)
    if stato not in STATI:
        raise VoceNonValida(f"Stato sconosciuto: {stato}.")
    esistente = trova(db, tipo, nome, sottotipo)
    if esistente is not None:
        raise VoceNonValida(f"Esiste già: «{esistente.nome}» (id {esistente.id}).")
    ora = _ora()
    v = Voce(tipo=tipo, sottotipo=sottotipo, nome=nome, nome_norm=norm(nome), descrizione=descrizione,
             stato=stato, creata_da=creata_da, created_at=ora, updated_at=ora)
    db.add(v)
    db.flush()
    return v


def aggiungi_alias(db: Session, voce: Voce, testo: str) -> VoceAlias:
    """Alias per la ricerca (D6). Rifiutato se è già il nome o l'alias di un'altra voce dello stesso tipo."""
    testo = _nome(testo)
    altra = trova(db, voce.tipo, testo, voce.sottotipo)
    if altra is not None and altra.id != voce.id:
        raise VoceNonValida(f"«{testo}» indica già «{altra.nome}» (id {altra.id}).")
    gia = db.scalar(select(VoceAlias).where(VoceAlias.voce_id == voce.id, VoceAlias.testo_norm == norm(testo)))
    if gia is not None or norm(testo) == voce.nome_norm:
        return gia or VoceAlias(voce_id=voce.id, testo=testo, testo_norm=norm(testo))
    a = VoceAlias(voce_id=voce.id, testo=testo, testo_norm=norm(testo))
    db.add(a)
    db.flush()
    return a


def cerca(db: Session, testo: str, tipo: str | None = None, *, archiviate: bool = False, limite: int = 20) -> list[Voce]:
    """Voci il cui nome o un alias contiene il testo (forma di confronto). Prima le corrispondenze esatte."""
    n = norm(testo)
    if not n:
        return []
    like = f"%{n.replace(chr(92), chr(92) * 2).replace('%', chr(92) + '%').replace('_', chr(92) + '_')}%"
    alias = select(VoceAlias.voce_id).where(VoceAlias.testo_norm.like(like, escape="\\"))
    q = select(Voce).where(or_(Voce.nome_norm.like(like, escape="\\"), Voce.id.in_(alias)),
                           Voce.nome_norm.not_like(f"%{SEGNO_OPERA}%"))  # D682: le opere non sono nel catalogo
    if tipo:
        q = q.where(Voce.tipo == tipo)
    if not archiviate:
        q = q.where(Voce.stato != "archiviata")
    voci = list(db.scalars(q.order_by(Voce.nome_norm).limit(limite * 2)))
    voci.sort(key=lambda v: (v.nome_norm != n, v.nome_norm))
    return voci[:limite]


def imposta_flag(db: Session, voce: Voce, flag: str, valore=None) -> VoceFlag:
    if flag not in FLAGS:
        raise VoceNonValida(f"Flag sconosciuto: {flag}.")
    if voce.tipo in TIPI_SENZA_FLAG:
        raise VoceNonValida(SENZA_FLAG)
    f = db.get(VoceFlag, (voce.id, flag))
    if f is None:
        f = VoceFlag(voce_id=voce.id, flag=flag, valore=valore)
        db.add(f)
    else:
        f.valore = valore
    db.flush()
    return f


def togli_flag(db: Session, voce: Voce, flag: str) -> None:
    f = db.get(VoceFlag, (voce.id, flag))
    if f is not None:
        db.delete(f)
        db.flush()


def ha_flag(db: Session, voce_id: int, flag: str) -> bool:
    """La sola domanda che il motore fa su un flag. Uno status eredita i flag di quello da cui deriva: per gli status
    la risposta risale la catena dei genitori (app/catena.py, D4 e D122)."""
    if flag not in FLAGS:
        raise VoceNonValida(f"Flag sconosciuto: {flag}.")
    if db.get(VoceFlag, (voce_id, flag)) is not None:
        return True
    voce = db.get(Voce, voce_id)
    if voce is not None and voce.tipo == "status":  # i flag propri di ogni antenato (app/catena.py)
        catena = catena_di(genitori(db), voce_id)
        propri = flag_di(db, catena)
        return any(flag in propri.get(i, ()) for i in catena)
    return False


def con_flag(db: Session, tipo: str, flag: str) -> list[int]:
    """Gli id delle voci di quel tipo che portano quel flag, dalla più vecchia."""
    if flag not in FLAGS:
        raise VoceNonValida(f"Flag sconosciuto: {flag}.")
    return list(db.scalars(select(VoceFlag.voce_id).join(Voce, Voce.id == VoceFlag.voce_id)
                           .where(VoceFlag.flag == flag, Voce.tipo == tipo).order_by(VoceFlag.voce_id)))


def flag_di(db: Session, voce_ids) -> dict[int, list[str]]:
    """I flag di più voci in una sola lettura: {id della voce: [flag, …]}. Chi non ne ha non compare. Letti una volta
    per sessione e per gruppo di voci finché nessuno scrive il catalogo (app/memo.py, scelta 4452)."""
    ids = tuple(sorted({i for i in voce_ids if i is not None}))
    if not ids:
        return {}

    def calcola() -> dict[int, list[str]]:
        out: dict[int, list[str]] = {}
        for vid, flag in db.execute(select(VoceFlag.voce_id, VoceFlag.flag).where(VoceFlag.voce_id.in_(ids))
                                    .order_by(VoceFlag.voce_id, VoceFlag.flag)):
            out.setdefault(vid, []).append(flag)
        return out
    return memo.di_catalogo(db, ("catalogo.flag_di", ids), calcola)


def nomi(db: Session) -> dict[int, str]:
    """Il nome di ogni voce del catalogo, {id: nome}, in una sola lettura per sessione finché nessuno scrive
    (app/memo.py; scelta 4103). Nessuno modifica il dizionario: si legge con `nome`."""
    return memo.di_catalogo(db, "catalogo.nomi", lambda: dict(db.execute(select(Voce.id, Voce.nome)).all()),
                            copia=False)


def nome(db: Session, vid) -> str | None:
    """Il nome della voce `vid`, None se non c'è. Con modifiche in sospeso lo legge dalla sessione (come
    `db.get`): un nome cambiato e non ancora scritto è già quello nuovo."""
    if vid is None:
        return None
    if memo.in_sospeso_nel_catalogo(db):
        v = db.get(Voce, vid)
        return v.nome if v is not None else None
    return nomi(db).get(vid)


def _norm_di_opera(voce: Voce, nome: str) -> str:
    """D682: due opere possono avere lo stesso nome. La forma di confronto porta l'id della voce, dopo un segno che
    nessuno scrive: resta unica, si cerca per nome, e nessun nome scritto altrove la trova al posto di un oggetto del
    catalogo."""
    return f"{norm(nome)}{SEGNO_OPERA}{voce.id}"


def e_opera(voce: Voce) -> bool:
    return SEGNO_OPERA in voce.nome_norm


def crea_opera(db: Session, nome: str, *, descrizione: str | None = None, creata_da: int | None = None) -> Voce:
    """La voce di un'opera (D682; app/opere.py): un oggetto definito, con un nome che può esserci già."""
    nome, ora = _nome(nome), _ora()
    v = Voce(tipo="oggetto", sottotipo="", nome=nome, nome_norm=f"{SEGNO_OPERA}{uuid4().hex}", descrizione=descrizione,
             stato="definita", creata_da=creata_da, created_at=ora, updated_at=ora)
    db.add(v)
    db.flush()
    v.nome_norm = _norm_di_opera(v, nome)
    db.flush()
    return v


def rinomina(db: Session, voce: Voce, nome: str) -> Voce:
    """Cambia il nome mostrato di una voce (l'id resta: nessun riferimento cambia). Rifiutato se il nome è già di
    un'altra voce dello stesso tipo; un'opera può avere il nome di un'altra (D682)."""
    nome = _nome(nome)
    if e_opera(voce):
        voce.nome, voce.nome_norm, voce.updated_at = nome, _norm_di_opera(voce, nome), _ora()
        db.flush()
        return voce
    altra = trova(db, voce.tipo, nome, voce.sottotipo)
    if altra is not None and altra.id != voce.id:
        raise VoceNonValida(f"Esiste già: «{altra.nome}» (id {altra.id}).")
    voce.nome, voce.nome_norm, voce.updated_at = nome, norm(nome), _ora()
    db.flush()
    return voce


def archivia(db: Session, voce: Voce) -> Voce:
    """Le voci non si cancellano: archiviata, sparisce dalle ricerche ma chi la possiede la conserva."""
    voce.stato = "archiviata"
    voce.updated_at = _ora()
    db.flush()
    return voce


def riattiva(db: Session, voce: Voce, stato: str = "definita") -> Voce:
    """Riporta nel catalogo una voce archiviata: torna a proporsi nelle ricerche. `stato` = quello che riprende."""
    if stato not in STATI or stato == "archiviata":
        raise VoceNonValida(f"Stato sconosciuto: {stato}.")
    voce.stato = stato
    voce.updated_at = _ora()
    db.flush()
    return voce


def descrivi(db: Session, voce: Voce, descrizione: str | None) -> Voce:
    """Cambia la descrizione di una voce; vuota = non ancora definita."""
    voce.descrizione = str(descrizione or "").strip() or None
    voce.updated_at = _ora()
    db.flush()
    return voce


def alias_di(db: Session, voce_ids) -> dict[int, list[str]]:
    """Gli alias di più voci in una sola lettura: {id della voce: [testo, …]}. Chi non ne ha non compare."""
    ids = sorted({i for i in voce_ids if i is not None})
    out: dict[int, list[str]] = {}
    if ids:
        for vid, testo in db.execute(select(VoceAlias.voce_id, VoceAlias.testo).where(VoceAlias.voce_id.in_(ids))
                                     .order_by(VoceAlias.id)):
            out.setdefault(vid, []).append(testo)
    return out


def imposta_alias(db: Session, voce: Voce, alias) -> None:
    """Gli alias di una voce diventano esattamente quelli indicati (maiuscole, accenti e spazi doppi non contano; il
    nome stesso della voce non è un alias). Rifiutato se uno indica già un'altra voce dello stesso tipo."""
    if isinstance(alias, str) or not all(isinstance(a, str) for a in alias):
        raise VoceNonValida("Alias: un elenco di testi.")
    voluti = {norm(a): a for a in alias if norm(a) and norm(a) != voce.nome_norm}
    if voluti and e_opera(voce):
        raise VoceNonValida("Un'opera non ha altri nomi: non è nel catalogo, e un nome la confonderebbe con le altre.")
    for riga in list(db.scalars(select(VoceAlias).where(VoceAlias.voce_id == voce.id))):
        if riga.testo_norm in voluti:
            voluti.pop(riga.testo_norm)
        else:
            db.delete(riga)
    db.flush()
    for testo in voluti.values():
        aggiungi_alias(db, voce, testo)


def imposta_x(db: Session, voce: Voce, x_ciclo: int | None) -> Voce:
    """Il grado X della voce (D8); vuoto = il valore predefinito, 10 (D11)."""
    voce.x_ciclo = x_ciclo
    voce.updated_at = _ora()
    db.flush()
    return voce


# ---------------------------------------------------------------- editor del catalogo

# I flag che l'editor del catalogo lascia mettere e togliere su ogni tipo di voce. Quelli degli status li elenca
# app/status.py (FLAG_STATUS). Un flag fuori dal suo tipo non farebbe nulla: nessun codice lo leggerebbe.
# D112, D113: **i comportamenti**. Sono i flag che dicono che cosa succede a chi li ha («salta il turno», «assorbe
# danni», «subisce valore danni a inizio turno»…). Li porta ciò che agisce: uno **status**, che agisce in proprio su
# chi lo porta (D113), oppure un'**abilità passiva**, di qualunque fonte (D119: il sistema non limita i pezzi). Un
# comportamento con un numero («+valore%») lo legge dall'intensità: dell'istanza dello status, oppure quella con cui
# la fonte concede la passiva. L'ordine è quello mostrato da sempre nell'editor delle meccaniche.
COMPORTAMENTI = (
    "salta_turno", "immobilizzato", "silenzio", "disarmo", "provocazione", "charme", "confuso", "non_bersagliabile",
    "invulnerabile", "marchio", "vulnerabilita", "resistenza", "anti_cura", "danno_bonus", "furto_vita", "riflesso",
    "scudo", "salvavita", "legame", "azioni_extra", "reazioni_extra", "lanci_doppi", "stat_mod", "non_ostile",
    "rivelato", "tick_danno", "tick_cura", "tick_percento")
# D4, D41: **l'immunità a uno status** è un comportamento di un'abilità passiva, con il suo dato (D121: gli status,
# per id). Uno status non tiene un dato così sulla definizione: chi rende immuni lo fa concedendo la passiva (D113),
# come ogni status che concede un'abilità. I comportamenti che un'abilità passiva può portare sono quindi quelli
# di sempre più l'immunità.
IMMUNITA = "immunita"
# D192: **la portata** è un comportamento di un'abilità passiva del bersaglio, con il suo dato (le abilità, per id):
# le abilità indicate raggiungono chi la possiede ovunque si trovi, anche quando non è insieme a chi le usa. Ciò che
# mantengono su di lui non finisce perché non sono più insieme (D124, D126). La porta il bersaglio, non l'abilità.
PORTATA = "portata"
# D354, D372: **percepire** e **celare** sono comportamenti di un'abilità passiva, con il loro dato (i campi di un
# portatore, ciascuno con un grado; app/dati_comportamento.py). Percepire: chi la possiede vede quel campo degli altri
# con quel grado (pieno se la sua lettura è almeno la furtività dell'altro, altrimenti uno sotto). Celare: gli altri
# vedono quel campo di chi la possiede al più con quel grado, se non lo percepiscono. Li legge app/visione.py
PERCEPIRE = "percepire"
CELARE = "celare"
# D378: **comanda le evocazioni** è un comportamento di un'abilità passiva, senza dato (un talento, es. di una classe
# fra evocatore e domatore): il bersaglio «i propri pet» di chi la possiede comprende anche le sue evocazioni.
COMANDA_EVOCAZIONI = "comanda_evocazioni"
# D386: **estende ai pet** è un comportamento di un'abilità passiva, senza dato: ciò che gli eventi (della sua
# organizzazione o suoi, D385) concedono a chi la possiede arriva anche ai suoi pet che sono con lui (non affidati a
# una stalla). Quelli del mondo i pet li hanno già. Lo legge app/eventi.py
ESTENDE_AI_PET = "estende_ai_pet"
COMPORTAMENTI_ABILITA = (*COMPORTAMENTI, IMMUNITA, PORTATA, PERCEPIRE, CELARE, COMANDA_EVOCAZIONI, ESTENDE_AI_PET)

FLAG_PER_TIPO = {
    "statistica": ("fede", "fortuna", "autorita", "commercio"),  # D606: app/prezzi.py
    "contesto": ("turno_scontro", "riposo"),
    "risorsa": ("segue_statistica", "legame_pet"),
    "sfera": ("sfera_pura",),
    "misura": ("posti_pet", "prezzi", "taglia_mercato"),  # D376 (app/famigli.py, le stalle); D607 (app/mercato.py)
    "categoria_oggetto": ("giro",),  # D607 (app/mercato.py)
    # sulle passive (app/abilita.py): `incantatore` (D83) e i comportamenti (D112); `nucleo_magico` (D398) su una skill
    "abilita": ("incantatore", "nucleo_magico", "frazionamento", "reazione_improvvisata", "ubiquita",
                "fusione_ampia", "non_si_vende", "non_si_cede",
                *COMPORTAMENTI_ABILITA),
    "legge_successione": ("rieleggibile", "candidati_elettori"),  # D300 (app/regni.py)
    # D329–D332 (app/organizzazioni.py)
    "tipo_organizzazione": ("esclusiva", "viaggiano_insieme", "cittadinanza", "incassa_chi_chiude"),
}


def flag_scelti(flags, ammessi) -> list[str]:
    """L'elenco di flag arrivato da un editor, controllato: testi, senza doppioni, tutti fra gli `ammessi`."""
    if isinstance(flags, str) or not all(isinstance(f, str) for f in flags):
        raise VoceNonValida("Flag: un elenco di nomi.")
    voluti = list(dict.fromkeys(flags))
    for f in voluti:
        if f not in FLAGS or f not in ammessi:
            raise VoceNonValida(f"«{f}» non è un flag di questo tipo di voce.")
    return voluti


def imposta_flags(db: Session, voce: Voce, flags, ammessi) -> None:
    """I flag della voce, fra gli `ammessi` per il suo tipo, diventano esattamente quelli indicati. Un flag che c'era
    già conserva il suo valore; quelli fuori da `ammessi` non si toccano."""
    voluti = flag_scelti(flags, ammessi)
    if voluti and voce.tipo in TIPI_SENZA_FLAG:
        raise VoceNonValida(SENZA_FLAG)
    for riga in list(db.scalars(select(VoceFlag).where(VoceFlag.voce_id == voce.id))):
        if riga.flag in ammessi and riga.flag not in voluti:
            db.delete(riga)
    db.flush()
    for f in voluti:
        if db.get(VoceFlag, (voce.id, f)) is None:
            db.add(VoceFlag(voce_id=voce.id, flag=f, valore=None))
    voce.updated_at = _ora()
    db.flush()


def definisci(db: Session, voce: Voce) -> Voce:
    """Un abbozzo (nato da un nome scritto di corsa: D6) diventa una voce definita quando il Master la cura."""
    if voce.stato == "abbozzo":
        voce.stato = "definita"
        voce.updated_at = _ora()
        db.flush()
    return voce


def imposta_stato(db: Session, voce: Voce, archiviata: bool) -> Voce:
    """Archivia la voce o la riporta nel catalogo. Chi la usa la conserva: nessun riferimento cambia."""
    return archivia(db, voce) if archiviata else riattiva(db, voce, "definita")


def testo(valore, massimo: int, cosa: str) -> str:
    """Un testo breve arrivato da un editor: senza spazi ai lati, non oltre `massimo` caratteri."""
    t = str(valore or "").strip()
    if len(t) > massimo:
        raise VoceNonValida(f"{cosa}: massimo {massimo} caratteri.")
    return t
