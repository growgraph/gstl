"""Canonical rendering (§6.4): RFC 8785, over the I-JSON domain of §3.1."""

import hashlib
import math
from decimal import Decimal

CANON = "gstl/canon@1"
MAX_SAFE = 2**53 - 1


class Refused(Exception):
    """A value outside §3.1, or a document a rule refuses."""


def number(x: float, document: bool = True) -> str:
    """ECMAScript Number::toString of an IEEE 754 binary64 value.

    `document` applies §3.1: a value written as an integer must lie within ±(2^53 − 1).
    Rendering a record value as text (§6.8, §6.9) has no such limit.
    """
    if isinstance(x, bool):
        raise Refused("a boolean is not a number")
    if isinstance(x, int):
        if document and abs(x) > MAX_SAFE:
            raise Refused(f"integer beyond ±(2^53 − 1): {x}")
        if document or abs(x) <= MAX_SAFE:
            return str(x)
        x = float(x)
    if not math.isfinite(x):
        raise Refused(f"not a finite number: {x}")
    if x == 0:
        return "0"
    sign = "-" if x < 0 else ""
    # repr gives the shortest digits that round-trip; value = 0.d1d2…dk × 10^n.
    t = Decimal(repr(abs(x))).normalize().as_tuple()
    digits = "".join(map(str, t.digits))
    k = len(digits)
    n = k + int(t.exponent)
    if k <= n <= 21:
        text = digits + "0" * (n - k)
        if document and int(text) > MAX_SAFE:
            raise Refused(f"number rendered as an integer beyond ±(2^53 − 1): {x}")
        return sign + text
    if 0 < n <= 21:
        return sign + digits[:n] + "." + digits[n:]
    if -6 < n <= 0:
        return sign + "0." + "0" * (-n) + digits
    e = n - 1
    lead = digits[0] + ("." + digits[1:] if k > 1 else "")
    return f"{sign}{lead}e{'+' if e > 0 else '-'}{abs(e)}"


def string(s: str) -> str:
    try:
        s.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise Refused("unpaired surrogate") from exc
    out = ['"']
    for ch in s:
        c = ord(ch)
        if ch == '"':
            out.append('\\"')
        elif ch == "\\":
            out.append("\\\\")
        elif c < 0x20:
            out.append(
                {8: "\\b", 9: "\\t", 10: "\\n", 12: "\\f", 13: "\\r"}.get(
                    c, f"\\u{c:04x}"
                )
            )
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def render(v) -> str:
    if v is None:
        return "null"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, (int, float)):
        return number(v)
    if isinstance(v, str):
        return string(v)
    if isinstance(v, list):
        return "[" + ",".join(render(x) for x in v) + "]"
    if isinstance(v, dict):
        keys = sorted(v, key=lambda k: k.encode("utf-16-be"))
        return "{" + ",".join(string(k) + ":" + render(v[k]) for k in keys) + "}"
    raise Refused(f"not a JSON value: {type(v).__name__}")


def check(v) -> None:
    """Refuse a document outside §3.1 (rendering checks every rule)."""
    render(v)


def sha256(v) -> str:
    return hashlib.sha256(render(v).encode("utf-8")).hexdigest()


def content_hash(payload) -> str:
    """§6.5."""
    return sha256({"canon": CANON, "payload": payload})
