import { getSkills } from "@/lib/skills";
import { siteUrl } from "@/lib/agents";

export const dynamic = "force-static";

export default function sitemap() {
  const skills = getSkills();
  const now = new Date("2026-12-03T00:00:00Z");

  const staticRoutes = [
    { url: `${siteUrl}/`, lastModified: now, changeFrequency: "weekly", priority: 1.0 },
    { url: `${siteUrl}/skills/`, lastModified: now, changeFrequency: "weekly", priority: 0.9 },
    { url: `${siteUrl}/install/`, lastModified: now, changeFrequency: "weekly", priority: 0.8 },
    { url: `${siteUrl}/docs/`, lastModified: now, changeFrequency: "weekly", priority: 0.8 },
    { url: `${siteUrl}/motion/`, lastModified: now, changeFrequency: "monthly", priority: 0.6 }
  ];

  const skillRoutes = skills.map((skill) => {
    const parsed = skill.updatedAt ? new Date(skill.updatedAt) : null;
    const lastModified = parsed && !Number.isNaN(parsed.getTime()) ? parsed : now;
    return {
      url: `${siteUrl}/skills/${skill.name}/`,
      lastModified,
      changeFrequency: "weekly",
      priority: 0.8
    };
  });

  return [...staticRoutes, ...skillRoutes];
}
