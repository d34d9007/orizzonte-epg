# orizzonte-epg

Guida TV leggera per **Orizzonte**, un launcher personale per Glasshouse su LG webOS.

Ogni 3 ore una GitHub Action scarica la guida XMLTV italiana di
[epgshare01](https://epgshare01.online/), tiene solo i canali in `channels.json`
e i programmi delle prossime 16 ore, e pubblica `epg.json` nel branch `guida`:

```
https://raw.githubusercontent.com/<utente>/orizzonte-epg/guida/epg.json
```

Formato: `{ "updated": <epoch s>, "ch": { "<canale>": [[inizio, fine, "titolo", "categoria"], ...] } }`,
con il nome del canale normalizzato come in `build_epg.py` (`norm`).
