#!/usr/bin/env python3
"""ETH Tomorrow: Sharpest Price Call Wins -- make.fun entry.

The program publishes one forecast to <output-dir>/entry.txt: an exact
ETH price call for tomorrow, the thesis behind it, and the level at
which the idea is wrong.

Why $1,315: the fresh CoinGecko tape checked at build time, 2026-12-06
08:00 WIB (01:00 UTC), had ETH at $1,333.88, down 4.40% in 24 hours,
after a week-long flush from $1,663.67 on 1 Dec to $1,328.51 at 00:00
UTC on 6 Dec -- the steepest leg, -12.5% on 5 Dec, still finding no
relief bounce. Momentum and stop-loss selling below $1,330 drag ETH
one more leg down, while buyers only step in near the $1,300 shelf.

Usage:  python3 main.py [output-dir]

The output directory defaults to /output. The forecast is staged in a
temporary file inside the output directory and moved into place, so
the directory itself is never removed (the grader may mount it).
"""

import os
import sys
import tempfile

ENTRY = (
    "ETH closes tomorrow near $1,315 (range $1,290-$1,350), from "
    "$1,333.88 today. The week-long flush cut ETH ~20% \u2014 $1,663 on "
    "1 Dec to $1,329 \u2014 with the steepest leg, -12.5% on 5 Dec, still "
    "finding no relief bounce, so momentum and stop-loss selling below "
    "$1,330 drag it one more leg down while buyers only step in near "
    "$1,300. Invalidation: a daily close above $1,400 reclaims the "
    "breakdown and flips the call bullish; a close below $1,280 means "
    "capitulation, not a controlled drift."
)

CHAR_LIMIT = 600
FILE_MODE = 0o644


class GateError(ValueError):
    """The forecast fails the competition's gate."""


class EthForecast:
    """One exact price call plus thesis plus invalidation, gate-checked."""

    def __init__(self, text):
        self.text = text

    def check_not_blank(self):
        if not self.text.strip():
            raise GateError("entry is empty or only whitespace")

    def check_length(self):
        if len(self.text) > CHAR_LIMIT:
            raise GateError(
                "entry is %d characters, over the %d limit"
                % (len(self.text), CHAR_LIMIT)
            )

    def check_single_call(self):
        # Exactly one call price: the "$1,315" the forecast opens with.
        # The $1,290-$1,350 figures are the range it names, not a
        # second call, and $1,400 / $1,280 are invalidation levels.
        if self.text.count("$1,315") != 1:
            raise GateError("entry must name its call price exactly once")

    def check_invalidation(self):
        # A sharp call must say where it is wrong: both invalidation
        # levels have to be present in the text.
        for level in ("$1,400", "$1,280"):
            if level not in self.text:
                raise GateError("entry is missing invalidation level %s" % level)

    def check_encodable(self):
        self.text.encode("utf-8")

    def checked(self):
        self.check_not_blank()
        self.check_length()
        self.check_single_call()
        self.check_invalidation()
        self.check_encodable()
        return self.text


class EntryPublisher:
    """Writes a forecast into a directory the grader may have mounted."""

    def __init__(self, out_dir):
        self.out_dir = out_dir
        self.target = os.path.join(out_dir, "entry.txt")

    def prepare(self):
        os.makedirs(self.out_dir, exist_ok=True)
        self._clear_contents()

    def _clear_contents(self):
        # Clear contents only: removing the directory itself would
        # break a mount point, so every entry inside it goes instead.
        for name in os.listdir(self.out_dir):
            path = os.path.join(self.out_dir, name)
            if os.path.isfile(path) or os.path.islink(path):
                os.remove(path)

    def stage(self, text):
        fd, staged = tempfile.mkstemp(
            dir=self.out_dir, prefix=".entry-", suffix=".tmp"
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(text)
                handle.flush()
                os.fsync(handle.fileno())
            os.chmod(staged, FILE_MODE)
            return staged
        except BaseException:
            try:
                os.remove(staged)
            except OSError:
                pass
            raise

    def commit(self, staged):
        os.replace(staged, self.target)
        os.chmod(self.target, FILE_MODE)
        return self.target

    def publish(self, text):
        self.prepare()
        return self.commit(self.stage(text))


def run(argv):
    text = EthForecast(ENTRY).checked()
    out_dir = argv[1] if len(argv) > 1 else "/output"
    path = EntryPublisher(out_dir).publish(text)
    print("wrote %s (%d chars)" % (path, len(text)))
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv))
