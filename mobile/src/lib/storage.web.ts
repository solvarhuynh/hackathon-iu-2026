import type { Snapshot } from "./model";
const key = "sn-current";
export async function restore(): Promise<Snapshot | null> {
  return JSON.parse(sessionStorage.getItem(key) || "null");
}
export async function persist(s: Snapshot) {
  sessionStorage.setItem(key, JSON.stringify(s));
}
