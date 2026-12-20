def find_lonely_sock(socks):
    unpaired = []

    for i in socks:
        if i in unpaired:
            unpaired.remove(i)
        else:
            unpaired.append(i)
    
    return unpaired[0]

print(find_lonely_sock(["red", "blue", "blue", "green", "red"]))