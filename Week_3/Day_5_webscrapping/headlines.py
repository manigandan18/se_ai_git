# headlines.py - print the top 5 headlines from BBC News
# Week 3 Day 5 assignment: requests + BeautifulSoup

import requests                 # downloads web pages
from bs4 import BeautifulSoup   # reads the HTML of a page

# Step 1: download the page
url = "https://www.bbc.com/news"
headers = {"User-Agent": "Mozilla/5.0"}   # pretend to be a browser

try:
    page = requests.get(url, headers=headers, timeout=10)   # wait 10 seconds at most
    page.raise_for_status()     # raise an error for a bad status, such as 404 or 500
except requests.RequestException as error:
    print("Could not get the page:", error)
    raise SystemExit            # stop the program here

# Step 2: turn the HTML text into something we can search
soup = BeautifulSoup(page.content, "html.parser")

# Step 3: find the headline tags
# In the browser: right-click a headline > Inspect. You will see:
#   <h2 data-testid="card-headline">Headline text</h2>
tags = soup.find_all("h2", attrs={"data-testid": "card-headline"})

# Step 4: collect the text of the first 5 different headlines
headlines = []                  # start with an empty list

for tag in tags:
    text = tag.get_text().strip()   # text inside the tag, without extra spaces

    if text not in headlines:       # the same story can appear twice
        headlines.append(text)

    if len(headlines) == 5:         # we have 5, so stop the loop
        break

# Step 5: print them with numbers 1, 2, 3...
if not headlines:                   # the list is still empty
    print("No headlines found. BBC may have changed its page.")

for number, headline in enumerate(headlines, 1):
    print(f"{number}. {headline}")
