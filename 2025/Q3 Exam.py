def invert_skills(elf_skills):
    inverse = {}

    for k, v in elf_skills.items():
        for i in v:
            if i in inverse:
                if k not in inverse[i]:
                    inverse[i].append(k)
            else:
                inverse[i] = [k]
    
    return inverse