def zeroes(x):
    if x >= 1:
        return 0
    
    n = 0
    while x * (10 ** n) < 1:
        n += 1

    return n - 1