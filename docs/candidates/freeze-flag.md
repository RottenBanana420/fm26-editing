# Candidate: FM's own "Freeze Attributes" person flag (macOS FM26 26.3.2)

> **Project on hiatus since 2026-12-06.** Kept as a record; see `docs/next-steps.md` before using it.

Status: UNVERIFIED. Web research done 2026-12-04; nothing here was checked against the live game.
Goal: set the game's own freeze flag on a player so FM itself stops changing his attributes, and the setting is saved with the career.

## 1. Sourced facts

### The game has a per-person freeze flag (Cheat Engine table by tdg6661)
- FM24 table, thread "Football Manager 2024 [EG/WS/STEAM] - 24.4.2", https://fearlessrevolution.com/viewtopic.php?t=26304
  - tdg6661, 2023-11-20 (page start=45): "Go to Person -> Details -> Freeze Attributes -> True." Works for players and staff (same thread, per search snippet).
  - tdg6661, 2024-06-16 (page start=240, https://fearlessrevolution.com/viewtopic.php?t=26304&start=240), answering how to unfreeze everyone in "People w/ Freeze Attributes Flag":
    `writeBit(Person+pero.Pfl2, 5) = 0 -- Remove Freeze Attributes flag`
  - So: the flag is **bit 5 (mask 0x20) of a person-level field the table calls `Pfl2`** (person flags 2), in the `pero` (person offsets) struct. The numeric offset of `pero.Pfl2` was not posted; it is inside the table (.CT in a .rar attachment, forum login needed).
- FM23 table (t=21979, page start=120), tdg6661, 2022-11-20: unfreeze via the "freeze attributes script", change `freezePersonAttributes(true)` to `false`. A user calls it "the Freeze flag".
- FM22 table (https://fearlessrevolution.com/viewtopic.php?t=18129&start=150), tdg6661, 2022-07-07: "Select Person -> Presets -> General --> Freeze Attributes ... But, the player also will not develop." Also a list "Print List -> Players w/ Freeze Attributes" (the flag is queryable per person).
- FM26 table (https://fearlessrevolution.com/viewtopic.php?t=37900, first post 2026-01-10, last edit 2026-05-27, latest attachment "FM26_26_3_0_fm.exe_upd_5_all_platforms.rar" for 26.3.0): Windows only ("No. Sorry, only for Windows."). Its first post does not list Freeze Attributes explicitly; the Person Editor presumably still carries it (inference).

### Official In-Game Editor (IGE)
- FM26 IGE player right-click menu includes "Freeze Attributes" (gamepressure, https://www.gamepressure.com/newsroom/how-to-use-fm26-in-game-editor-to-edit-players/z888bf). IGE needs "Allow use of the In-Game Editor" set when the save is created.
- Behaviour reports: FM2019 Steam thread (https://steamcommunity.com/app/872790/discussions/0/2791620581383719944): with Freeze Attributes "your player will not lose nor gain any points". FM23 Steam (https://steamcommunity.com/app/1904540/discussions/1/591759409446694037), Dribler, 2025-02-26: "tick the box. never goes down from then on".
- Counter-reports, SI FM23 bug tracker: "ATTRIBUTE FREEZING NOT WORKING" (r13377) and "Freeze attributes of in-game editor do not work" (r14319, https://community.sports-interactive.com/bugtracker/previous-versions/football-manager-2023-bugs-tracker/913_pre-game-and-in-game-editor/freeze-attributes-of-in-game-editor-do-not-work-r14319/); a reply there (per search snippet; page 403 to fetch) says that unless CA/PA are also raised, frozen attributes still revert "after a save or after in-game time goes by". SI asked for saves; no fix statement found.
- Pre-game editor: SI forum thread "Is it possible to freeze attributes in the pre-game editor?" (https://community.sports-interactive.com/forums/topic/540237-..., ~2020; snippet only) answer: "There is no freeze option in the pre game editor." So no .fmf/editor field name to search for.

### Third-party "freeze" is a different mechanism (re-writes values; NOT the game flag)
- FMRTE docs (https://docs.fmrte.com/tools/freezer/, https://docs.fmrte.com/examples/freeze-players-and-staff/): "Keep FMRTE running with the same savegame loaded"; it periodically restores captured values. Not stored in the save.
- FMLibreEditor (tozmoz) and fm-lens: put back what the game takes every 2 s while connected; state in the tool's frozen.json.
- Local: `sources/Football-Manager-27-Editor/src/.../PlayerFreezer.cs` + `FreezeRunner.Tick()` also re-applies captured raw values (tool-side). No FM27 profile field for the game flag. `sources/fm-editor` has no freeze field (ROADMAP: "Attribute freeze ... Not started").
- FM Live Editor 27 (https://www.fmscout.com/a-fm-live-editor-27.html) has a freeze option; mechanism not documented (v2.4.3 "Freeze Attributes fixed for new saves").

### Not found
- Numeric offset of `Pfl2` for any version (FM21-FM27).
- An explicit statement that the flag is in the save file, or that it stops age decline. (A flag set via the IGE that showed up again in "Print List" after reloads is implied by the FM22/FM24 Q&A — users froze players across sessions and later asked how to clear them all — but nobody states it outright.)

## 2. Inference (not sourced)
- The IGE flag is a person attribute, so it lives in the person block shared by players and staff, and is serialised with the person (all person fields are saved; the "remove the flag from everyone" questions came from long careers). Likely persists across save/reload.
- "Will not develop" + "will not lose nor gain" suggests the attribute-update routine (training/CA-fit/ageing) skips flagged people, so it should stop both CA trim and ageing decline. The FM23 bug reports suggest some path (possibly a CA-recalculation on load/save) still trims if CA is far too low: set CA/PA to 200 as well.
- Possibly the game honours the flag only when the save allows the IGE. Unknown; test on this save.

## 3. Where to look on macOS FM26

Layout relation (from verified.md + fm-editor fm26 tables): the person block is embedded in the player at a fixed distance from the staff object:
- Mac: player name 0x288 / staff 0x108, personality 0x2B8 / 0x138, DOB 0x2D0 / 0x150, UID 0x394 / staff ID 0x214 -> player = staff + 0x180.
- Win: player 0x2C8 / staff 0x140, 0x2F8 / 0x170, 0x310 / 0x188 -> player = staff + 0x188.
A person flag must therefore exist in both, at player_off = staff_off + 0x180 (Mac).

Ranked candidates (bit 0x20 = Pfl2 bit 5):
1. **Mac player 0x3A0..0x3A7** (staff 0x220..0x227). FM27 Windows profile has person/player flag bytes at Win 0x2A0 (RetirementPlanned, mask 0x01) and 0x2A1 (RetiringAfterSpell, mask 0x80); FM27 Mac has them at 0x3A0/0x3A1. verified.md's shift rule (Win 0x290-0x2A1 -> +0x100) puts the same FM26 bytes at Mac 0x390-0x3A1, i.e. right after the UID (0x394) at the end of the 0x3A8 object. This is a flags area at the end of the person block. Check bytes 0x398..0x3A7 bit 0x20 first.
2. Unmapped bytes in the person block between known fields: Mac 0x240..0x255 (before reputations), 0x260..0x287 (after CA/PA, Win 0x268..0x2C7 incl. morale at Win 0x26C), 0x2C0..0x2CF (after personality), 0x2D4..0x393 (between DOB and UID). Map each to staff by -0x180 and keep only offsets that are non-pointer, small-value bytes in both objects.

## 4. Proposed procedure

A. Statistical pre-filter (read-only, any save): for each candidate byte, count players with bit 0x20 set over all player objects (vtable MB+0x5492830) and staff (MB+0x548CDC0). In a save where nobody was frozen the freeze bit should be 0 for (almost) all ~50k people. Keep bytes whose bit 5 is 0 everywhere but whose other bits vary (a real flags byte).

B. Direct diff with the IGE (best, if the save has the IGE enabled and the DLC is owned):
  1. Pick a player, snapshot his whole 0x3A8 object (ReadMany, 30 x 32 bytes) and his sub-records if needed.
  2. In game: right-click > In-Game Editor > Freeze Attributes. Change nothing else. Snapshot again.
  3. Diff. Expect a single bit change (0x20, per the CE table). Unfreeze, confirm it clears. Repeat on a staff member and confirm it appears at staff_off = player_off - 0x180.
  4. If no change in the object itself, diff pointed sub-records (contract pointer: Win 0x330 -> Mac 0x2F0 by the -0x40 rule, unverified; and others) and then search memory for a global set/vector that gained the player pointer/UID (as FM27's retirement list does).
  Note: even without the DLC, the CE community could confirm via a Windows machine: in the FM26 CE table, add `pero.Pfl2` to the address list and read its value; map Win->Mac using verified.md shifts.

C. Without the IGE: set bit 0x20 on a candidate byte of a test player whose attributes were raised to 20 with CA 200, Continue 2-4 weeks (verified.md: trimming visible in ~2 weeks). Frozen = no ~3-point drop. Then save, quit, reload, check the bit and the values again. Test one candidate at a time and restore the byte afterwards. For ageing, use an older player (32+) over a season.

D. Write rule once found: OR in the bit (`byte |= 0x20`), never overwrite the byte; record witness and move to verified.md.

## Live test started 2026-12-04 (main session)
- Scan of 42,460 player objects: byte player+0x3A1 is a flags byte (values 0, 0x10, 0x02, 0x50, 0x40, 0x12, 0x80 ... ; FM27 Mac puts RetiringAfterSpellAtCurrentClub at 0x3A1 mask 0x80). Bit 0x20 is set on no player. Best candidate for CE table "Pfl2 bit 5".
- Staff equivalent (staff+0x221, person block = player - 0x180): bit 0x20 set on 6 of 21,734 staff. Not explained yet.
- Test: Lamine Yamal 0x3A1 0x02 -> 0x22, all outfield attributes back to 20, CA/PA 200 (snapshot tools/snapshots/yamal-before-freezeflag-*.bin). Freeze script NOT running. Pass if attributes stay 20 after 2-4 in-game weeks and after save + reload.

- 1/10/2025 (1 in-game day after setting): Yamal shows all 20s with green up-arrows; injury gone. Waiting for the 30-day check.
- RESULT 31/10/2025 (30 in-game days): FAILED. Yamal dropped from all 20s to 15s in CA-counted attributes (Aggression, Agility, Determination, Flair, Natural Fitness stayed 20; Bravery and Leadership 18). player+0x3A1 bit 0x20 is not the freeze flag (or has no effect on its own). Bit cleared again (0x22 -> 0x02).
- Next candidates: other unset bits in person flag bytes (0x3A0 bit 0x10, 0x3A4 bits 0x02/0x20, 0x3A0 bit 0x20 set on 1 player), and staff 0x221 bit 0x20 (set on 6 staff: identify them).

## Research round 2 (2026-12-04, web + local files only; game not touched)

### A. Sourced facts

**A1. FMRTE's freezer rewrites values from outside the game. It sets no game flag.**
- docs.fmrte.com/tools/freezer/ and /examples/freeze-players-and-staff/ (read 2026-12-04): "Ongoing freezing requires FMRTE running with the same savegame loaded." "Keep FMRTE running with the same savegame loaded for the Freezer to work." "Unfreezing stops FMRTE from maintaining their values." Options: per-attribute "Attributes to freeze" and "Attributes that can increase" (increase allowed, decrease reverted). Neither page mentions an in-game flag.
- BraCa (FMRTE admin), 2021-11-27, https://www.fmrte.com/forums/topic/9340-the-freezer-just-got-worse/: "from time to time, FMRTE will restore those attributes to the value they had when the player/staff was frozen."
- Six (FMRTE staff), 2022-11-04, https://www.fmrte.com/forums/topic/9872-player-freeze-option/: "fmrte must be running for the player to remain frozen!" and "if fmrte is not on the player will regress again".
- The FMRTE "freeze ball / snowflake" in Personal Details is the same FMRTE freezer. Bug r828 (FM24, Aaron1, 2024-02-23) reports all-20s falling to 15–16 after 6–8 games while it was on. No FMRTE doc, changelog or forum post found exposes the game's own Freeze Attributes flag.

**A2. The game flag's offset, from a public CE table (tdg6661 / "Figment; tdg6661")**
- File: `football_manager_2024_24_4_0_upd_13_fm.exe_all_platforms.CT` (zip entry dated 2024-05-01), downloaded without login from https://www.gamepressure.com/download/football-manager-2024-cheat-table-ct-for-cheat-engine-v1052024-m/za14b0c ("v.1052024"). The CT is plain XML. The offset tables are in the embedded file `FMCETableEnums.lua` (CE Ascii85 + zlib, then Lua 5.3 bytecode from `encodeFunction`). The constants were read by parsing the bytecode. Nothing was run.
- CT entry "Freeze Attributes": `VariableType Binary, BitStart 5, BitLength 1, Address ptrPerson, Offset pero.Pfl2`. The "People w/ Freeze Attributes Flag" script uses `readBit(Person+pero.Pfl2, 5) == 1`.
- Windows FM24 24.4 person struct `pero` (offsets from the person base; `Person+0xC` = ID):
  | name | off | CT meaning |
  |---|---|---|
  | Prtd | 0x0C | retire date |
  | Pfl1 | 0x19 | flags 1: bit 4 Female, bit 7 Retiring After Spell At Current Club |
  | Pdob | 0x44 | DOB |
  | Pfln / Pfna / Psna / Pcna | 0x48 / 0x58 / 0x60 / 0x68 | full name, first/last/common name |
  | Pnti | 0x70 | nationality |
  | Pada | 0x78 | personality (Pada+4 = Professionalism; script "Professionalism Hacked" tests ==127) |
  | Pjoi | 0x14C | Joined To Current Team Date |
  | Pcnj | 0x150 | Moved To Based Nation Date |
  | **Pfl2** | **0x162** | **flags 2: bit 5 = Freeze Attributes** |
  | Piap | 0x164 | International Apps (goals at +2) |
  | Puia | 0x165 | Youth Apps (goals at +2) |
  | Pcgv | 0x1D0 | guide value / transfer value (+4) |
  Human-manager struct `mano` has its own Pfl1/Pfl2 at 0x404/0x405 (unlockables such as Squad Registration Anytime). That is a different field.
- No FM25, FM26 or FM27 table could be read without logging in. The FM26 table (fearlessrevolution t=37900; sortitoutsi 76008; vgtimes 93436, which downloads only via a Telegram bot) needs a login, or the site blocks scripted access. GitHub code search for `Pfl2`, `pero.Pfl2` and `freezePersonAttributes` found nothing. The only public FM CT on GitHub (xAranaktu/FM21-Cheat-Table, 2021) has no freeze field.

**A3. What the IGE freeze does**
- Freddie Sands (SI staff), FM20 thread "Freeze player attributes not working", https://community.sigames.com/topic/504236-freeze-player-attributes-not-working/ (~Nov 2019, from a search snippet; the page is behind Cloudflare): "If the resulting Current Ability of a player is above 200 following attribute changes then the game will autocorrect them such that their Current Ability becomes 200 immediately, regardless of whether Freeze Attributes is set." SI could not reproduce frozen attributes drifting otherwise.
- FM23 bug r14319 (Feb 2023, snippet): freeze "now seemed to work", but unless CA and PA are also raised, attributes still drop "after a save or as in-game time passes". FM23 r13377: "I reloaded and applied attribute freezing but it happened again." SI asked for saves; no resolution was posted.
- SI GD thread 576808 (~Jul 2023, snippet): a user says all 20s with CA 1 / PA 1 and frozen "will still be a superhuman player". Another says the game readjusts attributes "unless you click Freeze Attributes".
- FM19 Steam (2791620581383719944) and FM23 Steam (591759409446694037, 2025-02-26): frozen players "will not lose nor gain", "never goes down". tdg6661 (FM22 thread, 2022-07-07): frozen players "will not develop".
- No source says outright that the flag survives save/reload. The flag is a person field, so it is serialised with the person (inference; consistent with users asking how to unfreeze everyone in long careers). No source mentions ageing specifically. "Will not lose nor gain any points" implies ageing decline is stopped too.

**A4. CA/PA above 200**
- CA/PA are i16 (verified.md: CA u16 0x25C, PA i16 0x25E). FM17 Steam thread 1291816880502734973 (General Jedai, 2017-05-22): editors allow up to 32767; all 20s need about 260–280 CA.
- FMRTE 14 thread page 29, https://www.fmrte.com/forums/topic/4340-.../page/29/: luizclaudiobfr (2013-12-26): with CA or PA above 200 a frozen player "appear[s] to be frozen but they're not actually frozen ... the player's attributes drops a lot". greyfox (2013-12-27): with CA/PA above 200 "the stats will not increase", with orange arrows.
- FMRTE cheat-codes thread 10512 (Chas, 2021-11-29): "PA up to 255" let players develop past 200 CA in older FM versions; untested on FM22. No crash report is tied to CA/PA above 200. The crash reports are about Condition/Sharpness above about 12750.
- Nothing found for FM24–FM26 on whether the trim honours CA above 200 or clamps it.

**A5. Other game-side levers**
- Negative PA (-1…-10, -15, -95) only exists in the pre-game database. At game start it becomes a fixed random PA (sortitoutsi 75752 / 67526; SI 368092). It has no in-game meaning, so it is not a freeze.
- Professionalism raw 127 (FMRTE thread 10512, 2022-05; tdg table lists "People w/ Professionalism Hacked"): faster development. It does not stop decline.
- No public "development stopped" person flag was found other than Pfl2 bit 5.

### B. Mapping Pfl2 to macOS FM26 (inference, strong)
The FM24 neighbourhood of Pfl2 (dates, then flags, then caps) is intact in Yamal's snapshot `tools/snapshots/yamal-before-freezeflag-055808.bin`:
| FM24 field | FM24 off | distance to caps | Mac player off | Yamal bytes | reading |
|---|---|---|---|---|---|
| Pjoi Joined Team Date | 0x14C | -0x18 | 0x364 | b6 00 de 07 | 182/2014 = 1 Jul 2014 (joined Barcelona academy 2014) |
| Pcnj Moved To Based Nation | 0x150 | -0x14 | 0x368 | c2 00 d7 07 | 194/2007 = 13 Jul 2007 = his birth date (native) |
| **Pfl2** | 0x162 | -0x02 | **0x37A** | **00** | bit 5 clear |
| (Pfl2+1, unknown) | 0x163 | -0x01 | 0x37B | c0 | flags-like (staff: 00/40/C0) |
| Piap caps | 0x164 | 0 | 0x37C | 15 00 | 21 caps (verified) |
- FM24 Pfl1 bit 7 "Retiring After Spell" = FM27 Mac 0x3A1 mask 0x80 (Football-Manager-27-Editor offsets/27.1.0+2505117-mac.json), and Pfl1 bit 4 "Female" fits the 0x10/0x50 values seen at 0x3A1. So **0x3A1 is Pfl1, not Pfl2**, and the failed test set Pfl1 bit 5 (meaning unknown). That explains the failure.
- Staff (person block = player - 0x180): **staff+0x1FA** (caps at staff+0x1FC confirmed in the 57 staff snapshots under `tools/snapshots/staff-20261204-055314/`; +0x1FA is 00 in all 57, +0x1FB is 00/40/C0).
- No known field claims Mac 0x378–0x37B (fm-editor fm26, FM27 Mac json).
- Caveat: the trim seen in verified.md is the CA-fit. Per Freddie Sands, all 20s at CA 200 is "CA above 200" and may be cut back to fit CA 200 even with the flag. That cut happens at least on IGE edits. Whether the periodic trim also ignores the flag is unknown; the SI GD 2023 claim (CA 1, all 20s, frozen, stays) says it does.

### C. Ranked next experiments
1. **Read-only scan** (any time): over all players (vtable MB+0x5492830) histogram bytes 0x378, 0x379, 0x37A, 0x37B. Do the same for staff (MB+0x548CDC0) at +0x1F8..+0x1FB. Expect 0x37A bit 0x20 = 0 for (almost) everyone. Players listed by the scan with 0x37A != 0 would show other Pfl2 bits.
2. **Flag test on Yamal** (snapshot first): restore all outfield attributes to 20, CA=PA=200, then `player+0x37A |= 0x20` (00 -> 20). Leave 0x37B alone. Continue 30 days. Pass = no ~3-point trim. Then save, quit, relaunch, reload: re-read 0x37A (expect 0x20) and play 30 more days.
   - If it fails with all 20s, repeat on a player whose edited attributes still fit CA 200 (for example +2 on a few attributes of a CA 150 player, CA left at 150). This separates "flag ignored" from "over-200 autocorrect overrides flag".
3. If 2 passes: **unfreeze check** (`&= ~0x20`, trim resumes) and **staff check** (staff+0x1FA |= 0x20 on a coach with raised attributes).
4. **Ageing test**: a 33+ player with the flag set, played past the season's decline window (until 1 Jan or later). Compare to an unflagged control of the same age.
5. **Mass apply**: for each target player, verify vtable + UID, then `byte[0x37A] |= 0x20`. Never overwrite the whole byte. Record the list for rollback.
6. **If the IGE DLC is owned**: freeze one player via right-click > In-Game Editor > Freeze Attributes and diff the 0x3A8-byte object. This confirms 0x37A bit 0x20 directly.
7. Lower priority: CA=PA=300 (`2C 01` at 0x25C and 0x25E) on a throwaway player with all 20s, no flag. The 2013 reports suggest the trim still happens, with some risk of instability.
8. Fallback if no game flag works: a freeze loop inside the injected plugin (re-apply captured raw attributes every few seconds, list stored per save). This is FMRTE's method run in-process, with no external tool to keep running.

## Live test 2 (main session, 2026-12-04, game date ~31/10/2025)
- Distribution of player+0x37A over 42,460 players: 0x00 x26,770, 0x10 x15,602, 0x12 x81, 0x02 x7. Bit 0x20 is never set: consistent with an unused freeze flag.
- Test player: Hamza Abdelkarim (uid 2000402287, born 2008, CA 107 / PA 154, attribute byte sum 2136): 0x37A 0x00 -> 0x20.
- Control: Jofre Torrents (uid 2000297306, born 2007, CA 118 / PA 155, sum 2599): untouched.
- Snapshots: tools/snapshots/freezetest-hamza-*.bin, freezetest-jofre-*.bin.
- Pass if after ~30 in-game days Hamza's attributes and CA are unchanged while Jofre's moved. Then test on all-20s Yamal (freezer stopped) and across save + reload.
- Yamal stays on tools/freezer.py meanwhile (not part of this test).

### Result of live test 2 (read 2026-12-04, game date 30/11/2025): PASS
- Hamza (0x37A = 0x20): CA/PA 107/154 unchanged, attribute byte sum 2136 -> 2136, **no raw byte changed at all**.
- Jofre (control): CA/PA unchanged, sum 2599 -> 2580, 19 attributes each down 1 raw (Crossing, Finishing, Heading, Passing, Tackling, First Touch, Corners, Free Kicks, Penalty Taking, Composure, Off The Ball, Positioning, Teamwork, Vision, Work Rate, Agility, Pace, Stamina, Strength).
- Conclusion: player+0x37A bit 0x20 stops attribute change for a player whose attributes fit his CA. One test pair; still open: all-20s/CA 200 (test 3), survives save + reload, unfreeze.

## Live test 3 (started 2026-12-04, game date 30/11/2025)
- freezer.py stopped. Lamine Yamal (uid 2000256231) at all 20s, CA/PA 200/200: 0x37A 0x00 -> 0x20. Snapshot tools/snapshots/freezetest-yamal-20261204-064330.bin.
- Pass if after ~30 days his attributes are still 20 (raw 100) with no freezer running.

### Result of live test 3 (read 2026-12-04, game date 30/12/2025): PASS
- Yamal (0x37A = 0x20, all 20s, CA/PA 200, no freezer): 0 attribute bytes changed over 30 days; screen shows all 20s.
- Hamza (flag since 31/10): still 0 changes after 2 months. Jofre (control): 20 attributes moved by 1 raw.
- The game itself set Jofre's 0x37A 0x00 -> 0x10 during the month: bit 0x10 is a game-managed flag. Always `|= 0x20` / `&= ~0x20`, never write the whole byte.
- Still open: survives save + quit + reload; clearing the bit lets attributes move again.

### Save + quit + reload (2026-12-04, game date 30/12/2025): PASS
After save, quit, relaunch (PID 45370), load: Yamal 0x37A = 0x20 (all 20s, CA/PA 200), Hamza 0x37A = 0x20 (unchanged). The flag is stored in the save file. Remaining: unfreeze (`&= ~0x20`) lets attributes move again; staff equivalent (staff+0x1FA).
