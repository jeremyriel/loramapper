# Install

## Requirements

- macOS, Linux or Windows
- **Python 3.12 or newer**, or [`uv`](https://docs.astral.sh/uv/), which downloads Python itself
- A modern browser (Chrome, Edge, Firefox, Safari)
- An internet connection for map and terrain tiles (cached after first use)

## Get the code

```sh
git clone https://github.com/jeremyriel/loramapper.git
cd loramapper
```

Or download the ZIP from GitHub and unzip it.

## Run it

| System | How |
|---|---|
| macOS | double-click `LoRaMapper.command` (the first time, you may need right-click, then **Open**) |
| Linux / macOS terminal | `./start.sh` |
| Windows | double-click `LoRaMapper.bat` |

Each launcher does the following:

1. creates a virtual environment (`.venv`, or `.venv-win` on Windows);
2. checks the pinned dependencies with `python -m loramapper.checkdeps`, and installs
   `requirements.txt` if needed;
3. starts the server at http://127.0.0.1:47615 and opens your browser.

If LoRaMapper is already running, the launcher just opens the browser.

## Settings

| Variable | Default | Purpose |
|---|---|---|
| `LORAMAPPER_PORT` | `47615` | HTTP port |
| `LORAMAPPER_HOST` | `127.0.0.1` | Bind address. Keep the default unless you understand the risk; there is no authentication |
| `LORAMAPPER_DATA` | `./data` | Database and tile cache folder |

The pre-1.0 names `LORAMAP_PORT`, `LORAMAP_HOST` and `LORAMAP_DATA` are still accepted.

## Manual / developer install

```sh
uv sync                    # or: python -m venv .venv && .venv/bin/pip install -r requirements.txt
uv run loramapper --open   # or: python -m loramapper --open
```

## Demo data

The first start on an empty database adds four synthetic TRAILblazer maps around UIC, Chicago. You can
add them again with **Load Chicago demo maps**, or from the command line:

```sh
python -m loramapper.demo          # add demo maps
python -m loramapper.demo --reset  # delete ALL projects, then add demo maps
```

## Uninstall

Delete the folder. Everything, including your data, lives inside it unless you set `LORAMAPPER_DATA`.
