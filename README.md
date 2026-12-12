# FraudGraph: Multi-Agent Financial Fraud Investigation System

**IE 5374 | Applied Generative AI | Northeastern University | Fall 2026 | Group 12**

## Project Overview

FraudGraph is an AI-assisted financial fraud investigation system that combines machine learning, graph analytics, and multiple Large Language Models (LLMs) to identify suspicious transaction patterns and generate evidence-backed investigation reports.

The system uses five coordinated agents to analyze financial transactions, detect circular transfers, identify suspicious behavioral patterns, generate investigation reports, and independently review findings.

An interactive Streamlit dashboard allows analysts to explore transaction networks, inspect supporting evidence, and ask natural-language questions using structured Retrieval-Augmented Generation (RAG).

FraudGraph supports human decision-making rather than making definitive accusations of financial crime.

## Key Features

- Multi-agent orchestration using LangGraph
- Unsupervised anomaly detection using Isolation Forest
- Behavioral pattern detection
- Circular transaction and community detection
- Interactive financial network visualizations
- Three distinct LLM integrations
- Task-based LLM routing and automatic fallback
- Independent adversarial review
- Evidence-grounded AI Assistant using structured RAG
- Interactive Streamlit dashboard
- Model performance benchmarking and API telemetry
- Downloadable investigation reports

## System Architecture

```mermaid
flowchart TD
    A[Transaction CSV or Demo Dataset] --> B[Data Validation and Preprocessing]
    B --> C[Agent 1: Anomaly Detection]
    C --> D[Agent 2: Pattern Analysis]
    D --> E[Agent 3: Graph Investigation]
    E --> F[Evidence Aggregation and Priority Scoring]
    F --> G[Agent 4: Investigation Agent]
    G --> H[Agent 5: Adversarial Reviewer]
    H --> I[Reviewed Investigation Reports]
    I --> J[Streamlit Dashboard]
    F --> K[Structured Evidence Retrieval]
    I --> K
    K --> L[AI Investigation Assistant]
    L --> J
```

## Multi-Agent System

| Agent | Technology | Responsibility |
|---|---|---|
| Anomaly Detection Agent | Isolation Forest | Identifies unusual transaction behavior |
| Pattern Analysis Agent | Rule-based analytics | Detects rapid-fire transfers, structuring, and round-amount transactions |
| Graph Investigation Agent | NetworkX | Detects circular transfers, communities, and central accounts |
| Investigation Agent | GPT-5.4 mini | Generates structured, evidence-backed case reports |
| Adversarial Reviewer | Gemini 3.8 Flash | Challenges findings and proposes legitimate alternative explanations |

LangGraph coordinates the execution of all five agents through a shared investigation workflow.

## LLM Routing

| Model | Primary Responsibility |
|---|---|
| GPT-5.4 mini | Investigation report generation |
| Gemini 3.8 Flash | Independent adversarial review |
| Gemini 3.5 Flash-Lite | Natural-language question answering |

The system implements automatic model fallback to handle temporary API failures, rate limits, and invalid responses.

Whenever possible, investigation reports are reviewed by an LLM from a different provider to support independent verification.

## Structured Retrieval-Augmented Generation (RAG)

The AI Assistant retrieves relevant information from the active investigation before generating responses.

Retrieved evidence includes:

- Transaction records
- Anomaly scores
- Behavioral pattern findings
- Circular transfer evidence
- Account relationships
- Reviewed investigation reports

The assistant uses bounded, structured evidence rather than relying exclusively on the LLM's general knowledge.

Ground-truth fraud labels are excluded from LLM requests. Response schemas and supporting transaction IDs are validated.

This approach reduces unsupported claims but does not eliminate the possibility of factual errors.

## Technology Stack

| Category | Technologies |
|---|---|
| Programming | Python |
| Data Processing | Pandas, NumPy |
| Machine Learning | Scikit-learn, Isolation Forest |
| Graph Analytics | NetworkX |
| Multi-Agent Orchestration | LangGraph |
| Large Language Models | OpenAI GPT, Google Gemini |
| Visualization | Plotly |
| User Interface | Streamlit |
| Development | Google Colab, VS Code |
| Version Control | Git, GitHub |

## Dataset

The project uses IBM's synthetic HI-Small Anti-Money Laundering dataset.

**Dataset source:** [IBM Transactions for Anti-Money Laundering](https://www.kaggle.com/datasets/ealtman2019/ibm-transactions-for-anti-money-laundering-aml)

| Dataset | Transactions |
|---|---:|
| Full source dataset | 5,078,345 |
| Two-day reference window | 414,812 |
| Chronological holdout dataset | 77,397 |
| Integrated demonstration dataset | 1,215 |

The demonstration dataset includes 1,200 source transactions and 15 injected examples for functionality testing.

Ground-truth labels are used exclusively for evaluation. Transaction amounts are preserved in their original currencies.

The complete raw dataset is excluded from GitHub because of its size.

## Project Notebooks

| Notebook | Description |
|---|---|
| [01_data_detection.ipynb](notebooks/01_data_detection.ipynb) | Data preprocessing, EDA, feature engineering, anomaly detection, pattern analysis, and evaluation |
| [02_graph_investigation.ipynb](notebooks/02_graph_investigation.ipynb) | Graph construction, circular transfers, community detection, centrality, and graph evaluation |
| [03_multi_agent_workflow.ipynb](notebooks/03_multi_agent_workflow.ipynb) | LangGraph orchestration, investigation, adversarial review, LLM routing, RAG, and model comparison |
| [FraudGraph_Final.ipynb](notebooks/FraudGraph_Final.ipynb) | Complete integrated implementation with all five agents, application source, testing, and live execution results |

## Running the Project in Google Colab

The final combined notebook is the primary executable project deliverable.

### Step 1: Open the Final Notebook

Open:

`notebooks/FraudGraph_Final.ipynb`

in Google Colab.

A CPU runtime is sufficient.

### Step 2: Download the Dataset

Download the IBM HI-Small dataset from Kaggle and place the transaction CSV in Google Drive:

```text
MyDrive/
└── FraudGraph/
    └── Data/
        └── raw/
            └── HI-Small_Trans.csv
```

Alternatively, update the reference dataset path inside the notebook.

### Step 3: Configure API Keys

Add the following credentials to Google Colab Secrets:

```text
OPENAI_API_KEY
GOOGLE_API_KEY
```

`GEMINI_API_KEY` can also be used as the Google credential.

Enable notebook access for the secrets.

### Step 4: Configure Live Execution

```python
RUN_LIVE = True
RUN_BENCHMARK = True
RUN_FULL_EVALUATION = False
MAX_CASES = 3
```

### Step 5: Execute the Notebook

Select:

**Runtime > Run all**

The notebook generates reusable Python modules, demonstration data, investigation reports, evaluation results, and Streamlit application files.

Generated files are stored under:

```text
/content/fraudgraph_final/
```

Existing executed notebook outputs can also be inspected without API credentials.

## Running the Streamlit Application

The Streamlit application was developed and tested locally.

The complete application source is embedded in the final combined notebook. If standalone application files are unavailable in the repository, execute the notebook's setup cells and export the generated application files.

### Install Dependencies

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-integration.txt
```

Use `requirements.txt` instead if working with the packaged application. The installation dependencies are also available in the final notebook.

### Configure Environment Variables

Create a local `.env` file:

```env
OPENAI_API_KEY=
GOOGLE_API_KEY=

OPENAI_MODEL=gpt-5.4-mini
GOOGLE_MODEL=gemini-3.8-flash
GOOGLE_LITE_MODEL=gemini-3.5-flash-lite
```

Replace the empty values with valid API credentials.

Never upload actual API keys or `.env` files to GitHub.

### Launch the Application

```bash
python -m streamlit run app.py
```

Open:

```text
http://localhost:8501
```

Select the built-in demonstration dataset or upload a compatible transaction CSV. Authorize the use of relevant synthetic or de-identified evidence with the LLM providers, then click **Run investigation**.

## Streamlit Dashboard

The application provides seven interactive sections:

| Section | Functionality |
|---|---|
| Overview | Investigation summary, transaction statistics, and workflow execution |
| Anomaly Detection | Anomaly scores, flagged transactions, and supporting evidence |
| Pattern Analysis | Rapid-fire transfers, structuring, and round-amount events |
| Graph Explorer | Interactive circular transfers, communities, and account networks |
| Investigation Reports | AI-generated reports, priority scores, evidence, and reviewer verdicts |
| AI Assistant | Evidence-grounded natural-language questions |
| Model Performance | API telemetry, model comparison, and execution metrics |

## Experimental Results

### Integrated Workflow

| Metric | Streamlit Application | Final Colab Notebook |
|---|---:|---:|
| Transactions processed | 1,215 | 1,215 |
| Anomaly flags | 0 | 0 |
| Rapid-fire events | 14 | 14 |
| Round-amount events | 7 | 7 |
| Structuring events | 3 | 3 |
| Total pattern events | 24 | 24 |
| Circular transfer networks | 1 | 1 |
| Reviewed investigation cases | 3 | 3 |
| Independent cross-provider reviews | 3/3 | 3/3 |
| Workflow execution time | 89.99 seconds | 106.58 seconds |

The graph investigation agent successfully identified an injected three-account circular transfer involving three sequential transactions of $12,500 each.

The Isolation Forest did not flag these transactions individually, demonstrating the complementary value of graph-based analysis on the demonstration dataset.

These results demonstrate system functionality rather than independent fraud detection accuracy.

### Detection Performance

| Detection Method | Evaluation Scope | Precision | Recall | F1 Score |
|---|---|---:|---:|---:|
| Isolation Forest | Chronological holdout | 0.00% | 0.00% | 0.00% |
| Pattern Analysis | Chronological holdout | 0.072% | 3.27% | 0.141% |
| Graph Cycle Detection | Retrospective two-day window | 8.39% | 3.13% | 4.56% |

The graph and transaction-level experiments use different evaluation scopes and should not be interpreted as a direct performance comparison.

### LLM Performance Comparison

The earlier matched benchmark evaluated three tasks across three different LLMs.

| Model Strategy | Total Task Latency |
|---|---:|
| GPT-5.4 mini only | 7.23 seconds |
| Gemini 3.8 Flash only | 77.62 seconds |
| Gemini 3.5 Flash-Lite only | 2.95 seconds |
| Task-based routing | 22.56 seconds |

All nine model-task responses in this benchmark passed structured output and evidence-ID validation.

Task-based routing supports independent cross-provider review but was not the fastest strategy. Human quality scoring and verified API cost comparisons remain incomplete.

## Testing and Reliability

The project includes component-level and integrated workflow testing covering:

- Transaction schema validation
- Missing and invalid inputs
- Graph cycle detection
- Community and centrality analysis
- Evidence-ID validation
- Structured LLM output validation
- Automatic model fallback
- Independent adversarial review
- Open-ended question answering

| Component | Individual Notebook Tests |
|---|---:|
| Data and Detection | 10/10 passed |
| Graph Investigation | 12/12 passed |
| Multi-Agent Workflow | 14/14 passed |

The integrated application and final combined notebook were successfully executed using live LLM APIs.

These are implementation tests and do not represent fraud detection accuracy.

## Team Contributions

### Srishti Rajpurohit

- Data preprocessing and validation
- Exploratory data analysis
- Feature engineering
- Isolation Forest anomaly detection
- Behavioral pattern analysis
- Detection performance evaluation

### Mihir Harishankar Parab

- Graph construction and circular transfer detection
- Community detection and centrality analysis
- Interactive graph visualization
- LangGraph multi-agent orchestration
- LLM integration and task-based routing
- Investigation Agent and Adversarial Reviewer
- Structured RAG and AI Assistant
- Streamlit dashboard development
- End-to-end system integration and testing

## Limitations

- The dataset is synthetic and may not represent all real-world financial behavior.
- Severe class imbalance makes accurate fraud detection challenging.
- The demonstration dataset overlaps the reference training period.
- Suspicious patterns do not establish criminal intent.
- LLM-generated reports may contain factual or arithmetic errors.
- API rate limits and temporary service failures can affect response times.
- The combined detection pipeline requires further independent holdout evaluation.

## Future Work

- Evaluate combined detection signals on a common independent holdout.
- Improve anomaly detection sensitivity and calibration.
- Conduct larger analyst usability studies.
- Expand factual quality evaluation of LLM-generated reports.
- Measure and optimize API costs.

## Academic Information

**University:** Northeastern University

**Course:** IE 5374 - Applied Generative AI

**Semester:** Fall 2026

**Group:** 12

---

FraudGraph is an academic investigation-support prototype developed for educational and research purposes. All generated findings require human verification and should not be treated as definitive evidence of financial fraud.
