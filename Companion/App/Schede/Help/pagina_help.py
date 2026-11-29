"""La scheda Help, l'ultima (Autore, 10 nov 2026: «creiamo un'ultima scheda che si chiama help / spiega il funzionamento di ogni scheda e i suoi comandi e se arriva
un pulsante in quella pagina comunica di scaricare l'update»).

In testa il riquadro UPDATES: la versione dell'app, l'esito dell'ultimo controllo (aggiornamenti.py), «Check now» e, quando c'e' una versione nuova, il pulsante
arancio «Download update X», che apre il link nel browser. Sotto, una sezione per ogni scheda con cosa fa e i suoi comandi; i comandi del Board si leggono dalla
lista del Board stesso (tavolo_carte.COMANDI), cosi' restano uguali. Quando c'e' un aggiornamento la linguetta Help ha un pallino (su_aggiornamento).
"""
import os
import threading
import webbrowser

import aggiornamenti as AG
from account import ASPETTO_PUBBLICO
from ambiente import PRODOTTO, PUBBLICA, VERSIONE
from tema import CI as C, FN
from widget import ARANCIO, pulsante_solido

def url_donazioni():
    """La pagina delle donazioni: nell'app pubblica da canale.json («sostegno»), in quella di Autore da Distribuzione/config.json («url_sostegno»). "" se
    non c'e' ancora."""
    import json
    from percorsi import ROOT
    for f, k in ((os.path.join(ROOT, "canale.json"), "sostegno"), (os.path.join(ROOT, "Distribuzione", "config.json"), "url_sostegno")):
        try:
            v = str(json.load(open(f, encoding="utf-8")).get(k) or "").strip()
        except (OSError, ValueError):
            continue
        return v if v.startswith(("https://", "http://")) else ""
    return ""


# (chiave, titolo, cosa fa, [(comando, effetto)]): una sezione per scheda, nell'ordine delle linguette
SEZIONI = (
    ("meta", "Meta", ("The most played decks of every format. The starting data comes from Untapped.gg (Arena formats) and MTGGoldfish (paper and MTGO "
                      "formats), 11 Nov 2026; from now on it grows from the games players choose to share.") if PUBBLICA
     else "The most played decks of every format: Arena formats from Untapped, paper and MTGO formats from MTGGoldfish.",
     [("Format", "the format to show"), ("Sort by", "meta share, win rate, price, cards you own, name"),
      ("Click a deck", "opens its deck window, with the sideboard and the link to the original page"),
      ("Star on a deck", "adds it to your Wishlist (gold when it is there); click again to take it out"),
      ("Rank", "the meta at one league, or Diamond + Mythic"), ("View", "switches between the deck cards (Grid) and the Charts"),
      ("Charts", "the top 10 on the left: tick a deck to draw its line, double-click opens it; meta share or win rate, daily or by season (a month)"),
      ("Premier Draft charts", "the whole history of the format and the matchups of the color pairs. Data: 17Lands public datasets "
       "(17lands.com/public_datasets), CC BY 4.0, aggregated by 3 Steps Ahead; not endorsed by 17Lands")]),
    ("mazzi", "Your decks", "Your Arena decks, the decks Arena gave you, your wishlist and your deck building, grouped by format.",
     [("Group title", "opens or closes the group"), ("Show", "only the decks you own, or all"), ("Import", "a list copied from Arena, MTGO or a site goes to the Wishlist"),
      ("Trash", "on a Wishlist or Deck builder card: asks, then removes the deck"), ("Clone", "on a Deck builder card or in its window: a copy of the deck"),
      ("Board view · Edit this deck", "under the list: look at the deck as cards, or open it in the builder"),
      ("Save", "in the builder and on its board nothing is saved by itself; closing with changes asks Save, Don't save or Cancel"), ("Click a deck", "the deck window: list, data, starting hands, export"),
      ("Analysis › Matchups", "the decks you met with this deck, recognized from the cards they showed: record, play and draw; under 5 games it is a hint"),
      ("All games · On the play · On the draw", "the flags on top of Analysis and of the Win rate chart: each one filters its own section"),
      ("Open full analysis", "every card of the deck sortable (seen, cast, win when cast, vs deck, stuck in hand), matchups with the 95% range, mulligans, game length, "
       "the trend week by week and the full lists"),
      ("Hover a card", "under its data, how it played in this deck: cast, win rate when cast, vs deck, stuck in hand"),
      ("Public · Private", "the rule of a group (on its title) and of each deck (on its cover): private decks are never shared"),
      ("Edit · Add to wishlist", "the orange buttons at the top of the deck window"), ("Board", "under the list: the deck as whole cards, to look at and move around"),
      ("Edit", "a Meta or Arena deck gets a copy in Deck builder; the builder opens over the Collection, where the Board can be customized")]),
    ("corso", "Drafter", "Your companion for limited: the event calendar, the pick advice, the three decks, the gate and the chat during the games.",
     [("Launch", "starts the companion and checks the draft data before the first pick"), ("Rare pick", "on: takes every rare and mythic you own fewer than 4 of"),
      ("Chat", "a title per pack, a line per pick: the crown is the pick, the shields the next best"), ("Possible decks", "the three color pairs the drafter sees"),
      ("Select deck", "lights the overlay on Arena's deck builder: green keep or add, red remove"), ("Fix", "with a red gate: the swaps that fix the deck"),
      ("Closed session", "closes the draft by hand: two clicks")]),
    ("performance", "Leak Finder", "A leak finder for your games, from your Arena logs: it finds the mistakes that cost you games (the leaks), says how "
     "often you make each one, how much it costs, how to fix it, and opens the replay on the spot; with the filters you can build any situation and see "
     "how much you win or lose in it. It adapts to the format: Limited and Constructed have their own rules where they differ (the mulligan). It is an analysis tool for after your games, not an advisor during them: while Arena or "
     "Magic Online is open the tab stays closed, and it comes back when you close the game.",
     [("Constructed · Limited", "which games"), ("+ more", "on each phase of the game, its extra filters: the 1-2 mana spells and creatures in your opening hand and "
                                             "the first turns (missed land drops, curve, first creature); the fight (who attacked first, spells on the other turn, targeted, "
                                             "attacks into untapped lands, passing with lands up); how it ended (who conceded) and creatures lost; the day of the week and "
                                             "the break before the game"),
      ("Smart filters", "by phase of the game: format (every Arena format, also the ones you never played), event (the queues of that format, Ranked and Play, Bo1 and Bo3, and the events you played there), your deck and the opponent's colors (Choose your deck); play or draw, mulligans, lands in hand, result; "
                        "the opponent and the fight (its + more); length and rank; date, time of day and game in the session. The mouse wheel scrolls them"),
      ("Win rate", "type a number: after the other filters, your most recent games going back as long as together they make that win rate (rounded); "
                   "≤ before it: at most that, ≥ after it: at least that; 10 games at least. So the number on top is the one you typed"),
      ("Choose your deck", "pick one of your decks (one box each, with its colors; sorted by most played, win rate or name), against everyone or against one exact color variant of the opponent's deck (vs colors: flag the colors, mono-color to "
                  "five colors or colorless); the table is your deck against every variant you met, click a row to pick it. In Constructed only the decks you still have on Arena are "
                  "listed; the ones you deleted keep their history under ARCHIVED (click it to open), and a deck that comes back is listed again"),
      ("More filters", "your deck's lands and removal (per 60 cards), removal in your opening hand and your first removal cast, an opening hand "
                       "missing one of your deck's colors and a color still missing on your battlefield at your turn 3, cards left in your hand and in "
                       "theirs at the end of your turns 3, 5 and 7 (Advanced filters); the game before (after a win, after a loss, first of the session) "
                       "and the losses in a row before it (When › + more); in Cards the row DRAWN VS NOT DRAWN, your win rate when a card came to your hand "
                       "minus when it stayed in the deck; on the numbers bar your longest losing streak"),
      ("Activated abilities", "Advanced filters › You (or Opponent) › Abilities: one line per card, then when it was activated: any time, on your "
                              "turn or theirs, or a precise step (upkeep, draw step, declare attackers, end step...) of whose turn. More lines and more "
                              "moments in a line: the games must have them all. Loyalty abilities and fetch lands count; mana abilities don't. Then "
                              "Compare puts those games against the rest, e.g. a graveyard hate cracked in their draw step against every other time."),
      ("Advanced filters", "the button under the smart filters opens your question: every filter you turn on is a piece with its x, the answer (win rate, "
                           "games, record, interval, against all your games) right below, and the whole page follows it. Every filter you add narrows the games, "
                           "and filters set to «any turn» on the same player's turns must all be true in the same turn (your creature and none of theirs, "
                           "at the start of the same turn of yours). Two tabs, Hero Player and Opponent. Each has a Board phase before Attack: the "
                           "battlefield at the start of a turn (yours or theirs, 1-10, 11+ or any), area by area (creatures and their power, lands and how "
                           "many are untapped, artifacts, equipment, enchantments, auras, planeswalkers, battles, cards in hand, the graveyard by type and "
                           "card types, exile, life): on Hero Player only the Hero's board, on Opponent only the Opponent's. Every line about what was cast has an "
                           "optional card box: type a few letters and pick the card (empty = any card). In the replayer, «Filters from here» turns the moment "
                           "you are watching into a question: start, mulligans, both players' creatures and lands at the start of that turn, and if you want "
                           "the spells of that turn and the turns around it, or the whole board; next to each choice, how many games it finds. Each with "
                           "its phases: opening hand (described line by line: how many · what (a land, a spell, a creature, an instant, removal, card draw, any card...) · which card · which mana value, every line true in the same hand, e.g. Exactly 3 Land and At least 1 Creature with mana value 2 or less; your 7-card decision, against the "
                           "measured mulligan table in Limited and against the 60-card rule in Constructed (0-1 and 6-7 lands mulligan, 2 and 5 it "
                           "depends, 3-4 keep); the opponent's mulligans; the deck itself is Choose your deck), what was cast on each player's turns 1-10, turn 11+ or any turn, and on the other one's turns (by type; add the same type twice with + "
                           "for two of them, e.g. Instant + Instant = two instants that turn; several in one turn and the games must have them all) and by role "
                           "(creature, removal, counterspell, card draw, combat trick, from the card text) with before or after combat, e.g. Card draw · before "
                           "combat, the draws on each turn (the draw step too) and "
                           "the extra draws in one turn, attacks turn by turn (how many "
                           "creatures, the defender's untapped lands), defense (blocked or not), and the game: land drops on curve, lowest life, life and "
                           "creatures at the end of your turns, permanents removed, board wipes, counterspells, graveyard targets, spells cast, when the game "
                           "ended, no creature by a turn. Every turn by turn section is a line builder: pick the turn (1-10, 11+, or «any», where one turn "
                           "that matches is enough) and the value. Attack also has «when you could attack» (couldn't, didn't attack, with some, with everything), "
                           "and «how many times in the game»: first attack, attacks, turns with an attacker ready and no attack, attacks on a planeswalker, turns "
                           "ended dead on board, spells cast in the other player's combat; Defense: their unblocked attacks that left you in lethal range; "
                           "Game: removal cast and when, removal left in hand, their first removal, your first creature removed, missed lethal on board, and "
                           "WIN CHANCE OVER THE GAME (highest and lowest win chance, game shape: dominated, comeback, collapse, seesaw, outclassed; the biggest "
                           "swing and in which turns; from the model, grade C). Your turns has INSTANT TIMING: instants and flash cast on your turn, those that "
                           "could have waited for their turn, those that lost value; and the mana left unused at the end of each turn, and the mana used in the "
                           "first 5 turns (lands minus what was cast, grade C). Game also has discards, spells countered, scries and the cards sent to the "
                           "bottom, cards put into the graveyard with surveil, and the game length in minutes. Under the answer, HOW MANY TIMES: for the "
                           "filters counted by turn, how many times it happened, in how many games, out of how many turns"),
      ("Chart", "win rate, games, average turns or mulligan rate; by game or by date; cumulative or the last N games; split by a variable; under it, "
                "Ranks (the league logos where your rank changes) and Trophies (the cup on the game that closes a draft with 7 wins)"),
      ("Games in this situation", "under the chart, one game per row: deck, opponent, result, start, your opening hand and the board at the end; click the "
                                  "hand or the board to open the table of that game, turn by turn, with a replayer: first, back, play and pause, forward, last, "
                                  "the timeline and the speed (keys: space, arrows, Home, End, T); each player's library, graveyard and exile in a triangle on the right with life, "
                                  "hand and library counts and the turn (click a graveyard or an exile to see them all); In hand (key H) switches between the hand "
                                  "fanned out and a bigger table with the hand between your lands and your other permanents; more than 6 creatures go on two rows; HIDE TURNS folds the turn strip; tokens with their real image, counters "
                                  "on the cards (gold when they just arrived), every card on its own (tokens and lands grouped ×N), cards sliding from zone to zone; "
                                  "the cards that just arrived marked NEW, power and toughness, what happened in that moment, the chart of the game (life and power) and the turning point (★); on the left your deck card "
                                  "by card with the copies left in your library and the chance to draw each next, on the right the opponent's cards seen up to "
                                  "that moment (not their whole deck) with Copy as list; diamonds over the timeline and «Key ›» (key K) for the key moments, where "
                                  "the advantage swings most (blue to you, orange to the opponent; «Keys» picks yours, theirs or both); with filters on, a game opened from the table starts on the first spot where they are true, marked by a white funnel on a blue square under the timeline, «Filter ›» (key F) and «YOUR FILTER» in the story (filters that cover the whole game, like format or rank, have no spot); red marks under the timeline and «Leak ›» (key L) for the leaks a coach looks for "
                                  "(a missed land drop with a land in hand, unused mana with a castable creature in hand, a creature cast before "
                                  "your attack, a chump block at high life, an unfavourable trade, an instant on their turn while they were tapped out on "
                                  "yours, a concession with outs, lands tapped the wrong way: clues, not verdicts, also as filters in Advanced filters › "
                                  "You › Game); the tab on each list's inner edge (◀ ▶, as in the Board's outliner) closes it towards its side, «Note» writes a note on the game (and "
                                  "on the spot, if bookmarked: the note shows in My filters too), and the header says your record that day before the game, «Export» saves the game as text or as a web page (moment by moment, You and Opponent, a pseudonymous game code, no names or ids) "
                                  "or this spot as an image, and «⧉ Detach» moves what happened to its own "
                                  "window so the table gets the room; the bar on the "
                                  "right scrolls the games, the mark on top opens them in their own window; click a column title to sort by it (again to "
                                  "reverse); the opponent's colors are mana symbols"),
      ("Spots", "EV spots (it opens here): where your games gain and lose EV, the win-probability points a game made above or below the usual. Only "
                "what you know before or early in the game: your deck, the opponent, start, mulligan, hand, your and their first three turns, the "
                "session; one or two at a time; strong when it holds even counting how many were tried (5% false positives at most); click one to "
                "filter it. Starting questions: the basic questions already built (opening hand, attack, defense, instant speed; life, board and "
                "removal), each with its win rate and games; one click turns on all its filters and opens the view that answers it, again to go back"),
      ("Matchups", "with All decks it reads all your decks; choose a deck in Choose your deck to see that one. Three "
                   "sub-folders. Matchups: your games with the deck against every deck you met, one row each (how many times, W-L, win rate, EV a game, on "
                   "the play and on the draw, the last time), with its colors first; click a deck: the totals against it. Gem events: the paid events "
                   "of the deck. On top what it got from them (paid events, W-L, win rate, trophies, gold and gems spent, gems won, how many gems every "
                   "1,000 gold gave back, packs); below one row for every entry (date, event, result, entry, gems won, packs); click one: its games, "
                   "click a game: its replay. The games are matched to each entry in time order (Bo1: an entry ends at 7 wins or 3 losses). Concede win: the games the Opponent conceded. "
                   "On top how many, by which of their turns, on whose turn, after what (your attack, your spell, the start of your turn, their own turn), "
                   "the main cause and your win chance; then why they conceded (lethal on board, board wipe, removal on their threat, a big hit, life in "
                   "reach, their board gone, mana screw, out of cards, life gap, early, drew no answer: clues from the board and your last plays) and your "
                   "spells in your last two turns; then the opponent decks with 5+ games against them that conceded to you; click one: its concessions "
                   "one by one, click a concession: the replay on it"),
      ("Compare", "A, the situation of your filters, against B: everything else, all your games or a saved situation; the difference, and whether it holds "
                  "(p under 5%) or how many games would tell. In Limited B can also be 17Lands players: the Premier Draft of the same sets, weighted on "
                  "your colors, from 17Lands public game data (CC BY 4.0, 17lands.com): win rate on the play and on the draw, mulligans, game length, "
                  "and the win rate of their top players (60%+). Their players win about 55%, not 50%"),
      ("Cards", "the cards of the games you picked, as cards, in rows: most found in your hand, your turn 1 (opening hand and first draw), drawn on "
                "your turns 2, 3 and 4, your most cast spells (cast T: the average turn of the first cast, held: the turns it waited in your hand), the opponent's most played cards, harder to cast (in your hand and never cast); no lands; under "
                "each card the win rate and record of its games, and in how many; click a card to keep only its games, again to go back; hover to see it big; "
                "Pairs › on each row opens a window with the pairs of cards that come together in the same game (from your turn 1: the pairs of your "
                "opening hand), by win rate, 5 games together at least; Pairs or Trios; click one to keep only the games with them. The wheel on the "
                "left opens the little window to pick which rows you see. Also: cast by your turn 4 (its Pairs: what you played together early) and Finishers (the decisive play of your "
                "wins: in the turn with the biggest swing after which you stayed ahead, the spells you cast and the creatures you attacked with, 2+ cards; "
                "the pairs that decided the most wins, with the average swing); Your removal · on what (the average mana value of what each removal "
                "took, a token 0, and how often a token or a card cheaper than it); The threats that beat you (their cards in more of your losses than "
                "your wins: Answers › shows the removal you own, in your decks' colors, that reads like it removes each one; from the card text, a clue)"),
      ("Your games or your deck", "in Constructed, Choose your deck decides which folders you see. With All decks, the folders about you as a "
                "player: Chart (your win rate and rank), Habits, Spots, Compare, Luck, My filters and Matchups (all your decks against each deck you met); Cards and "
                "Decisions would mix different decks, so they are not there. With a deck, the folders about that deck: Matchups (it opens there), Cards, Decisions, Chart, Habits, "
                "Spots, Compare and My filters; Luck is about the shuffler, not the deck. In Limited every folder is there"),
      ("Habits (the folder after Cards, also in Decisions)", "a habit is something you do again and again, read from the replay: a land kept in hand, "
                "mana left open, a concession. EV judges it: how many win-probability "
                "points the turns with it take or give on average per game, against your other turns (the whole game for the mulligan and the "
                "concession). Three groups: COSTING YOU EV (beyond twice their error: the likely leaks, though the situation may have forced them), "
                "NOT DECIDED YET, and WORKING FOR YOU (the turns with them go better than your others: in your games they are not mistakes); the "
                "costliest first. With a deck chosen, the habits of that deck. Each habit is a card: "
                "its name in plain words, what happened in your games (how often, how many points each time and a game, whether it is getting better), "
                "then WHAT IT IS, WHY IT COSTS, an EXAMPLE and HOW TO FIX. Click a leak to keep only its games, Watch › opens them "
                "in the replayer right on the mistake. OTHER PLAYERS: in Limited, how often the same leak happens to 17Lands players (all of them and Mythic), "
                "from their public replays (CC BY 4.0, 17lands.com/public_datasets): 7 leaks of 15 can be measured there, the others need tapped lands or "
                "the phase of each spell; Constructed has no public replays, the comparison comes with the shared games. THE GAME ENGINE: in Limited, on the turns with the habit, what our game engine found playing the game forward from your board (the sets it knows: a better line, the same as yours, or too close to tell); it judges the first move of the turn, the attack or the block, a second opinion, not a verdict. Mana kept open for the "
                "opponent's turn is not a leak: if you cast something on their turn that mana is taken away first, and if you held an instant you could "
                "pay it counts only as «held mana open and never used it» when you never used it. Synergies count: a creature cast before attacking "
                "that pumps, taps a blocker, shows you their hand or feeds a payoff the attack turns on (lifegain, their life loss, your creatures "
                "dying, a card that triggers when a creature enters) is not «cast before attacking»; an instant before combat that taps a blocker or "
                "triggers prowess is not «for no reason»; in a trade, tokens count for their body, a creature that already gave its value entering "
                "counts for its body only, one that leaves something when it dies counts less, and their trick in that combat cancels the trade; "
                "a block that saves your planeswalker, or made by a token, is not a chump block. Every leak of a turn looks ahead to the opponent's "
                "next turn before calling it a leak: mana or untapped lands you used on their turn (a spell, an ability), a creature you held back "
                "that then blocked or used its ability, a land you kept and cycled are decisions, not leaks; creatures with defender or that can't "
                "attack don't count for a missed attack or lethal, nor does lethal their card stopped. Clues from the replay, not verdicts: the replay can't "
                "see your hand or your plan"),
      ("Your draft (Limited)", "Advanced filters › You › Draft, from the picks in your logs, Limited only: the pick you settled on your two colors, your "
                "first-pack picks in your deck's colors, the cards of your colors that wheeled in the first pack (a signal that they were open), your first "
                "pick in the deck or not, the rares you took and the ones you passed, and how often you took a different card from the Drafter's pick. In "
                "Constructed the section says so"),
      ("Missed attacks", "Spots › Attack › Missed attack into an open board, also in Advanced filters, and L9 in Decisions › Habits "
                "with Watch ›: turns where you had an attacker ready, the opponent was tapped out with no untapped blockers, and you did not attack. It counts "
                "windows where attacking was safe, not real mistakes: it cannot see their hand, a bluff, or a creature you kept home on purpose, so the number is a "
                "maximum (grade C)"),
      ("Graveyard (in Decisions)", "a reanimation ready (a card in hand or on the battlefield that returns a creature from a graveyard, with a creature "
                "there), cards playable from exile (foretell, plot, warp, suspend, adventure), cards exiled from the other player's graveyard during a turn: "
                "for you and for the opponent, with the games, the win rate with and without, the difference; click a row to keep its games. Also in "
                "Advanced filters › Game. Read from the card text; measured on your games they do not predict wins beyond life and power, so they are "
                "situations to look at, not a weight in the decision cost"),
      ("Playlists", "open a game from the table under the chart, double-click a Report row or a Matchups cell, or press Watch › on a habit: the games "
                "come one after the other in the replayer (◀ Game, Game ▶, keys P and N), and the jumps (Combat ›, Spell ›, Key ›, Leak ›) go on into the "
                "next game when this one has no more"),
      ("★ MARK", "while you play, next to DECK HUD: one click marks the spot (the game and the turn); it waits in My filters › Bookmarked spots and opens "
                "the replayer on that turn once the game is in your logs"),
      ("Deck versions", "Group by › Deck version: every list of the same deck is a version (v1, v2...), with its win rate; a list that comes back is its old "
                "version again"),
      ("⚙ on the numbers", "top right: pick the numbers you want on top (all of them if you like: 8 a row, then two rows), every name says what it measures (win rate, % of games, average); among win rate, record, games, turns, mulligan, play, draw, how often you start (on the play · % of games, tested against a coin flip), win rate after "
                           "a mulligan or keeping seven, fast wins, long games, concessions, lands kept, attack and defense gain, decided wins"),
      ("Chart, under it", "vs filter: all your games against the filtered ones (the blue line); Gained by decisions: a panel with your decisions "
                          "(the ones picked in Decisions) against the average one, as gain of advantage (life + 2 × power), cumulative: green above zero, "
                          "red below; Ranks and Trophies on the right"),
      ("Decision filters", "in Decisions: a window like Advanced filters, only your decisions (your attacks: turn, their untapped lands, with everything, "
                           "your spell before damage; your blocks: turn, your untapped lands, you blocked, with how many, your spell before damage); a "
                           "line is a filter and its values (one is enough), Add line adds a filter (all are needed); Reset clears that tab"),
      ("EV vs expected", "a metric of the chart, next to Win rate and Games: for each game, the win-probability points its turns made above or below "
             "what the same turns usually give with the same deck (same turn, same side, same situation from far behind to far ahead, in your games with that deck: each deck is compared with itself; a deck with fewer than 10 games has no usual yet). "
             "Cumulative is the running sum: a line that climbs means those games gain more than usual, one that falls means they leave value on the table; "
             "with Split by, one line per deck or opponent. EV of picks the turns or the phase: the Hero's or the Opponent's turns, the Hero's main phase 1, "
             "combat (the attack), main phase 2, the Opponent's combat (your defense), the Opponent's main phases. A difference is not a mistake: a good "
             "choice can meet a bad outcome. The win chance comes from our model that reads every card on the table and in your hand as a vector learned from "
             "its text and from 17Lands public replays (CC BY 4.0, 17lands.com/public_datasets): planeswalkers, artifacts and enchantments count too, and "
             "a card from a new set is valued from its text. In Constructed it is recalibrated on Constructed games; it compares moments, it is not a promise"),
      ("EV of cards and plays", "in Cards, two rows: EV IN PLAY, for each of your cards the points the turns gave above or below the usual while it was on your "
             "battlefield, how often it survived to the end and your win rate then and otherwise, and the context: entered with a partner in play (from the card "
             "text) or alone, cast at once or after waiting in hand; EV AT CAST, every spell you cast and land you played, how much the win chance moved from "
             "that moment to the next (a land: with it against without it) against the same card in all your games, and the assist a spell gave to your "
             "creature's combat. These rows and DRAWN VS NOT DRAWN show the strongest cards first; «⇅ Weakest first» on the row turns it around, so the "
             "cards that do the least come first (the ones with few games stay at the end). Merits › shows what each deed of a card is worth, "
             "measured on your games: the board after the deed against the same board without it (won a combat, traded, hit unblocked, dealt the lethal, "
             "saved you from lethal, chump blocked, drew a removal, died for nothing). In Habits, EV IN THOSE TURNS: the turns with that habit against the "
             "usual. In the replayer, on top, WIN CHANCE · NOW: your chance to win against the opponent's at this step, and how it moved since the start. Under it, CLOCK: in how many turns the Hero's power on the battlefield kills the Opponent and the Opponent's kills the Hero, power against life, and the cards in hand; it explains the number, it does not change it. Then the EV vote of each phase: one row for everything that happened (green: points you gained, red: points you lost; the label says whose they are: your play, the opponent's mistake, the opponent's good play, a result), the phase total at the end of the phase against the usual; click a row to jump to its step. Each of your plays is also set against your same plays with this deck (the same card, else the same kind of card, else the same kind of play, in the same phase and stage of the game; this game left out): «usually +1.2 (14 times, the same card) · vs usual +3.0», and its number is green or red by that difference, grey with few games to compare (they are read in the background the first time). Not blocking when you had an untapped creature is a play too: «You did not block» takes the damage you took. In Constructed, on top of your phases after the Opponent passed with 2+ untapped lands, a «His answers:» line: how often his deck (the list recognized from the cards he showed, leaning on its archetype and on all decks when the games are few) answers on your turn in that case, with what, and how often your plays go through; answers held and never cast cannot be seen, so it is a minimum; when his deck is one of the meta, recognized from the cards he showed so far, the exact list counts: the answers of that list his open mana pays for, minus those he already used, among his unseen cards, and the chance he holds one. Under each spell you cast, in Constructed, a «Win chance:» line: your chance to win if it resolves, if he answers it (the spell gone, one card fewer in his hand), how likely he is to answer, and the two weighed together. Under each of your attacks and blocks (Constructed and Limited) the same line for the combat: your chance if the combat goes as declared (resolved by the rules: blocks, first and double strike, deathtouch, trample, lifelink, indestructible), if he answers before damage by removing your strongest creature in it, and how often decks like his cast an instant before damage. When WHAT HAPPENED is longer than its column it scrolls: the mouse wheel over it, or drag its bar on the right. In the story, YOU COULD PLAY gives each card how much casting it usually made at that point with your deck (the same card, else the same type of card; best first); HE CAN PLAY FROM shows the cards he may cast from exile or his graveyard, HIS GRAVEYARD a creature that can come back and with what, IN HIS HAND, KNOWN the cards of his hand Arena showed you. Under some of your plays, two more votes: «Best play:», the best alternative our search found by playing every option in the same simulated worlds to the end of the opponent's next turn (green: yours was it; red: one was clearly better, with how many points of win chance; grey: about the same; only on games the search has gone through), «Risky if he holds», in the same worlds, the cards in his hand that make your play cost 5+ points of win chance (instant removal, a counterspell, a flash creature, a combat trick) with how often he held one, and «Strong players:», how many 17Lands players with 60%+ win rate attack or block like you in the same situation (17Lands public replays, CC BY 4.0; Limited data, in Constructed a stretch). Under the phase total, the TOTAL VICTORY POINTS so far: your plays, the opponent's good plays, the opponent's mistakes, draws and results, and the total; a phase counts once it ends. In Advanced filters, under the answer: from the spot to what came next, "
             "your creatures of the first filtered turn through the Opponent's next turn (survived, removed, died in combat), the removal spells one by one, "
             "and the EV of those turns against the usual. THEIR CARDS in Cards: the Opponent's cards with their EV for them while on their battlefield (red: "
             "they hurt you), and Lists ›: their decks rebuilt from the cards you saw, each card with how often it showed up. In the replayer the key "
             "moments (the diamonds on the timeline) are the phases that gained or lost the most EV against the usual; leaks stay as a line in the story"),
      ("A card under the lens", "Cards has two tabs: By games (the rows) and Card spot. Right-click any card, or type it in the Card spot box: on top the card, in how many lists, decks and games you play it, how you do with it (and against it) and the value it makes you (EV on the battlefield, merits); in Limited also the draft (17Lands GIH and ALSA, how often you took or passed it); in Constructed KNOWN SYNERGIES, the cards of your lists that work with it from the text, and VERIFIED ON THE BATTLEFIELD, those that met it in play, weakest to strongest by the EV of the turns together (click one: the games with both); YOUR DECKS "
             "WITH IT, who you cast it against, who casts it against you; THE BEST PARTNERS, your cards cast in the same games, each with your win rate "
             "together against the games of this card without it (click one: its own analysis); THE GAMES WITH IT, who cast it and on which turn (click "
             "one: its replay). In Cards also WIN CONDITIONS, the cards that closed your wins (the lethal blow, or the most damage when they conceded), "
             "and THEIR CARDS · WHEN AND ON WHAT, the Opponent's turn of their first cast and which of your cards they hit. In Answers › (the threats "
             "that beat you) tick Include craftable to see also the answers you don't own, with the wildcard to craft them"),
      ("Games in this situation", "the table under the chart: date, your deck, the opponent, start, mulligan, turns, then SPOT EV (the EV of your "
                                   "filtered spot in that game against the usual, green gained and red lost; with no filter that has a moment it is GAME EV, "
                                   "the whole game), MOST EV CARD and LOWEST EV CARD (your cards that made the most and the least EV while on the "
                                   "battlefield in that game; hover them to see the card) and the result last. Click a game to open its replay"),
      ("EV value", "one of the numbers on top (⚙): the win chance your filtered spot adds or takes away per game against the usual, as a percentage, "
                   "with a verdict: worth it or avoid when the average is clear of chance, too close to call when it is not, a hint under 10 games"),
      ("The phase of a turn", "in Advanced filters, every «cast» line (by type, for the Hero and the Opponent, in their own turn or in the other's) ends with "
                              "a phase: Any phase, main phase 1 (with the start of the turn), combat, main phase 2 (with the end of the turn). With a phase "
                              "the spot is that part of the turn, not the whole turn"),
      ("Luck", "is the shuffle against you? Your draws tested against chance: the lands you drew by your turn 3, 5 and 7 against what your library "
               "gave (the deck minus your first 7), in total with a z test and game by game: screw and flood are the 5% tails, fewer and more the 25% "
               "tails, each next to what chance would give; click one to keep only those games. Below, your first 7 cards against one random hand "
               "and against Arena's Bo1 smoothing (best of 2). The same five levels are filters (Opening and first turns › + more, and Advanced filters)"),
      ("Decisions › Costliest", "the decisions that cost you most: your attacks, blocks and spells with targets, each with how much your chance to win changed "
                                 "to the next moment (our win-probability model, trained on 17Lands public replay data, CC BY 4.0, 17lands.com/public_datasets; "
                                 "built on limited, a stretch in constructed) and how far it is from the average of your decisions of the same kind in the same "
                                 "part of the game (red 7+ points worse, yellow 3.5+, green the rest; not estimable without the data); click a row to open the replayer on that "
                                 "moment, where the phase vote shows the same play; «What would you do?» shows the red ones one at a time, you choose (attack with "
                                 "everything, with some, don't attack; block or not), then you see what you did and what each choice gained on average in your "
                                 "games. A clue, not a verdict"),
      ("Decisions", "every combat as a decision with its outcome, by situation: your attacks (into untapped lands, with everything or holding back, "
                    "blocked or not, by turn) and your defense; for each, how often you lost a creature, how often they did, the trade, the damage, "
                    "their spell before damage and the game win rate; click a row to see its games as a line on the Chart against All, click a column title to sort by it. Mulligans: the "
                    "hands you kept by lands on the play and on the draw (click a cell to filter), the hands you sent back, risky keeps, week by week"),
      ("The folders", "the mark on the right of each folder opens it in its own window, even on another screen; close it, or Bring it back, to dock it again"),
      ("Save as my filter", "keep a set of filters: it goes to the My filters folder, one under the other with its numbers; click to apply it, ✕ to "
                            "remove it; your filters are also a B of Compare"),
      ("Clear all filters", "the button under it: back to all your games, the chart and the folder stay as they are"),
      ("The board", "a playmat: each battlefield as at the table, the creatures in front, toward the middle; behind them the lands on the left and the "
                    "artifacts, enchantments, planeswalkers and battles on the right; your hand fanned from the bottom edge, the opponent's hand face down from "
                    "the top edge, with the 3 Steps Ahead card back; on the right of each half the library, the graveyard and the exile; the life in the "
                    "circles on the left, with the cards in hand and in the library; the spell on the stack in the STACK zone on the middle line; ×N on a "
                    "card when you have more copies of it; a card you draw flies from your library to your hand; «HIDE CHART» on top of the bar folds the "
                    "game chart down and leaves the controls; hover a card to see it big; the heart is the life, the two cards the cards in hand; the combat moments have arrows from each "
                    "blocker to its attacker (yellow) and from each unblocked attacker to the player (red); the spells and abilities with targets show the card "
                    "on the stack with an arrow to each target (purple); every instant and sorcery has its moment on the stack, before it resolves, with red "
                    "arrows to the permanents it removed (a sweeper shows everything it wiped, marked REMOVED); on top of each graveyard and exile the last "
                    "card in; the replayer goes action by action (each draw, land, spell, damage, life change, token, "
                    "counter, planeswalker ability, scry, attack and block), with the damage on the card it hits, and the last action says how the game ended "
                    "(conceded, 0 life, empty library, poison, time); a target in a graveyard or exile gets its arrow to that pile, a spell on the stack "
                    "is named under the card; a spell you started and cancelled is not counted; where Arena's own log left part of a step out (a message "
                    "too large to write), the action says so and those cards show as Unknown card; the replay opens on the opening hand; PgUp and PgDn jump a turn; "
                    "Combat ›, Spell › and Opp. tapped out › jump to the next one (C, S, O; with Shift the one before); Bookmark (B) marks the spot: it goes to "
                    "My filters, under your filters, one click to watch it again; stepping forward the cards slide from where they were (hand, stack, battlefield, "
                    "graveyard, exile), one action at a time; the damage step plays as duels, one at a time: the table dims, the attacker and its blocker "
                    "meet, the damage shows on top and the life goes down hit by hit, whoever dies turns grey; the stack shows all its cards, and a spell aimed "
                    "at a card already on the stack points inside the stack; cards you can still play from exile sit next to the hand (FROM EXILE); in the "
                    "limited games the companion followed, THE COMPANION SAID shows its advice for that turn; the cards in your hand you could play (blue border, YOU COULD PLAY in the story) are only those your lands can pay for, as Arena works it out, not every legal cast")]),
    ("risorse", "Resources", "Gold, gems, packs, cards and wildcards: what you earn and spend, the Farmer that plans how to spend them, the roadmap and the ROI.",
     [("Period · Range · Resource", "what the chart and the income show"), ("Farmer", "goal sliders; Create makes the roadmap, Dismiss ends it"),
      ("Gold value", "My win rate or Pack price"), ("Spend gold on packs", "off: gold never buys packs"), ("Roadmap check", "above or below the plan, day by day")]),
    ("collezione", "Collection", "Every card of Arena, the ones you own and the ones you don't, at full size.",
     [("Search", "name, type and rules text; quotes for a phrase"), ("Settings", "format, copies, colors, rarity, type, mana value, sets"),
      ("Owned · Not owned", "the two filters on top"), ("Deck builder", "opens the builder on the right: drag cards into it, or double click them"),
      ("Hover", "the card large")]),
    ("board", "Board", "The deck as whole cards on a sheet, with the network of synergies: parent → child arrows, dots, labels. From the deck window it is "
              "view only; open it from the builder (Edit, then Board) to change it.", None),
    ("hud", "Deck HUD", "Both decks while you play, on the edges of Arena, like a poker HUD but for decks, never for players. Yours on the left: every card "
            "with the copies left and the chance to draw it next. The opponent's on the right: the archetype it most likely is, with how sure (from the spells "
            "it has shown and the meta lists), the spells it has played, the cards likely in its 60 and the instants its open mana can pay. In limited: its "
            "color pair with the public 17Lands numbers. Nothing about the opponent is saved, and it stays off in sanctioned competitive events.",
     [("Deck HUD", "the pill in the tab bar: blue ON when the HUD is on, grey OFF when it is off, a green dot and LIVE during a game"),
      ("On Arena only", "the HUD shows only on top of Arena during your games, never in an app window; clicks pass through the lists"),
      ("Eye in each list's header", "click it to fold that list to its header; click again to bring it back"),
      ("DECK HUD · READY", "between games, the badge with the app logo on the left edge of Arena: the HUD is on and waiting for the next game"),
      ("Click the pill", "two switches: your deck on the left edge (every card: copies left / in the deck, chance to draw it next) and the "
                         "opponent's deck on the right edge (both on by default)"), ("Esc", "closes the switches")]),
    ("social", "Social column", "On the right of every tab: your profile and the friends you follow, read from their public Untapped profile.",
     [("Avatar", "click: a card art or a file"), ("+", "adds a friend by the link of the Untapped profile"), ("✕", "on a friend: removes it")]),
    ("settings", "Settings", "What Arena must do, what the app shares and where it reads your collection. The first time you open the app, a welcome "
                             "window walks you through the same in four steps: Arena, Data sharing, Collection, Ready.",
     [("Arena", "the app needs Detailed Logs (Plugin Support) on in Arena (Options › Account), then a restart of Arena; Check again reads Arena's log"),
      ("Data sharing", "an on/off switch: on, your finished games (cards, results, mulligans, turns; never names) go to our server to build shared stats"),
      ("Your collection", "paste the link of your public Untapped.gg profile, then Link: the app downloads the cards you own"),
      ("Version (bottom right, every tab)", "orange \"Download version X\" when a new version is out: click opens the download; green \"Up to date · latest "
                                            "version X\" when you have it; click to check again")]),
)


SEZIONE_DATABASE = ("database", "Database", "Only in your app: your games and the games the testers share, explored by deck. The decks are recognized from the "
                    "meta lists; the testers are pseudonymous (pilot N) and opponents are never profiled.",
                    [("Source · Format · Queue · Since", "which games"), ("Meta", "the decks you and the testers met, with the win rate and its range"),
                     ("Matchups", "the player's deck against the opponent's"), ("Lists", "the lists of a deck, with versions, and the meta list"),
                     ("Cards", "the opponent's cards seen and the win rate when seen"), ("Pilots", "who plays a deck; a group shows from 5 pilots"),
                     ("Games", "your games open the replayer; the testers share a summary, no replay")])


def sezioni():
    """Le sezioni della Help: nell'app di Autore anche la scheda Database (21 nov 2026), che l'app pubblica non ha."""
    try:
        import account
        pubblica = account.PUBBLICA
    except Exception:       # noqa: BLE001
        pubblica = True
    if pubblica:
        return SEZIONI
    out = list(SEZIONI)
    i = next((n for n, z in enumerate(out) if z[0] == "settings"), len(out))
    return tuple(out[:i] + [SEZIONE_DATABASE] + out[i:])
BOARD_EXTRA = (("Arrange ▾", "next to Add card, groups always whole · CARDS: by mana cost, type, color or rarity, lands last · GROUPS: one under the other · "
                              "CONNECTIONS: Network (parents left, children right, a free lane between columns so every arrow shows) and Network with groups"),
               ("Groups ▾", "next to Arrange · NEW: group the selection or the visible cards · FROM YOUR GAMES: best performers, hard to cast, weak in losses · "
                            "YOUR GROUPS: click one to find it, ≡ for name, color, lock, note, duplicate, swap, delete · TIDY: lock or unlock all, remove the "
                            "empty groups, remove all groups (the cards stay)"),
               ("Grid snap", "what you drop lines up on the grid"),
               ("Full page", "the Board on the whole screen"), ("Outliner", "on the left: every card with its copies; click, then F · the eye shows or hides a card or a group like "
                                                                                  "layers: a hidden group hides its cards, Alt+click shows only that one (again to undo), drag over the eyes for many, SHOW ALL turns everything back on"),
               ("Mini-menus", "every menu of the board in one style: sections, rows that light up, Save always green"),
               ("Label (≡ next to a selection)", "a named frame: locked it moves with its cards"), ("HUD", "top right: cards and mana curve; its head closes it"))


def comandi_board():
    """I comandi del Board, dalla lista del Board stesso: un comando nuovo li' compare anche qui."""
    try:
        import tavolo_carte as TC
        return list(TC.COMANDI) + list(TC.COMANDI_MOD) + list(BOARD_EXTRA)
    except Exception:
        return list(BOARD_EXTRA)


class PaginaHelp:
    def __init__(self, tk, padre, F, mana=None, controlla=True):
        self.tk, self.F = tk, F
        self.fr = tk.Frame(padre, bg=C["fondo"])
        self.stato = AG.carica()
        self.su_aggiornamento = None        # la finestra grande: il pallino sulla linguetta
        self._esito = None
        self.ancore = {}
        self.costruisci()
        self.mostra_stato()
        if controlla and AG.da_ricontrollare(self.stato):
            self.fr.after(5000, self.controlla_ora)
        if controlla:
            self.fr.after(AG.OGNI * 1000, self.ogni_tanto)

    def se_sporca(self):
        pass

    # ------------------------------------------------ il disegno
    def costruisci(self):
        tk, F = self.tk, self.F
        testa = tk.Frame(self.fr, bg=C["fondo"]); testa.pack(fill="x", padx=16, pady=(14, 6))
        tk.Label(testa, text="HELP", bg=C["fondo"], fg=C["titolo"], font=FN(18)).pack(side="left")
        tk.Label(testa, text=f"{PRODOTTO}  v{VERSIONE}", bg=C["fondo"], fg=C["grigio"], font=F(9)).pack(side="left", padx=14, pady=(6, 0))
        # gli aggiornamenti
        box = tk.Frame(self.fr, bg=C["filo"], padx=1, pady=1); box.pack(fill="x", padx=16, pady=(0, 10))
        upd = tk.Frame(box, bg=C["scheda"]); upd.pack(fill="x")
        tk.Label(upd, text="UPDATES", bg=C["scheda"], fg=C["muto"], font=F(7, True)).pack(anchor="w", padx=12, pady=(8, 2))
        riga = tk.Frame(upd, bg=C["scheda"]); riga.pack(fill="x", padx=12, pady=(0, 10))
        self.l_stato = tk.Label(riga, text="", bg=C["scheda"], fg=C["testo"], font=F(10, True), anchor="w", justify="left")
        self.l_stato.pack(side="left")
        self.b_scarica = pulsante_solido(tk, F, riga, "Download update", False, self.scarica, alto=30, bg=C["scheda"], colori=ARANCIO)
        self.b_scarica.configure(width=220)
        self.b_controlla = pulsante_solido(tk, F, riga, "Check now", False, self.controlla_ora, alto=30, bg=C["scheda"])
        self.b_controlla.configure(width=120); self.b_controlla.pack(side="right")
        self.l_note = tk.Label(upd, text="", bg=C["scheda"], fg=C["grigio"], font=F(9), anchor="w", justify="left", wraplength=900)
        if ASPETTO_PUBBLICO:        # l'app pubblica (e quella di Autore, che la vede uguale: 11 nov 2026): il riquadro SUPPORT (la condivisione e la collezione di Untapped sono in Settings dal 13 nov 2026)
            self.riquadro_donazioni()
            # la collezione di Untapped e la condivisione dei dati stanno nella scheda Settings dal 13 nov 2026 (Schede/Settings/pagina_settings.py)
        # i collegamenti alle sezioni
        link = tk.Frame(self.fr, bg=C["fondo"]); link.pack(fill="x", padx=16, pady=(0, 6))
        for k, titolo, _d, _c in sezioni():
            l = tk.Label(link, text=titolo, bg=C["fondo"], fg=C["accento"], font=F(9, True), cursor="hand2", padx=8)
            l.pack(side="left")
            l.bind("<Button-1>", lambda e, k=k: self.vai(k))
        # le sezioni, in un testo solo che scorre (11 nov 2026, sessione Magic 13, Note/Motore_Grafico_App.md): erano ~155 widget dentro una tela, e su Windows
        # ogni widget e' una finestra che lo scorrimento sposta una per una. Il testo ha i suoi stili (titolo, descrizione, comando, effetto), scorre da solo
        # con la rotella e si puo' selezionare e copiare
        from tkinter import font as tkfont
        t = self.cv = tk.Text(self.fr, bg=C["fondo"], fg=C["testo"], relief="flat", bd=0, highlightthickness=0, wrap="word", cursor="arrow", padx=0, pady=0,
                              selectbackground=C["sel"], inactiveselectbackground=C["sel"], exportselection=True)
        t.pack(fill="both", expand=True, padx=(16, 4), pady=(0, 10))
        tutti = [(k, titolo, descr, comandi if comandi is not None else comandi_board()) for k, titolo, descr, comandi in sezioni()]
        f_cmd = tkfont.Font(font=F(9, True))
        # la colonna dei comandi, come la griglia di prima; si misurano solo i 12 comandi piu' lunghi per caratteri (23 nov 2026: misurarli tutti, ~130
        # chiamate a Tk, costava 0,7 s all'avvio dell'app)
        lunghi = sorted({c for _k, _t, _d, cc in tutti for c, _e in cc}, key=len, reverse=True)[:12]
        tab = 12 + max((f_cmd.measure(c) for c in lunghi), default=180) + 18
        blocco = dict(background=C["scheda"], lmargincolor=C["scheda"], rmargincolor=C["scheda"], rmargin=12)
        t.tag_configure("titolo", font=F(12, True), foreground=C["titolo"], lmargin1=12, lmargin2=12, spacing1=10, spacing3=2, **blocco)
        t.tag_configure("descr", font=F(9), foreground=C["grigio"], lmargin1=12, lmargin2=12, spacing3=6, **blocco)
        t.tag_configure("cmd", font=F(9, True), foreground=C["accento"])
        t.tag_configure("eff", font=F(9), foreground=C["testo"])
        t.tag_configure("riga", lmargin1=12, lmargin2=tab, tabs=(tab,), spacing1=1, spacing3=1, **blocco)
        t.tag_configure("fine", font=F(5), lmargin1=12, **blocco)
        t.tag_configure("spazio", font=F(5), background=C["fondo"])
        for k, titolo, descr, comandi in tutti:
            self.sezione(t, k, titolo, descr, comandi)
        t.configure(state="disabled")

    def riquadro_donazioni(self):
        """SUPPORT: l'app e' gratis al 100%, solo donazioni (Autore, 11 nov 2026: «lanciamo l'app come 100% free e solo donazioni»); in beta la donazione
        e' di €2,99 una tantum, quando l'utente vuole (13 nov 2026: «fase di beta test perciò tutto gratuito con donazione per sostenere il progetto a 2,99», poi «2.99 quando vogliono»: niente abbonamento). Il pulsante apre la pagina
        delle donazioni (url_donazioni); finche' non c'e', dice che apre presto."""
        tk, F = self.tk, self.F
        box = tk.Frame(self.fr, bg=C["filo"], padx=1, pady=1); box.pack(fill="x", padx=16, pady=(0, 10))
        d = tk.Frame(box, bg=C["scheda"]); d.pack(fill="x")
        tk.Label(d, text="SUPPORT", bg=C["scheda"], fg=C["muto"], font=F(7, True)).pack(anchor="w", padx=12, pady=(8, 2))
        riga = tk.Frame(d, bg=C["scheda"]); riga.pack(fill="x", padx=12, pady=(0, 10))
        url = url_donazioni()
        self.b_dona = None
        self.l_dona = tk.Label(riga, text=f"{PRODOTTO} is in beta and 100% free, for everyone: nothing is locked. If it helps you, support the project with €2.99, whenever you like."
                               + ("" if url else " Donations open soon."), bg=C["scheda"], fg=C["testo"], font=F(9), anchor="w", justify="left", wraplength=700)
        self.l_dona.pack(side="left", fill="x", expand=True)
        if url:
            import webbrowser
            b = self.b_dona = pulsante_solido(tk, F, riga, "Donate", False, lambda: webbrowser.open(url), alto=30, bg=C["scheda"], colori=ARANCIO)
            b.configure(width=140); b.pack(side="right")

    def sezione(self, t, k, titolo, descr, comandi):
        """Una sezione nel testo: il titolo, cosa fa, i comandi in due colonne (il comando in azzurro, l'effetto accanto), su un blocco col fondo della scheda."""
        segno = f"sez_{k}"
        t.mark_set(segno, "end-1c"); t.mark_gravity(segno, "left")
        self.ancore[k] = segno
        t.insert("end", titolo + "\n", ("titolo",))
        t.insert("end", descr + "\n", ("descr",))
        for com, eff in comandi:
            t.insert("end", com, ("cmd", "riga"))
            t.insert("end", "\t" + eff + "\n", ("eff", "riga"))
        t.insert("end", "\n", ("fine",))
        t.insert("end", "\n", ("spazio",))

    def testi(self):
        """I testi della pagina, per le prove: le etichette e, del testo delle sezioni, ogni titolo, descrizione, comando ed effetto."""
        out = []

        def giu(w):
            for x in w.winfo_children():
                if isinstance(x, self.tk.Label):
                    out.append(x.cget("text"))
                giu(x)
        giu(self.fr)
        for riga in self.cv.get("1.0", "end").split("\n"):
            out.extend(p_ for p_ in riga.split("\t") if p_)
        return out

    def vai(self, k):
        """Un collegamento in alto: la sezione in cima alla colonna."""
        segno = self.ancore.get(k)
        if segno is None:
            return
        self.cv.yview(segno)

    # ------------------------------------------------ gli aggiornamenti
    def mostra_stato(self):
        st = self.stato or {}
        s = st.get("stato")
        nuova = s == "nuova"
        if nuova:
            testo = f"Update {st.get('ultima')} available · you have {VERSIONE}"
        elif s == "aggiornata":
            testo = f"You have the latest version ({VERSIONE})"
        elif s == "errore":
            testo = f"Could not check for updates: {st.get('errore', '')}"
        elif s == "senza_canale":
            testo = "No update channel yet: updates are not published anywhere for now"
        else:
            testo = "Not checked yet"
        self.l_stato.configure(text=testo, fg=ARANCIO[1] if nuova else C["rosso"] if s == "errore" else C["testo"])
        if nuova:
            self.b_scarica.metti(f"Download update {st.get('ultima')}", False)
            self.b_scarica.pack(side="right", padx=(8, 0), before=self.b_controlla)
        else:
            self.b_scarica.pack_forget()
        note = (st.get("note") or "").strip() if nuova else ""
        if note:
            self.l_note.configure(text=note); self.l_note.pack(fill="x", padx=12, pady=(0, 10))
        else:
            self.l_note.pack_forget()
        if self.su_aggiornamento:
            self.su_aggiornamento(nuova)

    def controlla_ora(self, url=None):
        """Il controllo in un filo (la rete non ferma la finestra); l'esito arriva col giro di Tk."""
        self.b_controlla.metti("Checking…", True)
        self._esito = None
        threading.Thread(target=lambda: setattr(self, "_esito", AG.controlla(url)), daemon=True).start()
        self.fr.after(200, self.aspetta)

    def aspetta(self):
        if self._esito is None:
            self.fr.after(200, self.aspetta)
            return
        self.stato, self._esito = self._esito, None
        AG.salva(self.stato)
        self.b_controlla.metti("Check now", False)
        self.mostra_stato()

    def ogni_tanto(self):
        self.controlla_ora()
        self.fr.after(AG.OGNI * 1000, self.ogni_tanto)

    def scarica(self):
        """Apre il link dell'aggiornamento nel browser: l'app non scarica e non installa niente da sola."""
        link = (self.stato or {}).get("download") or ""
        if (self.stato or {}).get("stato") == "nuova" and link.lower().startswith(("https://", "http://")):
            webbrowser.open(link)
            return True
        return False
