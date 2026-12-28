---
name: shadowrun
description: Partial Shadowrun 6th Edition (Shadowrun Sixth World, SR6, SR6e) rules reference extracted from the shadowrun6-eden Foundry VTT system. Use for ANY question about Shadowrun 6e rules, especially Matrix actions, hacking, IC, hosts, PANs, programs, combat actions, Edge boosts and Edge actions, skills and specializations, complex forms, sprite powers, weapon and armor mods, statuses, legwork or optional rules — check here before answering from memory. It has no spells, weapons, armor, cyberware, critters or core rules chapters; the skill explains how to answer those.
---

# Shadowrun 6e reference

All paths below are relative to the skill directory, which is the directory that contains this `SKILL.md` file. Data lives in `data/<category>.txt`, **one record per line**. Source release tag: `data/VERSION`.

**This reference is incomplete.** Shadowrun has no free rules document, so the data holds only what the Foundry system ships: short summaries, not the rulebook's text. Read "What's not covered" before answering.

## How to look things up

Run the lookup script from a shell or code execution tool. It needs Python 3 and nothing else. Call it by its absolute path: join the skill directory and `scripts/search.py`, e.g. `python3 /path/to/skills/shadowrun/scripts/search.py "Brute Force"`. Quote the path, since it may contain spaces. If `python3` isn't found (as on Windows), use `python` or `py -3` instead.
- `search.py "Name" ["Name2" ...]` prints full records with one field per line. It matches exact names first, then prefixes, then substrings, case-insensitive. For `Topic > Page` records an exact match on the page name alone also counts, so `PAN` finds `Matrix > PAN`. You can pass several names in one call.
- `search.py -s 'regex'` runs a full-text search and lists matching record names with context. Use it for concepts or when you don't know the name.
- Options:
  - `-f <category>`: limit to one file, e.g. `matrix-actions`, `gear-mods`, `rules`.
  - `-n N`: maximum number of results.
  - `-r`: raw single-line output.
- If you can't run commands, search the data files with whatever search your platform offers, looking for the record name at the start of a line followed by `|`. Say that you couldn't run the lookup script, and don't fill gaps from memory without saying so.

Strategy:
1. For a named thing, run `search.py "Name"`.
2. For a concept, run `search.py -s 'topic'`, e.g. `-s 'link-lock'`, `-s 'Overwatch'`, `-s 'Attack Rating'`.
3. To see everything in a category, run `search.py -s '.' -f edge -n 100`.
4. Cite the `src` label (book and page) when there is one.

## What's not covered

There are no records for:
- spells, rituals, adept powers, metamagics, foci, mentor spirits
- weapons, armor, ammunition, cyberware, bioware, vehicles, drones, other gear and their prices
- critters, spirits, sprites' stat blocks, NPCs
- character creation, advancement, metatypes, lifestyles
- core rules chapters (combat resolution, damage, healing, magic, rigging)

Some records are thin:
- `complex-forms` has only the tests. With no `test` label, the source doesn't record one.
- `statuses` has only names and whether they have levels, not effects.
- Edge actions have only cost and category.
- `qualities` has only nine entries.

When the data doesn't answer the question:
1. Look it up first. Don't assume it's missing.
2. Say that this reference doesn't have it.
3. You may then answer from general knowledge, but label that part as unverified and suggest checking the rulebook. Don't give exact numbers (damage, drain, costs, page numbers) as if they came from this data.
4. Don't mix in other editions. 4e and 5e differ from 6e in Limits, Edge, armor, initiative, marks and skill lists.

## Files
`matrix-actions ic combat-actions programs edge skills complex-forms sprite-powers gear-mods qualities statuses rules index`

`index.txt` is `Name|kind|file`. `rules` holds pages named `Topic > Page`: `Matrix > *`, `Legwork > Results`, `SIN > Fake SIN Ratings`, `Magic and Resonance > Character Types`, `Tests > Dice Pool Cap`, and `Optional Rule > *`.

## Record format
`Name|kind|label:value|...|text`

- Empty fields are omitted.
- ` / ` separates paragraphs and list items.
- `¦` stands for a literal pipe.

Labels:
- `act`: action type, `Major` or `Minor`. `Anytime` means it can be used outside your turn.
- `test`: the dice pool, as `Skill (Specialization) + Attribute`. IC roll the host's rating × 2.
- `def`: the opposing pool. `A or B (higher)` means the Foundry system offers both and uses the larger.
- `thr`: threshold of a Simple test.
- `access`: Matrix access levels the action can be used from (Outsider, User, Admin).
- `legal`: `Legal` or `Illegal`. Illegal Matrix actions can raise the Overwatch Score (OS).
- `linked`: the action is linked to Attack or Sleaze. See `Matrix > Linked Attack and Sleaze Actions`.
- `tgt`: valid targets. For Edge boosts, whether it can be used on an opponent's roll.
- `cost`, `when`, `cat`: Edge cost, when it can be spent, and Combat or Social.
- `attr`, `untrained`, `specs`: a skill's attribute, whether it can be used untrained, and its specializations.
- `avail`, `price`, `rating`: gear availability (`L` = license needed, `I` = illegal), price in nuyen, rating.
- `req`: who can use it. `dur`: duration. `levels`: whether a status has levels.
- `src`: book and page. In the text, `CRB` is the Core Rulebook, `SWC` the Sixth World Companion, and `SR6` the Core Rulebook.

Attack Rating (AR) changes such as `–1/+2/+1/—/—` are for Close/Near/Medium/Far/Extreme range. `—` means no change.

## Rebuilding
The data is generated by `scripts/extract.py` from the release zip of the yjeroen/foundry-shadowrun6-eden Foundry system. Run `scripts/extract.py --check` to see if a newer release exists, and `scripts/extract.py` to rebuild. Shadowrun is a trademark of The Topps Company; the game text belongs to its publishers, so the generated data stays local.
