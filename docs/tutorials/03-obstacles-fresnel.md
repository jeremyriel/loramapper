# Tutorial 3: Obstacles and Fresnel trouble-shooting

**Goal:** add the buildings, ridges and tree lines that elevation data doesn't know about.

The terrain tiles are a bare-earth model: hills and valleys are there, but buildings and trees are not.
In a city they decide most links, so you draw them.

## 1. Draw an obstacle

In **Obstacles**, choose:

- **Polygon:** click each corner, then click the first point to close;
- **Rectangle:** click two opposite corners;
- **Line / ridge:** click points along it, then double-click to finish.

A dialog asks for a **name**, a **type** (building, ridge, trees, terrain, other) and an optional
**height above ground** in feet. Enter the height whenever you know it, even roughly. The terrain
profile adds it to the ground where the link crosses the polygon.

## 2. See which links are affected

As soon as you save, any link crossing the obstacle gets an **amber halo** on the map and a ⚠ warning
in the link table that names the obstacle. Run **LOS** on it to see whether the obstacle actually
blocks the line or the Fresnel zone, or whether the antennas clear it.

On the demo map **Near West & Loop**, the "Loop high-rise block" is 591 ft tall. The hub at UIC is at
322 ft and the Loop relay at 394 ft, so the link between them is **blocked**. Raise the relay's
antenna, or route through River North, and check again.

## 3. Edit shapes

Tick **Edit shapes on map** to drag the vertices of obstacles and areas of interest. Changes save
when you release, and link warnings update. Untick it when you're done.

## 4. Fresnel rules of thumb

- Aim for **at least 60 %** of the first Fresnel zone clear. Below that, expect a fading, marginal link.
- The zone is widest at the **middle** of a link, so a mid-path obstacle hurts more than one near an end.
- On long links, **earth curvature** eats clearance. About 5.5 m (18 ft) of bulge sits at the middle of
  a 12-mile link with k = 4/3.
- Raising **either** antenna helps, and raising both is best. Small height increases on long links make
  large differences.

**Next:** [Tutorial 4: finding coverage holes](04-coverage-holes.md).
