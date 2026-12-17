"""The built-in functions of §11.3."""

import re
import unicodedata

from jcs import Refused
from values import convert, is_space, strip


def _arg(v):
    """An argument read as text (§11.2)."""
    if v is None or isinstance(v, str):
        return v
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, (int, float)):
        return convert(v, "STRING")
    raise Refused("an array or an object fails the call")


def _fold(s: str) -> str:
    return s.casefold()


def normalized_key(value, strip_prefix=None, casefold=True, strip_chars=None):
    if value is None:
        return None
    s = strip(value, strip_chars)
    if strip_prefix and s.startswith(strip_prefix):
        s = s[len(strip_prefix) :]
    if casefold:
        s = _fold(s)
    return s or None


def gated_normalized_key(
    gate, value, prefix="", strip_prefix=None, casefold=True, strip_chars=None
):
    if gate is None or value is None or not gate.startswith(prefix):
        return None
    return normalized_key(value, strip_prefix, casefold, strip_chars)


def affix_gated_key(value, prefix="", suffix="", casefold=True, strip_chars=None):
    if value is None:
        return None
    s = strip(value, strip_chars)
    if (
        not s.startswith(prefix)
        or not s.endswith(suffix)
        or len(s) < len(prefix) + len(suffix)
    ):
        return None
    s = s[len(prefix) : len(s) - len(suffix)]
    if casefold:
        s = _fold(s)
    return s or None


def tagged_key(value, tag, sep=":"):
    if value is None:
        return None
    s = strip(value)
    if not s:
        return None
    if not tag:
        return s
    return f"{tag}{sep}{s}"


def normalize_label(value):
    if value is None:
        return None
    s = _fold(unicodedata.normalize("NFKC", value))
    chars = []
    for ch in s:
        cat = unicodedata.category(ch)
        if ch == "_" or not (is_space(ch) or cat[0] in "LN"):
            chars.append(" ")
        else:
            chars.append(ch)
    words, word = [], []
    for ch in chars:
        if is_space(ch):
            if word:
                words.append("".join(word))
                word = []
        else:
            word.append(ch)
    if word:
        words.append("".join(word))
    return " ".join(words) or None


def coalesce_fields(record, fields):
    for f in fields:
        if f not in record:
            continue
        v = record[f]
        if v is None or (isinstance(v, str) and strip(v) == ""):
            continue
        return v
    return None


def split_keep_part(s, sep="/", keep=-1):
    parts = s.split(sep)
    try:
        if isinstance(keep, list):
            return sep.join(parts[i] for i in keep)
        return parts[keep]
    except IndexError as exc:
        raise Refused("index out of range") from exc


def remove_prefix(s, prefix):
    return s.removeprefix(prefix)


def remove_suffix(s, suffix):
    return s[: len(s) - len(suffix)] if suffix and s.endswith(suffix) else s


def camel_to_snake(s):
    if s == "":
        return s
    s = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", s)
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s)
    return s.lower()


def _upper_first(p: str) -> str:
    return p[:1].upper() + p[1:]


def snake_to_camel(s, upper_first=False):
    if s == "":
        return s
    lead = len(s) - len(s.lstrip("_"))
    trail = len(s) - len(s.rstrip("_"))
    core = s[lead : len(s) - trail] if trail else s[lead:]
    parts = [p for p in core.split("_") if p]
    if not parts:
        return s
    if len(parts) > 1:
        parts = [
            p.lower()
            if any(c.lower() != c.upper() for c in p)
            and not any(c.islower() for c in p)
            else p
            for p in parts
        ]
    rest = [_upper_first(p) for p in parts[1:]]
    first = parts[0]
    if upper_first:
        first = _upper_first(first)
    else:
        m = re.match(r"[A-Z]+", first)
        if m:
            run = m.group(0)
            after = first[len(run) :]
            keep_last = (
                len(run) > 1
                and after[:1].islower()
                and not (after[:1] == "s" and not re.match(r"[a-z]", after[1:2]))
            )
            first = (run[:-1].lower() + run[-1] if keep_last else run.lower()) + after
    return s[:lead] + first + "".join(rest) + s[len(s) - trail :]


BUILTINS = {
    f.__name__: f
    for f in (
        normalized_key,
        gated_normalized_key,
        affix_gated_key,
        tagged_key,
        normalize_label,
        coalesce_fields,
        split_keep_part,
        remove_prefix,
        remove_suffix,
        camel_to_snake,
        snake_to_camel,
    )
}


def call(function: str, args: list, params: dict):
    f = BUILTINS.get(function)
    if f is None:
        raise Refused(f"not a built-in: {function!r}")
    if function == "coalesce_fields":
        return f(*args, **params)
    try:
        return f(*[_arg(a) for a in args], **params)
    except TypeError as exc:
        raise Refused(str(exc)) from exc


def run_vector(v):
    i = v["input"]
    return {"result": call(i["function"], i.get("args", []), i.get("params", {}))}
