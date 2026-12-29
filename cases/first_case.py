
from game.engine import Case, Puzzle


first_case = Case(
    id="missing_researcher",
    title="The Missing Researcher",
    description="Trace a researcher's disappearance through facility records and archived messages.",
    briefing="Dr. Elias Voss has disappeared from the facility. Examine the investigation files and follow the evidence.",
    difficulty="Intermediate",
    estimated_minutes=10,

    initial_clue=(
        "Where numbers become names, "
        "the truth is hidden."
    ),

    starting_puzzle_id="research_notes",
    final_solution="Dr. Mira Sen helped Dr. Elias Voss leave the facility.",

    puzzles={

        "research_notes": Puzzle(
            id="research_notes",
            title="Research Notes",

            description="""
            A page from Dr. Voss's research notebook
            contains a strange numerical sequence.

            Inside the cover, Dr. Voss identifies
            Dr. Mira Sen as a research collaborator.

            The notebook uses the following letter mapping:

            A = 1, B = 2, C = 3 ... Z = 26

            Decode this sequence:

            13 - 9 - 18 - 1

            Whose name does it reveal?
            """,

            answer="MIRA",

            lead=(
                "The decoded name matches Dr. Mira Sen, "
                "listed as Voss's collaborator. Check the "
                "security records for her access credentials."
            ),

            hint="Think about how the alphabet is numbered, starting with A.",

            unlocks=("security_records",)
        ),

        "security_records": Puzzle(
            id="security_records",
            title="Security Records",

            description="""
            The maintenance log contains a formula
            for the north service door's daily override.

            The override is calculated by adding 400
            to the calendar day.

            The incident occurred on the 27th.

            At 21:42, the access audit records the resulting
            code with staff credential MS-17. The staff roster
            assigns MS-17 to Dr. Mira Sen.

            What was the four-digit override code?
            """,

            answer="0427",

            lead=(
                "The audit links Dr. Mira Sen's credential "
                "to code 0427 at the north service door. "
                "Check the archived message for a possible "
                "connection to Dr. Voss's exit."
            ),

            unlocks=("archived_messages",)
        ),

        "archived_messages": Puzzle(
            id="archived_messages",
            title="Archived Files",

            description="""
            An encrypted message was recovered:

            A note from M.S. to Dr. Voss names a destination.

            OPSUI

            The sender used a Caesar cipher with a
            shift of +1 when encrypting the message.

            What is the decoded word?
            """,

            answer="NORTH",

            lead=(
                "The message mentions the NORTH exit. "
                "Now examine the evidence and identify "
                "who helped Dr. Voss disappear."
            ),

            hint="Shift each letter one position backwards to decode the destination.",

            unlocks=("final_deduction",)
        ),

        "final_deduction": Puzzle(
            id="final_deduction",
            title="Final Deduction",

            description="""
            You have uncovered the following evidence:

            1. Research notes repeatedly identify MIRA.
               Dr. Voss's notebook names Dr. Mira Sen as
               his research collaborator.
            2. The security audit links her staff credential
               to override code 0427 at the north service
               door on the day he disappeared.
            3. A note from M.S. to Dr. Voss identifies the
               NORTH exit.

            The access record and message point to a planned
            exit. Match the initials and credential to the
            collaborator in the research notes.

            Who helped Dr. Voss leave the facility?

            Enter the person's full name.
            """,

            answer="MIRA SEN",

            lead=(
                "CASE SOLVED: Dr. Mira Sen helped "
                "Dr. Elias Voss leave the facility."
            ),

            unlocks=()
        ),
    }
)
