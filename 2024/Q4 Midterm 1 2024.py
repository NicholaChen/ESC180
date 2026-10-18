def not_halloween(L):
    count = 0
    for i in L:
        if i != "pumpkin" and i != "ghost" and i != "candy":
            count += 1
    
    return count