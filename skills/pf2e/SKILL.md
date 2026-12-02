---
name: pf2e
description: Authoritative Pathfinder 2e (PF2e, remaster) and Starfinder 2e (SF2e) rules reference extracted from the foundryvtt/pf2e release compendiums. Use for ANY question about PF2e/SF2e rules, conditions, actions, traits, spells, feats, class features, classes, ancestries, heritages, backgrounds, deities, equipment/weapons/armor/items, creatures/monster stat blocks and lore, hazards, vehicles, DCs, encounter building, XP, treasure, subsystems, or remaster renames — instead of answering from memory.
---

# PF2e / SF2e rules reference

All paths below are relative to the skill directory, which is the directory that contains this `SKILL.md` file. Data lives in `data/{pf2e,sf2e}/<category>.txt`, **one record per line**. Source release tags: `data/VERSION`.

## How to look things up

Run the lookup script from a shell or code execution tool. It needs Python 3 and nothing else. Call it by its absolute path: join the skill directory and `scripts/search.py`, e.g. `python3 /path/to/skills/pf2e/scripts/search.py "Fireball"`. Quote the path, since it may contain spaces. If `python3` isn't found (as on Windows), use `python` or `py -3` instead.
- `search.py "Name" ["Name2" ...]` prints full records with one field per line. It matches exact names first, then prefixes, then substrings, case-insensitive. You can pass several names in one call.
- `search.py -s 'regex'` runs a full-text search and lists matching record names with context. Use it for concepts or when you don't know the name.
- Options:
  - `-g pf2e|sf2e`: limit to one game.
  - `-f <category>`: limit to one file, e.g. `creatures`, `spells`, `rules`, `conditions`.
  - `-n N`: maximum number of results.
  - `-r`: raw single-line output.
- Don't open the data files with file-viewing or file-search tools. Records can be up to about 20 KB on a single line, and many of those tools truncate long lines or load far too much text. Plain `grep` in a shell is fine, e.g. `grep -i '^fireball|' data/pf2e/spells.txt`. In PowerShell, use `Select-String '^fireball\|' data/pf2e/spells.txt`.
- If you can't run commands, search the data files with whatever search your platform offers, looking for the record name at the start of a line followed by `|`. Say that you couldn't run the lookup script, and don't fill gaps from memory without saying so.

Strategy:
1. For a named thing (spell, feat, monster, item, condition, trait), run `search.py "Name"`.
2. For general rules, run `search.py -s 'topic' -f rules`, then `search.py "Journal > Page"`. Examples:
   - `GM Screen > Encounter Budget`
   - `GM Screen > DCs by Level`
   - `GM Screen > Treat Wounds`
   - `Classes > Wizard`
   - `Archetypes > <name>`
3. For creature background (ecology, society, behavior, appearance), run `search.py "Name" -f creature-lore`. Lore is left out of normal lookups to keep stat blocks small, so only fetch it when the question needs it.
4. For trait meanings, use `-f traits`. The trait name is lowercase with spaces, e.g. `deadly`, `free hand`.
5. Only remastered content exists for most core material. If a legacy name misses (e.g. Magic Missile, flat-footed, Power Attack), look up the new name with `search.py -s 'Old Name' -f rules`. The `Remaster Changes > *` pages hold the rename tables.
6. Cite the record's source code and look up unfamiliar codes in `data/sources.txt` (`CODE|Title`). If PF2e and SF2e both have a record, say which game you're quoting.

## Files per game
`spells feats actions conditions traits(pf2e only; shared) equipment class-features classes ancestries ancestry-features heritages backgrounds deities effects creatures creature-lore creature-abilities hazards vehicles rules tables(pf2e) critical-deck(pf2e) boons-and-curses(pf2e) society-boons campaign(pf2e kingmaker) familiar-abilities(pf2e) pregens index`

`index.txt` is `Name|kind level|file`.

## Record format
`Name|kind level|SRC [R]|label:value|...|description`

- `R` means remaster content.
- Empty fields are omitted.
- In descriptions, ` / ` separates paragraphs, `/[Heading]/` marks a heading, and table rows are `cell,cell; next row`.
- `¦` stands for a literal pipe.

Common labels:
- `tr` traits. The rarity comes first if it isn't common.
- `act` action cost: `1a 2a 3a` = actions, `r` = reaction, `f` = free.
- `cast` spell casting time.
- `trad` spell traditions.
- `rng` range, `area` area, `tgt` targets, `def` save or defense, `dur` duration.
- `prereq`, `req`, `trig`, `freq`.
- Items:
  - `price`, `bulk` (`L` = light, `-` = negligible), `usage`.
  - `cat` category and group.
  - `dmg` damage (`S/P/B` = slashing/piercing/bludgeoning).
  - `AC`, `dexcap`, `chk` check penalty, `spd` speed penalty, `str` Strength requirement.
  - `hard` hardness, `HP`.
- Kinds for feats: `class feat N`, `general feat N`, `skill feat N`, `ancestry feat N`, `archetype feat N`, `classfeature N`, and so on.
- Classes: proficiency ranks are `U/T/E/M/L`. `features` lists `level Name`.

Creatures (`creature N`) and hazards:
- `pack` is the source bestiary.
- `tr` holds size first: `tiny sm med lg huge garg`.
- `perc` perception plus senses, `lang` languages, `skills`, and attribute modifiers.
- Defenses: `AC F R W`, `HP`, then `imm/weak/res`, then `spd` speeds.
- Strikes: `melee|ranged [act] Name +atk rngX (traits) damage`.
- `spells:Entry DCx atk+y: rank spells; C cantrips`.
- `ab:` abilities, formatted as `Name [act] (traits) text`.
- `gear` equipment.
- Hazards add `stealth`, `disable`, `routine` and `reset`.

## Rebuilding
The data is generated by `scripts/extract.py` from the foundryvtt/pf2e release `json-assets.zip` files. The release tags it was built from are in `data/VERSION`. To rebuild, run `scripts/extract.py [--pf2e TAG] [--sf2e TAG]`. It defaults to the latest releases.
