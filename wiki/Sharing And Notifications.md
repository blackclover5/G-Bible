# Sharing, notifications and languages

## Desktop reminders

**Appearance → Desktop reminders** asks the browser once for permission. When
enabled, G-Bible checks what is due (verse cards, today's unread reading-plan
day, today's prayer) every 30 minutes and shows one short notification per
item per day. The notification never contains scripture text or your notes.
It works while the app is open; a browser cannot raise notifications when the
whole app is closed. In the Flatpak the notice is raised natively by the GTK
shell through the desktop notification daemon, so it does not depend on
WebKit's web Notification support. Clicking a notice raises the app window
and opens the relevant view.

## Recent searches

The last twelve queries are kept in your browser, shown as chips above search
results, and can be cleared with the **clear** chip. They are device-local and
are not included in backups or sync.

## Typing Greek or Hebrew without a keyboard

The **Greek / Hebrew** button beside the search box opens a picker. Type the
word as it sounds (`agape`, `logos`, `shlvm`) and choose the original spelling.
Suggestions come from the original-language words in your own library; nothing
is downloaded. If you already type in Greek or Hebrew, that works directly.

## Languages

**Appearance → Language** switches the app's interface between English,
Spanish and French. Labels that have not yet been translated stay in English
rather than disappearing. Bibles, books and other resources always remain in
their own language.

## Audio sources

Both kinds of recording now live behind one menu entry:
**Study tools → Audio sources…**. Choose **Streaming audio** to register a JSON
manifest you trust, or **Local audio** for files already on this computer. Each
dialog has an **All audio sources** button to go back. The old Wikimedia Commons
catalogue has been removed.

### Streaming audio

A streaming manifest looks like this:

```json
{
  "name": "An audio Bible",
  "license": "Public domain",
  "author": "Source",
  "entries": [
    { "ref": "John 3:16", "url": "https://example.org/john-3-16.mp3" }
  ]
}
```

You can also use **Find freely licensed recordings** in the same dialog: it
searches Wikimedia Commons and lists only items whose declared licence is
public domain, CC0 or CC BY*. Adding one keeps its licence and author with the
resource, so cite them when you use it. The manifest URL and every audio URL
must be HTTPS, and a licence is required.
The recordings then appear as an Audio resource and play with the same
verse-following controls as locally registered audio. G-Bible bundles no
recordings, hosts none, and copies none to disk.

## Shared study folder

**Sync → Shared study folder** lets two installs use the same folder (a
shared drive, a mounted cloud folder, a USB stick). Each install:

1. reads the shared archive and merges it **per record** against its own last
   synced state,
2. writes its merged copy back for the other install.

Edits to different fields of the same note are combined; edits to the same
field keep your local value and are counted as a conflict in the Sync log.
Deletions are never applied automatically. Contributions carry the device id
of the last writer. This is asynchronous collaboration — changes appear on the
other install within about ten seconds, not instantly.

In the Flatpak build, `finish-args` grants `--filesystem=home` so a shared
folder under your home directory (including a mounted cloud folder) can be
reached. A folder elsewhere (for example `/mnt/share`) needs a wider or an
extra `--filesystem=` entry in `flatpak/io.github.blackclover5.G-Bible.yaml`
and a rebuild.
