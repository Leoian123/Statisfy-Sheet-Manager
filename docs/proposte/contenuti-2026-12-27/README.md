# Quindici contenuti nuovi (27/12/2026)

Stato: **proposta, da confermare dall'autore**. Non sono nel catalogo di partenza né in un gioco: si caricano da
Import/Export, un file alla volta e in qualunque ordine, con la prova a secco (D355). In tutto 52 voci, tutte nuove; i numeri
sono valori di partenza (D26).

| Categoria | I tre contenuti | File |
|---|---|---|
| Specie e creature | Iena delle dune (branco), Annegato di torba (non morto, difensore), Grumo di brina (a distanza, gela) | [scheda](creature.md) · [dati](creature.json) |
| Oggetti | Unguento da fonditore (consumabile), Cinturone da carovana (accessorio), Lampada a scatto (a cariche) | [scheda](oggetti.md) · [dati](oggetti.json) |
| Armi | Roncola da siepe (una mano), Falcione da guardia (due mani), Balestra a martinetto (da tiro) | [scheda](armi.md) · [dati](armi.json) |
| Armature | Giubba cerata di Mistral (leggera), Corazza a piastre di Ironhold (pesante), Pavese delle Colline di Ambra (scudo) | [scheda](armature.md) · [dati](armature.json) |
| Abilità | Coprire di spalla (skill), Fango che trattiene (incantesimo), Dose lenta (miracolo di Venenum) | [scheda](abilita.md) · [dati](abilita.json) |

Ogni scheda dice da dove vengono i numeri, che cosa hanno mostrato le prove, che cosa è cambiato dopo e che cosa resta da
confermare.

## La prova d'insieme

Quattro PG del seme a livello 60, senza titoli né talenti, contro un Annegato, due Iene e un Grumo dello stesso livello; dodici
scontri per riga, sulle rotte vere. Tutti vinti.

| Gruppo | Round | Vita persa |
|---|---|---|
| equipaggiamento del seme (Comune) | 10,0 | 34% |
| equipaggiamento nuovo | 7,5 | 24% |
| equipaggiamento nuovo e le tre abilità (grado V) | 10,2 | 32% |

- L'equipaggiamento nuovo aiuta, come deve: è in parte Non comune e Raro.
- **Le tre abilità non battono l'attacco puro in uno scontro così**: chi controlla o avvelena rinuncia a colpire, e l'Annegato attira
  su di sé la Dose, a cui è immune. Dopo questa prova il Fango è passato da 2 a 3 turni e la Dose da 15 a 25 a turno.

## Limiti del programma trovati

Corretti dopo, il 28/12, i primi due (scelte 6131–6132, D725); gli altri restano.

1. *(Corretto il 28/12.)* **L'etichetta della specie non arrivava nello scontro** quando il mostro entra dal catalogo: `creature_da_righe`
   (`backend/app/portatore_motore.py:176`) non la scriveva. La Mazza Benedetta non dava il +10% contro i non morti, nemmeno contro
   il Custode d'ossa del seme.
2. *(Corretto il 28/12, D725: chi è fuori portata è segnato, e decide il Master.)* **La portata non faceva nulla**: il motore non
   la confrontava con la posizione, e una spada colpiva anche chi è lontano senza dirlo.
3. **Le munizioni non esistono come pezzo**: un uso consuma solo la propria copia, quindi la balestra non consuma dardi.
4. **«Res. veleni» e «Res. elementi» della scheda** non riducono nessun danno.
5. **Tre risposte del server non seguono il loro modello**: lo status messo dall'uso di un oggetto
   (`backend/app/risposte/scontri.py:147`), la finestra di reazione (`scontri.py:368`), la vita con decimali nell'elenco dei PG
   (`backend/app/risposte/scheda.py:678`). Il controllo c'è solo nei test, ma un test con questi contenuti fallirebbe.
6. **Stordito messo a mano dal Master** non interrompe un lancio in corso; messo da un'abilità sì.
