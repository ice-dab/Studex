import { Redis } from "@upstash/redis";

// ponytail: single REST client; only used server-side (API routes / server components).
export const redis = Redis.fromEnv();

export const SEARCH_TTL_SECONDS = 86400; // 24h

export async function cachedSearch<T>(
  query: string,
  fetcher: () => Promise<T>,
): Promise<{ data: T; cache: "hit" | "miss" }> {
  const key = `studex:search:${query.trim().toLowerCase()}`;
  const hit = await redis.get<T>(key);
  if (hit) return { data: hit, cache: "hit" };
  const data = await fetcher();
  await redis.set(key, data, { ex: SEARCH_TTL_SECONDS });
  return { data, cache: "miss" };
}
