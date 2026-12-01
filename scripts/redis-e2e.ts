import { redis } from "../src/lib/redis";

async function main() {
  const key = "studex:test:e2e";
  console.log("set:", await redis.set(key, "hello-neon-and-upstash", { ex: 86400 }));
  console.log("ttl:", await redis.ttl(key));
  console.log("get:", await redis.get(key));
  console.log("del:", await redis.del(key));
  console.log("get-after-del:", await redis.get(key));
}
main().then(() => process.exit(0));
