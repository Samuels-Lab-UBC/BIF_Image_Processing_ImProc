# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""
emproc.sem.units -- convert a value written with a unit string into a target unit.

Purpose
    Vendor metadata store numbers as text with a unit ("2.233 um", "5.7 mm", "10000 Volt",
    "3.8 nA", "50 Pa"). This module converts such values into the units of the normalised
    table using exact decimal arithmetic, so that "2.233 um" becomes exactly 2233 nm and not
    2233.0000000000005. A unit that is not in the tables below raises UnknownUnit: the caller
    keeps the raw text and lists the key in missing_fields as unit_unknown:<key>. Nothing is
    guessed: there is no default unit.
Inputs
    number text (str, as stored), unit text (str, as stored), quantity name, target unit
Outputs
    float in the target unit
Parameters
    the unit tables below (the only units accepted); micro may be written u, U+00B5 or U+03BC
Credit: Reilly Perovich, https://orcid.org/0009-0002-2767-9060
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation

# Micro sign variants seen in vendor files: ASCII "u", MICRO SIGN U+00B5, GREEK SMALL MU U+03BC.
_MICRO = ("u", "\u00b5", "\u03bc")


def _with_micro(base: dict[str, str], stem: str, factor: str) -> dict[str, str]:
    """Add the three spellings of micro-<stem> to a unit table."""
    for m in _MICRO:
        base[m + stem] = factor
    return base


# quantity -> {unit text: factor to the quantity's base unit, as a decimal string}
LENGTH_M = _with_micro({"m": "1", "mm": "1e-3", "nm": "1e-9", "pm": "1e-12", "fm": "1e-15",
                        "\u00c5": "1e-10"}, "m", "1e-6")
VOLTAGE_V = {"V": "1", "Volt": "1", "Volts": "1", "volt": "1", "kV": "1e3", "KV": "1e3", "mV": "1e-3"}
CURRENT_A = _with_micro({"A": "1", "mA": "1e-3", "nA": "1e-9", "pA": "1e-12", "fA": "1e-15"}, "A", "1e-6")
PRESSURE_PA = {"Pa": "1", "hPa": "1e2", "kPa": "1e3", "mbar": "1e2", "bar": "1e5", "Torr": "133.322368421"}
TIME_S = _with_micro({"s": "1", "sec": "1", "Secs": "1", "ms": "1e-3", "ns": "1e-9"}, "s", "1e-6")
ANGLE_DEG = {"\u00b0": "1", "deg": "1"}
MAGNIFICATION_X = {"X": "1", "x": "1", "K X": "1e3", "KX": "1e3", "kX": "1e3", "k X": "1e3"}

TABLES: dict[str, dict[str, str]] = {
    "length": LENGTH_M, "voltage": VOLTAGE_V, "current": CURRENT_A, "pressure": PRESSURE_PA,
    "time": TIME_S, "angle": ANGLE_DEG, "magnification": MAGNIFICATION_X,
}
# Temperatures are offsets, not factors: unit -> (factor, offset) giving degrees Celsius.
TEMPERATURE_C = {"\u00b0C": ("1", "0"), "degC": ("1", "0"), "K": ("1", "-273.15")}


class UnknownUnit(ValueError):
    """The unit text is not in the table of the requested quantity."""


def to_decimal(number: str | int | float) -> Decimal:
    """Exact Decimal of a number as stored (text such as '342354.' or '2.000000e+03' is accepted)."""
    text = str(number).strip()
    if text.endswith("."):
        text = text[:-1]
    try:
        value = Decimal(text)
    except InvalidOperation as err:
        raise ValueError(f"not a number: {number!r}") from err
    if not value.is_finite():
        raise ValueError(f"not a finite number: {number!r}")
    return value


def convert(number: str | int | float, unit: str, quantity: str, target: str) -> float:
    """Convert `number` written in `unit` to `target` (both units of `quantity`).

    quantity is one of length, voltage, current, pressure, time, angle, magnification, temperature
    (temperature target is always "C"). Raises UnknownUnit if a unit is not in the table, and
    ValueError if `number` is not a finite number.
    """
    unit = (unit or "").strip()
    value = to_decimal(number)
    if quantity == "temperature":
        if unit not in TEMPERATURE_C or target != "C":
            raise UnknownUnit(f"temperature unit {unit!r}")
        f, off = TEMPERATURE_C[unit]
        return float(value * Decimal(f) + Decimal(off))
    table = TABLES[quantity]
    if unit not in table:
        raise UnknownUnit(f"{quantity} unit {unit!r}")
    if target not in table:
        raise UnknownUnit(f"{quantity} target unit {target!r}")
    return float(value * Decimal(table[unit]) / Decimal(table[target]))
