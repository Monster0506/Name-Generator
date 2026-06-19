# Name Generator

I like making project names from a noun generator, so I might as well have my own name generator.

Nouns are sourced from [desiquintans.com](https://www.desiquintans.com/downloads/nounlist/nounlist.txt)

Adjectives are sourced from [hugsy/english-adjectives.txt](https://gist.githubusercontent.com/hugsy/8910dc78d208e40de42deb29e62df913/raw/eec99c5597a73f6a9240cab26965a8609fa0f6ea/english-adjectives.txt)

3 `GET` endpoints:
- `/noun?count=1`: returns `count` nouns.
- `/adjective?count=1`: returns `count` adjectives.
- `/noun?count=1?adjective?=0`: returns `count` "names" which are either 2 nouns, or, if adjective is truthy, an adjective followed by a noun.

- Also serves HTML at `/` with a nice interface to perform the above calls.
