import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from neo4j import GraphDatabase, RoutingControl

# ---------- Connect to Neo4j and OpenAI ----------
load_dotenv()

driver = GraphDatabase.driver(
    os.getenv("NEO4J_URI"),
    auth=(os.getenv("NEO4J_USERNAME"), os.getenv("NEO4J_PASSWORD")),
)

llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0,                         # 0 = steady, not creative
    api_key=os.getenv("open_ai_api_key"),
)

# ---------- Tell the AI what our graph looks like ----------
prompt = """
You write Cypher queries for a Neo4j graph of Tamil Nadu government schemes.

Nodes:
(s:Scheme) has name, funding, how_to_apply, description, url
(b:Beneficiary) has name. Values: "Farmers", "Manufacturers"
(t:Benefit) has name. Values: "Subsidy", "Grants", "Incentives"

Relationships (both arrows start from the Scheme):
(s)-[:FOR]->(b)
(s)-[:GIVES]->(t)

Rules:
- Reply with the Cypher query only, with no explanation.
- Only read data. Never create, change or delete anything.
- If the question asks about any scheme, subsidy, grant, incentive, training or
  help, ALWAYS write a query, even if you do not know whether the topic exists.
- Reply NOT_RELEVANT only when the question has nothing to do with schemes.
- For a topic search, use the main word from the question, in lowercase and
  singular (without the final "s").

Examples:

Question: Which schemes give manufacturers an incentive?
MATCH (s:Scheme)-[:FOR]->(b:Beneficiary {name: "Manufacturers"})
MATCH (s)-[:GIVES]->(t:Benefit {name: "Incentives"})
RETURN s.name, s.funding, s.how_to_apply, s.url

Question: How many schemes are for farmers?
MATCH (s:Scheme)-[:FOR]->(b:Beneficiary {name: "Farmers"})
RETURN count(s) AS total

Question: Do you have a scheme for tractors?
MATCH (s:Scheme)
WHERE toLower(s.name) CONTAINS "tractor" OR toLower(s.description) CONTAINS "tractor"
RETURN s.name, s.funding, s.how_to_apply, s.url

Question: What is the weather today?
NOT_RELEVANT

Now answer this one.
Question: """

# ---------- Part 1: question -> Cypher ----------
question = input("Ask a question: ")

reply = llm.invoke(prompt + question)
cypher = reply.content
cypher = cypher.replace("```cypher", "").replace("```", "").strip()

print("\nCypher written by the AI:")
print(cypher)

# ---------- If the question is not about schemes, stop here ----------
if "NOT_RELEVANT" in cypher:
    print("\nSorry, I can only answer questions about these schemes.")
    driver.close()
    exit()
# ---------- Part 2: Cypher -> rows from the graph ----------
result = driver.execute_query(
    cypher,
    database_=os.getenv("NEO4J_DATABASE"),
    routing_=RoutingControl.READ,          # read only, so nothing can be changed
)
driver.close()

rows = []                                  # collect all rows in one list
for record in result.records:
    rows.append(record.data())

print("\nRows found:", len(rows))

# ---------- If nothing was found, stop here ----------
if len(rows) == 0:
    print("\nI could not find this in the scheme list.")
    exit()

# ---------- Part 3: rows -> answer (new) ----------
answer_prompt = f"""
Answer the question using ONLY the data below.
- Use simple English and keep it short.
- If the data has schemes, list every one with its name, funding and url.
- If the data has only a number, answer in one sentence.
- Do not add anything that is not in the data.

Question: {question}

Data: {rows}
"""

print("\nAnswer:")
for piece in llm.stream(answer_prompt):    # the answer arrives in small pieces
    print(piece.content, end="", flush=True)
print()