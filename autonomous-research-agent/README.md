Markdown

# Autonomous Research Agent

An autonomous AI agent that collects information from external sources, analyzes it, and generates structured, actionable summaries with minimal human supervision.

## Features

- **Autonomous Source Selection**: The LLM autonomously determines the best external sources to query based on the user's topic
- **Parallel Information Gathering**: Searches multiple sources concurrently using async operations
- **Intelligent Deduplication**: Removes duplicate and irrelevant content using semantic similarity
- **Structured Summaries**: Generates well-organized summaries with key points, findings, references, and actionable insights
- **Export Options**: Export summaries as Markdown or PDF
- **Search Memory**: Stores previous searches for future reference and context
- **Interactive CLI**: Simple command-line interface for queries

## Architecture
User Query
│
▼
┌──────────────────┐
│ Source Selector │ ← LLM decides which sources to search
│ (LLM-driven) │
└────────┬─────────┘
│
▼
┌──────────────────┐
│ Parallel Search │ ← Concurrent searches across selected sources
│ & Scraping │
└────────┬─────────┘
│
▼
┌──────────────────┐
│ Analyzer │ ← Deduplication, relevance filtering, extraction
│ (LLM-driven) │
└────────┬─────────┘
│
▼
┌──────────────────┐
│ Summarizer │ ← Structured summary generation
│ (LLM-driven) │
└────────┬─────────┘
│
▼
Structured Output (Markdown/PDF)

text


## Prerequisites

- Python 3.9+
- OpenAI API key (GPT-4o or GPT-3.5-turbo)

## Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd autonomous-research-agent

2. **Create a virtual environment**:

Bash

python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

3. **Install dependencies**:

Bash

pip install -r requirements.txt

4. **Configure environment variables**:

Bash

cp .env.example .env
Edit .env and add your OpenAI API key:

text

OPENAI_API_KEY=your-api-key-here

**Usage**
Interactive Mode
Bash

python main.py
Single Query Mode
Bash

python main.py --query "What are the latest advancements in quantum computing?"
With Export Options
Bash

python main.py --query "AI in healthcare 2024" --export markdown
python main.py --query "AI in healthcare 2024" --export pdf
View Search History
Bash

python main.py --history
Configuration
You can adjust settings in .env:

Variable	             Description	                Default
OPENAI_API_KEY	      Your OpenAI API key	            Required
MODEL_NAME	           OpenAI model to use	             gpt-4o
MAX_SOURCES	Maximum     sources to search	               5
MAX_RESULTS_PER_SOURCE	Max results per source	           5
TEMPERATURE	             LLM temperature	              0.3

How It Works
1. Query Reception: User provides a research topic or question
2. Source Selection: The LLM analyzes the query and autonomously selects the most appropriate sources (Google, Wikipedia, ArXiv, news APIs, GitHub, etc.)
3. Parallel Search: The agent concurrently searches all selected sources
4. Content Extraction: Relevant content is scraped and extracted from search results
5. Analysis & Deduplication: The LLM analyzes gathered content, removes duplicates, and filters irrelevant information
6. Summary Generation: A structured summary is generated with key points, findings, references, and actionable insights
7. Export & Storage: Results are exported in the desired format and stored in memory

**Testing**
Bash

python -m pytest tests/ -v

**License**
MIT