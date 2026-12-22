# Registro dei giri /rime

Ogni giro della skill `/rime` (`.claude/skills/rime/SKILL.md`) lascia qui una sezione di al massimo 40 righe: le misure
prima e dopo, le correzioni ai rimandi dentro testi che non si riscrivono, le decisioni di processo nuove e ciò che
resta. Il dettaglio sta nei commit.

## Giro 1 — 15/12/2026

Ramo `rime`, dal ramo con più commit non uniti: `Post_Migrazione_1_istantanee` (`6fe694d`). Prima misura con lo
strumento finale (`scripts/coerenza_base.py`) sul commit di partenza.

| Categoria | Prima | Dopo |
|---|---|---|
| rotto / decisione inesistente | 14 | 0 |
| rotto / numero di scelta riusato | 9 | 0 (documentati nell'indice) |
| rotto / codice inesistente | 4 | 0 |
| rotto / percorso inesistente | 1 | 0 |
| avviso / link rotti nella storia | 90 | 90 |
| avviso / scelte lunghe più di 600 caratteri | 142 | 143 |
| `DECISIONI_TECNICHE.md` | 855 KB | 194 KB |
| `CLAUDE.md` | 176 righe | 158 righe |

**Rimandi corretti dentro testi immutabili** (il contenuto non cambia):
- scelte 4450, 4453 e 4607, e nove commenti del codice: «D3950», «D3960», «D3970», «D3971» erano le scelte 3950–3971;
- `DECISIONI_TECNICHE.md`, D415 e scelta 5340: il piano dell'hosting ora sta in `archivio/`;
- `SCHEMA.md` §3.6, nei passaggi «Com'era»: `app/passive.py`, tolto con D113, non è più un rimando vivo.

**Spostamenti.**
- Le 2.050 scelte tecniche: dalla coda di `DECISIONI_TECNICHE.md` a un file per blocco in `scelte/`, con l'indice.
  La prova che nessun testo è cambiato: l'insieme dei blocchi è identico, a meno del prefisso `../` nei link.
- `PIANO_PRIMA_DELL_HOSTING.md` va in `archivio/`, perché è «Realizzato» (Guida §2).
- Le regole sugli artefatti vanno dal `CLAUDE.md` a `.claude/rules/artefatti.md`, caricate solo quando si lavora in
  `docs/artefatti/`.

**Coerenza all'indietro.** `SPEC_VIAGGIO_NEL_TEMPO.md` riservava alle risposte del 14/12 il numero che ora è di D568,
la decisione di questo giro: la spec rimanda ai numeri dopo l'ultimo. Due rimandi alla scelta 3001, che è un numero
riusato, ora dicono «degli oggetti».

**Decisione di processo nuova: D568** (confermata il 19/12)**.** Le scelte vanno un file per blocco e una riga per scelta, la
base si misura con un programma e un numero riusato non si rinumera.

**Resta.**
- 90 link rotti dentro i documenti di storia: sono voluti (D263).
- 143 scelte più lunghe di un paragrafo: non si riscrivono.
- Il `CLAUDE.md` insieme alla guida importata fa 255 righe, sopra le 200 consigliate. Il resto è universale: va
  deciso con l'autore che cosa spostare.

## Fra un giro e l'altro — 16/12/2026

Correzioni chieste dall'utente dopo l'unione del giro 1, sul ramo `Post_Migrazione_1_istantanee` (da `f1270fb`).
Due categorie nuove nello strumento, tutte e due «rotto»:

| Categoria | Prima | Dopo |
|---|---|---|
| documento omonimo | 1 | 0 |
| domande fuori dal registro | 11 | 0 |

- Lo studio del 14/12 sulla visione si chiama `STUDIO_VISIONE_NEL_TEMPO.md`; `STUDIO_VISIONE.md` resta quello di D354,
  citato dalle decisioni.
- `DOMANDE_IN_SOSPESO.md` ha una riga per ogni spec e studio, con lo stato; la guida li indica.
- L'ipotesi della domanda 10 della spec ora è quella dello studio. Nessuna delle due è decisa.
- Le note di ricerca sulla visione sono in `research_notes/La visione nel tempo/`.

## L'unione dei due rami — 19/12/2026

`Post_Migrazione_1_istantanee` (con dentro `rime`) entra in `Post_Migrazione_1`. I due rami avevano usato gli stessi
numeri per decisioni diverse. Regola dell'autore: le decisioni chiuse hanno la priorità sui numeri, quelle aperte vanno
in coda. Restano com'erano i numeri di `Post_Migrazione_1`, già citati da codice, test e commit; cambiano questi:

| Nei commit del ramo delle istantanee (14–16/12) | Ora |
|---|---|
| D543, D544, D545, D546, D547, D548, D549 (e le parti -T) | D561, D562, D563, D564, D565, D566, D567 |
| D550, da confermare | D568 |
| scelte 5833–5839 | 5840–5846, in un file loro |
| revisione 0138 | 0142, dopo la 0141 |

- Nessun testo di decisione o di scelta è cambiato: solo i numeri e i rimandi.
- Le scelte 5833–5835 di `Post_Migrazione_1` sono passate da `DECISIONI_TECNICHE.md` a un file di `scelte/`.
- Le pagine pubblicate fuori dal repository (A005) e i messaggi dei commit vecchi tengono i numeri di allora.
- I contrasti fra decisioni e la coda delle domande sono in `DOMANDE_IN_SOSPESO.md`, «La coda».
