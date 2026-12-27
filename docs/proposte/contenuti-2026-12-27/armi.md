# Tre armi nuove

File: [armi.json](armi.json), 6 voci nuove (3 oggetti e 3 abilità attive), tutte con riferimenti a voci del seme.
Tutti i numeri sono valori di partenza (D26).

| | Roncola da siepe | Falcione da guardia | Balestra a martinetto |
|---|---|---|---|
| Tipo | una mano | due mani, ad asta | due mani, da tiro |
| Rarità | Comune | Non comune | Raro |
| Danno base | 15 | 36 | 90 |
| Requisiti | FOR 12 | livello 25, FOR 60 | livello 60, FOR 60, DES 120 |
| Peso, durabilità | 1,5 · 60 | 4 · 60 | 6 · 60 |
| Perché sceglierla | nemici diversi da far sanguinare, mano libera per lo scudo | più nemici insieme | il primo colpo più forte, nemici corazzati |

Il valore non è scritto: vale quello della rarità (10, 50, 250 corone; D457).

## Da dove vengono i numeri

- **Danno base**: dentro la fascia della rarità nel seme (Comune 15–30, Non comune 30–60, Raro 60–120; D456). Confronto:
  Spada di Ferro e Lancia di frassino 20, Daga Affilata 15.
- **Livello richiesto**: il primo livello in cui quella rarità è la tipica (`fino_al_livello` 24 e 59 nel seme). Le armi del
  seme non hanno un livello richiesto: è una scelta nuova.
- **Requisiti di statistica**: 12 è quello della Mazza Benedetta; 60 e 120 sono stime.
- **Durabilità** 60, come Spada di Ferro e Lancia di frassino. **Peso**: stimato.
- **Luoghi**: Pianure Dorate, Lumengarde, Torre di Ignis di Valheim (tempera e fusione dei metalli).

## 1. Roncola da siepe

L'uso è «Colpo di roncola»: come «Colpo d'arma», e se va a segno su chi non sanguina già applica «Sanguinamento» del seme
per 3 turni, 4 × molt. fisico a turno. Non si accumula: si riapplica quando è finito. La Difesa non ferma il sanguinamento.

- Livello 25 (FOR 150, DES 60), un nemico: **40,1** danni a turno in 300 turni, di cui 8,9 dal sanguinamento; Spada di Ferro
  **40,0** in 100 turni.
- Livello 1 (FOR 20, DES 15), 60 turni: 16,3 contro 18,4 della spada. Su 3 nemici, uno diverso a ogni turno: 18,0 contro 14,8.
- Un colpo solo a livello 60 (FOR 250, DES 250), stima: 53 contro 70 della spada, 33 contro 50 se il bersaglio ha Difesa 20.
- Colpo mancato: niente sanguinamento. Colpo su chi sanguina: resta 1 accumulo e la durata non riparte.

**Cambiato dopo le prove**: sanguinamento **5 → 4**. Con 5, a livello 1, pareggiava la spada su un nemico (19,5 contro 19,6)
e la staccava su tre (29,1 contro 16,4), pur chiedendo meno Forza.

## 2. Falcione da guardia

L'attacco è «Colpo d'arma». Mentre lo si indossa dà «Colpo largo»: fino a 3 nemici, il primo in pieno e ognuno dei
successivi il 40% in meno; 15 SP (come Attacco Possente), ricarica 2 turni (come Colpo Furtivo).

- Stima a livello 25: 90 a colpo, medio 73; la Lancia di frassino 50, medio 41.
- Colpo largo con 4 nemici scelti, livello 60: 126, 76, 45, 0.
- Danno a turno, 40 turni per misura (due misure a livello 25, tre a livello 60):

| | un nemico, solo colpi | un nemico, con Colpo largo | tre nemici, con Colpo largo |
|---|---|---|---|
| Livello 25 | 81–88 | 70–74 | 116–118 |
| Livello 60 | 164–198 | 189–192 | 250–259 |

- Su un nemico solo Colpo largo non dà nulla in più. Rifiutato in ricarica e senza SP; tolto il falcione, sparisce.
- Occupa le due mani: spada e scudo tornano nella borsa.

**Cambiato dopo le prove**: niente.

## 3. Balestra a martinetto

L'uso è «Tiro di balestra»: come «Colpo d'arma», con portata «distanza». Ha una carica che torna in 12 secondi (D166): si tira
un turno sì e uno no. Gli «Attacchi per turno» (D679) non la fanno tirare di più.

- Stima a livello 60: 315 a tiro, medio 332; il falcione 126, medio 133. Con Difesa 20: 295 contro 106.
- Turni con il tiro: sì, no, sì, no, sì, no, sì. Il secondo tiro nello stesso turno è rifiutato.
- Danno a turno a livello 60: 158–165, contro 164–198 del falcione. Con DES 500: 197 contro 268.

**Cambiato dopo le prove**: niente. Volevo scendere da 90 a 80; le misure hanno mostrato che sul lungo rende già meno del
falcione, quindi il numero resta.

## Prove comuni

- Senza requisiti ogni arma è rifiutata e il messaggio dice che cosa manca.
- Usura, per tutte e tre: «In uso» dopo lo scontro, poi 4 di «Usura» dopo 10 minuti (D716). Non provata la rottura.
- Il PG delle prove è Deniel, del seme, con livello e statistiche riscritti per ogni profilo.
- Le misure usano i dadi del programma: fra due prove uguali di 40 turni ci sono scarti del 10–20%.
- `verifica`: ESITO ok, sul seme e sulla copia del gioco vero; 6 voci create, nessun errore, nessun abbozzo.

## Pezzi che mancano

- **La portata non fa nulla**: si scrive sull'abilità e si legge, ma nessuno la confronta con la posizione. La Spada di Ferro
  colpisce un bersaglio in «Lunga distanza» come la balestra. Il vantaggio di tirare da lontano oggi lo giudica il Master.
- **Le munizioni non esistono come pezzo**: «Frecce» è un oggetto senza effetti, e un uso può consumare solo la propria copia,
  non un altro oggetto. La balestra quindi non consuma dardi, e la descrizione non li promette.

## Da confermare

1. **Balestra con Attacco Possente**: quell'abilità legge il danno base dell'arma impugnata anche se la balestra è scarica
   (D456). Fra un tiro e l'altro il danno a turno sale a 264–315. È quanto farebbe a ogni
   colpo un'arma Rara da 90 senza ricarica (315): il trucco annulla il difetto della balestra, non la rende la più forte.
   Va bene, o serve un pezzo che lo impedisca?
2. **Due balestre**: ogni copia ha la sua carica e cambiare arma nello scontro non costa nulla. Scambiandole si tira a ogni turno, con lo stesso limite.
3. Il livello richiesto sulle armi (25 e 60), che le armi del seme non hanno.
4. Il sanguinamento è uno solo per bersaglio: due roncole, o due personaggi con la roncola, non lo raddoppiano.
