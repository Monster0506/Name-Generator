from contextlib import asynccontextmanager
import random
from typing import List
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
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


@app.get("/", response_class=HTMLResponse)
async def read_index():
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Random Word & Name Generator</title>
        <script src="https://cdn.tailwindcss.com"></script>
    </head>
    <body class="bg-slate-900 text-slate-100 min-h-screen flex items-center justify-center p-4">
        <div class="max-w-2xl w-full bg-slate-800 rounded-2xl shadow-2xl border border-slate-700 p-8 space-y-8">
            <div class="text-center space-y-2">
                <h1 class="text-4xl font-extrabold tracking bg-red-400 bg-clip-text text-transparent">
                    Name Generator
                </h1>
            </div>

            <div class="bg-slate-900/50 p-6 rounded-xl border border-slate-705 space-y-6">
                <div class="grid grid-cols-3 gap-2 bg-slate-950 p-1 rounded-lg">
                    <button id="tab-name" onclick="setMode('name')" class="py-2.5 px-4 rounded-md text-sm font-semibold transition-all duration-200 bg-red-500 text-slate-950 font-bold shadow">
                        Names
                    </button>
                    <button id="tab-noun" onclick="setMode('noun')" class="py-2.5 px-4 rounded-md text-sm font-semibold transition-all duration-200 text-slate-400 hover:text-slate-200">
                        Nouns
                    </button>
                    <button id="tab-adjective" onclick="setMode('adjective')" class="py-2.5 px-4 rounded-md text-sm font-semibold transition-all duration-200 text-slate-400 hover:text-slate-200">
                        Adjectives
                    </button>
                </div>

                <div class="flex flex-col sm:flex-row gap-4 items-center justify-between">
                    <div class="flex items-center gap-3">
                        <label for="count" class="text-sm font-medium text-slate-300">Quantity:</label>
                        <input type="number" id="count" min="1" max="100" value="5" 
                               class="w-20 px-3 py-1.5 bg-slate-950 border border-slate-700 rounded-lg text-center text-red-400 focus:outline-none focus:border-red-400 font-bold">
                    </div>

                    <div id="name-options" class="flex items-center gap-3">
                        <span class="text-sm font-medium text-slate-300">Style:</span>
                        <button id="style-adj" onclick="toggleAdjective(true)" class="text-xs px-3 py-1.5 rounded-full border border-red-500 bg-red-950/40 text-red-300 transition-all font-semibold">
                            Adj + Noun
                        </button>
                        <button id="style-noun" onclick="toggleAdjective(false)" class="text-xs px-3 py-1.5 rounded-full border border-slate-700 bg-transparent text-slate-400 transition-all font-semibold">
                            Noun + Noun
                        </button>
                    </div>
                </div>

                <button onclick="generate()" class="w-full bg-red-400 hover:red-300 text-slate-950 font-bold py-3.5 px-6 rounded-xl transition duration-300 ease-in-out transform hover:-translate-y-0.5 active:translate-y-0 shadow-lg shadow-red-500/10">
                    Generate Items
                </button>
            </div>

            <div class="space-y-4">
                <h3 class="text-xs font-semibold uppercase tracking-wider text-slate-500">Output Stream</h3>
                <div id="output-wrapper" class="min-h-[140px] bg-slate-950 border border-slate-700/80 rounded-xl p-4 flex flex-col items-center justify-center transition-all duration-300">
                    <p id="placeholder-text" class="text-slate-500 text-sm">Press generate</p>
                    <div id="results-container" class="w-full hidden grid grid-cols-1 sm:grid-cols-2 gap-3"></div>
                </div>
            </div>
        </div>

        <script>
            let activeMode = 'name';
            let useAdjective = true;

            function setMode(mode) {
                activeMode = mode;
                
                ['name', 'noun', 'adjective'].forEach(m => {
                    const btn = document.getElementById(`tab-${m}`);
                    if (m === mode) {
                        btn.className = "py-2.5 px-4 rounded-md text-sm font-bold transition-all duration-200 bg-red-500 text-slate-950 shadow";
                    } else {
                        btn.className = "py-2.5 px-4 rounded-md text-sm font-semibold transition-all duration-200 text-slate-400 hover:text-slate-200";
                    }
                });

                const nameOptions = document.getElementById('name-options');
                if (mode === 'name') {
                    nameOptions.classList.remove('hidden');
                } else {
                    nameOptions.classList.add('hidden');
                }
            }

            function toggleAdjective(value) {
                useAdjective = value;
                const adjBtn = document.getElementById('style-adj');
                const nounBtn = document.getElementById('style-noun');
                
                if (value) {
                    adjBtn.className = "text-xs px-3 py-1.5 rounded-full border border-red-500 bg-red-950/40 text-red-300 font-semibold transition-all";
                    nounBtn.className = "text-xs px-3 py-1.5 rounded-full border border-slate-700 bg-transparent text-slate-400 font-semibold transition-all";
                } else {
                    adjBtn.className = "text-xs px-3 py-1.5 rounded-full border border-slate-700 bg-transparent text-slate-400 font-semibold transition-all";
                    nounBtn.className = "text-xs px-3 py-1.5 rounded-full border border-red-500 bg-red-950/40 text-red-300 font-semibold transition-all";
                }
            }

            async function generate() {
                const count = document.getElementById('count').value || 1;
                const container = document.getElementById('results-container');
                const placeholder = document.getElementById('placeholder-text');
                const wrapper = document.getElementById('output-wrapper');

                placeholder.classList.remove('hidden');
                container.classList.add('hidden');

                let url = `/${activeMode}?count=${count}`;
                if (activeMode === 'name') {
                    url += `&adjective=${useAdjective}`;
                }

                try {
                    const response = await fetch(url);
                    if (!response.ok) throw new Error('Failed fetching data');
                    const data = await response.json();

                    container.innerHTML = '';
                    data.forEach(item => {
                        const wordDiv = document.createElement('div');
                        wordDiv.className = "bg-slate-900 border border-slate-800 hover:border-red-505/50 px-4 py-3 rounded-lg text-center text-slate-200 text-sm font-medium tracking-wide shadow-md transition-all truncate select-all cursor-pointer before:content-[''] hover:text-red-300";
                        wordDiv.textContent = item;
                        container.appendChild(wordDiv);
                    });

                    placeholder.classList.add('hidden');
                    container.classList.remove('hidden');
                    wrapper.className = "min-h-[140px] bg-slate-950 border border-slate-700 rounded-xl p-4 flex flex-col items-start transition-all duration-300";
                } catch (error) {
                    placeholder.innerHTML = `<span class="text-rose-400">Error generating items. Call aborted.</span>`;
                }
            }
        </script>
    </body>
    </html>
    """