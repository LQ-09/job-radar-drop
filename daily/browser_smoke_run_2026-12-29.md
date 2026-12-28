# In-app browser integration smoke test — 2026-12-29 Beijing

- No email sent; no applications or other messages sent.
- Used the ChatGPT in-app browser, with visibility=false. No Windows Chrome,
  port 9223, browser profile reads, or cookie transfers were used.
- LinkedIn: verified US / Past 2 days search, exported the first 25 unique jobs,
  and verified UI pagination to start=25 with different results.
- Handshake: verified newest sorting; exported 25 cards for quantitative
  researcher and 25 for trading. These are bounded samples, not full coverage.
- Read TerraForm Power's official UKG ATS page for INTER005961: published
  December 28, 2026; New York; June 1–August 31, 2027; degree students eligible.
  Official link identity parameter opportunityId was retained.
- Imported all 75 visible-page sample records. Two title/recent-date candidates
  remained. One was verified and listed; PortfolioFuture remains withheld until
  its body/employer/official application link are verified. Handshake's 50 cards
  were non-target, unknown-age, or Summer 2028 and were excluded, not misreported
  as an empty page.
- Fixed duplicate LinkedIn card/Verified job label handling, Handshake region
  card ingestion, and Administrative falsely matching a strats substring.
- merge_external.py and finalize_daily.py exited successfully. Generated the
  regional report and a single-row, ten-column plain CSV mail body. No sent
  receipt was added.
- Five offline regression checks passed, including real sample replay,
  idempotent import, preserving official identity query parameters, and sent
  deduplication. The synthetic sent receipt exists only in a temporary test tree.
- Prior full public-list/ATS/Workday scan was completed in this conversation;
  this turn tested the newly migrated browser segment and downstream integration,
  and did not rerun every public-source request or all regional browser queries.
- Independent scheduled validation is separately required; an initial run failed
  by calling unavailable browser.js. This must not be confused with successful
  interactive browser verification.
