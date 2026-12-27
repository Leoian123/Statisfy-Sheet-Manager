"""La scheda di un PG, i PNG, le regole (`/api/characters`, `/api/npcs`, `/api/rules`)."""
from __future__ import annotations

from typing import Literal

from .. import models, oggetti, risorse, rules, status_istanze
from .base import Forma, campo, forse
from .classi import ClassePosseduta, RazzaCambio, RazzaPosseduta
from .comuni import TipoPortatore, Breve, FonteTratto, Polarita, SlotKey
from .devozione import Devozione
from .modificatori import Contributo, Spiegazione
from .oggetto_parti import ParteLetta
from .pg_abilita import AbilitaConosciuta, Insight
from .png import Scheda, SchedaComparsa
from .reputazione import RigaReputazione
from .talenti import TalentoPosseduto
from .titoli import TitoloPosseduto
from .vocabolari import Vocabolari


class RegnoBreve(Forma):
    """Un regno come lo mostra la scheda (D291, D298): per id, con il nome di adesso. D489: un regno nascosto che il PG
    non conosce arriva come `{id: null, nome: "????", nascosto: true}`."""
    id: int | None
    nome: str
    archiviato: bool
    nascosto: bool = forse()


type Pvp = Literal["Bianco", "Grigio", "Rosso"]


class CharacterGilda(Forma):
    nome: str
    ruolo: str


class Profile(Forma):
    """Profilo descrittivo (solo testo, nessun effetto sulle regole)."""
    eta: str
    sesso: str
    patria: str
    alleanze: str
    capelli: str
    occhi: str
    abbigliamento: str
    segni: str
    statura: str


class StatRow(Forma):
    stat_id: int | None = forse("La statistica del catalogo (assente in una riga che il client sta ancora componendo).")
    code: str
    name: str
    kind: Literal["base", "avanzata"]
    iniziale: int
    creazione: int
    investiti: int
    levelup: int
    altro: int
    titoli: int = campo("Bonus fissi dei titoli del catalogo posseduti: calcolato dal server dai titoli (passo 9, "
                        "D21), mai inserito a mano.")
    oggetti: int = campo("Bonus degli oggetti equipaggiati: calcolato dal server, mai inserito a mano.")
    note: str | None = forse()
    modificatori: Spiegazione = forse("C'è solo se un modificatore (di un'abilità passiva che possiede) tocca il "
                                      "totale: la spiegazione del calcolo (D17).")
    total: float


class CharacterMagia(Forma):
    nucleo: int


# Risorse correnti: {chiave: valore}. La chiave è il codice minuscolo della risorsa ("hp", "mp", "sp", "ki"…). HP,
# MP e SP ci sono sempre; le altre solo se il personaggio le possiede (vedi `Character.risorse`).
type Resources = dict[str, float]

# Come si mostra una risorsa: una barra, oppure un contatore a tacche (le risorse che si accumulano e si
# spendono).
type ResourceLook = Literal[*risorse.ASPETTI]


class OwnedResource(Forma):
    """Una risorsa che il personaggio possiede, come la descrive il catalogo: nome, codice, colore e aspetto vengono
    dalla definizione. `turno` = quanto cambia a fine turno di scontro (null = in combattimento non si rigenera;
    negativo = si disperde). I valori arrivano esatti, con i decimali: si arrotondano solo qui, quando si mostrano."""
    id: int
    code: str
    codice: str
    name: str
    colore: str
    di_sistema: bool
    value: float
    max: float
    aspetto: ResourceLook = forse()
    turno: float | None


class StatusAddossoBlocco(Forma):
    abilita_id: int
    abilita: str
    grado: int
    rami: float


class StatusAddossoOrigine(Forma):
    tipo: TipoPortatore
    id: int
    nome: str


class StatusAddossoAggiunte(Forma):
    status_id: int
    nome: str
    valore: int
    flags: list[str]


class StatusAddosso(Forma):
    """Uno status addosso a un portatore: la durata è in secondi (`null` = perenne), `turni` la stessa in turni di
    scontro (0 = perenne)."""
    id: int | None = campo("null = posseduto come tratto (`tratto`): non è un'istanza, non si modifica e non si "
                           "toglie")
    status_id: int
    nome: str
    descrizione: str
    polarita: Polarita
    durata_s: int | None
    turni: int
    stack: int
    valore: float
    chiave: str = campo("a cosa si riferisce, come si mostra: la statistica modificata o il nome del tipo di danno")
    tipo_danno: str | None = forse("il tipo di danno a cui si riferisce, come riferimento del catalogo (un tipo di "
                                   "sistema o `voce:<id>`)")
    origine_voce_id: int | None
    applicata_at: str
    veicolo: Literal[*status_istanze.VEICOLI] | None = forse(
        "l'origine (D55): come è arrivato (`mano` = dato dal Master, `abilita` = da un'abilità usata, `sistema` = "
        "dal programma: morte, combinazione, soglia; vuoto = non registrato) e, per un'abilità, il suo nome e il PG "
        "che l'ha usata")
    origine_pg_abilita_id: int | None = forse("`origine_pg_abilita_id` = l'istanza che l'ha causato; "
                                              "`origine_abilita` = il nome della sua definizione, letto adesso dal "
                                              "catalogo (non è salvato). Vuoti per ciò che non è un'abilità del "
                                              "catalogo (l'attacco di una creatura).")
    statistica_id: int | None = forse("La statistica del catalogo a cui lo status si riferisce (una «Modifica» di "
                                      "STR), per id; `chiave` ne è il nome.")
    origine_abilita: str | None = forse()
    usata_da_pg_id: int | None = forse()
    usata_da: str | None = forse()
    visibile: bool = forse("falso = il giocatore non lo vede (lo riceve solo il Master)")
    flags: list[str] = forse("i comportamenti dello status (es. `scudo`): uno scudo si riconosce da qui, mai dal "
                             "nome")
    tratto: FonteTratto | None = forse("passo 9: lo ha perché una fonte che possiede (un titolo) glielo concede "
                                       "come tratto; lo perde con la fonte")
    blocco: StatusAddossoBlocco | None = forse("D89: lo status limita un'abilità del personaggio a un grado "
                                               "usabile; `rami` = moltiplicatore del progresso dei rami che ne "
                                               "discendono (1 = nessun effetto, 0 = fermi)")
    finche_origine: bool = forse("D124: la durata è «finché l'origine lo mantiene» (`durata_s` è vuoto e il tempo "
                                 "non la fa scadere)")
    origine: StatusAddossoOrigine | None = forse("chi l'ha causato e, con `finche_origine`, chi lo mantiene: un "
                                                 "portatore, per id (il nome letto adesso)")
    effetti: list[str]
    aggiunte: list[StatusAddossoAggiunte]
    eccezione: int | None


class RequisitoMancante(Forma):
    statistica_id: int | None
    codice: str
    richiesto: float = campo("ciò che serve a questo portatore: il requisito dell'oggetto per la sua quota")
    attuale: float


class QuotaRequisiti(Forma):
    """D649: quanto contano i requisiti di un oggetto per chi lo porta, se non contano per intero."""
    valore: float = campo("in percentuale; 0 = esente")
    perche: list[str] = campo("chi la cambia, da leggere: «Dono del fabbro −20»")


class UsoOggettoCaricheIstanza(Forma):
    max: int
    disponibili: int
    spese: int
    ricarica_s: int | None
    ricarica_tot_s: int | None


class UsoOggetto(Forma):
    abilita_id: int
    nome: str
    consuma: bool
    vale_se: Literal[*oggetti.STATI]
    grado: int | None = forse("D174: il grado a cui l'oggetto esegue l'abilità (vuoto = 1), qualunque sia quello di "
                              "chi lo usa")
    cariche: int | None = forse("D166: la carica sull'istanza (quante ne ha ogni copia; vuoto = nessuna) e in "
                                "quanti secondi di tempo di gioco tornano (vuoto = non tornano con il tempo)")
    ricarica_s: int | None = forse()
    valore: int | None = forse("D506: il numero fisso al posto delle formule dell'abilità («cura 80»; vuoto = le "
                               "formule) e se l'uso paga i costi dell'abilità (no = solo l'azione e la copia, "
                               "niente Mana)")
    costo: bool = forse()
    cariche_istanza: UsoOggettoCaricheIstanza | None = forse(
        "solo sulla copia di un portatore: le sue cariche (disponibili, spese, quanto manca)")


class UsoIstanza(UsoOggetto):
    usabile: bool
    su_oggetto: bool = campo("D714: si usa su un altro oggetto che il portatore ha con sé")


class PromessaOpera(Forma):
    """Una promessa di un'opera e com'è riuscita (D648, D665)."""
    id: int
    promessa: str
    qualita: Breve = campo("la qualità, con il difetto già tolto (D647)")
    qualita_senza_difetto: Breve
    potenza: float | None
    difetto: Breve | None = campo("la passiva che la indebolisce")


class OperaChi(Forma):
    tipo: str
    id: int
    nome: str


class OperaDi(Forma):
    """Ciò che un oggetto ha in più perché qualcuno l'ha creato (D682)."""
    base_id: int | None = campo("l'oggetto del catalogo da cui è nata")
    base: str | None
    qualita: Breve | None = campo("la più bassa fra le promesse (D665)")
    promesse: list[PromessaOpera]
    fatta_da: OperaChi | None = forse("solo nell'elenco del Master (D354)")


class CopiaDi(Forma):
    """Una copia di un oggetto, per sceglierla."""
    id: int
    nome: str
    quantita: int


class StatusCopia(Forma):
    """Uno status messo su una copia (D714)."""
    id: int
    status_id: int
    nome: str
    descrizione: str
    durata_s: int | None = campo("vuoto = finché non viene tolto")
    stack: int
    valore: float
    finche_origine: bool = campo("D124: dura finché chi l'ha messo lo mantiene")
    usura: bool = campo("D716: viene dall'uso (in uso, usura, rotto): la scheda lo dice già con la durabilità")
    occulta: int | None = forse("solo al Master: 0 = lo vedono tutti, n = chi ha almeno quella Lettura, vuoto = nessuno")
    vista: bool = forse("solo al Master: chi ha la copia se ne accorge")
    messo_da: str | None = forse("solo al Master: chi l'ha messo; vuoto = il Master")


class IstanzaOggetto(Forma):
    """La copia di un oggetto che un portatore ha (D163, revisione 0049): nome e dati letti adesso dalla definizione."""
    id: int
    oggetto_id: int
    nome: str
    descrizione: str
    quantita: int
    durabilita: int | None = campo("quanto regge ancora: la massima meno l'usura; 0 = è rotta (D716)")
    durabilita_max: int | None
    rotta: bool = campo("D716: non si usa e non dà niente, finché non la si aggiusta")
    alternativa: int | None = campo("l'alternativa di slot in cui è indossata; null = nella borsa")
    indossata: list[SlotKey] = campo("gli slot che occupa adesso; vuoto = nella borsa")
    impilabile: bool
    peso: float | None
    valore: float | None = campo("in corone: contratto, il programma non lo legge (D161)")
    categorie: list[int]
    categorie_nomi: list[Breve] = forse("le categorie con il nome, per la scheda dell'oggetto")
    rarita: str | None = forse("la rarità della definizione: chiave, id e nome mostrato (vuoti = senza rarità)")
    rarita_id: int | None = forse()
    rarita_nome: str = forse()
    archiviato: bool
    slot: list[list[SlotKey]] = forse("le alternative di slot della definizione (vuoto = non si indossa)")
    requisiti_mancanti: list[RequisitoMancante] = forse("D649: i requisiti che il portatore non raggiunge; "
                                                        "finché ne manca uno non la indossa")
    requisiti_quota: QuotaRequisiti | None = forse("D649: quanto contano i requisiti per lui; null = per intero")
    concede: list[str] = forse("i testi di ciò che l'oggetto dà (D113, D164)")
    opera: OperaDi | None = forse("D682: com'è riuscita, se è un'opera")
    uso: UsoIstanza | None = forse("D166: l'uso dell'oggetto; `usabile` = lo stato lo permette adesso")
    status: list[StatusCopia] = forse("D714: gli status messi su questa copia; a chi gioca solo quelli di cui si accorge")
    parti: list[ParteLetta] = forse("D507: solo al Master, le parti del testo con la condizione e se il portatore "
                                    "le legge (`descrizione` è il testo che il portatore legge adesso)")


class EsemplareSpecie(Forma):
    id: int
    nome: str
    rarita: str | None
    rarita_nome: str
    cavalcabile: bool
    livello_riferimento: int
    abbozzo: bool


class EsemplareStatistiche(Forma):
    statistica_id: int
    codice: str
    nome: str
    base: int
    crescita: int
    valore: int


class EsemplareRisorse(Forma):
    codice: str
    nome: str
    colore: str
    valore: int | None
    massimo: int | None


class AbilitaEsemplare(Forma):
    """D344–D350 (revisione 0074): un pet è un esemplare di una specie del bestiario, legato al PG dallo status «Legame
    permanente». Statistiche e risorse vengono dalla specie al suo livello (D345); le abilità sono quelle della
    specie (`da` = "specie"), quelle che una fonte gli concede adesso (`da` = "concessa", `fonte`: un evento, D386)
    e le sue (`da` = "sua", D346)."""
    id: int | None
    abilita_id: int
    nome: str
    tipo: str
    descrizione: str
    grado: int
    pct: int
    x: int
    da: Literal["specie", "concessa", "sua"]
    fonte: str = forse()


class Maledizione(StatusAddosso):
    """D341 (revisione 0073): una maledizione è uno status del ramo «Maledizione» addosso al PG: la riga di
    `StatusAddosso`, più ciò che fa ai numeri (`effetti`) e ciò che concede (`concede`), da leggere."""
    effetti: list[str]
    concede: list[str]
    eccezione: int | None
    aggiunte: list[StatusAddossoAggiunte]


class EsemplareLegame(Forma):
    valore: int
    massimo: int
    soglia: int = forse()
    conta: bool = forse()


class EsemplareMossa(Forma):
    """D711: una mossa di un pet; fra quelle pronte usa la priorità più alta"""
    abilita_id: int
    nome: str
    descrizione: str
    priorita: int


class Esemplare(Forma):
    id: int
    nome: str
    nome_proprio: str | None
    specie: EsemplareSpecie
    livello: int
    exp_pct: int
    viva: bool
    descrizione: str
    statistiche: list[EsemplareStatistiche]
    risorse: list[EsemplareRisorse]
    abilita: list[AbilitaEsemplare]
    mosse: list[EsemplareMossa]
    legame_id: int | None
    maledizioni: list[Maledizione] = campo("D362: le maledizioni che ha addosso (le nascoste solo al Master), come "
                                           "la tab della scheda")
    stalla: Breve | None = forse("D376: la stalla (un possedimento) a cui è affidato; null = con il padrone")
    legame: EsemplareLegame | None = forse("D377: il legame con il padrone (0–massimo). Il Master lo vede sempre, "
                                           "con la soglia e se conta nel controllo; il giocatore solo se la visione "
                                           "glielo dà (null = non lo vede).")


class Famigli(Forma):
    """I pet del PG: il controllo (quanti ne può legare, D350), quanti ne ha, gli esemplari. `in_campo` (D375): quanti
    pet il PG può avere in campo insieme in uno scontro (una derivata, di base 1). `legati` = quelli con il PG
    (contano nel controllo); `affidati` (D376) = quelli in una stalla."""
    controllo: int
    in_campo: int = forse()
    legati: int
    affidati: int = forse()
    esemplari: list[Esemplare]


class CombatCooldowns(Forma):
    name: str
    turns: int
    abilita_id: int = forse()
    secondi: int = forse()
    lunga: bool = forse()
    usi: int = forse()


class Combat(Forma):
    position: str
    turn: int
    cooldowns: list[CombatCooldowns] = campo("Le ricariche in corso. Quelle di un'abilità del catalogo portano "
                                             "`abilita_id` (D86: la ricarica è dell'abilità, una sola per tutte le "
                                             "sue istanze) e il tempo di gioco che manca (`secondi`); `lunga` = non "
                                             "è in turni di scontro (ore, giorni, mesi, anni: D73) e «Nuovo "
                                             "scontro» non la svuota. Senza `abilita_id` è un promemoria scritto a "
                                             "mano prima del catalogo. `usi` = gli usi già fatti da quando la "
                                             "ricarica è partita (D96), per quelle delle abilità del catalogo.")
    log: list[str]
    log_at: list[str] = forse("Ora ISO di ogni riga di `log` (parallelo dalla fine; \"\" = riga senza ora).")
    log_gioco: list[int | str | None] = forse("D511: l'ora del mondo di ogni riga di `log` (parallelo dalla fine; "
                                              "null = riga di prima, senza).")


class DeathStatus(Forma):
    id: int
    nome: str
    descrizione: str
    polarita: Polarita
    durata_s: int | None
    stack: int = forse()


class Death(Forma):
    lost: float
    malus: str = campo("il testo del malus e del bonus, ricavato dai due status che la morte applica (vuoto se non "
                       "applicati)")
    bonus: str
    protected: bool
    status: list[DeathStatus] = forse("i due status ricevuti morendo (nessuno se il livello è protetto); `stack` = "
                                      "quanti ne ha addosso dopo questa morte: il malus si somma a ogni morte (D57)")
    persi: list[str] = forse("i nomi degli status persi con la morte")


type DerivedFmt = Literal["int", "int1", "kg", "pct", "permin", "mult", "dec"]


class TettoDerivataCambiatoDa(Forma):
    id: int | None
    nome: str | None
    passiva: str | None
    origine: str


class TettoDerivata(Forma):
    """Il tetto di una derivata (D69: critico e blocco): quello che vale adesso, se ha tagliato il valore, chi lo ha
    cambiato."""
    predefinito: int
    valore: int
    tagliato: bool
    prima: float
    cambiato_da: list[TettoDerivataCambiatoDa]


class Derived(Forma):
    key: str
    label: str
    fmt: DerivedFmt
    base: float
    bonus: int
    value: float
    formula: str
    explain: str
    modificatori: Spiegazione = forse("C'è solo se un modificatore tocca la derivata (il valore finale o un "
                                      "parametro della formula): il calcolo (D17).")
    src: str
    note: str | None = forse()
    cap: int | None = forse("il tetto che vale adesso per questo personaggio (D69); `tetto` dice se ha tagliato e "
                            "quale talento lo ha cambiato")
    tetto: TettoDerivata = forse()
    contributi: list[Contributo] = forse("i termini della formula, ciascuno con il contributo della sua statistica "
                                         "(D113 §5); quelli cambiati da un modificatore si leggono nel tooltip")
    disputed: bool


class CharacterFreePoints(Forma):
    total: int
    used: int
    left: int


class Character(Forma):
    id: int
    owner_id: int
    owner_name: str
    name: str
    classe: str = campo("Il nome della classe attuale, letto dal catalogo (passo 11); \"\" se non ha classi del "
                        "catalogo.")
    classi: list[ClassePosseduta] = campo("Le classi del catalogo che ha acquisito, dalla prima: l'ultima è la "
                                          "classe attuale.")
    razza: RazzaPosseduta | None = campo("La razza del catalogo (null finché il Master non la sceglie).")
    razza_storia: list[RazzaCambio] = campo("D554: i cambi di razza, dal più recente, con i nomi di allora.")
    level: int
    exp_pct: float
    regno_di_partenza: RegnoBreve | None = campo("D291, D298 (revisione 0067): il regno di partenza "
                                                 "(un'indicazione) e la cittadinanza, regni per id")
    luogo_di_partenza: Breve | None = campo("D527: il luogo da cui è partito chi non è partito da un regno")
    cittadinanza: RegnoBreve | None
    pvp: Pvp
    gilda: CharacterGilda
    profile: Profile
    stats: list[StatRow]
    magia: CharacterMagia = campo("D398: il grado della skill con il flag «nucleo_magico» (in lettura; non si "
                                  "scrive più)")
    resources: Resources
    risorse: list[OwnedResource]
    status: list[StatusAddosso] = campo("Gli status che il personaggio ha addosso, dentro e fuori dagli scontri (li "
                                        "cambia solo il Master).")
    abilita: list[AbilitaConosciuta] = campo("Le abilità del catalogo che il personaggio conosce (passo 7b): un "
                                             "albero già ordinato, con l'abilità effettiva di ogni nodo.")
    insight: list[Insight] = forse("Gli insight applicati (D88): ciò che il programma ha dato da solo quando il "
                                   "personaggio ha ricevuto di nuovo un'abilità che aveva già.")
    titoli: list[TitoloPosseduto] = campo("I titoli del catalogo che possiede (passo 9): nome, rarità, bonus e "
                                          "concessioni letti adesso dal catalogo.")
    talenti: list[TalentoPosseduto] = campo("I talenti del catalogo che possiede (passo 10), ognuno con la rarità a "
                                            "cui lo possiede.")
    devozioni: list[Devozione] = forse("D137: gli dei di cui è devoto, con ciò che ognuno dà.")
    oggetti: list[IstanzaOggetto] = campo("D163: le copie degli oggetti che porta")
    famigli: Famigli = campo("D344, D350: gli esemplari legati al PG e il suo controllo")
    maledizioni: list[Maledizione] = campo("D341: gli status del ramo «Maledizione» che ha addosso (le nascoste "
                                           "solo al Master, D53)")
    reputation: list[RigaReputazione]
    combat: Combat
    ubiquita: bool = campo("D532: una capacità concessa lo fa agire fuori dallo scontro mentre vi combatte.")
    death: Death | None = forse()
    derived: list[Derived]
    totals: dict[str, float]
    free_points: CharacterFreePoints
    power_rank: str
    next_talent_level: int | None


class NpcHistory(Forma):
    session: int
    text: str
    at: str


class PersonalitaSanno(Forma):
    pg_id: int
    npc_ids: list[int]


class Personalita(Forma):
    """D589, D590: le personalità dello stesso PNG (solo il Master)."""
    corpo: Breve = campo("Il PNG che ha il corpo: vita, statistiche, livello, abilità, oggetti, memoria.")
    in_scena_id: int = campo("La personalità che si incontra adesso.")
    tutte: list[Breve] = campo("Tutte, prima quella che ha il corpo.")
    sanno: list[PersonalitaSanno] = campo("I PG che sanno che queste personalità sono la stessa persona.")


class Npc(Forma):
    id: int
    name: str
    level: int
    race: str = campo("Il nome della razza del catalogo, per mostrarlo (\"\" se non ne ha una). Non si scrive: la "
                      "razza si sceglie per id.")
    razza: Breve | None = forse("La razza del catalogo (passo 11).")
    place: str
    possedimento: Breve | None = forse("D496: il possedimento dove vive, per id (facoltativo; `place` resta la zona "
                                       "scritta del generatore).")
    si_trova: Breve | None = forse("D508: dove si trova adesso (in custodia, in arresto…), per id e separato da "
                                   "dove vive.")
    specie: Breve | None = forse("D508: la specie da cui viene, se è stato un esemplare (resta scritta anche senza "
                                 "una razza con quel nome).")
    alias: list[Breve] = forse("D508: gli altri nomi; ognuno si rivela come un dato («Rivela a…»).")
    personalita: Personalita | None = forse("D589: solo se il PNG ne ha più di una.")
    role: str
    note: str = campo("D536: le note del Master.")
    last: str
    secret: str
    history: list[NpcHistory]
    dettaglio: Literal["comparsa", "scheda", "completa"] = forse(
        "Sezione PNG: comparsa → scheda → completa. I PNG scritti a mano prima della sezione sono «completa» senza "
        "scheda.")
    scheda: Scheda | SchedaComparsa | None = forse()
    devozioni: list[Devozione] = forse("D137: gli dei di cui è devoto, con ciò che ognuno dà.")
    titoli: list[TitoloPosseduto] = forse("D282: i titoli e le classi, come per un PG (la classe attuale è "
                                          "l'ultima).")
    classi: list[ClassePosseduta] = forse()


class SlotDef(Forma):
    id: int = campo("La voce del catalogo (D534).")
    key: SlotKey
    label: str
    side: Literal["left", "right", "bottom"]


class RulesConfigCreation(Forma):
    base: int
    bonus_points: int
    min: int
    name_min: int
    name_max: int


class TalentoLivello(Forma):
    """D570: un livello della scala dei talenti, con la rarità del talento che spetta."""
    livello: int
    rarita_id: int
    rarita: str


class RulesConfigLevel(Forma):
    auto_per_level: int
    free_per_level: int
    talent_levels: list[TalentoLivello]
    exp_per_level: int = forse()


type SourceKey = Literal[*rules.SOURCE_KEYS]


class RulesConfigSources(Forma):
    key: SourceKey
    label: str
    help: str


class RarityDef(Forma):
    """`chiave` = la chiave stabile della scala chiusa (passo 9); `name` e `key` sono quelli di prima."""
    name: str
    key: str
    chiave: str = forse()
    grade: int
    weapon_base: tuple[int, int | None]


class RulesConfigRarita(Forma):
    chiave: str
    nome: str
    grado: int


class RulesConfigPowerRanks(Forma):
    min: int
    name: str


class RulesConfig(Forma):
    creation: RulesConfigCreation
    level: RulesConfigLevel
    sources: list[RulesConfigSources]
    grades: list[str]
    rarities: list[RarityDef]
    rarita: list[RulesConfigRarita] = forse("la scala chiusa delle rarità, con chiave stabile e nome mostrato "
                                            "(passo 9, D18)")
    positions: list[str]
    vocabolari: Vocabolari = campo("D524: i vocabolari chiusi del motore con i loro nomi (app/vocabolari.py)")
    power_ranks: list[RulesConfigPowerRanks]
    slots: list[SlotDef]


class PreviewResponse(Forma):
    totals: dict[str, int]
    derived: list[Derived]


class CharacterSummary(Forma):
    id: int
    owner_id: int
    owner_name: str
    name: str
    classe: str
    level: int
    exp_pct: int
    regno_di_partenza: RegnoBreve | None = campo("D291, D298 (revisione 0067): il regno di partenza "
                                                 "(un'indicazione) e la cittadinanza, regni per id")
    luogo_di_partenza: Breve | None = campo("D527: il luogo da cui è partito chi non è partito da un regno")
    cittadinanza: RegnoBreve | None
    pvp: Pvp
    gilda: CharacterGilda
    power_rank: str
    hp: int
    hp_max: int


class CartaRegno(Forma):
    """La carta di un regno (D489), gemella dell'aspetto delle classi (D486): vuoti = non ancora scritti."""
    stile: str
    atmosfera: str
    adatto_a: str
    colore: str
    icona: str


class RegnoPartenza(CartaRegno):
    """Un regno della creazione (`GET /api/regni/partenza`, D291, D489), con le opportunità, l'accesso e la carta. Al
    giocatore un regno nascosto arriva come un posto «????»: `id` e `nome` null, testi e carta vuoti."""
    id: int | None
    nome: str | None
    descrizione: str
    opportunita: str
    accesso: Literal[*models.ACCESSI_REGNO]
    motivo: str


class LuogoPartenza(Forma):
    """Un luogo da cui si può partire (`GET /api/regni/partenza/luoghi`, D527)."""
    id: int
    nome: str
    descrizione: str
    tipo: str
