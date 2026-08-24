"""Calculator module providing basic arithmetic operations."""

import math


def add(a: float, b: float) -> float:
    """Adds two numbers together."""
    return a + b


def subtract(a: float, b: float) -> float:
    """Subtracts b from a."""
    return a - b


def multiply(a: float, b: float) -> float:
    """Multiplies two numbers."""
    return a * b


def divide(a: float, b: float) -> float:
    """Divides a by b. Raises ZeroDivisionError if b is 0."""
    if b == 0:
        raise ZeroDivisionError("Cannot divide by zero.")
    return a / b


def power(base: float, exponent: float) -> float:
    """Computes base raised to the power of exponent."""
    return base ** exponent


def square_root(x: float) -> float:
    """Computes the square root of x. Raises ValueError if x is negative."""
    if x < 0:
        raise ValueError("Cannot calculate square root of a negative number.")
    return math.sqrt(x)
