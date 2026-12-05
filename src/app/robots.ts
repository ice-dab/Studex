// QA-007: robots.txt via Next metadata route (app router).
import type { MetadataRoute } from "next";

export default function robots(): MetadataRoute.Robots {
  return {
    rules: { userAgent: "*", allow: "/", disallow: ["/dashboard", "/workspace", "/settings", "/history", "/drafts", "/onboarding"] },
    sitemap: "https://situdex.space/sitemap.xml",
  };
}
