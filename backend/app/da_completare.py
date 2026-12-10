"""D360: l'elenco unico «Da completare» del Master (scelte tecniche 4700–4709).

Raccoglie in una lettura sola ciò che aspetta il Master, di ogni tipo del catalogo:
- **gli abbozzi** (D6): ogni voce del catalogo con `stato = 'abbozzo'` (nata da un nome scritto al volo e non ancora
  curata), qualunque sia il tipo. Le archiviate no;
- **le descrizioni che aspettano i loro pezzi**, con un criterio semplice (scelta 4702): una riga della descrizione
  che comincia con il segno lasciato dalla conversione, **e** nessuno dei pezzi che la sostituiscono:
  - una **maledizione** (uno status del ramo, D343) con una riga «Bonus: …» o «Malus: …» e senza modificatori né
    concessioni sue;
  - un **esemplare** (D349) con una riga «Passiva: …» e senza nessuna abilità passiva sua.
  Quando il Master mette i pezzi la riga lascia l'elenco, anche se il testo resta nella descrizione.

Solo lettura: non scrive niente. Le righe dicono che cosa è (`tipo`, `sottotipo`), quale (`id`), come si chiama, perché
è qui (`motivo`) e, per un esemplare, il PG a cui è legato (`pg_id`), da cui si apre la sua scheda.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import concessioni, famigli, maledizioni
from . import modificatori as MOD
from .models import CreaturaIstanza, PgAbilita, Voce

# Il segno che le conversioni lasciano in testa a una riga della descrizione (revisioni 0073 e 0074)
SEGNI_MALEDIZIONE = ("Bonus:", "Malus:")
SEGNO_PASSIVA = "Passiva:"
# I nomi dei tipi come li legge il Master (voce.tipo → parola); un tipo che non c'è si mostra com'è
NOMI_TIPO = {"statistica": "Statistica", "risorsa": "Risorsa", "contesto": "Contesto", "sfera": "Sfera", "dio": "Dio",
             "abilita": "Abilità", "status": "Status", "talento": "Talento", "classe": "Classe", "razza": "Razza",
             "titolo": "Titolo", "creatura": "Specie", "dominio": "Dominio", "categoria_skill": "Categoria di skill",
             "categoria_oggetto": "Categoria di oggetti", "oggetto": "Oggetto", "regno": "Regno",
             "forma_governo": "Forma di governo", "tipo_possedimento": "Tipo di possedimento",
             "tipo_relazione": "Tipo di relazione", "legge_successione": "Legge di successione", "misura": "Misura",
             "piano": "Piano", "tipo_organizzazione": "Tipo di organizzazione", "scala_reputazione": "Scala di reputazione",
             "etichetta": "Etichetta", "tipo_legame": "Tipo di legame",
             "esemplare": "Esemplare"}


def _righe_col_segno(testo: str | None, segni: tuple[str, ...]) -> list[str]:
    return [r.strip() for r in (testo or "").splitlines() if r.strip().startswith(segni)]


def elenco(db: Session) -> list[dict]:
    """Le righe da completare: [{tipo, tipo_nome, sottotipo, id, nome, motivo, pg_id}], prima gli abbozzi (per tipo e
    nome), poi le maledizioni, poi gli esemplari."""
    out: list[dict] = []
    for v in db.scalars(select(Voce).where(Voce.stato == "abbozzo").order_by(Voce.tipo, Voce.nome_norm)):
        out.append({"tipo": v.tipo, "tipo_nome": NOMI_TIPO.get(v.tipo, v.tipo), "sottotipo": v.sottotipo or None,
                    "id": v.id, "nome": v.nome, "motivo": "Abbozzo: nato da un nome scritto al volo, da completare (D6).",
                    "pg_id": None})
    ramo = maledizioni.ramo(db)
    if ramo:
        # le righe si leggono dai loro moduli (solo app/concessioni.py e app/modificatori.py le leggono)
        con_mod = {i for i, r in MOD.di_voci(db, ramo).items() if r}
        con_conc = {i for i, r in concessioni.di_fonti(db, ramo).items() if r}
        for v in db.scalars(select(Voce).where(Voce.id.in_(ramo), Voce.stato != "archiviata").order_by(Voce.nome_norm)):
            righe = _righe_col_segno(v.descrizione, SEGNI_MALEDIZIONE)
            if righe and v.id not in con_mod and v.id not in con_conc and v.stato != "abbozzo":
                out.append({"tipo": "status", "tipo_nome": "Maledizione", "sottotipo": None, "id": v.id, "nome": v.nome,
                            "motivo": "Bonus e malus sono ancora testo (D343): " + " · ".join(righe), "pg_id": None})
    esemplari = list(db.scalars(select(CreaturaIstanza).where(CreaturaIstanza.descrizione.like(f"%{SEGNO_PASSIVA}%"))
                                .order_by(CreaturaIstanza.id)))
    if esemplari:
        con_passiva = set(db.scalars(select(PgAbilita.creatura_id).join(Voce, Voce.id == PgAbilita.abilita_id)
                                     .where(PgAbilita.creatura_id.in_([e.id for e in esemplari]), Voce.sottotipo == "passiva")))
        for e in esemplari:
            righe = _righe_col_segno(e.descrizione, (SEGNO_PASSIVA,))
            if righe and e.id not in con_passiva:
                out.append({"tipo": "esemplare", "tipo_nome": "Esemplare", "sottotipo": None, "id": e.id,
                            "nome": e.name,
                            "motivo": "Le passive sono ancora testo (D349): " + " · ".join(righe),
                            "pg_id": famigli.padrone_id(db, e)})
    return out
