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
# rooms (version 1.24): location record numbers by group, after the names looked up on 2026-12-19. Every other
# location number is "OTHER". Each group joins the numbers of one stage whose recorded name changed.
HALLS = {"MAIN": ["venues/5", "venues/94684"],            # Main Hall; Isaac Stern Auditorium / Ronald O. Perelman Stage
         "RECITAL_HALL": ["venues/94042", "venues/1"],    # Carnegie Recital Hall; Weill Recital Hall
         "ZANKEL": ["venues/65521"]}                      # Zankel Hall
# Places outside the Carnegie Hall building that appear as event locations (named in halls.csv); kept in OTHER, counted in the limits
OUTSIDE_BUILDING = ["venues/8", "venues/79286", "venues/79302", "venues/100468", "venues/84085", "venues/93657", "venues/96620", "venues/101458"]
NYPHIL_ORCH = "names/24999"   # the orchestra record "New York Philharmonic" (route 3 of the NY Phil events)
