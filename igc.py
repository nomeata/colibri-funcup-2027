import re

r = re.compile( r'^B'
        + r'(\d\d)(\d\d)(\d\d)'
        + r'(\d\d)(\d\d)(\d\d\d)([NS])'
        + r'(\d\d\d)(\d\d)(\d\d\d)([EW])'
        + r'([AV])' + r'([-\d]\d\d\d\d)' + r'([-\d]\d\d\d\d)'
        + r'([0-9a-zA-Z\-]*).*$')
def parse(f):
    track = []
    day = 0
    for line in f:
        match = r.match(line.decode('utf8',errors='ignore'))
        if match is not None:
            (hours, minutes, seconds,
             lat_deg, lat_min, lat_min_dec, lat_sign,
             lon_deg, lon_min, lon_min_dec, lon_sign,
             validity, press_alt, gnss_alt,
             extras) = match.groups()

            seconds = 3600*int(hours) + 60*int(minutes) + int(seconds) + day
            # flights past midnight (UTC)
            if track and seconds < track[-1]['time'] - 3600:
                day += 86400
                seconds += 86400

            lat = float(lat_deg) + float(lat_min) / 60.0 + float(lat_min_dec) / 1000.0 / 60.0
            if lat_sign == 'S': lat = -lat

            lon = float(lon_deg) + float(lon_min) / 60.0 + float(lon_min_dec) / 1000.0 / 60.0
            if lon_sign == 'W': lon = -lon

            track.append({ 'time': seconds, 'lat': lat, 'lon': lon,
                'alt': int(gnss_alt), 'press_alt': int(press_alt), 'valid': validity == 'A'})

    # Some loggers do not record GNSS altitude
    if track and all(p['alt'] == 0 for p in track):
        for p in track:
            p['alt'] = p['press_alt']
    # Fixes without a 3D GNSS fix have no (or a wrong) GNSS altitude
    elif any(p['valid'] for p in track):
        track = [p for p in track if p['valid']]
    return plausible(track)

def plausible(track, max_rate=40, slack=30):
    """
    Without the points whose altitude is impossible to reach from the
    previous good point (some loggers record 0 or wild values now and then).
    """
    # nothing here is below sea level
    track = [p for p in track if p['alt'] > 0]
    if not track:
        return track
    good = [track[0]]
    for p in track[1:]:
        dt = max(p['time'] - good[-1]['time'], 1)
        if abs(p['alt'] - good[-1]['alt']) <= max_rate * dt + slack:
            good.append(p)
    # if the first point was the bad one, better keep everything
    return good if len(good) >= len(track) / 2 else track
