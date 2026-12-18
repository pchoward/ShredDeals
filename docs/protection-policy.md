# Protection policy: list by what it protects

Owner, 2026-12-18: "some skaters have sought out that exact shirt... there are 100s or 1000s of others who will seek outside the primary sport like skating or skiing when the options aren't there. That's why we are dipping into equestrian of all things and hockey." And: "I want it to make sense, so let's do it and we can refine as we go."

## The rule

A protective piece is listed by **the body zone it pads**, not by the sport it is sold for. A hockey shoulder pad covers the same zones as MTB upper armor; a hockey girdle is an impact short; an equestrian body protector is a back protector. If riders of our sports could wear it for a fall, and it really is padding, it's in.

In practice a piece made for another sport is listed when all of these hold:

1. **It names a body zone.** Shoulders, elbows, chest and ribs, back and spine, hips and tailbone, knees, shins, wrists, neck (the zones of `sports/protection.PARTS`). A vague title is read with its description ("Outlyne Vest" whose description says "body protector").
2. **It isn't a helmet, glove or goggle.** Those are certified or shaped for their own sport: a hockey or moto helmet isn't certified for skating, biking or snow.
3. **It shows real padding.** The title names a pad, guard, protector, girdle or armor, or a padding technology (D3O, VPD, SAS-TEC, EN 1621); or the description names armor, impact foam, hard shells or a protector standard.
4. **It doesn't merely sound protective.** Chamois and liner shorts, bibs, shell pants and girdle shells, covers, jocks and cups, socks are never protection, whatever the sport.
5. **It suits the page.** Where each kind of crossover gear is listed:

| Made for | Listed on | Why |
|---|---|---|
| Hockey | every sport | Skaters and skiers wear girdles and shoulder pads |
| Team sports (G-Form padded tops and similar) | every sport | Light padded tops worn as upper armor |
| Equestrian | Ski, Snowboard | Back and body protectors worn on snow |
| Moto | MTB, BMX | Chest, back and knee armor riders already wear |

Our own sports' gear isn't judged by these steps; the existing rules apply.

## When the rules aren't sure

If a crossover piece names no body zone, or only its description says "padded" or "protective", it is **left out and put on the review list**, `docs/protection-review.md`, which `protection_review.py` rewrites every Monday (the search misses run). The owner decides, and the decision goes into `sports/protection_exceptions.json`:

- `include` keeps a piece (optionally naming `made_for` for its badge and `sports` for where it is listed);
- `exclude` drops it on every sport, crossover or not;
- every entry has a `reason` and who decided it, `decided`.

Exclusions win over inclusions. The list is meant to stay short: when the same kind of decision repeats, change the rule instead.

## The crossover badge

Every listed crossover piece carries a badge naming the sport it was made for ("HOCKEY GEAR", "EQUESTRIAN GEAR", "MOTO GEAR", "TEAM SPORT GEAR"), so a shopper isn't surprised to find a hockey girdle among ski armor. It is added when the page is built (`page.py`, `sports/crossover.badge`), from the title, store type and address, or an exception's `made_for`.

## Where it lives

- Rules: `sports/crossover.py` (`made_for`, `evidence`, `decide`, `badge`).
- Gates: `sports/protection.suits` (multisport brand stores), `sports/rules.crossover_reason` (every bike and snow store's Protection), `filters.filter_reason` (Skate's Protection).
- Exceptions: `sports/protection_exceptions.json`.
- Review list: `protection_review.py` → `docs/protection-review.md`.
- Stores carrying crossover gear: Ice Warehouse (`stores/icewarehouse.py`: girdles, shoulder and elbow pads); equestrian and moto shops (`sports/back_protectors.py`, RevZilla).

## Known edges, to refine

- Batting and catcher's gear (a batter's elbow guard, a catcher's chest protector) is left out: it's a rigid shield against a pitched ball, not padding for a fall.
- "MX" isn't read as moto: on bike gear it means mixed wheels (iXS Trigger MX helmet).
- Hockey shin guards, goalie gear and hockey pants aren't read yet; shin guards may come later (BMX riders wear soccer and hockey shin guards).
- Elbow-only pads aren't shown on the snow pages (`sports/snow_armor.BODY`), crossover or not.
