def favourite_candy(faves, c):
    count = 0
    for v in faves.values():
        if v == c:
            count += 1
    
    return count