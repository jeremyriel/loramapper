# Tutorial 2: Links, bearings and terrain line of sight

**Goal:** connect sites, read bearings and check whether each link will work.
**Uses:** the project from Tutorial 1, or the demo map **TRAILblazer: Near West & Loop**.

## 1. Create links

In **Links**, choose `TBUC · TRAILblazer UIC Hub` → `TBWC · TRAILblazer West Campus` and press
**Link**. Or press **Link by clicking sites**, then click A, then B, as many times as you like, and
press Esc when you are done.

A red line appears with a label such as `254.3°T · 258.5°M · 1.11 mi`.

## 2. Read the bearings

The link table shows, for each link:

| Column | Meaning |
|---|---|
| mi | Geodesic distance |
| True° | Direction from A to B, measured from true north |
| Back° | Direction from B back to A |
| Mag° | Compass direction from A to B (WMM2025 declination at the link midpoint, today) |

In Chicago the declination is about 4° West, so `Mag°` is about 4° larger than `True°`. On the roof
at A, aim a directional antenna at the **magnetic** bearing with a compass. At B, use the **back**
bearing plus the declination, or simply reverse the link with ⇄ and read its magnetic bearing.

## 3. Run a terrain profile

Press **LOS** on a link. The profile panel shows:

- the ground profile along the link, sampled 256 times from elevation tiles;
- the straight line of sight between the two antenna heights;
- the first Fresnel zone and the 60 % line;
- a coloured badge: **CLEAR**, **FRESNEL OBSTRUCTED** or **BLOCKED**;
- the worst clearance point, also marked with a dot on the map.

Try these on the demo maps:

| Demo map | Link | Expected result |
|---|---|---|
| Near West & Loop | TBUC → TBWL | Clear |
| Near West & Loop | TBUC → TBLP | Blocked by the "Loop high-rise block" obstacle (591 ft) |
| Metro Backbone | TBCI → TBMW | Fresnel obstructed: line of sight, but only about 59 % of the zone is clear |

## 4. Fix a weak link

If a link is Fresnel-limited or blocked, try these in order:

1. **Raise an antenna:** edit the site and increase *Antenna height AGL*, then run LOS again.
2. **Relay around it:** add a site with line of sight to both ends.
3. **Move a site:** drag the ✕ and re-run LOS. Links and bearings update immediately.

> The frequency matters. The Fresnel zone is larger at 433 MHz than at 915 MHz. Set it per project in
> the **Project** panel.

**Next:** [Tutorial 3: obstacles and Fresnel trouble-shooting](03-obstacles-fresnel.md).
