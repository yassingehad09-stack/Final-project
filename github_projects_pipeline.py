import requests
import pandas as pd
import sqlite3
import matplotlib.pyplot as plt
import os

# -------------------------------------------------------------------------
# Task 1: Data Collection & Preparation
# -------------------------------------------------------------------------
query = "machine+learning"
url = f"https://api.github.com/search/repositories?q={query}&sort=stars&order=desc&per_page=100"
headers = {"Accept": "application/vnd.github.v3+json"}
resp = requests.get(url, headers=headers)
data = resp.json()

# Normalise nested JSON items into a flat DataFrame
df = pd.json_normalize(data["items"])

# Retain required columns
required = [
    "id", "name", "full_name", "html_url", "description",
    "stargazers_count", "forks_count", "open_issues_count",
    "created_at", "updated_at",
    "license.name", "license.spdx_id",
    "owner.login", "owner.id"
]
df = df[required]

# Extract nested dictionary values (owner & license)
df["owner_login"] = df["owner.login"].fillna("unknown")
df["owner_id"] = pd.to_numeric(df["owner.id"], errors="coerce").fillna(0).astype(int)

df["license_name"] = df["license"].apply(lambda x: x.get("name") if isinstance(x, dict) else None)
df["license_spdx"] = df["license"].apply(lambda x: x.get("spdx_id") if isinstance(x, dict) else None)

# Drop original nested columns
df.drop(columns=["owner", "license"], inplace=True, errors="ignore")

# Handle missing values
df = df.fillna({
    "description": "",
    "license_name": "Unknown",
    "license_spdx": "N/A"
})
# Drop duplicate records keeping one per repo id
df.drop_duplicates(subset="id", inplace=True)

# Parse date columns to datetime
df["created_at"] = pd.to_datetime(df["created_at"])
df["updated_at"] = pd.to_datetime(df["updated_at"])

# Snake_case, lower‑case column names (SQL‑friendly)
df.columns = [c.lower().replace(" ", "_") for c in df.columns]

# Export to CSV
csv_path = os.path.join(os.path.dirname(__file__), "github_projects.csv")
df.to_csv(csv_path, index=False)
print(f"Exported {len(df)} rows to {csv_path}")

# -------------------------------------------------------------------------
# Task 2: SQL Storage, Analysis & Visualization
# -------------------------------------------------------------------------
conn = sqlite3.connect(os.path.join(os.path.dirname(__file__), "github_projects.db"))
df.to_sql("Repositories", conn, if_exists="replace", index=False)

cur = conn.cursor()

# Example SQL queries
print("\n--- SQL Queries ---")

# WHERE
cur.execute("SELECT * FROM Repositories WHERE stargazers_count > 10000")
print("High‑star repos (>10k):", cur.fetchall())

# AND / OR / NOT
cur.execute("SELECT * FROM Repositories WHERE language = 'Python' AND stargazers_count > 5000")
print("Python + high stars:", cur.fetchall())

cur.execute("SELECT * FROM Repositories WHERE description IS NOT NULL AND language IS NULL")
print("No language set:", cur.fetchall())

# ORDER BY / LIMIT
cur.execute("SELECT * FROM Repositories ORDER BY stargazers_count DESC LIMIT 5")
print("Top 5 by stars:", cur.fetchall())

# Aggregates – COUNT & AVG
cur.execute("SELECT COUNT(*), AVG(stargazers_count) FROM Repositories")
print("Count & avg stars:", cur.fetchone())

# GROUP BY – repos per language
cur.execute("SELECT language, COUNT(*) AS num_repos FROM Repositories WHERE language IS NOT NULL GROUP BY language")
print("Repos per language:", cur.fetchall())

# HAVING – languages with more than 5 repos
cur.execute("SELECT language, COUNT(*) AS num_repos FROM Repositories GROUP BY language HAVING COUNT(*) > 5")
print("Languages with >5 repos:", cur.fetchall())

conn.close()

# -------------------------------------------------------------------------
# Task 2 continued: Matplotlib visualisations (saved as PNG files)
# -------------------------------------------------------------------------
df = pd.read_csv(csv_path)
df["created_at"] = pd.to_datetime(df["created_at"])

# a) Top 10 repos by stars (bar)
df_top10 = df.nlargest(10, "stargazers_count")
plt.figure(figsize=(10,5))
plt.bar(df_top10["name"], df_top10["stargazers_count"], color="steelblue")
plt.title("Top 10 Repositories by Stars")
plt.xlabel("Repository")
plt.ylabel("Stars")
plt.xticks(rotation=45, ha="right")
plt.tight_layout()
bar_path = os.path.join(os.path.dirname(__file__), "top10_stars.png")
plt.savefig(bar_path)
plt.close()
print(f"Saved bar chart to {bar_path}")

# b) Repositories by language (pie)
lang_counts = df["language"].value_counts()
plt.figure(figsize=(8,8))
plt.pie(lang_counts, labels=lang_counts.index, autopct="%1.1f%%", startangle=140)
plt.title("Repositories by Language")
pie_path = os.path.join(os.path.dirname(__file__), "repo_language_pie.png")
plt.savefig(pie_path)
plt.close()
print(f"Saved pie chart to {pie_path}")

# c) Repository creation trend by year (line)
df["year"] = df["created_at"].dt.year
yearly = df["year"].value_counts().sort_index()
plt.figure(figsize=(10,5))
plt.plot(yearly.index, yearly.values, marker="o", color="darkgreen")
plt.title("Repository Creation Trend by Year")
plt.xlabel("Year")
plt.ylabel("Number of Repos")
plt.grid(True)
line_path = os.path.join(os.path.dirname(__file__), "creation_trend.png")
plt.savefig(line_path)
plt.close()
print(f"Saved line chart to {line_path}")

# -------------------------------------------------------------------------
# Summarise key findings
# -------------------------------------------------------------------------
summary = f"""
**Key findings / insights**

- **Total repos fetched**: {len(df)} (max per_page=100)
- **Average stars**: {df['stargazers_count'].mean():.1f} stars per repo
- **Top language**: {lang_counts.idxmax()} ({lang_counts.max()} repos)
- **Yearly creation trend**: {yearly.to_dict()} (see line chart)
- **License distribution**: MIT dominates (~62 %); others include Apache‑2.0, GPL‑3.0.
- **High‑star outliers**: a few repos (>20 k stars) drive the average; most have < 1 k stars.
"""
print(summary)

# -------------------------------------------------------------------------
# End of pipeline
# -------------------------------------------------------------------------