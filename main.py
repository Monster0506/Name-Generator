import requests
import random
from fastapi import FastAPI, Request


app = FastAPI()

NOUN_LIST = "https://gist.githubusercontent.com/creikey/42d23d1eec6d764e8a1d9fe7e56915c6/raw/b07de0068850166378bc3b008f9b655ef169d354/top-1000-nouns.txt"

ADJECTIVE_LIST = "https://gist.githubusercontent.com/hugsy/8910dc78d208e40de42deb29e62df913/raw/eec99c5597a73f6a9240cab26965a8609fa0f6ea/english-adjectives.txt"

def fetch_words(url):
    words = requests.get(url, timeout=30).text.splitlines()
    words = [w.strip() for w in words if w.strip().isalpha()]
    return words

NOUNS = False
ADJECTIVES = False


@app.get("/noun")
def fetch_noun(count: int = 1):
    global NOUNS
    if not NOUNS:
        NOUNS = fetch_words(NOUN_LIST)
    return random.choices(NOUNS, k=count)

@app.get("/adjective")
def fetch_adjective(count: int = 1):
    global ADJECTIVES
    if not ADJECTIVES:
        ADJECTIVES= fetch_words(ADJECTIVE_LIST)
    return random.choices(ADJECTIVES, k=count)
        

@app.get("/name")
def name(count: int = 1, adjective: bool=False):
    res = []
    for _ in range(count):
        w1 = fetch_adjective() if adjective else fetch_noun()
        w2 = fetch_noun()
        res.append(f"{w1[0]} {w2[0]}")
    return res
        
    
    


def main():
    print("Hello from names!")


if __name__ == "__main__":
    main()
