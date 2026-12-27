from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm.exc import StaleDataError

from . import config, guadagno, regole
from .db import SessionLocal
from .quadro import Quadro
from .errors import message
from .guard import BodyGuard
from .web import SecurityHeaders, frontend_dist, page_csp, spa_handler
from .routers import (abilita, ability_use, catalogo, admin, auth, characters, combat, forge, journal, legami, legami_gestione, segreti, master, png, rules, scontri,
                      status, table, tempo, tickets)
from .routers import pg_abilita as rotte_pg_abilita
from .routers import gesto as rotte_gesto
from .routers import presenti as rotte_presenti
from .routers import rettifiche as rotte_rettifiche
from .routers import progresso as rotte_progresso
from .routers import classi as rotte_classi
from .routers import avvisi_combinazione as rotte_avvisi_combinazione
from .routers import novita as rotte_novita
from .routers import offerte as rotte_offerte
from .routers import economia as rotte_economia
from .routers import mercato as rotte_mercato
from .routers import razze as rotte_razze
from .routers import richieste_abilita as rotte_richieste_abilita
from .routers import talenti as rotte_talenti
from .routers import devozione as rotte_devozione
from .routers import richieste_catalogo as rotte_richieste_catalogo
from .routers import richieste_lavoro as rotte_richieste_lavoro
from .routers import catalogo_json as rotte_catalogo_json
from .routers import voci as rotte_voci
from .routers import elenchi as rotte_elenchi
from .routers import voci_guadagno as rotte_voci_guadagno
from .routers import qualita as rotte_qualita
from .routers import opere as rotte_opere
from .routers import lavoro as rotte_lavoro
from .routers import fonti as rotte_fonti
from .routers import preset as rotte_preset
from .routers import titoli as rotte_titoli
from .routers import gruppi as rotte_gruppi
from .routers import organizzazioni as rotte_organizzazioni
from .routers import reputazione as rotte_reputazione
from .routers import famigli as rotte_famigli
from .routers import oggetti as rotte_oggetti
from .routers import oggetti_pg as rotte_oggetti_pg
from .routers import oggetto_insegna as rotte_oggetto_insegna
from .routers import oggetto_parti as rotte_oggetto_parti
from .routers import missioni as rotte_missioni
from .routers import regni as rotte_regni
from .routers import inneschi as rotte_inneschi
from .routers import luoghi as rotte_luoghi
from .routers import ricordi as rotte_ricordi
from .routers import visione as rotte_visione
from .routers import calendari as rotte_calendari
from .routers import calendario as rotte_calendario
from .routers import viaggi as rotte_viaggi
from .routers import routine as rotte_routine
from .routers import studio as rotte_studio
from .routers import terreni as rotte_terreni
from .routers import improvvisati as rotte_improvvisati
from .routers import exp_master as rotte_exp_master
from .seed import seed_if_empty


@asynccontextmanager
async def lifespan(app: FastAPI):
    from migrations.runner import prepara
    prepara()  # schema all'ultima revisione, con copia datata del DB prima di ogni migrazione (D5)
    with SessionLocal() as db:
        seed_if_empty(db)
        if guadagno.riempi_se_vuota(db):  # D610 (revisione 0154): il costo di ciò che si ha, dal registro che c'è già
            db.commit()
        tickets.rotate(db)  # archivia le richieste chiuse da più dei giorni di conservazione
    yield


_docs = {} if not config.PRODUCTION else {"docs_url": None, "redoc_url": None, "openapi_url": None}
app = FastAPI(title="STATISFY Sheet Manager API", version="1.0", lifespan=lifespan, **_docs)
_dist = frontend_dist()
# D410: il quadro delle regole della richiesta (app/quadro.py), il più interno: lo vedono le rotte e i loro thread
app.add_middleware(Quadro)
app.add_middleware(BodyGuard)  # dimensione dei corpi e numeri non finiti (aggiunto prima: CORS resta il più esterno)
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_credentials=False,
                   allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"], allow_headers=["Authorization", "Content-Type"])
# header di sicurezza: il più esterno, così vale anche per le risposte di errore di CORS e BodyGuard
app.add_middleware(SecurityHeaders, page_policy=page_csp((_dist / "index.html").read_text(encoding="utf-8")) if _dist else None)


@app.get("/api/health", include_in_schema=False)
def health():
    """Per il monitoraggio: nessun dato, nessun login."""
    return {"status": "ok"}


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={"detail": message(exc.errors())})


@app.exception_handler(StaleDataError)
async def stale_handler(request: Request, exc: StaleDataError):
    """Blocco ottimistico: un'altra sessione ha salvato lo stesso PG (o voce della Forgia) nel frattempo."""
    return JSONResponse(status_code=409, content={
        "detail": "Questi dati sono stati modificati da un'altra sessione nello stesso momento: ricarica e riprova."})


@app.exception_handler(IntegrityError)
async def integrity_handler(request: Request, exc: IntegrityError):
    """Vincolo violato da due richieste contemporanee (es. due PG con lo stesso nome creati insieme)."""
    return JSONResponse(status_code=409, content={"detail": "Conflitto con dati già salvati: ricarica e riprova."})


@app.exception_handler(regole.TiriNonAmmessi)
async def tiri_handler(request: Request, exc: regole.TiriNonAmmessi):
    """Un giocatore manda i propri tiri quando la regola `dadi_del_tavolo` è «no» (app/regole.py)."""
    return JSONResponse(status_code=403, content={"detail": str(exc)})


@app.exception_handler(OverflowError)
async def overflow_handler(request: Request, exc: OverflowError):
    """Interi oltre i 64 bit di SQLite (es. id 2**70 nel percorso): richiesta non valida, non errore del server."""
    return JSONResponse(status_code=422, content={"detail": "Dati non validi — numero fuori intervallo."})


for r in (auth.router, rules.router, characters.router, combat.router, master.router,
          forge.router, table.router, journal.router, tickets.router, admin.router, scontri.router, ability_use.router, png.router, segreti.router, legami_gestione.router, legami.router, tempo.router, status.router, abilita.router, catalogo.router):
    app.include_router(r)
app.include_router(rotte_presenti.router)  # D468–D474: i presenti dei PG, la frontiera, i contatti
app.include_router(rotte_catalogo_json.router)  # D355: import ed export JSON del catalogo
app.include_router(rotte_elenchi.router)  # D535: gli elenchi del mondo
app.include_router(rotte_voci_guadagno.router)  # D610, D632: le voci del guadagno
app.include_router(rotte_qualita.router)  # D647: la scala delle qualità
app.include_router(rotte_opere.router)  # D682: le opere
app.include_router(rotte_lavoro.catalogo)  # D669: i pezzi e i progetti
app.include_router(rotte_richieste_lavoro.router)  # D645, D644: il progetto proposto e la ricetta chiesta
app.include_router(rotte_lavoro.router)  # D646: il lavoro dell'artigiano
app.include_router(rotte_voci.router)  # D426: una sola via per creare una voce del catalogo, con i nomi alla soglia
app.include_router(rotte_pg_abilita.router)  # passo 7b: le abilità dei personaggi
app.include_router(rotte_progresso.router)  # D88, D89: i numeri delle regole e gli insight
app.include_router(rotte_richieste_abilita.router)  # passo 7d: evoluzione, variante, specializzazione, miracolo
app.include_router(rotte_titoli.router)  # passo 9: il catalogo dei titoli e i titoli dei personaggi
app.include_router(rotte_talenti.router)  # passo 10: il catalogo dei talenti e i talenti dei personaggi
app.include_router(rotte_devozione.router)  # D137: la devozione di un PG o di un PNG a un dio
app.include_router(rotte_gruppi.router)  # D125: il gruppo
app.include_router(rotte_organizzazioni.router)  # D329–D332: le organizzazioni
app.include_router(rotte_reputazione.router)  # D333–D336: la reputazione per id
app.include_router(rotte_famigli.router)  # D344–D350: i famigli, esemplari legati a un PG
app.include_router(rotte_oggetti.router)  # D159–D168: gli oggetti (pacchetto A)
app.include_router(rotte_oggetti_pg.router)  # D163–D166: indossare, togliere e usare gli oggetti di un PG (pacchetto B)
app.include_router(rotte_oggetto_insegna.router)  # D699: che cosa insegna un oggetto
app.include_router(rotte_oggetto_parti.router)  # D507: il testo dell'oggetto a parti
app.include_router(rotte_gesto.router)  # D224: chi usa quale abilità su quali bersagli, stimato o applicato
app.include_router(rotte_rettifiche.router)  # D225: la rettifica del Master
app.include_router(rotte_missioni.router)  # D244–D255: le missioni
app.include_router(rotte_fonti.router)  # D515: le concessioni di ogni fonte per tipo e id, e i rami proposti
app.include_router(rotte_preset.router)  # D515 (P-6): i preset dei PNG nel catalogo
app.include_router(rotte_regni.pubblico)  # D291, D308: ciò che ogni utente sa dei regni (prima delle rotte del Master)
app.include_router(rotte_regni.router)  # D289–D308: i regni
app.include_router(rotte_avvisi_combinazione.pubblico)  # D490: gli avvisi che valgono creando un PG
app.include_router(rotte_avvisi_combinazione.router)  # D490: gli avvisi per le combinazioni poco adatte (Master)
app.include_router(rotte_novita.router)  # D497: le novità per il giocatore (differenza da ciò che ha già visto)
app.include_router(rotte_offerte.router)  # D500: l'offerta fra due parti (oggetti, monete, missione)
app.include_router(rotte_economia.router)  # D609, D620: il registro degli scambi, annullare, la ricchezza
app.include_router(rotte_mercato.router)  # D607: la vista Mondo, il mercato che si muove da solo
app.include_router(rotte_inneschi.router)  # D358: gli inneschi, uno solo per tutti i sistemi
app.include_router(rotte_ricordi.router)  # D587: i ricordi di PG e PNG
app.include_router(rotte_luoghi.router)  # D595: i luoghi che un personaggio conosce
app.include_router(rotte_visione.router)  # D354, D371: la visione (chi vede che cosa)
app.include_router(rotte_calendari.router)  # D380: i calendari, letture dell'orologio della campagna
app.include_router(rotte_calendario.router)  # D382: la lettura unica di ciò che è datato
app.include_router(rotte_viaggi.router)  # D510: mezzi di viaggio e distanze fra possedimenti
app.include_router(rotte_terreni.pubblico)  # D707: i terreni di caccia
app.include_router(rotte_terreni.router)
app.include_router(rotte_routine.router)  # D381, D390: le routine (modello, approvazione, quando si fa)
app.include_router(rotte_studio.router)  # D719: studiare al tavolo
app.include_router(rotte_improvvisati.router)  # D401–D405: improvvisare, fondere, imitare, consolidare
app.include_router(rotte_exp_master.router)  # D502: «Dai EXP» del Master, con l'anteprima e la conferma
# passo 11: il catalogo delle classi e delle razze, le classi e la razza dei personaggi, la richiesta `voce_catalogo`.
# Prima le rotte per tutti (`/creazione`, `/scelte`), poi quelle del Master
for r in (rotte_classi.pubblico, rotte_classi.router, rotte_razze.pubblico, rotte_razze.router, rotte_richieste_catalogo.router):
    app.include_router(r)


# Frontend compilato (produzione): dopo le API, così /api/... non finisce mai sulla SPA
if _dist is not None:
    app.add_api_route("/{path:path}", spa_handler(_dist), methods=["GET", "HEAD"], include_in_schema=False)
