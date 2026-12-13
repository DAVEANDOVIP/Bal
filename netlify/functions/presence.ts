import { and, eq, gt, sql } from "drizzle-orm";
import { db } from "../../db/index.js";
import { presence } from "../../db/schema.js";

const headers = { "Cache-Control": "no-store" };

export default async function syncPresence(request: Request) {
  if (request.method !== "POST") {
    return new Response(null, { status: 405, headers: { ...headers, Allow: "POST" } });
  }
  if (request.headers.get("Content-Type")?.split(";")[0] !== "application/json") {
    return new Response(null, { status: 415, headers });
  }

  const state = await request.json().catch(() => null);
  const { role, x, z, yaw = 0, motion = "idle", offering, lit } = state ?? {};
  if ((role !== "davo" && role !== "mysh") ||
      !Number.isFinite(x) || x < -4 || x > 4 ||
      !Number.isFinite(z) || z < -154 || z > 10 ||
      !Number.isFinite(yaw) || yaw < -Math.PI || yaw > Math.PI ||
      !["idle", "walk", "approach", "dance", "eat", "candle"].includes(motion) ||
      (offering !== "" && offering !== "Rosas" && offering !== "Veladora") ||
      typeof lit !== "boolean") {
    return new Response(null, { status: 400, headers });
  }

  await db.insert(presence).values({ role, x, z, yaw, motion, offering, lit })
    .onConflictDoUpdate({
      target: presence.role,
      set: { x, z, yaw, motion, offering, lit, updatedAt: sql`now()` },
    });

  const [partner] = await db.select({
    role: presence.role,
    x: presence.x,
    z: presence.z,
    yaw: presence.yaw,
    motion: presence.motion,
    offering: presence.offering,
    lit: presence.lit,
  }).from(presence).where(and(
    eq(presence.role, role === "davo" ? "mysh" : "davo"),
    gt(presence.updatedAt, sql`now() - interval '15 seconds'`),
  ));

  return Response.json({ partner: partner ?? null }, { headers });
}

export const config = { path: "/api/presence" };
