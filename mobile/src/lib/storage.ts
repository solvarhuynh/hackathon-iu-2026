import * as SecureStore from "expo-secure-store";
import { File, Paths } from "expo-file-system";
import type { Snapshot } from "./model";
const file = () => new File(Paths.document, "sn-sheet.json");
const key = "sn-active";
export async function restore(): Promise<Snapshot | null> {
  const f = file();
  if (!f.exists) return null;
  const data = JSON.parse(await f.text());
  if (!data.sheet.created) return { ...data, ticket: "" };
  const saved = await SecureStore.getItemAsync(key);
  if (!saved) return null;
  const auth = JSON.parse(saved);
  return auth.id === data.id ? { ...data, ticket: auth.ticket } : null;
}
export async function persist(s: Snapshot) {
  // Keep only one current layout, with its access code in the system keychain.
  const id = [s.sheet.created, s.sheet.name, s.ticket.slice(-5)].join("-");
  if (s.ticket)
    await SecureStore.setItemAsync(
      key,
      JSON.stringify({ id, ticket: s.ticket }),
    );
  else await SecureStore.deleteItemAsync(key);
  file().write(JSON.stringify({ id, sheet: s.sheet, pending: s.pending }));
}
