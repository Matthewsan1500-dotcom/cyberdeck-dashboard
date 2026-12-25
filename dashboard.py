import curses
import shutil
import time
from pathlib import Path


def bar(percent):
    filled = round(max(0, min(100, percent)) / 5)
    return '[' + '#' * filled + '-' * (20 - filled) + ']'


def get_cpu():
    with open('/proc/stat') as f:
        values = list(map(int, f.readline().split()[1:9]))
    return values[3] + values[4], sum(values)


def get_ram():
    memory = {}
    for line in Path('/proc/meminfo').read_text().splitlines():
        key, value = line.split(':', 1)
        if value.strip():
            memory[key] = int(value.split()[0])
    total = memory['MemTotal']
    used = total - memory['MemAvailable']
    return used / 1024**2, total / 1024**2, used / total * 100


def get_temp():
    zones = []
    for zone in Path('/sys/class/thermal').glob('thermal_zone*'):
        try:
            name = (zone / 'type').read_text().strip().lower()
            temp = float((zone / 'temp').read_text().strip()) / 1000
            zones.append((name, temp))
        except (OSError, ValueError):
            continue
    for name, temp in zones:
        if 'cpu' in name or 'pkg' in name or 'package' in name:
            return temp
    return zones[0][1] if zones else None


def get_battery():
    for supply in Path('/sys/class/power_supply').glob('*'):
        try:
            if (supply / 'type').read_text().strip() == 'Battery':
                return int((supply / 'capacity').read_text().strip())
        except (OSError, ValueError):
            continue
    return None


def get_network():
    received = sent = 0
    for line in Path('/proc/net/dev').read_text().splitlines()[2:]:
        name, data = line.split(':', 1)
        if name.strip() == 'lo':
            continue
        fields = data.split()
        received += int(fields[0])
        sent += int(fields[8])
    return received, sent


def get_uptime():
    seconds = int(float(Path('/proc/uptime').read_text().split()[0]))
    days, seconds = divmod(seconds, 86400)
    hours, seconds = divmod(seconds, 3600)
    return f'{days}d {hours}h {seconds // 60}m'


def draw(screen, row, message, style=0):
    height, width = screen.getmaxyx()
    if 0 <= row < height and width > 1:
        try:
            screen.addnstr(row, 0, message, width - 1, style)
        except curses.error:
            pass  # A terminal resize can happen while drawing.


def startup(screen, style):
    for step in range(11):
        screen.erase()
        draw(screen, 1, '  +--------------------------+', style)
        draw(screen, 2, '  | CYBERDECK // BOOT v4     |', style)
        draw(screen, 3, '  +--------------------------+', style)
        draw(screen, 5, '  ' + bar(step * 10))
        draw(screen, 7, '  Press any key to skip')
        screen.refresh()
        if screen.getch() != -1:
            return
        time.sleep(0.08)


# The terminal's standard color palette supplies these themes.
THEMES = [
    ('Green', curses.COLOR_GREEN),
    ('Amber', curses.COLOR_YELLOW),
    ('Cyan', curses.COLOR_CYAN),
    ('Magenta', curses.COLOR_MAGENTA),
    ('White', curses.COLOR_WHITE),
]


def play_boot_sound():
    """Play a short electronic sweep using an installed audio player."""
    import math
    import struct
    import subprocess

    rate = 22050
    duration = 0.35
    samples = bytearray()
    phase = 0.0
    for i in range(int(rate * duration)):
        t = i / rate
        frequency = 450 + 1100 * (t / duration) ** 2
        phase += 2 * math.pi * frequency / rate
        envelope = min(1.0, t / 0.025, (duration - t) / 0.08)
        sample = int(6500 * max(0, envelope) * math.sin(phase))
        samples.extend(struct.pack('<h', sample))

    players = [
        ['paplay', '--raw', '--format=s16le', '--rate=22050', '--channels=1'],
        ['aplay', '-q', '-t', 'raw', '-f', 'S16_LE', '-r', '22050', '-c', '1'],
    ]
    for command in players:
        if shutil.which(command[0]):
            try:
                result = subprocess.run(command, input=bytes(samples),
                                        stdout=subprocess.DEVNULL,
                                        stderr=subprocess.DEVNULL, timeout=3)
                if result.returncode == 0:
                    return
            except (OSError, subprocess.TimeoutExpired):
                continue
    # Some terminals have an audible bell. Others flash or stay silent.
    try:
        curses.beep()
    except curses.error:
        pass


def apply_theme(screen, index):
    style = curses.A_BOLD
    if curses.has_colors():
        curses.start_color()
        background = curses.COLOR_BLACK
        try:
            curses.use_default_colors()
            background = -1
        except curses.error:
            pass
        try:
            curses.init_pair(1, THEMES[index][1], background)
            color = curses.color_pair(1)
            screen.bkgd(' ', color)
            style |= color
        except curses.error:
            pass
    return style


def main(screen, sound_enabled=True):
    screen.nodelay(True)
    screen.keypad(True)
    try:
        curses.curs_set(0)
    except curses.error:
        pass

    theme = 0
    style = apply_theme(screen, theme)
    if sound_enabled:
        play_boot_sound()
    startup(screen, style)

    page = 1
    previous_cpu = get_cpu()
    previous_net = get_network()
    previous_time = time.monotonic()
    next_sample = previous_time + 1
    cpu = down = up = 0.0

    while True:
        key = screen.getch()
        if key in (ord('q'), ord('Q'), 27):
            break
        if key in (ord('1'), ord('2'), ord('3'), ord('4')):
            page = key - ord('0')
        elif key == 9:
            page = page % 4 + 1
        elif key in (ord('t'), ord('T')):
            theme = (theme + 1) % len(THEMES)
            style = apply_theme(screen, theme)
        elif key in (ord('m'), ord('M')):
            sound_enabled = not sound_enabled
        elif key in (ord('s'), ord('S')) and sound_enabled:
            play_boot_sound()

        now = time.monotonic()
        if now >= next_sample:
            current_cpu = get_cpu()
            idle_delta = current_cpu[0] - previous_cpu[0]
            total_delta = current_cpu[1] - previous_cpu[1]
            cpu = max(0, min(100, 100 * (1 - idle_delta / total_delta))) if total_delta > 0 else 0
            current_net = get_network()
            elapsed = now - previous_time
            down = max(0, current_net[0] - previous_net[0]) / elapsed / 1024
            up = max(0, current_net[1] - previous_net[1]) / elapsed / 1024
            previous_cpu, previous_net = current_cpu, current_net
            previous_time, next_sample = now, now + 1

        screen.erase()
        height, width = screen.getmaxyx()
        if height < 16 or width < 46:
            draw(screen, 0, 'Enlarge terminal to at least 46x16.')
            draw(screen, 1, 'Q: quit')
        else:
            draw(screen, 0, '==========================================', style)
            draw(screen, 1, '        CYBERDECK SYSTEM // v4', style)
            draw(screen, 2, '==========================================', style)
            draw(screen, 3, '1 Overview  2 Hardware  3 Network  4 Help')
            draw(screen, 4, '------------------------------------------')
            used, ram_total, ram_percent = get_ram()
            if page == 1:
                disk = shutil.disk_usage('/')
                disk_percent = disk.used / disk.total * 100
                lines = [time.strftime('%Y-%m-%d  %H:%M:%S'),
                         'Uptime: ' + get_uptime(),
                         f'CPU  {bar(cpu)} {cpu:.1f}%',
                         f'RAM  {bar(ram_percent)} {ram_percent:.1f}%',
                         f'ROOT {bar(disk_percent)} {disk_percent:.1f}%',
                         f'RAM: {used:.1f} / {ram_total:.1f} GiB']
            elif page == 2:
                temp, battery = get_temp(), get_battery()
                lines = ['HARDWARE', f'CPU usage: {cpu:.1f}%',
                         f'RAM: {used:.1f} / {ram_total:.1f} GiB',
                         f'Thermal sensor: {temp:.1f} C' if temp is not None else 'Temperature: unavailable',
                         f'Battery: {battery}%' if battery is not None else 'Battery: not detected']
            elif page == 3:
                lines = ['NETWORK TRANSFER', f'Received: {down:.1f} KiB/s',
                         f'Sent:     {up:.1f} KiB/s', 'All interfaces except loopback.']
            else:
                lines = ['CONTROLS', '1-4 / Tab: switch pages', 'T: cycle color themes',
                         'M: toggle sound  S: replay sound', 'Q or Esc: quit']
            for row, line in enumerate(lines, start=5):
                draw(screen, row, line)
            draw(screen, height - 3, f'Theme: {THEMES[theme][0]}  Sound: {"ON" if sound_enabled else "OFF"}', style)
            draw(screen, height - 2, 'T: theme  M: mute  S: sound  Q: quit', style)
        screen.refresh()
        time.sleep(0.05)


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Cyberdeck dashboard')
    parser.add_argument('--mute', action='store_true', help='start with sound disabled')
    args = parser.parse_args()
    try:
        curses.wrapper(main, not args.mute)
    except KeyboardInterrupt:
        pass
    print('Dashboard stopped.')
