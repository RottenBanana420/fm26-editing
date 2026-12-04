"""FM26 26.3.2 macOS memory layout: every offset the commands use, in one place.

Status of each value is recorded in docs/verified.md (verified) or docs/candidates/ (not yet proven).
Player attribute offsets live in fmmem.py (ENCODED, DIRECT, CA, PA, UID, names).
"""

GAME_VERSION = "26.3.2+2329565"

# vtable RVAs inside game_plugin (object type checks)
PLAYER_VT = 0x5492830
STAFF_VT = 0x548CDC0
TEAM_VT = 0x54CD248
CLUB_VT = 0x54A6CF8
HUMAN_MANAGER_VT = 0x54B5B88
MODULE_END = 0x556C000          # game_plugin image end (heap scans start after it)

# player
P_TEAM = 0x128                  # team the player plays for
P_POSITIONS = 0x148              # 15 x u8 position ratings 1..20 (verified), order below
POSITIONS = ["GK", "SW", "DL", "DC", "DR", "DM", "ML", "MC", "MR", "AML", "AMC", "AMR", "ST", "WBL", "WBR"]
P_INJURY_HOLDER = 0xF0          # holder+0 / +8 = begin/end of injury pointer vector
P_TACTICAL_HOLDER = 0xF8        # tactical familiarity object (see TACTICAL_*)
P_SHARPNESS, P_JADED, P_CONDITION = 0x250, 0x252, 0x254   # u16; 10000 = full
P_FREEZE_BYTE, FREEZE_BIT = 0x37A, 0x20                    # game's own freeze flag (verified)
P_CONTRACT = 0x2F0

# staff
S_JOB = 0x170                   # job -> +0x10 team, +0x26 job code
S_ID = 0x214
S_SIZE = 0x220
S_NAME_FULL, S_NAME_FIRST_SUB, S_NAME_LAST_SUB, S_NAME_COMMON_SUB = 0x108, 0x118, 0x120, 0x128
S_CA, S_PA = 0xDA, 0xDC
S_PERSONALITY = 0x138           # 8 bytes, Controversy last
S_FREEZE_BYTE = 0x1FA           # CANDIDATE: same bit 0x20 as players
S_ENCODED = {  # shown = (raw + 2) // 5
    "Determination": 0x1D, "Goalkeeping": 0x2B, "Judging Player Ability": 0x2C,
    "Judging Player Potential": 0x2D, "Man Management": 0x2E, "Motivating": 0x2F,
    "Physiotherapy": 0x30, "Tactical Knowledge": 0x31, "Attacking": 0x32, "Defending": 0x33,
    "Fitness": 0x34, "Possession": 0x35, "Technical": 0x36, "Tactical": 0x37,
    "Judging Player Data": 0x3C, "Judging Team Data": 0x3D, "Presenting Data": 0x3E,
    "Sports Science": 0x3F, "Negotiating": 0x41, "Judging Staff Ability": 0x42, "Set Pieces": 0x43,
}
S_DIRECT = {"Authority": 0x14, "Working with Youngsters": 0x1C}

# team / club
T_CLUB = 0x30
T_SQUAD = 0x38                  # begin/end/cap of player pointers
T_MANAGER = 0x80                # head coach (human manager object for the user's team)
C_NAME = 0xC8
C_UID = 0x0C

# tactical familiarity (FM26 Mac, mapped 2026-12-04). player+0xF8 -> holder = a run of 0x100-byte blocks;
# block 0 = the tactic in use (the only one fm.py writes; later blocks hold other/older tactics).
# Block + i*0x20 (i = 0..6): vector begin/end/cap of u32 cells, +0x18 = area number i. The 7 areas are the 7
# category bars Mentality .. Width (which index is which is not known). Cell bits 0-13 = value x100.
# Block + 0xE0: vector of 0x10-byte position/role entries (u16 role code at +0, u16 value x100 at +0xE);
# candidate source of the two "Position/Role" bars. Block + 0xF8: u32 date.
TACTICAL_AREAS = [f"area {i}" for i in range(7)]
TACTICAL_STRIDE, TACTICAL_AREA_NO = 0x20, 0x18
TACTICAL_ROLES, TACTICAL_ROLE_SIZE, TACTICAL_ROLE_VALUE = 0xE0, 0x10, 0xE
TACTICAL_MAX, TACTICAL_MASK = 10000, 0x3FFF
