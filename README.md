# Football site hosting pack

## Shape of the site

- **Blogger** hosts the public Arabic page and Adsterra code.
- **GitHub** holds a small folder/repo with the updater and public `data.json`.
- The football-data.org token lives only in **GitHub Actions Secrets**.
- Visitors can see the Blogger page and `data.json`; they cannot see the secret.

```text
GitHub Secret (token, private)
        |
        v
GitHub Actions runs update_data.py every 30 minutes
        |
        v
data.json (public, no token)
        |
        v
Blogger page fetches data.json and shows matches
```

## Files

```text
football-data-site/
├── data.json
├── update_data.py
└── .github/
    └── workflows/
        └── update-data.yml
```

## Setup order

1. Create a public GitHub repository, for example `football-data-site`.
2. Upload `data.json`, `update_data.py`, and `.github/workflows/update-data.yml`.
3. In the repo, open **Settings → Secrets and variables → Actions**.
4. Create a repository secret named exactly `FOOTBALL_DATA_TOKEN`.
5. Paste the football-data.org token as the secret value. Do not put it in any file.
6. Open **Actions → Update football data → Run workflow**.
7. Wait for the green tick, then open `data.json` in the repo and confirm matches appeared.
8. Give Claude the public raw `data.json` URL and ask it to build the Blogger page to fetch that URL.
9. Put the finished HTML into Blogger and add Adsterra after the site works.

## Botola

Botola is manual at first. Edit the `botola` section in `data.json`.
The updater preserves that section and only replaces the top-five-league data.

## Important

- Never paste the token into Blogger, Claude, HTML, JavaScript, or `data.json`.
- The public page must fetch `data.json`, not football-data.org directly.
- Free-plan scores are delayed, so do not promise exact live-minute accuracy.
- Keep this footer attribution: `Football data provided by the Football-Data.org API`.
