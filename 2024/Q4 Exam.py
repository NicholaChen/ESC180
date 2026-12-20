import random
import math

inside = 0
n = 0

while n == 0 or abs(4 * inside / n - math.pi) >= 0.01:
    x = random.random()
    y = random.random()

    if x**2 + y**2 <= 1:
        inside += 1
    
    n += 1

print(n)