import math

def cosine_similarity(u, v):
    dot_product = 0

    for k in u:
        if k in v:
            dot_product += u[k] * v[k]
    
    magnitude_u = 0
    magnitude_v = 0

    for value in u.values():
        magnitude_u += value ** 2
    
    for value in v.values():
        magnitude_v += value ** 2

    magnitude_u = math.sqrt(magnitude_u)
    magnitude_v = math.sqrt(magnitude_v)

    return dot_product / (magnitude_u * magnitude_v)