import { cache } from "react";

export async function fetchGitHubStars(): Promise<number | null> {
  try {
    const response = await fetch("https://api.github.com/repos/ZhiweiChen-coder/OpenAshare", {
      headers: { Accept: "application/vnd.github+json", "User-Agent": "OpenAshare-Web" },
      next: { revalidate: 3600 },
      signal: AbortSignal.timeout(2500),
    });
    if (!response.ok) return null;
    const data: unknown = await response.json();
    const count = (data && typeof data === "object" && "stargazers_count" in data) ? data.stargazers_count : null;
    return typeof count === "number" && Number.isSafeInteger(count) && count >= 0 ? count : null;
  } catch {
    return null;
  }
}

export const getGitHubStars = cache(fetchGitHubStars);
