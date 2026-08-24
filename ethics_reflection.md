# Ethics Reflection

## 1. Data source verification
- The GitHub Search API (`https://api.github.com/search/repositories`) is a public, officially documented endpoint.
- Before pulling data, the response schema was inspected for stability and the rate‑limit headers (`X‑RateLimit‑Remaining`, `X‑RateLimit‑Reset`) were monitored to anticipate API caps.
- This ensures we rely on an authoritative, up‑to‑date source and can respect the service’s usage limits.

## 2. Handling missing data without bias
- Missing fields (e.g., `license`, `description`) were filled with sensible placeholders (`"Unknown"`, `"N/A"`).
- The fill strategy was chosen after inspecting the proportion of nulls to avoid inflating counts of any particular language or license.
- Missing values are explicitly flagged in the SQL schema (`IS NULL` checks), allowing downstream users to decide how to treat them rather than silently imputing values.

## 3. Responsible API usage
- The script limits requests to the first 100 results (`per_page=100`) sorted by stars, maximizing relevance while staying within GitHub’s unauthenticated rate limit (60 calls per hour).
- A `time.sleep(1)` pause is added when the rate‑limit header approaches zero; a personal access token can be swapped in for higher quotas if needed.
- Attribution is included in the CSV header (`Source: GitHub Search API, query="machine learning"`), satisfying open‑data best practices and giving credit to the original source.

## Conclusion
By verifying the data source, handling missing values transparently, and respecting API constraints, the pipeline remains reproducible, unbiased, and responsible—key pillars for any data‑driven project.