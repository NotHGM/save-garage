# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Hunted animals for a car's trunk (garage.py TRUNKS; GitHub #1007 by pedrolara-boop, 1.71.0, EXPERIMENTAL).

Bret Vogel buys the animals the player hunts, and his target decks ask for certain ones. A hunted animal in a trunk is one
row in a trunk slot: the animal's item, quantity 1, nothing under it. A save the game wrote (GitHub #116) has a Pristine
corn snake in a Kamacho in just that form, beside two stash bags. The animal's item says its condition too: Pristine, Good
and Ruined are three items.

What was tried (pedrolara-boop, PS5, Bret's quest already started, one animal per car): Bret bought the three Pristine
animals of deck 9 and the deck completed; a muskrat changed from Pristine to Good showed as Good and paid $180. Bret buys at
any time, a deck only counts an animal sold while that deck is open, and selling one can sell the others in the same vehicle.
Not tried: every animal, several in one trunk, Good changed to Pristine, an animal the player hunted, an Xbox.

ANIMALS: (group, the game's English name, the item without its condition). Bret won't buy a Ruined one, so it is known here
only to name it and to offer the other two. Left out: boars, bears, alligators and crocodiles (Bret fetches what is too heavy
to carry after a photo), the unique animals (each is there once), pets and farm animals."""

CONDITIONS = ('PRISTINE', 'GOOD', 'RUINED')
_M, _B, _R = 'Mammals', 'Birds', 'Reptiles and amphibians'
ANIMALS = (
    (_M, 'Whitetail Buck', 'CRM_DEER_WHITETAILED_M_00'),
    (_M, 'Whitetail Doe', 'CRM_DEER_WHITETAILED_F_00'),
    (_M, 'Piebald Whitetail Buck', 'CRM_RARE_DEER_WHITETAILED_M_00'),
    (_M, 'Northern Coyote', 'CRM_COYOTE_M_00'),
    (_M, 'Northern Black Coyote', 'CRM_RARE_COYOTE_BLACK_M_00'),
    (_M, 'Northern Silver Coyote', 'CRM_RARE_COYOTE_BLUE_SILVER_M_00'),
    (_M, 'Red Fox', 'CRM_FOX_REDAMERICAN_M_00'),
    (_M, 'Gray Fox', 'CRM_FOX_GRAY_M_00'),
    (_M, 'Golden Fox', 'CRM_RARE_FOX_REDAMERICAN_GOLDEN_M_00'),
    (_M, 'Black Fox (Red Fox)', 'CRM_RARE_FOX_REDAMERICAN_BLACK_M_00'),
    (_M, 'Black Fox (Gray Fox)', 'CRM_RARE_FOX_GRAY_BLACK_M_00'),
    (_M, 'Leonida Bobcat', 'CRM_BOBCAT_FLORIDA_M_00'),
    (_M, 'Leonida Black Bobcat', 'CRM_RARE_BOBCAT_FLORIDA_M_00'),
    (_M, 'Leonida Panther', 'CRM_PANTHER_FLORIDA_M_00'),
    (_M, 'Leonida Black Panther', 'CRM_RARE_PANTHER_FLORIDA_M_00'),
    (_M, 'Northern Raccoon', 'CRM_RACCOON_NORTHERN_M_00'),
    (_M, 'Northern Albino Raccoon', 'CRM_RARE_RACCOON_NORTHERN_M_00'),
    (_M, 'North American River Otter', 'CRM_OTTER_RIVERAMERICANNORTH_M_00'),
    (_M, 'North American White River Otter', 'CRM_RARE_OTTER_RIVERAMERICANNORTH_M_00'),
    (_M, 'Eastern Cottontail Rabbit', 'CRM_RABBIT_COTTONTAILEASTERN_M_00'),
    (_M, 'Soot-Spotted Cottontail Rabbit', 'CRM_RARE_RABBIT_COTTONTAILEASTERN_M_00'),
    (_M, 'Marsh Rabbit', 'CRM_RABBIT_MARSH_M_00'),
    (_M, 'Round-Tailed Muskrat', 'CRM_MUSKRAT_ROUNDTAILED_M_00'),
    (_M, 'Nutria', 'CRM_NUTRIA_M_00'),
    (_M, 'Gloriana Opossum', 'CRM_OPOSSUM_VIRGINIA_M_00'),
    (_M, 'Eastern Spotted Skunk', 'CRM_SKUNK_SPOTTEDEASTERN_M_00'),
    (_M, 'Nine-Banded Armadillo', 'CRM_ARMADILLO_NINEBANDED_M_00'),
    (_M, 'Eastern Gray Squirrel', 'CRM_SQUIRREL_GRAYEASTERN_M_00'),
    (_B, 'Leonida Wild Turkey (tom)', 'CRB_TURKEY_WILDFLORIDA_M_00'),
    (_B, 'Leonida Wild Turkey (hen)', 'CRB_TURKEY_WILDFLORIDA_F_00'),
    (_B, 'Leonida Wild White Tom', 'CRB_RARE_TURKEY_WILDFLORIDA_M_00'),
    (_B, 'Mottled Duck', 'CRB_DUCK_MOTTLED_M_00'),
    (_B, 'Mosaic Mottled Duck', 'CRB_RARE_DUCK_MOTTLED_M_00'),
    (_B, 'Canada Goose', 'CRB_GOOSE_CANADA_M_00'),
    (_R, 'Eastern Diamondback Rattlesnake', 'CRR_SNAKE_RATTLEDIAMONDBACKEASTERN_M_00'),
    (_R, 'Leonida Cottonmouth Snake', 'CRR_SNAKE_COTTONMOUTHFLORIDA_M_00'),
    (_R, 'Eastern Coral Snake', 'CRR_SNAKE_CORALEASTERN_M_00'),
    (_R, 'Leonida Kingsnake', 'CRR_SNAKE_KINGFLORIDA_M_00'),
    (_R, 'Corn Snake', 'CRR_SNAKE_CORN_M_00'),
    (_R, 'Burmese Python', 'CRR_SNAKE_PYTHONBURMESE_M_00'),
    (_R, 'Green Iguana', 'CRR_IGUANA_GREEN_M_00'),
    (_R, 'Blue Axanthic Iguana', 'CRR_RARE_IGUANA_AXANTHIC_BLUE_M_00'),
    (_R, 'Super Red Iguana', 'CRR_RARE_IGUANA_SUPER_RED_M_00'),
    (_R, 'Nile Monitor', 'CRR_MONITOR_NILE_M_00'),
    (_R, 'Box Turtle', 'CRR_TURTLE_BOXFLORIDA_M_00'),
    (_R, 'Gulf Coast Box Turtle', 'CRR_RARE_TURTLE_BOXFLORIDA_M_00'),
    (_R, 'Softshell Turtle', 'CRR_TURTLE_SOFTSHELLFLORIDA_M_00'),
    (_R, 'Snapping Turtle', 'CRR_TURTLE_SNAPPINGFLORIDA_M_00'),
    (_R, 'Gopher Tortoise', 'CRR_TORTOISE_GOPHER_M_00'),
    (_R, 'Spectacled Caiman', 'CRR_CAIMAN_SPECTACLED_M_00'),
    (_R, 'Albino Spectacled Caiman', 'CRR_RARE_CAIMAN_SPECTACLED_M_00'),
    (_R, 'Cane Toad', 'CRA_TOAD_CANE_M_00'),
    (_R, 'American Bullfrog', 'CRA_FROG_BULLAMERICAN_M_00'),
)


def catalog(joaat):
    """The Trunks tab's list: [{'label', 'group', 'pristine', 'good', 'ruined'}], each condition's item as 8 hex digits."""
    return [dict({'label': name, 'group': group},
                 **{c.lower(): '%08x' % joaat(('COMMODITY_%s_%s' % (code, c)).lower()) for c in CONDITIONS})
            for group, name, code in ANIMALS]
