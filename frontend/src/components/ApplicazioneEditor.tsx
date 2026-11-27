/* **L'applicazione di uno status** (D4, D131) in un modulo: lo status scelto dal catalogo, la durata dei tre tipi
   (a tempo, perenne, finché l'origine lo mantiene; oppure la suggerita dello status), gli stack, l'intensità, la
   probabilità. È la stessa forma di ogni veicolo: «alla scadenza applica» la usa intera. I campi vuoti valgono come
   in ogni applicazione (uno stack, intensità 0, probabilità 100%). Nessuna regola qui: decide il server. */
import { TIPI_DURATA, UNITA, norm, type BozzaApplicazione, type TipoDurata, type Unita } from "../lib/catalogo";

interface StatusScelta { id: number; nome: string; archiviata: boolean; durata_suggerita_s?: number | null }

export function ApplicazioneEditor({ id, b, set, status, vuoto, suggerita }: {
  id: string; b: BozzaApplicazione; set: (p: Partial<BozzaApplicazione>) => void; status: StatusScelta[];
  /** il testo della scelta «nessuno status» (niente, o ciò che si eredita) */
  vuoto: string;
  /** scelto uno status, la durata a tempo ancora vuota parte dalla sua durata suggerita */
  suggerita?: (statusId: number) => Partial<BozzaApplicazione> | null;
}) {
  const scelte = status.filter((s) => !s.archiviata || s.id === b.status_id).sort((x, y) => norm(x.nome).localeCompare(norm(y.nome), "it"));
  const spento = b.status_id == null;
  return (
    <span className="ct-applica">
      <select className="input ct-applica-status" id={`${id}-s`} value={b.status_id ?? ""} aria-label="Status da applicare"
              onChange={(e) => {
                const sid = e.target.value ? Number(e.target.value) : null;
                set({ status_id: sid, ...(sid != null && b.tipo === "tempo" && !b.durata.trim() ? suggerita?.(sid) ?? {} : {}) });
              }}>
        <option value="">{vuoto}</option>
        {scelte.map((s) => <option key={s.id} value={s.id}>{s.nome}</option>)}
      </select>
      <select className="input" value={b.tipo} aria-label="Tipo di durata" disabled={spento}
              title={TIPI_DURATA.find((t) => t.key === b.tipo)?.title} onChange={(e) => set({ tipo: e.target.value as TipoDurata })}>
        {TIPI_DURATA.map((t) => <option key={t.key} value={t.key} title={t.title}>{t.label}</option>)}
      </select>
      {b.tipo === "tempo" && (
        <>
          <input className="input num" inputMode="decimal" value={b.durata} aria-label="Per quanto tempo" disabled={spento}
                 onChange={(e) => set({ durata: e.target.value })} placeholder="durata" />
          <select className="input" value={b.unita} aria-label="Unità della durata" disabled={spento}
                  onChange={(e) => set({ unita: e.target.value as Unita })}>
            {UNITA.map((u) => <option key={u} value={u}>{u}</option>)}
          </select>
        </>
      )}
      <input className="input num" inputMode="numeric" value={b.stack} aria-label="Stack" title="Stack (vuoto = 1)" placeholder="×1"
             disabled={spento} onChange={(e) => set({ stack: e.target.value })} />
      <input className="input num" inputMode="decimal" value={b.valore} aria-label="Intensità" title="Intensità (vuota = 0)"
             placeholder="int. 0" disabled={spento} onChange={(e) => set({ valore: e.target.value })} />
      <input className="input num" inputMode="decimal" value={b.probabilita} aria-label="Probabilità %" title="Probabilità in % (vuota = 100%)"
             placeholder="100%" disabled={spento} onChange={(e) => set({ probabilita: e.target.value })} />
    </span>
  );
}
