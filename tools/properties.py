"""Bilingual measurement labels for the catalogue and its PDF summaries.

Each family follows the order of values in site/sinopec.json. Each tuple
contains an English label, a French label, an ASTM method and a unit.
"""

KV40 = ('Kinematic viscosity at 40 °C', 'Viscosité cinématique à 40 °C', 'D445', 'cSt')
KV100 = ('Kinematic viscosity at 100 °C', 'Viscosité cinématique à 100 °C', 'D445', 'cSt')
VI = ('Viscosity index', 'Indice de viscosité', 'D2270', '-')
FLASH = ('Flash point (Cleveland open cup)', 'Point d’éclair (vase ouvert Cleveland)', 'D92', '°C')
POUR = ('Pour point', 'Point d’écoulement', 'D97', '°C')
HTHS = ('HTHS viscosity at 150 °C', 'Viscosité HTHS à 150 °C', 'D4683', 'cP')
PEN60 = ('Worked penetration (60 strokes)', 'Pénétration après 60 coups', 'D217', '0.1 mm')

PROPERTIES = {
    'diesel': (
        KV100,
        HTHS,
        ('Total base number (TBN)', 'Indice de base total (TBN)', 'D2896', 'mg KOH/g'),
        FLASH,
    ),
    'hydraulic': (KV40, KV100, VI, FLASH),
    'hvi': (KV40, KV100, VI, POUR),
    'transmission': (KV40, KV100, VI, POUR),
    'industrial-gear': (KV40, KV100, VI, POUR),
    'grease': (
        PEN60,
        ('Worked penetration (100,000 strokes)', 'Pénétration après 100 000 coups', 'D217', '0.1 mm'),
        ('Dropping point', 'Point de goutte', 'D566', '°C'),
        ('Timken OK load', 'Charge OK Timken', 'D2509', 'N'),
    ),
}
