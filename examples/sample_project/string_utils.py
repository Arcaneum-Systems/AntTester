"""String utility functions."""


def reverse_string(text: str) -> str:
    """Reverses the given string."""
    return text[::-1]


def truncate(text: str, max_len: int = 10, suffix: str = "...") -> str:
    """Truncates text to max_len if needed and appends suffix."""
    if len(text) <= max_len:
        return text
    return text[:max_len] + suffix


def count_vowels(text: str) -> int:
    """Counts the number of vowels (a, e, i, o, u) in text (case-insensitive)."""
    vowels = set("aeiouAEIOU")
    return sum(1 for char in text if char in vowels)


def is_palindrome(text: str) -> bool:
    """Checks if a string is a palindrome ignoring spaces and case."""
    cleaned = "".join(c.lower() for c in text if c.isalnum())
    return cleaned == cleaned[::-1]
