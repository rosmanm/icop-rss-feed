# SOAS ICOP Briefings — Auto-Updating RSS Feed

This repo automatically scrapes the [SOAS ICOP Briefings page](https://blogs.soas.ac.uk/cop/icop-briefings/) daily and publishes a valid **RSS 2.0 feed** that any institutional system can subscribe to.

When a new PDF briefing is added to the WordPress site, it will appear in this feed within 24 hours — no manual work needed.

---

## Your feed URL (after setup)

```
https://YOUR-USERNAME.github.io/icop-rss-feed/feed.xml
```

Give this URL to your institution's IT team or content manager. They paste it into whatever RSS aggregator or CMS feed importer they use.

---

## Setup — one-time, ~5 minutes

### 1. Create a GitHub account (if you don't have one)
Go to [github.com](https://github.com) and sign up (free).

### 2. Create a new repository
- Click **+** → **New repository**
- Name it: `icop-rss-feed`
- Set it to **Public**
- Click **Create repository**

### 3. Upload these files
Upload all the files from this folder into the repo, preserving the folder structure:

```
icop-rss-feed/
├── .github/
│   └── workflows/
│       └── update-feed.yml    ← runs the scraper daily
├── docs/
│   └── index.html             ← landing page for humans
├── generate_rss.py            ← the scraper script
└── README.md                  ← this file
```

### 4. Enable GitHub Pages
- Go to **Settings** → **Pages**
- Under "Source", select **Deploy from a branch**
- Branch: `main`, folder: `/docs`
- Click **Save**

### 5. Update the feed URL in the script
Open `generate_rss.py` and change this line:

```python
FEED_SELF_URL = "https://YOUR-USERNAME.github.io/icop-rss-feed/feed.xml"
```

Replace `YOUR-USERNAME` with your actual GitHub username.

### 6. Done!
The GitHub Action will run automatically on your first push, scrape the ICOP briefings page, generate `docs/feed.xml`, and commit it. After that, it runs every day at 7:00 AM UTC.

Your feed is now live at:
```
https://YOUR-USERNAME.github.io/icop-rss-feed/feed.xml
```

---

## How it works

```
┌──────────────────────┐     daily scrape      ┌──────────────────────┐
│  SOAS ICOP WordPress │  ──────────────────▶   │  generate_rss.py     │
│  (briefings page)    │                        │  (GitHub Actions)    │
└──────────────────────┘                        └──────────┬───────────┘
                                                           │
                                                    commits feed.xml
                                                           │
                                                           ▼
                                                ┌──────────────────────┐
                                                │  GitHub Pages        │
                                                │  /docs/feed.xml      │
                                                │  (public RSS URL)    │
                                                └──────────┬───────────┘
                                                           │
                                                    institution subscribes
                                                           │
                                                           ▼
                                                ┌──────────────────────┐
                                                │  Your institution's  │
                                                │  website / CMS /     │
                                                │  feed aggregator     │
                                                └──────────────────────┘
```

- **Scraper** (`generate_rss.py`): Fetches the live WordPress page, finds all PDF briefing links and their dates, builds RSS 2.0 XML.
- **Scheduler** (`.github/workflows/update-feed.yml`): Runs the scraper daily via GitHub Actions. Only commits if there are actual changes.
- **Host** (GitHub Pages): Serves `docs/feed.xml` as a public URL — free, reliable, no server to manage.

---

## FAQ

**How often does it update?**
Every day at 7:00 AM UTC. You can also trigger it manually from the "Actions" tab in GitHub, or change the schedule in the workflow file.

**What if the ICOP page layout changes?**
The scraper looks for `<a>` tags linking to PDFs in `wp-content/uploads/`. As long as that pattern stays the same (standard WordPress), it will keep working. If the page structure changes significantly, the script may need updating.

**Can I change how many briefings appear?**
The feed includes all briefings found on the page. Your institution's feed reader can typically limit how many it displays.

**Is this free?**
Yes. GitHub Actions and GitHub Pages are free for public repositories.
