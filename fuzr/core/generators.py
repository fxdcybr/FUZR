import random
import string


def generate_inputs(count=100, seed=42):
    """Generate a reproducible collection of fuzzing inputs."""
    if count < 1:
        raise ValueError("Count must be at least 1.")

    fixed_inputs = [
        "",
        "test",
        "admin",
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
        "%s%s%s",
        "%x%x%x",
        "../../../../etc/passwd",
        "<script>alert(1)</script>",
        "' OR '1'='1",
        "NULL",
        "\x00",
        " " * 32,
        "あ" * 32,
    ]

    inputs = fixed_inputs[:count]
    rng = random.Random(seed)

    while len(inputs) < count:
        length = rng.randint(1, 1024)
        alphabet = string.ascii_letters + string.digits + string.punctuation
        inputs.append("".join(rng.choice(alphabet) for _ in range(length)))

    return inputs