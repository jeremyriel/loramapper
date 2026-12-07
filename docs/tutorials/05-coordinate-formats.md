# Tutorial 5: Coordinate formats

**Goal:** enter sites from any source, such as a GPS, a phone app, a military or SAR grid, or a
spreadsheet.

The **Location** box accepts these formats. All of them point at the TRAILblazer UIC Hub:

| Format | Example | Notes |
|---|---|---|
| Decimal degrees | `41.87395, -87.65105` | latitude, longitude; negative = S / W |
| Decimal degrees with hemispheres | `41.87395 N, 87.65105 W` | |
| Degrees, minutes, seconds | `41°52'26.2"N 87°39'03.8"W` | |
| Degrees, decimal minutes | `41°52.437'N 87°39.063'W` | common on GPS units |
| MGRS | `16T DM 45975 35986` | spaces optional |
| UTM (zone + band) | `16T 445975 4635986` | easting, northing in metres |
| UTM (zone + hemisphere) | `16 north 445975 4635986` | |

As you type, the hint shows the point in every format with a ✓. If the input is ambiguous or invalid,
for example a UTM band that doesn't match the northing or an MGRS square outside its zone, you get an
error rather than a guess.

Every site's popup and list entry show it in all formats, and GeoJSON exports include them too. That
makes LoRaMapper a convenient converter as well.

**Next:** [Tutorial 6: printing, PDF and GeoJSON/KML](06-print-export.md).
