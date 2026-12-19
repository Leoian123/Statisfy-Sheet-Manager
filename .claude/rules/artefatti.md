---
paths:
  - "docs/artefatti/**"
---

# Artefatti

Un artefatto **mostra, non decide**: una mappa, uno schema, un prototipo, una pagina pubblicata. Le regole per
scriverne uno:
- **Dove.** Sta in `docs/artefatti/`, con una riga nel registro `docs/artefatti/ARTEFATTI.md` (colonne: ID, data,
  tema, tipo, revisione, decisioni, stato, file). Un artefatto esterno, per esempio una pagina pubblicata, entra nel
  registro come link.
- **Numero.** L'ID è `Axxx`, assegnato in ordine di data.
- **Intestazione.** In testa al file c'è un commento HTML (in un file svg, un commento XML):
  ```
  <!-- ARTEFATTO
  id: A001
  tipo: stato # stato | soluzione | confronto
  stato: attuale # attuale | proposta | accettato → Dxxx | realizzato | superato da Axxx
  data: AAAA-MM-GG
  ramo: …
  revisione_schema: …
  coppia: — # per una «soluzione»: lo «stato» che risolve
  decisioni: [Dxxx, …]
  lato: tecnica # game design | tecnica | entrambi
  -->
  ```
- **Valori mancanti.** Se data, ramo o revisione non si ricavano, scrivi «sconosciuta».
- **Il contenuto non si modifica.** Un artefatto esistente non si riscrive: se le cose cambiano, se ne fa uno nuovo
  e il vecchio diventa «superato da».
- **Accettato.** Una proposta accettata cambia stato in «accettato → Dxxx», e la decisione sta nel suo file.
