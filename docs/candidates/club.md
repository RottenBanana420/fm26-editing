# Candidates: club, team, finance, world, human manager (FM26 26.3.2 macOS)

> **Project on hiatus since 2026-12-06.** Kept as a record; see `docs/next-steps.md` before using it.

Offline research only, from source code, without the live game. Nothing here is verified. Verify each row live, then move it to `verified.md` with its witness.

Sources:
- FM26 Win: `sources/fm-editor/src/fields/fm26/{club,stadium}.rs`, `docs/fm26/memory-layout.md`
- FM27 Win/Mac: `sources/Football-Manager-27-Editor/offsets/27.1.0+2505117-{steam,mac}.json` (27.1.1 and 27.0.1 checked for drift), C# in `src/Fm27Editor.Core/{Clubs,Staff,Game}`

## Why FM27 Mac is the main predictor
- Every FM26 Mac offset verified so far equals the FM27 Mac profile: player team 0x128, CA 0x25C, reputations 0x256..0x25A, full name 0x288, DOB 0x2D0, UID 0x394; staff job 0x170, ID 0x214, names 0x108.., team+0x30 -> club, club+0xC0 -> name.
- FM26 Win player/staff offsets also equal FM27 Win. FM26 and FM27 share the object layouts.
- FM27 Win and FM27 Mac club offsets are almost all identical, unlike the player offsets (Mac -8 / -0x40) and staff offsets (+0xC8). The differences: ticket price (finance+0x10 Win, +0x864 Mac) and `stadiumChanges.vector` (+8 on Mac).
- **Conflict**: the FM26 Win editor (fm-editor) does not match FM27 in the club sub-records. Its info sub-record fields sit 8 lower (year founded 0xD0 vs 0xD8; supporter % 0xFE.. vs 0x106..), and its finance fields sit 8 higher (balance 0x14 vs 0xC). fm-editor measured these on the April 2026 build and says they "did not move" in the 2026-10 patch. FM27 Mac is the first guess below, and the FM26-Win-derived value is the fallback. One live read of Barcelona's club decides it for each sub-record.
- Module RVAs (vtables, global roots) do NOT carry over: the FM26 Mac player vtable is FM27 Mac minus 0x1C2B38 and the staff vtable is minus 0x1C2FE0, so the delta is not constant. Get vtables by reading club+0, team+0 etc. Find roots by scanning `__DATA` (FM26 Mac arm64: `__DATA_CONST` 0x5334000-0x5524000, `__DATA` 0x5524000-0x556C000, checked with `otool -l` on `/Applications/fm.app/.../game_plugin` arm64 slice).

Encodings: money is int32 in GBP (pounds, not pence; max about £2.147bn), whatever currency the UI shows. Dates are `[i16 day-of-year][i16 year]`, and 1/1/1900 means none. Strings are FM string pointers. Facilities/supporter attributes are u8, 1..20 direct.

Confidence: H = FM27 Win and Mac agree, the FM26 Win editor agrees too or does not map the field, and the object it sits in is already verified on FM26 Mac. M = FM27 Win/Mac agree but FM26 Win disagrees or does not map the field, or the field sits in an unverified sub-object. L = build-sensitive, or inferred.

## Club object (from team+0x30)
| field | FM26 Win | FM27 Win | FM27 Mac | predicted FM26 Mac | encoding | conf | how to verify |
|---|---|---|---|---|---|---|---|
| vtable | n/a | 0x4E3C1C8 | 0x56693C8 | read club+0 (expect about MB+0x54A6xxx, i.e. FM27 Mac - ~0x1C2D00) | ptr | - | same value for all clubs |
| club ID | 0x0C | 0x0C | 0x0C | 0x0C | u32 | H | Barcelona ID small (FM DB); FM26 Win: Bayern 915, Spurs 728 |
| index in clubs array | 0x08 | - | - | 0x08 | u32 | M | sequential across array |
| teams vector | 0x18 | 0x18 | 0x18 | 0x18 | begin/end/cap of team ptrs; [0] = first team | H | [0] must equal Barça's first-team address you already have |
| relationships | - | 0x48 vector | 0x48 | 0x48 | inline vector of 0x10-byte records (target ptr +0, reason i16 +8, kind +0xA, value +0xC, flags +0xD) | M | Barça should have a rival row -> Real Madrid / Espanyol |
| medical / coaching / scouting staff | - | 0x60 / 0x78 / 0x90 | same | same | vectors | M | entries carry staff vtable MB+0x548CDC0 |
| fan/attendance sub-record ("stadium" in fm-editor) | ptr 0xB0 | 0xB0 | 0xB0 | 0xB0 | ptr | H | see sub-record table |
| gender | 0x161 | 0xB9 | 0xB9 | 0xB9 (alt 0x161) | u8 | M | 0 = men's club |
| name | 0xC0 (fm-editor calls it "full name") | 0xC0 | 0xC0 | **0xC0 verified** | FM string | verified | "Barcelona" |
| short name | 0xC8 | 0xC8 | 0xC8 | 0xC8 | FM string | H | short name |
| nation | - | 0xD8 | 0xD8 | 0xD8 | ptr -> nation; nation+0x18 = name | H | -> "Spain" |
| city | - | - | 0xF8 | 0xF8 | ptr -> city; city+0x18 name | M | -> "Barcelona" |
| info sub-record | ptr 0x100 | 0x100 | 0x100 | 0x100 | ptr | H | see info table |
| training ground | ptr 0x140 | - | - | 0x140 | ptr -> stadium entity | M | entity+0x40 name -> Barça's training ground (Ciutat Esportiva Joan Gamper) |
| sponsors | - | 0x130 | 0x130 | 0x130 | ptr -> vector header (begin/end) of ptrs to 0x18-byte records | M | see finance lists |
| regional divisions | - | 0x138 | 0x138 | 0x138 | ptr -> vector, 0xC-byte records, level +0xA | L | |
| affiliations | - | 0x118 | 0x118 | 0x118 | inline vector, 0x38-byte records | M | Barça affiliates in game (Affiliates screen) |
| finance object | ptr 0x150 | 0x150 | 0x150 | 0x150 | ptr; full object vtable FM27 Mac 0x566A398 (size 0x8B0), compact 0x5669EC0 (size 0x38, small clubs) | H | Barça must have the full one; read finance+0 |
| club status (pro/semi/amateur) | - | 0x16A | 0x16A | 0x16A | u8 | M | Barça = professional |
| team UID (first team) | 0x17C | - | - | 0x17C | u32 = club ID + 1 | L | compare club+0x0C |

## Info sub-record (club+0x100 ->)
FM27 values first; the FM26 Win column is fm-editor's offset. If FM27's offset reads junk, try FM27-8 (the FM26 Win pattern).
| field | FM26 Win | FM27 Win | FM27 Mac | predicted FM26 Mac | encoding | conf | how to verify |
|---|---|---|---|---|---|---|---|
| abbreviations 1..3 | 0x00/0x08/0x10 | - | - | 0x00/0x08/0x10 | FM string | M | "BAR" style |
| debts holder | - | debtsPointer 0x100 = this object | same | info+0x50 = debts vector | see finance lists | M | |
| season ticket holders | 0xB8 | 0xC0 | 0xC0 | 0xC0 (alt 0xB8) | i32 | M | Club Info screen |
| year founded | 0xD0 | 0xD8 | 0xD8 | 0xD8 (alt 0xD0) | i16 | M | **1899** for Barcelona: best first check |
| owner status / chairman status | 0xD6 | 0xDE | 0xDE | 0xDE (alt 0xD6) | i16 | M | |
| social media followers | 0xF0 | 0xF8 | 0xF8 | 0xF8 (alt 0xF0) | i32 | M | tens of millions for Barça |
| supporters Hardcore/Core/Family/FairWeather/Corporate/Casual % | 0xFE..0x103 | 0x106..0x10B | same | 0x106..0x10B (alt 0xFE..) | u8 x6 | M | the six sum to 100 |
| supporter Loyalty/Passion/Patience/Affluence/Temperament/Expectations | 0x10C..0x111 | 0x114..0x119 | same | 0x114..0x119 (alt 0x10C..) | u8 1..20 | M | Supporters screen |
| training facilities | 0x123 (labelled training) | 0x120 | 0x120 | 0x120 | u8 1..20 | M | Facilities screen. fm-editor's facility labels look shifted; trust FM27 names |
| club morale / atmosphere | 0x119 ("youth academy") | 0x121 | 0x121 | 0x121 | u8 | L | |
| youth importance | 0x11E ("youth improvement") | 0x126 | 0x126 | 0x126 | u8 | M | |
| ownership type | - | 0x129 | 0x129 | 0x129 | u8 | M | Barça = member-owned |
| chairperson title | - | 0x12A | 0x12A | 0x12A | u8 | L | |
| youth facilities | 0x118 / 0x123 | 0x12B | 0x12B | 0x12B | u8 1..20 | M | Facilities screen |
| junior coaching | 0x124 | 0x12C | 0x12C | 0x12C | u8 1..20 | M | same; FM26 Win +8 = FM27 |
| youth recruitment | 0x125 | 0x12D | 0x12D | 0x12D | u8 1..20 | M | same |

## Fan/attendance sub-record (club+0xB0 ->)
| field | FM26 Win | FM27 Win | FM27 Mac | predicted FM26 Mac | encoding | conf | how to verify |
|---|---|---|---|---|---|---|---|
| average / min / max attendance | 0x68/0x6C/0x70 | same | same | 0x68/0x6C/0x70 | i32 | H | Club Info: attendances |
| kit vector holder | - | +0x78 vector (transferClauses.pointer 0xB0, ClubKits.cs) | same | +0x78 | vector of ptrs; record = ptr-8, 0x28 bytes: [2] kit (0 home,1 away,2 third), [3] type (3 shirt, 2 GK shirt, 4 shorts, 5 socks), +4 flags, +8 five u32 colours, +0x1C style | M | home shirt colours = Barça blaugrana |
| nickname | 0x90 | - | - | 0x90 | FM string | M | "Blaugrana" / "Culers" |
| foreground / background colour | - | 0xA0 / 0xA8 | same | 0xA0 / 0xA8 | u32 colour | M | Barça club colours |

## Finance object (club+0x150 ->), full vtable only
| field | FM26 Win | FM27 Win | FM27 Mac | predicted FM26 Mac | encoding | conf | how to verify |
|---|---|---|---|---|---|---|---|
| **balance** | 0x14 | 0x0C | 0x0C | **0x0C** (alt 0x14) | i32 £ | H on FM27 (stable 27.0-27.1, both OS); M for FM26 | Finances > Overview "Balance" (convert to £ if UI shows €; FM uses fixed rates) |
| avg ticket price | f32 0x18 | f32 0x10 | f32 0x864 | 0x864 (alt 0x10 / 0x18) | f32 £ | L | Finances: ticket price |
| avg season ticket | f32 0x1C | - | - | ? | f32 | L | |
| embargo start / end / appeal | - | 0x24/0x28/0x2C | same | same | date | M | 1/1/1900 (none) for Barça unless embargoed |
| embargo age restriction / reason | - | 0x30 / 0x33 | same | same | u8 | M | 0 |
| rich benefactor (sugar daddy) | - | 0x34 | 0x34 | 0x34 | u8 enum (0 none) | M | Barça = 0. FMRTE "Rich Benefactor" dropdown |
| transfer spend this month | - | 0x29C | same | 0x29C | i32 £ | L | |
| players sold total / season | - | 0x32C / 0x55C | same | same | i32 £ | L | |
| spent this season | - | 0x4CC | same | 0x4CC | i32 £ | L | |
| monthly statements | - | base 0x278, stride 0x118, 5 periods; expenditure at +0, income at +0x9C | same | same | i32 £ each; income: gate 0, other 4, season tickets 8, interest 0xC, investments 0x10, merchandising 0x14, players sold 0x18, sponsorship 0x1C, match day 0x20, grants 0x2C; expenditure: other 0, loan repay 4, fines 8, ground 0xC, player wages 0x10, staff wages 0x14, bonuses 0x1C, loyalty 0x20, transfers 0x24, VAT 0x38, NI 0x3C | L | Finances > Income statement, current month |
| **transfer budget remaining** | budget sub (finance+0x48 ->) +0x08 | 0x7C4 | 0x7C4 | **0x7C4** | i32 £ | M | Finances "Transfer budget" (remaining) |
| **transfer budget (season)** | budget +0x04 | 0x7C8 | 0x7C8 | **0x7C8** | i32 £ | M | board-set season budget |
| % of transfer revenue to budget | - | 0x7D0 | same | 0x7D0 | i32 | M | 0..100 |
| stadium rental per year | - | 0x7F8 | same | 0x7F8 | i32 £ | L | 0 for Barça (owns ground) |
| **wage budget** | budget +0x0C | 0x808 | 0x808 | **0x808** | i32 £ per year? (FMRTE shows weekly/annual; check) | M | Finances "Wage budget": compare x52 / /52 |
| max wage | - | 0x80C | same | 0x80C | i32 £ | L | |
| wage bill | - | 0x810 | same | 0x810 | i32 £ | L | |
| wages used | - | 0x814 | same | 0x814 | i32 £ | M | current wage spend ≈ budget for Barça |
| corporate facilities | - | 0x8AD (27.0.1: 0x8A9) | 0x8AD (27.0.1 Mac: 0x8A9) | 0x8AD or 0x8A9 | u8 1..20 | L (moves between builds) | Facilities screen |

The FM26 Win editor puts the budgets in a separate sub-object (finance+0x48 -> +4/+8/+0xC). FM27 finds them inline at 0x7C4..0x814 and checks the vtable, because small clubs have a 0x38-byte finance object. If finance+0x48 holds a heap pointer on FM26 Mac, also try that chain.

### Finance lists
| field | FM26 Win | FM27 Win | FM27 Mac | predicted FM26 Mac | encoding | conf | how to verify |
|---|---|---|---|---|---|---|---|
| sponsors | - | club+0x130 -> {begin,end} of ptrs | same | same | record 0x18: start date +0, end date +4, total i32 £ +8, type u8 +0x14, renew +0x15, fixed +0x16 | M | Finances > Sponsors (count and amounts) |
| debts / loans | - | club+0x100 (info) -> +0x50 vector of ptrs | same | same | record 0x1C: original i32 +0, monthly repayment +4, monthly interest +8, end date +0x10, start date +0x14, source +0x18, interest-only +0x1A | M | Barça has real debts in the database; Finances > Debt |
| affiliations | - | club+0x118 inline vector | same | same | record 0x38: parent ptr +0, feeder ptr +8, annual fee +0x10, flags +0x1C (friendlies/first option/loans), scouting +0x1D, start +0x20, end +0x24, type +0x30, friendly chance +0x33, parent wage % +0x36 | M | Affiliates list |
| club vision | - | club+0x18 -> teams[0] -> +0xA0 -> +0xC8 holder -> +0x78 vector | same | same | items: start +0x20, end +0x24, target i32 +0x28, type +0x2C, importance +0x2D, source +0x30, status +0x38 | L | Club Vision screen count |

## Team object (club+0x18 vector, or player+0x128)
| field | FM26 Win | FM27 Win | FM27 Mac | predicted FM26 Mac | encoding | conf | how to verify |
|---|---|---|---|---|---|---|---|
| classification / age limit | - | 0x28 / 0x2C | same | same | u8 / u8 | M | first team vs B/U19 |
| club | 0x30 | (0x30) | 0x30 | **0x30 verified** | ptr | verified | |
| squad | - | 0x38 | 0x38 | 0x38 | vector of player ptrs | H | contains Yamal |
| division | - | - | 0x60 | 0x60 | ptr -> competition (+0x40 name) | M | "La Liga" / "LaLiga EA Sports" |
| home stadium | 0x78 | - | 0x70 | 0x70 (alt 0x78) | ptr -> stadium entity | M | entity+0x40 = Barça's stadium name |
| head coach / manager | - | (allowances.teamManager 0x80) | 0x80 | 0x80 | ptr -> staff object | M | if the user manages Barça: the human manager |
| captain / vice-captain | - | 0x88 / 0x90 | same | same | ptr -> player | H | Barça captain in game |
| continental competition | - | - | 0x98 | 0x98 | ptr | L | Champions League |
| **club reputation** | not found | 0xA8 | 0xA8 | **team+0xA8** (first team) | i16 (0..10000) | M | Barça ~9000+ (stars on Club Info) |

## Stadium entity (FM26 Win, FM27 Win and FM27 Mac all agree)
| field | FM26 Win | FM27 Win | FM27 Mac | predicted FM26 Mac | encoding | conf | how to verify |
|---|---|---|---|---|---|---|---|
| ID | 0x0C | 0x0C | 0x0C | 0x0C | u32 | H | |
| name / alt name | 0x40 / 0x48 | 0x40 | 0x40 | 0x40 / 0x48 | FM string | H | Barça stadium name |
| pitch last relaid / relay required / build / rebuild date | - | 0x28/0x2C/0x30/0x34 | same | same | date | M | |
| capacity / seated / used / all-seater / expansion | 0x7C/0x80/0x84/0x88/0x8C | same | same | same | i32 | H | Stadium screen capacity |
| owner club | 0x90 | 0x90 | 0x90 | 0x90 | ptr -> club | H | -> Barça club address |
| pitch length / width | 0x98/0x9A | same | same | same | u16 x10 | H | e.g. 1050 x 680 |
| pitch condition / decay / type / flags | - | 0xA8/0xAA/0xAD/0xB6 | same | same | u8 | M | |
| record stride (flat array) | 0xC0 | 0xC0 | 0xC0 | 0xC0 | | H | |

## World / globals
| field | FM26 Win | FM27 Win | FM27 Mac | predicted FM26 Mac | encoding | conf | how to verify |
|---|---|---|---|---|---|---|---|
| clubs array slot | GP+0x4E49830 | AOB-found; clubs anchor | module 0x57A3180 (27.1.1: 0x57B3170) | unknown RVA in `__DATA` 0x5524000-0x556C000 | {begin,end} of club ptrs, about 48k entries | M (method) | scan `__DATA` qwords for a begin/end pair whose entries carry the club vtable (read from Barça's club+0) |
| arrays relative to clubs slot | persons -0x1B8, staff -0x170, referees -0x140, agents -0x20, teams +0x90 | same pattern (FM Studio) | players 0x57A2FC8 = clubs-0x1B8; staff 0x57A3010 = -0x170; officials -0x140 | same deltas once the clubs slot is found | {begin,end} | M | staff slot entries carry MB+0x548CDC0 |
| nation / competition / stadium lists | | root 0x586EBA0 | root 0x57A3100 (= clubs-0x80) + listOffset nation 0x1B48 / comp 0x1B78 / stadium 0x1AA0 | clubs-0x80 -> ptr -> +listOffset | vector | L | |
| **current game date** | rva_current_date 0 (unknown) | root 0x586CA20 -> obj +0x7DC | root 0x57749F8 -> obj (vtable 0x56C5FE0) +0x7FC; cross-check root 0x5776800 -> obj (vtable 0x56C6128) +0x7E4 | obj +0x7FC (cross-check +0x7E4), root unknown | `[i16 day-of-year][i16 year]` (day & 0x1FF) | M | scan every qword p in `__DATA`; keep those where *(p)+0x7FC decodes to the in-game date shown on screen; confirm with a second root whose object +0x7E4 gives the same date; advance a day and re-read |
| nation youth rating | - | nation+0x108 -> +0x86C | nation+0x110 -> +0x874 | nation+0x110 -> +0x874 | i16 | M | Spain's youth rating (FMRTE nation screen) |
| nation economic factor | - | 0x1F0 | 0x1F8 | 0x1F8 | u8 | M | |
| nation name / short | - | 0x18 / 0x28 | 0x18 / 0x20 | 0x18 / 0x20 | FM string | H | club+0xD8 -> "Spain" |
| competition name / reputation | - | 0x40 / 0x188 | 0x40 / 0x188 | 0x40 / 0x188 | FM string / i16 | M | team+0x60 -> "LaLiga" |
| comp prize money per win/draw/defeat | - | 0x14C/0x150/0x154 (in prize holder) | same | same | i32 £ | L | |

## Human manager
FM27 Mac: the staff vector holds staff objects directly (`directStaffVector`). The human manager is a separate class: kinds[2], `manager=true`, staff vtable 0x5678900, `personAnchor` 0x340. The staff fields (CA 0xDA, reputations 0xD4..0xD8, attributes 0x10..0x43, raw x5 like AI staff) sit at the object start. The person fields sit at object + 0x340 with the same relative offsets as AI staff.
| field | FM26 Win | FM27 Win (from staff part) | FM27 Mac (from object) | predicted FM26 Mac | encoding | conf | how to verify |
|---|---|---|---|---|---|---|---|
| vtable | - | 0x4E2170C | 0x5678900 | read it: about MB+0x54B5xxx (FM27 Mac - ~0x1C2D00) | ptr | - | only 1 object with it (1 human) |
| staff attributes / CA / PA / reps | standard | standard | standard (0x10..0xDC) | same as AI staff | as AI staff | M | manager profile |
| full / first / last / common name | name ptr +0x490 ("+0x350 hybrid") | person = staff+0x440 | 0x340+0x108 = 0x448 / 0x458 / 0x460 / 0x468 | 0x448.. | FM string / name entry | M | user's manager name |
| personality | +0x350 shift | | 0x340+0x138 = 0x478 | 0x478 | u8 x8 | M | |
| DOB | | | 0x340+0x150 = 0x490 | 0x490 | date | M | manager DOB |
| job | 0x1A8+0x350 = 0x4F8 | | 0x340+0x170 = 0x4B0 | 0x4B0 | ptr -> job; job+0x08 -> person (object+0x340, `jobPersonAnchor` 0x208 for staff); +0x10 team; +0x26 job code | M | job+0x10 -> Barça team |
| staff ID | | | 0x340+0x214 = 0x554 | 0x554 | u32 | M | |
| manager attributes: FinancialControl, SquadDiscipline, ClubPlayerLoyalty, TacticalConsistency, DomesticPlayerBias, HandsOnApproach, MediaHandling | - | 0x42D..0x433 | 0x42D..0x433 | 0x42D..0x433 | u8 1..100 stored as is | M | Manager profile / preferences |
| **unlockables flags** | - | 0x3FC | 0x3FC | **0x3FC** | u32 bits: 0x1 all players interested, 0x2 become unsackable, 0x100 squad registration anytime, 0x200 squad numbers anytime | M | read u32: expect 0 on a fresh save; set 0x2, save + reload, confirm |
| Mscc record (extra staff allowances) | - | +0x388 ptr -> +0x116C 21-byte block | same | same | u8 counts | L | |

How to find the human manager on FM26 Mac (cheapest first):
1. Barça first team +0x80 -> staff object. If the user manages Barça, its vtable is not MB+0x548CDC0 (AI staff) and object+0x340+0x108 is the user's manager name.
2. Find the staff array slot (clubs slot - 0x170) and read the last entry. That is how FM26 Win does it (`ptr_staff` end - 8); FM27 Mac does not rely on it.
3. Heap scan for the vtable found in step 1. There should be exactly one object with it.

## Live check order (single Barcelona session)
1. club = team+0x30. Read club+0x0C (ID), club+0xD8 -> nation name, club+0x150 -> finance; finance+0 vtable.
2. finance+0x0C (balance) against the Finances screen in £. If it fails, try +0x14.
3. finance+0x7C4/0x7C8/0x808/0x814 against the transfer and wage budgets.
4. info (club+0x100) +0xD8 == 1899? Otherwise +0xD0. Then supporter % (sum 100) and facilities.
5. team+0xA8 reputation; team+0x70 -> stadium +0x40 name and +0x7C capacity.
6. team+0x80 -> manager; +0x3FC flags.
