import re
from typing import Any, Dict, List, Optional

from app.ai.skill_extractor.extractor import load_skill_taxonomy

SKILL_CURRICULA: Dict[str, Dict[str, Any]] = {
    "Python": {
        "foundation": ["Python Syntax, Variables & Control Flow", "Built-in Data Types & Mutability"],
        "core": ["Functions, Scope & Comprehensions", "Data Structures (Lists, Dicts, Sets, Tuples)", "Exception & File Handling"],
        "intermediate": ["Object-Oriented Programming & Modular Design", "Decorators, Generators & Context Managers", "Unit Testing with Pytest"],
        "advanced": ["Concurrency (asyncio, threading, multiprocessing)", "Performance Profiling & Memory Management"],
        "practice_tasks": [
            "Solve 10 algorithmic problems using dicts, sets, and comprehensions",
            "Build a CLI log analyzer using context managers and Pytest",
        ],
        "mini_project": "Build a modular REST client or automated data processor in Python with Pytest unit tests.",
        "base_hours": 14,
    },
    "SQL": {
        "foundation": ["Relational Tables, Primary/Foreign Keys & SELECT/WHERE"],
        "core": ["INNER & OUTER JOIN Operations", "GROUP BY, HAVING & Aggregate Functions", "ORDER BY, LIMIT & Filtering"],
        "intermediate": ["Subqueries & Common Table Expressions (CTEs)", "Window Functions (RANK, DENSE_RANK, ROW_NUMBER)"],
        "advanced": ["Query Execution Plans & Indexing Strategies", "Normalization, Transactions & Locking"],
        "practice_tasks": [
            "Write 10 multi-table JOIN and aggregation queries",
            "Practice RANK() and DENSE_RANK() window queries on sales/user data",
        ],
        "mini_project": "Design a normalized e-commerce PostgreSQL schema and write an executive KPI query suite.",
        "base_hours": 12,
    },
    "Machine Learning": {
        "foundation": ["Supervised vs Unsupervised Learning", "Train/Validation/Test Split & Data Leakage Prevention"],
        "core": ["Linear & Logistic Regression", "Feature Engineering, Encoding & Scaling", "Classification Metrics (Precision, Recall, F1, ROC-AUC)"],
        "intermediate": ["Cross-Validation & Hyperparameter Tuning", "Regularization (L1/L2) & Bias-Variance Trade-off", "Tree-Based Ensembles (Random Forest, XGBoost)"],
        "advanced": ["Imbalanced Learning & Threshold Calibration", "Model Drift Monitoring & Production ML Pipelines"],
        "practice_tasks": [
            "Train Logistic Regression and Random Forest on an imbalanced dataset",
            "Compare L1 vs L2 regularization using k-fold cross-validation",
        ],
        "mini_project": "End-to-end churn prediction pipeline in Scikit-learn with cross-validation and feature importance.",
        "base_hours": 18,
    },
    "Deep Learning": {
        "foundation": ["Perceptrons, Weights & Non-linear Activations (ReLU, Softmax)"],
        "core": ["Backpropagation, Loss Functions & Optimizers (Adam/SGD)", "Regularization: Dropout & Batch Normalization"],
        "intermediate": ["Convolutional Neural Networks (CNNs) & Pooling", "Sequence Models (RNN/LSTM) & Embeddings"],
        "advanced": ["Self-Attention & Transformer Architectures", "Mixed-Precision Training & Gradient Stability"],
        "practice_tasks": [
            "Implement a 3-layer MLP in PyTorch with train/val loss tracking",
            "Train a CNN classifier with data augmentation and dropout",
        ],
        "mini_project": "Image or text classifier in PyTorch with early stopping and evaluation confusion matrix.",
        "base_hours": 20,
    },
    "NLP": {
        "foundation": ["Tokenization, Stopwords, Stemming & Lemmatization"],
        "core": ["Bag-of-Words & TF-IDF Vectorization", "Cosine Similarity & Lexical Search"],
        "intermediate": ["Text Classification & Evaluation Metrics", "Word Embeddings & Named Entity Recognition (NER)"],
        "advanced": ["Transformer Fine-tuning (BERT/Hugging Face)", "Hybrid Retrieval & RAG Pipelines"],
        "practice_tasks": [
            "Build a TF-IDF document similarity ranker",
            "Evaluate precision/recall on a multi-class text classifier",
        ],
        "mini_project": "Resume-to-Job-Description semantic matcher using Scikit-learn TF-IDF and cosine similarity.",
        "base_hours": 14,
    },
    "Data Analysis": {
        "foundation": ["Pandas Series, DataFrames & Indexing (loc/iloc)"],
        "core": ["Missing Data Imputation & Outlier Detection", "GroupBy Aggregations, Merging & Pivoting"],
        "intermediate": ["Vectorized NumPy Operations & Performance", "Exploratory Data Analysis (EDA) & Storytelling"],
        "advanced": ["Cohort, Funnel & Time-Series Analysis", "Automated Data Quality Validation Pipelines"],
        "practice_tasks": [
            "Clean a messy CSV dataset with missing values and duplicates",
            "Create 5 multi-dimensional groupby summary tables",
        ],
        "mini_project": "Complete EDA notebook on a public dataset with clear visual insights and summary KPIs.",
        "base_hours": 12,
    },
    "Statistics": {
        "foundation": ["Mean, Median, Variance & Standard Deviation"],
        "core": ["Probability Distributions (Normal, Binomial, Poisson)", "Correlation vs Causation & Outliers"],
        "intermediate": ["Central Limit Theorem & Confidence Intervals", "Hypothesis Testing, p-values & Type I/II Errors"],
        "advanced": ["A/B Test Power Analysis & Sample Sizing", "Bayesian Inference & Posterior Updating"],
        "practice_tasks": [
            "Run t-tests and chi-square tests on sample A/B test data",
            "Compute 95% confidence intervals for conversion rates",
        ],
        "mini_project": "Statistical A/B test evaluation report for a simulated product experiment.",
        "base_hours": 10,
    },
    "React": {
        "foundation": ["Components, JSX & Props", "Rendering Lists with Stable Keys"],
        "core": ["useState & Immutable State Updates", "Conditional Rendering & Event Handling"],
        "intermediate": ["useEffect Lifecycle, Cleanup & Race Conditions", "Custom Hooks, Context & Form Validation"],
        "advanced": ["Performance Optimization (useMemo, useCallback)", "Code Splitting & Accessible State Patterns"],
        "practice_tasks": [
            "Build a filterable, searchable data table in React",
            "Implement a multi-field form with Zod validation",
        ],
        "mini_project": "Interactive analytics dashboard with Recharts and persistent theme state.",
        "base_hours": 15,
    },
    "FastAPI": {
        "foundation": ["Routing, Path/Query Parameters & HTTP Status Codes"],
        "core": ["Pydantic Validation Schemas & Response Models", "Dependency Injection (Depends)"],
        "intermediate": ["SQLAlchemy ORM Integration & Transactions", "JWT Authentication & Protected Routes"],
        "advanced": ["Async Event Loop Safety & Background Tasks", "Structured Error Handling & API Testing"],
        "practice_tasks": [
            "Create CRUD endpoints with Pydantic schemas and proper HTTP status codes",
            "Write Pytest integration tests using FastAPI TestClient",
        ],
        "mini_project": "Authenticated task-tracking REST API with FastAPI, SQLAlchemy, and Pytest.",
        "base_hours": 12,
    },
    "Data Structures & Algorithms": {
        "foundation": ["Time & Space Complexity (Big-O)", "Arrays, Strings & Two-Pointer Patterns"],
        "core": ["Hash Maps, Sets & Frequency Counting", "Stacks, Queues & Linked Lists"],
        "intermediate": ["Binary Search & Sorting Algorithms", "Trees & Graph Traversals (BFS/DFS)"],
        "advanced": ["Dynamic Programming (Memoization & Tabulation)", "Heaps, Tries & Shortest-Path Algorithms"],
        "practice_tasks": [
            "Solve 15 curated Easy/Medium problems across arrays, hash maps, and BFS/DFS",
        ],
        "mini_project": "Implement a graph shortest-path visualizer or LRU Cache from scratch.",
        "base_hours": 20,
    },
}

LEVEL_RANK = {"None": 0, "Unverified": 0, "Beginner": 1, "Intermediate": 2, "Advanced": 3}


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:48]


def _extract_base_level(current_proficiency: str) -> str:
    for lvl in ("Advanced", "Intermediate", "Beginner"):
        if current_proficiency.startswith(lvl):
            return lvl
    return "Unverified"


def generate_roadmap_tasks(
    gaps: List[Dict[str, Any]],
    weak_topics_by_skill: Optional[Dict[str, List[str]]] = None,
    preserved_completed: Optional[Dict[str, List[str]]] = None,
) -> List[Dict[str, Any]]:
    """
    Generate personalized, stage-structured learning roadmap tasks from skill gap results,
    latest assessment weak topics, and current verified proficiency.
    """
    taxonomy = load_skill_taxonomy()
    resource_map = {
        s["name"].lower(): s.get("resources", [])
        for s in taxonomy.get("skills", [])
    }
    weak_map = {k.lower(): v for k, v in (weak_topics_by_skill or {}).items()}
    preserved_map = {k.lower(): set(v) for k, v in (preserved_completed or {}).items()}

    tasks: List[Dict[str, Any]] = []
    for gap in gaps:
        if gap["gap_category"] == "matched":
            continue

        skill = gap["skill_name"]
        skill_key = _slug(skill)
        curr_raw = gap.get("current_proficiency", "None")
        curr_base = _extract_base_level(curr_raw)
        is_verified = gap.get("verification_status") == "verified"
        target_level = gap.get("required_proficiency", "Intermediate")
        curr_rank = LEVEL_RANK.get(curr_base, 0) if is_verified else 0
        target_rank = LEVEL_RANK.get(target_level, 2)

        weak_topics = weak_map.get(skill.lower(), [])
        weak_lower = {w.lower() for w in weak_topics}
        curriculum = SKILL_CURRICULA.get(skill, {})

        # Build personalized stages based on current verified level vs target level
        stages: List[Dict[str, Any]] = []
        flat_topics: List[str] = []

        def add_stage(stage_key: str, title: str, raw_items: List[str], item_type: str = "topic"):
            if not raw_items:
                return
            items = []
            for idx, text in enumerate(raw_items):
                is_weak = any(w in text.lower() for w in weak_lower)
                items.append(
                    {
                        "id": f"{skill_key}:{stage_key}:{_slug(text) or idx}",
                        "title": text,
                        "type": item_type,
                        "weak_topic": is_weak,
                    }
                )
                if item_type == "topic":
                    flat_topics.append(text)
            # Prioritize weak topics first within the stage
            items.sort(key=lambda it: (0 if it["weak_topic"] else 1))
            stages.append({"stage_key": stage_key, "title": title, "items": items})

        # Add weak topics explicitly if not covered by curriculum
        foundation_items = curriculum.get("foundation", [f"{skill} Fundamentals & Terminology"])
        core_items = curriculum.get("core", [f"{skill} Core Concepts & Patterns"])
        inter_items = curriculum.get("intermediate", [f"{skill} Intermediate Workflows & Best Practices"])
        adv_items = curriculum.get("advanced", [f"{skill} Advanced Architecture & Optimization"])

        # Skip Foundation if user is already verified at Intermediate or Advanced
        if curr_rank < 2:
            add_stage("foundation", "Foundation", foundation_items, "topic")
        # Include Core Concepts if below Intermediate or has weak topics
        if curr_rank < 2 or weak_topics:
            extra_weak = [
                f"Reinforce weak topic: {wt}"
                for wt in weak_topics
                if not any(wt.lower() in it.lower() for it in (foundation_items + core_items + inter_items + adv_items))
            ]
            add_stage("core", "Core Concepts", extra_weak + core_items, "topic")
        # Include Intermediate if target >= Intermediate and user < Advanced
        if target_rank >= 2 and curr_rank < 3:
            add_stage("intermediate", "Intermediate Learning", inter_items, "topic")
        # Include Advanced only when target is Advanced
        if target_rank >= 3:
            add_stage("advanced", "Advanced Learning", adv_items, "topic")

        practice_tasks = curriculum.get(
            "practice_tasks",
            [
                f"Complete 5 hands-on exercises in {skill} ({target_level} level)",
                f"Take an adaptive verification assessment for {skill}",
            ],
        )
        add_stage("practice", "Practical Exercises", practice_tasks, "exercise")

        mini_project = curriculum.get(
            "mini_project",
            f"Build a portfolio-ready mini-project demonstrating {skill} at {target_level} level.",
        )
        add_stage("project", "Applied Mini-Project", [mini_project], "project")

        # Personalized hour estimate based on included stages & gap
        base_hours = curriculum.get("base_hours", 12)
        if curr_rank == 2 and target_rank == 3:
            hours = max(6, round(base_hours * 0.5))
        elif curr_rank == 1 and target_rank == 2:
            hours = max(6, round(base_hours * 0.65))
        else:
            hours = base_hours

        all_item_ids = {it["id"] for st in stages for it in st["items"]}
        preserved_done = [iid for iid in preserved_map.get(skill.lower(), set()) if iid in all_item_ids]

        if preserved_done and len(preserved_done) >= len(all_item_ids):
            status = "completed"
        elif preserved_done:
            status = "in_progress"
        else:
            status = "not_started"

        tasks.append(
            {
                "skill_name": skill,
                "current_level": curr_raw,
                "target_level": target_level,
                "priority": gap["learning_priority"],
                "topics": flat_topics,
                "practice_tasks": practice_tasks,
                "mini_project": mini_project,
                "estimated_hours": hours,
                "resources": resource_map.get(skill.lower(), []),
                "stages": stages,
                "completed_item_ids": preserved_done,
                "status": status,
            }
        )

    return tasks
