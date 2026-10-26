import os
import requests

h = {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
     "Accept": "application/vnd.github+json"}
r = requests.get("https://api.github.com/search/repositories",
                 params={"q": "license:mit stars:>50", "per_page": 3},
                 headers=h, timeout=30)
print(r.status_code, r.headers.get("X-RateLimit-Remaining"),
      [x["full_name"] for x in r.json().get("items", [])])
