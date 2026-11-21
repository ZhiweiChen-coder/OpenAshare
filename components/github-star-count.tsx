import { getGitHubStars } from "@/lib/github-stars";

export async function GitHubStarCount({ className }: { className?: string }) {
  const count = await getGitHubStars();
  return count === null ? null : <span className={className}>★ {count.toLocaleString("en-US")}</span>;
}
