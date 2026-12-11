"""Le richieste sulle abilità: evoluzione, variante, specializzazione, miracolo."""
from __future__ import annotations

from typing import Any, Literal

from .. import richieste_abilita
from .base import Forma, campo, forse
from .comuni import Breve
from .mech import Mech
from .modificatori import Modificatore
from .pg_abilita import Aggiunta


class Ramo(Forma):
    id: float
    nome: str
    descrizione: str


class OpzioniRichiesteEvoluzione(Forma):
    puo: bool
    motivo: str
    in_attesa: float | None
    rami: list[Ramo]


class OpzioniRichiesteVariante(Forma):
    puo: bool
    motivo: str


class OpzioniRichiesteSpecializzazione(Forma):
    puo: bool
    motivo: str
    in_attesa: int | None
    proposta: str = forse()


class OpzioniRichieste(Forma):
    """Che cosa chi chiede può proporre per un'abilità di un personaggio, e perché no."""
    istanza_id: int
    nome: str
    tipo: str
    evoluzione: OpzioniRichiesteEvoluzione
    variante: OpzioniRichiesteVariante
    specializzazione: OpzioniRichiesteSpecializzazione = campo(
        "D448: il giocatore propone a parole la sua specializzazione; `proposta` = ciò che ha già scritto nella "
        "richiesta")


type TipoRichiestaAbilita = Literal[*richieste_abilita.TIPI]


class ContestoRichiestaAbilitaProposta(Forma):
    id: int | None = forse()
    nome: str
    tipo: str = forse()
    testo: str = forse()


class ContestoRichiestaDei(Forma):
    id: int
    nome: str
    dominio: str


class LatoConfronto(Forma):
    nome: str
    sfere: list[str]
    livello_lancio: int | None
    mech_testo: str


class ContestoRichiestaConfrontoOriginale(LatoConfronto):
    id: int


class ContestoRichiestaConfronto(Forma):
    esito: Literal["variante", "stessa"]
    originale: ContestoRichiestaConfrontoOriginale
    proposta: LatoConfronto


class ContestoRichiestaAbilita(Forma):
    id: int
    nome: str
    tipo: str
    descrizione: str
    archiviata: bool
    mech_testo: str
    vale_usando_id: int | None
    vale_usando: Breve | None
    testo: str
    modificatori: list[Modificatore]


class ContestoRichiesta(Forma):
    """Ciò che serve per decidere senza guardare altro: i nomi accanto agli id del contenuto."""
    tipo: TipoRichiestaAbilita
    righe: list[tuple[str, str]]
    avviso: str = campo("\"\" oppure perché oggi la richiesta non si potrebbe eseguire")
    mech_nomi: Mech | Aggiunta | None = forse("la meccanica del contenuto con i nomi, da mostrare e da rimandare "
                                              "modificata")
    mech_testo: str = forse()
    mech_nelle_righe: bool = forse("il testo della meccanica è già fra le righe: non va ripetuto (lo dice il "
                                   "server, non l'etichetta di una riga)")
    base_testo: str = forse()
    miracolo: bool = forse("l'abilità è un miracolo: c'è la nota sul rapporto con il dio")
    abilita_proposta: ContestoRichiestaAbilitaProposta | None = forse(
        "solo per una specializzazione (D112): l'abilità proposta, con il suo testo (dal catalogo, o quella nuova); "
        "e l'abilità del ciclo che si chiude, per id: creando lì un'abilità nuova, «Vale usando» parte da lei")
    nodo_abilita_id: int | None = forse()
    rami: list[Ramo] = forse()
    categorie: list[Breve] = forse()
    categoria_madre_id: float | None = forse()
    dei: list[ContestoRichiestaDei] = forse()
    personaggi: list[Breve] = forse()
    confronto: ContestoRichiestaConfronto | None = forse("D405: un incantesimo con un nome che il catalogo ha già. "
                                                         "«variante» (sfere o effetti diversi): accettando nasce "
                                                         "una variante collegata, l'originale non cambia; «stessa»: "
                                                         "vale la definizione che c'è (D1).")
    grimorio: bool = forse("D447: un incantesimo dal grimorio; le sfere del catalogo fra cui il Master sceglie")
    sfere: list[Breve] = forse()
    nuova: dict[str, Any] | None = forse()
    abilita: ContestoRichiestaAbilita | None = forse()
