# Proposta: i primi contenuti del crafting (26/12)

Stato: **bozza da leggere e correggere**. Niente di ciò che segue è deciso e niente è nel programma. Le regole sono in
[REGOLE/crafting.md](REGOLE/crafting.md), le formule in [ALGORITMI.md](ALGORITMI.md). Tutti i numeri sono valori di partenza (D26).

## In breve

- **5 mestieri** (uno c'è già), **12 materiali**, **3 oggetti di base** nuovi, **20 pezzi**, **9 progetti**, **11 difetti**.
- I progetti Comuni li fa anche chi comincia, quelli Non comuni chiedono circa il grado III, i Rari il grado V.
- **Cibo e pozioni**: dal 27/12 un pezzo può dire quanto fanno quando si mangiano o si bevono (D694). Le tabelle qui sotto sono di prima e vanno
  rifatte.
- Un numero fra parentesi quadre, come [429], è l'id di una voce che nel catalogo c'è già. Senza numero è da creare.

## 1. I mestieri

| Mestiere | C'è? | Che cosa ci si fa |
|---|---|---|
| Forgia [429] | sì | lame, punte, bordi di metallo |
| Intaglio | no | manici, aste, doghe, bilanciare un'arma |
| Cuoio e cucito | no | armature di cuoio, imbottiture, prese |
| Cucina | no | pasti, conserve |
| Alchimia | no | tonici, oli, trattamenti |

I quattro nuovi stanno nella categoria Artigianato [75], come la Forgia.

**Chi aiuta chi.** Chi è bravo in uno tira meglio nell'altro (D643): gemelle 80%, compatibili 60%, diverse 30%. Senza una riga non passa niente (D664).

| Coppia | Giudizio | Perché |
|---|---|---|
| Forgia – Intaglio | compatibili | misure, incastri, e sapere come un'arma sta in mano |
| Intaglio – Cuoio e cucito | compatibili | tagliare seguendo la vena, adattare al corpo |
| Cucina – Alchimia | compatibili | dosi, fuoco, tempi, che cosa si scioglie in che cosa |
| Forgia – Alchimia | diverse | in comune c'è solo sapere come reagisce un metallo |
| Forgia – Cuoio e cucito | diverse | in comune ci sono borchie e fibbie |
| Cuoio e cucito – Alchimia | diverse | in comune ci sono concia e tinte |
| Le altre quattro | nessuna riga | i gesti non si somigliano |

Nessuna coppia è gemella: cinque mestieri così lontani non ne hanno. Servirà per mestieri vicinissimi.

**La statistica.** I pezzi usano solo Forza, Destrezza e Intelligenza, che ogni personaggio ha dalla nascita. Con una statistica che
l'artigiano non ha, come Saggezza, il pezzo riuscirebbe ma varrebbe zero.

## 2. Materiali e oggetti di base

La scala che c'è già: un oggetto Comune vale 10 corone, uno Non comune 50, uno Raro 250 (D521). Un materiale costa meno, perché ne servono diversi.

| Materiale | Rarità | Corone | | Materiale | Rarità | Corone |
|---|---|---|---|---|---|---|
| Barra di ferro | Comune | 2 | | Olio di lino | Comune | 2 |
| Barra di acciaio | Non comune | 25 | | Cera d'api | Comune | 2 |
| Tavola di legno | Comune | 1 | | Sale | Comune | 0,5 |
| Asta di frassino | Comune | 3 | | Verdure | Comune | 0,5 |
| Cuoio conciato | Comune | 4 | | Erbe officinali | Comune | 2 |
| Filo cerato | Comune | 1 | | Fiala di vetro | Comune | 1 |

- **Carne** [272] c'è ma non ha un valore: propongo 1 corona. Senza, il costo dello stufato resta sconosciuto.
- Ci sono già e possono servire: Pelle di topo [270] 1 corona, Zanna di cinghiale [273] 5, Pelle di lupo [271] 8.
- **Un materiale qui è solo un costo.** Segreti, leghe e pregi sono aperti in [STUDIO_MATERIALI.md](STUDIO_MATERIALI.md) e non li tocco. Di conseguenza
  oggi l'acciaio non rende una lama migliore del ferro: serve solo a dare a un'opera Rara un costo da Rara.

| Oggetto di base | C'è? | Com'è |
|---|---|---|
| Spada di Ferro [225] | sì | danno 20, chiede Forza 15 |
| Scudo di Legno [227] | sì | blocco 20% |
| Armatura di Cuoio Morbido [232] | sì | +10 evasione |
| Armatura di Cuoio Rinforzato [226] | sì | +5 difesa |
| Lancia di frassino | no | Comune, a due mani, danno 20, chiede Forza 10, durabilità 60 |
| Stufato | no | cibo, 2 corone a porzione, durabilità 20 |
| Tonico | no | pozione, Comune, durabilità 20 |

I quattro oggetti che ci sono già non hanno rarità, valore né durabilità. Propongo **Comune e durabilità 60**, che è la partenza di A22.
Stufato e Tonico hanno anche bisogno di un'abilità d'uso («mangiare», «bere»), da scrivere.

## 3. I pezzi

«Secondo la potenza» vuol dire che il numero lo calcola il programma da grado, statistica e qualità. Fo = Forza, De = Destrezza, In = Intelligenza.

| | Pezzo | Mestiere, statistica | Aiuta | Che cosa cambia | Materiali |
|---|---|---|---|---|---|
| 1 | Lama ben battuta | Forgia, Fo | | danno, secondo la potenza | 2 barre di ferro |
| 2 | Affilata | Forgia, De | | dà «Filo fine» | |
| 3 | Lama più leggera | Forgia, De | | chiede Forza 240 | 1 barra di acciaio |
| 4 | Lama robusta | Forgia, Fo | | durabilità, secondo la potenza | 1 barra di ferro |
| 5 | Punta stretta | Forgia, De | | danno, secondo la potenza | 1 barra di ferro |
| 6 | Bordo di ferro | Forgia, Fo | Intaglio | dà «Bordo che para» | 1 barra di ferro |
| 7 | Bilanciamento migliore | Intaglio, De | Forgia | dà «Arma bilanciata» | 1 asta di frassino |
| 8 | Asta più lunga | Intaglio, De | | dà «Portata lunga» | 1 asta di frassino |
| 9 | Doghe incrociate | Intaglio, Fo | | durabilità, secondo la potenza | 3 tavole di legno |
| 10 | Elsa lucidata | Intaglio, De | | **niente**: è solo bella | 1 cera d'api |
| 11 | Presa fasciata | Cuoio e cucito, De | Intaglio | Forza +2, fisso | 1 cuoio conciato |
| 12 | Taglio su misura | Cuoio e cucito, De | | Destrezza, secondo la potenza | 1 cuoio conciato |
| 13 | Cucitura doppia | Cuoio e cucito, De | | durabilità, secondo la potenza | 3 fili cerati |
| 14 | Cuoio bollito | Cuoio e cucito, In | | dà «Cuoio che regge» | 2 cuoi conciati |
| 15 | Cotto piano | Cucina, In | | **niente**, per ora (domanda 1) | |
| 16 | Tenuto sotto sale | Cucina, In | | durabilità, secondo la potenza | 2 sale |
| 17 | Filtrato due volte | Alchimia, In | Cucina | **niente**, per ora (domanda 1) | |
| 18 | Tappo sigillato a cera | Alchimia, De | | durabilità, secondo la potenza | 1 cera d'api |
| 19 | Trattata contro la ruggine | Alchimia, In | Forgia | durabilità, secondo la potenza | 2 oli di lino |
| 20 | Passata di cera | Alchimia, In | Cuoio e cucito | dà «Non passa l'acqua» | 1 cera d'api |

Per la spada Rara serve una seconda versione del pezzo 1, **«Lama ben battuta, in acciaio»**: uguale, con 2 barre di acciaio.

**Le passive che i pezzi danno**, tutte nuove, attive mentre l'oggetto è indossato:

| Passiva | Che cosa fa | | Passiva | Che cosa fa |
|---|---|---|---|---|
| Filo fine | +3 al critico | | Bordo che para | +5 al blocco dello scudo |
| Arma bilanciata | +5 alla precisione | | Cuoio che regge | +3 alla difesa dell'armatura |
| Portata lunga | +3 all'iniziativa | | Non passa l'acqua | +5 alla resistenza agli elementi |

**Da sapere leggendo i pezzi:**
- **Un pezzo senza effetto** si tira e consuma materiali come gli altri, ma non occupa posto e non compare fra le promesse dell'opera, salvo che
  prenda un difetto.
- **La durabilità oggi è solo un numero**: l'usura (D660, D661) non è ancora nel programma. Sei pezzi su venti si sentiranno solo dopo.
- **Due pezzi sullo stesso numero non si sommano**: conta il più alto. Mai Lama ben battuta e Punta stretta insieme.

## 4. I progetti

| Progetto | Ambizione | Base | Pezzi | Per chi: chiede | Ne escono | Materiali della base |
|---|---|---|---|---|---|---|
| Spada da bottega | Comune | Spada di Ferro | 1 | Forza 15 | 1 | 1 ferro, 1 tavola |
| Stufato per la compagnia | Comune | Stufato | 15, 16 | nessuno | 6 | 2 carne, 4 verdure |
| Tonico da viaggio | Comune | Tonico | 17, 18 | nessuno | 3 | 3 erbe, 3 fiale |
| Lancia da guardia | Non comune | Lancia di frassino | 5, 8 | Forza 60, Destrezza 70 (livello 18) | 1 | 1 asta, 1 ferro |
| Scudo da guardia | Non comune | Scudo di Legno | 6, 9 | Forza 120 (livello 22) | 1 | 4 tavole, 1 cuoio |
| Farsetto su misura | Non comune | Armatura di Cuoio Morbido | 12, 13 | Destrezza 120 (livello 22) | 1 | 3 cuoi |
| **Rifare il filo a una spada** (rielabora) | Non comune | una spada che si ha già | 2, 19 | quelli che ha già | 1 | nessuno |
| Spada da veterano | Raro | Spada di Ferro | 1 in acciaio, 3, 7 | Forza 300, che il pezzo 3 porta a 240 (livello 58) | 1 | 1 acciaio, 1 asta |
| Corazza da marcia | Raro | Armatura di Cuoio Rinforzato | 13, 14 | Vitalità 280 (livello 54) | 1 | 6 cuoi, 2 acciaio |

### Quanto è difficile

**Come si leggono.** «Un passaggio» è la possibilità di un tiro solo. «Tutto riesce» è la possibilità che **ogni** pezzo arrivi a qualità Base (3 punti) al primo
tentativo, insistendo dopo gli avvisi. «Senza avvisi» è la stessa cosa senza mai scendere sotto zero, quindi senza difetti.

| Progetto | Difficoltà | Grado I: un passaggio | Tutto riesce | Senza avvisi | Grado V: un passaggio | Tutto riesce | Senza avvisi | Giorni, grado V |
|---|---|---|---|---|---|---|---|---|
| Spada da bottega | 50 | 58% | 72% | 44% | 100% | 100% | 100% | 0,2 |
| Stufato | 50 | 58% | 52% | 19% | 100% | 100% | 100% | 0,3 |
| Tonico | 50 | 58–63% | 60% | 23% | 100% | 100% | 100% | 0,3 |
| Lancia da guardia | 76 | 23% | 0% | 0% | 100% | 100% | 100% | 0,9 |
| Scudo da guardia | 73 | 28–32% | 0% | 0% | 100% | 100% | 100% | 0,8 |
| Farsetto su misura | 73 | 28% | 0% | 0% | 100% | 100% | 100% | 0,9 |
| Rifare il filo | 90 | 4–8% | 0% | 0% | 77–99% | 98% | 73% | 1,4 |
| Spada da veterano | 98 | 0% | 0% | 0% | 61–81% | 72% | 19% | 7,2 |
| Corazza da marcia | 93 | 0% | 0% | 0% | 70% | 90% | 40% | 4,3 |

**Il primo grado che ci riesce** almeno una volta su due, e almeno 85 su 100, al primo tentativo: Comuni I e II · lancia III e IV · scudo e farsetto III e III ·
rifare il filo IV e V · spada da veterano V e VI · corazza V e V.

### Che cosa ne esce, a qualità Base

Il limite è quanta potenza accoglie l'opera intera (D667): meno di 50 per una Comune, 250 per una Non comune, 1.250 per una Rara.

| Progetto | Chi | Potenza / limite | Danno | Durabilità | Il resto | Rarità |
|---|---|---|---|---|---|---|
| Spada da bottega | I | 40 / 50 | 27 | non definita | | Comune |
| | V | 500 / 50, ridotta a 49 | 30 | non definita | | Comune |
| Stufato | I | 40 / 50 | | 109 | | Comune |
| | V | 500 / 50, ridotta a 49 | | 119 | | Comune |
| Tonico | I | 40 / 50 | | 109 | | Comune |
| | V | 500 / 50, ridotta a 49 | | 119 | | Comune |
| Lancia da guardia | I | 80 / 250 | 27 | 60 | +3 iniziativa | Non comune |
| | V | 1.000 / 250, ridotta a 249 | 59 | 60 | +3 iniziativa | Non comune |
| Scudo da guardia | I | 88 / 250 | | 109 | blocco 20 + 5 | Non comune |
| | V | 1.100 / 250, ridotta a 249 | | 235 | blocco 20 + 5 | Non comune |
| Farsetto su misura | I | 80 / 250 | | 109 | Destrezza +4,5 | Non comune |
| | V | 1.000 / 250, ridotta a 249 | | 178 | Destrezza +7,4 | Non comune |
| Rifare il filo | I | 88 / 250 | 20, come prima | 118 | +3 critico | Non comune |
| | V | 1.100 / 250, ridotta a 249 | 20, come prima | 235 | +3 critico | Non comune |
| Spada da veterano | V | 1.100 / 1.250 | 81 | non definita | +5 precisione, chiede Forza 240 | Raro |
| Corazza da marcia | V | 1.000 / 1.250 | | 323 | difesa 5 + 3 | Raro |

- Dove un grado I ha 0%, la riga dice che cosa uscirebbe **se** ci riuscisse. I due Rari un grado I non li può fare.
- **Costo dei materiali contro valore dell'opera**, in corone: spada da bottega 7 e 10 · stufato 5 e 12 · tonico 11 e 30 · lancia 10 e 50 · scudo 13 e 50 ·
  farsetto 19 e 50 · spada da veterano 106 e 250 · corazza 85 e 250. Rifare il filo costa 4, più la spada. Tentativi persi esclusi.

### Che cosa ho segnalato e corretto

| Problema | Che cosa ho fatto |
|---|---|
| **Impossibile**: una spada Rara che chiunque può impugnare ha difficoltà 130, e un grado V non ci riesce mai (serve il IX) | ora chiede Forza 300: difficoltà 98 |
| **Oltre il limite**: la corazza Rara con tre pezzi pieni arriva a 1.600 su 1.250 | ne restano due, senza la Passata di cera: 1.000 |
| **Sprecato**: Lama ben battuta e Punta stretta insieme danno 44 di danno a un grado V, contro 60 di un pezzo solo | mai due pezzi di danno nello stesso progetto |
| **Costo troppo basso**: la corazza Rara costava 39 corone | due barre di acciaio nella base |
| **Troppo facile per un grado V**: ogni Comune e quasi ogni Non comune | non corretto. Il limite gli toglie quasi tutta la potenza, quindi gli conviene puntare più in alto |
| **Quasi inutile**: con Forza 20 un grado I fa una Spada da bottega da 20 danni, quanti ne ha già la base | non corretto: con Forza 40 sono 27 |

## 5. I difetti

Un difetto toglie già un gradino di qualità e uno di rarità (D687). In più dà una di queste passive, tutte scrivibili con i modificatori che ci sono.

| Difetto | Va bene per una promessa di… | Che cosa fa |
|---|---|---|
| Filo che si sbecca | taglio, filo, punta | −3 al critico |
| Sbilanciata in punta | bilanciamento | −5 alla precisione |
| Troppo pesante in mano | lama battuta, robusta | −3 all'iniziativa |
| Manico che balla | aste, prese | −10% al danno fisico |
| Doghe che non chiudono | scudi | −5 al blocco dello scudo |
| Sottile in un punto | piastre, protezione | −2 alla difesa dell'armatura |
| Cuciture che tirano | taglio, cuciture | −3 all'evasione |
| Rigido alle giunture | cuoio bollito, imbottiture | −10 alla velocità |
| Beve l'acqua | trattamenti, cera | −5 alla resistenza agli elementi |
| Scricchiola | legno e cuoio in genere | −3 alla furtività |
| Odore che si sente da lontano | cibo, tonici, cera | −5 alla furtività, finché lo si porta con sé |

- Agiscono su **chi porta l'oggetto**, non solo sull'oggetto: con due armi, il filo sbeccato di una abbassa il critico anche dell'altra.
- **Non si possono scrivere oggi**: «sa di bruciato» (cura meno quando lo si mangia), «si consuma il doppio» (manca l'usura), «chiede più Forza» (un difetto
  non cambia un requisito), «si guasta domani» (il cibo non scade).

## 6. Come sono stati fatti i conti

- Ogni contenuto è stato creato davvero in un **database temporaneo** a partire dal catalogo di partenza, e ogni lavoro portato fino all'opera con le funzioni del
  programma. Il programma ha accettato tutti i contenuti, e ogni passiva e difetto ha cambiato il suo numero sulla scheda.
- **Artigiani**: grado I con 40, e grado V con 100, nella statistica che il pezzo usa. Sono i valori di «Chi impara» e «Chi lavora» della prova
  [A016](../artefatti/A016_prova_su_carta_crafting.html), che però è un grado IV. Lo stesso grado in ogni mestiere, quindi anche in quello che aiuta.
- **Formule**: A1–A4 (tiro e punti), A6 (qualità), A7–A8, A10–A11 (potenza, danno, punti, rarità), A20–A21 (requisito e difficoltà), A22 (durabilità), A26 (giorni,
  con 6 di fatica al giorno per il grado I e 8 per il V). Regole `lavoro_*` ai valori di partenza.
- **Le possibilità** sono calcolate sul dado intero, non simulate, senza stanchezza e senza lo sconto dei tentativi persi.
- **Oltre il limite** ho tolto potenza prima ai pezzi che danno un'abilità, poi agli altri in parti uguali. È una mia scelta: al tavolo decide chi crea (D667).

## 7. Domande per l'autore

1. ~~Un pezzo può cambiare che cosa succede quando si mangia o si beve?~~ **Risposta (27/12)**: sì, la bravura conta (D694), e il programma lo fa. I pezzi 15 e 17 vanno
   rifatti con «quanto fa quando lo si usa». Com'era la domanda: un pezzo può dare solo le cinque cose di D684. Se a uno stufato si dà Vitalità, la
   dà a chi lo **tiene nello zaino**, non a chi lo mangia. Servirebbe una sesta voce, «quanto fa quando lo si usa», e questo cambia D684.
   *Ipotesi: per ora l'effetto lo dice la base, uguale per tutti, e i pezzi di cucina e alchimia sono sapore e conservazione.*
2. **Quanto pesa un pezzo che dà un'abilità?** Oggi pesa quanto è bravo chi lo fa, ma l'abilità resta la stessa: un grado V può ridurlo quasi a zero, tenersi il
   +5 intero e dare il posto al danno. A11 dice invece che il peso di un'abilità lo decide chi approva.
   *Ipotesi: lascio com'è oggi, e i numeri qui sopra usano questa scorciatoia.*
3. **«Lama più leggera» deve valere per ogni spada?** Oggi un pezzo scrive il requisito finale, «Forza 240», quindi serve solo a spade di quella taglia. Per dire
   «un quinto in meno» manca un pezzo.
   *Ipotesi: una versione del pezzo per ogni taglia.*
4. ~~Bastano questi cinque mestieri?~~ **Risposta (26/12)**: non c'è un elenco. Un mestiere nasce con il progetto che lo usa (D692); questi cinque sono solo esempi.
   Restano da confermare i giudizi sulle coppie.
5. **Due pezzi che alzano lo stesso danno o la stessa durabilità devono sommarsi?** Oggi conta il più alto, e l'altro occupa posto per niente. I punti a una
   statistica si sommano già.
   *Ipotesi: resta così, e il Master non li mette insieme.*
