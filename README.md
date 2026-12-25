# Cyberdeck Dashboard

A retro, full-screen Linux dashboard written in Python. It shows live system information in your terminal and includes a boot animation, color themes and an optional startup sound.

## Requirements

- Linux with Python 3.9 or newer and the standard `curses` module
- A terminal with at least 46 columns and 16 rows
- Optional: `paplay` or `aplay` for the electronic startup sound

No third-party Python packages are required. If neither audio player is installed, the dashboard tries the terminal bell, which may be silent.

## Run locally

From this directory, run

```bash
python3 dashboard.py
```

To start without sound

```bash
python3 dashboard.py --mute
```

## Controls

| Key | Action |
| --- | --- |
| 1 | Overview |
| 2 | Hardware |
| 3 | Network transfer |
| 4 | Help |
| Tab | Next page |
| T | Cycle color themes |
| M | Toggle sound |
| S | Replay the sound when enabled |
| Q or Esc | Quit |

The theme and sound settings apply to the current session.

## What it shows

- Date, time and uptime
- CPU and RAM usage
- Root filesystem usage
- A temperature sensor reading and battery percentage when available
- Receive and transmit rates across non-loopback interfaces

The dashboard reads Linux system information from `/proc` and `/sys`. The temperature may come from a non-CPU sensor if no CPU sensor is identified. Hardware readings depend on the device. Raspberry Pi OS and other Linux distributions can run it when the requirements above are met.

## Get the project from GitHub

After the repository is published, copy its clone URL from the GitHub **Code** menu. Replace the example URL below with that URL.

```bash
git clone https://github.com/YOURNAME/cyberdeck-dashboard.git
cd cyberdeck-dashboard
python3 dashboard.py
```

## Tests

From the project directory, run

```bash
python3 -m unittest discover -s tests
```

## License

MIT. See [LICENSE](LICENSE).
