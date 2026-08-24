"""Statistical helper functions."""

from typing import List


def mean(numbers: List[float]) -> float:
    """Calculates the arithmetic mean of a list of numbers."""
    if not numbers:
        raise ValueError("Cannot compute mean of an empty list.")
    return sum(numbers) / len(numbers)


def median(numbers: List[float]) -> float:
    """Calculates the median of a list of numbers."""
    if not numbers:
        raise ValueError("Cannot compute median of an empty list.")
    sorted_nums = sorted(numbers)
    n = len(sorted_nums)
    mid = n // 2
    if n % 2 == 1:
        return float(sorted_nums[mid])
    return (sorted_nums[mid - 1] + sorted_nums[mid]) / 2.0


def variance(numbers: List[float]) -> float:
    """Calculates sample variance (untested in sample JSON to demo coverage/untested view)."""
    if len(numbers) < 2:
        raise ValueError("Variance requires at least two data points.")
    m = mean(numbers)
    return sum((x - m) ** 2 for x in numbers) / (len(numbers) - 1)
