# Search

Search is one universal box. One query searches the text index across every installed resource, and the optional source chips beside the box add Topics, Places, Notes and Images to the **same** result set. There are no separate modes to switch between: `strongs:`, `morph:` and `ref:` are query operators, and the **Morph builder** button opens the form picker when you would rather click than type.

The strip beside the box scopes the query: which resources (`All`/`Bibles`/`Books`), an optional book range, case, all forms, inferred pronouns, and context. Results can be sorted by relevance, passage, or resource. **Browse** builds a query without syntax, **Save** keeps it, and **Ask AI** turns a question into one. Saved searches and the gallery can be revisited later.

A bare book name is a word to find — searching `Joshua` finds verses that mention Joshua. A book with a chapter or verse is a reference — `Josh 2:1` and `1 John 4:8` open those passages.

## Query examples

```text
faith AND lord
"exact phrase"
strongs:G2316
lemma:ἀγαπάω
~pryaer
```

Use AND to require terms and quotes to find an exact phrase. The search interface includes a query builder and inline explanations for syntax. You can limit Bible search to one or more translations and a passage range.

In the Topics view, each reference-work entry has a **Summarise** button: it sends just that entry's text to your configured AI provider and shows the summary in the assistant pane. It is labelled as sending text off the computer; with a local provider nothing leaves it.

A leading `~` searches the closest correct spelling from your library's own vocabulary instead of the typo: `~pryaer` searches for `prayer`. The substitution is reported in the search warnings. Quoted text is never rewritten.

## Morphology

Morph search requires resources with original-language tagging. Type `morph:` with a code or grammatical features in the main box, or type a word followed by `@` to pick one of its forms (`λογος@V-PAI-3S`). The **Morph builder** button opens the full pattern builder. Choose forms from the UI where possible because morphology codes depend on the tagging scheme.

In the main Search box, `morph:` matches by **grammatical feature** rather than by tag spelling, so one query works across the Hebrew and Greek tagging schemes:

```text
morph:robinson:V-PPM-2S                       an exact tag
morph:"pos=verb tense=aorist voice=active"    features, any scheme
morph:"person=third not:conjugation=qal"      'not:' excludes a feature
```

Available features: `pos`, `gender`, `number`, `case`, `state`, `tense`, `voice`, `mood`, `person`, `conjugation`, `conjugation_type`, `participle`, `degree`, `pronoun_type`, `conjunction_type`, `particle_type`, `scheme`, `pos_particle`, `stem`. Short values are accepted (`person=3`, `number=s`, `gender=m`). A bare tag fragment such as `morph:HNcms` is decoded to its features and matched across schemes; a value that decodes to nothing falls back to a literal tag-fragment match and says so in the search warnings.

**One vocabulary for every scheme.** Tags are decoded from published tables, not guessed from letter positions, into the same feature names and values Logos Bible Software uses: case is `nominative`/`genitive`/`dative`/`accusative`/`vocative`; tense includes `present`, `imperfect`, `future`, `future perfect`, `aorist`, `perfect`, `pluperfect`; voice includes `active`, `middle`, `passive`, `middle/passive`. That means `morph:"mood=participle"` finds both a Hebrew participle and a Greek one. The schemes G-Bible reads are:

| Scheme | Example | Source of the tables |
| --- | --- | --- |
| OSHB Hebrew | `HNcmsa`, `HVqp3ms` | [Open Scriptures Hebrew Morphology Codes](https://hb.openscriptures.org/parsing/HebrewMorphologyCodes.html) |
| Robinson Greek | `robinson:N-NSF` | the KJV tagging shipped in the OSIS text |
| MACULA Greek | `V-AAI-3S`, `T-ASM` | derived from the MACULA SBLGNT TSV's own feature columns, shipped as a small bundled table |
| strongMorph | `strongMorph:TH8804` | Strong's numeric codes, kept opaque rather than mis-parsed |
| Logos Greek Morphology | `logos:V-RAI-3S`, `logos:J-NSM` | Faithlife's published positional scheme; supported so a resource tagged in it decodes correctly |

The scheme reported in Interlinear and Morph Search is named the same way everywhere (`OSHB (Open Scriptures Hebrew)`, `MACULA Greek`, `Logos Greek Morphology`, and so on).

## Clause roles

If a **CoNLL-U treebank** is installed, search can ask which word played which part in a sentence:

```text
subject:Jesus object:Peter
subject:Peter NOT object:Jesus
verb:love
role:Jesus
```

Roles are `subject`, `object`, `indirect_object`, `oblique` and `verb`, decoded from Universal Dependencies relations at import time. Both the surface form and the lemma are indexed, and accents and case are folded. `role:` searches every role at once. A treebank is optional — without one these queries return no hits rather than guessing. See [[Importing Bible Modules]] for how to install one.

Third-person pronouns are resolved locally and conservatively: a pronoun is attributed to a name only when **exactly one** name in the last few sentences has compatible person, gender and number. Two compatible names mean no resolution at all. When a name's own features are missing, a nearby article or determiner can supply the gender. Inferred hits are marked with the pronoun they came from (for example `subject:jesus ← He`) in the result and in the Analysis view's **Resolution** column. The **Inferred** button in the search options turns these inferred matches on or off — turn it off to see only explicit words. Nothing is sent to a model or a server for this; a name that is not in the treebank cannot be recovered.

## Results

Open a result in the Workspace to read it in context. Use surrounding context where available. Bible and reference modules may divide or label units differently; check the source module when comparing results.

## Smart Search

The **Ask AI** button turns a plain-language question into a library query when an AI provider is configured. It is optional and sends the question to the provider you selected; see [[AI Assistant]]. Without configuration, use ordinary search and its Browse builder.

## If results are missing

- Confirm the resource is installed and appears in **Library → My library**.
- Some resources need indexing after a source update; see [[Troubleshooting]].
- Morphology searches need tagged text, not merely a Greek or Hebrew font.
- Search covers your local installed library; the Store catalogue itself is not a searchable Bible corpus.
