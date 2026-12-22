# Registro degli artefatti

Un artefatto **mostra, non decide**: una mappa, uno schema, un prototipo, una pagina che fotografa lo stato del
progetto o propone una soluzione. Ciò che vale lo dicono [DECISIONI_GAME_DESIGN.md](../migrazione/DECISIONI_GAME_DESIGN.md)
e [DECISIONI_TECNICHE.md](../migrazione/DECISIONI_TECNICHE.md); le regole per scriverne uno sono nel `CLAUDE.md`
(«Artefatti»).

- **Tipo**: `stato` (com'è adesso), `soluzione` (come potrebbe essere, in coppia con uno `stato`), `confronto`.
- **Stato**: `attuale`, `proposta`, `accettato → Dxxx`, `realizzato`, `superato da Axxx`.
- Gli artefatti esterni (pagine pubblicate) stanno qui come link; quelli nel repository portano l'intestazione
  `<!-- ARTEFATTO … -->` in testa al file.

| ID | Data | Tema | Tipo | Revisione | Decisioni | Stato | File |
|---|---|---|---|---|---|---|---|
| A001 | 2026-12-09 | Mappa delle strutture dati: ridondanze e conversioni con perdita | stato | 0116 | D1, D6, D26, D59, D112, D119, D224, D263, D354, D412, D414, D467 | attuale | [A001_mappa_strutture_dati.md](A001_mappa_strutture_dati.md) |
| A002 | 2026-11-20 | Prototipo dell'interfaccia (mockup HTML/JS, riferimento del porting) | soluzione | sconosciuta | sconosciute | realizzato | [mockup/](../../mockup/index.html) (resta dov'è: lo avviano `.claude/launch.json` e lo citano il codice e `docs/API.md`) |
| A003 | 2026-11-20 | Pubblicazione del mockup («STATISFY Sheet Manager») | soluzione | sconosciuta | sconosciute | realizzato | [claude.ai](https://claude.ai/artifact/UZkfh38e37E37ytCxfiRFc) (esterno) |
| A004 | 2026-12-08 | «Mappa di STATISFY»: schema del funzionamento e stato dei sistemi | stato | sconosciuta | sconosciute | superato da A001 | [claude.ai](https://claude.ai/artifact/VQad7m6TxhRMQM5RUKg34i) (esterno, pubblico) |
| A005 | 2026-12-14 | Istantanee del tempo asincrono: fattibilità, impatto sul codice, tensioni | soluzione | 0137 | D261, D263, D270, D388, D468, D469, D470, D473, D540, D541, D542 | accettato → D561 | [A005_istantanee_fattibilita.html](A005_istantanee_fattibilita.html); [claude.ai](https://claude.ai/artifact/JCrXpQYDeb1zEk2mZKSyN7) (esterno, privato) |
| A006 | 2026-12-17 | Pagina dello scontro: comandi fermi, niente riquadri sovrapposti (oggi e proposta) | confronto | 0136 | D501, D503 | realizzato (scelta tecnica 5833) | [A006_scontro_zone_fisse/](A006_scontro_zone_fisse/README.md); [claude.ai](https://claude.ai/artifact/6cUPLw1DEeVUmWTJfbDeny) (esterno, privato) |
| A007 | 2026-12-21 | Le 34 scelte da confermare di D588-T, D589-T e D591-T: impatto e costo, grafo, che cosa toccano | confronto | 0148 | D587, D588, D589, D590, D591, D592, D593 | accettato → D588-T, D589-T, D591-T (21/12) | [A007_scelte_da_confermare.html](A007_scelte_da_confermare.html); [claude.ai](https://claude.ai/artifact/6qv1HNB4cLKp7k4B2dxU8o) (esterno, privato) |
| A008 | 2026-12-21 | Motore economico: lo scambio come gesto unico, il prezzo con il suo perché, registro, impegni, casse; mockup e decisioni da prendere | soluzione | 0148 | D10, D13, D17, D30, D112, D119, D161, D162, D224, D263, D299, D311, D323, D395, D500, D522, D540, D553, D566, D592 | superato da A009 | [studio-economia-schema.html](../migrazione/studio-economia-schema.html) (accanto a [STUDIO_DENARO.md](../migrazione/STUDIO_DENARO.md), come chiesto dall'autore) |
| A009 | 2026-12-21 | Motore economico, seconda versione: come A008, più il registro con valore e costo di carico e le passive che scalano con monete, scambi e guadagno (classe Mercante con i pezzi); decisioni 15–18 | soluzione | 0148 | D10, D13, D17, D30, D43, D112, D119, D121, D161, D162, D224, D263, D299, D311, D323, D395, D500, D522, D540, D553, D566, D592 | superato da A010 | [A009_economia_schema.html](A009_economia_schema.html) |
| A010 | 2026-12-21 | Motore economico, terza versione: lo stesso disegno costruito con i pezzi che ci sono (inneschi per paghe e debiti, la sede come portatore per la cassa, statistiche emergenti con flag per scarto e guadagno, misura «Prezzi»); le decisioni scendono da 18 a 4 | soluzione | 0148 | D6, D10, D13, D16, D17, D30, D43, D112, D119, D162, D193, D224, D263, D295, D299, D302, D306, D323, D358, D395, D500, D522, D540, D566 | superato da A011 | [A010_economia_schema.html](A010_economia_schema.html) |
| A011 | 2026-12-21 | Motore economico, quarta versione: A010 corretto dopo tre revisioni avversarie (29 rilievi); scarto con un minimo, prezzo con pavimento, registro con scambio eseguito, cassa del tesoriere, guadagno come lettura, passive del mercante come status; il mercato che si aggiorna da solo in tre strati (giro del luogo, produce e cerca, legami con le distanze) | soluzione | 0148 | D6, D10, D13, D14, D17, D26, D30, D112, D113, D119, D121, D162, D224, D263, D269, D295, D299, D306, D358, D385, D395, D457, D500, D510, D561, D562, D566, D605–D613 | accettato → D605–D613, D605-T (21/12) | [A011_economia_schema.html](A011_economia_schema.html) |
