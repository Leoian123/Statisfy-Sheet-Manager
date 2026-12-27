"""**Che tipo di voce indica una colonna** (T3 della mappa A001; D533). Una chiave esterna verso `voce` garantisce che
la voce esista, non di che tipo sia: lo dice `TIPI`, qui e basta, e lo controlla il salvataggio. Una colonna verso
`voce` che ammette ogni tipo, o di cui il tipo lo decide altro, sta in `OGNI_TIPO` con il perché; un test vuole ogni
colonna in uno dei due. (Dove la voce ha una tabella sua, come una statistica o una classe, la chiave esterna punta lì
e non serve altro.)"""
from sqlalchemy import event, inspect
from sqlalchemy.orm import Session

from .db import Base
from .models import Voce

TIPI: dict[str, str] = {  # «tabella.colonna» → il tipo della voce
    "regno.tipo_id": "tipo_organizzazione",
    "regno.forma_governo_id": "forma_governo",
    "regno_relazione.tipo_id": "tipo_relazione",
    "misura_modificatore.misura_id": "misura",
    "possedimento_misura.misura_id": "misura",
    "possedimento_posizione.piano_id": "piano",
    "terreno_caccia.piano_id": "piano",
    "seggio.legge_id": "legge_successione",
    "appartenenza.esclusiva_tipo_id": "tipo_organizzazione",
    "requisito_ingresso.tipo_id": "tipo_organizzazione",
    "scala_reputazione.tipo_organizzazione_id": "tipo_organizzazione",
    "innesco.misura_id": "misura",
    "innesco_misura.misura_id": "misura",
    "voce_etichetta.etichetta_id": "etichetta",
    "modificatore.contro_etichetta_id": "etichetta",
    "npc_spunto.spunto_id": "spunto",
}
OGNI_TIPO: dict[str, str] = {  # → perché
    "voce_alias.voce_id": "ogni voce ha alias",
    "avviso_combinazione.voce_id": "ogni voce (D526)",
    "avviso_combinazione.altra_id": "ogni voce (D526)",
    "voce_flag.voce_id": "ogni voce ha flag",
    "voce_etichetta.voce_id": "ogni voce ha etichette",
    "modificatore.voce_id": "un'abilità passiva o uno status (app/modificatori.py)",
    "misura_modificatore.fonte_id": "ogni fonte",
    "concessione.fonte_id": "ogni fonte",
    "concessione.oggetto_id": "ogni cosa che si concede",
    "offerta_dono.voce_id": "ogni voce che si dà a un personaggio, tranne gli oggetti, o un materiale di cui si dice che cosa porta (D554, D724: lo controlla offerte._controlla_doni)",
    "fonte_statistica.fonte_id": "ogni fonte",
    "dono_statistica.fonte_id": "ogni fonte",
    "status_istanza.origine_voce_id": "ogni voce che applica uno status",
    "movimento.voce_id": "ogni fonte che concede un oggetto, o l'abilità del suo uso (D609: app/registro.py)",
    "status.tipo_danno_voce_id": "una sfera, un dominio o uno status (app/tipi_danno.py)",
    "status_istanza.tipo_danno_voce_id": "una sfera, un dominio o uno status (app/tipi_danno.py)",
    "abilita_dato.tipo_danno_voce_id": "una sfera, un dominio o uno status (app/tipi_danno.py)",
    "missione_allegato.voce_id": "ogni voce",
    "missione_ricompensa.voce_id": "ogni voce che si dà",
    "requisito_ingresso.voce_id": "ogni voce che si può avere",
    "preset.aspetto_id": "un'etichetta facoltativa di qualunque tipo",
    "preset_pezzo.voce_id": "ogni pezzo di un PNG",
    "preset_ambito.voce_id": "ogni voce che fa da ambito",
}


class TipoSbagliato(ValueError):
    """Una colonna indica una voce di un altro tipo."""


def controlla(session: Session, colonna: str, voce_id: int | None) -> None:
    """Solleva `TipoSbagliato` se la colonna «tabella.colonna» non può indicare quella voce."""
    tipo = TIPI.get(colonna)
    v = session.get(Voce, voce_id) if tipo is not None and voce_id is not None else None
    if v is not None and v.tipo != tipo:
        raise TipoSbagliato(f"{colonna}: serve una voce «{tipo}», «{v.nome}» è «{v.tipo}».")


def _colonne() -> dict[type, list[tuple[str, str]]]:
    out: dict[type, list[tuple[str, str]]] = {}
    for m in Base.registry.mappers:
        for p in m.column_attrs:
            nome = f"{m.local_table.name}.{p.columns[0].name}"
            if nome in TIPI:
                out.setdefault(m.class_, []).append((p.key, nome))
    return out


_PER_CLASSE = _colonne()


@event.listens_for(Session, "before_flush")
def _prima_del_flush(session: Session, _ctx, _istanze) -> None:
    for o in (*session.new, *session.dirty):
        for attributo, nome in _PER_CLASSE.get(type(o), ()):
            if inspect(o).attrs[attributo].history.added:
                controlla(session, nome, getattr(o, attributo))
