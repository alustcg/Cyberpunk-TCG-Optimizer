"""Phase 6.2 — the 12 newly-supplied current-metagame submissions, verbatim.

This is data only — consumed by audit_decks_62.py for duplicate detection and
legality validation.  Names, quantities, categories, and order are preserved
exactly as supplied by the user.  No auto-repair, no silent substitutions.

Note on naming: the user supplied legend names with colon separators
(e.g. ``Jackie Welles: Mama's Favorite``).  The card database uses dash
separators (e.g. ``Jackie Welles - Mama's Favorite``).  The verbatim colon
form is recorded here; resolution against the DB is performed by the audit
scripts, which report near-miss matches explicitly.

Provenance: user-supplied current-metagame claim; not tournament-verified.
"""
from __future__ import annotations

SUBMISSIONS_62: list[dict] = [
    # ── Submission 14 ──────────────────────────────────────────────────────
    {
        "submission_no": 14,
        "legends": [
            "Jackie Welles: Mama's Favorite",
            "Padre: Man of the Cross",
            "V: Streetkid",
        ],
        "main": [
            ("(Don't Fear) The Reaper", 3),
            ("Mantis Blades", 3),
            ("MaxTac AV", 3),
            ("MaxTac Squadron", 3),
            ("Memory Relapse", 3),
            ("Meredith Stout: Stone Cold Corpo", 3),
            ("Overwatch: Panam's Gift", 3),
            ("Riot Shield", 3),
            ("Sandevistan", 3),
            ("Wild in the Streets", 3),
            ("Johnny Silverhand: Never Stop Fighting", 2),
            ("Peace Offering", 2),
            ("Pepe Najarro: Working Doubles", 2),
            ("Satori: Sword of Saburo", 2),
            ("Synapse Burnout", 2),
            ("Corpo Security", 1),
        ],
        "sideboard": [
            ("Detonate", 2),
            ("Royce: Don't Call Me Simon", 2),
            ("Take Control", 2),
        ],
    },

    # ── Submission 15 ──────────────────────────────────────────────────────
    {
        "submission_no": 15,
        "legends": [
            "Alt Cunningham: Soulkiller Architect",
            "Hanako Arasaka: Daughter of the Emperor",
            "Jackie Welles: Pour One Out For Me",
        ],
        "main": [
            ("Jacked-In Voodoo Boy", 3),
            ("Les Élémens", 3),
            ("Nocturne OP55 N1", 3),
            ("Peace Offering", 3),
            ("Pepe Najarro: Working Doubles", 3),
            ("Pyramid Song", 3),
            ("Riot Shield", 3),
            ("Take Control", 3),
            ("Three Mouths, One Desire", 3),
            ("Trust No One", 3),
            ("Chrome Reverie", 2),
            ("Floor It", 2),
            ("Lizzy Wizzy: Delicate Weapon", 2),
            ("Maman Brigitte: Spirit of Death", 2),
            ("Towerfall", 2),
            ("Valentino Street Racer", 2),
        ],
        "sideboard": [
            ("Chrome Reverie", 1),
            ("Dying Night: V's Pistol", 1),
            ("Modded Kusanagi", 1),
            ("MT0D12 Flathead", 1),
            ("Valentino Street Racer", 1),
        ],
    },

    # ── Submission 16 ──────────────────────────────────────────────────────
    {
        "submission_no": 16,
        "legends": [
            "Adam Smasher: Ender of Legends",
            "Dexter DeShawn: Off the Grid",
            "V: Streetkid",
        ],
        "main": [
            ("6th Street Recruits", 3),
            ("Animals Wrecker", 3),
            ("Bonnie and Clyde", 3),
            ("Carnage at the Colosseum", 3),
            ("Detonate", 3),
            ("Industrial Assembly", 3),
            ("Mantis Blades", 3),
            ("Meredith Stout: Stone Cold Corpo", 3),
            ("Over the Edge", 3),
            ("Satori: Sword of Saburo", 3),
            ("Yorinobu Arasaka: Steel Dragon", 3),
            ("All is Lost", 3),
            ("Deadman Transmitter", 3),
            ("Johnny Silverhand: Never Stop Fighting", 1),
        ],
        "sideboard": [],
    },

    # ── Submission 17 ──────────────────────────────────────────────────────
    {
        "submission_no": 17,
        "legends": [
            "Muamar Reyes: El Capitán",
            "River Ward: Detective on the Hunt",
            "Rogue Amendiares: Preem Solo",
        ],
        "main": [
            ("Adam Smasher: Metal Over Meat", 3),
            ("Adrenaline Converter", 3),
            ("Augmented Negotiators", 3),
            ("Bootleg Black Sapphire Show", 3),
            ("Dexter DeShawn: One Last Chance", 3),
            ("Live with the Aftermath", 3),
            ("Mandibular Upgrade", 3),
            ("Secondhand Bombus", 3),
            ("The Heist", 3),
            ("The Relic: Experimental Biochip", 3),
            ("Zetatech Faceplate", 3),
            ("Afterparty at Lizzie's", 2),
            ("Gorilla Arms", 2),
            ("MaxTac Suppression Team", 2),
            ("Safety Override", 2),
            ("Caliber: Totentanz's Top Dog", 1),
        ],
        "sideboard": [
            ("Caliber: Totentanz's Top Dog", 2),
            ("Heywood Ripperdoc", 2),
            ("Jackie Welles: Ride or Die Choom", 2),
        ],
    },

    # ── Submission 18 ──────────────────────────────────────────────────────
    {
        "submission_no": 18,
        "legends": [
            "River Ward: Detective on the Hunt",
            "Rogue Amendiares: Preem Solo",
            "V: Corporate Exile",
        ],
        "main": [
            ("Adrenaline Converter", 3),
            ("Bootleg Black Sapphire Show", 3),
            ("Chrome Reverie", 3),
            ("Dexter DeShawn: One Last Chance", 3),
            ("Floor It", 3),
            ("Live with the Aftermath", 3),
            ("MaxTac Suppression Team", 3),
            ("Mox Inciters", 3),
            ("Nocturne OP55 N1", 3),
            ("Placide: Voodoo Sentinel", 3),
            ("Safety Override", 3),
            ("Zetatech Faceplate", 3),
            ("Lizzy Wizzy: Delicate Weapon", 2),
            ("Psycho Squad", 2),
            ("Augmented Negotiators", 1),
        ],
        "sideboard": [
            ("Caliber: Totentanz's Top Dog", 2),
            ("Heywood Ripperdoc", 2),
            ("Modded Kusanagi", 1),
        ],
    },

    # ── Submission 19 ──────────────────────────────────────────────────────
    {
        "submission_no": 19,
        "legends": [
            "Hanako Arasaka: Daughter of the Emperor",
            "Jackie Welles: Mama's Favorite",
            "V: Corporate Exile",
        ],
        "main": [
            ("Dying Night: V's Pistol", 3),
            ("MaxTac AV", 3),
            ("MaxTac Squadron", 3),
            ("Memory Relapse", 3),
            ("NetWatch Netdriver", 3),
            ("Nocturne OP55 N1", 3),
            ("Overwatch: Panam's Gift", 3),
            ("Peace Offering", 3),
            ("Pepe Najarro: Working Doubles", 3),
            ("Riot Shield", 3),
            ("Sandevistan", 3),
            ("Wild in the Streets", 3),
            ("(Don't Fear) The Reaper", 2),
            ("Panam Palmer: Strength Through Family", 2),
            ("Placide: Voodoo Sentinel", 2),
        ],
        "sideboard": [
            ("Corpo Security", 2),
            ("Nadia: Fighting Through Grief", 2),
            ("Riding Nomad", 2),
            ("Take Control", 1),
        ],
    },

    # ── Submission 20 ──────────────────────────────────────────────────────
    {
        "submission_no": 20,
        "legends": [
            "Dexter DeShawn: Off the Grid",
            "Judy Álvarez: Braindance Maestro",
            "V: Streetkid",
        ],
        "main": [
            ("6th Street Recruits", 3),
            ("Bonnie and Clyde", 3),
            ("Carnage at the Colosseum", 3),
            ("Chrome Reverie", 3),
            ("Detonate", 3),
            ("Floor It", 3),
            ("Industrial Assembly", 3),
            ("Mantis Blades", 3),
            ("Meredith Stout: Stone Cold Corpo", 3),
            ("Nocturne OP55 N1", 3),
            ("Yorinobu Arasaka: Steel Dragon", 3),
            ("Animals Wrecker", 2),
            ("Lizzy Wizzy: Delicate Weapon", 2),
            ("Over the Edge", 2),
            ("Placide: Voodoo Sentinel", 2),
        ],
        "sideboard": [
            ("Modded Kusanagi", 2),
            ("NetWatch Netdriver", 2),
            ("Royce: Don't Call Me Simon", 2),
        ],
    },

    # ── Submission 21 ──────────────────────────────────────────────────────
    {
        "submission_no": 21,
        "legends": [
            "Alt Cunningham: Soulkiller Architect",
            "Jackie Welles: Pour One Out For Me",
            "V: Streetkid",
        ],
        "main": [
            ("Chrome Reverie", 3),
            ("Floor It", 3),
            ("Jacked-In Voodoo Boy", 3),
            ("Les Élémens", 3),
            ("Mantis Blades", 3),
            ("Meredith Stout: Stone Cold Corpo", 3),
            ("MT0D12 Flathead", 3),
            ("Nocturne OP55 N1", 3),
            ("Pyramid Song", 3),
            ("Three Mouths, One Desire", 3),
            ("Towerfall", 3),
            ("Trust No One", 3),
            ("Lizzy Wizzy: Delicate Weapon", 2),
            ("Maman Brigitte: Spirit of Death", 2),
            ("Placide: Voodoo Sentinel", 2),
        ],
        "sideboard": [
            ("Detonate", 2),
            ("Royce: Don't Call Me Simon", 2),
            ("Modded Kusanagi", 1),
        ],
    },

    # ── Submission 22 ──────────────────────────────────────────────────────
    {
        "submission_no": 22,
        "legends": [
            "Goro Takemura: Hands Unclean",
            "Jackie Welles: Mama's Favorite",
            "Panam Palmer: Nomad Cavalry",
        ],
        "main": [
            ("(Don't Fear) The Reaper", 3),
            ("MaxTac Squadron", 3),
            ("Memory Relapse", 3),
            ("Overwatch: Panam's Gift", 3),
            ("Peace Offering", 3),
            ("Pepe Najarro: Working Doubles", 3),
            ("Riot Shield", 3),
            ("Sandevistan", 3),
            ("Wild in the Streets", 3),
            ("Corpo Security", 3),
            ("MaxTac AV", 3),
            ("Synapse Burnout", 3),
            ("Saul Bright: Stormrider", 3),
            ("Corporate Surveillance", 1),
        ],
        "sideboard": [
            ("Take Control", 1),
        ],
    },

    # ── Submission 23 ──────────────────────────────────────────────────────
    {
        "submission_no": 23,
        "legends": [
            "Jackie Welles: Mama's Favorite",
            "Muamar Reyes: El Capitán",
            "River Ward: Detective on the Hunt",
        ],
        "main": [
            ("Adrenaline Converter", 3),
            ("Bootleg Black Sapphire Show", 3),
            ("Live with the Aftermath", 3),
            ("Mandibular Upgrade", 3),
            ("MaxTac AV", 3),
            ("Memory Relapse", 3),
            ("Riot Shield", 3),
            ("Saul Bright: Stormrider", 3),
            ("The Heist", 3),
            ("Zetatech Faceplate", 3),
            ("Gorilla Arms", 2),
            ("Nadia: Fighting Through Grief", 2),
            ("Safety Override", 2),
            ("Synapse Burnout", 2),
            ("Valentino Street Racer", 2),
            ("Secondhand Bombus", 1),
            ("Take Control", 1),
        ],
        "sideboard": [
            ("Caliber: Totentanz's Top Dog", 2),
            ("Take Control", 2),
            ("Nadia: Fighting Through Grief", 1),
        ],
    },

    # ── Submission 24 ──────────────────────────────────────────────────────
    {
        "submission_no": 24,
        "legends": [
            "Jackie Welles: Pour One Out For Me",
            "Rogue Amendiares: Preem Solo",
            "V: Corporate Exile",
        ],
        "main": [
            ("Evelyn Parker: Scheming Siren", 3),
            ("Les Élémens", 3),
            ("MaxTac Suppression Team", 3),
            ("Nocturne OP55 N1", 3),
            ("Psycho Squad", 3),
            ("Secondhand Bombus", 3),
            ("Zetatech Faceplate", 3),
            ("Dexter DeShawn: One Last Chance", 2),
            ("Dying Night: V's Pistol", 2),
            ("Floor It", 2),
            ("Heywood Ripperdoc", 2),
            ("Pyramid Song", 2),
            ("Tetratronic Rippler", 2),
            ("Three Mouths, One Desire", 2),
            ("Towerfall", 2),
            ("Trust No One", 2),
            ("Chrome Reverie", 1),
        ],
        "sideboard": [
            ("Jackie Welles: Ride or Die Choom", 2),
            ("Rita Wheeler: No Stupid Questions", 2),
        ],
    },
]
