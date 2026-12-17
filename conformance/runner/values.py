"""Conversion of record values to typed values (§6.9) and their text (§6.8)."""

import calendar
import re
import unicodedata
from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal

from jcs import Refused, number

_WS = set(
    [chr(c) for c in range(0x09, 0x0E)]
    + [chr(c) for c in range(0x1C, 0x20)]
    + ["\u0085", " ", " "]
)


def is_space(ch: str) -> bool:
    """White space of §11.2."""
    return ch in _WS or unicodedata.category(ch) == "Zs"


def strip(s: str, chars: str | None = None) -> str:
    if chars is None:
        i, j = 0, len(s)
        while i < j and is_space(s[i]):
            i += 1
        while j > i and is_space(s[j - 1]):
            j -= 1
        return s[i:j]
    return s.strip(chars)


_NUMBER_TEXT = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
_UNIT_START = set("%°‰$€£¥")


def number_text(s: str) -> Decimal | None:
    """The value of number text, or None when `s` (already stripped) is not number text."""
    if _NUMBER_TEXT.fullmatch(s):
        return Decimal(s)
    return None


def _unit_split(s: str) -> tuple[str, str] | None:
    """(number text, unit token) when `s` is number text, optional white space and a token."""
    for i in range(len(s), 0, -1):
        head, token = s[:i], s[i:]
        if not token:
            continue
        if any(is_space(c) for c in token):
            continue
        c0 = token[0]
        if not (
            unicodedata.category(c0) in ("Lu", "Ll", "Lt", "Lm", "Lo", "Nl", "No")
            or c0 in _UNIT_START
        ):
            continue
        head = strip(head)
        if number_text(head) is not None:
            return head, token
    return None


INT_RANGE = {"INT": (-(2**63), 2**63 - 1), "UINT": (0, 2**64 - 1)}


def _no_value(v) -> bool:
    return v is None or (isinstance(v, str) and strip(v) == "") or v == []


def convert(v, ptype: str, unit: str | None = None):
    """The typed value of `v`, or None for no value; Refused when it does not convert."""
    if _no_value(v):
        return None
    if isinstance(v, (list, dict)):
        raise Refused("an array or an object converts to no scalar type")
    if ptype in ("INT", "UINT", "FLOAT", "DOUBLE"):
        if isinstance(v, bool):
            raise Refused("a boolean is not a number")
        if isinstance(v, str):
            s = strip(v)
            d = number_text(s)
            if d is None:
                split = _unit_split(s)
                if split is None or split[1] != unit:
                    raise Refused(f"not number text: {v!r}")
                d = number_text(split[0])
            if ptype in INT_RANGE:
                lo, hi = INT_RANGE[ptype]
                if (
                    not lo <= d <= hi
                ):  # compared as a Decimal: 1e999999999 is never expanded
                    raise Refused(f"{ptype} out of range: {v!r}")
                if d != d.to_integral_value():
                    raise Refused(f"not an integer: {v!r}")
                value = int(d)
            else:
                if abs(d) > Decimal("1.8e308"):
                    raise Refused("beyond the binary64 range")
                value = float(d)  # correctly rounded, ties to even
        elif ptype in INT_RANGE:
            if isinstance(v, float):
                if not v.is_integer():
                    raise Refused(f"not an integer: {v!r}")
                value = int(v)
            else:
                value = v
        else:
            value = float(v)
        if ptype in INT_RANGE:
            lo, hi = INT_RANGE[ptype]
            if not lo <= value <= hi:
                raise Refused(f"{ptype} out of range: {value}")
            return value
        if value in (float("inf"), float("-inf")):
            raise Refused("beyond the binary64 range")
        return value
    if ptype == "BOOL":
        if isinstance(v, bool):
            return v
        if isinstance(v, int) and v in (0, 1):
            return v == 1
        if isinstance(v, str):
            s = strip(v)
            low = "".join(c.lower() if "A" <= c <= "Z" else c for c in s)
            if low in ("true", "yes", "1"):
                return True
            if low in ("false", "no", "0"):
                return False
        raise Refused(f"not a boolean: {v!r}")
    if ptype == "STRING":
        if isinstance(v, bool):
            raise Refused("a boolean is not a string")
        if isinstance(v, int):
            return str(v)
        if isinstance(v, float):
            return number(v, document=False)
        return strip(v)
    if not isinstance(v, str):
        raise Refused(f"{ptype} needs a string")
    s = strip(v)
    if ptype == "DATE":
        return _date(s)
    if ptype == "DATETIME":
        return _datetime(s)
    if ptype == "UUID":
        if re.fullmatch(
            r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}",
            s,
        ):
            return s.lower()
        raise Refused(f"not a UUID: {v!r}")
    raise Refused(f"no scalar type {ptype}")


def _date(s: str) -> str:
    m = re.fullmatch(r"([0-9]{4})(?:-([0-9]{2})(?:-([0-9]{2}))?)?", s)
    if not m:
        raise Refused(f"not a date: {s!r}")
    y, mo, d = m.groups()
    if not 1 <= int(y) <= 9999:
        raise Refused("year out of range")
    if mo is not None and not 1 <= int(mo) <= 12:
        raise Refused("month out of range")
    if d is not None and not 1 <= int(d) <= calendar.monthrange(int(y), int(mo))[1]:
        raise Refused("day out of range")
    return s


_DT = re.compile(
    r"([0-9]{4})-([0-9]{2})-([0-9]{2})"
    r"(?:T([0-9]{2}):([0-9]{2})(?::([0-9]{2})(?:\.([0-9]+))?)?)?"
    r"(Z|[+-][0-9]{2}:?[0-9]{2})?"
)


def _datetime(s: str) -> str:
    if len(s) > 10 and s[10] == " ":
        s = s[:10] + "T" + s[11:]
    if s.endswith("z"):
        s = s[:-1] + "Z"
    m = _DT.fullmatch(s)
    if not m:
        raise Refused(f"not a datetime: {s!r}")
    y, mo, d, hh, mi, ss, frac, zone = m.groups()
    _date(f"{y}-{mo}-{d}")
    hh, mi, ss = int(hh or 0), int(mi or 0), int(ss or 0)
    if hh > 23 or mi > 59 or ss > 59:
        raise Refused("time out of range")
    micro = int((frac or "")[:6].ljust(6, "0"))
    offset = timedelta(0)
    if zone and zone != "Z":
        digits = zone[1:].replace(":", "")
        if len(digits) != 4:
            raise Refused("bad offset")
        oh, om = int(digits[:2]), int(digits[2:])
        if om > 59 or oh * 60 + om >= 24 * 60:
            raise Refused("offset out of range")
        offset = timedelta(hours=oh, minutes=om) * (1 if zone[0] == "+" else -1)
    try:
        t = datetime(
            int(y), int(mo), int(d), hh, mi, ss, micro, tzinfo=timezone(offset)
        )
        u = t.astimezone(UTC)
    except (ValueError, OverflowError) as exc:
        raise Refused(str(exc)) from exc
    text = f"{u.year:04d}-{u.month:02d}-{u.day:02d}T{u.hour:02d}:{u.minute:02d}:{u.second:02d}"
    if u.microsecond:
        text += "." + f"{u.microsecond:06d}".rstrip("0")
    return text + "Z"


def text(value, ptype: str) -> str:
    """The text of a converted value (§6.8)."""
    if ptype in ("INT", "UINT"):
        return str(value)
    if ptype in ("FLOAT", "DOUBLE"):
        return number(value, document=False)
    if ptype == "BOOL":
        return "true" if value else "false"
    return value
