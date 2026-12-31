# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The game's whole make-ups for a woman's face (Save Garage 1.70.0; players on Discord: "a 3D model for makeup would be
peak, I wanna know what it looks like before applying it"). The 3D Wardrobe's Make-up panel shows each on Lucia's face
(ui/wardrobe/makeup.js, the pictures in ui/art/makeup) and puts the picked one in her look as Custom hash's part
'overlay' (charlookshash.py; Experimental).

A make-up is one kit in the wardrobe category d45cc3ce ("Makeup"): base, blush, eyes and lips in one decoration drawn on
the face. Two of them are the salon's (8d8ecee5, 9f50f269), the others are worn by people in the city. The game draws one
kit of that category, so a make-up takes the place of another (charlookshash._put). Not here: the
salon's other make-ups, which are several kits each (shopkits.MAKEUP; engine barber.py THE SALON'S MAKE-UPS), and dirt,
scars and bruises.

Players who wrote a make-up by its hash saw it in the game and lost it after sleeping (Discord); not tested by us."""
CATEGORY = 'd45cc3ce'
KITS = frozenset((
    '068fa849 0f4c4dde 0f7b7e64 130d58ec 18519010 1855cf49 1b776634 1fd973ac 239478be 24cffc71 '
    '2a9786bc 34cc1b2d 3ae9946c 3fe03155 44325839 44fc393d 492430e1 4c10cf0d 4f1d7143 4fab8112 '
    '521ed5d2 5e295773 5f6f5d77 64f49cf5 662f017e 6c139bff 6c5df3dc 6db0f9fa 6fba1254 729e3848 '
    '7851a5c3 7d04aba1 7ddd4b92 8c3e47cc 8d8b4df6 8d8ecee5 8e704c2f 945cfbc5 9880cfa1 9f50f269 '
    'a2ab3f17 a5c67adc a6c66c2c a91a1d63 ad3d9bd4 b224b41c b290a67a b5d42292 ba8baa36 bc7f2bdd '
    'c0626033 c071305d c78ec607 c9ab4875 cbedcaba d035bb96 d0d7b628 d19c02a6 d2078489 dbe4ece8 '
    'de246f27 e3b0628b e3f585d9 e8318335 ebd8a787 edcf0ae4 f18296ff f3da0652 f52b0314 f5d2e585 '
    'f6fb20c8 fcd6d91b fea1b42c ff1f3350'
).split())
