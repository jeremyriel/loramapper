# FAQ

**Is LoRaMapper free?**
Yes. It is open source under the [MIT License](../LICENSE).

**Does it send my data anywhere?**
No. The server binds to `127.0.0.1` (your computer only), and projects live in a local SQLite file. The
only network traffic is downloading map and terrain tiles from their public providers. There is no
telemetry, account or cloud service.

**Does it work offline?**
Partly. Terrain tiles and PDF map tiles are cached on disk after first use, so analyses and exports for
areas you've already viewed keep working. The interactive base map needs a connection for new areas.

**Is it only for Meshtastic?**
No. It plans any point-to-point or mesh radio network: LoRa, LoRaWAN gateways, Meshtastic, MeshCore,
or other sub-GHz links. Meshtastic-style short names are optional.

**Which frequencies are supported?**
Projects can be set to 915 MHz (US), 868 MHz (EU) or 433 MHz. The frequency sets the Fresnel-zone size.

**Does it calculate a link budget or predict RSSI/SNR?**
Not yet. It checks geometry: distance, bearings, line of sight, Fresnel clearance and ring coverage. A
"clear" result means the path is good, not that the link is guaranteed.

**Why are buildings not in the terrain profile?**
The elevation data is bare earth. Draw buildings and tree lines as **obstacles** with a height, and
the profile includes them.

**Why does the magnetic bearing differ from the true bearing?**
A compass points to magnetic north, which in Chicago is about 4° west of true north. LoRaMapper computes
the declination with the World Magnetic Model for each link.

**Are the TRAILblazer nodes real?**
No. The demo maps are synthetic sample data, placed at public locations in Chicago to make the examples
realistic.

**Where is my data stored?**
In `./data/loramapper.sqlite`, next to the app. Set `LORAMAPPER_DATA` to keep it elsewhere. Back up a
project with **GeoJSON** export.

**I used LoRaMap before 1.0. Will my data carry over?**
Yes. On first start, an existing `data/loramap.sqlite` is renamed to `loramapper.sqlite` and gains the
new short-name column. The old `LORAMAP_PORT` / `LORAMAP_DATA` variables still work.

**Port 47615 is taken.**
Set another one, e.g. `LORAMAPPER_PORT=47616 ./start.sh`, or `set LORAMAPPER_PORT=47616` before
`LoRaMapper.bat` on Windows.
