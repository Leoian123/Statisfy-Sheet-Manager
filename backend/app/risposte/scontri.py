"""Gli scontri (`/api/scontri`)."""
from __future__ import annotations

from typing import Any, Literal

from .. import ricompense
from .base import Forma, campo, forse
from .catalogo import SpecieProposta
from .comuni import Breve, Polarita
from .mech import MechActionSlot, MechCost, MechDuration, MechKind, MechTarget, MechTiming
from .pg_abilita import ParadigmTree
from .scheda import CopiaDi, ResourceLook
from .studio import StudioScelte

# D506: come è finito un nemico nello scontro.
type EsitoNemico = Literal[*ricompense.ESITI]


class NemicoChiusura(Forma):
    cid: str
    nome: str
    livello: int
    rarita: str
    sconfitto: bool
    uscito: bool
    creatura_id: int | None
    contato: bool
    inerme: bool
    privo_di_sensi: bool = forse("D506: privo di sensi alla chiusura (parte «catturato»)")
    esito: EsitoNemico | None = forse("D506, D553: come è finito; il Master lo cambia. Ogni esito vale la parte "
                                      "dell'EXP che dice `esiti`.")
    fuggito: bool


class RigaExp(Forma):
    """D408: una riga dell'EXP che la chiusura dà a un PG (ricalcolata sul suo livello)."""
    pg_id: int
    nome: str
    livello: int
    exp_pct: int
    piena: float
    pct: float
    livello_dopo: int
    exp_dopo: float
    saliti: int
    parti: list[str]
    bonus_exp: float


class BottinoDisponibileDa(Forma):
    cid: str
    nome: str
    creatura_id: int


class BottinoDisponibile(Forma):
    istanza_id: int
    oggetto_id: int
    nome: str
    quantita: int
    da: BottinoDisponibileDa


class BottinoIncontro(Forma):
    """D553: un oggetto del bottino dell'incontro della Forgia."""
    oggetto_id: int
    nome: str
    quantita: int


class EsitoNemicoChiusura(Forma):
    """D506, D553: un esito di un nemico, con la parte dell'EXP che vale e se è una vittoria."""
    esito: EsitoNemico
    nome: str
    fattore: float
    vinto: bool


class AnteprimaRicompense(Forma):
    """D408: ciò che la chiusura di uno scontro darebbe (GET /api/scontri/{id}/ricompense)."""
    scontro_id: int
    nome: str
    attivo: bool
    gia_assegnate: bool
    exp_gia_data: bool
    modo: Literal[*ricompense.MODI]
    nemici: list[NemicoChiusura]
    exp: list[RigaExp]
    bottino: list[BottinoDisponibile]
    bottino_incontro: list[BottinoIncontro]
    vittoria: bool
    esiti: list[EsitoNemicoChiusura]
    destinatari: list[Breve]


class EsitoRicompenseBottinoDa(Forma):
    cid: str
    nome: str
    creatura_id: int


class EsitoRicompenseBottino(Forma):
    pg_id: int
    nome: str
    oggetto_id: int
    oggetto: str
    quantita: int
    da: EsitoRicompenseBottinoDa | None


class EsitoRicompense(Forma):
    exp: list[RigaExp]
    bottino: list[EsitoRicompenseBottino]
    messaggi: list[str]


type Side = Literal["alleati", "nemici"]


class CombatantResourceRegen(Forma):
    ogni: int
    quanto: float


class CombatantResource(Forma):
    """Una risorsa posseduta da un combattente. Per le tre di sistema il valore sta nei campi `hp`/`mp`/`sp` del
    combattente (`campo`); per le altre qui, in `att` e `max`. `regen` = quanto recupera a fine turno."""
    id: int
    codice: str
    nome: str
    colore: str
    campo: Literal["hp", "mp", "sp"] | None
    aspetto: ResourceLook = forse()
    att: float = forse()
    max: int = forse()
    regen: CombatantResourceRegen | None
    vista: str = forse()


class ActiveStatusFincheOrigine(Forma):
    cb: str = forse()
    chi: dict[str, int] = forse()
    chiave: str = forse()


class ActiveStatusAbilita(Forma):
    istanza: int | None = campo("vuota se viene dall'uso di un oggetto")
    voce: int | None


class ActiveStatusAggiunte(Forma):
    status_id: int
    valore: int
    nome: str
    mod: dict[str, bool]
    negativo: bool
    stat: str


class ActiveStatusUsataDa(Forma):
    creatura_id: int


class ActiveStatus(Forma):
    nome: str
    polarita: Polarita
    stack: int
    turni: int
    valore: float
    stat: str
    fonte: str
    mod: dict[str, bool]
    status_id: int | None = forse("Definizione del catalogo degli status; null = etichetta senza meccanica, non nel "
                                  "catalogo.")
    durata_s: int | None = forse("Secondi rimanenti (`turni` è la stessa durata in turni); null = finché non viene "
                                 "rimosso.")
    istanza: int = forse("Id dell'istanza salvata sul portatore (PG e creature); assente per etichette ed "
                         "evocazioni.")
    nascosto: bool = forse("Il giocatore non lo vede: arriva solo al Master (ai giocatori il server non lo manda).")
    finche_origine: ActiveStatusFincheOrigine = forse("D124: dura «finché l'origine lo mantiene». `cb` = il "
                                                      "combattente che lo mantiene (se è nello scontro), `chi` = il "
                                                      "portatore salvato ({pg_id: 3}), `chiave` = l'abilità con cui "
                                                      "lo mantiene (la sua chiave nello scontro).")
    effetti: list[str] = forse("D503: ciò che fa, in numeri, dai modificatori del catalogo («DEX −5»)")
    durata: str = forse("D503: la durata che resta come la dice la plancia («60 min», «3 turni»)")
    dispellabile: bool
    negativo: bool
    tratto: int = forse("D80: dura finché dura la fonte che lo concede; non è un'istanza salvata")
    veicolo: str = forse()
    origine: int = forse()
    abilita: ActiveStatusAbilita = forse()
    usata_da_pg: int = forse()
    eccezione: int = forse()
    aggiunte: list[ActiveStatusAggiunte] = forse()
    usata_da: ActiveStatusUsataDa = forse()


class CombatantMantenuti(Forma):
    abilita: str
    nome: str = forse()
    turni: float
    bersagli: list[str]
    resta: float


class CombatantAzioni(Forma):
    principale: int
    bonus: int
    reazione: int
    attacco: int = forse("D679: i colpi d'arma in più che restano in questo turno; assente = nessuno.")
    attacco_prossimo: int = forse("D679: i colpi d'arma in più che avrà al prossimo turno, se niente cambia.")


class CombatAbilityCd(Forma):
    valore: int
    unita: str


class CombatAbility(Forma):
    id: str = campo("La chiave con cui l'abilità si indica al server: `ist:<id>` per quelle del catalogo, il nome "
                    "per l'attacco base.")
    uso: str = forse("La chiave con cui si leggono ricarica e usi dell'abilità (D86): è dell'abilità, la stessa per "
                     "tutte le sue istanze (`voce:<id>`). Per ciò che non viene dal catalogo coincide con `id`.")
    istanza_id: int | None = forse("L'istanza del catalogo (`pg_abilita`); null per l'attacco base e le passive di "
                                   "talenti e titoli.")
    abilita_id: int | None = forse()
    paradigma: list[ParadigmTree] = forse("Gli alberi fra cui scegliere il nodo con cui eseguirla (solo le abilità "
                                          "del catalogo).")
    livello_lancio: int | None = forse("Il livello di lancio dell'incantesimo, se il catalogo lo indica: sotto quel "
                                       "grado il lancio è overcast.")
    nome: str
    grado: int | None
    tipo: MechKind
    timing: MechTiming
    azione: MechActionSlot
    durata: MechDuration
    etichette: list[str]
    costi: list[MechCost]
    cd: CombatAbilityCd
    bersaglio: MechTarget | None
    bersagli: list[str] = forse("D224: i combattenti che l'abilità può scegliere adesso come bersaglio, per id, dal "
                                "primo effetto (come `bersaglio`; vuoto se va su chi la usa). Li calcola il motore "
                                "(`bersagli_possibili`), il client non li ricalcola. Comprende gli alleati inermi per "
                                "una cura (D399).")
    fuori_portata: list[str] = forse("D725: fra i `bersagli`, quelli che il primo effetto non raggiunge da dove sono i "
                                     "due (un colpo in mischia su chi è lontano). Si possono scegliere lo stesso: "
                                     "giudica il Master.")
    usi_per_ricarica: int = forse("Solo per chi ha una ricarica (D86, D96): quante volte si usa per ricarica e "
                                  "quante ne restano adesso. La ricarica parte dal primo uso; finché restano usi "
                                  "l'abilità si usa anche mentre scorre.")
    usi_disponibili: int = forse()
    descrizione: str
    base: bool
    testo: bool = forse("Senza meccanica: si paga il costo e l'effetto (testo) lo applica il Master")
    su_oggetto: bool = forse("D714: si usa su un oggetto che chi agisce ha con sé")
    oggetto: bool = forse("D506: l'uso di un oggetto (si fa dal comando «Oggetti»: costa l'azione e la copia, non "
                          "il Mana).")


class CombatantEvocazione(Forma):
    fonte: str
    turni: int


class CombatantStorico(Forma):
    """Ciò che è successo a un combattente (`engine.remember`): il round, l'evento e i dati di quell'evento."""
    r: int
    ev: str
    a: str = forse("«colpisce», «uccide»: il cid di chi lo subisce")
    da: str = forse("«colpito», «stordito», «muore»: il cid di chi l'ha fatto")
    n: float = forse("«colpito», «colpisce»: il danno passato")
    nome: str = forse("«status»: lo status arrivato")
    ab: str = forse("«lancio»: la chiave dell'abilità")
    voce: list[int] | int | None = forse("«lancio»: le voci dell'abilità nel catalogo")
    bersagli: list[str] = forse("«lancio»: i cid dei bersagli")
    tags: list[str] = forse("«lancio»: le etichette dell'abilità")


class CombatantPassiveSpeseVoce(Forma):
    scudo: int


class Combatant(Forma):
    id: str
    nome: str
    rif: str
    lato: Side
    vivo: bool
    tipo: str
    taglia: str
    creatura_id: int | None = forse("L'esemplare salvato dietro una creatura (D224); null per PG, PNG, evocazioni e "
                                    "voci.")
    hp: float | None = campo("D354: null = chi guarda non ne vede il valore (della vita, al minimo, vede "
                             "`stato_vita`).")
    hp_max: float | None
    mp: float | None
    mp_max: float | None
    sp: float | None
    sp_max: float | None
    stato_vita: str = forse("D371, D506: la vita a parole (il nome della fascia del Master, o «Inerme»), per chi "
                            "non la vede esatta.")
    vita_pct: int = forse("D506: la barra a occhio (il mezzo della fascia della vita, dati del Master) per chi non "
                          "vede i numeri.")
    vista: dict[str, int] = forse("D354: i gradi (0 nulla … 4 intero) con cui chi guarda vede ogni campo; assente = "
                                  "vede tutto (il Master).")
    risorse: dict[str, CombatantResource] = forse("Le risorse che possiede, per id del catalogo (i PG; creature ed "
                                                  "evocazioni di oggi non ne hanno).")
    stat: dict[str, float]
    posizione: str
    iniziativa: int | None = forse()
    iniziativa_dado: int | None = forse("D503: il d20 del tiro d'iniziativa (il totale è `iniziativa`); assente per "
                                        "chi non l'ha tirato (un pet)")
    status: list[ActiveStatus]
    cooldown: dict[str, int]
    usi: dict[str, float]
    ricarica_lunga: dict[str, int] = forse("D73: le ricariche in tempo di gioco (ore, giorni, mesi, anni), per "
                                           "chiave d'uso dell'abilità: i secondi che mancano.")
    usi_ricarica: dict[str, int] = forse("D96: gli usi già fatti nella ricarica che sta scorrendo, per chiave "
                                         "d'uso; quando finisce tornano tutti.")
    mantenuti: list[CombatantMantenuti] = campo("`abilita` è la chiave dell'abilità, `nome` ciò che si mostra.")
    azioni: CombatantAzioni
    abilita: list[CombatAbility]
    evocazione: CombatantEvocazione = forse()
    frazionamento: bool = forse("D437: può scegliere il grado a cui lanciare (fino al proprio); D439: può "
                                "improvvisare una reazione. Capacità concesse.")
    reazione_improvvisata: bool = forse()
    uscito: bool = forse("D126: è uscito dallo scontro (fuga o uscita): non è più nell'ordine dei turni né insieme "
                         "agli altri")
    padrone: str = forse("D348: un pet in campo, l'id del suo padrone nello stato (lo comanda il giocatore del "
                         "padrone).")
    arma: list[float] | None
    resistenze: dict[str, float] = forse()
    contatori: dict[str, float]
    storico: list[CombatantStorico]
    tetti: dict[str, float] = forse()
    portatore: dict[str, int] = forse()
    arma_regola: dict[str, str | int | bool] = forse()
    passive_spese: dict[str, CombatantPassiveSpeseVoce] = forse()
    lancio_doppio: bool = forse()
    attacchi_resto: float = forse("D679: la parte di attacco che si somma al prossimo turno.")
    rarita: str = forse()
    specie_id: int = forse()
    usi_max: dict[str, int] = forse()
    morto: bool = forse()
    privo_di_sensi: bool = forse()


class BattleStateCampo(Forma):
    nome: str
    turni: float
    fonte: str
    lato: Side


class WaitingCandidati(Forma):
    id: str
    nome: str
    abilita: str
    nome_abilita: str = forse()
    bersaglio: bool


class WaitingUso(Forma):
    grado: int
    efficacia: int
    sfere: dict[str, int]
    attivi: list[int]
    lancio: float = forse("D395: quanto dell'incantesimo va dopo il backlash (fra 0 e 1).")
    scarto_fattore: float = forse()


class Waiting(Forma):
    oggetto: str = forse("D714: la copia su cui arriverà (la sua chiave nello stato, che non esce dal server)")
    id: str
    tipo: Literal["reazione", "canalizzazione", "bomba", "trappola"]
    fonte: str = forse()
    attore: str = forse()
    abilita: str = campo("`abilita` è la chiave dell'abilità, `nome` ciò che si mostra.")
    nome: str = forse()
    turni: int = forse()
    bersagli: list[str] = forse()
    lancio: bool = forse("D433: una canalizzazione che è il tempo di lancio di un incantesimo: l'effetto arriva "
                         "alla fine, si può interrompere")
    tempo_lancio: int = forse()
    candidati: list[WaitingCandidati] = forse()
    uso: WaitingUso
    interrompibile: bool
    annullata: bool = forse()


class LogLine(Forma):
    r: int
    t: str
    k: str
    per: str = forse()


class BattleStateCadute(Forma):
    r: int
    ev: str
    chi: str
    da: str = forse()


class BattleState(Forma):
    round: int
    turno: int
    ordine: list[str]
    combattenti: dict[str, Combatant]
    campo: list[BattleStateCampo]
    in_attesa: list[Waiting]
    registro: list[LogLine]
    codici_risorse: dict[str, int]
    strutturato: bool
    cadute: list[BattleStateCadute] = forse()


class BattleResult(Forma):
    esito: Literal["ok", "reazione"]
    eventi: list[LogLine]
    passi: list[str]
    tiri: dict[str, float]
    finestra: Waiting | None = forse()
    tiri_a_mano: list[str]


class PetDelPgPet(Forma):
    id: int
    nome: str
    livello: int
    viva: bool
    cid: str | None
    in_campo: bool


class PetDelPg(Forma):
    """D375: i pet che un PG può chiamare in campo. `limite` = la derivata «Pet in campo»; `in_campo` = quanti, vivi,
    ci sono."""
    limite: int
    in_campo: int
    pet: list[PetDelPgPet]


class ImprovvisatoInAttesa(Forma):
    ticket_id: int = campo("La richiesta `improvvisato` aperta (D543).")
    combattente_id: str = campo("Chi lo lancerebbe, la chiave nello stato.")
    nome: str = campo("Il nome dato all'incantesimo.")


class Battle(Forma):
    id: int
    name: str
    version: int
    active: bool
    encounter_id: int | None
    state: BattleState
    mine: list[str]
    master: bool
    can_undo: bool
    result: BattleResult = forse()
    come: str | None = forse("D354: il combattente (un PG del giocatore) con cui guarda; null per il Master o per "
                             "chi non ha PG nello scontro.")
    guarda_come: Breve | None = forse("D354 passo 5: il PG con cui il Master guarda («guarda come»), se ne ha "
                                      "scelto uno")
    tiri_a_mano: bool = campo("Se chi guarda può dare i propri tiri (il Master sempre, un giocatore se la regola "
                              "«Dadi del tavolo» è sì).")
    pet: dict[str, PetDelPg] = forse("D375: per id del padrone nello stato, i pet dei PG di chi legge (il Master: "
                                     "di tutti).")
    oggetti: dict[str, list[CopiaDi]] = forse("D714: per id del combattente, le copie su cui può usare un'abilità che "
                                              "agisce su un oggetto (solo chi ne ha una).")
    studio: dict[str, StudioScelte] = campo("D719: per id del combattente, che cosa ha aperto e che cosa può aprire")
    improvvisati: list[ImprovvisatoInAttesa] = forse("D543: le richieste di incantesimo improvvisato aperte in questo "
                                                     "scontro che chi legge vede (il Master tutte, un giocatore le "
                                                     "sue).")


class BattleCandidatesEncounters(Forma):
    id: int
    name: str
    summary: str
    party: list[float]
    creatures: float


class BattleCandidatesCharactersStatus(Forma):
    id: int
    nome: str
    polarita: Polarita
    durata_s: int | None
    turni: int
    stack: int
    visibile: bool


class BattleCandidatesCharacters(Forma):
    id: int
    name: str
    level: int
    classe: str
    abilities: int
    presente: bool = forse("D406: al tavolo in questa sessione (vero anche se la sessione non lo dice)")
    status: list[BattleCandidatesCharactersStatus] = forse()


class BattleCandidatesRarita(Forma):
    chiave: str
    nome: str
    grado: int


class BattleCandidatesNpcs(Forma):
    id: int
    name: str
    level: int
    corpo_id: int = forse("D590: il PNG che ha il corpo; lui stesso se non è una personalità di un altro")


class BattleCandidates(Forma):
    encounters: list[BattleCandidatesEncounters]
    characters: list[BattleCandidatesCharacters] = campo("`status` = ciò che il PG ha già addosso, con la durata "
                                                         "che resta: entra nello scontro con lui")
    bestiario: list[SpecieProposta] = campo("D68: ciò che ogni specie del Bestiario propone a una riga di creature, "
                                            "e la scala delle rarità")
    rarita: list[BattleCandidatesRarita]
    npcs: list[BattleCandidatesNpcs] = forse("D508: i PNG dell'archivio, che entrano per id con la loro scheda")


class ParadigmCheckAlberi(Forma):
    sfera_id: int | None
    sfera: str | None
    nodi: list[int]
    nomi: list[str]
    grado: int


class ParadigmCheck(Forma):
    """Il paradigma verificato dal server per l'anteprima: i gradi per albero e l'overcast (D10, D30)."""
    alberi: list[ParadigmCheckAlberi]
    grado: int
    efficacia: int
    livello_lancio: int | None
    overcast: bool
    note: list[str]
    grado_lancio: int | None
    livello_costo: int | None
    costo_fattore: float
    tempo_lancio: int | None


class RollRequestSpec(Forma):
    key: str
    tipo: Literal["d100", "valore"]
    label: str
    min: int
    max: int
    soglia: int | None


class BattleTargets(Forma):
    bersagli: list[str] = campo("D224: i combattenti che l'incantesimo improvvisato (D401) può scegliere adesso come "
                                "bersaglio, per id, dal suo primo effetto; li calcola il motore (`bersagli_possibili`).")
    fuori_portata: list[str] = campo("D725: fra i `bersagli`, quelli fuori portata: si possono scegliere lo stesso.")


class BattlePreview(Forma):
    paradigma: ParadigmCheck | None = forse()
    passi: list[str]
    richieste: list[RollRequestSpec]
    stima: dict[str, dict[str, tuple[int, int]]]
    eventi: list[LogLine]
    reazioni: list[WaitingCandidati]
    colpire: dict[str, int] = forse("D506: per bersaglio, la probabilità di colpirlo (la soglia del d100 del "
                                    "motore), sempre accanto al danno.")
    critico: dict[str, int] = forse("D555: per bersaglio, la probabilità di un critico (la soglia del d100 del "
                                    "critico), accanto a quella di colpire.")
