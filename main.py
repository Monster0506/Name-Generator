from contextlib import asynccontextmanager
import random
from typing import List
from fastapi import FastAPI, HTTPException, Query
import httpx

NOUN_LIST_URL = "https://gist.githubusercontent.com/creikey/42d23d1eec6d764e8a1d9fe7e56915c6/raw/b07de0068850166378bc3b008f9b655ef169d354/top-1000-nouns.txt"
ADJECTIVE_LIST_URL = "https://gist.githubusercontent.com/hugsy/8910dc78d208e40de42deb29e62df913/raw/eec99c5597a73f6a9240cab26965a8609fa0f6ea/english-adjectives.txt"

WORDS_DB = {"nouns": [], "adjectives": []}


async def fetch_words(client: httpx.AsyncClient, url: str) -> List[str]:
    """Asynchronously fetches and cleans words from a remote text file."""
    try:
        response = await client.get(url, timeout=10.0)
        response.raise_for_status()
        words = [
            w.strip()
            for w in response.text.splitlines()
            if w.strip().isalpha()
        ]
        if not words:
            raise ValueError("No valid words found in remote source")
        return words
    except Exception as e:
        raise RuntimeError(f"Failed to fetch words from {url}: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handles startup logic to fetch lists before accepting requests."""
    async with httpx.AsyncClient() as client:
        try:
            print("Pre-fetching noun and adjective lists...")
            nouns = await fetch_words(client, NOUN_LIST_URL)
            adjectives = await fetch_words(client, ADJECTIVE_LIST_URL)

            WORDS_DB["nouns"] = nouns
            WORDS_DB["adjectives"] = adjectives
            print("Successfully loaded word databases.")
        except Exception as e:
            raise SystemExit(f"Startup failed: {e}")
    yield
    WORDS_DB["nouns"].clear()
    WORDS_DB["adjectives"].clear()


app = FastAPI(lifespan=lifespan)


@app.get("/noun", response_model=List[str])
def get_noun(count: int = Query(default=1, ge=1, le=1000)):
    if not WORDS_DB["nouns"]:
        raise HTTPException(
            status_code=503, detail="Word database not initialized"
        )
    return random.choices(WORDS_DB["nouns"], k=count)


@app.get("/adjective", response_model=List[str])
def get_adjective(count: int = Query(default=1, ge=1, le=1000)):
    if not WORDS_DB["adjectives"]:
        raise HTTPException(
            status_code=503, detail="Word database not initialized"
        )
    return random.choices(WORDS_DB["adjectives"], k=count)


@app.get("/name", response_model=List[str])
def get_name(
    count: int = Query(default=1, ge=1, le=1000), adjective: bool = False
):
    if not WORDS_DB["nouns"] or not WORDS_DB["adjectives"]:
        raise HTTPException(
            status_code=503, detail="Word database not initialized"
        )

    words_1 = random.choices(
        WORDS_DB["adjectives" if adjective else "nouns"], k=count
    )
    words_2 = random.choices(WORDS_DB["nouns"], k=count)

    return [f"{w1} {w2}" for w1, w2 in zip(words_1, words_2)]