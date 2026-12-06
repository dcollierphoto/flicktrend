# FlickTrend

A "what to watch tonight" movie picker. Pick a mood, how much time you have and the streaming services you pay for, and it picks from what is popular right now. Includes daily charts, trailers and a watchlist.

Movie data from TMDB. This product uses the TMDB API but is not endorsed or certified by TMDB.

## Files

- `index.html`: the app (one page)
- `data.json`: movies, posters, trailers and streaming info (US)
- `fetch_data.py`: refreshes `data.json` from TMDB

## Refresh the data

Get a free TMDB read access token, then run:

```
TMDB_TOKEN='your-token-here' python3 fetch_data.py
```

Never put the token in a file or commit it.
