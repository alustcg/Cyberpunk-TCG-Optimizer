"""The 14 user-supplied current-metagame submissions, verbatim (name, legends, cards, quantities).

This is data only — it is consumed by audit_decks.py (audit) and written out
into benchmark_decks/deck_NN.json + manifest.json. Provenance: user-supplied,
current-metagame claim is user-asserted, not tournament-verified.
"""
from __future__ import annotations

SUBMISSIONS: list[dict] = [
    {
        "submission_no": 1,
        "user_title": "Gears",
        "legends": [
            "Dum Dum - Maelstrom Triggerman",
            "River Ward - Detective on the Hunt",
            "Royce - Psycho on the Edge",
        ],
        "units": [
            ("Secondhand Bombus", 3), ("Sketchy Ripper", 2), ("Augmented Negotiators", 2),
            ("Maelstrom Goons", 2), ("Swordwise Huscle", 2),
            ("Viktor Vektor - Drop Your Illusions", 1), ("Alt Cunningham - Mother of Daemons", 1),
        ],
        "gears": [
            ("Kiroshi Optics", 2), ("Mandibular Upgrade", 2), ("Mantis Blades", 3),
            ("Adrenaline Converter", 1), ("Satori - Sword of Saburo", 3),
            ("Zetatech Faceplate", 3), ("Gorilla Arms", 2), ("The Relic - Experimental Biochip", 1),
        ],
        "programs": [
            ("Afterparty at Lizzie's", 2), ("Safety Override", 2), ("The Heist", 2),
            ("Cyberpsychosis", 2), ("Bootleg Black Sapphire Show", 2),
        ],
        "header_totals": {"legends": 3, "units": 13, "gears": 17, "programs": 10, "main": 43},
    },
    {
        "submission_no": 2,
        "user_title": "Arasaka-ish",
        "legends": [
            "Saburo Arasaka - Stubborn Patriarch",
            "Yorinobu Arasaka - Embracing Destruction",
            "Goro Takemura - Hands Unclean",
        ],
        "units": [
            ("Field Operator", 3), ("La Llorona - Ghost of the Past", 2), ("Swordwise Huscle", 3),
            ("Goro Takemura - Losing His Way", 3), ("MaxTac AV", 2), ("Minotaur", 2),
            ("Sandayu Oda - Hanako's Guardian", 3),
        ],
        "gears": [
            ("Arasaka Emergency Radioport", 3), ("Satori - Sword of Saburo", 3), ("Sandevistan", 3),
        ],
        "programs": [
            ("Detonate", 3), ("Industrial Assembly", 3), ("Peace Offering", 3),
            ("Corporate Surveillance", 2), ("Wild in the Streets", 2),
        ],
        "header_totals": {"legends": 3, "units": 18, "gears": 9, "programs": 13, "main": 43},
    },
    {
        "submission_no": 3,
        "user_title": "Untitled",
        "legends": [
            "Alt Cunningham - Soulkiller Architect",
            "Hanako Arasaka - Daughter of the Emperor",
            "Jackie Welles - Pour One Out For Me",
        ],
        "units": [
            ("Jacked-In Voodoo Boy", 3), ("Pepe Najarro - Working Doubles", 3),
            ("Lizzy Wizzy - Delicate Weapon", 3), ("Maman Brigitte - Spirit of Death", 2),
            ("MT0D12 Flathead", 3), ("Modded Kusanagi", 1), ("Placide - Voodoo Sentinel", 2),
        ],
        "gears": [],
        "programs": [
            ("Floor It", 3), ("Synapse Burnout", 3), ("Trust No One", 3), ("Take Control", 3),
            ("Chrome Reverie", 3), ("Nocturne OP55 N1", 2), ("Pyramid Song", 3), ("Les Élémens", 3),
        ],
        "header_totals": {"legends": 3, "units": 17, "gears": 0, "programs": 23, "main": 43},
    },
    {
        "submission_no": 4,
        "user_title": "Untitled",
        "legends": [
            "Alt Cunningham - Soulkiller Architect",
            "Judy Álvarez - Braindance Maestro",
            "V - Streetkid",
        ],
        "units": [
            ("Evelyn Parker - Scheming Siren", 2), ("Jacked-In Voodoo Boy", 3), ("Hacked Corpo", 3),
            ("Meredith Stout - Stone Cold Corpo", 3), ("Rita Wheeler - No Stupid Questions", 2),
            ("Lizzy Wizzy - Delicate Weapon", 2), ("Maman Brigitte - Spirit of Death", 2),
            ("Screw - Lovelorn Fool", 2), ("Placide - Voodoo Sentinel", 1),
        ],
        "gears": [("Dying Night - V's Pistol", 2)],
        "programs": [
            ("Industrial Assembly", 3), ("Trust No One", 3), ("Three Mouths, One Desire", 3),
            ("Chrome Reverie", 3), ("Pyramid Song", 3), ("Shattered Memories", 3),
        ],
        "header_totals": {"legends": 3, "units": 20, "gears": 2, "programs": 18, "main": 43},
    },
    {
        "submission_no": 5,
        "user_title": "Untitled",
        "legends": [
            "Jackie Welles - Pour One Out For Me",
            "Viktor Vektor - Sit Down and Relax",
            "V - Corporate Exile",
        ],
        "units": [
            ("Evelyn Parker - Scheming Siren", 3), ("Secondhand Bombus", 2),
            ("Dexter DeShawn - One Last Chance", 2), ("Delamain Cab", 3),
            ("Offduty Malfini", 2), ("Psycho Squad", 2), ("T-Bug - Amateur Philosopher", 2),
            ("MT0D12 Flathead", 2), ("Heywood Ripperdoc", 2),
        ],
        "gears": [
            ("Kiroshi Optics", 3), ("Mandibular Upgrade", 3), ("Tetratronic Rippler", 2),
            ("Dying Night - V's Pistol", 2), ("Zetatech Faceplate", 3),
        ],
        "programs": [("Afterparty at Lizzie's", 2), ("Floor It", 3), ("Reboot Optics", 2)],
        "header_totals": {"legends": 3, "units": 20, "gears": 13, "programs": 7, "main": 43},
    },
    {
        "submission_no": 6,
        "user_title": "Untitled",
        "legends": [
            "Muamar Reyes - El Capitán",
            "River Ward - Detective on the Hunt",
            "Rogue Amendiares - Preem Solo",
        ],
        "units": [
            ("Secondhand Bombus", 3), ("Augmented Negotiators", 3),
            ("Dexter DeShawn - One Last Chance", 2), ("Hanako Arasaka - In a Gilded Cage", 2),
            ("Jackie Welles - Ride or Die Choom", 2), ("Trauma Team Operatives", 3),
            ("Adam Smasher - Metal Over Meat", 2),
        ],
        "gears": [
            ("Mandibular Upgrade", 3), ("Adrenaline Converter", 3),
            ("Zetatech Faceplate", 3), ("Gorilla Arms", 2),
        ],
        "programs": [
            ("Safety Override", 3), ("The Heist", 3), ("Live with the Aftermath", 3),
            ("Bootleg Black Sapphire Show", 3),
        ],
        "header_totals": {"legends": 3, "units": 17, "gears": 11, "programs": 12, "main": 43},
    },
    {
        "submission_no": 7,
        "user_title": "Untitled",
        "legends": [
            "Dum Dum - Maelstrom Triggerman",
            "Panam Palmer - Nomad Cavalry",
            "River Ward - Detective on the Hunt",
        ],
        "units": [
            ("Corpo Security", 3), ("Augmented Negotiators", 3),
            ("Viktor Vektor - You Might Feel a Little Pinch", 3), ("Gilded Matón", 3),
            ("MaxTac AV", 3), ("Nadia - Fighting Through Grief", 3), ("Saul Bright - Stormrider", 3),
        ],
        "gears": [
            ("Kiroshi Optics", 2), ("Adrenaline Converter", 2),
            ("Zetatech Faceplate", 2), ("The Relic - Experimental Biochip", 2),
        ],
        "programs": [
            ("Peace Offering", 2), ("Synapse Burnout", 1), ("Corporate Surveillance", 2),
            ("Safety Override", 2), ("Cyberpsychosis", 2), ("Live with the Aftermath", 2),
        ],
        "header_totals": {"legends": 3, "units": 21, "gears": 8, "programs": 11, "main": 43},
    },
    {
        "submission_no": 8,
        "user_title": "Evelyn / Judy / V",
        "legends": [
            "Evelyn Parker - Beautiful Enigma",
            "Judy Álvarez - Braindance Maestro",
            "V - Corporate Exile",
        ],
        "units": [
            ("Evelyn Parker - Scheming Siren", 1), ("Jacked-In Voodoo Boy", 2),
            ("Delamain: Rideshare AI", 1), ("Misty Olszewski - Mender of Broken Spirits", 1),
            ("Mox Inciters", 2), ("Delamain Cab", 2), ("Hacked Corpo", 1), ("Psycho Squad", 1),
            ("Rita Wheeler - No Stupid Questions", 1), ("Westbrook Netrunner", 1),
            ("Lizzy Wizzy - Delicate Weapon", 2), ("Maman Brigitte - Spirit of Death", 1),
            ("Modded Muramasa", 1), ("Rogue Amendiares - Queen of the Afterlife", 1),
            ("Judy Álvarez - Nothing to Doubt", 1), ("Modded Kusanagi", 1), ("Placide - Voodoo Sentinel", 1),
        ],
        "gears": [
            ("Tetratronic Rippler", 2), ("Dying Night - V's Pistol", 2), ("NetWatch Netdriver", 1),
        ],
        "programs": [
            ("Floor It", 1), ("Trust No One", 1), ("Reboot Optics", 1),
            ("Three Mouths, One Desire", 2), ("Chrome Reverie", 2), ("Nocturne OP55 N1", 1),
            ("Pyramid Song", 2), ("Unlikely Bond", 1), ("Les Élémens", 2), ("Towerfall", 1),
        ],
        "header_totals": {"legends": 3, "units": 21, "gears": 5, "programs": 14, "main": 43},
    },
    {
        "submission_no": 9,
        "user_title": "Untitled",
        "legends": [
            "Panam Palmer - Nomad Cavalry",
            "River Ward - Detective on the Hunt",
            "Adam Smasher - Ender of Legends",
        ],
        "units": [
            ("Dexter DeShawn - One Last Chance", 2), ("Meredith Stout - Stone Cold Corpo", 3),
            ("Pepe Najarro - Working Doubles", 3), ("MaxTac AV", 3),
            ("Jackie Welles - Ride or Die Choom", 1), ("Johnny Silverhand - Never Stop Fighting", 2),
            ("Saul Bright - Stormrider", 2),
        ],
        "gears": [
            ("Mandibular Upgrade", 2), ("Mantis Blades", 3), ("Riot Shield", 3),
            ("Satori - Sword of Saburo", 2), ("Zetatech Faceplate", 3),
        ],
        "programs": [
            ("Detonate", 2), ("Synapse Burnout", 3), ("Corporate Surveillance", 3),
            ("Memory Relapse", 3),
        ],
        "header_totals": {"legends": 3, "units": 16, "gears": 13, "programs": 11, "main": 43},
    },
    {
        "submission_no": 10,
        "user_title": "Untitled",
        "legends": [
            "Goro Takemura - Vengeful Bodyguard",
            "Hanako Arasaka - Daughter of the Emperor",
            "Padre - Man of the Cross",
        ],
        "units": [
            ("Corpo Security", 2), ("Tyger's Whisper", 3), ("Emergency Atlus", 2),
            ("Field Operator", 2), ("MaxTac Squadron", 3), ("Valentino Street Racer", 2),
            ("Goro Takemura - Losing His Way", 2), ("Maelstrom Zealots", 1),
            ("MaxTac AV", 2), ("Riding Nomad", 1), ("Nadia - Fighting Through Grief", 1),
        ],
        "gears": [
            ("Riot Shield", 2), ("Sandevistan", 2), ("Overwatch - Panam's Gift", 1),
        ],
        "programs": [
            ("Peace Offering", 3), ("Corporate Surveillance", 3), ("Fool on the Hill", 1),
            ("Take Control", 3), ("Memory Relapse", 2), ("We Gotta Live Together", 1),
            ("Wild in the Streets", 1),
        ],
        "header_totals": {"legends": 3, "units": 21, "gears": 5, "programs": 14, "main": 43},
    },
    {
        "submission_no": 11,
        "user_title": "Untitled",
        "legends": [
            "Dexter DeShawn - Off the Grid",
            "Padre - Man of the Cross",
            "Wakako Okada - Peace and Harmony",
        ],
        "units": [
            ("Valentino Street Racer", 3), ("6th Street Recruits", 2),
            ("Meredith Stout - Stone Cold Corpo", 3), ("Pepe Najarro - Working Doubles", 3),
            ("Psycho Squad", 3), ("Lizzy Wizzy - Delicate Weapon", 1),
            ("MaxTac AV", 2), ("Johnny Silverhand - Never Stop Fighting", 1),
        ],
        "gears": [
            ("Mantis Blades", 3), ("Riot Shield", 2), ("Satori - Sword of Saburo", 3),
        ],
        "programs": [
            ("Floor It", 2), ("Synapse Burnout", 3), ("Chrome Reverie", 3),
            ("Nocturne OP55 N1", 3), ("Memory Relapse", 3),
        ],
        "header_totals": {"legends": 3, "units": 18, "gears": 8, "programs": 14, "main": 43},
    },
    {
        "submission_no": 12,
        "user_title": "Untitled",
        "legends": [
            "Evelyn Parker - Beautiful Enigma",
            "Goro Takemura - Vengeful Bodyguard",
            "Muamar Reyes - El Capitán",
        ],
        "units": [
            ("Augmented Negotiators", 3), ("Maelstrom Goons", 2), ("Mox Inciters", 3),
            ("Maelstrom Zealots", 2), ("Psycho Squad", 3), ("Rita Wheeler - No Stupid Questions", 3),
        ],
        "gears": [
            ("Riot Shield", 3), ("Zetatech Faceplate", 3),
            ("NetWatch Netdriver", 3), ("Zetatech Berserk", 3),
        ],
        "programs": [
            ("Floor It", 3), ("Reboot Optics", 3), ("Take Control", 3), ("Unlikely Bond", 3),
        ],
        "header_totals": {"legends": 3, "units": 16, "gears": 12, "programs": 12, "main": 43},
    },
    {
        "submission_no": 13,
        "user_title": "Untitled",
        "legends": [
            "Dexter DeShawn - Off the Grid",
            "Muamar Reyes - El Capitán",
            "Wakako Okada - Peace and Harmony",
        ],
        "units": [
            ("6th Street Recruits", 3), ("Meredith Stout - Stone Cold Corpo", 2),
            ("Psycho Squad", 3), ("Rockn' Rockerboy", 3),
            ("Johnny Silverhand - Never Stop Fighting", 2), ("Placide - Voodoo Sentinel", 2),
        ],
        "gears": [
            ("Mantis Blades", 3), ("Satori - Sword of Saburo", 3),
            ("Zetatech Faceplate", 3), ("NetWatch Netdriver", 2),
        ],
        "programs": [
            ("Floor It", 3), ("Industrial Assembly", 2), ("Trust No One", 3),
            ("Nocturne OP55 N1", 3), ("Over the Edge", 3),
        ],
        "header_totals": {"legends": 3, "units": 15, "gears": 11, "programs": 14, "main": 43},
    },
    {
        "submission_no": 14,
        "user_title": "Evelyn / Judy / V",
        "duplicate_of_submission": 8,
        "legends": [
            "Evelyn Parker - Beautiful Enigma",
            "Judy Álvarez - Braindance Maestro",
            "V - Corporate Exile",
        ],
        "units": [
            ("Evelyn Parker - Scheming Siren", 1), ("Jacked-In Voodoo Boy", 2),
            ("Delamain: Rideshare AI", 1), ("Misty Olszewski - Mender of Broken Spirits", 1),
            ("Mox Inciters", 2), ("Delamain Cab", 2), ("Hacked Corpo", 1), ("Psycho Squad", 1),
            ("Rita Wheeler - No Stupid Questions", 1), ("Westbrook Netrunner", 1),
            ("Lizzy Wizzy - Delicate Weapon", 2), ("Maman Brigitte - Spirit of Death", 1),
            ("Modded Muramasa", 1), ("Rogue Amendiares - Queen of the Afterlife", 1),
            ("Judy Álvarez - Nothing to Doubt", 1), ("Modded Kusanagi", 1), ("Placide - Voodoo Sentinel", 1),
        ],
        "gears": [
            ("Tetratronic Rippler", 2), ("Dying Night - V's Pistol", 2), ("NetWatch Netdriver", 1),
        ],
        "programs": [
            ("Floor It", 1), ("Trust No One", 1), ("Reboot Optics", 1),
            ("Three Mouths, One Desire", 2), ("Chrome Reverie", 2), ("Nocturne OP55 N1", 1),
            ("Pyramid Song", 2), ("Unlikely Bond", 1), ("Les Élémens", 2), ("Towerfall", 1),
        ],
        "header_totals": {"legends": 3, "units": 21, "gears": 5, "programs": 14, "main": 43},
    },
]
