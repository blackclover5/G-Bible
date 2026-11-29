# Study data interchange

G-Bible has no account, so moving your own notes and highlights from another
Bible app is a file operation, not a sign-in. **Sync → Import personal data**
accepts a small JSON file or the same fields as CSV.

```json
{
  "format": "gbible-personal/1",
  "items": [
    {"kind": "note", "ref": "John 3:16", "title": "Love",
     "body": "God loved the world", "label": "-study"},
    {"kind": "highlight", "ref": "John 3:16", "quote": "so loved",
     "color": "yellow", "note": "", "label": ""}
  ]
}
```

CSV uses the columns `kind,ref,title,body,label,color,quote,note`. `kind` is
`note` or `highlight`; `ref` must be a passage present in an installed Bible.
Rows whose reference cannot be resolved are reported, not silently skipped.
`notes` are created with fresh ids; nothing is overwritten.

This is deliberately a documented interchange rather than a guess at another
app's private database. Export the fields above from your old app and import
them here.

## Study packs

**Sync → Study pack** exports selected notes together with their
passage lists, prayer templates, canvases and clippings as one JSON file, and
imports a pack received from somebody else. Imported notes get fresh ids, so
the same pack can be received twice without destroying either copy. A pack is
a file you can email or keep in a folder — there is no community server.
