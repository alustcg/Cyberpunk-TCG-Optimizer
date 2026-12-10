# Engine rules specification
Source: Comprehensive Rules (section numbers in brackets). Treated as authoritative.
This is an engine-oriented restatement; where it differs from the rules, the rules win.

## 1. Win / lose  [1.10-1.17]
- Win: 7+ Gig dice in your Gig area **at the start of your turn**, checked before the Ready step.
- Overtime: begins after two consecutive turns in which both players *begin* with an empty fixer area. In overtime, 7+ Gigs at *any* moment wins instantly; already 7+ when overtime begins also wins.
- Lose: must draw from an empty deck (drawing more than remain: the first undrawable card loses). Concede = lose.
- Simultaneous win or lose = tie. Alternate win/lose conditions on cards apply instantly.

## 2. Golden rules  [2.x]
- Resolve as much as possible; "may" is optional; "up to X" allows 0.
- Card text overrides rules; "can't" beats "can".
- Negative values are treated as 0 for comparison/reference (power -1 is 0). Null is not 0, not even/odd; vs 0, Null is smaller.
- Both players acting at once: turn player first.

## 3. Cards & deck  [3.x, 7.3]
- Types: Legend, Unit, Gear, Program (a Legend on the field is both Legend and Unit).
- Identity: name + subtitle. Name alone matters for the "no two Legends with the same name" rule. "A & B" names count as three names.
- Cost: Eddies. Legend cost may be Null (cannot be paid; cannot be played to field). Cost reduction never below 1 [11.11.3]. For effects referencing a Legend's cost, Null = 0.
- Power: printed + equipped Gear power + modifiers. Gear power is not modified by effects unless they target the Gear.
- Deck: 3 Legends (distinct names) + 40-50 main; max 3 per name+subtitle; RAM Limits = sum of Legends' RAM per colour; a card is legal if its RAM <= limit for its colour [3.20].
- **Selling and spending are different.** `sell_tag` in the CSVs means the card may be sold from hand once per turn (currently all Programs and Gear, plus the Unit MT0D12 Flathead); Legends are never sold. Every Legend carries the Eddie symbol and can be spent for 1 Eddie, face-down or face-up [3.12.2, 5.7.2].

## 4. Zones  [5.x]
| Zone | Visibility | Notes |
|---|---|---|
| Hand | hidden (count public) | no size limit |
| Deck | hidden (count public) | top = draw; bottom/top-deck is random order |
| Field | public | Units; enter ready + Lag; no limit |
| Legends area | public, cards face-down/up | 3 Legends, random order; each can be spent for 1 Eddie, face-down or face-up |
| Eddies area | count public, cards face-down | each card = 1 Eddie; sold cards enter face-down + ready |
| Trash | public, ordered | |
| Fixer | public | Gig dice not yet rolled; not friendly Gigs |
| Gig area (friendly / rival) | public | dice values; Street Cred = sum, Null if empty |
| Removed from game | public | cannot return unless an effect says so |

Legend moved to a zone other than Legends area/field is removed from the game [4.4]. Gear moves with its host and becomes unequipped.

## 5. Setup  [7.4-7.9]
1. Random choice of who decides first/second. 2. Shuffle decks (rival may cut). 3. Shuffle/place 3 Legends face-down; **first player spends their 2 left-most Legends, which do not ready on the starting turn**. 4. Place dice in fixer: d4,d6,d8,d10,d12,d20. 5. Draw 6; one optional mulligan each (first player declares first): shuffle hand back, draw 6.

## 6. Turn  [8.x]
**Start phase** (mandatory, in order): (1) win check; (2) end "until start of your next turn" effects, then resolve start-of-turn triggers; (3) ready all spent cards in Legends area, field and Eddies; (4) draw 1 (empty deck = lose); (5) Rollin: choose a Gig from fixer (d20 only if it is the last die), roll, place in Gig area.
**Main phase** (optional, any order, repeatable unless stated):
- Sell for Turn (once/turn): reveal + sell a Sell Tag card from hand.
- Call a Legend (once/turn, also as a reaction): pay 1 Eddie, flip a face-down Legend face-up (keeps spent/ready); CALL triggers.
- Play a card from hand: reveal, pay cost, follow type rules.
- Activate an effect on friendly Units/Legends (not lagging; not while effects are pending).
- Attack.
- Pass -> End of Turn.
**End of turn**: end-of-turn triggers; remove "this turn" effects; all Units lose Lag [11.3.2]; overtime check; rival's turn starts.

## 7. Paying & playing  [11.7, 11.11, 4.x]
- Pay = spend Eddies and/or Legends in Legends area, 1 each.
- Unit: pay, enters ready with Lag. Gear: pay, equip to friendly Unit or face-up Legend (inherits bottom textbox + power). Program: pay, resolve, then trash (or bottom/top-deck if text says). Legend (Go Solo): pay Legend cost from Legends area, enters as ready Unit that can attack this turn; removed from game if it leaves the field. Legend played to field normally enters with Lag in same orientation [4.5].
- Lag: cannot attack, cannot activate effects. ADRENALINE ignores Lag for attacking.

## 8. Attack  [9.x]
1. **Declare**: choose friendly ready, non-lagging Unit; target = a spent rival Unit, or the rival Gig area if it holds >=1 Gig; spend the Unit; announce. 2. Apply "while attacking" effects; ATTACK / spend triggers go pending and resolve. If attacker or defender left the field, attack ends.
3. **React step** (defending player; any number of reactions): Call a Legend; BLOCKER (spend a ready Unit with Blocker: it becomes the target, replacing the old one; not if already the target); QUICK effects / Programs with Quick. Reaction triggers resolve before the next reaction. Defender may end the step when nothing is pending.
4. **Fight** (target is a Unit): apply "while fighting" effects; higher power wins, loser always defeated; equal power = both lose; power-0 Units cannot defeat in a fight. 5. **Steal** (target is Gig area): attacker steals X = floor(P/10)+1 Gigs (0 if P = 0), chosen one at a time, any value, capped by Gigs present; "would be stolen" effects resolve after selection and before move; all move at once. Swap is not steal.
6. Attack ends; remove "while attacking/fighting/stealing" effects.

## 9. Effects  [10.x]
- Types: triggered (go **pending**), activated (cost before colon; Main phase only; not while pending), persistent (never pending), replacement ("would ... instead"; mandatory before optional; each applies once per action).
- Each paragraph on a card is one effect. Conditions beyond the trigger are checked on resolution; once pending, an effect resolves even if its source left (using last-known information).
- Pending order: turn player resolves all of theirs first, in any order they choose; new triggers during resolution queue behind the current one.
- Effects with no legal target are invalid; resolve the valid part.
- Keywords: PLAY, ATTACK, CALL, DEFEATED triggers; ADRENALINE, BLOCKER, GO SOLO, QUICK; Spend / "X Eddies" activation-cost shorthand.

## 10. Gigs  [6.x]
d4/d6/d8/d10/d12/d20, value 1..sides. min/max Gig = lowest/highest face. Adjust = +/- on value; cannot adjust to the same value (effect fails); Set must be on the die. Value-pair = 2 Gigs of the same value in one area, each Gig in at most one pair. 6 dice per player, so 7 Gigs requires stealing.

## 11. Fixed engine decisions (modelling, not rule changes)
- Randomness comes from one seedable RNG so games are reproducible.
- Hidden information: agents only receive an observation (own hand, public zones, counts, known Legends), never the full state.

## 12. Core-engine modelling decisions (v0)
- **Card effects are not implemented yet.** Cards enter play, equip and attack with their printed power and keywords (Adrenaline, Blocker, Go Solo are honoured); rules text does nothing until effects are attached through `Game.effects`.
- **Payment**: default `canonical` (Eddies first, then face-down Legends, then face-up Legends, so face-up Legend abilities are kept). `payment_mode="full"` enumerates every distinct payment.
- **Go Solo / playing a Legend** is offered only for face-up Legends (a player cannot see a face-down Legend's cost). Confirmed correct by the project owner.
- **Call a Legend** chooses a face-down slot; which Legend it is stays hidden from the caller. Once per turn per player, resetting at the start of every turn, so it can also be used in the rival's React Step.
- **React Step** is skipped automatically only when the defender's sole option is to end it; a defender who can Call a Legend or Block is always asked.
- First player draws on turn 1 (8.6.4 has no exception) and their two spent starting Legends do not ready on that turn.
- Overtime starts when a turn ends and two consecutive turns have begun with an empty fixer (the end of turn 14 for a normal game, so turn 15 is the first overtime turn).
- `max_turns` (default 300) ends a game as a "timeout" draw, as a safety net for simulations.

## 13. Program effects (implemented)
All 34 Programs are implemented in `engine/programs.py` on top of `engine/fx.py` (decisions, timed modifiers, copyable step interpreter). Interpretation choices where the card text leaves room:
- **"a Gig" without "friendly"/"rival" means any Gig in either Gig area.** "By up to N" may be 0 (so the choice is optional); a Gig can't be adjusted to its current value or off its die.
- **Null Street Cred** (no Gigs) counts as less than 0, so "less than a Rival" is true for an empty Gig area against any Gigs; "even" is never true for Null.
- **Quick Programs** can be played in the Main phase or as a reaction in the React Step.
- **Reboot Optics** and **Safety Override** last until end of turn. Reboot is used up by the next fight, Safety Override only when a friendly Unit actually loses. **Appetite for Destruction** is used up by the first friendly win by 3+ power and then steals one Gig of the controller's choice.
- **Cyberpsychosis** marks the Unit when it fights or reaches the steal step of an attack; it is defeated at the end of the turn.
- **Chrome Reverie / Memory Relapse / Nocturne ("until your next turn")** end at the start of the Program controller's next turn, before the Ready step.
- **Chrome Reverie's free Call** still obeys "once per turn".
- **Live with the Aftermath / Shattered Memories**: the Program's controller decides first.
- **Bottom-deck** puts the cards in random order at the bottom of their owner's deck; a Legend is removed from the game instead.
- **Three Mouths, One Desire / The Heist / All is Lost**: the player chooses only among the revealed or trashed cards; leftover cards are bottom-decked (Three Mouths) or stay in the trash.
- **Nocturne OP55 N1**: costs 1 if the fixer is empty, otherwise its printed cost. Its Go Solo discount applies to a face-up Legend (minimum cost 1).

## 14. Triggers, pending effects and Gear (implemented)
**Engine flow.** After every action the engine settles what it caused, in this order: effects already resolving, then pending triggered effects (turn player's first; a player with several chooses their order [10.12-10.14]), then queued engine steps (e.g. the React Step after attack triggers [9.x]). Events emitted so far: `spent`, `attack`, `fight_win`, `defeated`, `steal`, `roll`, `call`, `play`, `start_of_turn`, `end_of_turn`. "The first time ... each turn" abilities are tracked per turn.

**Gear (all 17) in `engine/abilities.py`.** Gear text is inherited by the Unit or face-up Legend it is equipped to, and its triggers fire for that host.
- **Spent** triggers fire however the host is spent: attacking, Blocker, paying a cost (a Legend spent for Eddies counts), an activation cost, or an opposing effect.
- **Deadman Transmitter** replaces the host's defeat with defeating the Gear (only one Deadman applies per defeat [10.29.1]); the Unit's other Gear stays.
- **Arasaka Emergency Radioport**: looking at a Legend marks it as known to its owner; the free Call is offered only if it is ARASAKA or has GO SOLO and you haven't Called this turn.
- **Gorilla Arms**: the bonus steal is made by effect and does not itself count as a new "steals" trigger.
- **Satori**: "wins a fight" means the higher power in a fight against a rival Unit, even if the opposing Unit is not defeated.
- **The Relic**: when its Unit is defeated, you play another Unit (cost 9 or less) from the trash, then bottom-deck the defeated Unit; the Gear stays in the trash.
- **Dying Night**: readies up to 2 spent Eddies at the end of your turn if the host is named exactly "V".
- **Overwatch**: an activated Quick effect usable on your Main phase or in a React Step; it needs a ready, non-lagging host, spends it and 1 Eddie; the discarded card's cost caps the target's cost.
- **Riot Shield**: its +2 Go Solo cost for Rivals applies while it is equipped to a Unit on the field or a face-up Legend.
- Persistent effects (Blocker, the conditional Adrenaline of Adrenaline Converter, Riot Shield's surcharge, Zetatech Berserk's cost) are evaluated live, never "pending".

## 15. Units and Legends (implemented)
All 73 Units and 26 Legends are in `engine/abilities_units.py` and `engine/abilities_legends.py`; the registries and shared steps are in `abilities.py` and `steps.py`. Every card with rules text is covered by a test, and a test checks that no Unit or Legend with text is missing a definition.

**New engine rules support**
- **Steals**: each stolen Gig is its own event ("steals a Gig" triggers per Gig [11.5.1.6.2]); "steals 1 or more Gigs" triggers once per steal. "Would be stolen" effects (Alt Cunningham) resolve after the Gigs are chosen and before they move. Chrome Fang and Westbrook Netrunner limit which Gigs a Unit may take.
- **Replacement**: Jackie Welles - Mama's Favorite may be paid 1 Eddie to be defeated instead of another friendly Unit (optional, so the player is asked). Deadman Transmitter (mandatory) is checked first.
- **Attack permissions** are computed per Unit: Lag exceptions (Nadia: Gig area; Sandayu Oda, Yorinobu's played Unit and Johnny's Legend effect: Units only), "can't attack" (Corpo Security, Misty, Jacked-In Voodoo Boy until a Program was played), Ruthless Lowlife (Units only), Valentino Guerrera (ready BLOCKER Units when ahead), MaxTac Suppression Team (rival Units can't attack the turn they are played), and "must attack next turn if it can" (Pass is illegal while such a Unit can attack).
- **Power auras**: Saul Bright, Saburo Arasaka, Meredith Stout (while fighting), Royce (Legend on the field, during your turn). "Wins all fights against CORPO" (Johnny) overrides the power comparison.
- **Costs**: MaxTac Heavy, Octant, Trauma Team Operatives, Viktor's first CYBERWARE Gear each turn, Alt Cunningham's Program discount, Johnny's activation cost (never below 0).
- **Free Call**: Panam Palmer's Unit text allows a Call for free during your turn (still once per turn).
- **Roll events** carry the rolled value; Kerry Eurodyne's reroll ignores the first result and rolls again once.
- **Triggers on a Legend** work when it is face-up in the Legends area or on the field. CALL effects fire when the Legend is Called.

**Interpretations (resolved from the rules text)**
- "Choose one effect" Legends: the CSV drops the CALL/Spend icons, so the first block is the CALL effect and the following sentence is the Spend ability (Dexter, Muamar, Padre, Wakako, Dum Dum's Quick ability has no Spend).
- Activation costs on a Legend let that Legend itself pay as one of the spent cards when it has no Spend cost [rules example for 'X €$'].
- "Differs by 10+" needs both Street Creds to be numbers; "less than 20" counts Null as less.
- An ability naming "this Unit" works for a Legend only while it is on the field; abilities that name "this Legend" or a friendly Legend work from the Legends area when face-up.
- Looking at a face-down Legend marks it as known to its owner and does not reveal it to the rival.

## 16. Rulings from the project owner (December 2026)
- **Spending Legends:** every Legend can be spent for 1 Eddie while it is in the Legends area, face-up or face-down; a Legend on the field cannot be spent (this overrides the Sell Tag wording of 5.7.2.2 for Legends). A Legend may be spent as part of the payment for its own Call.
- **Theft:** every theft has an actor (11.5.1.1). For Gorilla Arms' bonus steal the actor is whatever the Gear is equipped to. "Steals N fewer Gigs" (Take Control) reduces effect steals as well as attack steals.
- **Call** is once per player per turn, including when a Call is granted by an effect, and also available in response when a rival attacks.
- **Sold cards:** a card sold from hand is revealed; a card turned into an Eddie by an effect (Bootleg Black Sapphire Show) is not.
