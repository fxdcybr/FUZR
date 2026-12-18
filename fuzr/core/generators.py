
import random
import string


FIXED_PAYLOADS = [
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
    "%s%s%s%s",
    "%x" * 20,
    "../" * 10,
    "<script>alert(1)</script>",
    "' OR '1'='1",
    "\x00",
    " " * 100,
    "こんにちは",
    "🙂" * 20,
]


def generate_inputs(count: int, seed: int = 42, max_length: int = 1024) -> list[str]:
    if not isinstance(count, int) or not 1 <= count <= 5000:
        raise ValueError("count must be between 1 and 5000.")
    if not isinstance(max_length, int) or not 1 <= max_length <= 4096:
        raise ValueError("max_length must be between 1 and 4096.")
    if not isinstance(seed, int) or seed < 0:
        raise ValueError("seed must be a non-negative integer.")

    fixed = [payload[:max_length] for payload in FIXED_PAYLOADS]
    payloads = fixed[:count]
    rng = random.Random(seed)
    alphabet = string.ascii_letters + string.digits + string.punctuation

    while len(payloads) < count:
        length = rng.randint(1, max_length)
        payloads.append("".join(rng.choice(alphabet) for _ in range(length)))

    return payloads
