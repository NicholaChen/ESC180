def devowel(s):
    if len(s) == 0:
        return ""
    
    if s[0] in ["a", "e", "i", "o", "u", "A", "E", "I", "O", "U"]:
        return devowel(s[1:])
    else:
        return s[0] + devowel(s[1:])