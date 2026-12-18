
from game.engine import Case, Puzzle


first_case = Case(
    title="The Missing Researcher",

    initial_clue=(
        "Where numbers become names, "
        "the truth is hidden."
    ),

    starting_puzzle_id="research_notes",

    puzzles={

        "research_notes": Puzzle(
            id="research_notes",
            title="Research Notes",

            description="""
            A page from Dr. Voss's research notebook
            contains a strange numerical sequence.

            The notebook uses the following letter mapping:

            A = 1, B = 2, C = 3 ... Z = 26

            Decode this sequence:

            13 - 9 - 18 - 1

            Whose name does it reveal?
            """,

            answer="MIRA",

            lead=(
                "The name MIRA appears repeatedly in "
                "the research notes. Investigate the "
                "security records to find out why."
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

            What was the four-digit override code?
            """,

            answer="0427",

            lead=(
                "The north service door was accessed "
                "using override code 0427. An archived "
                "message may explain what happened there."
            ),

            unlocks=("archived_messages",)
        ),

        "archived_messages": Puzzle(
            id="archived_messages",
            title="Archived Messages",

            description="""
            An encrypted message was recovered:

            OPSUI

            The sender used a Caesar cipher with a
            shift of +1 when encrypting the message.

            Shift each letter one position backwards
            to decode the destination.

            What is the decoded word?
            """,

            answer="NORTH",

            lead=(
                "The message mentions the NORTH exit. "
                "Now examine the evidence and identify "
                "who helped Dr. Voss disappear."
            ),

            unlocks=("final_deduction",)
        ),

        "final_deduction": Puzzle(
            id="final_deduction",
            title="Final Deduction",

            description="""
            You have uncovered the following evidence:

            1. Research notes repeatedly identify MIRA.
            2. Security records confirm that the north
               service door was accessed using code 0427.
            3. An archived message identifies the NORTH
               exit as the meeting destination.

            Dr. Voss's disappearance was not accidental.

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
