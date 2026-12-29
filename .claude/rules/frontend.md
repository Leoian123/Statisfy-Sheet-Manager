---
paths:
  - "frontend/src/**"
---

# Frontend

## Interfaccia compatta

- Ogni riga mostra solo l'etichetta e il valore finale. Formule, fonti e scomposizioni per origine stanno in un
  tooltip, al passaggio del mouse o al focus da tastiera.
- Ogni elenco o colonna che può crescere ha il suo scorrimento verticale limitato: la classe `.scroll-y`
  (`frontend/src/styles/base.css`), con l'altezza scelta da `--scroll-max` e le etichette di gruppo fisse quando
  l'elenco è raggruppato. Una pagina non si allunga per un elenco lungo.
- Mai scorrimento orizzontale. Un contenuto corto non mostra barre di scorrimento.
- Nessuna classe o id comincia con `ad-`, `ads-`, `banner-` o simili: gli ad blocker la nascondono, e la pagina
  sparisce (`frontend/tests/nomi_css.test.ts`).
- Prima di mostrare un'interfaccia, controllala a larghezza desktop e a 375 px.

## Tipi e dati

- I tipi rispecchiano ciò che il server manda (`backend/app/serialize.py` e le funzioni `*_out` dei moduli): prima di
  dichiararne uno, leggi la risposta vera.
- Le entità si indicano per id, anche nelle scelte dei menu e nei confronti: mai per nome.
- Vocabolari, etichette e numeri delle regole arrivano dal server (`RulesConfig`, `ForgeMeta`, le risposte dei
  moduli): non ricopiarli in una costante del frontend.

## Controllo

Il controllo dei tipi vero è `npx tsc -b`. Il `tsconfig.json` della radice ha `"files": []` e rimanda solo a
`tsconfig.app.json` e `tsconfig.node.json`, quindi `npx tsc --noEmit -p .` esce con 0 senza controllare nulla.
