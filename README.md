# Trendy News: trendynews.docaura.online

A free, automatic trending-news website in English, Telugu, Hindi, Tamil and Bengali.

**How it works**
1. Every 3 hours GitHub runs `agent.py` (free).
2. It picks the top trending topics from Google Trends (India, US, UK) and gathers recent headlines from Google News.
3. Google Gemini (free tier) writes an original, easy-to-read article in all 5 languages, with a curiosity-driven but honest headline, a "30-second summary" and source links.
4. You get a pull request on GitHub. Read it on your phone and tap **Merge** to publish. (You can switch to fully automatic later, but read the warning below first.)
5. Cloudflare Pages rebuilds the site automatically with SEO built in: sitemap, RSS, Google News article markup, hreflang language links, and share previews.

Total cost: ₹0. You already own docaura.online.

---

## One-time setup (about 30 minutes)

### 1. Get a free Gemini API key
- Go to **aistudio.google.com**, sign in, click **Get API key**, then **Create API key**. Copy it.

### 2. Put the code on GitHub
- Create a free account at github.com and make a new repository called `trendynews`. Public is fine.
- Upload every file in this folder, including the hidden `.github` folder. Don't upload `preview/`.
- In the repository go to **Settings → Secrets and variables → Actions → New repository secret**.
  Name: `GEMINI_API_KEY`, Value: your key.
- Go to **Settings → Actions → General**, set **Workflow permissions** to *Read and write*, and tick
  *Allow GitHub Actions to create and approve pull requests*.

### 3. Host the site on Cloudflare Pages (free)
- Sign up at dash.cloudflare.com, then go to **Workers & Pages → Create → Pages → Connect to Git** and pick `trendynews`.
- Build command: `python build.py`. Build output directory: `public`.
- Once it's deployed, go to **Custom domains → Set up a domain**, type `trendynews.docaura.online` and follow the steps.
  (If docaura.online's DNS is somewhere else, add the CNAME record it shows you at your domain provider.)

### 4. Start the agent
- In GitHub, open **Actions → Trending news agent → Run workflow**. After a few minutes a pull request appears.
  Read the articles and merge it. The site updates within about a minute.
- After that it runs by itself every 3 hours.

### 5. Google Search Console (free, important)
- Go to search.google.com/search-console and add `trendynews.docaura.online`.
- Submit the sitemap: `https://trendynews.docaura.online/sitemap.xml`.

### 6. AdSense (once you have about 20–30 good articles)
- Apply at adsense.google.com with docaura.online.
- When you're approved, put your publisher ID (like `ca-pub-1234567890123456`) into `"adsense_client"` in `config.json`.
  The site then adds the ad code and `ads.txt` automatically. Turn on **Auto ads** in AdSense.

---

## Visitor dashboard (free)
- **GoatCounter** is already built into the site. Sign up free at goatcounter.com and choose the code **trendynews-docaura**.
  Your dashboard is then at https://trendynews-docaura.goatcounter.com and shows visitors, pages, countries, devices and where people came from.
  If you pick a different code, change `goatcounter_code` in `config.json`.
- **Google Analytics (optional, also free, shows cities):** create a GA4 property at analytics.google.com, then put its ID (like `G-ABC123XYZ`) into `ga4_id` in `config.json`.

## Settings (`config.json`)
| Setting | Meaning |
|---|---|
| `topics_per_run` | New topics each run (2 × 5 languages = 10 articles every 3 hours) |
| `trend_regions` | Countries to watch for trends |
| `languages` | Add or remove languages |
| `skip_days` | Don't repeat a topic within this many days |
| `gemini_model` | Free model to use |

To change how often it runs, edit the `cron` line in `.github/workflows/agent.yml`.

## Preview the design
`python build.py --demo` builds `preview/` from the sample articles in `samples/`.
To view it, run `cd preview && python -m http.server` and open http://localhost:8000.

## Honest warnings
- **Keep the review step.** Google's spam policies target "scaled content abuse" (lots of auto-generated pages with no human checking), and AdSense often rejects such sites. Merging each pull request after a quick read is what keeps the site safe. Setting the repository variable `AUTO_PUBLISH=true` skips review, but only do that if you accept that risk.
- **Check the facts.** AI can make mistakes, especially in breaking news. If something looks wrong, edit or delete that file in `content/` before merging.
- **Headlines are curious, not fake.** The prompt bans "you won't believe"-style bait, because Google Discover penalises titles that promise more than the article delivers.
- **Free tier limits.** If Gemini returns "429", you've hit the daily limit. Lower `topics_per_run` or run less often.
