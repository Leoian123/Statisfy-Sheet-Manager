/* Il bonus scritto nell'editor di una fonte (D82): titoli, talenti, classi e razze non hanno modificatori loro. Un
   bonus è un'abilità passiva che porta il modificatore, concessa dalla fonte. Qui si scrive «+5 Forza» e, salvando,
   nascono in un solo gesto la passiva e la concessione: dopo, la passiva sta fra le concessioni e si modifica da
   Mondo → Abilità come ogni altra. Che cosa fa ai numeri lo decide solo il server. */
import type { Concessione } from "../api/titoli";
import type { Bozza, Limiti } from "../lib/modificatori";
import { bonusTesti } from "../lib/titoli";
import { ModificatoriEditor } from "./ModificatoriEditor";

/* Una passiva è sempre attiva: un valore fisso per riga; sulla potenza può scegliere un miracolo o tutti */
export const LIMITI_BONUS: Limiti = { valoreIstanza: false, potenza: "tutti" };

/** `fonte` = come si chiama chi concede, con l'articolo: «il titolo», «la classe». `concessioni` = quelle salvate. */
export function BonusEditor({ id, righe, onChange, nome, onNome, vincolata, onVincolata, concessioni, fonte, disabled }: {
  id: string; righe: Bozza[]; onChange: (r: Bozza[]) => void; nome: string; onNome: (n: string) => void;
  vincolata: boolean; onVincolata: (v: boolean) => void; concessioni: Concessione[]; fonte: string; disabled?: boolean;
}) {
  const gia = bonusTesti(concessioni);
  return (
    <div className="stack">
      {gia.length > 0 && (
        <p className="xs muted" title={gia.join("\n")}>
          Oggi: {gia.join(" · ")}. Ogni bonus è una passiva fra le concessioni qui sotto: i suoi numeri si cambiano da Mondo → Abilità.
        </p>
      )}
      <ModificatoriEditor id={id} righe={righe} onChange={onChange} limiti={LIMITI_BONUS} disabled={disabled} />
      {righe.length > 0 && (
        <div className="row">
          <input className="input" value={nome} maxLength={120} disabled={disabled} placeholder="Nome della passiva (vuoto = lo propone il programma)"
                 aria-label="Nome della passiva che porta il bonus" title="Salvando nasce un'abilità passiva con questo nome, che porta il bonus, e la concessione che la dà"
                 onChange={(e) => onNome(e.target.value)} />
          <label className="ab-check small" title={`Vincolato: vale solo finché il personaggio ha ${fonte}. Altrimenti gli viene consegnato e resta suo anche se lo perde`}>
            <input type="checkbox" checked={vincolata} disabled={disabled} onChange={(e) => onVincolata(e.target.checked)} /> vincolato
          </label>
        </div>
      )}
    </div>
  );
}
