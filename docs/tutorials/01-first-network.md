# Tutorial 1: Your first network, a UIC hub and two relays

**Goal:** build a three-node plan from scratch. **Time:** about 10 minutes.

All locations here are public places around the University of Illinois Chicago. The nodes are
fictional, as in the demo data.

## 1. Start LoRaMapper and make a project

1. Start the app (`./start.sh`, `LoRaMapper.command` or `LoRaMapper.bat`). It opens at
   http://127.0.0.1:47615.
2. In **Project**, press **New**. Name it `My UIC test`, choose **915 MHz (US)** and press
   **Save project**.

## 2. Add the hub

In **Add site**, fill in:

| Field | Value |
|---|---|
| Long name | `TRAILblazer UIC Hub` |
| Short | `TBUC` |
| Location | `41.87395, -87.65105` |
| Range circles | 2 mi and 4 mi |
| Antenna height AGL (ft) | `322` (a tall rooftop) |

As you type the location, the hint underneath shows the same point as DMS, MGRS and UTM. That tells you
it was parsed correctly. Press **Add site**.

> Short names follow Meshtastic: up to 4 letters or digits, stored in upper case. The demo uses a
> `TB` prefix for TRAILblazer nodes. Use whatever prefix suits your group.

## 3. Add two relays

Add two more sites the same way:

| Long name | Short | Location | Rings | Antenna (ft) |
|---|---|---|---|---|
| TRAILblazer West Campus | TBWC | `41.8696, -87.6718` | 1 mi (custom) + 2 mi | 115 |
| TRAILblazer Pilsen Edge | TBPN | `16T DM 45517 34151` (MGRS) | 2 mi | 49 |

To place a site visually instead, press **Pick on map**, click the spot, then finish the form.

## 4. Look at the map

- Each site is a topo-style ✕ with its short code and name.
- Zoom out past street level and the labels shrink to just the short codes.
- The light-blue circles are your range rings: 2 mi rings that overlap mean neighbouring nodes are
  well within planning range of each other.
- Click a ✕ for its coordinates in every format. Drag it to move the site.

## 5. Save your work

Everything saves automatically to the local database (`data/loramapper.sqlite`). Close the browser
whenever you like.

**Next:** [Tutorial 2: links, bearings and terrain line of sight](02-links-bearings-los.md).
