# Name Generator

I like making project names from a noun generator, so I might as well have my own noun generator.

Nouns are sourced from [creikey/top-1000-nouns.txt](https://gist.githubusercontent.com/creikey/42d23d1eec6d764e8a1d9fe7e56915c6/raw/b07de0068850166378bc3b008f9b655ef169d354/top-1000-nouns.txt)

Adjectives are sourced from [hugsy/english-adjectives.txt](https://gist.githubusercontent.com/hugsy/8910dc78d208e40de42deb29e62df913/raw/eec99c5597a73f6a9240cab26965a8609fa0f6ea/english-adjectives.txt)

3 `GET` endpoints:
- `/noun?count=1`: returns `count` nouns.
- `/adjective?count=1`: returns `count` adjectives.
- `/noun?count=1?adjective?=0`: returns `count` "names" which are either 2 nouns, or, if adjective is truthy, an adjective followed by a noun.

- Also serves HTML at `/` with a nice interface to perform the above calls.
