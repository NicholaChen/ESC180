def even_numbers(a,b):
    if a % 2 == 0:
        return list(range(a, b+1, 2))
    else:
        return list(range(a+1, b+1, 2))