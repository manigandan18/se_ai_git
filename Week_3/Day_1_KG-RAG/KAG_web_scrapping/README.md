# KAG_web_scrapping

A question-answering bot for **Tamil Nadu government schemes**, built with a
**knowledge graph** (KG RAG). It scrapes 53 schemes from the
[tn.gov.in scheme list](https://www.tn.gov.in/scheme_list.php?dep_id=Mg==),
stores them in Neo4j and answers questions in plain English.

Social Eagle Gen AI course, Week 3 Day 1 assignment.

## How it works

```mermaid
flowchart TD
    A[tn.gov.in scheme pages] -->|scrape_schemes.py| B[schemes.json]
    B -->|load_graph.py| C[(Neo4j graph)]
    Q[Your question] --> D[gpt-4o-mini writes a Cypher query]
    D -->|not about schemes| X[Polite refusal]
    D --> C
    C -->|matching rows| E[gpt-4o-mini writes the answer]
    E --> F[Answer streamed in the terminal]
```

| Letter | Meaning | Who does it |
|---|---|---|
| R | Retrieval | Neo4j finds the matching schemes |
| A | Augmented | The rows are added to the prompt |
| G | Generation | gpt-4o-mini writes the answer from those rows only |

## The graph

```
(Scheme)-[:FOR]->(Beneficiary)     Farmers, Manufacturers
(Scheme)-[:GIVES]->(Benefit)       Subsidy, Grants, Incentives
```

Each `Scheme` node also stores `name`, `funding`, `how_to_apply`,
`description` and `url`. In total there are 58 nodes and 106 relationships.

**Why a graph?** Normal RAG sends only the few closest text chunks to the AI, so
it can miss items when a question needs a full list or a count. Here, Neo4j
checks every scheme.

## Files

| File | What it does |
|---|---|
| `scrape_schemes.py` | Reads the list page and all 53 scheme pages, saves `schemes.json` |
| `schemes.json` | The scraped data, so you can skip the scraping step |
| `load_graph.py` | Loads the schemes into Neo4j |
| `ask_graph.py` | Takes a question, queries the graph and streams the answer |
| `requirements.txt` | Python packages |
| `.env.example` | The settings you need to fill in |

## Setup

You need Python 3.12, an OpenAI API key and a Neo4j database (for example, Neo4j Aura).

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Then open `.env` and fill in your values.

## Run

Run these from inside this folder:

```bash
python3.12 scrape_schemes.py   # optional: schemes.json is already included
python3.12 load_graph.py       # run once to fill the graph
python3.12 ask_graph.py        # ask one question
```

## Questions to try

| Question | Expected result |
|---|---|
| Which schemes give farmers a grant? | 9 schemes |
| How many schemes are for manufacturers? | 18 |
| Is there any scheme for generators? | Includes Generator subsidy |
| Who is the chief minister of Tamil Nadu? | Refuses, because it is not about schemes |

## See the graph in Neo4j

Run this in the Neo4j Query tab and choose the Graph view:

```cypher
MATCH (s:Scheme)-[r]->(n)
RETURN s, r, n
```

## Problems I found and fixed

| Problem | Cause | Fix |
|---|---|---|
| An off-topic question returned 19 seed schemes | The AI copied the sample word "seed" from my prompt | Added a `NOT_RELEVANT` reply for off-topic questions |
| "Which schemes give farmers a grant?" returned 0 rows | The AI started the `GIVES` arrow from the farmer, not the scheme | Added example questions with correct Cypher (few-shot prompting) |
| "Any scheme for generators?" was refused | The off-topic rule was too strict | Told the AI to always search when a question asks about schemes |

**Lesson learned:** 0 rows does not always mean there is no data. The query can
be wrong, so the app prints the Cypher it used.

## Limits

- The data is a copy taken on 24 December 2026. Check the official page before applying.
- Districts and SC/ST or women's shares are only inside the description text, not separate nodes.
- The AI writes the Cypher, so an unusual question can still produce a wrong query.
- The query runs in read-only mode, so a question cannot change the graph.
