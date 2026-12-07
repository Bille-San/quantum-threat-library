"""Small, dependency-free version comparison good enough for library releases like 0.10.1, 5.9.2-rc1, v1.2."""

import re

_RE = re.compile(r"^[vV]?(\d+(?:\.\d+)*)(?:[-_.]?(rc|alpha|beta|a|b|dev|pre)[-_.]?(\d*))?", re.IGNORECASE)


def parse(version):
    """Return a sortable key, or None when the string is not a version."""
    if version is None:
        return None
    m = _RE.match(str(version).strip())
    if not m:
        return None
    nums = [int(x) for x in m.group(1).split(".")]
    while len(nums) > 1 and nums[-1] == 0:
        nums.pop()
    is_pre = m.group(2) is not None
    pre_num = int(m.group(3)) if m.group(3) else 0
    # A pre-release sorts before the release with the same numbers.
    return (tuple(nums), 0 if is_pre else 1, pre_num)


def in_range(version, introduced=None, fixed=None, last_affected=None):
    """True if version is inside the range, False if outside, None if it cannot be decided."""
    v = parse(version)
    if v is None:
        return None
    if introduced not in (None, "", "0"):
        lo = parse(introduced)
        if lo is None:
            return None
        if v < lo:
            return False
    if fixed not in (None, ""):
        hi = parse(fixed)
        if hi is None:
            return None
        if v >= hi:
            return False
    if last_affected not in (None, ""):
        la = parse(last_affected)
        if la is None:
            return None
        if v > la:
            return False
    return True
