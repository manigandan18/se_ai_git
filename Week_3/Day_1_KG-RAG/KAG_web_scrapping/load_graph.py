import json
import os
from dotenv import load_dotenv
from neo4j import GraphDatabase

# ---------- Connect to Neo4j (same as before) ----------
load_dotenv()
driver = GraphDatabase.driver(
    os.getenv("NEO4J_URI"),
    auth=(os.getenv("NEO4J_USERNAME"), os.getenv("NEO4J_PASSWORD")),
)
driver.verify_connectivity()
print("Connected to Neo4j")


# ---------- NEW: remove extra spaces and line breaks ----------
def clean(text):
    words = text.split()             # "Pest  Management" -> ["Pest", "Management"]
    return " ".join(words)           # -> "Pest Management"


# ---------- Read our file (same as before) ----------
with open("schemes.json", encoding="utf-8") as file:
    all_schemes = json.load(file)

# ---------- The Cypher query ----------
query = """
MERGE (s:Scheme {name: $name})
SET s.funding = $funding,
    s.how_to_apply = $how_to_apply,
    s.description = $description,
    s.url = $url
MERGE (b:Beneficiary {name: $beneficiary})
MERGE (t:Benefit {name: $benefit})
MERGE (s)-[:FOR]->(b)
MERGE (s)-[:GIVES]->(t)
"""

# ---------- NEW: run the query once for every scheme ----------
for scheme in all_schemes:
    driver.execute_query(
        query,
        name=clean(scheme["Scheme Title/Name"]),
        beneficiary=clean(scheme["Beneficiaries"]),
        benefit=clean(scheme["Types of Benefits"]),
        description=clean(scheme["Description"]),
        funding=clean(scheme.get("Funding Pattern", "Not given")),
        how_to_apply=clean(scheme.get("How To avail", "Not given")),
        url=scheme["url"],
        database_=os.getenv("NEO4J_DATABASE"),
    )
    print("Added:", clean(scheme["Scheme Title/Name"]))

print("Done:", len(all_schemes), "schemes")
driver.close()