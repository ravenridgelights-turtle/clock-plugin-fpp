"""Non-blocking retry gates for optional feed workers in one player process."""
from collections import deque
from email.utils import parsedate_to_datetime
from threading import Lock
import time
from urllib.error import HTTPError


class ProviderLimits:
    def __init__(self, clock=time.monotonic, wall=time.time):
        self.clock, self.wall = clock, wall
        self.lock = Lock()
        self.until = {}
        self.weather = deque()

    def check(self, provider):
        with self.lock:
            now = self.clock()
            if now < self.until.get(provider, 0):
                raise OSError('Provider requested a pause. Retrying later.')
            if provider == 'weather':
                # Share a conservative allowance across forecasts, city, zone
                # and venue workers. A manual refresh uses the same allowance.
                while self.weather and self.weather[0] <= now - 86400:
                    self.weather.popleft()
                for span, cap in ((60, 450), (3600, 3500), (86400, 9000)):
                    if len(self.weather) >= cap and self.weather[-cap] > now - span:
                        raise OSError('Weather request budget reached. Retrying later.')
                self.weather.append(now)

    def open(self, provider, opener, request):
        self.check(provider)
        try:
            return opener(request, timeout=8)
        except HTTPError as error:
            if error.code in (401, 403, 429, 503):
                delay = 3600 if error.code in (401, 403) else 120
                value = (error.headers or {}).get('Retry-After', '').strip()
                if value:
                    try:
                        seconds = int(value) if value.isdecimal() else parsedate_to_datetime(value).timestamp() - self.wall()
                        delay = max(delay, float(seconds))
                    except (TypeError, ValueError, OverflowError, OSError):
                        pass
                with self.lock:
                    self.until[provider] = max(self.until.get(provider, 0), self.clock() + delay)
            error.close()
            raise


limits = ProviderLimits()
