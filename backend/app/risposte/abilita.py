"""Il catalogo delle abilità (`/api/abilita`)."""
from __future__ import annotations

from typing import Literal

from .. import abilita
from .base import Forma, campo, forse
from .comuni import Breve
from .mech import Mech
from .modificatori import Modificatore

type TipoAbilita = Literal[*abilita.TIPI]


class AbilitaDefSfere(Forma):
    id: int
    codice: str | None
    grado_richiesto: float | None


class AbilitaDefRegola(Forma):
    costo: int
    ricarica: int


class ElementoDato(Forma):
    """D121: un elemento del dato di un comportamento. Un tipo di danno per riferimento (`"*"` = ogni tipo di danno,
    solo per la resistenza), oppure una statistica del catalogo per id, oppure un valore derivato per chiave. `nome`
    arriva dal server, per mostrarlo."""
    tipo_danno: str = forse()
    statistica_id: int = forse()
    derivata: str = forse()
    status_id: int = forse()
    abilita_id: int = forse()
    campo: str = forse("D372: percepire e celare, un campo della visione (\"\" = tutto) con il suo grado (0 nulla … 4 "
                       "intero).")
    grado: int = forse()
    nome: str = forse()


# {comportamento: [elemento, …]}: almeno un elemento per ogni comportamento che chiede un dato.
type Dati = dict[str, list[ElementoDato]]


class AggiuntaRiga(Forma):
    """D120: «quando applico lo status `status_id` (o un derivato), l'istanza porta anche ciò che fa
    `aggiunge_status_id`, con questa intensità» (vuota = quella dell'istanza)."""
    status_id: int | None
    aggiunge_status_id: int | None
    valore: float | None


class EccezioneRiga(Forma):
    """D122: «gli status `status_id` (e derivati) che applico si uniscono comunque, con questa priorità»."""
    status_id: int | None
    priorita: int


class AbilitaDef(Forma):
    id: int
    nome: str
    tipo: TipoAbilita
    descrizione: str
    stato: str
    archiviata: bool
    x_ciclo: int | None = campo("Grado X; null = il valore predefinito (`Catalogo.x_predefinito`).")
    alias: list[str]
    flags: list[str] = campo("Solo una passiva (D83): i flag di comportamento. Chi la possiede è ciò che il flag "
                             "dice (es. `incantatore`).")
    dio_id: int | None
    dio: str | None
    potenza_a: float | None
    potenza_b: float | None
    potenza_c: float | None = campo("D67: quanto il grado moltiplica la potenza, `(1 + c × (grado − 1)) × (a + b × "
                                    "Fede)`. null = 1; 0 = il grado non conta.")
    mech: Mech | None = campo("Com'è salvata: tipi di danno e status sono riferimenti (`fisico`, `voce:12`).")
    mech_testo: str
    mech_versione: int
    sfere: list[AbilitaDefSfere]
    tipi_danno: list[str] = campo("Tipi di danno derivati: dalle sfere di un incantesimo, dal dominio del dio di un "
                                  "miracolo.")
    sfera_id: int | None
    sfera: str | None
    sfera_radice_id: int | None
    deriva_da_id: int | None
    deriva_da: str | None
    rami: int
    categoria_id: int | None
    categoria: str | None
    livello_lancio: int | None = campo("Solo incantesimi: sotto questo grado nella sfera il lancio conta come "
                                       "overcast. null = non stimato.")
    costo_dalla_regola: bool = forse("D418: il costo in Mana e la ricarica seguono le regole della magia (vero) o "
                                     "sono scritti dal Master (falso)")
    ricarica_dalla_regola: bool = forse()
    regola: AbilitaDefRegola | None = forse("D427: costo e ricarica delle regole della magia per il livello di "
                                            "lancio (solo incantesimi con un livello)")
    efficacia: int | None = campo("Il moltiplicatore delle formule «× efficacia»; null = vale il grado con cui "
                                  "l'abilità viene usata.")
    modificatori: list[Modificatore] = forse("Solo una passiva (passo 9): ciò che cambia ai numeri di chi la "
                                             "conosce (effetti permanenti, D113).")
    vale_usando_id: int | None = forse("Solo una passiva (D112): la condizione d'uso. L'abilità vale solo mentre "
                                       "chi la possiede agisce usando quella abilità o un suo discendente; vuota = "
                                       "vale sempre. Vale per tutta l'abilità: effetti e modificatori.")
    vale_usando: Breve | None = forse()
    rarita_id: int | None = campo("D697: a quale rarità vale quando un pezzo la dà a un'opera; vuota = non detto")
    dona_id: int | None = campo("Solo una passiva (D698): l'abilità che chi la possiede dà agli oggetti che crea")
    dona: Breve | None
    dono_possibilita: float | None = campo("D723: la possibilità che il dono arrivi, da 0 a 100; vuota = arriva")
    dono_volte: int | None = campo("D723: quante volte va usata l'abilità di «Vale usando» mentre si lavora")
    dono_statistica_id: int | None = campo("D723: la statistica che chi lavora deve avere")
    dono_minimo: float | None = campo("D723: quanto deve avere in quella statistica")
    maestria_di: str | None = campo("D696: la promessa di cui questa skill è la maestria")
    dati: Dati = forse("D121: il dato dei comportamenti che lo chiedono; `senza_dato` = quelli che lo chiedono e "
                       "non ce l'hanno (non agiscono). D120, D122: effetti aggiunti ed eccezioni sugli status che "
                       "applica chi la possiede.")
    senza_dato: list[str] = forse()
    aggiunte: list[AggiuntaRiga] = forse()
    eccezioni: list[EccezioneRiga] = forse()
    variante_di_id: int | None
    variante_di: Breve | None
    dominio_id: int | None
    usa_potenza: bool
    deriva_catena: list[int]
    genitori_ids: list[int]


class CategoriaSkill(Forma):
    id: int
    nome: str
    descrizione: str
    primo_grado: str = campo("D535: come si ottiene il Grado I di una skill di questa categoria (vuoto = nessuna proposta)")
    alias: list[str]
    archiviata: bool
    skill: int


class CatalogoAbilitaTipi(Forma):
    key: TipoAbilita
    nome: str


class CatalogoAbilitaSfere(Forma):
    id: int
    codice: str
    nome: str
    archiviata: bool


class CatalogoAbilitaDei(Forma):
    id: int
    nome: str
    dominio: str
    archiviata: bool


class CatalogoAbilitaFlag(Forma):
    v: str
    nome: str


class CatalogoAbilitaAnteprimaPotenza(Forma):
    gradi: list[int]
    fedi: list[int]


# Che cosa chiede un comportamento: tipi di danno, statistiche, status (D4, D41: l'immunità) oppure abilità (D192:
# la portata, le abilità che raggiungono chi la possiede ovunque si trovi).
type TipoDatoAbilita = Literal["tipo_danno", "statistica", "status", "abilita", "visione"]


class CatalogoAbilitaTipiDanno(Forma):
    rif: str
    nome: str
    origine: str
    archiviata: bool


class CatalogoAbilitaStatistiche(Forma):
    id: int
    nome: str
    archiviata: bool


class CatalogoAbilitaDerivate(Forma):
    key: str
    nome: str


class CatalogoAbilitaGradiVisione(Forma):
    v: int
    nome: str


class CatalogoAbilitaStatus(Forma):
    id: int
    nome: str
    archiviata: bool
    concede: bool = forse()


class CatalogoAbilitaSenzaDato(Forma):
    id: int
    nome: str
    comportamento: str


class CatalogoAbilitaOgniTipo(Forma):
    rif: str
    per: list[str]


class CatalogoAbilita(Forma):
    id: int = forse("L'abilità o la categoria appena creata o modificata.")
    abilita: list[AbilitaDef]
    categorie: list[CategoriaSkill]
    tipi: list[CatalogoAbilitaTipi]
    sfere: list[CatalogoAbilitaSfere]
    dei: list[CatalogoAbilitaDei]
    rarita: list[Breve] = campo("D697: le rarità fra cui dire quanto vale un'abilità in un'opera")
    x_predefinito: int
    flag: list[CatalogoAbilitaFlag] = forse("D83: i flag di comportamento che una passiva può portare.")
    potenza_c_predefinita: int = forse("D67: ciò che l'editor propone per `c`, e per quali gradi e Fedi il server "
                                       "mostra l'anteprima della potenza.")
    anteprima_potenza: CatalogoAbilitaAnteprimaPotenza = forse()
    dati_richiesti: dict[str, TipoDatoAbilita | None] = forse(
        "D121: quale dato chiede ogni comportamento (null = solo uno status lo sa) e fra che cosa si sceglie.")
    un_solo: list[str] = forse("D127: i comportamenti che infliggono danno chiedono un tipo di danno solo.")
    tipi_danno: list[CatalogoAbilitaTipiDanno] = forse()
    statistiche: list[CatalogoAbilitaStatistiche] = forse()
    derivate: list[CatalogoAbilitaDerivate] = forse()
    campi_visione: list[CatalogoAbilitaFlag] = forse("D372: i campi della visione e i gradi fra cui scelgono "
                                                     "percepire e celare.")
    gradi_visione: list[CatalogoAbilitaGradiVisione] = forse()
    status: list[CatalogoAbilitaStatus] = forse("D120, D122: gli status fra cui scegliere. D132: `concede` = lo "
                                                "status concede qualcosa (suo o ereditato): come effetto aggiunto "
                                                "non lo trasmette, e l'editor lo dice con `avviso_aggiunta`.")
    avviso_aggiunta: str = forse()
    senza_dato: list[CatalogoAbilitaSenzaDato] = forse("D121: le abilità con un comportamento senza il suo dato "
                                                       "(non agiscono finché non lo scegli).")
    ogni_tipo: CatalogoAbilitaOgniTipo
