## Scraper setup

Static scraping is used by default because small hosts often do not have enough
memory for Chrome. Some sites, especially Indeed, may return HTTP 403 to static
requests. In that case, enable browser scraping on a host that has Chrome or can
install Chrome for Testing during build.

### Default mode

```env
ENABLE_BROWSER_SCRAPER=false
```

This avoids Chrome-related crashes. Indeed URLs can still fail if Indeed blocks
static requests.

### Browser mode

```env
ENABLE_BROWSER_SCRAPER=true
```

On Render, `render-build.sh` will install Chrome for Testing and ChromeDriver
when this flag is enabled. Use a plan with enough memory for Chrome.

For local Windows development, install Google Chrome, then set
`ENABLE_BROWSER_SCRAPER=true` in `.env`.
