# Why plan a LoRa mesh?

LoRa radios can reach many miles on milliwatts of power, but only when the path between two antennas is
good. Most failed links fail for predictable reasons: something is in the way, an antenna is too low, or
two nodes are further apart than they look. LoRaMapper exists so you can find those problems on a map
before you spend an afternoon on a roof.

This page explains what LoRaMapper checks and why each check matters for planning and rangefinding.

## 1. Range is a path property, not a radio property

You will see LoRa range quoted as anything from 1 to 100+ miles. Both numbers are true. The difference is
the path:

| Path | Typical result |
|---|---|
| Hand-held to hand-held at street level in a dense city | a few blocks |
| Rooftop to rooftop over low buildings | 1 to 5 mi |
| Tower or tall building to a clear horizon | 10 mi or more |
| Mountain top to mountain top | record-setting distances |

These are rough, commonly reported ranges, not guarantees. They depend on radio settings, antennas,
cable loss and local noise.

What changes between rows is **line of sight** and **clearance**. A plan needs to answer three
questions for every link: how far, which way, and what is in between.

## 2. How far: geodesic distance and range rings

LoRaMapper measures distance on the WGS84 ellipsoid with GeographicLib, the same geodesic method used
in professional surveying software. Range rings are true geodesic circles (360 points, each exactly
the stated radius from the site), not the stretched circles a web map draws.

**Why it matters:** range rings are a quick first filter. If two candidate sites are 6 mi apart and
your realistic urban range is 2 mi, no antenna tweak will fix that. The **measure tool** gives distance
and bearing between any two points, which is useful when you pick candidate rooftops or check a hill
you can see from a site.

## 3. Which way: true, magnetic and back bearings

Every link shows:

- **True bearing**, measured from true (geographic) north;
- **Magnetic bearing**, which is what a compass reads, computed with the World Magnetic Model 2025 for
  the link midpoint and today's date;
- **Back bearing**, the direction from the far end back to you.

In Chicago the magnetic declination is about **4° West**, so magnetic bearings there are about 4°
larger than true ones. For example, the demo link from TBUC to TBLP is 63.7° true and 67.9° magnetic.
That error is small for an omni antenna, but it matters for a Yagi or panel antenna with a 30° to 60°
beam. The back bearing tells the crew at the other end where to point theirs.

## 4. What is in between: terrain, earth curvature and the Fresnel zone

Line of sight is not just "can I see it". Radio energy travels in a football-shaped region around the
direct line called the **first Fresnel zone**. A common rule of thumb is to keep at least **60 %** of it
clear of obstructions. LoRaMapper samples the terrain along each link, adds earth curvature, and
reports one of three results:

| Result | Meaning |
|---|---|
| **Clear** | Line of sight with at least 60 % of the first Fresnel zone clear |
| **Fresnel obstructed** | Line of sight exists, but less than 60 % of the zone is clear; expect a weaker, less reliable link |
| **Blocked** | Terrain or an obstacle cuts the direct line |

Some numbers at 915 MHz show why antenna height matters:

| Link length | Earth bulge at midpoint (k = 4/3) | First Fresnel radius at midpoint | 60 % of it |
|---|---|---|---|
| 1.2 mi (1.9 km) | 0.05 m (0.2 ft) | 12.6 m (41 ft) | 7.5 m (25 ft) |
| 4 mi (6.4 km) | 0.6 m (2 ft) | 23.0 m (75 ft) | 13.8 m (45 ft) |
| 12 mi (19.3 km) | 5.5 m (18 ft) | 39.8 m (130 ft) | 23.9 m (78 ft) |

On a 12-mile link, two antennas 30 ft up on flat ground already lose a large part of the Fresnel zone,
even with nothing in the way. The demo link from TBCI to TBMW (4.06 mi, both antennas at 39 ft) shows
this: there is line of sight, but only about 59 % of the zone is clear.

The terrain data is a bare-earth elevation model. Buildings and trees are not in it, so you add them as
**obstacles** with a height. LoRaMapper flags any link that crosses one, and includes its height in the
profile. The demo link from TBUC to TBLP is blocked by a high-rise block drawn at 591 ft.

## 5. Where the holes are: coverage

Draw an **area of interest**, such as a campus, a neighbourhood or a trail corridor. LoRaMapper shades
everything that falls outside every site's outer (or inner) range ring and reports the percentage
covered. The demo "Chicago service area" is 58.4 % covered by five nodes, which leaves about 96 sq mi
of gaps. That makes it obvious where the next node should go.

Coverage here is ring-based: a fast, conservative planning estimate. It does not model terrain shadowing
inside the rings. Use the link profiles for that.

## 6. Plans you can take with you

A plan is only useful if the install crew has it. LoRaMapper exports:

- a **PDF map** with title block, scale bar, true and magnetic north arrow, legend and link table, built
  on the server so the same plan always produces the same file;
- **GeoJSON** to exchange plans with other tools or teammates;
- **KML** to fly the plan in Google Earth.

## What LoRaMapper does not do

It is a planning aid. It does not calculate a full link budget, model interference, or know your radio
settings, cable loss or local regulations. A green "clear" result means the geometry is good, not that
the link is guaranteed. Always confirm with a field test. See the [disclaimer](../DISCLAIMER.md).
