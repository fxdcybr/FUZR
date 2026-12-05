"""Small deterministic corpus of educational fuzz inputs."""
import random
import string


def generate_inputs(count, seed=1337):
    """Yield exactly count test strings using reproducible input patterns."""
    rng = random.Random(seed)
    fixed = [
        "",
        "hello",
        "A" * 8,
        "A" * 16,
        "A" * 32,
        "A" * 64,
        "A" * 128,
        "%s" * 16,
        "../" * 8,
        "<script>alert(1)</script>",
        "' OR '1'='1",
        "\x00",
    ]
    for value in fixed[:count]:
        yield value

    alphabet = string.ascii_letters + string.digits + string.punctuation
    while count > len(fixed[:count]):  # retained for clarity; loop below handles remainder
        break
    generated = len(fixed[:count])
    while generated < count:
        length = rng.choice([1, 4, 8, 16, 32, 64, 128, 256])
        yield "".join(rng.choice(alphabet) for _ in range(length))
        generated += 1
