"""Conversione dei modelli in risposte JSON, con i valori calcolati da rules.py."""
from sqlalchemy.orm import object_session

from . import insight as insight_personaggi
from . import portatore as PT
from . import calcolo, classi, devozione, famigli, maledizioni, modificatori, oggetti, oggetto_parti, pg_abilita, razze, regni, regole, reputazione, ricariche, risorse, rules, segreti_influssi, statistiche, status_copia, status_istanze, talenti, titoli, visione
from .models import Character, Creatura, CreaturaIstanza, Npc, Issue, Campaign
from .schemas import PROFILE_KEYS

NUCLEO_MAGICO = "nucleo_magico"  # D398: il flag della skill «Nucleo magico» (app/catalogo.py)


def raw_input(c: Character) -> dict:
    """Dati salvati del PG per le regole. Gli oggetti non vi entrano (revisione 0049): ciò che danno arriva con il
    pacchetto B, come per ogni altra fonte."""
    stats = statistiche.righe(c)
    db = object_session(c)
    # i modificatori che valgono per lui adesso (passo 8): da qui ogni totale, derivata, massimo e potenza ne tiene conto
    return rules.con_modificatori(
        {"stats": stats, "magia": magia_di(db, c), "regole_magia": regole.magia(db), "level": c.level,
         "risorse": risorse.possedute(c, stats)}, modificatori.del_portatore(db, c))


def magia_di(db, p) -> dict:
    """D398: ciò che le regole leggono della magia di un portatore: {nucleo} = il grado del nucleo magico, la skill
    del catalogo con il flag `nucleo_magico` (sua o concessa: un talento affine la concede a un grado; 0 se non la
    ha). Non è più un numero scritto a mano sulla scheda."""
    return {"nucleo": pg_abilita.grado_con_flag(db, p, NUCLEO_MAGICO)}


def npc_input(n: Npc) -> dict:
    """Dati per le regole di un PNG portatore di risorse (D29): le sue righe di statistica e le risorse che ha."""
    db = object_session(n)
    stats = statistiche.del_portatore(db, n)
    # D233: un PNG senza statistiche (scritto a mano) ha i numeri di una creatura della scala del suo livello
    ris = risorse.possedute(n, stats) if stats else risorse.della_scala(db, n)
    return rules.con_modificatori({"stats": stats, "risorse": ris, **({} if stats else {"scala": True})},
                                  modificatori.del_portatore(db, n))


def creature_input(e: CreaturaIstanza) -> dict:
    """Dati per le regole di un esemplare di creatura (D15, D29, D125): nessuna statistica, le risorse delle sue righe
    con il massimo che lo scontro gli ha scritto (`risorse.dell_esemplare`), e i modificatori degli status che ha
    addosso. Così il tempo passa anche per lui fuori dagli scontri, per la stessa via di PG e PNG."""
    db = object_session(e)
    # D345 (revisione 0074): la specie ha statistiche e crescita: valgono le formule di tutti, come per un PG
    if famigli.ha_statistiche(db, e):
        return famigli.scheda(db, e)
    # D233/D238: senza statistiche, precisione, evasione e danno della scala del suo livello (la vita resta la sua)
    return rules.con_modificatori({"stats": statistiche.del_portatore(db, e), "risorse": risorse.dell_esemplare(db, e),
                                   "scala": True},
                                  modificatori.del_portatore(db, e))


def bearer_input(p: Character | Npc | CreaturaIstanza) -> dict:
    """I dati per le regole di qualunque portatore: PG, PNG o esemplare di creatura. Un PNG o un esemplare rimasto
    indietro sull'orologio vive prima il tempo che gli manca (il tempo pigro, D388: `tempo.vivi`)."""
    if isinstance(p, Character):
        return rules_input(p)
    from . import tempo  # import locale: tempo legge i portatori da qui
    tempo.vivi(object_session(p), p)
    return creature_input(p) if isinstance(p, CreaturaIstanza) else npc_input(p)


def rules_input(c: Character) -> dict:
    """Dati per le regole del PG."""
    return raw_input(c)


def maxes_of(ri: dict) -> dict:
    """Massimi delle risorse che la scheda possiede, con la chiave delle API: hp, mp, sp e le altre (es. ki)."""
    return rules.resource_maxes(ri)


def resources_of(ri: dict) -> dict:
    """Valori attuali delle risorse possedute, con la chiave delle API (una risorsa mai toccata vale il massimo)."""
    return rules.resource_values(ri)


def stats_out(stats: list[dict], master: bool = True) -> list[dict]:
    """Righe di statistica per le risposte: senza i campi interni (`flags`, `mods`), con il totale.
    Una statistica toccata da un modificatore porta in `modificatori` la spiegazione del calcolo (D17): base, valore,
    applicati e scartati con il motivo."""
    out = []
    for r in stats:
        # la colonna «Oggetti» si calcola in lettura dai modificatori che vengono dagli oggetti del portatore, come la
        # colonna «Titoli» (pacchetto B, D164): non si salva
        riga = {"stat_id": r.get("stat_id"), **statistiche.pubblica(r), "oggetti": rules.oggetti_di(r.get("mods")), "note": r.get("note"),
                "total": rules.stat_total(r)}
        sp = rules.stat_spiegazione(r)
        if sp:
            riga["modificatori"] = spiegazione_per(sp, master)
        out.append(riga)
    return out


def spiegazione_per(sp: dict | None, master: bool) -> dict | None:
    return calcolo.spiegazione_per(sp, master)


def derived_out(ri: dict, master: bool = True) -> list[dict]:
    """Le derivate per le risposte, con la spiegazione dei modificatori adatta a chi legge."""
    out = rules.derived(ri)
    for d in out:
        if d.get("modificatori"):
            d["modificatori"] = spiegazione_per(d["modificatori"], master)
    return out


def num_out(v):
    return rules.clean(rules.num(v))


def profile_out(p: dict | None) -> dict:
    p = p or {}
    return {k: str(p.get(k) or "").strip() for k in PROFILE_KEYS}


def _regni_di(c: Character) -> dict:
    """D291, D298 (revisione 0067): il regno di partenza e la cittadinanza, regni per id ({id, nome, archiviato} o
    null). Nessun nome di regno scritto sulla scheda."""
    db = object_session(c)
    return {"regno_di_partenza": regni.regno_breve(db, c.regno_di_partenza_id),
            "luogo_di_partenza": regni.luogo_breve(db, c.luogo_di_partenza_id),  # D527: in alternativa al regno
            "cittadinanza": regni.regno_breve(db, c.cittadinanza_id)}


def oggetti_di(db, p, *, master: bool) -> list[dict]:
    """Le copie degli oggetti di un portatore, con il testo che legge (D507) e gli status che portano, se li vede (D714)."""
    chi: list = []

    def vede(r) -> bool:
        if not chi:
            chi.append(visione.Lettore(db, p))
        return chi[0].grado(r) >= visione.ESATTO
    return status_copia.leggi(db, oggetto_parti.leggi(db, p, oggetti.di(db, p), master=master), master=master, vede=vede)


def character_out(c: Character, master: bool = False) -> dict:
    """La scheda di un PG. `master` = chi la riceve è il Master: solo lui riceve gli status nascosti al giocatore
    (D53). Senza indicarlo vale la forma per i giocatori."""
    ri = rules_input(c)
    combat = {"position": "Mischia", "turn": 1, "log": [], **(c.combat or {})}
    # le ricariche delle abilità del catalogo sono righe per abilità (app/ricariche.py; D86: non per istanza; D73:
    # anche lunghe mesi o anni, in tempo di gioco), con il nome letto adesso dal catalogo. Gli «effetti» e i promemoria
    # scritti a mano prima del catalogo non ci sono più (revisione 0058): se un dato vecchio li porta, non si mostrano
    combat.pop("effects", None)
    combat["cooldowns"] = ricariche.di(object_session(c), c)
    le_classi = classi.di(object_session(c), c)
    out = {
        "id": c.id, "owner_id": c.owner_id, "owner_name": c.owner.display_name if c.owner else "",
        # passo 11: `classe` = il nome della classe attuale, letto dal catalogo (`classi` = tutte quelle acquisite,
        # per id); `razza` = la razza del catalogo. I testi scritti prima del catalogo non ci sono più (D107):
        # finché il Master non assegna classe e razza, la scheda resta senza
        "name": c.name, "classe": le_classi[-1]["nome"] if le_classi else "",
        "classi": le_classi, "razza": razze.di(object_session(c), c),
        "razza_storia": razze.storia(object_session(c), c),  # D554
        "level": c.level, "exp_pct": num_out(c.exp_pct),
        # D330, D333 (revisione 0071): la gilda e la reputazione si leggono dalle loro righe, nella forma di sempre
        **_regni_di(c), "pvp": c.pvp, "gilda": reputazione.gilda_di(object_session(c), c),
        "profile": profile_out(c.profile),
        "stats": stats_out(ri["stats"], master), "magia": rules.magic(ri),
        "resources": resources_of(ri), "risorse": risorse.pubbliche(object_session(c), ri),
        "status": status_istanze.di(object_session(c), c, nascosti=master),
        # le abilità che conosce dal catalogo (passo 7b): l'albero, con l'abilità effettiva di ogni nodo
        "abilita": pg_abilita.di(object_session(c), c, nascosti=master),
        # gli insight applicati (D88): ciò che il programma ha dato da solo quando ha ricevuto di nuovo un'abilità
        # che aveva già; il giocatore può preferire riapprenderla da zero
        "insight": insight_personaggi.di(object_session(c), c, master=master),
        # i titoli del catalogo che possiede (passo 9): nome, rarità, bonus e concessioni letti adesso dal catalogo
        "titoli": titoli.di(object_session(c), c),
        # i talenti del catalogo che possiede (passo 10), con la rarità a cui li possiede
        "talenti": talenti.di(object_session(c), c),
        # D137: gli dei di cui è devoto, con ciò che ognuno dà, letti adesso dal catalogo
        "devozioni": devozione.di(object_session(c), c),
        # D344, D350 (revisione 0074): i famigli sono esemplari legati al PG, con il controllo (quanti ne può legare)
        "famigli": famigli.per_scheda(object_session(c), c, ri, master=master),
        # D341 (revisione 0073): le maledizioni sono gli status del ramo «Maledizione» che ha addosso, con ciò che
        # fanno e concedono; le nascoste solo al Master (D53)
        "maledizioni": maledizioni.di(object_session(c), c, nascosti=master),
        "reputation": reputazione.per_scheda(object_session(c), c),
        # D163 (revisione 0049): le copie degli oggetti che porta, ciascuna con la sua definizione per id
        # D507: con il testo che il PG legge adesso; al Master anche le parti con le condizioni
        "oggetti": oggetti_di(object_session(c), c, master=master),
        "combat": combat, "death": c.death,
        "ubiquita": pg_abilita.ha_flag(object_session(c), c, "ubiquita"),  # D532: agisce anche fuori dallo scontro
        "derived": derived_out(ri, master), "totals": rules.totals(ri["stats"]),
        "free_points": rules.free_points(c.level, ri["stats"]),
        "power_rank": rules.power_rank(c.level), "next_talent_level": rules.next_talent_level(c.level),
    }
    # D489: i regni nascosti che il PG non conosce restano «????» anche sulla sua scheda (il Master vede tutto);
    # D511: i PNG che la scheda nomina (chi ha dato uno status, la reputazione…) con i nomi che il PG conosce
    if master:
        return out
    from . import png_nomi  # import locale: i nomi leggono la visione
    out = segreti_influssi.maschera(object_session(c), out)  # D723: un influsso è segreto
    out = regni.maschera(out, regni.ignoti_a(object_session(c), [c]))
    return png_nomi.Nomi(object_session(c), c).maschera(out, testi=png_nomi.citati(out))


def summary_out(c: Character, master: bool = False) -> dict:
    """Il PG in un elenco. D489: i regni nascosti che il PG non conosce sono «????» (il Master vede tutto)."""
    ri = rules_input(c)
    out = {
        "id": c.id, "owner_id": c.owner_id, "owner_name": c.owner.display_name if c.owner else "",
        "name": c.name, "classe": classi.nome_attuale(object_session(c), c),
        "level": c.level, "exp_pct": num_out(c.exp_pct),
        **_regni_di(c), "pvp": c.pvp, "gilda": reputazione.gilda_di(object_session(c), c),
        "power_rank": rules.power_rank(c.level),
        "hp": resources_of(ri).get("hp", 0), "hp_max": maxes_of(ri)["hp"],
    }
    return out if master else regni.maschera(out, regni.ignoti_a(object_session(c), [c]))


def _possedimento_breve(n: Npc) -> dict | None:
    if n.possedimento_id is None:
        return None
    from .models import Possedimento
    p = object_session(n).get(Possedimento, n.possedimento_id)
    return {"id": p.id, "nome": p.nome} if p else None


def _persona(n: Npc) -> dict:
    from . import personalita, persone, png_nomi  # import locali: leggono i portatori
    db, sua = object_session(n), n
    n = PT.corpo(n)
    sp = db.get(Creatura, n.specie_id) if n.specie_id is not None else None
    return {"si_trova": persone.si_trova_breve(db, n),
            "specie": {"id": sp.voce_id, "nome": sp.voce.nome} if sp is not None else None,
            "alias": [png_nomi.alias_api(a) for a in png_nomi.di(db, sua)],
            # D590: le personalità del PNG e quale è in scena
            "personalita": personalita.per_api(db, sua)}


def npc_out(n: Npc) -> dict:
    """`razza` = la razza del catalogo ({id, nome}, o null); `race` = il suo nome, per mostrarlo (D107: il testo
    scritto prima del catalogo non c'è più)."""
    corpo = PT.corpo(n)  # D590: di una personalità livello, razza, titoli, classi e devozioni sono del suo corpo
    nome = razze.nome_di(object_session(n), corpo) if corpo.razza_id is not None else ""
    return {k: getattr(n, k) for k in ("id", "name", "place", "role", "note", "last", "secret")} | {
        "level": corpo.level,
        "race": nome, "razza": {"id": corpo.razza_id, "nome": nome} if corpo.razza_id is not None else None,
        # D496: dove sta, per id (facoltativo)
        "possedimento": _possedimento_breve(n),
        # D508: dove si trova adesso (in custodia, in arresto…), la specie da cui viene, gli altri nomi (il Master)
        **_persona(n),
        "history": n.history or [], "dettaglio": n.dettaglio or "completa", "scheda": scheda_di(n),
        "devozioni": devozione.di(object_session(n), corpo),  # D137: gli dei di cui è devoto
        # D282: titoli e classi, come per un PG (la classe attuale è l'ultima)
        "titoli": titoli.di(object_session(n), corpo), "classi": classi.di(object_session(n), corpo)}


def scheda_di(n: Npc) -> dict | None:
    """La scheda della sezione PNG con nome, livello, ruolo e luogo presi dalle colonne (stanno in un posto solo)."""
    if not n.scheda:
        return None
    return {**n.scheda, "nome": n.name, "livello": PT.corpo(n).level, "ruolo": n.role, "luogo": n.place,
            "dettaglio": n.dettaglio, "db_id": n.id}


def issue_out(i: Issue) -> dict:
    return {"id": i.id, "title": i.title, "text": i.text, "sev": i.sev, "resolved": bool(i.resolved),
            "decision": i.decision}


def campaign_out(c: Campaign) -> dict:
    """La campagna. Le quest non ci sono più (D244, revisione 0060): le missioni sono entità (/api/missioni)."""
    return {"id": c.id, "name": c.name, "session": c.session, "master_name": c.master_name}
