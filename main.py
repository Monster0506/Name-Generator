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
    <body class="bg-[#0b0f19] text-slate-250 min-h-screen flex items-center justify-center p-12">
        <div class="max-w-4xl w-full space-y-16 py-12">
            
            <div class="text-center">
                <h1 class="text-4xl font-light tracking-tight text-white sm:text-5xl">Word Generator</h1>
            </div>

            <div class="space-y-12">
                <div class="flex gap-12 border-b border-slate-900 pb-4 justify-center">
                    <button id="tab-name" class="tab-btn text-lg font-medium transition-all pb-4 border-b-2 border-red-500 text-white">
                        Names
                    </button>
                    <button id="tab-noun" class="tab-btn text-lg font-medium transition-all pb-4 border-b-2 border-transparent text-slate-500 hover:text-slate-300">
                        Nouns
                    </button>
                    <button id="tab-adjective" class="tab-btn text-lg font-medium transition-all pb-4 border-b-2 border-transparent text-slate-500 hover:text-slate-300">
                        Adjectives
                    </button>
                </div>

                <div class="flex flex-col sm:flex-row gap-12 items-center justify-between px-4">
                    <div class="flex items-center gap-6">
                        <label for="count" class="text-lg text-slate-400">Quantity</label>
                        <input type="number" id="count" min="1" max="100" value="6" 
                               class="w-24 bg-transparent border-b-2 border-slate-800 focus:border-red-500 text-2xl py-2 text-slate-100 focus:outline-none transition-colors text-center font-medium">
                    </div>

                    <div id="name-options" class="flex items-center gap-4">
                        <span class="text-lg text-slate-400 mr-2">Style</span>
                        <button id="style-adj" class="text-base px-6 py-3 rounded-lg bg-slate-900 text-slate-200 hover:text-white transition-colors">
                            Adj + Noun
                        </button>
                        <button id="style-noun" class="text-base px-6 py-3 rounded-lg text-slate-500 hover:text-slate-300 transition-colors">
                            Noun + Noun
                        </button>
                    </div>
                </div>

                <button id="btn-generate" class="w-full bg-red-600 hover:bg-red-500 text-white font-medium text-lg py-5 rounded-2xl transition duration-200 shadow-lg shadow-red-950/20">
                    Generate
                </button>
            </div>

            <div class="space-y-6 pt-6">
                <span class="text-sm font-bold uppercase tracking-widest text-slate-600 block text-center sm:text-left">Results</span>
                
                <div id="output-wrapper" class="py-4">
                    <p id="placeholder-text" class="text-slate-600 text-lg hidden">No items generated yet.</p>
                    
                    <div id="results-container" class="flex flex-wrap gap-x-12 gap-y-8 justify-center sm:justify-start">
                    </div>
                </div>
            </div>
        </div>

        <script>
            let activeMode = 'name';
            let useAdjective = true;

            const tabs = ['name', 'noun', 'adjective'];
            const nameOptionsContainer = document.getElementById('name-options');
            const placeholder = document.getElementById('placeholder-text');
            const container = document.getElementById('results-container');
            const countInput = document.getElementById('count');
            const styleAdjBtn = document.getElementById('style-adj');
            const styleNounBtn = document.getElementById('style-noun');
            const generateBtn = document.getElementById('btn-generate');

            tabs.forEach(mode => {
                document.getElementById(`tab-${mode}`).addEventListener('click', () => setMode(mode));
            });

            styleAdjBtn.addEventListener('click', () => toggleAdjective(true));
            styleNounBtn.addEventListener('click', () => toggleAdjective(false));
            generateBtn.addEventListener('click', generate);

            function setMode(mode) {
                activeMode = mode;
                
                tabs.forEach(m => {
                    const btn = document.getElementById(`tab-${m}`);
                    if (m === mode) {
                        btn.className = "tab-btn text-lg font-medium transition-all pb-4 border-b-2 border-red-500 text-white";
                    } else {
                        btn.className = "tab-btn text-lg font-medium transition-all pb-4 border-b-2 border-transparent text-slate-500 hover:text-slate-300";
                    }
                });

                if (mode === 'name') {
                    nameOptionsContainer.classList.remove('invisible');
                } else {
                    nameOptionsContainer.classList.add('invisible');
                }
            }

            function toggleAdjective(value) {
                useAdjective = value;
                
                if (value) {
                    styleAdjBtn.className = "text-base px-6 py-3 rounded-lg bg-slate-900 text-slate-200 hover:text-white transition-colors";
                    styleNounBtn.className = "text-base px-6 py-3 rounded-lg text-slate-500 hover:text-slate-300 transition-colors";
                } else {
                    styleAdjBtn.className = "text-base px-6 py-3 rounded-lg text-slate-500 hover:text-slate-300 transition-colors";
                    styleNounBtn.className = "text-base px-6 py-3 rounded-lg bg-slate-900 text-slate-200 hover:text-white transition-colors";
                }
            }

            async function generate() {
                const count = countInput.value || 1;

                placeholder.innerHTML = '<span class="text-slate-600 text-lg animate-pulse">Running query...</span>';
                placeholder.classList.remove('hidden');
                container.classList.add('hidden');

                let url = `/${activeMode}?count=${count}`;
                if (activeMode === 'name') {
                    url += `&adjective=${useAdjective}`;
                }

                try {
                    const response = await fetch(url);
                    if (!response.ok) throw new Error();
                    const data = await response.json();

                    container.innerHTML = '';
                    data.forEach(item => {
                        const wordDiv = document.createElement('span');
                        wordDiv.className = "text-slate-200 hover:text-red-400 text-xl sm:text-2xl font-light tracking-wide transition-colors cursor-pointer select-all";
                        wordDiv.textContent = item;
                        container.appendChild(wordDiv);
                    });

                    placeholder.classList.add('hidden');
                    container.classList.remove('hidden');
                } catch (error) {
                    placeholder.innerHTML = `<span class="text-rose-500 text-lg">Failed to fetch server responses.</span>`;
                }
            }
        </script>
    </body>
    </html>
    """