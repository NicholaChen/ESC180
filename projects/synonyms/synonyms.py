'''Semantic Similarity: starter code

Author: Michael Guerzhoy. Last modified: Nov. 20, 2023.
'''

import math


def norm(vec):
    '''Return the norm of a vector stored as a dictionary, as
    described in the handout for Project 3.
    '''

    sum_of_squares = 0.0
    for x in vec:
        sum_of_squares += vec[x] * vec[x]

    return math.sqrt(sum_of_squares)

def cosine_similarity(vec1, vec2):
    dot_product = 0

    for i in vec1:
        if i in vec2:
            dot_product += vec1[i] * vec2[i]
    
    return dot_product / (norm(vec1) * norm(vec2))

def build_semantic_descriptors(sentences):
    d = {}

    for sentence in sentences:
        s = {}

        for i in range(len(sentence)):
            if sentence[i] not in d:
                d[sentence[i]] = {}

            for j in range(i+1,len(sentence)):
                if sentence[i] != sentence[j]:
                    if sentence[i] not in s:
                        s[sentence[i]] = {}
                    if sentence[j] not in s:
                        s[sentence[j]] = {}
                    s[sentence[i]][sentence[j]] = 1
                    s[sentence[j]][sentence[i]] = 1
        
        for key, value in s.items():
            if key in d:
                for v in value:
                    if v in d[key]:
                        d[key][v] += value[v]
                    else:
                        d[key][v] = value[v]
    
    return d

def build_semantic_descriptors_from_files(filenames):
    sentences = []
    for f in filenames:
        file = open(f, "r", encoding="latin1")
        content = file.read()
        content = content.strip()
        content = content.lower()
        content = content.replace('\n',' ')
        content = content.replace('\r',' ')
        content = content.replace('â\x80\x94', ' ')   # em dash
        content = content.replace('â\x80\x9c', ' ')   # opening double quote
        content = content.replace('â\x80\x9d', ' ')   # closing double quote
        content = content.replace('â\x80\x98', "'")   # opening single quote
        content = content.replace('â\x80\x99', "'")    # apostrophe
        content = content.replace('ï»¿', ' ')  

        content = content.replace('!', '\n').replace('?', '\n').replace('.', '\n')

        lines = content.split("\n")

        for l in lines:
            for ch in ['"', '(', ')', '[', ']', '*', '_', '/', ':', '\\', ';', ',', '-']:
                l = l.replace(ch, ' ')
            words = l.split()
            w = []
            for i in words:
                i = i.strip().strip("'")
                if i != "":
                    w.append(i)
            if w != []:
                sentences.append(w)
        file.close()
    
    return build_semantic_descriptors(sentences)

def most_similar_word(word, choices, semantic_descriptors, similarity_fn):
    max_similarity = float('-inf')
    max_similarity_word = choices[0]

    for c in choices:
        if word in semantic_descriptors and c in semantic_descriptors and semantic_descriptors[word] and semantic_descriptors[c]:
            s = similarity_fn(semantic_descriptors[word], semantic_descriptors[c])
        else:
            s = -1
        
        if s > max_similarity:
            max_similarity = s
            max_similarity_word = c

    return max_similarity_word

def run_similarity_test(filename, semantic_descriptors, similarity_fn):
    total = 0
    correct = 0


    file = open(filename, "r", encoding="latin1")
    for line in file:
        line = line.strip()
        
        if line == "": # skip blank lines, e.g. at the end of the file
            continue

        options = line.split()

        if most_similar_word(options[0], options[2:], semantic_descriptors, similarity_fn) == options[1]:
            correct += 1

        total += 1
    file.close()

    return correct / total * 100


if __name__ == "__main__":
    sem_descriptors = build_semantic_descriptors_from_files(["wp.txt",
                                                             "sw.txt"])
    res = run_similarity_test("test.txt", sem_descriptors, cosine_similarity)
    print(res, "of the guesses were correct")
