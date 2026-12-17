import { fetch } from "expo/fetch";
import type { Progress, Sheet } from "./model";
const base =
  process.env.EXPO_PUBLIC_API_URL ||
  (process.env.EXPO_OS === "web"
    ? ""
    : "https://buinguyennguyenkhang03102006--seamnest.us-east.modal.run");
export class TicketError extends Error {
  constructor(
    message: string,
    public status: number,
  ) {
    super(message);
  }
}
async function request(token: string, extra: string, change?: Progress) {
  const c = new AbortController();
  const timer = setTimeout(() => c.abort(), 35000);
  try {
    const r = await fetch(base + "/api/ticket" + extra, {
      method: change ? "POST" : "GET",
      signal: c.signal,
      credentials: "omit",
      headers: {
        Authorization: "Bearer " + token,
        ...(change ? { "Content-Type": "application/json" } : {}),
      },
      body: change ? JSON.stringify(change) : undefined,
    });
    const data = await r.json().catch(() => null);
    if (!r.ok || !data)
      throw new TicketError(
        typeof data?.detail === "string"
          ? data.detail
          : "Chưa kết nối được máy chủ.",
        r.status,
      );
    return data;
  } finally {
    clearTimeout(timer);
  }
}
export const receive = (token: string): Promise<Sheet> =>
  request(token, "?plan=true");
export const update = (
  token: string,
  { revision, issue, issueAt, completed }: Progress,
): Promise<Progress> =>
  request(token, "", { revision, issue, issueAt, completed });
