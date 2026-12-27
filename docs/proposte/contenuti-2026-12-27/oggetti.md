# Oggetti: unguento, cinturone, lampada

Proposta di contenuti (`oggetti.json`, 8 voci nuove: 3 oggetti, 3 abilità, 2 status). Nessuna modifica al programma.
Le voci del seme citate stanno in `backend/app/seme/catalogo.json`. I valori in corone non sono scritti: vengono dalla
rarità (D457, D521). Il peso non è definito (D6).

## 1. Unguento da fonditore (consumabile)

Grasso e argilla che usano ai forni delle Colline di Ambra, la regione mineraria di Valeria (`statisfy/Ambientazione.txt:34`).

| | |
|---|---|
| Rarità, valore | Comune, 10 corone; si impila |
| Uso | «Ungersi»: azione principale, su sé stessi, consuma 1 vasetto |
| Effetto | status «Unto di sugna» per 10 minuti: −20% danni da Ignis, −5 furtività |

- **Da dove vengono i numeri**: 20% a Ignis è l'esempio di D549; −5 furtività è «Odore che si sente da lontano» del seme;
  la rarità è quella del Tonico.
- **Prove** (Kelvin, livello 77): un colpo di fuoco da 500 passa da 491,4 a 391,4 danni; uno d'acqua resta 491,4. Furtività
  59,2 → 54,2. La quantità scende da 2 a 1 e a zero la copia sparisce. Un secondo vasetto riporta la durata a 600 secondi e
  non somma. Dopo 10 minuti lo status finisce e il fuoco torna a 491,4. Un altro giocatore non può usarlo.
- **Dentro uno scontro**: usarlo spende l'azione principale e un vasetto; un secondo uso nello stesso turno è rifiutato. Il colpo di
  fuoco di un PNG nemico passa da 491,4 a 391,4 danni. Dopo 3 giri restano 97 turni su 100; a scontro chiuso lo status
  resta, con i suoi 582 secondi. Con 12 secondi rimasti protegge per 2 turni, poi il colpo torna a 491,4.
- **Confronto con il Tonico** (20 HP, stesso prezzo): contro un nemico Comune di livello 1 il 20% vale 1,8 HP a colpo, cioè un
  Tonico ogni 11 colpi. A livello 77 vale 91 HP a colpo: è una percentuale e cresce con il danno, il Tonico no.
- **Cambiato dopo le prove**: niente.

## 2. Cinturone da carovana (accessorio, slot Cintura)

Cuoio largo e imbottito dei carovanieri delle Dune Cantanti, in Qadesh (`statisfy/Ambientazione.txt:61`).

| | |
|---|---|
| Rarità, valore | Non comune, 50 corone; durabilità 60 |
| Requisito | Vitalità 15 |
| Effetto | indossato, passiva «Peso sui fianchi»: +5 evasione |

- **Da dove vengono i numeri**: +5 è «Arma bilanciata» (+5 precisione, Non comune): nel tiro per colpire precisione ed evasione
  pesano uguale (D410). Il requisito a 15 è quello del Bastone di Frassino, la durabilità quella delle armature di cuoio.
- **Prove**: Kelvin 24,6 → 29,6 → 24,6 mettendolo e togliendolo; un Guerriero di livello 1 0,75 → 5,75 → 0,75. Nient'altro
  cambia sulla scheda e in borsa non dà niente. In scontro un nemico Comune di pari livello colpisce Kelvin al 45% invece del
  50%, il Guerriero al 69% invece del 74%. Con Vitalità 14 non si indossa, nemmeno se lo chiede il Master (D649). Due
  cinturoni non si sommano; con l'Armatura di Cuoio Morbido (+10) sì: 39,6.
- **Usura**: perde 4 di durabilità per ogni scontro in cui chi lo indossa è colpito, e al 15º si rompe. Rotto resta addosso ma non
  dà più il +5; tolto lo status «Rotta» torna a 60 e il +5 torna.
- **Cambiato dopo le prove**: l'effetto. Prima dava **+10% alla Stamina massima**, e funzionava (225 → 247,5 al livello 1), ma
  non serviva a niente: al livello 1 si recuperano 56 punti a turno, e l'abilità più cara del seme (Attacco Possente) ne costa
  15 ogni 3 turni.

## 3. Lampada a scatto (oggetto con cariche)

Lampada da banco di Valheim, la città delle sette torri alchemiche, con uno sportello a molla davanti al cristallo.

| | |
|---|---|
| Rarità, valore | Raro, 250 corone; durabilità 60 |
| Uso | «Lampo in faccia»: azione principale, in mischia, un nemico, con il tiro per colpire |
| Effetto | status «Abbagliato» per 12 secondi (2 turni): −20 alla precisione |
| Cariche | 3; tornano tutte 24 ore dopo il primo lampo (D96, D532) |

- **Da dove vengono i numeri**: −20 alla precisione per 2 turni è il modello 13 della Forgia (`backend/app/mech_templates.py:79`);
  la ricarica di un giorno è quella di «All In».
- **Prove**: il nemico di livello 77 colpisce Kelvin al 30% invece del 50%; dopo due giri torna a vederci. Lampi ripetuti
  rinfrescano e non sommano. Un lampo schivato spende la carica; «Annulla» la restituisce. A vuoto l'uso è rifiutato; un secondo
  prima delle 24 ore è ancora vuota, poi ha 3 cariche.
- **Usura**: perde 4 di durabilità per ogni scontro in cui la si usa, e al 15º si rompe. Rotta non si usa più, né fuori né dentro uno
  scontro, anche con le 3 cariche piene; tolto lo status «Rotta» torna a 60 e si usa di nuovo.
- **Quanto rende**, danno medio evitato in 2 turni da un lampo contro un nemico di pari livello:

  | Chi | Nemico Comune | Nemico Raro |
  |---|---|---|
  | Guerriero 1 (325 HP) | 4 | 170 |
  | Kelvin 77 (2.890 HP) | 181 | 5.090 |
  | Corax 181 (7.675 HP) | 418 | 11.817 |

  Kelvin rinuncia a un attacco da 243 danni: contro un nemico Comune conviene colpire, contro uno forte conviene abbagliare.
- **Cambiato dopo le prove**: niente nei numeri. L'azione resta principale: come azione bonus i lampi non costerebbero quasi nulla.

## Che cosa non è provato

- La riparazione al banco: nelle prove «Rotta» l'ha tolta il Master.
- Come si leggono le voci nell'interfaccia.

## Notato nel programma

- `backend/app/risposte/scontri.py:147`: il modello dichiara `istanza: int`, ma uno status messo in scontro dall'uso di un oggetto
  arriva senza istanza (vuoto). Se ne accorge solo il controllo dei test; lo script delle prove ignora questa sola riga.
- `backend/app/engine.py`, `pick_targets`: con un nemico solo in campo, un bersaglio sbagliato ricade su di lui. Il registro però
  scrive «Kelvin usa Lampada a scatto su Kelvin». Succede anche con l'Attacco base; con due nemici è rifiutato.
- La Stamina non limita nessuno (vedi il cinturone): un contenuto che dà solo Stamina oggi non serve.

## Da confermare

1. **Unguento a 10 corone**: giusto al livello 1, molto conveniente ai livelli alti contro chi usa il fuoco. Alternativa: Non
   comune (50 corone), oppure 10%.
2. **Cinturone a +5 evasione**: l'Armatura di Cuoio Morbido, Comune, ne dà 10. Se è lei a essere generosa, il +5 va bene.
3. **Lampada, −20 fissi**: pesano di più su chi ha già molta evasione (Corax: 38% → 18%). Alternativa: −20% della precisione.
