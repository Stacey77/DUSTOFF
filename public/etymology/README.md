# Etymology Platform

A standalone page that checks words from hidden-meaning wordplay ("history" as "his story", "grimoire" and "grammar", "earn" and "urn") against their recorded etymology.

Each entry has:
- a verdict: real, partly true, or folk etymology
- a lineage diagram of the word's recorded stages, with the claimed link as a dashed branch
- a sound check in IPA comparing the word with the pun
- the linguistic processes involved (borrowing, reanalysis, aphesis, sound merger and others)

The page also explains how linguists test a claimed link and has a glossary of processes that filters the word list.

## Running it

The page lives in `public/etymology/`, so Vite copies it unchanged into the build and the site serves it at `/etymology`. It has no build step of its own and no dependencies beyond Google Fonts; you can also open `index.html` directly in a browser.

When hosted as a Claude artifact, two extra features turn on: tracing a new word with Claude, and saving new words into the page. Outside Claude, entries can still be added by hand for the current visit.

Live version: https://claude.ai/artifact/1tB2Za9r9vAgUtGmjUPQru
