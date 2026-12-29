"""The translation of a text as the page finds it (ui/i18n.js): the whole text as a key, else each of its sentences."""
import re

_NUM = re.compile(r'(?<![A-Za-z])[$]?\d[\d,.]*\d%?|(?<![A-Za-z])[$]?\d%?')


def _one(d, t):
    if t in d:
        return d[t]
    nums = []

    def out(m):
        nums.append(m.group(0))
        return '{%d}' % (len(nums) - 1)
    v = d.get(_NUM.sub(out, t))
    return re.sub(r'\{(\d+)\}', lambda m: nums[int(m.group(1))], v) if v else None


def look(d, text):
    """The text in the language d (a ui/i18n file read), or None while a part of it has no translation."""
    v = _one(d, text)
    if v:
        return v
    parts = [_one(d, s) for s in re.split(r'(?<=[.!?…:]) (?=[A-Z0-9“"$(])', text)]
    return ' '.join(parts) if len(parts) > 1 and all(parts) else None
