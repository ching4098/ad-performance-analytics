# Scraping policy

adperf scrapes only when there is no official API or download, and only public pages. The
rules below apply to every scraper in this repo. Most are enforced in code by
`adperf.http.PoliteClient(mode="scrape")`; the rest are for whoever writes a scraper.
Dataset downloads and APIs use `mode="api"`, which keeps the rate limit, backoff and
stop rules but skips robots.txt, since those endpoints exist for programmatic access.

## Rules

1. **Use the official route first.** An API, ad library, bulk download or data export always
   beats scraping, even if it is slower or needs a key.
2. **Obey robots.txt.** It is fetched once per host and checked before every request. A
   missing robots.txt (4xx) means no restrictions; an unreachable one (5xx, timeout) means
   stay out, as RFC 9309 specifies. A `Crawl-delay` lowers our rate for that host.
3. **Say who we are.** The user agent is
   `adperf/<version> (personal non-commercial research; contact: <ADPERF_CONTACT>)`. Set a
   real address in `.env` so a site owner can reach us.
4. **Go slowly.** One request per second per host by default (`ADPERF_RATE_LIMIT_PER_SEC`).
   Raise it only for hosts that publish a higher limit.
5. **Back off on errors.** 5xx and connection errors are retried with exponential backoff
   (about 1 s, 2 s, 4 s with jitter, capped at 60 s), at most 4 times, honouring `Retry-After`.
6. **Stop when told to.** A 403 or 429 raises `StopCrawling` straight away, with no retry.
   Investigate before running that scraper again.
7. **Cache.** Responses are cached on disk (24 h default) so re-runs do not hit the site.
8. **No circumvention.** No logins, paywalls, CAPTCHA solving, rotating proxies, header
   spoofing or headless tricks aimed at bot detection. If a page needs any of that, it is
   out of scope.
9. **Collect only what the analysis needs.** Skip personal data such as names, profile URLs
   and comments unless the research question needs them. Do not republish scraped pages.

## Japan

The project runs from Tokyo, so Japanese law applies alongside each site's terms.

- **Unauthorized Computer Access Act (不正アクセス禁止法).** It covers getting past an
  access control, for example with someone else's credentials or through a security hole.
  Reading public pages does not trigger it. Working around a login, IP block or similar
  control could, which is one more reason for rule 8.
- **The Librahack case (2010).** A man crawled the Okazaki City Library catalogue at about
  one request per second. The library's software could not cope, the site went down, and he
  was arrested for obstruction of business; prosecutors later dropped the case. Even a
  polite rate can hurt a fragile server, so watch response times and stop if a site slows
  down or starts failing.
- **Copyright Act Article 30-4.** It allows copying works for information analysis when the
  purpose is not to enjoy the expression itself, unless that would unreasonably harm the
  rights holder (for example, copying a database sold for analysis). It covers copyright
  only. Site terms, the personal information law (APPI) and other rules still apply.

## Excluded sources

- **LinkedIn Ad Library.** LinkedIn's terms forbid scraping, so adperf does not scrape it.
  Use it by hand or through an official API if one becomes available.

Add a site here whenever its terms or robots.txt rule it out.
