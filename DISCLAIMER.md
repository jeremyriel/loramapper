# Disclaimer

**LoRaMapper is provided "as is", without warranty of any kind, express or implied.** This includes,
without limitation, any warranty of merchantability, fitness for a particular purpose, accuracy or
non-infringement. In no event shall the author or contributors be liable for any claim, damages or
other liability arising from the use of this software. See the [MIT License](LICENSE) for the full
terms.

## A planning aid, not a guarantee

- LoRaMapper estimates **geometry**: distance, bearings, line of sight, Fresnel-zone clearance and
  range-ring coverage. It does **not** calculate a full link budget. It does not model interference,
  multipath, foliage loss, weather or your equipment's settings. A "clear" result does not mean a link
  will work, and a "blocked" result does not mean it can't.
- **Always verify with a field test** before relying on any link.

## Not for safety-critical use

Do not rely on LoRaMapper, or on any network planned with it, for life-safety, emergency, medical,
navigation or other critical purposes where failure could cause injury, loss of life or damage to
property.

## Data accuracy

- **Terrain** comes from public elevation tiles (AWS Terrain Tiles / Mapzen). It is bare earth, has
  limited resolution, and may be out of date or wrong.
- **Buildings, trees and other obstacles** are only as accurate as what you draw.
- **Magnetic declination** comes from the World Magnetic Model 2025 (valid 2025–2030). Local anomalies
  are not modelled.
- **Base maps and imagery** come from third-party providers and may be inaccurate or outdated.

## Regulations and site access

Radio use is regulated, for example by FCC Part 15 in the United States and by ETSI and other national
rules elsewhere. You are responsible for complying with frequency, power, duty-cycle and antenna rules,
and for getting permission before you access or install equipment on any property or rooftop.

## Demo data

The TRAILblazer demo maps are **synthetic sample data**. The locations are public places in Chicago,
IL, used for illustration. No TRAILblazer equipment is claimed to exist at those places, and the
obstacle footprints and heights are invented. No affiliation with or endorsement by any institution
or property owner is implied.

## Trademarks

LoRa® is a registered trademark of Semtech Corporation. Meshtastic® is a registered trademark of
Meshtastic LLC. Other names may be trademarks of their owners. LoRaMapper is an independent project
and is not affiliated with, sponsored by or endorsed by any of them.
