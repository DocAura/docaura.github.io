// GET /api/totals : public, anonymous lifetime counts shown on docaura.online
// (visits, pages viewed, files downloaded). No visitor details are ever returned.
import type { Config } from "@netlify/functions";
import { getStore } from "@netlify/blobs";
import { istDay, parseKey } from "./lib.mjs";

const ORIGINS = new Set(["https://docaura.online", "https://www.docaura.online", "https://docaura.github.io"]);
const FRESH_MS = 5 * 60 * 1000; // recompute at most every 5 minutes

type Sum = { visits: number; views: number; downloads: number };

async function summariseDay(store: any, day: string): Promise<Sum> {
  const vids = new Set<string>();
  let views = 0, downloads = 0;
  for await (const page of store.list({ prefix: day + "/", paginate: true })) {
    for (const b of page.blobs) {
      const e = parseKey(b.key);
      if (e.ev === "pageview") { views++; vids.add(e.vid); }
      else if (e.ev === "download") downloads++;
    }
  }
  return { visits: vids.size, views, downloads };
}

async function compute(): Promise<Sum & { since: string }> {
  const events = getStore("events");
  const cache = getStore("totals");
  const today = istDay(Date.now());
  const days: string[] = [];
  for await (const page of events.list({ directories: true, paginate: true })) {
    for (const d of page.directories) days.push(d.replace(/\/$/, ""));
  }
  days.sort();
  const total: Sum = { visits: 0, views: 0, downloads: 0 };
  for (const day of days) {
    let s: Sum | null = null;
    if (day < today) s = (await cache.get("day/" + day, { type: "json" })) as Sum | null; // finished days never change
    if (!s) {
      s = await summariseDay(events, day);
      if (day < today) await cache.setJSON("day/" + day, s);
    }
    total.visits += s.visits; total.views += s.views; total.downloads += s.downloads;
  }
  return { ...total, since: days[0] || today };
}

export default async (req: Request) => {
  const origin = req.headers.get("origin") || "";
  const cors: Record<string, string> = { "cache-control": "public, max-age=300", vary: "origin" };
  if (ORIGINS.has(origin)) cors["access-control-allow-origin"] = origin;
  const cache = getStore("totals");
  let latest: any = await cache.get("latest", { type: "json" });
  if (!latest || Date.now() - latest.at > FRESH_MS) {
    try {
      latest = { ...(await compute()), at: Date.now() };
      await cache.setJSON("latest", latest);
    } catch (e) {
      if (!latest) return Response.json({ error: "unavailable" }, { status: 503, headers: cors });
    }
  }
  const { visits, views, downloads, since, at } = latest;
  return Response.json({ visits, views, downloads, since, updated: at }, { headers: cors });
};

export const config: Config = { path: "/api/totals", method: ["GET"], rateLimit: { windowLimit: 30, windowSize: 60, aggregateBy: ["ip", "domain"] } };
