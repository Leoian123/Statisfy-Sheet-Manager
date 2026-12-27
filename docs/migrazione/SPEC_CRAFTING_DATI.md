# Spec: come si salva il crafting (26/12)

Stato: **tabelle approvate dall'autore il 26/12**. Costruiti quattro blocchi: opere, qualità e requisiti che vietano (D682-T); pezzi, progetti e lavoro (D686-T); conoscenza e bottone (D688-T); la richiesta del progetto e quella della ricetta (D691-T). Le regole sono in D643–D678 e nel [flusso](FLUSSO_CRAFTING.md); qui c'è solo dove
stanno i dati. Dove una colonna viene da una regola, la decisione è citata; il resto è proposta.

## In breve

Quattro cose, ognuna con un compito solo:

| Cosa | Che cos'è | Al tavolo |
|---|---|---|
| **Pezzo** | che cosa si sa fare, letto una volta dal Master | «manico in frassino, robusto», con Intaglio |
| **Progetto** | quali pezzi, su quale base, per chi | «spada per una guardia» |
| **Lavoro** | una volta che qualcuno ci prova: tiri, punti, avvisi | «Kelvin ci lavora da tre giorni» |
| **Opera** | l'oggetto che ne esce, con i suoi numeri | «Alba di Kelvin», danno 89 |

Preset, ricetta e invenzione non sono tre entità: sono **quanto un personaggio conosce di un progetto**.

```mermaid
flowchart LR
    PZ[Pezzo] --> PR[Progetto]
    B[Oggetto di base] --> PR
    PR --> L[Lavoro]
    L --> O[Opera: un oggetto nuovo]
    O --> C[Copia in borsa]
    K[Conoscenza di un personaggio] -.-> PR
    K -.-> PZ
    L -.->|chi riesce| K
```

## 1. La scelta che decide il resto: dove stanno i numeri di un'opera

Oggi due Spade di Ferro sono identiche: danno, requisiti e abilità stanno sull'oggetto del catalogo, la copia dice solo chi la ha.

| | **A. L'opera è un oggetto nuovo** (scelta, D682) | B. I numeri stanno sulla copia |
|---|---|---|
| Come | si copia l'oggetto di base in una riga nuova e si scrivono i suoi numeri | la copia prende nome, rarità, danno, requisiti, abilità propri |
| Danno, requisiti, bonus, offerte, registro, costo | funzionano già | vanno insegnati a tutti, uno per uno |
| Rischio | l'elenco degli oggetti cresce: va separato da quello del Master | un punto dimenticato scambia un capolavoro per una spada qualsiasi |

**Provato sul motore vero (26/12), con un DB di prova.**

- **A**: una spada creata come oggetto nuovo, con danno 89 e requisito di Forza 35. Senza cambiare codice, in combattimento
  colpisce con 89 al posto di 20, il requisito che manca si legge, nello scambio parte lei e il registro la segue.
- **B**: con un capolavoro e una spada brutta dello stesso oggetto nella borsa, lo scambio «una Spada di Ferro» prende la più vecchia: è partito il
  capolavoro. Lo decide `copie_di` (`backend/app/oggetti.py:745`), e anche offerte e costo medio indicano solo l'oggetto.
- **Quanto pesa A**: leggere il catalogo degli oggetti chiede 8 ms con 30 oggetti, 16 con 300, circa 40 con 1.000.

**Che cosa chiede A:**
- due opere con lo stesso nome oggi sono rifiutate: il nome va reso unico solo dentro, non a schermo;
- le opere non vanno nell'elenco del Master, nell'export del catalogo né nel tesoro tirato a sorte (D662);
- chi conta o prende «una Spada di Ferro» propone anche le opere nate da quella, e aspetta che le si scelga (D683);
- il costo di un'opera è ciò che è entrato (D656), non il suo valore: nella prova il programma ha segnato il valore.

**Rispetto a D163.** D163 dice che si incanta la copia, non la definizione. Al tavolo resta vero: rielaborare una spada cambia solo quella copia, che passa a
una riga sua. Cambia dove sta scritto. **Questo punto è difficile da disfare.**

**Rispetto a D662-T.** Diceva che un oggetto modificato, creato o trovato, sta sulla copia. Per ciò che si crea vale D682; per il bottino modificato la domanda è nel §6.

**Gli oggetti in serie non moltiplicano le righe:** mille chiodi col bottone sono l'oggetto del catalogo e basta. Mille spade dalla stessa ricetta indicano
tutte la stessa opera. Una riga nuova nasce solo quando esce qualcosa di diverso.

## 2. Le tabelle del nucleo

### Voci del catalogo: tre tipi nuovi

| Tabella | Colonne che contano | Da |
|---|---|---|
| **`pezzo`** | abilità, statistica, difficoltà, difetto proposto, pezzo da cui deriva (versione) | D664, D669, D671 |
| `pezzo_ausiliaria` | le abilità che c'entrano, dette da chi approva | D664 |
| `pezzo_effetto` | che cosa cambia nell'oggetto (§3) | D645, D648 |
| **`progetto`** | oggetto di base (vuoto = mai visto), ambizione (rarità), livello richiesto, quanti ne escono, qualità del bottone, opera che esce dal bottone, grado e classe richiesti per usarlo, progetto da cui deriva | D644, D645, D658, D668, D671 |
| `progetto_pezzo` | quali pezzi, in che ordine; la base è un pezzo senza promessa | D669 |
| `progetto_requisito` | statistica e valore: l'obiettivo per chi userà l'oggetto | D658 |
| `materiale_richiesto` | per un pezzo o per un progetto: quale oggetto, quante copie | D668, D669 |
| **`qualita`** | ordine, punti minimi, moltiplicatore, come la scala delle rarità | D647, D648 |

- **Un pezzo o un progetto approvato non si cambia più**: una versione è una riga nuova che indica quella di prima. Così le opere già fatte restano come sono (D263).
- Nascono **quando il Master approva**: prima sono il contenuto di una richiesta, e un rifiuto non lascia niente nel catalogo.
- Essendo voci, un talento o un maestro li potranno concedere come ogni altra cosa (D113).

### Chi sa che cosa

| Tabella | Colonne |
|---|---|
| **`conoscenza`** | personaggio (portatore); un progetto **oppure** un pezzo; per un progetto: solo preset, o ricetta; per un pezzo: a quale ambizione è stato risolto; da chi o da che lavoro viene |
| `abilita_compatibilita` | due abilità e il giudizio: gemelle, compatibili, diverse; i numeri 80, 60 e 30 sono regole. Senza riga non passa niente (D643, D664) |

Il giocatore vede solo i progetti e i pezzi che il suo personaggio conosce; il Master li vede tutti.

### Il lavoro in corso

| Tabella | Colonne |
|---|---|
| **`lavoro`** | chi lavora, progetto, bottone o a mano, copia da rielaborare (vuota se si crea), stato, ora di inizio e di fine |
| `lavoro_pezzo` | pezzo, chi lo fa (anche un altro artigiano), punti, se è mai sceso sotto zero, stop scelto, stato, numero del tentativo |
| `passaggio` | tiro, difficoltà, malus di stanchezza, punti dati o tolti, ora |

- **I tentativi persi non si salvano**: si contano dai `lavoro_pezzo` persi (D670). Un dato in un posto solo.
- **La stanchezza è uno status**, quindi non ha una tabella.
- **I passaggi restano** come storia: servono al Master per capire, e più avanti agli influssi (D650).

### L'opera

| Tabella | Colonne |
|---|---|
| `oggetto` (c'è già) | nome, rarità, danno, requisiti, durabilità, valore dell'opera |
| **`opera`** | l'oggetto, la sua base, il progetto, il lavoro, chi l'ha fatta |
| `opera_pezzo` | per ogni promessa: qualità, potenza, difetto |

- **La qualità scritta è quella di prima del difetto**, e il difetto si toglie in lettura. Tolto il difetto torna da sola quella di prima (D665).
- La qualità dell'opera non è salvata: è la più bassa fra i suoi pezzi (D665).
- I numeri si scrivono quando il Master dà l'ok, e poi restano: cambiare una regola non cambia una spada già venduta (D26, D263).

### Aggiunte a ciò che esiste

| Dove | Che cosa si aggiunge |
|---|---|
| tipi di voce | `pezzo`, `progetto`, `qualita` |
| tipi di richiesta | `lavoro`: il Master approva un progetto (D645); `ricetta`: una creazione diventa una ricetta (D644) |
| cause del registro | `lavoro`: materiali che entrano, opera che esce, e il suo costo (D656) |
| «indossa» | si ferma se manca un requisito (D649). Nessuna tabella nuova |

## 3. L'elenco chiuso: che cosa può cambiare un pezzo

Per ognuna il motore ha un conto suo, quindi è grammatica. Deciso in D684: **danno**, **durabilità**, **una statistica**, **un'abilità** (passiva o attiva del catalogo),
**un requisito** (per abbassarlo). La difesa di un'armatura passa da una passiva, come oggi (D455). Una promessa che non entra qui la traduce il Master in
un'abilità (D645).

## 4. I casi, a tavolino

| Caso | Che cosa si scrive |
|---|---|
| Dieci chiodi col bottone | un lavoro, nessun passaggio, dieci copie dell'oggetto del catalogo |
| Stufato | le stesse tabelle, con Cucina al posto di Forgia |
| Spada con due promesse | un progetto, tre pezzi (la base e due promesse), un'opera |
| Il manico lo fa un altro | un `lavoro_pezzo` con un altro personaggio |
| Il manico si spezza | quel pezzo è perso con i suoi materiali; il tentativo dopo è una riga nuova (D669) |
| Riuso il manico su un'ascia | l'ascia indica lo stesso pezzo; niente passaggi, perché lo conosco (D670) |
| Abbasso il requisito di una spada comprata | un lavoro su quella copia; esce un'opera nuova e solo quella copia la indica (D651) |
| Tolgo un difetto | un lavoro; opera nuova, stessa qualità scritta, niente difetto |
| Compro la ricetta di un altro | una riga di `conoscenza` in più; il progetto è lo stesso |
| Il Master cambia i numeri della regola | le opere già fatte non cambiano |

## 5. Che cosa resta fuori dal nucleo, e perché c'è posto

| Dopo | Dove andrà |
|---|---|
| Passive e segreti dei materiali (D672–D678) | **fatto** con righe sull'oggetto (D705-T, D724-T); era: concessioni dell'oggetto che valgono «mentre lo si lavora», accanto a «indossato» e «posseduto». Il nucleo chiama **una sola funzione** che dice quanto conta il materiale, e per ora risponde 1: si sostituisce lì |
| Status su un oggetto, usura (D661) | **fatto** (D715-T, D716-T): una copia porta status come ogni portatore (`oggetto_istanza.suo_portatore_id`), e tre flag agiscono sull'oggetto |
| Scomporre (D660) | **fatto** (D718-T): un lavoro con un oggetto in entrata. Raccogliere e riparare sono **fatti** (D716-T) |
| Doni e influssi (D648, D650) | **fatto** (D698-T, D723-T): un dono su una passiva; gli influssi leggono `uso_abilita` e `passaggio` |
| «Si dona, non si vende» (D653) | una colonna su `oggetto` |
| Evolutivi, bottino modificato (D655, D662) | un'altra strada per far nascere un'opera |

## 6. Domande per l'autore

1. ~~Un'opera è un oggetto nuovo, con una riga sua (§1)?~~ **Sì** (D682).
2. ~~Chi chiede «una Spada di Ferro» accetta anche un'opera nata da quella?~~ **Sì, se chi la dà la sceglie** (D683).
3. ~~L'elenco del §3 basta?~~ **Sì** (D684).
4. **Anche il bottino modificato, dopo l'MVP, è un oggetto nuovo?** *Ipotesi: sì: così il pezzo si costruisce una volta sola.* Non ferma il nucleo.

Le due regole che il flusso lasciava aperte (fino a dove vale un pezzo pronto, come nasce un'abilità che non si ha) sono chiuse da D688 e non cambiano queste tabelle.
