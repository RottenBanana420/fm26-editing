# Verified facts: FM26 on macOS (Apple Silicon)

> **Project on hiatus since 2026-12-06.** Kept as a record; see `docs/next-steps.md` before using it.

Everything here was checked against the live game. Unverified ideas go in `docs/candidates/`; move a fact here only after a live check, and record the witness (who or what it was checked on).

Build: FM26 26.3.2+2329565 (macOS, Apple Silicon). Project on hiatus since 2026-12-06: nothing here has been checked against any later build.
`MB` below = load address of the `game_plugin` image (see `fmmem.Game.module("game_plugin")`). Addresses of objects change every launch; offsets and vtable RVAs do not.

## Access
- Plugin `build/libfm26editor_plugin.dylib` (fm27_helper.c built with -DFM27_PLUGIN) is loaded with DYLD_INSERT_LIBRARIES by `launch-fm26-with-editor.sh`. It listens on `$TMPDIR/fm27editor-<pid>.sock`. Works with SIP on.
- The plugin serves ONE client at a time. A second client blocks until the first disconnects. A killed shell can leave its python child alive holding the socket: check `ps -eo pid,etime,command | grep -i python`.
- ReadMany (op 13): at most 1024 reads of at most 32 bytes each.
- The game builds its entity data only once a save is loaded.

## Module
- game_plugin segments: __TEXT 0x0, __DATA_CONST 0x5334000 (size 0x1F0000), __DATA 0x5524000 (size 0x48000), __LINKEDIT 0x556C000.
- The Windows-style static entity arrays are NOT in __DATA on macOS (scan of __DATA for vector begin/end pairs found no player list). Entities are found via vtables or name strings instead.

## Strings and names
- FM string = `[u32 length][UTF-8 bytes]`, pointed to directly.
- Name sub-record: an entry whose first qword points at an FM string. Persons hold pointers to these entries.
- Finding a person by name: find the FM string -> pointers to it (name entries) -> pointers to the entries (fields in person records). Use `heap.find_strings_fast` + `heap.find_ptrs_fast` (numpy, ~1 min per pass over ~4 GB).

## Player (object size 0x3A8, vtable RVA 0x5492830)
Witness: Lamine Yamal, 2026-12-04 (values matched his in-game profile).
| Field | Offset | Encoding |
|---|---|---|
| vtable | 0x000 | MB + 0x5492830 |
| team pointer | 0x128 | -> team; team+0x30 -> club |
| positions (15 x u8, GK SW DL DC DR DM ML MC MR AML AMC AMR ST WBL WBR) | 0x148..0x156 | 1..20 direct (read 2026-12-04: Pedri MC 20 DM 16, Cancelo DL/DR 20 WBL/WBR 18, Bardghji AMR 20; `fm.py position` writes them) |
| attributes | Windows FM26 offset - 8 (table in `fmlib/fmmem.py` ENCODED) | stored = shown*5 (raw 0..100) |
| home / current / world reputation | 0x256 / 0x258 / 0x25A | u16 |
| CA / PA | 0x25C / 0x25E | u16 / i16 |
| full name | 0x288 | FM string ptr |
| first / last / common name entry | 0x298 / 0x2A0 / 0x2A8 | name entry ptr |
| personality (Adaptability, Ambition, Loyalty, Pressure, Professionalism, Sportsmanship, Temperament, Controversy) | 0x2B8..0x2BF | 1..20 direct |
| date of birth | 0x2D0 | u16 day-of-year (1-based), u16 year |
| UID | 0x394 | u32 (Yamal 2000256231) |
| height (cm) | 0x226 | u16 (Yamal 180 = 1.80 m in game) |
| international caps / goals | 0x37C / 0x37E | i16 (Yamal 21 / 6, matches profile) |
| value / asking price | 0x22C | i32, pounds (Yamal 270,000,000; game shows $326M–$365M; medium confidence) |

### Player traits, injuries, bans
Witness: Lamine Yamal 2026-12-04.
| Field | Offset | Encoding |
|---|---|---|
| traits (PPMs) | 0x308 | u64 bitmask, bit = PPM id - 1 (Yamal: 5 bits set = 5 traits on profile: bits 11, 14, 35, 51, 58) |
| injury holder | 0xF0 | ptr -> holder; holder+0x00/+0x08 = begin/end of a vector of pointers to 0x38-byte injury records |
| injury record | type ptr +0x08 (type name = FM string at type+0x18), min days u16 +0x28, extra days u16 +0x2A, treatment u8 +0x30 | Yamal: "torn medial meniscus", 62 + 43 days, matches profile |
| injury list cross-check | | Barcelona read: Balde, Christensen, Raphinha injured; game shows Balde "Sprained knee", Raphinha "A double hernia" (Christensen not checked) |
| bans | holder+0x18 / +0x20 = begin/end of a vector of pointers to ban records | Yamal: 0 bans; the profile line "3 bookings from ban" means 3 yellows away from a ban |

Heal (CONFIRMED in game 2026-12-04: Yamal's torn meniscus disappeared after Continue and he played the next match): write holder+0x08 = holder+0x00 (empties the injury list; records are not freed), sharpness 0x250 = 10000, jadedness 0x252 = 0, condition 0x254 = 10000. Snapshot in snapshots/2026-12-04/yamal-heal-*.json.

### Player contract (sub-record, pointer at player+0x2F0 = Windows 0x330 - 0x40)
Witness: Lamine Yamal 2026-12-04. Sub-record offsets are the same as Windows FM26 (fm-editor).
| Field | Contract offset | Encoding |
|---|---|---|
| weekly wage | 0x20 | u32, pounds (Yamal 280,867/wk; game shows $19.72M p/a, so ~1.35 USD/GBP) |
| contract type | 0x26 | u16 (1) |
| expiry date | 0x48 | day-of-year, year (181/2031 = 30/6/2031, matches) |
| squad status | 0x54 | u8 (2 = Important Player; Windows notes: 3 Regular Starter, 4 Squad Player) |
| squad number | 0x5D | u8, 255 = none (10, matches) |
Contract signed date at 0x44 read (6844, 2025): not a valid day-of-year, so that field is not confirmed.
Currency: money is stored in pounds; the game displays dollars at about 1.35 (value 270M -> shown $326M–$365M range).

Yamal attribute read on 2026-12-04 after the CA trim matched his profile screenshot value-for-value (all 54).

### Witness values for checks still to do (Yamal, game date 30/9/2025)
Injured (torn medial ligament, out), suspended (3 bookings, 1-match ban), Happy (7 positives, 0 negatives), personality Model Citizen, 5 traits: Curls Ball, Uses Outside Of Foot, Tries Tricks, Runs With Ball Often, Cuts Inside From Right Wing. Candidate reads not yet confirmed: condition +0x254 = 8150, sharpness +0x250 = 6932, morale +0x264 = 14.

## Staff (vtable RVA 0x548CDC0)
Witnesses: Pepe Conde (fitness coach, Fitness 18), Marcus Sorg, 2026-12-04. Attribute values awaiting user confirmation against the in-game profile.
| Field | Offset | Encoding |
|---|---|---|
| vtable | 0x000 | MB + 0x548CDC0 |
| tactical style / board prefs, Authority (0x14), Working with Youngsters (0x1C) | 0x10..0x29 | 1..20 direct |
| coaching/judging/medical/data attributes, Determination (0x1D) | 0x1D, 0x2B..0x43 (same offsets as Windows FM26) | shown = (raw+2)//5 |
| home / current / world reputation | 0xD4 / 0xD6 / 0xD8 | u16 |
| CA / PA | 0xDA / 0xDC | u16 |
| full name | 0x108 | FM string ptr |
| first / last / common name entry | 0x118 / 0x120 / 0x128 | name entry ptr |
| personality (same order as player) | 0x138..0x13F | 1..20 direct |
| date of birth | 0x150 | day-of-year, year |
| job pointer | 0x170 | -> job; job+0x10 -> team; job+0x26 u16 job code |
| staff ID | 0x214 | u32 |
Equals the FM27 macOS editor's staff offsets (Jackhamerp24, offsets/27.1.0+2505117-mac.json).
All staff objects of this vtable: scan memory for the qword MB+0x548CDC0 (21,734 objects in this save).

## Club / team
Witness: Barcelona, 2026-12-04. Club layout and sub-records are IDENTICAL to Windows FM26 (fm-editor `src/fields/fm26/club.rs`); use those offsets as-is.
Club vtable RVA 0x54A6CF8; team vtable RVA 0x54CD248.
| Field | Offset | Encoding / Barcelona value |
|---|---|---|
| club UID | club+0x0C | u32 (1708 = `Ttea` in the user's profiles.xml) |
| name / full name | club+0xC8 / +0xC0 | FM string ("Barcelona") |
| info sub-record | club+0x100 -> | abbreviations +0x00/+0x08/+0x10 ("FCB","FCB","BCN"), year founded u16 +0xD0 (1899), season tickets i32 +0xB8 (45000) |
| facilities (info) | training +0x123 (20), youth facilities +0x118 (19), youth academy +0x119 (16), youth coaching +0x124 (20), youth recruitment +0x125 (20) | u8 1..20 |
| supporter mix (info) | +0xFE..+0x103 hardcore, core, family, fair-weather, casual, other | u8 %, sums to 100 (5,21,22,20,5,27) |
| finance sub-record | club+0x150 -> | balance i32 +0x14 (11,503,210 pounds), avg ticket f32 +0x18 (64.8), avg season ticket f32 +0x1C (583.3) |
| budget sub-record | finance+0x48 -> | transfer budget +0x04, transfer remaining +0x08 (both 17,284,136), wage budget +0x0C (4,347,543); +0x10 same as wage budget, +0x14 227,335,488 unknown |
| stadium sub-record | club+0xB0 -> | nickname FM string +0x90 ("Los culés"), attendance avg/min/max i32 +0x68/+0x6C/+0x70 (70000/45000/90000) |
| home stadium | team+0x78 -> | name FM string +0x40 ("Camp Nou") |
| first team -> club | team+0x30 | |
| club reputation candidate | team+0xA8 | i16 (9098), not confirmed |
Money (CONFIRMED 2026-12-04 at game date 31/10/2025, read while the Finances screen was open and the game paused):
- Display rate: 1.35082 USD per GBP (Yamal wage and club balance both reproduce the screen to the dollar). Money is stored in pounds.
- Finance object (club+0x150 ->), FM27 Mac offsets + 8:
| Field | finance+ | Value (pounds) | Screen |
|---|---|---|---|
| balance | 0x14 (i32) | 2,056,680 | $2,778,214 |
| transfer budget remaining / available | 0x7CC (i32) | 21,592,243 | $29.16M available |
| transfer budget (season, start) | 0x7D0 (i32) | 17,284,136 | not on screen; candidate |
| wage budget per week | 0x810 (i32) | 4,302,382 | $302,211,698 p/a (x52x1.35082) |
| wages used per week | 0x81C (i32) | 4,308,939 | $302,672,280 p/a |
| transfer spent this season | 0x4D4 (i32) | 15,853,152 | $21.5M spent (rounded) |
| sponsorship income | 0x568 (i32) | 215,196,791 | $290,693,118 |
- The "budget" sub-record at finance+0x48 does NOT hold the live budgets (its values did not move for a month); ignore it for edits.
- To give a club money: write pounds = dollars / 1.35082 to finance+0x14 (balance), +0x7CC (transfer available), +0x810 (weekly wage budget = yearly / 52).

## Squads and moves (read-only checks, 2026-12-04)
- Team squad list: team+0x38 / +0x40 / +0x48 = begin / end / capacity of a vector of player pointers. Barcelona first team: 31 entries, capacity 31 (full, no free slot), all with the player vtable. Barcelona second team: 49, capacity 49.
- The first-team list = the 26 players whose player+0x128 is the first team, plus the 5 loaned-out players (ter Stegen -> Girona, Iñaki Peña -> Elche, Ansu Fati -> AS Monaco, Ander Astralaga -> Granada, Héctor Fort -> Elche). A loaned-out player's +0x128 points to the borrowing club's team and his loan holder player+0x2F8 is non-null; he stays in the parent squad list.
- Player+0x130 = parent team (Yamal: Barcelona first team). Contract+0x10 and +0x18 = team / senior team (both the first team for Yamal).
- Contract+0x57 = transfer/loan status flags (candidate meanings from FM27: 0x01 transfer listed, 0x02 loan listed, 0x08 by request, 0x10 not for sale, 0x40 not for loan). Yamal 0x40; loanees 0x00.
- Contract+0x57 bit 0x40 = "Loan Status: Unavailable" (CONFIRMED: Yamal 0x40 shows Transfer Status "Not set", Loan Status "Unavailable", game 30/11/2025). Also 0x40: Jofre Torrents, Marc Bernal, Pau Cubarsí.
- Game already had Robert Lewandowski at +0x57 = 0x01, +0x50 = bc 1a e9 07, +0x58 = 5 (expected transfer listed; screen not checked yet). The u16 0x1ABC: low 9 bits = 188 = 7 Jul, high bits unknown (same value as contract+0x44).
- Transfer listed (CONFIRMED 30/11/2025): +0x57 bit 0x01 with +0x50 = date, +0x58 = 5 showed "Transfer Status: Listed" on Abdul Aziz Issah; Lewandowski (game-set 0x01) shows Listed / "Lst". Undo (done) = clear bit 0x01, +0x50 = 01 00 6C 07, +0x58 = 0. Original test: Abdul Aziz Issah contract 0x61f335e60 set +0x57 0x00->0x01, +0x50 = 334/2025, +0x58 = 5 (snapshot snapshots/2026-12-04/translist-issah-contract-20261204-064330.bin). Undo: write the snapshot bytes 0x50..0x58 back.
- Squad status contract+0x54 (CONFIRMED on screen 30/12/2025): 2 Important Player (Yamal), 3 Regular Starter (de Jong, Olmo, Eric García, Koundé, Balde), 4 Squad Player (Araujo), 5 Impact Sub (Lewandowski), 7 Fringe Player (Pedri, Raphinha), 11 Future Prospect (Jofre). Seen, label unknown: 1 (Ferran, Issah), 10 (young: Hamza, Bardghji, Bernal, Fort, Astralaga), 15 (Joan García), 20 (goalkeepers ter Stegen, Szczęsny, Peña), 22 (Ansu Fati); others 1,3,4,5,7,10,15,20 not yet matched to labels.
- Dates: u16 day-of-year is 1-based (Hamza born 1/1/2008 reads 1/2008; Yamal 13/7/2007 reads 194/2007).
- Moves are planned in docs/candidates/transfers.md. Because both Barcelona squad lists are full (size == capacity), moving a player INTO Barcelona needs a bigger list allocated with the game's own allocator; moving OUT needs no allocation.

## Human manager (the user)
Witness: Kusai Hajuri, 2026-12-04, checked against `~/Library/Application Support/Sports Interactive/Football Manager 26/cloud/profiles/profiles.xml`.
- Found at: managed team + 0x80 -> manager object (vtable RVA 0x54B5B88). Barcelona first team -> Kusai Hajuri.
- Attributes, reputation, CA/PA sit at the normal staff offsets (manager+0x10..0x43, +0xD4..+0xDC): Defending 5, Fitness 10, Set Pieces 6, Goalkeeping 5 = profile Nchd/Nchf/Ncsp/Npgs; current reputation 6500 = profile `repu`; CA/PA 90/200.
- Identity fields sit at normal staff offset + 0x350 (same shift fm-editor documents for Windows): full name +0x458 ("Kusai Hajuri"), first/last name entries +0x468/+0x470, personality +0x488, date of birth +0x4A0 (55/1980 = 24/2/1980 = profile Pdob), ID +0x564 (2002081479), job +0x4C0.
- Candidate, not tested: unlockable flags u32 at +0x3FC (currently 0; FM27: 0x1 all players interested, 0x2 unsackable, 0x100 registration anytime, 0x200 squad numbers anytime); manager style bytes +0x42D..+0x433.

## Game behaviour
- Attributes above what CA supports are trimmed, all CA-counted attributes by about the same amount (Yamal: all 20s at CA 200 became ~17s in 2+ in-game weeks; attributes lowered by hand dropped by the same ~3 points).
- Not trimmed: Right Foot (stayed 20; Left Foot lost 1), Composure, Flair, Determination, Natural Fitness, Aggression, hidden attributes (Consistency, Important Matches, Versatility, Injury Proneness, Dirtiness), personality, CA/PA.
- Edits take effect in memory at once; FM's screens refresh after Continue; they reach the save file when the user saves.

## Freeze flag (CONFIRMED 2026-12-04, test pair)
player+0x37A bit 0x20 freezes attributes: flagged Hamza Abdelkarim unchanged over 31/10-30/11/2025 (no byte changed); unflagged control Jofre Torrents lost 1 raw on 19 attributes. Set with read-modify-write (`|= 0x20`), never overwrite the byte. All-20s at CA 200 also holds (Yamal, 30/11-30/12/2025, no freezer: 0 bytes changed). Survives save + quit + reload (stored in the save file, checked 30/12/2025). Open: unfreeze. The game sets bit 0x10 in the same byte itself. Details: docs/candidates/freeze-flag.md.

## Unfreeze (test started 30/12/2025)
Lamine Yamal 0x37A 0x20 -> 0x00 at 30/12/2025 (all 20s, CA/PA 200; snapshot snapshots/2026-12-04/yamal-before-unfreeze-20261230.bin). RESULT 30/1/2026: trim returned (32 of 54 attributes 100 -> 77, screen 15s; Aggression, Agility, Natural Fitness, Determination, Flair stayed 20). Bit 0x20 is the freeze, both ways. Yamal then restored from the snapshot and re-frozen (0x37A = 0x30; game had set 0x10).

## Morale candidate (30/12/2025)
player+0x264 u8 tracks the Happiness list: Delighted 15-16, Very Happy 13-15, Slightly Happy 10, Very Unhappy 5 (Marc Casadó). Exceptions: Cancelo/Issah 14 but Content, Astralaga 15 but Slightly Unhappy, so happiness also depends on something else. +0x265 i8 looks like a trend (Casadó -6, others -3..0). Test FAILED: Casadó +0x264 5 -> 16 did not change the screen (still Very Unhappy next day); after a month he read 2 and showed Devastated, Yamal read 20 (Delighted). So +0x264 reflects happiness but the game recomputes it from his reasons (positives/negatives, e.g. 'wants to leave for playing time'); writing it alone does nothing lasting. Real happiness edit needs the reasons list (not yet found).

## Tactical familiarity (7 category bars CONFIRMED 2026-12-04; Position/Role bars pending)
player+0xF8 -> holder = a run of 0x100-byte blocks (16+ per player); block 0 = the tactic in use (it held our 100% writes; other blocks keep familiarity with other tactics, untouched).
Block + i*0x20 (i = 0..6): vector begin/end/cap of u32 cells; +0x18 = area number i (checked before every write). Cell bits 0-13 = value x100, higher bits kept. FM27 editor names: Passing Style, Build Up, Chance Creation, In Possession Shape, Line of Engagement, Pressing Intensity, Pressing Trap/Out of Possession Shape; FM26's panel calls the bars Mentality, Passing Style, Creative Freedom, Trigger Press, Marking, Tempo, Width (mapping per index unknown).
Block + 0xE0: vector of 0x10-byte Position/Role entries, one per position/role the player has played in the tactic (u16 code at +0, u16 value x100 at +0xE). FM27 editor (= FMRTE preset) writes 10000 there too. Block + 0xF8: u32 date (0x076C0001 = never).
RESULT 27/7/2025 (main save, areas 0-5 written): all 7 category bars full (Marking was Accomplished); In Possession Position/Role stayed Accomplished, Out of Possession ~90%.
Second write 2026-12-04 (area 6 + role entries, 554 values): awaiting the user's check of the two Position/Role bars.
Values drift back slowly (100% -> 98% after two in-game days); rerun `fm.py tactics` when needed.
