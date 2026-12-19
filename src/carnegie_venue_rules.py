"""Carnegie Hall chapter: the mapping from the description field of an event to one of ten kinds.

Shared by carnegie_venue.py (which applies it) and carnegie_venue_pages.py (which prints it in the method section).
An event goes to the first kind in this order that holds at least one of its description values; an event with no
description is NONE.
"""
ORDER = [("ORCH", ["symphony orchestra performance", "chamber orchestra performance"]),
         ("CHORORCH", ["choir and orchestra performance"]),
         ("BAND", ["concert band performance"]),
         ("CHORAL", ["choir performance"]),
         ("CHAMBER", ["chamber music performance"]),
         ("RECITAL", ["solo recital", "duo recital", "joint recital", "vocal performance"]),
         ("EDU", ["student performance", "children's concert", "master class", "workshop", "competition",
                  "audition", "open rehearsal", "rehearsal"]),
         ("MIXED", ["multiple performances", "benefit performance", "tribute", "variety show", "radio broadcast",
                    "recording session"]),
         ("NONMUSIC", ["meeting", "religious event", "lecture", "screening", "travelogue", "graduation",
                       "awards ceremony", "symposium", "exhibition", "conference", "debate", "fashion show",
                       "reception", "pre-concert lecture"])]
STUDENT = ["student performance", "children's concert"]   # events left out in the student-free check of section 3
