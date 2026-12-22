"""I modificatori e la spiegazione dei calcoli (D17)."""
from __future__ import annotations

from typing import Literal

from .. import calcolo
from .base import Forma, campo, forse

# D395: `tetto` si applica per ultimo, il valore non lo supera.
type TipoMod = Literal[*calcolo.TIPI]


class VocabolarioModTipi(Forma):
    v: TipoMod
    nome: str


type BersaglioMod = Literal[*calcolo.BERSAGLI]


class VocabolarioModBersagli(Forma):
    v: BersaglioMod
    nome: str


class DerivataVocabolarioParametri(Forma):
    nome: str
    predefinito: int


class DerivataVocabolario(Forma):
    chiave: str
    nome: str
    parametri: list[DerivataVocabolarioParametri]


class VoceVocabolario(Forma):
    id: int
    codice: str
    nome: str
    archiviata: bool


class VocabolarioModMiracoli(Forma):
    id: int
    nome: str
    archiviata: bool


class VocabolarioModAbilita(Forma):
    id: int
    nome: str
    tipo: str
    archiviata: bool
    antenati: list[int] = forse()


class VocabolarioModInAzione(Forma):
    bersagli: list[BersaglioMod]
    derivate: list[str]


# D113 §5: i due parametri del contributo di una statistica.
type ParametroContributo = Literal[*calcolo.PARAMETRI_CONTRIBUTO]


class VocabolarioModContributoParametri(Forma):
    nome: ParametroContributo
    predefinito: int | None


class VocabolarioModContributo(Forma):
    parametri: list[VocabolarioModContributoParametri]


class VocabolarioModDalGuadagno(Forma):
    """D611: ciò che dipende dal guadagno. Una riga portata da una di queste `voci` su una di queste `statistiche` (quelle
    con il flag `commercio`) non vale, e il `motivo` lo dice."""
    voci: list[int]
    statistiche: list[int]
    motivo: str


class VocabolarioMod(Forma):
    """Da dove un editor sceglie: i vocabolari chiusi e le voci del catalogo."""
    tipi: list[VocabolarioModTipi]
    bersagli: list[VocabolarioModBersagli]
    derivate: list[DerivataVocabolario]
    statistiche: list[VoceVocabolario]
    risorse: list[VoceVocabolario]
    miracoli: list[VocabolarioModMiracoli]
    abilita: list[VocabolarioModAbilita] = forse("Le abilità che si usano (tutte tranne le passive): fra loro si "
                                                 "sceglie di quale cambiano gli usi per ricarica (D86).")
    in_azione: VocabolarioModInAzione = forse("D112: ciò che un'azione legge per chi agisce (tipi di bersaglio e, "
                                              "fra i valori derivati, le chiavi). È solo un'informazione: l'editor "
                                              "avvisa quando un'abilità con una condizione d'uso cambia un valore "
                                              "che non è qui.")
    status: list[VocabolarioModMiracoli] = forse("Gli status fra cui scegliere per il bersaglio `intensita_status`. "
                                                 "Se il server non li manda, l'editor li legge dal catalogo degli "
                                                 "status.")
    etichette: list[VocabolarioModMiracoli] = forse("D477: le etichette contro cui una riga può valere")
    dal_guadagno: VocabolarioModDalGuadagno
    contributo: VocabolarioModContributo = forse("D113 §5: i parametri del contributo di una statistica (fattore: "
                                                 "di base 1; divisore: quello della formula)")


# D113 §2: lo decide chi porta la riga. Uno status è un effetto in corso, un'abilità passiva un effetto
# permanente.
type EffettoMod = Literal[*calcolo.EFFETTI]


class Modificatore(Forma):
    """Una riga salvata, con i nomi letti dal catalogo. `valore` vuoto = l'intensità della fonte che concede l'abilità
    (lo status applicato, o il valore scritto nella concessione)."""
    id: int
    bersaglio_tipo: BersaglioMod
    statistica_id: int | None
    statistica: str | None
    risorsa_id: int | None
    risorsa: str | None
    derivata: str | None
    parametro: str | None
    abilita_id: int | None
    abilita: str | None
    status_id: int | None = forse("solo per il bersaglio `intensita_status` (D112): lo status di cui cambia "
                                  "l'intensità quando viene applicato")
    status: str | None = forse()
    tipo: TipoMod
    valore: int | None
    fattore_intensita: int | None = forse("D395: solo senza valore, l'intensità vale × questo fattore (vuoto = 1; "
                                          "−1 = la toglie)")
    contro_etichetta_id: int | None = forse("D477: la riga vale solo contro un bersaglio che porta questa etichetta "
                                            "(«+10% contro i non-morti»)")
    contro: str | None = forse()
    effetto: EffettoMod = forse("D113 §2: in corso se la riga la porta uno status, permanente se la porta "
                                "un'abilità passiva")
    testo: str = campo("la riga da leggere: «STR −10%»")
    da_id: int = forse("solo fra gli ereditati di uno status: da quale genitore viene")


class VoceSpiegazioneCondizione(Forma):
    abilita_id: int
    nome: str


class VoceSpiegazione(Forma):
    """Una voce della spiegazione di un calcolo: chi, che cosa fa, e perché è stato scartato."""
    nome: str = campo("`effetto` è il testo («= 50»); `effetto_tipo` se è un effetto in corso o permanente (D113 §2)")
    tipo: TipoMod
    effetto_tipo: EffettoMod = forse()
    valore: int
    effetto: str
    origine: str | None
    origine_id: int | None
    parametro: str = forse()
    motivo: str = forse()
    condizione: VoceSpiegazioneCondizione | None = forse("D112: la condizione d'uso dell'abilità che porta la riga "
                                                         "(«vale usando X o un suo discendente»); vuota = sempre")
    concessa_da: str = forse("la fonte che concede la passiva (D82): il bonus si legge con il nome della passiva, "
                             "sotto chi lo dà")
    concessa_da_id: int | None = forse()
    concessa_da_tipo: str | None = forse()
    vincolata: bool = forse()


class Spiegazione(Forma):
    """`explain` (D17): da dove parte il valore, dove arriva, che cosa lo ha cambiato e che cosa no."""
    base: float
    valore: float
    applicati: list[VoceSpiegazione]
    scartati: list[VoceSpiegazione]


class EsitoContributoApplicati(Forma):
    effetto: str
    effetto_tipo: EffettoMod
    motivo: str = forse()


class EsitoContributo(Forma):
    """L'esito di un parametro del contributo: senza nomi (li porta la spiegazione della derivata, filtrata per chi
    legge)."""
    base: int
    valore: int
    applicati: list[EsitoContributoApplicati]
    scartati: list[EsitoContributoApplicati]


class ContributoEsiti(Forma):
    fattore: EsitoContributo
    divisore: EsitoContributo


class Contributo(Forma):
    """D113 §5: un termine di una formula. Contributo = valore × molt × fattore / divisore."""
    statistica_id: int | None
    codice: str | None
    valore: float
    molt: float
    divisore_formula: int
    fattore: int
    divisore: int
    contributo: float
    esiti: ContributoEsiti
