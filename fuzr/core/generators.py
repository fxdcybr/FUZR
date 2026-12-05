
import random
import string


def generate_inputs(count: int, seed: int = 42) -> list[str]:
    if count < 1:
        raise ValueError("count must be greater than zero")

    fixed_corpus = [
        "",
        "test",
        "admin",
        "TRIGGER_HTTP_500",
        "A",
        "A" * 15,
        "A" * 16,
        "A" * 17,
        "A" * 32,
        "A" * 64,
        "A" * 128,
        "A" * 256,
        "A" * 512,
        "A" * 1024,
        "%s%s%s%s",
        "%x" * 20,
        "../" * 10,
        "<script>alert(1)</script>",
        "' OR '1'='1",
        "\x00",
        " " * 100,
        "こんにちは",
        "TRIGGER_CRASH",
    ]

    rng = random.Random(seed)
    random_inputs = []

    characters = string.ascii_letters + string.digits + string.punctuation

    while len(fixed_corpus) + len(random_inputs) < count:
        length = rng.randint(1, 1024)
        random_inputs.append(
            "".join(rng.choice(characters) for _ in range(length))
        )

    return (fixed_corpus + random_inputs)[:count]
