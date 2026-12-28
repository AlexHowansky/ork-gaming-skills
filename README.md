# ork-gaming-skills

Provides a number of tools to aid players and game masters with role playing
game sessions.

## Skills

### Rules Reference

Efficiently search compact rule data for your chosen game system. Rule data is
extracted from publically available archives. Each game system is covered by a
separate skill. Available game systems include:

- `cypher` [Cypher System](#cypher-system)
- `dnd5e` [Dungeons & Dragons 5e (2014 and 2024)](#dungeons--dragons-5e)
- `hero` [HERO System 5th and 6th Edition](#hero-system)
- `pf2e` [Pathfinder 2nd Edition](#pathfinderstarfinder)
- `sf2e` [Starfinder 2nd Edition](#pathfinderstarfinder)
- `shadowrun` [Shadowrun 6th Edition (partial)](#shadowrun)

These skills are triggered when you ask a question with the associated game
system tag. For example:


> `In dnd5e, do I get any benefits from attacking from behind?`

> `What's a good pf2e cantrip for a level 1 Bard?`

*No third-party content is included or redistributed here. This repository
contains software only to manipulate data.*

### AI Game Master

The `one-shot` skill provides an automated Game Master that can run a complete
multi-player session using the simple
[Roll For Shoes](https://rollforshoes.com/) system. It will generate an
adventure in secret, revealing details only as they naturally emerge through
conversation.

## Utilities

### Discord Bot

A [Discord](https://discord.com/) bot provides slash commands to bridge chat
with the rules reference skills noted above.

## Requirements

- Python 3.6 or later (standard library only)
- Network access to github.com
- An AI tool that supports skills (`SKILL.md` folders), such as Claude Code or
  Codex CLI. The rules skills (`pf2e`, `hero`, `cypher`, `dnd5e`,
  `shadowrun`) need a shell or code execution tool with Python 3 to run their lookup scripts. The
  `one-shot` skill also works in ChatGPT; see [Using it without
  Claude](#using-it-without-claude).

### Windows

The scripts run on Windows, but the commands in this README are written for a
Unix shell. On Windows:

- Run scripts through Python instead of directly, since Windows ignores the `#!`
  line. A python.org install provides `py` (and `python`), but usually not
  `python3`:

  ```powershell
  py skills\pf2e\scripts\extract.py
  py skills\pf2e\scripts\search.py "Fireball"
  ```

- `extract.py --check || extract.py` works in PowerShell 7 and Git Bash. In
  Windows PowerShell 5.1, use `py skills\pf2e\scripts\extract.py --check; if
  ($LASTEXITCODE) { py skills\pf2e\scripts\extract.py }`.
- `install_skills.sh` needs Git Bash, and creating symlinks there needs
  Developer Mode (or an elevated shell) plus `MSYS=winsymlinks:nativestrict`.
  Without those, link each skill as a directory junction from `cmd`, which needs
  no special rights: `mklink /J "%USERPROFILE%\.claude\skills\pf2e"
  "C:\path\to\ork-gaming-skills\skills\pf2e"`.

The scripts read and write UTF-8 with LF line endings on every platform, so data
extracted on Windows is the same as data extracted on Linux or macOS.

### Pathfinder/Starfinder

Extracts the Pathfinder 2e and Starfinder 2e compendium data published by the
[Foundry VTT PF2e system](https://github.com/foundryvtt/pf2e) and turns it into
a compact, grep-friendly reference. It also provides a skill (`pf2e`) so the AI
looks up rules there instead of answering from memory.

The data comes from the `json-assets.zip` file attached to each upstream
release. There are separate releases for each game, tagged `pf2e-X.Y.Z` and
`sf2e-X.Y.Z`. Together the two zips are about 40 MB. The extracted data is about
42 MB of plain text, one record per line, covering spells, feats, actions,
conditions, traits, items, classes, ancestries, deities, creatures, hazards,
rules journals, and more.

```sh
# extract rules from the latest pf2e and sf2e releases
skills/pf2e/scripts/extract.py
# pin specific releases
skills/pf2e/scripts/extract.py --pf2e 8.5.0 --sf2e 1.5.0
```

`extract.py` finds the latest release tags if none were given. It downloads each
`json-assets.zip` into memory (nothing is written to disk) and writes the
skill's `data/` folder (`skills/pf2e/data/`), wherever you run it from. Pass
`--out DIR` to write somewhere else.

#### Updating

Run `skills/pf2e/scripts/extract.py --check` to compare the installed data with
the latest releases. It prints the installed and latest tag for each game, and
exits with status 1 if either is out of date (or no data is installed), so it
works in scripts:

```sh
skills/pf2e/scripts/extract.py --check || skills/pf2e/scripts/extract.py
```

Run `skills/pf2e/scripts/extract.py` again to pick up the newest releases.
Because the skill is a symlink, the new data takes effect right away without
reinstalling. `data/VERSION` records the release tags and asset URLs the data
came from.


### HERO System

Data is extracted directly from the HERO Designer software `HD6.JAR` file, which
you must already own.

The `hero` skill provides information for Powers, Advantages, Limitations,
Skills, Perks, Talents, Characteristics, Martial Arts maneuvers,
Disadvantages/Complications, languages, and the
Vehicle/Base/Automaton/AI/Computer templates, with their costs and HERO
Designer's help text.

The rules must first be extracted to JSON via the `ork-hero-extract-rules` tool
from
[AlexHowansky/ork-hero-export-renderer](https://github.com/AlexHowansky/ork-hero-export-renderer)
and then converted to the compact format:

```sh
# from ork-hero-export-renderer; writes ./rules
npx ork-hero-extract-rules /path/to/HD6.jar
# writes skills/hero/data/
skills/hero/scripts/extract.py --rules ./rules
```

Without `--rules`, `extract.py` uses `$ORK_HERO_RULES`, then
`ork-hero-export-renderer/rules` in the folder that contains this repo, then
`./rules`. Re-run both steps after installing a new HERO Designer build.

### Cypher System

Extracts the Cypher System Reference Document from the [Cypher SRD
Compendium](https://github.com/mrkwnzl/cyphersystem-compendium) Foundry VTT
module and turns it into the same compact format. It also provides a skill
(`cypher`) so the AI looks up rules there instead of answering from memory.

The data comes from the `release.zip` file attached to each upstream release
(about 44 MB, mostly token images). The module stores its compendiums as LevelDB
databases. `extract.py` reads them with its own small reader, so it still needs
only the standard library. The extracted data is about 3 MB of plain text:
abilities, skills and inabilities, cyphers, artifacts, equipment, weapons,
armor, creatures and NPCs, vehicles and starships, power shifts, roll tables,
and the full SRD text (including the genre rulebooks), one record per line. The
SRD's types, flavors, descriptors and foci can be looked up by name.

```sh
# extract from the latest release
skills/cypher/scripts/extract.py
# pin a specific release
skills/cypher/scripts/extract.py --tag 3.12.1
# update only when a newer release exists
skills/cypher/scripts/extract.py --check || skills/cypher/scripts/extract.py
```

It downloads `release.zip` into memory (nothing is written to disk) and writes
`skills/cypher/data/` next to the script. Pass `--out DIR` to write somewhere
else. `data/VERSION` records the release tag and asset URL. The content is
Cypher System material owned by Monte Cook Games, used under the Cypher System
Open License.

### Dungeons & Dragons 5e

Extracts the D&D 5e System Reference Documents from the [Foundry VTT dnd5e
system](https://github.com/foundryvtt/dnd5e) and turns them into the same
compact format. Both rule sets are included: the 2024 rules (SRD 5.2) and the
2014 rules (SRD 5.1). It also provides a skill (`dnd5e`) so the AI looks up
rules there instead of answering from memory.

The data comes from the `dnd5e-release-X.Y.Z.zip` file attached to each upstream
release. The zip is about 110 MB, but almost all of that is token art.
`extract.py` reads the zip's directory and fetches only the compendium packs
(about 11 MB) with HTTP range requests. The packs are LevelDB databases, read
with the same small reader as the Cypher extractor. The extracted data is about
4 MB of plain text, split into `2024/` and `2014/`: spells and spell lists,
classes, subclasses and class features, species, backgrounds, feats, equipment
and magic items, monsters, monster features, vehicles, monster lore, the rules
and glossary, and roll tables, one record per line.

The system writes much of its text with Foundry roll enrichers (`[[/attack]]`,
`[[/damage average]]`, `[[lookup @save.dc.value]]`, ...) that are only filled in
when Foundry renders a page. The extractor fills them in the same way, deriving
each monster's ability modifiers, proficiency bonus, AC, attack bonuses, damage
averages and save DCs from its stat block. Foundry implementation notes are
dropped. The Free Rules material bundled with the system is included: the 2024
basic rules chapters and the species, class, background and monster appendices.
That material isn't covered by the SRD's CC-BY license, so, like the HERO data,
the generated data stays local and isn't committed.

```sh
# extract from the latest release
skills/dnd5e/scripts/extract.py
# pin a specific release (release-6.0.5)
skills/dnd5e/scripts/extract.py --tag 6.0.5
# update only when a newer release exists
skills/dnd5e/scripts/extract.py --check || skills/dnd5e/scripts/extract.py
```

Nothing is written to disk except the output in `skills/dnd5e/data/` next to the
script. Pass `--out DIR` to write somewhere else. `data/VERSION` records the
release tag and asset URL. The SRD 5.1 and SRD 5.2 are © Wizards of the Coast
LLC, licensed under
[CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode).

### Shadowrun

Extracts Shadowrun 6th Edition (Sixth World) reference data from the
[shadowrun6-eden](https://github.com/yjeroen/foundry-shadowrun6-eden) Foundry
VTT system and turns it into the same compact format. It also provides a skill
(`shadowrun`) so the AI looks up rules there first.

**This one is partial.** Shadowrun has no free rules document, and the Foundry
system ships very little rules content:

- Included: Matrix actions, IC, combat actions, programs, Edge boosts and
  actions, skills and specializations, complex form tests, sprite powers, weapon
  and armor mods, a few qualities, status names, and some Matrix, legwork and
  optional rules notes. That's about 300 short records.
- Not included: spells, weapons, armor, cyberware, vehicles, critters, character
  creation, or the core rules chapters. The skill tells the AI to say so when
  the data doesn't have an answer.

The data comes from the `shadowrun6-eden-release-X.Y.Z.zip` file attached to
each upstream release. The zip is about 77 MB, almost all of it art.
`extract.py` fetches only the compendium packs, the English language file and
two source files (under 1 MB) with HTTP range requests. It reads the tables in
those source files as data and never runs them. If upstream changes their
layout, it stops with an error and leaves the installed data alone.

```sh
# extract from the latest release
skills/shadowrun/scripts/extract.py
# pin a specific release (release-4.0.11)
skills/shadowrun/scripts/extract.py --tag 4.0.11
# update only when a newer release exists
skills/shadowrun/scripts/extract.py --check || skills/shadowrun/scripts/extract.py
```

Nothing is written to disk except the output in `skills/shadowrun/data/` next to
the script. Pass `--out DIR` to write somewhere else. `data/VERSION` records the
release tag and asset URL. The game text belongs to Shadowrun's publishers, so,
like the HERO data, the generated data stays local and isn't committed.

### One-shot Game Master

The `one-shot` skill has an AI act as Game Master for a short one-shot adventure
using the Roll For Shoes system. It doesn't need Claude: it works with any AI
tool that reads `SKILL.md` skills (such as Claude Code or Codex CLI), and in
ChatGPT as a Custom GPT (see [Using it without
Claude](#using-it-without-claude)). It needs no extracted data. Ask the AI to
run a one-shot (or mention Roll For Shoes) and it will ask for a genre, a target
length, the number of players, and anything to keep out of the game, then each
character's name and description. Every character starts with only `Do Anything
1` and earns new skills by rolling all sixes.

It works best with a top-tier model (Claude Opus or stronger, or another
provider's most capable model). A skill can't require a model, so on a smaller
model the GM says so once at the start, suggests switching (`/model opus` in
Claude Code), and asks whether to continue anyway.

The story is hidden and discovered through play: the GM plans a secret truth,
NPCs with wants, fears and secrets, and clues, and paces the adventure to the
requested length (by the real clock when it has a shell, otherwise by roll
count). It rolls its own opposition dice with a tool before the player reports a
total, so it can't fudge them. Without a tool for rolling, it asks a player to
roll the opposition dice. Several players can share one session by writing
`Name: I do X` (`OOC:` for out-of-character talk).

When the AI can write files, each session keeps two files in a `sessions/`
directory inside the skill directory (`skills/one-shot/sessions/`), named from
the date and a slug of the adventure title:

- `YYYY-MM-DD-<slug>.gm-notes.md`: hidden GM notes (the truth, NPC secrets,
  planned beats, pacing, current state). Don't open it until the session ends.
  The GM tries to write this file without showing its contents on screen. In
  Claude Code it does this through a subagent. To avoid permission prompts that
  would show the notes, allow `Write` and `Edit` on the skill's `sessions/`
  directory in `.claude/settings.json` before playing (the GM suggests the exact
  rules when a session starts). Tools that can't hide the writes are covered
  below.
- `YYYY-MM-DD-<slug>.md`: the public session log, with the play-by-play, roll
  log, skill advancement, NPCs, final character sheets and sequel hooks.

To play a sequel, give the AI a previous session log and it imports the
characters and their skills.

#### Using it without Claude

The same `SKILL.md` works outside Claude Code:

- **Codex CLI and other skill-aware tools:** link the skill into the tool's
  skills directory and start a new session. For Codex:

  ```sh
  mkdir -p ~/.agents/skills
  ln -sfn "$PWD/skills/one-shot" ~/.agents/skills/one-shot
  ```

  If the tool can't hand file writes to a subagent that hides them, the skill
  offers two options: show GM note writes on screen (players look away), or keep
  the notes in the model's own reasoning.
- **ChatGPT (Custom GPT):** follow
  [`skills/one-shot/chatgpt-gpt-instructions.md`](skills/one-shot/chatgpt-gpt-instructions.md).
  It covers uploading `SKILL.md` as a Knowledge file and pasting the GPT
  instructions. There are no session files: the GM keeps its secrets in its own
  reasoning, and the session log appears in the chat (and as a download) at each
  scene change.

## Install the skills

```sh
./install_skills.sh
```

This symlinks `skills/pf2e`, `skills/hero`, `skills/cypher`, `skills/dnd5e`,
`skills/shadowrun` and `skills/one-shot` into `~/.claude/skills/`, for Claude Code. Pass skill names
(`./install_skills.sh pf2e`) to link only some. Extract the data first
(`one-shot` needs none). Start a new Claude Code session afterwards so the
skills load.

### Claude Code plugin marketplace

The repo is also a Claude Code plugin marketplace
(`.claude-plugin/marketplace.json`) with one plugin per skill: `cypher`,
`dnd5e`, `hero`, `one-shot`, `pf2e` and `shadowrun`. In Claude Code, add the marketplace and
then install the plugins you want:

```
/plugin marketplace add AlexHowansky/ork-gaming-skills
/plugin install one-shot@ork-gaming-skills
```

Run `/plugin` by itself to browse the plugins and pick them from a menu. To pull
in later changes, run `/plugin marketplace update ork-gaming-skills`. To add the
marketplace from a local clone instead of GitHub, pass its path: `/plugin
marketplace add /path/to/ork-gaming-skills`. The same commands also work from
the shell: `claude plugin marketplace add AlexHowansky/ork-gaming-skills`, then
`claude plugin install one-shot@ork-gaming-skills`.

The generated `data/` folders aren't committed, so the rules plugins (`pf2e`,
`hero`, `cypher`, `dnd5e`, `shadowrun`) arrive without data. `one-shot` needs none and works
right away. For the rules skills, `install_skills.sh` with data you extracted
yourself is the simpler route.

### Other AI tools

Each skill is a self-contained folder: `SKILL.md`, plus `scripts/` and `data/`
for the rules skills. The skill files refer to everything relative to their own
folder and don't depend on any one tool, so any tool that reads `SKILL.md`
skills can use them. Link or copy the folders into that tool's skills directory.
For example, for Codex CLI:

```sh
mkdir -p ~/.agents/skills
for s in pf2e hero cypher dnd5e shadowrun one-shot; do
  ln -sfn "$PWD/skills/$s" ~/.agents/skills/$s
done
```

Start a new session afterwards so the skills load. If a tool copies the skill
instead of following a symlink, copy it again after re-extracting the data.

The rules skills run their Python lookup script through the tool's shell or code
execution sandbox. Without one, the AI falls back to searching the data files
with whatever search it has, and says that it did. That works less well, because
records can be 20+ KB on a single line.

## Querying the data by hand

```sh
S=skills/pf2e/scripts/search.py
$S "Fireball"                        # full record, one field per line
$S "Red Dragon (Young)" -g pf2e      # limit to one game
$S "Goblin Warrior" -f creature-lore # creature background (opt-in file)
$S -s 'flank' -f rules               # full-text regex search, lists matches
```

```sh
H=skills/hero/scripts/search.py
$H "Blast"                           # full record, 6e first
$H ENERGYBLAST -g 5e                 # by HERO Designer id (same in both eds.)
$H "Flight" -t Vehicle6E             # one template's version
$H -s 'hit location' -f modifiers    # full-text regex search
```

```sh
C=skills/cypher/scripts/search.py
$C "Bears a Halo of Fire"            # a focus, with its tier abilities
$C "Onslaught" "Warrior"             # several at once; Warrior finds type too
$C "Blaster" --genre sci-fi          # limit to one genre's items
$C -s 'GM intrusion' -f rules        # full-text regex search
```

```sh
D=skills/dnd5e/scripts/search.py
$D "Fireball"                        # both editions, 2024 first
$D "Adult Red Dragon" -e 2014        # limit to one edition
$D "Grappled"                        # finds "Rules Glossary > Grappled"
$D -s 'opportunity attack' -f rules  # full-text regex search
```

```sh
R=skills/shadowrun/scripts/search.py
$R "Brute Force"                     # a Matrix action, with its test
$R "PAN"                             # finds "Matrix > PAN"
$R -s '.' -f edge -n 100             # list a whole category
$R -s 'link-lock'                    # full-text regex search
```


## Discord bot

A Bun/TypeScript Discord bot in `bot/` (discord.js) answers `/pf <query>`, `/sf
<query>`, `/hero <query>`, `/cypher <query>`, `/dnd <query>` and `/sr <query>`. It reads the
same data files as the skills and doesn't need Python.

`/pf` searches Pathfinder 2e. `/sf` searches Pathfinder 2e and Starfinder 2e
together, and each result says which game it's from. `/hero` searches HERO
System 6e and 5e together, 6e first, and also matches HERO Designer ids (e.g.
`ENERGYBLAST`). Its results name the edition, the template (`Main6E`,
`Vehicle6E`, ...) and the id. `/hero` is only registered if the HERO data has
been extracted. Since that data is Hero Games' copyrighted material, only offer
`/hero` on servers where that's appropriate. `/cypher` searches the Cypher
System SRD. A type, flavor, descriptor or focus can be found by its bare name
(e.g. `Warrior` finds `Type > Warrior`), and the dropdown tells apart same-named
items from different genres. `/cypher` is only registered if the Cypher data has
been extracted. `/dnd` searches the D&D 5e 2024 and 2014 rules together, 2024
first. Each result says which edition it's from, and a rules glossary entry can
be found by its bare name (e.g. `Grappled` finds `Rules Glossary > Grappled`).
Monsters with background text get a **Lore** button. `/dnd` is only registered
if the D&D data has been extracted. `/sr` searches the partial Shadowrun 6e data
and is only registered if that has been extracted. Names autocomplete as you type. Results are
private to the person who asked, with a **Share to channel** button to post
them. When a query matches several records (including the same name in both
games), a dropdown lets you switch between them. Long records page with ◀ ▶, and
creatures with background text get a **Lore** button. If no name matches, the
bot falls back to a full-text search and lists the hits. In `/hero`, the
dropdown also lists the same ability's versions in other templates.

Setup:

1. Extract the data.
2. In the [Discord developer
   portal](https://discord.com/developers/applications), create an application,
   add a bot, and copy its token (from the **Bot** page, not the Public Key). No
   privileged intents are needed.
3. Invite it with
   `https://discord.com/oauth2/authorize?client_id=<APPLICATION_ID>&scope=bot+applications.commands&permissions=19456`
   (View Channels, Send Messages, Embed Links).
4. Register the slash commands with `--sync` (below) once, and again whenever
   the command definitions change or you add or remove the HERO, Cypher, D&D or
   Shadowrun data. Global commands can take a while to appear. Set `GUILD_ID` in the env
   file to sync to a single server instantly while testing.

The bot loads all data into memory at startup, so restart the service after
`skills/pf2e/scripts/extract.py`, `skills/hero/scripts/extract.py`,
`skills/cypher/scripts/extract.py`, `skills/dnd5e/scripts/extract.py` or
`skills/shadowrun/scripts/extract.py` updates the data.

### Bun

Requires [Bun](https://bun.sh) 1.x.

```sh
cd bot
bun install
# set DISCORD_TOKEN; Bun loads .env automatically
cp .env.example .env && chmod 600 .env

# register /pf, /sf, /hero, /cypher, /dnd and /sr, then keep running
# (later runs: bun run start)
bun run sync
# also log each interaction and gateway event to the console
bun run start --verbose

bun src/bot.ts --preview "Red Dragon (Adult)"   # no Discord needed
bun src/bot.ts --preview "Laser Pistol" --sf   # same, for /sf
bun src/bot.ts --preview "Flight" --hero        # same, for /hero
bun src/bot.ts --preview "Warrior" --cypher     # same, for /cypher
bun src/bot.ts --preview "Adult Red Dragon" --dnd   # same, for /dnd
bun src/bot.ts --preview "Brute Force" --sr     # same, for /sr
bun test
bun run typecheck
```

To have `/hero` answer with only some editions, set `HERO_EDITIONS` in `.env` to
a comma-separated list from `6e`, `5e` (default: both). Lookups, autocomplete,
full-text search and the dropdown all skip the other editions.

Service: edit the paths and user in `bot/gaming-skills.service`, copy it to
`/etc/systemd/system/`, then `sudo systemctl enable --now gaming-skills`.

## Layout

```
install_skills.sh             # link skills into ~/.claude/skills
.claude-plugin/
  marketplace.json            # Claude Code plugin marketplace, plugin per skill
skills/pf2e/
  SKILL.md                    # when the AI uses the skill; record format legend
  scripts/search.py           # lookup / search tool
  scripts/extract.py          # release json-assets.zip -> data/
  data/                       # generated, not committed (see .gitignore)
    VERSION  sources.txt      # release tags; source-code abbreviations
    pf2e/*.txt  sf2e/*.txt    # one file per category, plus index.txt
skills/hero/
  SKILL.md                    # when the AI uses the skill; record format legend
  scripts/search.py           # lookup / search tool
  scripts/extract.py          # HERO Designer rules JSON -> data/
  data/                       # generated, not committed (Hero Games' copyright)
    VERSION                   # HERO Designer build the data came from
    5e/*.txt  6e/*.txt        # one file per category, plus index.txt
skills/cypher/
  SKILL.md                    # when the AI uses the skill; record format legend
  scripts/search.py           # lookup / search tool
  scripts/extract.py          # compendium release.zip (LevelDB packs) -> data/
  data/                       # generated, not committed (see .gitignore)
    VERSION                   # release tag
    *.txt                     # one file per category, plus index.txt
skills/dnd5e/
  SKILL.md                    # when the AI uses the skill; record format legend
  scripts/search.py           # lookup / search tool
  scripts/extract.py          # release zip (LevelDB, range-fetched) -> data/
  data/                       # generated, not committed (see .gitignore)
    VERSION                   # release tag
    2024/*.txt  2014/*.txt    # one file per category, plus index.txt
skills/shadowrun/
  SKILL.md                    # when the AI uses the skill; what's missing; format
  scripts/search.py           # lookup / search tool
  scripts/extract.py          # release zip (packs, language file, config) -> data/
  data/                       # generated, not committed (see .gitignore)
    VERSION                   # release tag
    *.txt                     # one file per category, plus index.txt
skills/one-shot/
  SKILL.md                    # Roll For Shoes GM instructions; no data/scripts
bot/
  src/bot.ts                  # Discord bot (discord.js): commands, components
  src/store.ts                # in-memory data, lookup/search/autocomplete
                              # (port of the skills' search.py scripts)
  src/render.ts               # record -> Discord markdown pages
  test/                       # bun test
  gaming-skills.service       # sample systemd unit
```
