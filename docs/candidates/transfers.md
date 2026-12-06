# Moving players: FM26 26.3.2 macOS (unverified candidates)

> **Project on hiatus since 2026-12-06.** Kept as a record; see `docs/next-steps.md` before using it.

Offline research only. Nothing here was read from the running game. Sources:
- FM27 editor (Jackhamerp24) `sources/Football-Manager-27-Editor/src/Fm27Editor.Core/Transfer/*`, `Players/Loan*.cs`,
  `Players/FutureTransfer*.cs`, `Memory/GameVectorAllocator.cs`, `Game/GameSession.cs`, offsets `offsets/layouts/macos.json` and
  `offsets/27.1.0+2505117-mac.json` (all "FM27 Mac" offsets below).
- fm-editor `docs/fm27/memory-layout.md` (listing date/code), `docs/fm26/memory-layout.md`.
- FMRTE docs (docs.fmrte.com/players/transfers), SI forum and FMScout notes on the official IGE.

Prediction rule (same as `player.md`): FM26 Mac player, contract, team and club offsets = FM27 Mac. Club **finance**
fields = FM27 Mac + 8 (verified for balance, transfer remaining, wage budget, wages used, spent this season).
Vtable RVAs and global RVAs are NOT shared: FM26 values are listed as "read from a live object" steps.

## 0. Building blocks every move uses

| Item | FM27 Mac | Predicted FM26 Mac | Notes |
|---|---|---|---|
| player -> playing team | player+0x128 | **0x128** (verified) | team the player trains/plays with (first team, B team, or loan club) |
| player -> "parent team" | player+0x130 (= playerTeam+8) | **0x130** | written by Free agent and Loan create; FM27 notes say it holds non-team objects for ~1/3 of players, so never trust it without a team-vtable check |
| player person anchor | player+0x388 | **0x388** | contract+0x08 points here (UID 0x394 verified next to it) |
| player -> contract | player+0x2F0 | **0x2F0** (verified) | 0 = free agent |
| player -> loan holder | player+0x2F8 | **0x2F8** | holder (0x20 bytes) -> [holder+0] = loan contract |
| player -> offer IDs vector holder | player+0x2E0 | **0x2E0** | i32 IDs of offers concerning him |
| player -> future transfers/offer links | player+0x2E8 | **0x2E8** | vector of 72-byte links |
| joined club / joined date | player+0x364 / +0x368 | **0x364 / 0x368** | FMRTE writes "today" to both (`[u16 doy][i16 year]`, no flag bits) |
| team -> club | team+0x30 | **0x30** (verified) | |
| **team squad vector** | team+0x38 begin / +0x40 end / +0x48 capacity | **0x38/0x40/0x48** | vector of player pointers (8 bytes each) |
| team head coach / captain / vice | team+0x80 / +0x88 / +0x90 | 0x80 (verified: human manager) / **0x88 / 0x90** | captain/vice hold the **person anchor** (player+0x388), not the player address |
| club -> teams vector | club+0x18 begin/end/cap | **0x18** | pointers to the club's team objects (first team, B, U19...) |
| club gender byte | club+0xB9 | **0xB9** | 0 = men; FM27 editor refuses anything else |
| club -> finance | club+0x150 | 0x150 (verified) | |
| contract: owner / team / senior team | +0x08 / +0x10 / +0x18 | same | for a normal player owner = player+0x388, team = senior team = **the club's first team, even for B-team players** |
| contract job | +0x26 | same | 1 = player (verified reads 1 for Yamal) |
| contract vtable | MB+0x56781E8 | **unknown**: read `[[Yamal+0x2F0]]` | expected near MB+0x54B5xxx–0x54B6xxx (FM27->FM26 vtable shift is 0x1C2080..0x1C2B38) |
| loan contract vtable | MB+0x5681968 | **unknown**: read from a loaned player | expected near MB+0x54BEExx–0x54BF9xx |
| team vtable / club vtable | | MB+0x54CD248 / MB+0x54A6CF8 (verified) | |
| finance vtable (full / compact) | MB+0x566A398 / MB+0x5669EC0 (compact = 0x38 bytes, balance only) | **unknown**: read `[[Barca+0x150]]`, and a tiny club's | compact finance objects must not get budget/wage writes (would write past a 0x38 object) |
| players who are also staff | 2nd vtable; every offset >= 0x280 +0xF8 | unknown vtable | **refuse** these in every move (contract would be at 0x3E8, loan holder 0x3F0, joined 0x45C...) |

Finance fields touched by moves (FM27 Mac -> FM26 Mac = +8):

| Field | FM27 Mac | FM26 Mac | Status |
|---|---|---|---|
| balance | 0x0C | **0x14** | verified |
| transfer budget remaining | 0x7C4 | **0x7CC** | verified |
| spent this season | 0x4CC | **0x4D4** | verified |
| wage budget /wk | 0x808 | **0x810** | verified (NOT the wage bill) |
| wage bill /wk (TransferService `WageBill`) | 0x810 | **0x818** | candidate — do not confuse with FM26 0x810 |
| wages used /wk | 0x814 | **0x81C** | verified |
| transfer spend this month | 0x29C | **0x2A4** | candidate |
| players sold this month | 0x32C | **0x334** | candidate |
| players sold this season (FFP transfer income) | 0x55C | **0x564** | candidate |

### Vector edits (how every list change is done)
Remove: shift the tail left one slot over the player, then `end -= 8` (ReleaseService also zeroes the old last slot).
Append: if `end < cap`, write the player pointer at `end`, then `end += 8`. **No allocation.**
If `end == cap` the FM27 editor allocates a new buffer (capacity = 2x count), copies, and rewrites begin/end/cap. The old
buffer is leaked, never freed.

### Allocation on macOS (the dangerous part)
- New objects/buffers must come from the **game's own `calloc`**: the FM27 plugin op 14 `RemoteCalloc(handle,bytes)` (our
  `fm27_helper.c -DFM27_PLUGIN` build has it; `tools/fmmem.py` does not wrap it yet). A `mach_vm_allocate` block made FM
  abort on Load Game ("pointer being freed was not allocated", FM27 19/11/2026).
- Vector buffers are later returned with `dealloc(allocator, ptr, size)` to a **size-class pool**. A calloc block smaller
  than the pool's class is later reused at the full class size and overwrites the next heap block (FM27 Save-As/holiday
  crashes 22/11/2026). `GameVectorAllocator.BlockBytes` therefore rounds every request up to the pool capacity read from
  the game's allocator singleton (FM27 Mac RVA 0x5791750: pooled flag +0x34, header +0x30, pools vector +0x18, pool
  capacity +0x144, pool header +0x148). **FM26 Mac RVA unknown** (FM26 __DATA ends at 0x556C000, so it is not a simple
  shift); finding it needs a disassembly or `newbuild`-style search.
- Practical rule for us: **only do moves that need no allocation** (destination squad has `cap > end`, player already has
  a contract) until the allocator singleton is found. That covers transfer, swap, release, team change and recall.
  Free-agent signing and new loans always allocate (contract object); see their risk rows.

### FM27 editor safety pattern (copy it)
1. Plan: read every object, check vtables (player, contract, team, club), check `[contract+0x08] == player+0x388`,
   contract team == senior team, player appears exactly once in each squad, men's club, not a human-managed club (release).
2. Every write carries the bytes it expects. Apply re-reads all guards and expected bytes; any mismatch aborts with
   nothing written. Writes are applied in order and read back; a failure rolls back the completed writes.
3. The "publishing" pointer goes last (contract pointer for free agent, loan holder for loan) so a half-done edit leaves
   the player as he was.
4. Game paused (or on a non-processing screen) while writing.
5. Release gate per build: write, then in FM press **Continue** and then **Load Game** (another save or the same); pass =
   same PID and the GAME_UI load counter increased. Every transfer path on FM27 Mac 27.1.0 passed this gate.

## 1. Transfer to another club, with fee ("Move now")
`TransferService.Plan/Apply` (replays what FM26's official IGE "Move to other club" changes; FM27 docs say it was
replayed on FM26 Windows by hand and checked in game).

Writes (normal contracted player, not on loan):
1. Buyer finance: balance -fee, transfer spend month +fee, spent this season +fee, transfer remaining -fee (floor 0),
   wage bill +wage. Seller: balance +fee, players sold month +fee, players sold season +fee, transfer remaining +fee,
   wage bill -wage. All i32, clamped. Skipped on compact finance objects.
2. contract+0x10 and contract+0x18 -> buyer **first team**.
3. player+0x128 -> destination team (first team by default, or a chosen B team).
4. Old playing team squad (team+0x38): remove player.
5. Destination squad: append (or grow; see allocation).
6. Player on loan (only with no buy-back, no purchase-after-matches 0xFE, empty loan clause list): also remove from
   parent squad and write player+0x2F8 = 0 (loan contract leaked).
7. Optional (`ApplyWithRecord`): a completed-transfer offer record so the buyer's FFP counts it: 208-byte offer (status
   0x14 at +0x8D, person +0x38, buyer +0x40/+0x48, seller +0x50, fee +0x58, id +0x5C, serial +0x60, terms object
   +0xA8), a 208-byte terms object (sell-on % at +0xC4), a 72-byte link; appended to the global offer list
   (root RVA FM27 Mac 0x57749F8, list +0x20, serial +0x7F4), player+0x2E0 IDs and player+0x2E8 links. All allocations.
   **Skip on FM26 Mac**: root RVA unknown, and FM27 found that without it only the buyer's FFP misses the fee.

Not done by FM27 (the IGE does): new contract, transfer history, news, sell-on payouts. Existing contract terms are
kept; wages/expiry can be edited afterwards. Squad registrations (relation type 0x19) are not touched.

Predicted FM26 Mac: as above with finance +8. Allocations: none if destination `cap > end`.
**Risk: medium-high** (pointer + vector + finance; no allocation path is the same set FM27 passed the crash gate with).

## 2. Loan
`LoanCreator` (replays FMRTE 27's Move -> Loan, traced on 3 players).
1. Allocate holder (0x20) and loan contract (0x100). Contract = byte copy of an existing loan contract (first loan whose
   +0x10 is the borrowing team, else first loan in the game). Then clear +0x30 and +0x68 (owned lists, else double free
   on unload), +0x54 = 0 (FM exited on load without this), and write vtable (loan contract vtable), person +0x08 =
   player+0x388, team/senior +0x10/+0x18 = borrowing team, wage +0x20 and +0xD4, start +0x44, expiry +0x48, signed +0x4C,
   agreed price +0xC0 (-1 none), buy-back +0xC8 (-1 none), monthly fee +0xCC/+0xD0, purchase-after-matches +0xF7 (0xFE
   none), flags +0xB0 (0x02 plays cup matches, 0x04 can be recalled), +0xB4 = 0.
2. Borrowing team squad: append. **Parent squad is NOT touched** (a loaned player is listed in both squads).
3. player+0x128 = borrowing team, player+0x130 = parent team, player+0x364/+0x368 = loan start.
4. Last: player+0x2F8 = holder. The player's own contract and finances are untouched; FM recomputes wages on Continue.
Recall (`LoanEditor.PlanRecall`): remove from borrowing squad, append to parent if missing, player+0x128 = contract
team, player+0x2F8 = 0. No allocation.
Edit terms: write the loan contract fields above in place.

FM26 Mac: same offsets; loan contract vtable unknown (read from an existing loan). **Risk: high** for create (2-3
calloc blocks, template copy; FM27 needed two crash fixes), **medium** for recall/term edits.

## 3. Release to free agency
`ReleaseService` (refuses human-managed clubs, women's clubs, players on loan, player-staff).
1. For every team in club+0x18: if team+0x88/+0x90 == player+0x388, write 0 (captaincy); if the player is in team+0x38,
   remove him and zero the old last slot.
2. player+0x128 = 0, player+0x2F0 = 0. Contract object is leaked, not freed. Finances untouched. player+0x130 left.
Undo: write the old values back (needs the saved bytes). FMRTE also deletes loan contract and pending offers.
FM26 Mac: same offsets. Allocations: none. **Risk: medium**; the official IGE "Terminate Contract" crashes when used on
the human manager, so never touch the user.

## 4. Sign a free agent
`FreeAgentSigning` (replays FMRTE 27 "Move now" on a free agent).
1. Allocate 200 bytes; contents = copy of the contract of the **first player in the destination squad** (must be
   contracted to the buyer's first team). Clear owned parts: pointers +0x28, +0x30, +0x98, +0xA0 and vectors +0x68 and
   +0x80 (24 bytes each); a copy that kept them crashed FM on the next Load Game (double free).
2. Overwrite person +0x08 = player+0x388, +0x10/+0x18 = buyer first team, +0x44/+0x4C = today.
3. player+0x128 = destination team, player+0x130 = first team, +0x364/+0x368 = today; append to squad.
4. Last: player+0x2F0 = new contract. No fee, no finance.
FM26 Mac: same offsets; contract via `RemoteCalloc(200)` (objects go to `free`, not the vector pool, so no pool
rounding needed for the contract itself). FMScout's FM26 Live Editor fixed "an occasional crash when continuing after
moving a free agent" (v1.16.11); SI forum users reported the official IGE failing for free agents early on.
**Risk: high.** Do it last, after transfer/release are proven.

## 5. Swap two players
`PlayerSwapService`: two zero-fee `TransferService` legs. Each player goes to the club **and team** the other played
for. Leg 2 is planned after leg 1 is applied (squads, wage bills changed); if leg 2 fails, leg 1 is undone. Refuses
loans, free agents, same club. Net finance effect: wage bills swap. Same offsets as section 1. Allocations: none (each
leg frees one slot in the squad it leaves, so the destination of leg 2 has room). **Risk: medium-high.**

## 6. Change team inside the club (first team <-> B team / U19)
No dedicated FM27 code (TransferService refuses seller == buyer). Derived from the shared structures:
- Remove from current team's squad vector, append to the other team's (both from club+0x18), player+0x128 = new team.
- Leave contract+0x10/+0x18 at the first team (B-team players are contracted to the first team: FM27 `ClubDirectory`
  notes, e.g. Lacey at PSG 2).
- Clear team captaincy (team+0x88/+0x90) if he held it in the old team.
Unknown: whether FM keeps a separate registration/selection list per team that also needs editing. **Risk: medium**,
unverified. For the user's own club (Barcelona) the game UI already does this (squad screen "Move to B team"), so prefer
that; use the editor only for AI clubs, and diff a game-made move first (see plan step 5).

## 7. Status-only edits (no pointers, no allocation) — low risk

| Edit | Where (FM26 Mac predicted) | Bytes |
|---|---|---|
| Transfer listed | contract+0x57 bit 0x01 | Set: also write contract+0x50 = today's date (`[u16 doy][i16 year]`) and contract+0x58 = 5. Clear: +0x50 = `01 00 6C 07` (1 Jan 1900), +0x58 = 0 (fm-editor FM27, verified in game "Lst") |
| Listed by request | contract+0x57 bit 0x08 | transfer bits are exclusive: clear 0x01/0x08/0x10 then set one |
| Not for sale ("unavailable for transfer"/untouchable) | contract+0x57 bit 0x10 | |
| Loan listed | contract+0x57 bit 0x02 | verified FM27 in game ("Loa") |
| Not for loan ("unavailable for loan") | contract+0x57 bit 0x40 | Listed wins if both 0x02 and 0x40 |
| bit 0x04 | contract+0x57 | FMRTE sets it when writing "None"; leave it alone |
| Squad status | contract+0x54 u8 | verified: 1 Star, 2 Important, 3 Regular Starter, 4 Squad, 5 Impact Sub, 7 Fringe, 9 Emergency, 10 Breakthrough, 11 Future, 12 Hot Prospect, 13 Youngster, 14 B Team, 15-19 GK roles |
| Future squad status / year | contract+0xB8 u8 / +0xBC i16 | candidate |
| Squad number | contract+0x5D u8, 255 none | verified |
| Asking price | player+0x230 i32, -1 = unspecified (Win FM27 0x238 - 8) | low confidence; 0x22C is the value |
| Contract type | contract+0xC3 | candidate (1 full time) |

Write one byte with read-modify-write of +0x57, keeping other bits; the game shows the change after Continue.

## 8. Verification plan (read-only first)

All reads through the plugin (`fmmem.Game()`), game paused.
1. **Contract basics** (Yamal): `c = [Y+0x2F0]`; record `[c]` as the FM26 contract vtable RVA; check
   `[c+0x08] == Y+0x388`, `[c+0x10] == [c+0x18] == [Y+0x128]`, byte `c+0x26 == 1`, `c+0x57` = 0 (if he is not listed).
2. **Squad vector**: `t = [Y+0x128]`, `[t] == MB+0x54CD248`, `[t+0x30]` = Barcelona club. Read `b,e,cap` at
   t+0x38/0x40/0x48: `(e-b)%8==0`, `cap>=e`, count = first-team count shown in game (user expects 26, plus any loaned-in).
   Every entry's first qword = MB+0x5492830 (or the unknown player-staff vtable), names match the squad screen, Yamal
   occurs once. Record `(cap-e)/8` = free slots.
3. **Club teams**: club+0x18 vector should list both addresses in `tools/barca_teams.txt` (first team and Barcelona
   Atlètic) plus any youth team; each `[team+0x30] == club`. B-team squad players: `[contract+0x10]` == first team.
4. **Captain**: `[t+0x88]` / `[t+0x90]` equal player+0x388 of the in-game captain / vice.
5. **Loans**: scan Barcelona players for `[p+0x2F8] != 0` (loaned out, e.g. players FM lists under "Loaned out"); for
   each: holder -> loan contract, record its vtable, check `[lc+0x08] == p+0x388`, `[lc+0x10] == [p+0x128]` (the
   borrowing team), and that p is in BOTH the parent and the borrowing squad vectors. Read wage +0x20, expiry +0x48
   against the in-game loan screen.
6. **Status byte**: compare +0x57/+0x50/+0x58 of a transfer-listed and a loan-listed Barcelona player (list one in the
   game UI first) with an unlisted one.
7. **Finance**: `[[club+0x150]]` vtable for Barcelona and a small club; read 0x818, 0x2A4, 0x334, 0x564 and compare
   with the Finances screen (wage bill, monthly transfer figures, FFP transfer income).
8. **Game-made oracle** (best single test): snapshot Barcelona's squad vectors, the player object (0x3A8 bytes), his
   contract (0x100 bytes) and both clubs' finance objects; do a real move in the game UI (move a player to the B team;
   sell or loan a fringe player via a normal deal); press Continue until it completes; snapshot again and diff (FM27's
   `TransferSnapshot`/`TransferDiff` does exactly this). Confirms the write sets above on FM26 before any editor write.

Then writes, in rising risk, each followed by Continue, Save, Load Game (crash gate) on a throwaway save copy:
a. status byte (listed/unlisted), squad status; b. team change for an AI club with free capacity; c. zero-fee transfer
between two AI clubs with free capacity; d. swap; e. release of an AI fringe player; f. loan recall; g. only after the
allocator singleton is found: loan create and free-agent signing via RemoteCalloc.

## Known crash risks (all sources)
- Allocating outside the game heap (mach_vm) -> abort on Load Game.
- calloc block smaller than the vector pool's size class -> heap overwrite on Save As / holiday.
- Copied contracts sharing owned lists (+0x28/+0x30/+0x68/+0x80/+0x98/+0xA0) -> double free on unload.
- Loan contract with template +0x54 left at 3 -> FM exits on load.
- Sell-on as a club clause record -> survives Save As, crashes on next load (use the offer terms +0xC4 instead).
- Player present twice in one squad, or in two clubs at once (FMRTE 18 bug) -> undefined; always check counts.
- Moving a player FM is processing (in a match, pending offer, future transfer) -> refuse; check +0x2E0/+0x2E8 empty.
- Official IGE: "Terminate Contract" on yourself crashes; "Move to other club" froze the screen for some users until a
  reload; moves only apply after Continue.
