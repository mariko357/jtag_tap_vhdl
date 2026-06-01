import random
from cocotb.types import Range, LogicArray

rng = random.Random(1337)

def randint(range : Range) -> int:
    width = range.left - range.right + 1
    max = (1 << width) - 1
    min = (1 << (width - 1)) if width > 1 else 0
    return rng.randint(min, max)

def randLogicArray(range : Range) -> LogicArray:
    i = randint(range)
    return LogicArray(i, range)