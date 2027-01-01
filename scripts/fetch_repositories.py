"""Summarize public, owned, non-fork repositories using the GitHub CLI."""
import json
import subprocess
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUERY = """
query($login: String!, $issues: String!, $prs: String!, $endCursor: String) {
  issues: search(query: $issues, type: ISSUE, first: 1) { issueCount }
  prs: search(query: $prs, type: ISSUE, first: 1) { issueCount }
  user(login: $login) {
    repositories(first: 50, after: $endCursor, privacy: PUBLIC,
                 ownerAffiliations: [OWNER], isFork: false) {
      pageInfo { hasNextPage endCursor }
      nodes {
        stargazerCount
        languages(first: 100) {
          pageInfo { hasNextPage }
          edges { size node { name } }
        }
      }
    }
  }
}
"""


def summarize(repos):
    languages = Counter()
    for repo in repos:
        if repo["languages"]["pageInfo"]["hasNextPage"]:
            raise ValueError("Incomplete GitHub language data")
        for edge in repo["languages"]["edges"]:
            languages[edge["node"]["name"]] += edge["size"]
    if not sum(languages.values()):
        raise ValueError("Empty language data")
    return {"repositories": len(repos),
            "stars": sum(r["stargazerCount"] for r in repos),
            "bytes": dict(sorted(languages.items(), key=lambda item: (-item[1], item[0])))}


def main():
    user = json.loads((ROOT / "profile.json").read_text())["username"]
    result = subprocess.check_output([
        "gh", "api", "graphql", "--paginate", "--slurp",
        "-f", "query=" + QUERY, "-f", "login=" + user,
        "-f", f"issues=is:public is:issue author:{user}",
        "-f", f"prs=is:public is:pr author:{user}"])
    pages = json.loads(result)
    repos = [r for page in pages
             for r in page["data"]["user"]["repositories"]["nodes"]]
    summary = summarize(repos)
    for key in ("prs", "issues"):
        summary[key] = pages[0]["data"][key]["issueCount"]
    (ROOT / "data/repositories.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main()
