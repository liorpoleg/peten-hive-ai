"""Reference solution for the AI Demo - FizzBuzz exercise."""


def fizzbuzz_word(number: int) -> str:
    """Return the FizzBuzz word for one number."""
    if number % 15 == 0:
        return "FizzBuzz"
    if number % 3 == 0:
        return "Fizz"
    if number % 5 == 0:
        return "Buzz"
    return str(number)


def fizzbuzz(n: int) -> list[str]:
    """Return the FizzBuzz sequence for 1..n."""
    return [fizzbuzz_word(number) for number in range(1, n + 1)]


def test_fizzbuzz() -> None:
    assert fizzbuzz(5) == ["1", "2", "Fizz", "4", "Buzz"]
    assert fizzbuzz(15)[-1] == "FizzBuzz"
    assert fizzbuzz(0) == []


if __name__ == "__main__":
    test_fizzbuzz()
    print(fizzbuzz(15))
