"""Le abilità di un personaggio: istanze, usi, backlash, insight."""
from __future__ import annotations

from typing import Any, Literal

from .. import insight, pg_abilita
from .base import Forma, campo, forse
from .abilita import TipoAbilita
from .comuni import Breve, FonteTratto
from .mech import Mech, MechEffect
from .modificatori import Modificatore, Spiegazione


class UsoAbilitaNodi(Forma):
    istanza_id: int
    nome: str


class BacklashUsoFattori(Forma):
    tipo: str
    label: str
    v: int
    tolto: bool = forse()


class BacklashUsoCorrezioneBersagli(Forma):
    nome: str
    vita: float


class BacklashUsoCorrezione(Forma):
    vita: float
    lancio: float
    da_fare: str | None
    bersagli: list[BacklashUsoCorrezioneBersagli]


class BacklashUsoBase(Forma):
    tipo: str
    v: int


class BacklashUsoEffetto(Forma):
    lancio: float
    danno: int
    a_terra: bool
    danno_valore: int


class BacklashUso(Forma):
    """Il backlash di un uso (D391): l'esito del calcolo, il d100 (null = uso registrato a mano, nessun tiro), se è
    avvenuto (`calcolato` = ciò che ha deciso il programma; `avvenuto` può correggerlo il Master, null = da
    decidere)."""
    punti: int
    probabilita: int
    gravita: int
    fascia: int | None
    fascia_nome: str | None
    fattori: list[BacklashUsoFattori]
    scarto: int
    rischio: int
    tiro: float | None
    avvenuto: bool | None
    calcolato: bool | None
    danno_applicato: float = forse("D421: la vita che il backlash ha tolto a chi ha lanciato.")
    correzione: BacklashUsoCorrezione = forse("D421: ciò che l'ultima correzione del Master ha cambiato (la vita) e "
                                              "ciò che resta da fare a mano.")
    base: BacklashUsoBase
    fascia_chiave: str
    effetto: BacklashUsoEffetto
    fascia_applicata: int | None = forse()


class UsoAbilitaInsiemeA(Forma):
    uso_id: int
    istanza_id: int
    abilita_id: int


class UsoAbilitaPortatore(Forma):
    pg_id: int


class UsoAbilita(Forma):
    """Un uso registrato dell'istanza (lo storico, D2): con quali nodi, con che grado, se era overcast."""
    id: int
    istanza_id: int | None
    scontro_id: int | None
    turno: int | None
    esito: str
    at: str
    grado: int
    livello_lancio: int | None
    overcast: bool
    overcast_calcolato: bool
    nodi: list[UsoAbilitaNodi]
    backlash: BacklashUso | None = campo("Il backlash dell'uso (D391), se l'abilità ne ha uno: null altrimenti.")
    bersagli: list[dict[str, Any]]
    insieme_a: list[UsoAbilitaInsiemeA]
    usata_da: int
    improvvisato: bool = forse()
    definizione: dict[str, Any] = forse()
    portatore: UsoAbilitaPortatore = forse()
    gesto: str = forse()


class ParadigmNode(Forma):
    """Un nodo dell'albero fra cui si sceglie il paradigma (D10): un'istanza del catalogo che il personaggio conosce."""
    id: int
    abilita_id: int
    nome: str
    parent_id: int | None
    profondita: int
    grado: int = campo("`grado` = quello con cui l'abilità si usa scegliendo il nodo: con più istanze della stessa "
                       "abilità (D62) la somma di quelle a X, altrimenti la più alta. `grado_istanza` = quello di "
                       "questa sola istanza.")
    x: int
    padroneggiato: bool
    grado_istanza: int = forse()
    istanze: int = forse()
    istanza_n: int = forse()
    concessa: bool = forse("D81: il nodo è il livello concesso da una fonte, non un'istanza del personaggio")
    grado_agito: int = forse("D428: il grado con cui il nodo agisce, ereditato dagli antenati padroneggiati (Spada "
                             "X + Iaido I → X; si somma solo quando anche il nodo è a X: XX).")


class ParadigmTree(Forma):
    """Un albero del paradigma: quello della skill, oppure quello della conoscenza di una sfera dell'incantesimo.
    `radice_id` null = il personaggio non ha studiato quella sfera (lancia lo stesso, con grado 0)."""
    sfera_id: int | None
    sfera: str | None
    radice_id: int | None
    nodi: list[ParadigmNode]
    predefinito: list[int]
    complessivo: int


class StoricoUsi(Forma):
    istanza_id: int
    usi: list[UsoAbilita]
    complessivo: int
    padroneggiata: bool
    paradigma: list[ParadigmTree]


class UsoDelGiocatore(Forma):
    """Un uso come lo legge il giocatore: senza i bersagli, il backlash e ciò che il programma aveva calcolato."""
    id: int
    istanza_id: int | None
    scontro_id: int | None
    turno: int | None
    at: str
    grado: int
    livello_lancio: int | None
    overcast: bool
    esito: str
    nodi: list[UsoAbilitaNodi]


class StoricoUsiGiocatore(Forma):
    istanza_id: int
    usi: list[UsoDelGiocatore]


class ConosciutePortatore(Forma):
    nome: str
    pg_id: int = forse()
    npc_id: int = forse()


class Percorso(Forma):
    """D100: una delle righe che compongono un nodo. Un nodo padroneggiato con cui altre istanze a X si sono fuse ne ha
    più d'una (lui per primo); ogni altra voce ne ha una sola."""
    id: int
    n: int
    grado: int
    pct: float
    cicli_chiusi: int
    usi: int
    acquisita_at: str
    ciclo_chiuso: bool
    rami: int


class AbilitaConosciutaPotenza(Forma):
    a: float
    b: float
    c: float
    fede: int
    grado: int
    valore: float = campo("se un modificatore la tocca: il calcolo")
    modificatori: Spiegazione = forse()


class AbilitaConosciutaPersonale(Forma):
    id: int
    grado: int
    pct: float
    usi: int
    provvisoria: bool
    istanze: int


class AbilitaConosciutaBlocco(Forma):
    grado: int
    rami: float
    status_id: int | None
    status: str
    istanza_id: int | None
    attivo: bool


class AggiuntaInterazioni(Forma):
    dopo: str
    entro_turni: float
    consuma_status: str = forse()
    effetto: MechEffect


class AggiuntaRider(Forma):
    etichetta: str
    effetto: MechEffect | None = forse()
    grado: float = forse()


class Aggiunta(Forma):
    """Ciò che una variante aggiunge alla meccanica di base: nient'altro è ammesso (lo rifiuta il server)."""
    v: Literal[1] = forse()
    effetti: list[MechEffect] = forse()
    interazioni: list[AggiuntaInterazioni] = forse()
    rider: list[AggiuntaRider] = forse()
    etichette: list[str] = forse()


class AbilitaConcessa(Forma):
    """L'abilità del catalogo che una specializzazione concede, come la può descrivere il server accanto all'id."""
    id: int = forse()
    nome: str
    tipo: TipoAbilita = forse()
    testo: str = forse()
    mech_testo: str = forse()
    descrizione: str
    archiviata: bool
    vale_usando_id: int | None
    vale_usando: Breve | None
    modificatori: list[Modificatore]


class Particolarita(Forma):
    """Una particolarità di un'istanza. Una **variante** aggiunge qualcosa alla meccanica di base (`mech`). Una
    **specializzazione** (D112) non ha effetti né modificatori suoi: nasce alla chiusura di un ciclo e concede
    un'abilità del catalogo, passiva o attiva (`abilita_id`); il personaggio ne ha l'istanza finché la
    specializzazione c'è (`AbilitaConosciuta.particolarita_id`)."""
    id: int
    tipo: Literal[*pg_abilita.TIPI_PARTICOLARITA]
    mech: Aggiunta = campo("Com'è salvata (riferimenti) e la stessa con i nomi, da mostrare e da rimandare "
                           "modificata. Vuota per una specializzazione.")
    mech_nomi: Aggiunta
    mech_testo: str
    mech_versione: int
    grado_nascita: int
    ciclo: int
    concessa_da: int
    concessa_da_nome: str | None
    contesto_dio: str | None
    ticket_id: int | None
    percorso_id: int = forse("D100: il percorso del nodo (la riga dell'istanza) da cui è nata, quale percorso è (da "
                             "1) e quale ciclo del nodo ha chiuso (i cicli dei percorsi in fila).")
    percorso_n: int = forse()
    ciclo_nodo: int = forse()
    abilita_id: int | None = forse("D112, solo una specializzazione: l'abilità che concede, per id; il server può "
                                   "dare accanto il suo nome (`abilita` come testo) o una descrizione breve "
                                   "(`abilita` come oggetto).")
    abilita: str | AbilitaConcessa | None = forse()
    concessa_istanza_id: int
    tiene_istanza: bool
    modificatori: list[Modificatore]


class AbilitaConosciuta(Forma):
    """Un nodo dell'albero delle abilità di un personaggio. L'elenco arriva già ordinato: ogni radice seguita dai rami."""
    id: int = campo("id dell'istanza")
    abilita_id: int
    parent_id: int | None
    profondita: int
    nome: str
    tipo: TipoAbilita
    descrizione: str
    archiviata: bool
    categoria_id: int | None
    categoria: str | None
    sfere: list[str]
    dio: str | None
    sfera: str | None
    deriva_da_id: int | None
    x: int = campo("il grado che chiude il ciclo di questa abilità")
    grado: int
    pct: float
    cicli_chiusi: int
    usi: int
    acquisita_at: str
    grado_nodo: int = forse("D100: per la stessa abilità c'è al massimo un nodo padroneggiato, più le istanze in "
                            "apprendimento. Un'istanza che arriva a X si fonde con il nodo: è una voce sola. "
                            "`grado_nodo` = la somma dei gradi dei suoi `percorsi` (X + X = XX; `grado` resta "
                            "quello della riga, mai sopra X). `chiudi_id` = il percorso a X che deve ancora "
                            "chiudere il suo ciclo (lì nasce la specializzazione), `evolve_id` = il percorso che ha "
                            "un ramo da aprire. Su un ramo: `nato_da_id` = il percorso della madre da cui è nato "
                            "(`parent_id` è il nodo). `genitori_ids` = i genitori della definizione (D99: una "
                            "sintesi ne ha due).")
    percorsi: list[Percorso] = forse()
    chiudi_id: int | None = forse()
    evolve_id: int | None = forse()
    nato_da_id: int | None = forse()
    genitori_ids: list[int] = forse()
    istanze: int = campo("D62, D100: un personaggio può avere più voci della stessa abilità: il nodo padroneggiato "
                         "e le istanze in apprendimento (chiuso un ciclo si riapprende con un'istanza nuova). "
                         "`istanze` = quante ne ha, `istanza_n` = quale è questa (da 1, la più vecchia); "
                         "`grado_abilita` = il grado dell'abilità: quello del nodo padroneggiato, altrimenti "
                         "l'istanza più alta; `a_x` = questa riga è al grado X; `ciclo_chiuso` = ogni suo percorso "
                         "ha già chiuso il suo ciclo (ha la sua specializzazione).")
    istanza_n: int
    grado_abilita: int
    a_x: bool
    ciclo_chiuso: bool
    padroneggiata: bool = campo("Le letture del grado (D10, D62), solo da mostrare: l'abilità ha un'istanza al "
                                "grado X; la radice del suo albero; sulle radici il grado complessivo (il grado "
                                "dell'abilità di base più quello di ogni ramo).")
    radice_id: int
    complessivo: int | None
    sfere_ids: list[int] = campo("Le sfere e il dio della definizione, per id.")
    dio_id: int | None
    livello_lancio: int | None
    efficacia: int | None
    costo_pagato: float = forse("D418: solo gli incantesimi con un costo in Mana: ciò che si paga davvero "
                                "lanciandolo (D395: sul grado) e il livello su cui si paga.")
    livello_costo: int | None = forse()
    potenza: AbilitaConosciutaPotenza = forse("Solo i miracoli con i numeri definiti: la potenza `(1 + c × (grado − "
                                              "1)) × (a + b × Fede)` con la Fede di questo personaggio e il grado "
                                              "dell'abilità (D16, D62, D67).")
    puo_evolvere: bool = forse("Solo le skill: ha un ciclo chiuso (o lo sta chiudendo) senza ancora il suo ramo: si "
                               "può proporre l'evoluzione (D2).")
    concessione_id: int | None = forse("passo 9: l'istanza c'è perché una fonte che possiede (un titolo) gliela "
                                       "concede in modo vincolato (D80); non si toglie a mano, si perde con la "
                                       "fonte")
    concessa_da: FonteTratto | None = forse()
    particolarita_id: int | None = forse("D112: l'istanza c'è perché quella specializzazione concede l'abilità: non "
                                         "si toglie a mano, si perde togliendo la specializzazione. Mai insieme a "
                                         "`concessione_id`.")
    vale_usando: Breve | None = forse("D112, solo una passiva: la sua condizione d'uso (vuota = vale sempre) e ciò "
                                      "che cambia ai numeri.")
    modificatori: list[Modificatore] = forse()
    provvisoria: bool = forse("D81: livello concesso e progresso personale sono due righe distinte. "
                              "`livello_concesso` = il grado a cui una fonte concede adesso questa abilità (vuoto "
                              "se nessuna). Sulla riga del livello concesso (`concessione_id`): `personale` = il "
                              "progresso del personaggio, cioè la sua istanza personale più recente (vuoto finché "
                              "non l'ha mai usata). Su un'istanza sua: `concessa_id` = l'istanza del livello "
                              "concesso, se c'è, e `provvisoria` = è nata al primo uso dell'abilità concessa "
                              "(finché è senza progresso se ne va con la concessione).")
    livello_concesso: int | None = forse()
    concessa_id: int | None = forse()
    personale: AbilitaConosciutaPersonale | None = forse()
    grado_proprio: int = forse("D88, D89: `grado_abilita` è il grado a cui il personaggio **agisce**. "
                               "`grado_proprio` = quello delle sole istanze sue (0 se non ne ha). `prestito` = una "
                               "fonte la concede sopra il suo grado. `blocco` = lo status che la limita a un grado "
                               "usabile (`attivo` = sotto quello che avrebbe). `progresso_rami` = su un ramo, il "
                               "moltiplicatore del progresso imposto da un blocco su un'abilità da cui discende "
                               "(vuoto = nessun effetto). `barra_nascosta` = finché vale un prestito o un blocco la "
                               "scheda mostra il grado a cui agisce, non la barra personale: esiste e avanza, e "
                               "torna visibile com'è quando finiscono.")
    prestito: bool = forse()
    progresso_rami: float | None = forse()
    barra_nascosta: bool = forse()
    blocco: AbilitaConosciutaBlocco | None = forse()
    mech: Mech | None = campo("base più varianti")
    mech_nomi: Mech | None
    mech_testo: str
    mech_base: bool
    varianti: list[Particolarita]
    specializzazioni: list[Particolarita]
    deriva_catena: list[int]
    vale_usando_id: int | None


class FlussoOltreX(Forma):
    """Un avanzamento dato dal Master (D89): i punti si scrivono sull'istanza personale con il cambio fra il grado a
    cui il personaggio agisce e il suo grado reale. Oltre il 100% del grado X nulla si perde (D93): `flusso` = dove
    sono passati i punti in eccesso (l'istanza che il personaggio sta riapprendendo, o una nata adesso); `avanzo`
    resta 0."""
    istanza_id: int
    nata: bool
    punti: float
    grado_prima: int
    pct_prima: float
    grado: int
    pct: float


class AvanzamentoPassi(Forma):
    grado: int
    agito: int
    cambio: float
    punti: float
    pct: float


class Avanzamento(Forma):
    istanza_id: int
    punti: float
    moltiplicatore: float
    grado_prima: int
    pct_prima: float
    grado: int
    pct: float
    avanzo: int
    flusso: list[FlussoOltreX]
    agito: int
    passi: list[AvanzamentoPassi]
    avvisi: list[str]


class Conosciute(Forma):
    portatore: ConosciutePortatore
    abilita: list[AbilitaConosciuta]
    id: int = forse("l'istanza o la particolarità appena creata o modificata")
    avvisi: list[str] = forse("informazioni per il Master dopo aver dato un'abilità (non blocchi)")
    tolte: list[int] = forse()
    richiesta_id: int = forse("la richiesta di specializzazione nata perché l'abilità è arrivata al grado X")
    avanzamento: Avanzamento = forse("D89: che cosa è successo dando un avanzamento")
    abilita_id: int = forse()


class Insight(Forma):
    """Un insight (D88, D91, D92): l'avanzamento che il programma ha dato da solo quando il personaggio ha ricevuto di
    nuovo un'abilità che aveva già. `verso`: `ricevuto` = la aveva a un grado non inferiore, e il grado ricevuto è
    diventato avanzamento; `percorso` = la aveva più in basso, è salito al grado consegnato e il suo percorso è
    diventato avanzamento (D91). `istanza_nata` = la aveva solo a X: l'insight è su un nuovo percorso, nato per
    riceverlo (D92). `modificabile` = l'istanza è rimasta come l'insight l'ha lasciata: si può ancora cambiare,
    annullare o convertire in una nuova istanza. Per una salita (`percorso`) la scelta del giocatore è tenere
    separate le due istanze (D103): la sua com'era, e quella consegnata al grado consegnato, 0%. Fatta la scelta lo
    stato è `riappreso` e `nuova_istanza_id` è l'istanza nata."""
    id: int
    pg_id: int | None
    npc_id: int | None
    portatore: str
    istanza_id: int
    abilita_id: int
    abilita: str
    fonte: str | None
    fonte_tipo: str | None
    grado_concesso: int
    punti: int
    grado_prima: int
    pct_prima: int
    grado_dopo: int
    pct_dopo: float
    stato: Literal[*insight.STATI]
    verso: Literal[*insight.VERSI]
    istanza_nata: bool
    nuova_istanza_id: int | None
    creato_at: str
    modificabile: bool
    creatura_id: int | None
    concessione_id: int | None
    fonte_id: int | None
    ticket_id: int | None


class Regola(Forma):
    """Un numero delle regole che il Master può cambiare (app/regole.py). `si_no`: vale 1 (sì) o 0 (no). `scala`: i
    nomi dei gradi di una regola a scala (il valore è l'indice), altrimenti null."""
    chiave: str
    nome: str
    descrizione: str
    valore: float
    seed: float
    min: float
    max: float
    si_no: bool
    scala: list[str] | None
    gruppo: Literal["bilanciamento"] | None = forse("D506: le regole della scheda «Bilanciamento» (rarità delle "
                                                    "creature, combattimento, EXP).")


class RegolaCambio(Forma):
    """D419: un cambio di regola (chi, quando, prima → dopo, in quale sessione)."""
    id: int
    chiave: str
    nome: str
    prima: float | None
    dopo: float
    utente_id: int | None
    utente: str | None
    at: str
    sessione: int | None
    ora_gioco: int


class EsitoUsoRegistrato(Forma):
    uso: UsoAbilita
    note: list[str]
