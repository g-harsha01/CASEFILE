from game.engine import Case, Puzzle


second_case = Case(
    id="midnight_bell",
    title="The Midnight Bell",
    description="Trace a stolen harbor bell through a coded dispatch, a staff clue, and a storm-night ferry record.",
    briefing=(
        "The 18th-century Harbor Bell vanished from the island archive "
        "during a storm. The archive door was locked when staff arrived, "
        "and the restoration crew says the bell was never scheduled to move."
    ),
    difficulty="Intermediate",
    estimated_minutes=10,
    initial_clue="A heavy object leaves more than one kind of trail.",
    starting_puzzle_id="foundry_receipt",
    final_solution="The Harbor Bell was taken to the mainland foundry.",
    puzzles={
        "foundry_receipt": Puzzle(
            id="foundry_receipt",
            title="Dispatch Receipt",
            description=(
                "A dispatch receipt lists the mass of a custom bell cradle. "
                "In its corner is an unfamiliar trade mark: a stream of "
                "molten metal being poured into a square mold. No words "
                "name the business. "
                "but its ink has run. The three-digit mass can be rebuilt "
                "from the packing clerk's mnemonic: the hundreds digit is "
                "the number of corners on a triangle; the tens digit is the "
                "number of letters in BELL minus three; the units digit is "
                "twice the number of strings on a violin. What mass was "
                "written on the receipt, in kilograms?"
            ),
            answer="318",
            lead=(
                "The cradle's mass matches the Harbor Bell's inventory "
                "weight. The receipt's mark also appears on the packing "
                "strap found in the archive. Keep both details in mind "
                "while checking who had access to the workshop."
            ),
            hint="Work out each digit separately, then read them from hundreds to units.",
            unlocks=("workshop_log",),
        ),
        "workshop_log": Puzzle(
            id="workshop_log",
            title="Workshop Access Log",
            description=(
                "A note beside the key ledger says the person who signed "
                "out the cradle-room key used a three-letter seal: the "
                "14th, 9th, and 1st letters of the alphabet, in that order. "
                "The restoration roster has one matching staff member. "
                "What first name does the seal point to?"
            ),
            answer="NIA",
            lead=(
                "The seal points to Nia Vale. Her key was returned shortly "
                "before the night ferry loading window. Check the manifest "
                "to see whether a crate of the matching mass left that night."
            ),
            hint="Convert each numbered alphabet position to a letter, then check the roster.",
            unlocks=("ferry_manifest",),
        ),
        "ferry_manifest": Puzzle(
            id="ferry_manifest",
            title="Night Ferry Manifest",
            description=(
                "The manifest records a 318 kg crate under transfer seal "
                "NV-6. On storm nights, ferries depart every 35 minutes, "
                "starting at 22:05. The crate was loaded after the 23:15 "
                "workshop key return, and the final sailing before midnight "
                "was permitted. At what time did the crate leave? Use HH:MM."
            ),
            answer="23:50",
            lead=(
                "The matching crate left on the last permitted sailing. "
                "The manifest marks its route with a single letter, M. "
                "The ferry schedule uses M for its mainland crossing."
            ),
            hint="List the departures in 35-minute steps from 22:05, then apply both time limits.",
            unlocks=("final_deduction",),
        ),
        "final_deduction": Puzzle(
            id="final_deduction",
            title="Final Deduction",
            description=(
                "The evidence you uncovered is on your case board. Where "
                "was the Harbor Bell headed? Enter the destination."
            ),
            answer="MAINLAND FOUNDRY",
            lead="CASE SOLVED: The Harbor Bell was taken to the mainland foundry.",
            hint="Review the clues you collected and consider what the receipt mark and ferry route have in common.",
            unlocks=(),
        ),
    },
    time_limit_seconds=600,
)
