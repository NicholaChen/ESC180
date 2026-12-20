def favourite_candy(faves):
    inverted = {}
    for k, v in faves.items():
        if v in inverted:
            inverted[v].append(k)
        else:
            inverted[v] = [k]
    
    most_popular = []

    for v in inverted.values():
        if len(v) > len(most_popular):
            most_popular = v
    
    return most_popular