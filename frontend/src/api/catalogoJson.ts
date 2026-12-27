// D355: import ed export JSON del catalogo (solo Master). L'export è un file da scaricare; l'import manda il file
// (multipart: il limite è 6 MB) e riceve il rapporto: la prova a secco non scrive, `applica` scrive tutto in una
// transazione sola solo se nessuna voce ha errori.
import { ApiError, getToken, request } from "./client";

export type Esito = "crea" | "aggiorna" | "invariata" | "salta" | "errore";
export type Modo = "aggiorna" | "salta";

export interface RigaVoce {
  tipo: string | null; sottotipo?: string; nome: string | null; esito: Esito;
  /** i campi cambiati («descrizione», «dati.polarita», «righe.concessione») */
  cambia: string[];
  errori: string[];
}
export interface Mancante { tipo: string; sottotipo?: string; nome: string; da: string }
export interface RigaRegola { chiave: string; esito: "crea" | "aggiorna" | "invariata" | "salta"; da: number | null; a: number }
/** B5: una rarità, una derivata o una tabella di nomi che il DB ha e il file no (l'import non la toglie). */
export interface SoloNelDb { chiave: string; nome?: string | null }
export interface Rapporto {
  applicato: boolean; modo: Modo;
  contatori: Record<Esito, number> & { abbozzi: number; non_trovate: number; regole: number; combinazioni: number; errori: number; solo_nel_db?: number };
  voci: RigaVoce[];
  /** le voci indicate che non c'erano: nascono abbozzi (D6) */
  abbozzi: Mancante[];
  /** quelle che non possono nascere (un'organizzazione) */
  non_trovate: Mancante[];
  regole: RigaRegola[];
  /** B5: per sezione del file («rarita», «derivate», «tabelle»), ciò che c'è solo nel DB; solo le sezioni che il file porta */
  solo_nel_db?: Record<string, SoloNelDb[]>;
  errori: string[];
}

/** Il file dell'export, così com'è (lo si scarica senza leggerlo). */
export type FileCatalogo = Record<string, unknown>;

function importa(file: File, modo: Modo, applica: boolean): Promise<Rapporto> {
  const form = new FormData();
  form.append("file", file);
  form.append("modo", modo);
  return manda("/api/catalogo/import", form, applica);
}

/** Gli esempi del crafting che il gioco non ha: niente file, li conosce il server. Ciò che c'è resta com'è. */
const esempiLavoro = (applica: boolean) => manda("/api/catalogo/esempi-lavoro", new FormData(), applica);

async function manda(rotta: string, form: FormData, applica: boolean): Promise<Rapporto> {
  form.append("applica", applica ? "true" : "false");
  const token = getToken();
  let res: Response;
  try {
    res = await fetch(rotta, { method: "POST", body: form, headers: token ? { Authorization: `Bearer ${token}` } : {} });
  } catch {
    throw new ApiError(0, "Server non raggiungibile. Controlla che il backend sia avviato.");
  }
  let data: unknown = null;
  try { data = await res.json(); } catch { data = null; }
  if (!res.ok) {
    const d = data && typeof data === "object" && "detail" in data ? (data as { detail: unknown }).detail : null;
    throw new ApiError(res.status, typeof d === "string" && d ? d : `Import non riuscito (errore ${res.status}).`);
  }
  return data as Rapporto;
}

export const catalogoJsonApi = {
  esporta: () => request<FileCatalogo>("GET", "/catalogo/export"),
  importa,
  esempiLavoro,
};
