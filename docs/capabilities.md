# What FM editors can change: checklist for the macOS FM26 live editor

> **Project on hiatus since 2026-12-06.** Kept as a record; see `docs/next-steps.md` before using it.

Survey date 2026-12-04. Desk research only; nothing here touched the running game.
Target: FM26 26.3.2+2329565, macOS Apple Silicon, `game_plugin` (see `docs/verified.md`).

## Legend

Editor columns:
- **RTE** = FMRTE (fmrte.com, docs.fmrte.com). The docs describe the current FMRTE (FM27 edition); fmrte.com says the "fifty-plus" classic features carried over from FMRTE 26. FMRTE 26 on Mac needs SIP off.
- **IGE** = FM26 official In-Game Editor (paid DLC; must be enabled when the career is created).
- **F27** = Jackhamerp24's Football-Manager-27-Editor (`sources/Football-Manager-27-Editor`; FM27 only, but has a macOS ARM64 layout whose player offsets match FM26 Mac).
- **CE** = FMCET26 Cheat Engine table by tdg6661 (Windows only, latest 26.3.0 upd 5).

Cell values: ✓ offered and documented; ~ partial or view-only; (✓) implied (the CE "Person/Club/... Editor" exposes the raw struct, but the thread does not name this field); ? not documented either way; blank = not offered as far as the sources show.

**Impl** (how editors do it):
- **F** plain field write (one byte/short/int, maybe through a pointer chain).
- **L** list manipulation: remove from or append to a game vector (begin/end/cap). Appending may need a game-heap allocation.
- **P** ownership/pointer move: re-point contracts and teams, move between squad vectors, adjust club finances on both sides.
- **H** code hook or patch: trampoline in `game_plugin`, or flipping a branch. On macOS ARM64 this needs W^X handling and an instruction-cache flush.
- **T** tool-side polling: the editor rewrites values every few seconds (not stored in the save).

**Risk** for a raw-memory editor: **L** = low (value write, worst case a wrong number); **M** = medium (list edit, game may hold stale references, needs a Continue + save/reload check); **H** = high (allocation, cross-object consistency or code patch; can crash on Continue or corrupt the save).

**Mac** status: **verified** = in `docs/verified.md`; **candidate** = predicted offset in `docs/candidates/player.md` (unchecked); **unmapped** = no offset yet. "club.md" and "freeze-flag.md" in `docs/candidates/` are being written by other agents; rows that depend on them say so but count as unmapped here.

---

## 1. Player

### 1.1 Attributes and ability
| Feature | RTE | IGE | F27 | CE | Impl | Risk | Mac | Notes |
|---|---|---|---|---|---|---|---|---|
| Technical / mental / physical attributes | ✓ | ✓ | ✓ | (✓) | F | L | **verified** | `fmlib/fmmem.py` ENCODED (Win FM26 −8), stored ×5. Game trims to CA within ~2 weeks (verified.md "Game behaviour"). |
| Goalkeeping attributes | ✓ | ✓ | ✓ | (✓) | F | L | **verified** | Same table. |
| Hidden attributes (Consistency, Important Matches, Versatility, Injury Proneness, Dirtiness) | ✓ | ✓ | ✓ | (✓) | F | L | **verified** | In ENCODED; not trimmed by the game. |
| Left / Right foot | ✓ | ✓ | ✓ | (✓) | F | L | **verified** | Attributes 0x16F/0x170 (Mac). |
| CA / PA (incl. negative PA ranges) | ✓ | ✓ | ✓ | (✓) | F | L | **verified** | 0x25C u16 / 0x25E i16. |
| Recommended CA (computed from attributes) | ? | | ✓ | | read-only calc | L | unmapped | F27 `Players/RcaCalculator.cs` mirrors the game formula. |
| Clone attributes / player templates | ✓ (Clone Center) | ✓ (import/export templates, 26.1.0) | ✓ (`PlayerCloner.cs`) | ✓ (Legend clone) | F (bulk) | L | verified (via attributes) | Pure composition of verified fields. |
| Positions (15 slots 1..20) | ✓ | ✓ | ✓ | (✓) | F | L | **verified** | 0x148..0x156. |
| Role ratings / role familiarity | ~ (view) | ? | ~ (`RoleScores.cs`) | | derived | L | unmapped | Derived from attributes; nothing to write. |
| Development speed / accelerate development | | | ✓ (hook) | ✓ (Accelerate Player Development) | H | H | unmapped | F27 `Presets/AcceleratedDevelopment.cs`: patch at `movzx eax,[r15+CA]; add ax,di` and multiply the gain per player. ARM64 site needs re-finding. |
| Golden Generation / Make WonderKid (raise PA of youth / regens) | ✓ (Make WonderKid preset) | | ✓ (`GoldenGeneration*.cs`, `GoldenGenerationHook.cs`) | ✓ (Golden Generation) | F for existing players, H for future intakes | M/H | unmapped (PA itself verified) | Existing players: write PA. Future regens: hook or edit youth-candidate records. |
| Tactical understanding (FM26 feature) | ✓ | ✓ (tactical familiarity) | ✓ | ? | F (vectors in sub-object) | M | **built, candidate** (`fm.py tactics`) | 6 dword vectors set to 100%; role vector untouched. Awaiting in-game check. |
| In-match ability / condition | | | ✓ (`InMatchAbility.cs`) | ? | F on separate in-match object | M | candidate (in-match section) | Only during a match. |

### 1.2 Personality, traits, appearance, identity
| Feature | RTE | IGE | F27 | CE | Impl | Risk | Mac | Notes |
|---|---|---|---|---|---|---|---|---|
| Personality (8 values) | ✓ | ✓ | ✓ | (✓) | F | L | **verified** | 0x2B8..0x2BF. Personality label is derived (F27 `PersonalityClassifier.cs`). |
| Traits / preferred moves | ✓ | ✓ | ✓ | (✓) | F (bitmask) | L | **verified** | 0x308 u64, bit = PPM id − 1. Bits 49/50 are retirement prefs; 61-63 hidden. |
| Reputation (home / current / world) | ✓ | ✓ | ✓ | (✓) | F | L | **verified** | 0x256/0x258/0x25A. |
| Names (first / last / common / full) | ✓ | ✓ | ✓ | (✓) | pointer to FM string; rename = new string (alloc) or in-place if not longer | M | **verified** (read) | Writing a longer name needs a game allocation. |
| Date of birth / age | ✓ | ✓ | ✓ | (✓) | F | L | **verified** | 0x2D0 day-of-year + year; keep flag bits above bit 9. |
| Height | ✓ | ✓ | ✓ | (✓) | F | L | **verified** | 0x226 u16 cm. |
| Body type / weight | ? | ? | ✓ (body type) | (✓) | F | L | **candidate** (0x228) | No source maps weight. |
| Ethnicity, hair colour/length, skin | ✓ (appearance) | ? | ✓ | (✓) | F | L | **candidate** (0x2D5..0x2D8) | |
| City of birth | ✓ | ✓ | ✓ | (✓) | F (pointer to city) | M | **candidate** (0x2C8) | Must point at a real city object. |
| International caps / goals | ✓ | ✓ | ✓ | (✓) | F | L | **verified** | 0x37C/0x37E. Youth caps 0x380/0x381 candidate. |

### 1.3 Condition, fitness, morale, happiness, injuries, bans
| Feature | RTE | IGE | F27 | CE | Impl | Risk | Mac | Notes |
|---|---|---|---|---|---|---|---|---|
| Condition / match fitness | ✓ (Heal preset, fitness) | ✓ (squad-wide) | ✓ | (✓) | F | L | **candidate** (0x254 i16 0..10000) | Heal writes 10000; applied to Yamal, awaiting in-game check. |
| Match sharpness | ✓ | ✓ | ✓ | (✓) | F | L | **candidate** (0x250) | |
| Jadedness / fatigue | ✓ | ✓ | ✓ | (✓) | F | L | **candidate** (0x252) | |
| Morale | ✓ (Inspire) | ✓ (squad-wide) | ✓ | (✓) | F | L | **candidate** (0x264 u8 0..20) | Witness: Yamal reads 14. |
| Happiness (contract) / playing-time happiness | ✓ | ? | ✓ | (✓) | F | L | **candidate** (contract +0x5A / +0x5C) | Inspire writes 100. |
| Remove unhappiness concerns | ✓ (Inspire) | ✓ ("Remove all Unhappiness") | ✓ (`Unhappiness.cs`) | ? | L (close or drop records) | M | **candidate** (contract +0x30) | Safer to write the game date into the record's end date than to drop it. |
| Heal injuries | ✓ (Heal) | ✓ ("Remove all ... Injuries") | ✓ | (✓) | L (collapse vector) + F | M | **verified** (list location) / write pending in-game check | holder = [0xF0]; set end = begin. Records are not freed. |
| Add / edit injury (type, days, treatment) | ✓ (preset "add an injury") | ? | ✓ | (✓) | F on existing record; add = L + alloc | M/H | **verified** (record fields) | Record: type +0x08, min days +0x28, extra +0x2A, treatment +0x30. |
| Lift bans / suspensions / holidays | ✓ (Remove bans; add/remove by scope) | ✓ ("Remove all Suspensions") | ✓ (`Bans.cs`) | (✓) | L | M | **verified** (vector at holder+0x18) / record fields candidate | Mac ban record layout differs from Windows. |
| Team cohesion (per player) | ✓ | ? | ✓ | ? | F in relations holder | M | **candidate** ([0x2C0]+0x18) | |

### 1.4 Contract, wage, status, number, value
| Feature | RTE | IGE | F27 | CE | Impl | Risk | Mac | Notes |
|---|---|---|---|---|---|---|---|---|
| Weekly wage | ✓ | ✓ | ✓ | (✓) | F | L | **verified** | contract [0x2F0]+0x20 i32 pounds. |
| Contract expiry | ✓ | ✓ | ✓ | (✓) | F | L | **verified** | +0x48. |
| Contract start / signed / joined dates | ✓ | ✓ | ✓ | (✓) | F | L | **candidate** (+0x44 / +0x4C, player 0x364/0x368) | +0x44 read on Yamal looked invalid; check again. |
| Squad status / playing time (incl. future status) | ✓ | ✓ | ✓ | (✓) | F | L | **verified** (+0x54) / future +0xB8 candidate | |
| Squad number | ✓ | ✓ | ✓ | (✓) | F | L | **verified** (+0x5D) | Changing it mid-season may also need "squad numbers anytime" (manager unlockable). |
| Contract type (full time / part time / youth / amateur) | ✓ | ✓ (club status pro/amateur) | ~ | (✓) | F | M | **candidate** (+0xC3) | fm-editor found direct conversion unsafe on FM27 (`docs/fm27/contract-type-investigation.md`). |
| Release / bonus clauses, loyalty bonus | ✓ | ✓ | ✓ (`ContractWriter.cs`, `TransferClauseWriter.cs`) | (✓) | F on existing entries; add = L | M | **candidate** (+0x68 vector, +0x38 loyalty) | Release-clause type codes not documented. |
| Rolling contract flag | ? | ? | ✓ | (✓) | F (bit) | L | **candidate** (+0x2B & 0x08) | |
| Transfer / loan status (listed, not for sale, by request) | ✓ | ✓ | ✓ | (✓) | F (bits) | L | **candidate** (+0x57) | |
| Value / asking price | ✓ (header) | ? | ✓ | (✓) | F | L | **verified** (0x22C, medium confidence) | Game may recompute value; asking price may be separate. |
| Captain / vice-captain | ? | ? | ✓ (`Captaincy.cs`) | (✓ club editor) | F (team pointers) | L | unmapped | FM27 team +0x88/+0x90. |
| Players and staff always accept your contract offers | | | (not on ARM64) | ✓ | H | H | unmapped | CE toggle; F27 calls the contract preset unimplemented. |

### 1.5 Moves, loans, transfers, retirement
| Feature | RTE | IGE | F27 | CE | Impl | Risk | Mac | Notes |
|---|---|---|---|---|---|---|---|---|
| Move to club (permanent, with fee) | ✓ | ✓ ("Move to other club") | ✓ (`Transfer/TransferService.cs`) | ? | P (squad vectors, contract teams, both clubs' finances) | H | unmapped | F27 replicates what the IGE changes; it does not create transfer history or news. |
| Move to my club | ✓ | ✓ | ✓ | ? | P | H | unmapped | Same as above with the human club. |
| Loan out (with fees, recall, cup flags) | ✓ | ? | ✓ (`LoanCreator.cs`) | ? | P + alloc of a loan contract (copy of an existing one) | H | candidate (loan holder 0x2F8) | |
| Cancel / terminate loan | ✓ | ? | ✓ (`LoanEditor.cs`) | ✓ (Terminate Loan; reported broken) | P | H | candidate (0x2F8) | |
| Future transfer / pre-contract (add, edit, remove) | ✓ | ? | ✓ | ? | L + alloc | H | **candidate** (0x2E8) | |
| Swap two players | ✓ | | ✓ (`PlayerSwap.cs`) | | P | H | unmapped | |
| Release / terminate contract (free agent) | ✓ | ✓ ("Terminate Contract") | ✓ (`ReleaseService.cs`) | ✓ (crashes if used on yourself) | P (drop from squad, clear contract ptr) | H | unmapped | |
| Sign free agent | ✓ | ✓ | ✓ (`FreeAgentSigning.cs`: copies a squad-mate's contract) | ? | P + alloc | H | unmapped | |
| Transfer proposals / interested clubs (view) | ~ | | ~ | | read | L | unmapped | Needs a global root RVA. |
| Force AI clubs to accept your transfer offers | | | ✓ (hook, x64) | ✓ | H | H | unmapped | `Presets/ForceTransferOffersHook.cs`. |
| Retirement: prevent / set retire date | ✓ (Retire Date) | ? | ✓ (`KeepPlaying.cs`, `PlannedRetirements.cs`) | (✓) | F (flags) + L (retirement manager lists) | M | **candidate** (0x3A0 & 0x01, 0x3A1 & 0x80) | Full "keep playing" also needs the retirement manager (RVA unknown on FM26). |
| Career plans | ✓ | ? | ✓ | (✓) | L | M | candidate (0x310, medium) | |

### 1.6 Nationality, languages, permits, promises, relationships
| Feature | RTE | IGE | F27 | CE | Impl | Risk | Mac | Notes |
|---|---|---|---|---|---|---|---|---|
| Primary nationality | ✓ | ✓ | ✓ | (✓) | F (pointer to nation) | M | **candidate** (0x2B0) | |
| Second nationalities / declared for nation | ✓ (Relationships) | ✓ | ✓ | (✓) | L (16-byte inline records, type 0x9/0xA) | M | **candidate** (0x2C0 relations) | NationalityInfo byte 0x266 candidate. |
| Languages (add / proficiency) | ✓ | ? | ✓ | (✓) | F on existing; add = L + alloc | M | **candidate** (0x338) | |
| Work permits (grant / remove denial) | ~ (view) | ? | ✓ (`WorkPermit.cs`) | ✓ (No Work Permits toggle) | L (sorted global vector) + F (person bit) / H for the global toggle | H | unmapped | Global vector found by heap shape. |
| Registration (continental, trained at club/nation, non-EU in Italy) | ✓ | ✓ (restore lost registration) | ✓ | (✓) | L in relations / F bit | M | **candidate** (relations types 0x19/0x46/0x48; 0x270 & 0x08) | |
| Promises (view / edit / remove / fulfil) | ~ (view) | ? | ✓ (`Promises.cs`, 68 types) | ? | L (three lists: person, manager, global) | H | **candidate** (0x320) | Must keep all three lists consistent. |
| Relationships (favourite / disliked people and clubs) | ✓ | ? | ✓ | (✓) | L | M | **candidate** (0x2C0) | |
| National call-up swap | ✓ | | ✓ (`NationalCallUps.cs`) | | L | M | unmapped | |

---

## 2. Staff (non-player)
| Feature | RTE | IGE | F27 | CE | Impl | Risk | Mac | Notes |
|---|---|---|---|---|---|---|---|---|
| Coaching / mental / scouting / medical / chairman attributes | ✓ | ✓ | ✓ | (✓) | F | L | **verified** | Same offsets as Windows FM26; shown = (raw+2)//5. User confirmation of values still open. |
| CA / PA | ✓ | ✓ | ✓ | (✓) | F | L | **verified** | 0xDA/0xDC. |
| Reputation | ✓ | ✓ | ✓ | (✓) | F | L | **verified** | 0xD4..0xD8. |
| Personality | ✓ | ✓ | ✓ | (✓) | F | L | **verified** | 0x138..0x13F. |
| Names, DOB | ✓ | ✓ | ✓ | (✓) | F / pointer | L/M | **verified** (read) | |
| Training (coaching star) ratings | ✓ | ~ | ✓ (derived from attributes) | | F (bulk) | L | verified (via attributes) | Stars = weighted attributes. |
| Role ratings / future job | ✓ | ? | ✓ (15 role ratings) | (✓) | F | L | unmapped | |
| Coaching licence (incl. "studying") | ✓ | ✓ | ✓ | (✓) | F | L | unmapped | |
| Knowledge (scouting regions) | ✓ | ? | ✓ | (✓) | L | M | unmapped | |
| Preferred formations / tendencies | ✓ | ? | ✓ | (✓) | F | L | unmapped | |
| Job / role | ✓ | ✓ | ✓ | (✓) | F (job code) + L (department vector) | M/H | **verified** (read: job ptr 0x170, code job+0x26) | Changing role usually means moving department vectors. |
| Contract (wage, expiry, signed) | ✓ | ✓ | ✓ | (✓) | F | L | unmapped (job object fields) | |
| Move staff to club / release | ✓ (release; move for human manager) | ✓ ("Move to my club" for unemployed staff, 26.1.3) | ✓ (`StaffMove.cs`, `FreeStaffSigning.cs`) | ? | P (department vectors; on Mac every vector is full, so needs game-heap alloc) | H | unmapped | |
| Player-staff hybrids (second player vtable) | ✓ | ✓ (fixed 26.0.6) | ✓ | (✓) | F at +0xF8 shifted offsets | M | **candidate** (vtable ~MB+0x5498880, low confidence) | |

## 3. Human manager
| Feature | RTE | IGE | F27 | CE | Impl | Risk | Mac | Notes |
|---|---|---|---|---|---|---|---|---|
| Manager attributes (staff attributes of your person) | ✓ | ✓ | ✓ (manager attributes 1-100) | (✓) | F | L | verified (same staff layout) | Need to find your own staff object (human-manager list). |
| Manager reputation | ✓ | ✓ | ✓ | (✓) | F | L | **verified** | team+0x80 -> manager; +0xD4..+0xD8 (see verified.md). |
| Become unsackable | ✓ | ? | ✓ | ? | F (bit) | L | unmapped | FM27 Mac: staff +0x3FC flags, bit 0x2. Try the same on FM26 Mac. |
| All players interested | ? | | ✓ | ✓ (FM Touch unlockable) | F (bit) | L | unmapped | FM27 Mac +0x3FC bit 0x1. |
| Squad registration anytime | ✓ | | ✓ | ? | F (bit) or H (F27 Windows `RegistrationUnlock.cs` trampoline) | L (bit) / H (hook) | unmapped | FM27 Mac +0x3FC bit 0x100. |
| Squad numbers anytime | ? | | ✓ | ? | F (bit) | L | unmapped | FM27 Mac +0x3FC bit 0x200. |
| Unlimited scouting, attribute masking off | | | | ✓ (FM Touch unlockables) | F (bit) | L | unmapped | Probably other bits of the same flags word. |
| Move manager to another club / national team | ✓ | ✓ (crash fixed 26.0.5) | ~ (refuses human managers) | ✓ | P | H | unmapped | |
| Manager relationships | ✓ | ? | ✓ | (✓) | L | M | unmapped | |
| Extra staff allowances | ✓ | | ✓ | ✓ (Extra Staff) | F | L | unmapped | FM27 staff `allowances` section. |
| Board always accepts requests (incl. club vision) | | | ✓ (ARM64: board preset only) | ✓ | H (flip a branch) | H | unmapped | F27 `ForceAccept/ForceAcceptPlanner.cs`. |
| No transfer windows / no loan restrictions | ✓ (nation transfer rules) | | | ✓ | H (CE) or F (nation transfer-window dates) | H / M | unmapped | |

## 4. Club
| Feature | RTE | IGE | F27 | CE | Impl | Risk | Mac | Notes |
|---|---|---|---|---|---|---|---|---|
| Balance | ✓ | ✓ | ✓ | (✓) | F (finance object) | L | **verified** | finance (club+0x150) +0x14, i32 pounds; screen = pounds x 1.35082. |
| Transfer budget (season / remaining) | ✓ | ✓ (fixed 26.0.5) | ✓ | (✓) | F | L | **verified** | available finance+0x7CC; season start +0x7D0 (candidate); spent +0x4D4. |
| Wage budget / wage used / max wage | ✓ | ✓ | ✓ | (✓) | F | L | **verified** | weekly wage budget finance+0x810; weekly wages used +0x81C. |
| Transfer revenue % to budget | ✓ | ? | ✓ | (✓) | F | L | unmapped | |
| Debts / loans | ✓ | ? | ✓ (`ClubDebtWriter.cs`: collapse vector) | (✓) | L | M | unmapped | |
| Sponsorship / income streams | ✓ | ? | ✓ (`ClubSponsorWriter.cs`) | (✓) | F / L | M | unmapped | |
| Financial freeze (keep balance) | ? | | ✓ (`ClubBalanceFreezer.cs`) | ✓ (Freezer) | T | L | unmapped | |
| Facilities (training, youth, academy coaching, youth recruitment, corporate) | ✓ | ✓ (corporate fixed 26.1.1) | ✓ | (✓) | F | L | **read verified** | info (club+0x100) +0x123/+0x118/+0x119/+0x124/+0x125; see verified.md. |
| Reputation (per team) | ✓ | ✓ | ✓ | (✓) | F (team +0xA8 in FM27) | L | unmapped | |
| Stadium (capacity, pitch, stands, condition, owner) | ✓ | | ✓ (`Stadiums/`) | ✓ (Stadium Editor) | F | L/M | unmapped | |
| Ticket price, attendance, season tickets | ✓ | ? | ✓ | (✓) | F | L | **read verified** | finance +0x18/+0x1C f32; info +0xB8 season tickets; stadium sub +0x68..+0x70 attendance. |
| Supporters profile and groups (must total 100%) | ✓ | ? | ✓ | (✓) | F | L | **read verified** | info +0xFE..+0x103, sums to 100. |
| Affiliations (add / edit / remove) | ✓ | ✓ (several allowed, 26.1.3) | ✓ (`ClubAffiliationWriter.cs`) | (✓) | L + alloc | H | unmapped | |
| Kits and colours | ✓ | ✓ (Kit Editor tile, 26.2) | ✓ (`ClubKits.cs`) | (✓) | F (RGB in kit records) | L | unmapped | Club fg/bg colour FM27 `club+0xB0 -> +0xA0/+0xA8`. |
| Board, ownership, benefactor, chairman | ✓ | ? | ✓ (`ClubBoard.cs`, OwnershipType, RichBenefactor) | (✓) | F | L/M | unmapped | |
| Club vision (board expectations) | ✓ | ? | ✓ (`ClubVisionWriter.cs`) | ✓ (board accepts vision) | L + alloc | H | unmapped | |
| Club status (professional / semi-pro / amateur) | ? | ✓ | ✓ (Status field) | (✓) | F | M | unmapped | |
| Transfer embargo | ? | ? | ✓ | (✓) | F | L | unmapped | |
| Club relationships (rivals etc.) | ✓ | ? | ✓ | (✓) | L | M | unmapped | |
| Team tactical understanding / cohesion | ✓ | ✓ | ✓ | ? | F | L | unmapped | |
| Youth intake (dates, candidates) | ✓ | | ✓ (`YouthAcademy.cs`, `YouthCandidates.cs`) | ? | F / L | M | unmapped | |
| Stadium / facility projects (finish now) | ✓ (Stadium Move) | | ~ (hidden in 1.5.4) | | F / L | M | unmapped | |
| Regional division | ✓ | | ✓ (`RegionalDivisionWriter.cs`) | (✓) | P | H | unmapped | |

Already mapped on Mac for clubs: `team+0x30 -> club`, `club+0xC0 -> name` (verified.md).

## 5. Competitions
| Feature | RTE | IGE | F27 | CE | Impl | Risk | Mac | Notes |
|---|---|---|---|---|---|---|---|---|
| Reputation, colours | ✓ | | ✓ | ✓ (Competition Editor) | F | L | unmapped | |
| Prize money | ✓ | | ✓ | (✓) | F / L | L/M | unmapped | |
| Squad registration rules, substitution rules | ✓ | | ✓ | (✓) | F | M | unmapped | |
| VAR settings | ✓ | | ✓ | (✓) | F | L | unmapped | |
| Standings (W/D/L, goals, points) | ✓ | | ✓ | (✓) | F | M | unmapped | |
| Fixtures, cup ties, past results | ✓ (experimental) | | | | L / F | H | unmapped | |
| Swap clubs between divisions (pre-season) | | | ✓ (`ClubSwap.cs`) | | P | H | unmapped | |
| Awards (reputation, winners) | | | ✓ (`Awards.cs`) | ✓ (Award Editor) | F | L | unmapped | |

## 6. Nations and continents
| Feature | RTE | IGE | F27 | CE | Impl | Risk | Mac | Notes |
|---|---|---|---|---|---|---|---|---|
| Nation info (reputation, FIFA points, youth rating, attendance, FA power) | ✓ | | ✓ | ✓ (Nation Editor) | F | L | unmapped | FM27 nation `fields`. |
| Nationality rules (years to gain, dual nationality) | ✓ | | ✓ | (✓) | F | L | unmapped | |
| Agreements (e.g. remove Brexit / EU rules) | ✓ | | ✓ (`NationAgreements.cs`) | (✓) | L | M | unmapped | |
| Transfer rules (work permit rules, window dates, loan limits) | ✓ | | ~ (transfer values / preferences) | ✓ (toggles) | F | M | unmapped | |
| National squads, call-ups, staff jobs | ✓ | | ✓ | (✓) | L | M | unmapped | |
| Kits and colours, rivalries, languages | ✓ | | ✓ | (✓) | F / L | L/M | unmapped | |
| Euro coefficients | ? | | ✓ | (✓) | F | L | unmapped | |
| Continent editor | | | | ✓ | F | L | unmapped | |

## 7. World and game
| Feature | RTE | IGE | F27 | CE | Impl | Risk | Mac | Notes |
|---|---|---|---|---|---|---|---|---|
| Read game date | ✓ | ✓ | ✓ (`GameClock.cs`, read-only) | ? | read | L | unmapped | FM27 Mac: `[MB+0x57749F8]+0x7FC`, vtable-checked, cross-checked against a second root. Needed for date writes (unhappiness end, contracts). |
| Change game date / custom start date | ✓ (pre-game, fake nation) | | | | pre-game file, not live | n/a | n/a | No live editor writes the clock. |
| Injury types (days, seriousness, frequency) | ? | | ✓ (`InjuryTypes.cs`) | (✓) | F | L | partly verified (type min/extra days at +0x38/+0x3A in candidates) | |
| Referees (attributes, CA/PA, reputation) | ? | | ✓ (`Officials/Referees.cs`) | (✓) | F | L | unmapped | |
| Cities (nation, region, weather) | ? | | ✓ | (✓) | F | L | unmapped | |
| Currency display | ✓ | ✓ | ✓ | | read | L | verified (pounds internally, ~1.35 USD) | |

## 8. Mass edit and freeze
| Feature | RTE | IGE | F27 | CE | Impl | Risk | Mac | Notes |
|---|---|---|---|---|---|---|---|---|
| Mass edit players (set / change by, filters) | ✓ | ~ (squad-wide morale/injuries/contracts) | ✓ | ✓ | loop of F writes | L (as safe as the field) | partly (fields verified; enumeration by vtable scan in `docs/recipes.md`) | |
| Mass edit staff / clubs / nations | ✓ (staff, nations) | | ✓ | ✓ | loop of F | L | staff fields verified; others unmapped | |
| Squad presets (heal, fitness, morale, lift bans, remove unhappiness, inspire) | ✓ | ✓ | ✓ | ✓ | F + L | M | partly (heal verified pending in-game check; others candidate) | |
| Freeze attributes, tool-side | ✓ (also "only allow increase") | | ✓ | ✓ (≤5 items) | T | L | working tool (`tools/freezer.py`; superseded by the game flag) | Stops when the tool exits; not in the save. |
| Freeze attributes, game's own flag | | ✓ (right-click "Freeze Attributes") | | ✓ (Person flag `Pfl2` bit 5) | F (bit) | L | unmapped (see candidates/freeze-flag.md) | Stored in the save. Reports say it can still drift unless CA/PA are raised. |
| Freeze CA / staff / club balance | ✓ | | ✓ | ✓ | T | L | unmapped (fields verified) | |

---

## 9. Recommended mapping order

Ranked by how much users want it versus how cheap it is to verify on Mac. Steps 1-4 are plain field writes whose offsets are already predicted.

1. **Fitness and morale quick fixes**: condition 0x254, sharpness 0x250, jadedness 0x252, morale 0x264, contract happiness +0x5A/+0x5C. Then confirm the Yamal heal after Continue. This gives Heal and Inspire.
2. **Rest of the contract record**: transfer-status bits +0x57, contract type +0xC3, started/joined dates, loyalty bonus +0x38. Shares the already-verified contract pointer.
3. **Manager unlockables**: find your own staff object and test FM27 Mac's flags word at staff +0x3FC (bits 0x1 all players interested, 0x2 unsackable, 0x100 registration anytime, 0x200 numbers anytime). This is one field, and it is the most-asked-for human-manager feature.
4. **Club finances and facilities** (club.md in progress): balance, transfer and wage budgets, facilities, reputation, then supporters and ticket price. Guard the finance object vtable (compact versus full).
5. **Game date read** (FM27 Mac root `0x57749F8` + `0x7FC` as the starting guess). Needed for dated writes in 6-8.
6. **List edits on the player**: bans (Mac record layout), unhappiness (close by end date), retirement flags 0x3A0/0x3A1, languages, second nationality relations. Each one removes or edits records and never allocates.
7. **Game freeze flag** (freeze-flag.md) as the in-save alternative to `tools/freezer.py`.
8. **Staff contract, job, role ratings, licence**; then nation fields, stadium fields, competition reputation and prize money, referees, injury types. All are plain fields once each object type is found by vtable.
9. **Allocation-heavy operations**: promises, work permits, affiliations, club vision, future transfers, adding injuries or languages. These first need a safe game-heap allocator call on macOS. F27 reuses the game's own allocator (`vectorAllocator` in `offsets/layouts/macos.json`).
10. **Ownership moves** (last; highest risk): move to club, loan, release, free-agent signing, staff move, player swap. Copy F27's measured recipes (`Transfer/*.cs`, `Players/LoanCreator.cs`), which replay what the IGE and FMRTE write, and run Continue + save/reload checks after each.
11. **Code hooks** on ARM64 (only if wanted): development speed, golden-generation intake, force-accept transfers and contracts, no work permits or transfer windows. Each needs a byte-pattern site, a W^X-safe trampoline and an icache flush. F27 has the ARM64 machinery for development speed and the board preset.

---

## Sources

Web:
- FMRTE: https://www.fmrte.com/ (feature summary, Mac SIP note), https://www.fmrte.com/features (presets, moves, loans, unavailability, competitions, stadium stands, kits), https://docs.fmrte.com/players/overview/, https://docs.fmrte.com/staff-and-managers/staff/, https://docs.fmrte.com/clubs/overview/, https://docs.fmrte.com/clubs/editing-competitions/, https://docs.fmrte.com/nations/overview/, https://docs.fmrte.com/tools/presets/
- FMCET26: https://fearlessrevolution.com/viewtopic.php?t=37900 (first post and Updates 1-5; Windows only)
- IGE: Steam 26.2 announcement https://steamcommunity.com/games/3551340/announcements/detail/498348220977514955 (Kit Editor tile); 26.0.5 https://www.fmscout.com/a-fm26-update-26.0.5.html and https://community.sports-interactive.com/forums/topic/596811-fm26-update-2605-out-now/ (budget edits fixed, move crash and soft lock fixed); 26.1.x fixes via https://twistedvoxel.com/football-manager-26-update-26-1-0/ and https://www.footballmanagerblog.org/2025/10/fm26-bug-fixes-hotfix-patch-notes.html (fetch returned 403; quoted from search results); IGE capability guides https://allthings.how/football-manager-26-in-game-editor-buy-enable-and-edit-players/, https://www.operationsports.com/football-manager-26-best-uses-for-the-in-game-editor/, https://deltiasgaming.com/football-manager-26-in-game-editor-guide/
- Comparable third-party editor (cross-check of the feature universe): FM Live Editor 26, https://www.fmscout.com/a-fm-live-editor-26.html

Local (read-only):
- `sources/Football-Manager-27-Editor/README.md`, `CHANGELOG.md`, `offsets/layouts/macos.json` (club/nation/stadium/player field names, `managerUnlockables`, `gameDate`), `src/Fm27Editor.Core/{Players,Staff,Clubs,Nations,Competitions,Presets,Transfer,ForceAccept,Officials,Game}/*.cs`
- `sources/fm-editor/README.md`, `ROADMAP.md`, `src/fields/fm26/{player,staff,club,stadium}.rs`
- `docs/verified.md`, `docs/candidates/player.md`, `docs/candidates/freeze-flag.md` (read only), `docs/recipes.md`, `fmlib/fmmem.py`

---

## FM Live Editor 26 (FMLE26, by "Stam"): feature benchmark (added 2026-12-04)

Source: fmscout.com/a-fm-live-editor-26.html (page read 2026-12-04). Windows-only Nullsoft installer (`mods/not-installed/FM26-Live-Editor-v1.16.12/`), closed source; search/view free, saving edits needs a £5.49 licence. We do not run or decompile it; it is a checklist of what a complete live editor offers, so our tool aims at the same list. Status uses our docs: **done** = verified in `verified.md` and used; **mapped** = offset verified, no command yet; **cand** = candidate offset only; **todo** = nothing yet.

| FMLE26 feature | Our status | Where / next step |
|---|---|---|
| Search players/staff/clubs/nations/stadiums | done (players, staff, clubs) | recipes.md: vtable scan + name trace. Next: one cached index per launch (UID → address, name) so lookups are instant. |
| Player attributes + CA/PA + hidden + personality | done | make_perfect.py, rebalance.py |
| **Freeze player attributes** | **done** | player+0x37A bit 0x20 (game's own flag, in the save). Next: `freeze`/`unfreeze <names>` command. |
| Freeze staff attributes | cand | staff+0x1FA bit 0x20 (freeze-flag.md); test on one coach. |
| Positions, traits, reputation | mapped | positions 0x148-0x156, traits u64 0x308, reputation 0x256-0x25A. |
| Happiness / "boost morale" | todo | 0x264 is recomputed from reasons (test failed). Need the happiness-reasons list or the promise objects. |
| Heal injuries / fix fitness / remove bans | done (heal, fitness) / mapped (bans) | injury holder 0xF0; bans holder+0x18/+0x20. |
| Second nationality, languages, work permit, registration | todo | |
| Favourite/disliked clubs and people, relations | todo | |
| Contract: wage, dates, squad number, squad status | mapped | contract 0x2F0: wage +0x20, expiry +0x48, status +0x54 (labels verified), number +0x5D. |
| Release/bonus clauses, loyalty bonus | todo | clauses list on contract, not mapped. |
| Transfer/loan status | mapped | contract+0x57 bits (0x01 listed verified, 0x40 not for loan verified). |
| Move player to club / loan / free agent / release / cancel loan | todo (planned) | candidates/transfers.md. Out-moves need no allocation; in-moves need game calloc (plugin op 14). |
| Staff attributes, CA/PA, roles, licences, tendencies | done (attributes, CA/PA) / todo (rest) | staff_perfect.py |
| Club finances | done (balance, budgets, wages) | club+0x150 finance. |
| Club facilities, stadium, supporters, reputation | mapped / cand | club info +0x100, stadium team+0x78. |
| Kits, affiliations, ownership, benefactor, vision, staff allowance | todo | |
| Team cohesion, tactical familiarity, "inspire players" (mass actions) | todo | |
| Human manager: unsackable, register anytime, move manager | cand | manager +0x3FC unlockable flags (FM27 meanings). |
| Nations (rules, ranking, kits) | out of scope for now | user asked to skip nations. |
| Pending/undo edit system | partial | we snapshot before every write; next: one undo log per session. |
| Mass edits for a whole squad | partial | staff_perfect.py does a squad; generalise to players. |

Design lessons from FMLE26: (1) search is the entry point, so build the per-launch index first; (2) every edit is staged, shown, then applied, with undo (matches our snapshot-write-readback rule); (3) group "instant actions" (heal, fitness, morale, bans) as one-click squad-wide commands.
