# Tutorial 4: Finding coverage holes

**Goal:** check whether your nodes cover the area you care about, and see where to add the next one.
**Uses:** the demo map **TRAILblazer: Metro Backbone**.

## 1. Draw an area of interest

In **Coverage holes**, press **Draw area of interest** and click around the region: a campus, a
neighbourhood, an event site or a trail corridor. Click the first point to close it, then give it a
name.

## 2. Read the result

- Red hatching marks every part of the area that is **outside all range rings**.
- The area's label and the sidebar list show **% covered** and the total **gap area** in square miles.

On the demo, "Chicago service area" is **58.4 % covered** with about **96 sq mi** of gaps. Most of the
gaps are in the north and the far south-east.

## 3. Choose which ring counts

**Using ring** decides which of each site's rings is used:

- **outer (largest):** optimistic, the most each node might reach;
- **inner (smallest):** conservative, the range you are confident about.

Planning with the inner ring and confirming with the outer one is a good habit.

## 4. Close the gaps

1. Add a candidate site in the biggest hatched area. **Pick on map** makes this quick.
2. Link it to its neighbours and run **LOS** to make sure it can actually reach the mesh.
3. Watch the % covered climb. Repeat.

> Coverage is ring-based: a fast planning estimate that ignores terrain shadowing inside the rings. Use
> link profiles to confirm individual paths.

**Next:** [Tutorial 5: coordinate formats](05-coordinate-formats.md).
