// Inventario (oggetti, pacchetto A: revisione 0049). Gli oggetti sono istanze di una definizione del catalogo (D163):
// qui si mostrano, in sola lettura, le copie che il personaggio porta. Le dà e le sposta il Master (Mondo → Catalogo →
// Oggetti). Manichino, indossare e togliere tornano con i pacchetti B e C.
import type { Character, IstanzaOggetto } from "../api/types";

const nf = (v: number) => (Math.round((Number(v) || 0) * 100) / 100).toLocaleString("it-IT");

function dettaglio(x: IstanzaOggetto): string {
  return [
    x.descrizione,
    x.peso != null ? `Peso ${nf(x.peso)} kg` : "",
    x.valore != null ? `Valore ${nf(x.valore)} corone` : "",
    x.durabilita != null ? `Durabilità ${x.durabilita}${x.durabilita_max != null ? ` / ${x.durabilita_max}` : ""}` : "",
    x.archiviato ? "Archiviato nel catalogo" : "",
  ].filter(Boolean).join("\n");
}

export function Inventory({ c }: { c: Character; onChange?: (c: Character) => void }) {
  const oggetti = c.oggetti ?? [];
  const peso = oggetti.reduce((s, x) => s + (x.peso ?? 0) * x.quantita, 0);
  return (
    <div>
      <p className="small muted">{oggetti.length} {oggetti.length === 1 ? "oggetto" : "oggetti"}{peso ? ` · ${nf(peso)} kg` : ""}</p>
      {oggetti.length === 0
        ? <p className="small muted">Nessun oggetto. Gli oggetti li dà il Master dal catalogo (Mondo → Catalogo → Oggetti).</p>
        : (
          <ul className="scroll-y inv-lista" style={{ listStyle: "none", margin: 0, padding: 0, maxHeight: 420 }}>
            {oggetti.map((x) => (
              <li key={x.id} className="row" title={dettaglio(x) || undefined} style={{ justifyContent: "space-between", padding: "4px 0" }}>
                <span>{x.nome}{x.indossata.length > 0 && <span className="chip ab-chip" title={x.indossata.join(", ")}>indossato</span>}</span>
                <span className="small muted">{x.quantita > 1 ? `×${x.quantita}` : ""}</span>
              </li>
            ))}
          </ul>
        )}
      <p className="hint">Indossare, usare e il manichino arrivano con i prossimi passi degli oggetti.</p>
    </div>
  );
}
