# Domande in sospeso

Domande sulle **regole del gioco** emerse mentre la migrazione procedeva senza l'autore (D31). Per ognuna è scritto
cosa fa il programma adesso: finché non rispondi resta così. Le scelte di sola costruzione non stanno qui ma in
[DECISIONI.md](DECISIONI.md) («Scelte tecniche») e in [DA_RIVEDERE.md](DA_RIVEDERE.md).

## Passo 4 — Risorse e tempo

### 1. Il KI arriva da solo con la statistica KI, o lo assegna il Master?

- **Oggi (e adesso):** chi ha la statistica KI ha la barra del KI; se il Master toglie la statistica, la barra
  sparisce. Non serve nessun altro gesto.
- **Cosa dice INVENTARI §3.1:** una risorsa del catalogo «si possiede solo se è stata assegnata».
- **Cosa cambierebbe al tavolo:**
  - *resta legato alla statistica*: nulla. Un monaco nuovo ha il KI appena il Master gli dà la statistica;
  - *si assegna a mano*: dare la statistica KI non basta più, il Master deve anche dare la risorsa KI al personaggio
    (e potrebbe darla a chi la statistica non ce l'ha: il suo KI massimo sarebbe 100).
- Vale per le risorse future: per ognuna si potrà dire se segue una statistica o se si assegna.

### 2. Le rigenerazioni piccole si arrotondano a ogni scatto, o si accumulano?

- **Oggi (e adesso):** a fine turno la rigenerazione si arrotonda all'intero (KI: VIT/30 = 16,83 → 17). Lo stesso
  vale ora per il tempo fuori dagli scontri: ogni minuto intero è uno scatto arrotondato, e i secondi che avanzano
  (i 30 di «un minuto e mezzo») si perdono.
- **Cosa succede al tavolo così:**
  - un personaggio con VIT 4 ha «Regen HP 0,4 al minuto», che arrotondato fa 0: non recupera mai, nemmeno in un giorno;
  - con VIT 5 recupera 1 al minuto (0,5 si arrotonda a 1), cioè il doppio di quanto dice la formula;
  - Kelvin (VIT 186, 18,6 al minuto) in un'ora recupera 60 × 19 = 1.140 HP invece di 1.116.
- **L'alternativa:** calcolare sul tempo intero (18,6 × 60 = 1.116; VIT 4 in un'ora = 24) e arrotondare una volta
  sola alla fine. A fine turno negli scontri non cambierebbe nulla.

### 3. Quando il Master fa passare il tempo, effetti e ricariche della scheda scalano?

- **Oggi (e adesso):** gli effetti della plancia («Emorragia −3 HP a turno, 2 turni») e le ricariche contano i
  turni e scalano solo con «Fine turno». Far passare un'ora fuori combattimento non li tocca.
- **Cosa cambierebbe al tavolo:** un'ora sono 600 turni: gli effetti a turni scadrebbero tutti e quelli che danno o
  tolgono HP a ogni turno andrebbero applicati (o ignorati?) per il tempo trascorso; le ricariche in turni
  tornerebbero pronte.
- D15 lo ha già deciso per gli **status** (passo 6: le durate in secondi scalano in ogni contesto). La domanda
  riguarda ciò che resta fuori dagli status: gli effetti scritti a mano sulla plancia e le ricariche in turni.

## Passo 5 — Sfere e dei

### 1. Qual è la sfera analoga e la sfera opposta di ciascuna sfera?

- **Oggi (e adesso):** non esistono. Il programma conosce solo la compatibilità delle combinazioni (Ignis e Aqua
  «deboli» fra loro, Terra e Ventus «deboli» fra loro, Anima «pericolosa» con Vis…). Le due colonne del catalogo sono
  vuote per tutte e dieci le sfere.
- **Cosa cambia al tavolo:** nulla finché nessuna regola le usa. Servono a dire a cosa servono: per esempio resistenze
  e debolezze fra sfere opposte.
- Non le ho dedotte dalla compatibilità: «debole in combinazione» non significa per forza «opposta».

### 2. Luce, Ombra e Veleno sono tipi di danno senza sfera: cosa diventano?

- **Oggi (e adesso):** una meccanica può fare danno di tipo fisico, magico, puro, di una delle dieci sfere, oppure
  Luce, Ombra o Veleno. Resta così.
- **Cosa dice D3:** la sfera è l'unica fonte dei tipi di danno.
- **Le alternative:**
  - *restano tipi a sé*, come fisico, magico e puro: nulla cambia;
  - *diventano sfere* (o tipi di danno di sfere esistenti: per esempio Veleno di Vita): un incantesimo di quel tipo
    apparterrebbe a quella sfera;
  - *spariscono*: le abilità che li usano andrebbero corrette. Nei dati di oggi nessuna abilità salvata li usa.
- Collegata: ogni sfera ha come tipo di danno se stessa (Ignis fa danno «Ignis»), o qualcuna ne ha un altro?

### 3. «Gravità», la skill di sfera di Eric, a quale sfera appartiene?

- **Oggi (e adesso):** Eric ha una skill «Gravità» (Grado III, tipo «Sfera della magia»). Nel catalogo non c'è una
  sfera con quel nome; il campo di Vis nomina la gravità («Energia pura, scudi, proiettili, gravità…»). Il programma
  non la collega a nulla, come già le altre sue skill di sfera (D3).
- **Le alternative** (serve prima del passo 7): una sfera nuova; un ramo evoluto della skill di Vis, come «Acqua:
  Flusso» per Aqua; una skill qualsiasi, senza sfera.
- Come chiesto in D3, non l'ho indovinata.
