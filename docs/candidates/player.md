# Player field candidates: FM26 26.3.2 macOS (unverified)

> **Project on hiatus since 2026-12-06.** Kept as a record; see `docs/next-steps.md` before using it.

Offline prediction from source only (no live reads). Move a row to `docs/verified.md` only after a live check.

## Why the predictions are FM27 Mac offsets unchanged

1. **FM26 Win (fm-editor) = FM27 Win (27.1.0+2505117-steam) for every shared player field**: attributes 0x15F.., positions 0x150.., CA 0x264, reps 0x25E.., morale 0x26C, value/asking price 0x234, personality 0x2F8, DOB 0x310, nation 0x2F0, contract ptr 0x330 (wage +0x20, start +0x44, expiry +0x48, status +0x54, number +0x5D), PPMs 0x348, caps 0x3BC/0x3BE, team 0x130, UID 0x294.
2. **FM26 Mac (verified.md) = FM27 Mac (27.1.0+2505117-mac) for every field checked so far**: object size 0x3A8, attributes, positions, reps, CA/PA, height 0x226, full name/first/last/common names, personality, DOB, UID 0x394, team 0x128.
3. FM27 27.1.0 Mac and 27.1.1 Mac (`layouts/macos.json`) have the same player and contract offsets, so this layout has been stable across builds.

So the best guess for FM26 Mac is the FM27 Mac offset. Where FM27 has no field, apply the Win->Mac region rule that the FM27 profiles show:

| Win range (player object) | Mac = Win + | Evidence |
|---|---|---|
| 0x0F8..0x287 (injury holder, attributes, positions, condition, reps, CA, morale) | -0x8 | every FM27 field in the range; verified FM26 attrs/positions/reps/CA/height/team |
| 0x288..0x2A7 (person index, UID, retirement flags) | +0x100 | FM27 personIndex 0x290->0x390, id 0x294->0x394 (FM26 UID verified at 0x394), retirement 0x2A0->0x3A0 |
| 0x2C8..0x3C7 (names, nation, personality, DOB, contract ptr, PPMs, languages, caps) | -0x40 | every FM27 field in the range; verified FM26 names/personality/DOB |

Sub-record internals (contract, injuries, promises, languages, relations) are the same on both platforms in FM27, except the ban record (see below).

**Players who are also staff** (FM27 second player vtable, `db::ACTUAL_PLAYER_AND_NON_PLAYER`): every offset >= 0x280 moves +0xF8 (FM27 `subtypeInsertions`, both platforms). The fm-editor "secondary name block" at Win 0x3C0/0x3D0/0x3D8 is exactly this (0x2C8+0xF8). FM26 Mac's second vtable is unknown; the FM27 vtable gap (0x565B3B8 - 0x5655368 = 0x6050) suggests **MB+0x5498880** (low confidence; the FM26-to-FM27 vtable shift differs by ~0x1E8 between player and staff vtables, so search within ±0x1000). To check, look for objects whose full-name pointer sits at 0x288+0xF8 = 0x380.

Encodings (FM27 code): dates are `[u16 day-of-year, low 9 bits; upper bits are flags, keep them][i16 year]`, 1 Jan 1900 means no date. Condition/sharpness/jadedness are i16 0..10000. Morale is a byte 0..20.

## Table

| field | FM26 Win | FM27 Win | FM27 Mac | predicted FM26 Mac | type/encoding | confidence | how to verify |
|---|---|---|---|---|---|---|---|
| Condition (fitness, "Match Exercise" in FMRTE) | none | 0x25C | 0x254 | **0x254** | i16 0..10000 | high | Healthy rested first-teamer: 9000-10000. Right after a full match: 6000-8000. Heal writes 10000. |
| Match sharpness | none | 0x258 | 0x250 | **0x250** | i16 0..10000 | high | Regular starter is high (8000-10000). Unused reserve or player back from long injury is low (<6000). Should track the in-game sharpness icon. |
| Jadedness (FM26 IGE "Fatigue") | none | 0x25A | 0x252 | **0x252** | i16 0..1000 (FM IGE range) | high | Most players 0-200. A player marked "jaded"/"needs a rest" is high (hundreds). Heal/Inspire write 0. |
| Morale | 0x26C (direct) | 0x26C | 0x264 | **0x264** | u8 0..20 | high | Compare with the morale label (Superb ~ high teens/20, Poor ~ low). Also sits right after PA (0x25E) in the same -8 block. |
| Asking price / value | 0x234 (u32, "Market Value") | 0x234 | 0x22C | **0x22C** | i32, game base currency | high | Same order of magnitude as the in-game asking price/value (Yamal: hundreds of millions). |
| Body type | none | 0x230 | 0x228 | **0x228** | u8 1 Ectomorph..5 Endomorph | high | Value 1..5. |
| Height | 0x22E | 0x22E | 0x226 | 0x226 (already read 180 for Yamal) | u16 cm | high | Compare with profile (Yamal 180 cm). |
| Weight | none | none | none | not mapped | | none | No source has it. FM26 may use body type instead. Diff a player between saves after changing weight in the IGE if one exists. |
| Nationality info | none | 0x26E | 0x266 | **0x266** | u8 code: 80 Eligible, 81 Has Played, 83 Declared..90, 0 none | high | Senior international reads 81 or so. A player with no international links reads 0. |
| Treated as non-EU in Italy | none | 0x278 mask 0x08 | 0x270 mask 0x08 | **0x270 & 0x08** | bit | medium | Usually 0. Flip and check the Italian registration screen. |
| Nation (primary nationality) | 0x2F0 ptr | 0x2F0 | 0x2B0 | **0x2B0** | ptr -> nation object (name FM string at nation+0x18) | high | Yamal -> nation whose +0x18 string is "Spain". |
| Other nationalities, retired from internationals | none | relations ptr 0x300, record type 0x9 / 0xA | relations ptr 0x2C0 | **0x2C0** | ptr -> holder; holder+0 vector of 16-byte inline records (target ptr +0, kind +0xA, type +0xB, code +0xC, flags +0xD) | medium-high | Dual nationals have a type-0x9 record pointing at the 2nd nation. Same holder has competition registration (type 0x19), trained at club (0x48) and trained at nation (0x46). |
| International caps | 0x3BC (fm-editor calls it "Snr Apps") | 0x3BC | 0x37C | **0x37C** | i16 | high | Yamal: his senior Spain caps. 0 for non-internationals. |
| International goals | 0x3BE ("Snr Goals") | 0x3BE | 0x37E | **0x37E** | i16 | high | Yamal: his Spain goals. |
| Youth caps (U21/U20) | none | 0x3C0 | 0x380 | **0x380** | u8 | high | Small number, or 0 for players who went straight to the senior team. |
| Youth goals | none | 0x3C1 | 0x381 | **0x381** | u8 | high | |
| Arrived in country (Days in Country = game date minus this) | 0x3A8 (fm-editor mislabels it "Senior Debut") | 0x3A8 | 0x368 | **0x368** | date | high | Homegrown player: his birth date or youth join date. Foreign signing: transfer date. |
| Joined club | 0x3A4 ("Join Club Date") | contract.playerJoinedClub 0x3A4 (in player object) | 0x364 | **0x364** | date | high | Matches "Joined" on the contract screen (Yamal: academy join date). |
| Listing/event date (fm-editor only) | 0x3B4 | none | none | 0x374 (Win-0x40) | date | low | Unknown meaning. Check whether it changes when a player is transfer-listed. |
| Previous club (fm-editor only) | 0x390 ptr | none | none | 0x350 (Win-0x40) | ptr -> club? | low | Pointer into the heap. Check that target+0xC0 is a club name string. |
| Transfer date (fm-editor only) | 0x204 | none | none | 0x1FC (Win-8) | date | low | Kane witness on Win. On Mac, a recent signing should read a date near his move. |
| "Contract start" in player object (fm-editor only) | 0x250 | none | none | 0x248 (Win-8) | date | low | fm-editor witness only. The real contract start is contract+0x44. |
| "Weekly wage" in player object (fm-editor only) | 0x248 u16 | none | none | 0x240 (Win-8) | u16? | low | Probably not the wage (the wage is contract+0x20 i32). Treat as unknown. |
| Ethnicity | none | 0x315 | 0x2D5 | **0x2D5** | u8 0..10 | high | Right after DOB (0x2D0). |
| Hair colour / length / skin | none | 0x316 / 0x317 / 0x318 | 0x2D6 / 0x2D7 / 0x2D8 | **0x2D6 / 0x2D7 / 0x2D8** | u8 (hair length: 0 Fuzz, 1 Short, 2 Medium, 3 Long, 4 Bald, 5 Unknown) | high | Small values that fit the face shown in game. |
| Traits / PPMs | 0x348 (u64, bit = PPM id-1) | preferredMoves 0x348 | 0x308 | **0x308** | u64 bitmask; bits 0-60 are FMRTE's boxes, 49/50 are retirement career prefs, 61-63 hidden (62/63 demands FK/pens) | high | Count the set bits against the traits on the profile. Kane on Win: 80 04 08 00 00 0A 00 40. |
| Retirement planned | none | 0x2A0 mask 0x01 | 0x3A0 mask 0x01 | **0x3A0 & 0x01** | bit | medium-high | Set on veterans whose profile says "will retire at the end of the season". 0 for young players. The full "keep playing" also needs the retirement manager (FM27 Mac RVA 0x57782B8, unknown on FM26) and clearing PPM bits 49/50. |
| Retiring after spell at current club | none | 0x2A1 mask 0x80 | 0x3A1 mask 0x80 | **0x3A1 & 0x80** | bit | medium | Usually 0. |
| Person index | none | 0x290 | 0x390 | **0x390** | i32 | high | Small number, different from the UID at 0x394. Unhappiness records refer to persons by this. |
| Injury holder | none | 0xF8 | 0xF0 | **0xF0** | ptr -> holder; holder+0 = vector begin/end/cap of pointers to 0x38-byte injury records | high | Injured player: begin != end. Record: type ptr +0x08 (type object: id +0x08, name FM string +0x18, min days +0x38, extra days +0x3A), start date +0x20, min days u16 +0x28, extra days u16 +0x2A, treatment byte +0x30 (1 Physio, 2 Specialist, 4 Injection, 8 Isolation). Fit player: begin == end (or holder null). |
| How to heal | | | | | (FMRTE/FM27 Heal) set holder+0x08 (vector end) = holder+0x00 (begin), condition 0x254 = 10000, sharpness 0x250 = 10000, jadedness 0x252 = 0 | high | The injury disappears from the profile after Continue. Records are not freed. |
| Bans / suspensions | none | holder(0xF8)+0x18 vector | holder(0xF0)+0x18 vector | **[player+0xF0]+0x18** | vector of pointers to 0x20-byte records. **Mac record layout differs from Win:** Mac item i32 +0x08, start date +0x10, days i16 +0x14, scope +0x18, points +0x1A, reason +0x1B, matches +0x1C, fulfilled +0x1D (Win: item +0x0, scope +0x5, days +0x16, points +0x18, reason +0x1A) | medium (record fields), high (vector place) | Player suspended for N matches: one record with matches=N and days 0. Remove match bans by compacting the pointer array and pulling the end pointer back. |
| Contract ptr | 0x330 | 0x330 | 0x2F0 | **0x2F0** | ptr -> contract object. FM27 Mac vtable 0x56781E8; FM26 Mac vtable unknown (maybe near MB+0x54B56B0) | high | Pointer whose target's first qword is MB+vtable, and target+0x08 points back toward the player. |
| Contract: wage | contract+0x20 u32 | +0x20 | +0x20 | **[0x2F0]+0x20** | i32 weekly, base currency | high | Yamal's weekly wage. |
| Contract: job | contract+0x26 (fm-editor "type", Kane=1) | +0x26 job | +0x26 | +0x26 | i16 | medium | Players are 1? |
| Contract: rolling | | +0x2B mask 0x08 | same | +0x2B & 0x08 | bit | medium | Usually 0. |
| Contract: unhappiness list | | +0x30 ptr | same | **+0x30** | ptr -> header: i32 count +0, pointers from +8 to 0x1C-byte records (start date +0, end date +4, item1 +8, item2 +0xC, motive i16 +0x16, type +0x18, +0x1B unknown) | medium-high | Unhappy player: count > 0 and a record with an open end date. "End" motive = write the game date to +0x4. |
| Contract: loyalty bonus | | +0x38 | same | +0x38 | i32 | medium | 0 or a weekly amount. |
| Contract: started | +0x44 date | +0x44 | same | **+0x44** | date | high | Contract signed/started date. |
| Contract: expiry | +0x48 date | +0x48 | same | **+0x48** | date | high | Yamal: profile expiry (30/6/20xx). |
| Contract: joined (contract copy) | | +0x4C | same | +0x4C | date | high | |
| Contract: squad status / playing time | +0x54 u8 (verified Win) | +0x54 | same | **+0x54** | u8 index: 1 Star, 2 Important, 3 Regular Starter, 4 Squad, 5 Impact Sub, 7 Fringe, 9 Emergency Backup, 10 Breakthrough, 11 Future, 12 Hot Prospect, 13 Youngster, 14 B Team, 15-19 GK roles | high | Yamal: 1 (Star) or 2 (Important). |
| Contract: previous playing time | | +0x55 | same | +0x55 | u8 same codes | medium | |
| Contract: transfer/loan status flags | | +0x57 | same | **+0x57** | bits: 0x01 Transfer listed, 0x02 Loan listed, 0x08 By request, 0x10 Not for sale, 0x40 Not for loan | high | Most players 0. A transfer-listed player has 0x01. Untouchables may have 0x10. |
| Contract: happiness | | +0x5A | same | **+0x5A** | i8 -100..100 | high | Content player is positive. Inspire writes 100. |
| Contract: playing-time happiness | | +0x5C | same | **+0x5C** | i8 | high | Negative for a player unhappy about his playing time. |
| Contract: squad number | +0x5D (verified Win) | +0x5D | same | **+0x5D** | u8, 255 = none | high | Yamal: 19 (his shirt number in 25/26) or whatever the profile shows. |
| Contract: clauses and bonuses | | +0x68 vector | same | **+0x68** | begin/end/cap of 8-byte inline entries: value i32 (-1 unused), param i16, type i16 (11 one-year extension after league games, 13 wage rise after league games, 22 optional extension by club, 32 appearance fee, 34 clean sheet bonus, 38 unused sub fee, 39 assist bonus). Release clauses are probably other type codes (not documented in FM27) | medium-high | Entry count matches the contract's clause list. Find the release-clause type by matching its value to the minimum fee shown. |
| Contract: future playing time + year | | +0xB8 / +0xBC | same | +0xB8 u8 / +0xBC i16 | | medium | Set when a promised status starts in a later year. |
| Contract: type | | +0xC3 | same | **+0xC3** | u8 0 Part Time, 1 Full Time, 2 Amateur, 3 Youth, 6 Non-contract | medium-high | Pro first-teamer: 1. |
| Contract: team / senior team / club | | +0x10 / +0x18 / +0x30 (`teamClub`) | same | +0x10 / +0x18 | ptr | medium | +0x10 team, team+0x30 is the club. |
| Loan: current loan holder | | 0x338 | 0x2F8 | **0x2F8** | ptr (loan contract object, FM27 Mac vtable 0x5681968) | medium | Non-null only for players on loan. Its contract has the same layout. Loan-listed is contract+0x57 bit 0x02. |
| Future transfers / offered contracts | | 0x328 | 0x2E8 | **0x2E8** | ptr -> holder, +0 vector of records (contract ptr +0x10, offer id +0x28); date vector at holder+0x50 on Mac (Win +0x38) | medium | Usually empty. Non-empty for a player with an agreed pre-contract. |
| Promises | | 0x360 | 0x320 | **0x320** | ptr -> holder, +0 vector of pointers to 0x60-byte records (manager +0x18, person +0x20, club +0x28, team +0x30, made date +0x38, deadline +0x3C, params +0x40/+0x44, type +0x4E) | medium | Players you made promises to have entries. |
| Languages | 0x378 ("Squad Record" ptr in fm-editor, actually this) | 0x378 | 0x338 | **0x338** | vector of pointers to 16-byte records (language ptr +0, value byte +8; language name FM string at language+0x18) | high | Yamal: Spanish (and Catalan) with high values. |
| City of birth | | 0x308 | 0x2C8 | **0x2C8** | ptr -> city (name +0x18, nation +0x20) | high | Yamal: Esplugues de Llobregat / Mataró. |
| Career plans | | 0x350 | 0x310 | 0x310 | container, 16-byte records | medium | |
| Tactical understanding (FM26 has this) | | 0x100 | 0xF8 | **0xF8** | ptr -> 6 vectors of dwords 0x20 apart (bits 0-13 = value x100), role vector at +0xC0 (0x10-byte entries, u16 at +0xE = value x100) | medium | Max preset writes 10000. |
| Team cohesion | | relations holder+0x18 | same | [0x2C0]+0x18 | 8-byte entries: i32 item index, kind byte +4 (1 = club), sbyte value +5 | medium | Settled player at his club: high value. Improve writes 100. |
| Team (playing) | 0x130 | 0x130 | 0x128 | 0x128 (verified) | ptr | — | |
| Transfer proposals list | | global root RVA, person +0x38 | Mac root 0x57749F8 + 0x20 | FM26 RVA unknown | | low | Needs a global RVA search, not a player offset. |
| Development speed / training focus / individual training | none | none | none | not mapped | | none | No source maps them. Look at the gap 0x18D..0x225 (Mac) after the attributes and the 0x26x person block. |
| Preferred foot | derived | derived | derived | Left Foot 0x16F / Right Foot 0x170 (attributes, already verified) | encoded | — | There is no separate field. |

## In-match player object (separate object, only during a match)
FM27 Mac: in-match player vtable 0x576BBF0, data +0x470 -> data object, source person +0x20, condition +0x2158 (live +0x2204), morale +0x1233. Win offsets differ (+0x478, +0x28, +0x2168, +0x123B), so FM26 Mac is likely the FM27 Mac values. Low priority, low confidence.

## Suggested live check order
1. Read 0x250/0x252/0x254 as i16 and 0x264 as u8 for 20 Barcelona players: sharpness and condition should be 5000..10000, jadedness small, morale 0..20.
2. Read [player+0xF0]: compare the injured players in the Barcelona squad with the rest. Then [holder]+0x18 for a suspended player.
3. Read [player+0x2F0]: take its first qword (contract vtable), then +0x20 wage, +0x48 expiry, +0x54 status, +0x5D number, +0x57 flags, +0x5A/+0x5C happiness against Yamal's contract screen.
4. 0x37C/0x37E caps and goals, 0x2B0 nation, 0x308 PPMs against Yamal's profile.
